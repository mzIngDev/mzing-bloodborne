// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
#include "video_core/renderer_vulkan/vk_effect_picture.h"

#include <span>
#include <utility>
#include <vk_mem_alloc.h>

#include "video_core/host_shaders/effect_picture_0_comp.h"
#include "video_core/host_shaders/effect_picture_1_comp.h"
#include "video_core/host_shaders/effect_picture_2_comp.h"
#include "video_core/host_shaders/effect_picture_3_comp.h"
#include "video_core/host_shaders/effect_picture_4_comp.h"
#include "video_core/host_shaders/effect_picture_5_comp.h"
#include "video_core/host_shaders/effect_picture_6_comp.h"
#include "video_core/host_shaders/effect_picture_7_comp.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_effect_middle.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

namespace Vulkan {

namespace {
constexpr vk::DeviceSize CurveBytes = 3 * 44 * 3 * sizeof(u32);

/// Everything before is done and seen by the shaders, the copies and the draws after.
void Barrier(vk::CommandBuffer cmdbuf) {
    const auto all = vk::AccessFlagBits2::eMemoryRead | vk::AccessFlagBits2::eMemoryWrite;
    const vk::MemoryBarrier2 barrier{.srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
                                     .srcAccessMask = vk::AccessFlagBits2::eMemoryWrite,
                                     .dstStageMask = vk::PipelineStageFlagBits2::eAllCommands,
                                     .dstAccessMask = all};
    cmdbuf.pipelineBarrier2({.memoryBarrierCount = 1, .pMemoryBarriers = &barrier});
}
/// To be written whole: what it held is dropped.
void Renew(vk::CommandBuffer cmdbuf, vk::Image image) {
    const vk::ImageMemoryBarrier2 barrier{
        .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
        .dstStageMask = vk::PipelineStageFlagBits2::eComputeShader,
        .dstAccessMask = vk::AccessFlagBits2::eShaderStorageWrite,
        .oldLayout = vk::ImageLayout::eUndefined,
        .newLayout = vk::ImageLayout::eGeneral,
        .image = image,
        .subresourceRange = {vk::ImageAspectFlagBits::eColor, 0, 1, 0, 1}};
    cmdbuf.pipelineBarrier2({.imageMemoryBarrierCount = 1, .pImageMemoryBarriers = &barrier});
}
} // namespace

EffectPicture::EffectPicture(const Instance& instance_, Scheduler& scheduler_,
                             std::function<vk::ImageCreateInfo(vk::ImageCreateInfo)> shared_)
    : instance{instance_}, scheduler{scheduler_}, shared{std::move(shared_)} {}

EffectPicture::~EffectPicture() {
    if (curve) {
        vmaDestroyBuffer(instance.GetAllocator(), curve, curve_allocation);
    }
}

bool EffectPicture::EnsurePipelines() {
    if (curve) {
        return bool(pipelines.back());
    }
    const VkBufferCreateInfo buffer_ci{.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
                                       .size = CurveBytes,
                                       .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                                                VK_BUFFER_USAGE_TRANSFER_DST_BIT};
    const VmaAllocationCreateInfo alloc_ci{.usage = VMA_MEMORY_USAGE_AUTO};
    VkBuffer raw{};
    if (vmaCreateBuffer(instance.GetAllocator(), &buffer_ci, &alloc_ci, &raw, &curve_allocation,
                        nullptr) != VK_SUCCESS) {
        return false;
    }
    curve = raw;
    const auto device = instance.GetDevice();
    sampler = Check(device.createSamplerUnique({
        .magFilter = vk::Filter::eLinear,
        .minFilter = vk::Filter::eLinear,
        .addressModeU = vk::SamplerAddressMode::eClampToEdge,
        .addressModeV = vk::SamplerAddressMode::eClampToEdge,
        .addressModeW = vk::SamplerAddressMode::eClampToEdge,
    }));
    const auto stage = vk::ShaderStageFlagBits::eCompute;
    const std::array bindings{
        vk::DescriptorSetLayoutBinding{0, vk::DescriptorType::eSampledImage, 8, stage},
        vk::DescriptorSetLayoutBinding{1, vk::DescriptorType::eStorageImage, 1, stage},
        vk::DescriptorSetLayoutBinding{2, vk::DescriptorType::eStorageBuffer, 1, stage},
        vk::DescriptorSetLayoutBinding{3, vk::DescriptorType::eSampler, 1, stage, &*sampler},
    };
    set_layout = Check(device.createDescriptorSetLayoutUnique(
        {.flags = vk::DescriptorSetLayoutCreateFlagBits::ePushDescriptorKHR,
         .bindingCount = u32(bindings.size()), .pBindings = bindings.data()}));
    const vk::PushConstantRange range{stage, 0, sizeof(Push)};
    layout = Check(device.createPipelineLayoutUnique({.setLayoutCount = 1, .pSetLayouts = &*set_layout,
                                                      .pushConstantRangeCount = 1,
                                                      .pPushConstantRanges = &range}));
    const std::array<std::span<const u32>, 8> codes{EFFECT_PICTURE_0_COMP, EFFECT_PICTURE_1_COMP,
                                                    EFFECT_PICTURE_2_COMP, EFFECT_PICTURE_3_COMP,
                                                    EFFECT_PICTURE_4_COMP, EFFECT_PICTURE_5_COMP,
                                                    EFFECT_PICTURE_6_COMP, EFFECT_PICTURE_7_COMP};
    for (u32 i = 0; i < codes.size(); ++i) {
        const vk::UniqueShaderModule module{CompileSPV(codes[i], device), device};
        pipelines[i] = Check(device.createComputePipelineUnique(
            {}, vk::ComputePipelineCreateInfo{.stage = {.stage = stage, .module = *module, .pName = "main"},
                                              .layout = *layout}));
    }
    return true;
}

void EffectPicture::Create(Picture& picture, vk::Format format, u32 width, u32 height) {
    picture.view.reset();
    picture.image = VideoCore::UniqueImage(instance.GetDevice(), instance.GetAllocator());
    picture.image.Create(shared(vk::ImageCreateInfo{
        .imageType = vk::ImageType::e2D,
        .format = format,
        .extent = {width, height, 1},
        .mipLevels = 1,
        .arrayLayers = 1,
        .samples = vk::SampleCountFlagBits::e1,
        .tiling = vk::ImageTiling::eOptimal,
        .usage = vk::ImageUsageFlagBits::eStorage | vk::ImageUsageFlagBits::eSampled,
        .initialLayout = vk::ImageLayout::eUndefined,
    }));
    picture.view = Check(instance.GetDevice().createImageViewUnique({
        .image = vk::Image(picture.image),
        .viewType = vk::ImageViewType::e2D,
        .format = format,
        .subresourceRange = {vk::ImageAspectFlagBits::eColor, 0, 1, 0, 1},
    }));
}

void EffectPicture::Dispatch(vk::CommandBuffer cmdbuf, u32 pass, std::initializer_list<vk::ImageView> read,
                             vk::ImageView write, const Push& push, u32 width, u32 height) const {
    std::array<vk::DescriptorImageInfo, 8> infos;
    // Those the pass does not read hold its first one.
    infos.fill({.imageView = *read.begin(), .imageLayout = vk::ImageLayout::eGeneral});
    u32 i = 0;
    for (const vk::ImageView view : read) {
        infos[i++].imageView = view;
    }
    const vk::DescriptorImageInfo target{.imageView = write, .imageLayout = vk::ImageLayout::eGeneral};
    const vk::DescriptorBufferInfo buffer{curve, 0, CurveBytes};
    const std::array<vk::WriteDescriptorSet, 3> writes{{
        {.dstBinding = 0, .descriptorCount = u32(infos.size()),
         .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = infos.data()},
        {.dstBinding = 2, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageBuffer,
         .pBufferInfo = &buffer},
        {.dstBinding = 1, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageImage,
         .pImageInfo = &target},
    }};
    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, *pipelines[pass]);
    cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eCompute, *layout, 0, write ? 3 : 2, writes.data());
    cmdbuf.pushConstants(*layout, vk::ShaderStageFlagBits::eCompute, 0, sizeof(push), &push);
    cmdbuf.dispatch((width + 7) / 8, (height + 7) / 8, 1);
    Barrier(cmdbuf);
}

bool EffectPicture::Prepare(const EffectMiddle& middle, vk::ImageView shown, u32 width, u32 height,
                            u32 slot, const std::function<void()>& idle) {
    const auto* now = middle.finished;
    if (!now || !EnsurePipelines()) {
        return false;
    }
    const auto& before = *middle.finished_before;
    if (scene_w != middle.width || scene_h != middle.height || shown_w != width || shown_h != height) {
        idle();
        scene_w = middle.width;
        scene_h = middle.height;
        shown_w = width;
        shown_h = height;
        for (Picture& picture : pictures) {
            Create(picture, vk::Format::eR8G8B8A8Unorm, scene_w, scene_h);
        }
        Create(change, vk::Format::eR8G8B8A8Unorm, (scene_w + 1) / 2, (scene_h + 1) / 2);
        for (Added& layer : added) {
            Create(layer, vk::Format::eR16G16B16A16Sfloat, (scene_w + 1) / 2, (scene_h + 1) / 2);
            layer.frame = ~0ull;
        }
        for (Picture& picture : low) {
            Create(picture, vk::Format::eR16G16B16A16Sfloat, (width + 7) / 8, (height + 7) / 8);
        }
    }
    Push& push = pushes[slot];
    push = {now->jitter, {before.jitter[0] - now->jitter[0], before.jitter[1] - now->jitter[1]},
            {float(width), float(height)}, middle.Part()};
    scheduler.EndRendering();
    const auto add = [&](const EffectMiddle::Scene& scene) {
        Added& layer = added[scene.frame % added.size()];
        if (std::exchange(layer.frame, scene.frame) != scene.frame) {
            scheduler.Record([this, push, w = scene_w, h = scene_h, image = vk::Image(layer.image), view = *layer.view,
                              effects = *scene.effects.view, color = *scene.color.view](vk::CommandBuffer cmdbuf) {
                Barrier(cmdbuf);
                Renew(cmdbuf, image);
                Dispatch(cmdbuf, 7, {effects, color}, view, push, (w + 1) / 2, (h + 1) / 2);
            });
        }
        return *layer.view;
    };
    const vk::ImageView adds = add(*now), old_adds = add(before);
    scheduler.Record([this, push, shown, width, height, w = scene_w, h = scene_h,
                      image = vk::Image(pictures[slot].image), view = *pictures[slot].view,
                      change_image = vk::Image(change.image), change_view = *change.view,
                      effects = *now->effects.view, adds, old_adds,
                      half = *middle.middle.view, other_half = *middle.more.view, behind = *middle.backdrop.view,
                      stray = *now->unplaced.view, old_stray = *before.unplaced.view,
                      motion = *now->motion.view](vk::CommandBuffer cmdbuf) {
        Barrier(cmdbuf);
        cmdbuf.fillBuffer(curve, 0, CurveBytes, 0);
        Renew(cmdbuf, image);
        Renew(cmdbuf, change_image);
        Barrier(cmdbuf);
        Dispatch(cmdbuf, 0, {effects, shown}, {}, push, width / 6, height / 6);
        Dispatch(cmdbuf, 1, {effects}, {}, push, 1, 1);
        Dispatch(cmdbuf, 6, {adds, old_adds, half, other_half, behind, stray, old_stray, motion}, change_view, push, (w + 1) / 2, (h + 1) / 2);
        Dispatch(cmdbuf, 2, {half, other_half, change_view}, view, push, w, h);
    });
    return true;
}

void EffectPicture::Compose(vk::CommandBuffer cmdbuf, u32 slot, vk::ImageView out, vk::ImageView with_ui,
                            vk::ImageView without_ui) {
    const Push& push = pushes[slot];
    const vk::ImageView picture = *pictures[slot].view;
    const u32 w = (shown_w + 7) / 8, h = (shown_h + 7) / 8;
    for (Picture& eighth : low) {
        Renew(cmdbuf, vk::Image(eighth.image));
    }
    Barrier(cmdbuf);
    Dispatch(cmdbuf, 3, {picture, out}, *low[0].view, push, w, h);
    Dispatch(cmdbuf, 4, {*low[0].view}, *low[1].view, push, w, h);
    Dispatch(cmdbuf, 5, {picture, *low[1].view, with_ui, without_ui}, out, push, shown_w, shown_h);
}

} // namespace Vulkan
