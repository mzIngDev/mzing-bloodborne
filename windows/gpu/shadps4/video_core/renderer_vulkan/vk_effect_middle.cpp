// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
#include "video_core/renderer_vulkan/vk_effect_middle.h"

#include <algorithm>
#include <cstdlib>
#include <utility>
#include <vk_mem_alloc.h>

#include "video_core/host_shaders/effect_backdrop_frag.h"
#include "video_core/host_shaders/effect_backdrop_copy_frag.h"
#include "video_core/host_shaders/effect_search_comp.h"
#include "video_core/host_shaders/fs_tri_vert.h"
#include "bbport_settings.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "bbport_frame_rate.h"
#include "video_core/renderer_vulkan/motion_history.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

namespace Vulkan {

namespace {
constexpr float UnplacedGrey = 0.0625f; ///< effect_picture.comp's Grey

struct BackdropPush { ///< effect_backdrop.frag
    std::array<float, 2> shift;
    float part;
    u32 both;
};

bool HasStencil(vk::Format format) {
    return format == vk::Format::eD32SfloatS8Uint || format == vk::Format::eD24UnormS8Uint ||
           format == vk::Format::eD16UnormS8Uint;
}
} // namespace

EffectMiddle::EffectMiddle(const Instance& instance_, Scheduler& scheduler_)
    : instance{instance_}, scheduler{scheduler_}, step{[] {
          const char* env = std::getenv("BB_FG_EFFECTS_STEP");
          return env ? std::min(u32(std::atoi(env)), 2u) : 1u;
      }()}, history{step}, constants{step} {}

EffectMiddle::~EffectMiddle() {
    if (buffer) {
        vmaDestroyBuffer(instance.GetAllocator(), buffer, allocation);
    }
}

bool EffectMiddle::Wanted() {
    static const bool on = [] {
        const char* env = std::getenv("BB_FG_EFFECTS");
        return env && env[0] == '1';
    }();
    const auto& settings = BbSettings::Get();
    return (on || settings.frame_gen_fsr3 == BbSettings::Fsr3Effects) &&
           settings.frame_gen == BbSettings::FrameGenFsr3 && !settings.frame_gen_hdr;
}

void EffectMiddle::OnFrameStart() {
    finished = Ready();
    finished_before = finished ? &Before() : nullptr;
    ++frame;
    begun = false;
    used = 0;
    copy = {};
    if (!Wanted()) {
        history.Clear();
        constants.Clear();
        return;
    }
    const auto since = [this](bool meshes) {
        const double at = BbFrameRate::EffectClock(meshes);
        return at > 0.0 ? at - std::exchange(effects_at[meshes], at) : 1.0;
    };
    history.NextFrame(since(false));
    constants.NextFrame(since(true));
    // The GPU still reads this slot (over three frames behind): this frame goes without.
    slot_free = scheduler.IsFree(ticks[frame % Slots]);
}

bool EffectMiddle::Begin(const Source& scene, const Depth& depth, std::array<float, 2> jitter,
                         const std::function<void(vk::ImageView)>& record_motion) {
    if (!buffer) {
        const VkBufferCreateInfo buffer_ci{.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
                                           .size = Slots * SlotBytes,
                                           .usage = VK_BUFFER_USAGE_VERTEX_BUFFER_BIT |
                                                    VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
        const VmaAllocationCreateInfo alloc_ci{
            .flags = VMA_ALLOCATION_CREATE_MAPPED_BIT |
                     VMA_ALLOCATION_CREATE_HOST_ACCESS_SEQUENTIAL_WRITE_BIT,
            .usage = VMA_MEMORY_USAGE_AUTO,
            .requiredFlags = VK_MEMORY_PROPERTY_HOST_COHERENT_BIT};
        VkBuffer raw{};
        VmaAllocationInfo info{};
        if (vmaCreateBuffer(instance.GetAllocator(), &buffer_ci, &alloc_ci, &raw, &allocation,
                            &info) != VK_SUCCESS) {
            return false;
        }
        buffer = raw;
        mapped = static_cast<u8*>(info.pMappedData);
        slot_free = true;
    }
    if (!slot_free) {
        return false;
    }
    finished = finished_before = nullptr;
    const u32 w = scene.width, h = scene.height;
    if (w != width || h != height || depth.format != depth_format) {
        if (width) {
            scheduler.Finish();
        }
        width = w;
        height = h;
        depth_format = depth.format;
        const auto color = vk::ImageUsageFlagBits::eColorAttachment | vk::ImageUsageFlagBits::eSampled |
                           vk::ImageUsageFlagBits::eTransferDst | vk::ImageUsageFlagBits::eTransferSrc;
        for (Picture* picture : {&middle, &more}) {
            Create(*picture, vk::Format::eR16G16B16A16Sfloat, color, vk::ImageAspectFlagBits::eColor);
        }
        Create(backdrop, vk::Format::eR16G16B16A16Sfloat, color, vk::ImageAspectFlagBits::eColor, 2);
        Create(ways, vk::Format::eR16G16B16A16Sfloat,
               vk::ImageUsageFlagBits::eStorage | vk::ImageUsageFlagBits::eSampled, vk::ImageAspectFlagBits::eColor, 2);
        scenes.clear();
        scenes.resize(step + 1);
        for (Scene& kept : scenes) {
            Create(kept.color, vk::Format::eR16G16B16A16Sfloat, color, vk::ImageAspectFlagBits::eColor);
            Create(kept.effects, vk::Format::eR16G16B16A16Sfloat, color, vk::ImageAspectFlagBits::eColor, 2);
            Create(kept.unplaced, vk::Format::eR16G16B16A16Sfloat, color, vk::ImageAspectFlagBits::eColor);
            Create(kept.depth, vk::Format::eR32Sfloat, color, vk::ImageAspectFlagBits::eColor);
            Create(kept.copy, vk::Format::eR32Sfloat, color, vk::ImageAspectFlagBits::eColor);
            Create(kept.motion, vk::Format::eR16G16Sfloat,
                   vk::ImageUsageFlagBits::eStorage | vk::ImageUsageFlagBits::eSampled,
                   vk::ImageAspectFlagBits::eColor);
        }
        const auto r = vk::ComponentSwizzle::eR;
        const auto create_depth = [&](Picture& picture, vk::UniqueImageView& read) {
            read.reset();
            Create(picture, depth_format,
                   vk::ImageUsageFlagBits::eDepthStencilAttachment | vk::ImageUsageFlagBits::eSampled, DepthAspects());
            read = Check(instance.GetDevice().createImageViewUnique({
                .image = vk::Image(picture.image),
                .viewType = vk::ImageViewType::e2D,
                .format = depth_format,
                .components = {r, r, r, r},
                .subresourceRange = {vk::ImageAspectFlagBits::eDepth, 0, 1, 0, 1},
            }));
        };
        create_depth(middle_depth, middle_depth_read);
        create_depth(middle_copy, middle_copy_read);
        pipeline.reset();
    }
    if (!EnsurePipeline(depth.format)) {
        return false;
    }
    Scene& now = Now();
    const Scene& before = Before();
    now.jitter = jitter;
    now.frame = frame;
    now.drawn = now.copied = false;
    Copy(scene, vk::Image(now.color.image));
    constexpr auto Color = vk::ImageAspectFlagBits::eColor;
    Barrier(now.motion, Color, false);
    record_motion(*now.motion.view);
    Barrier(now.motion, Color, true);
    Barrier(now.unplaced, Color, false);
    scheduler.Record([image = vk::Image(now.unplaced.image)](vk::CommandBuffer cmdbuf) {
        cmdbuf.clearColorImage(image, vk::ImageLayout::eGeneral,
                               vk::ClearColorValue{std::array{UnplacedGrey, UnplacedGrey, UnplacedGrey, 0.0f}},
                               vk::ImageSubresourceRange{vk::ImageAspectFlagBits::eColor, 0, 1, 0, 1});
    });
    Barrier(now.unplaced, Color, true);
    Barrier(middle, Color, false);
    DrawBackdrop({{}, depth.view, vk::ImageLayout::eGeneral}, &Scene::depth, middle_depth, true,
                 step && before.frame + step == frame ? &before : nullptr);
    Barrier(middle, Color, true);
    const Source empty{vk::Image(middle.image), vk::ImageLayout::eGeneral, w, h};
    Copy(empty, vk::Image(backdrop.image), true);
    Copy(empty, vk::Image(more.image));
    ticks[frame % Slots] = scheduler.CurrentTick();
    begun = complete = true;
    return true;
}

vk::ImageAspectFlags EffectMiddle::DepthAspects() const {
    return HasStencil(depth_format) ? vk::ImageAspectFlagBits::eDepth | vk::ImageAspectFlagBits::eStencil
                                    : vk::ImageAspectFlags{vk::ImageAspectFlagBits::eDepth};
}

void EffectMiddle::Create(Picture& picture, vk::Format format, vk::ImageUsageFlags usage,
                          vk::ImageAspectFlags aspect, u32 part) {
    picture.view.reset();
    picture.image = VideoCore::UniqueImage(instance.GetDevice(), instance.GetAllocator());
    picture.image.Create(vk::ImageCreateInfo{
        .imageType = vk::ImageType::e2D,
        .format = format,
        .extent = {(width + part - 1) / part, (height + part - 1) / part, 1},
        .mipLevels = 1,
        .arrayLayers = 1,
        .samples = vk::SampleCountFlagBits::e1,
        .tiling = vk::ImageTiling::eOptimal,
        .usage = usage,
        .initialLayout = vk::ImageLayout::eUndefined,
    });
    picture.view = Check(instance.GetDevice().createImageViewUnique({
        .image = vk::Image(picture.image),
        .viewType = vk::ImageViewType::e2D,
        .format = format,
        .subresourceRange = {aspect, 0, 1, 0, 1},
    }));
}

bool EffectMiddle::EnsurePipeline(vk::Format depth) {
    if (pipeline) {
        return true;
    }
    const auto device = instance.GetDevice();
    if (!set_layout) {
        const auto edge = vk::SamplerAddressMode::eClampToEdge;
        sampler = Check(device.createSamplerUnique({.magFilter = vk::Filter::eLinear, .minFilter = vk::Filter::eLinear,
                                                    .addressModeU = edge, .addressModeV = edge, .addressModeW = edge}));
        std::array<vk::DescriptorSetLayoutBinding, 5> bindings{};
        for (u32 i = 0; i < 4; ++i) {
            bindings[i] = {i, vk::DescriptorType::eSampledImage, i < 3 ? 2u : 1u, vk::ShaderStageFlagBits::eFragment};
        }
        bindings[4] = {4, vk::DescriptorType::eSampler, 1, vk::ShaderStageFlagBits::eFragment, &*sampler};
        set_layout = Check(device.createDescriptorSetLayoutUnique(
            {.flags = vk::DescriptorSetLayoutCreateFlagBits::ePushDescriptorKHR,
             .bindingCount = u32(bindings.size()), .pBindings = bindings.data()}));
        const vk::PushConstantRange push{vk::ShaderStageFlagBits::eFragment, 0, sizeof(BackdropPush)};
        pipeline_layout = Check(device.createPipelineLayoutUnique(
            {.setLayoutCount = 1, .pSetLayouts = &*set_layout,
             .pushConstantRangeCount = 1, .pPushConstantRanges = &push}));
        const auto compute = vk::ShaderStageFlagBits::eCompute;
        const std::array search_bindings{
            vk::DescriptorSetLayoutBinding{0, vk::DescriptorType::eSampledImage, 2, compute},
            vk::DescriptorSetLayoutBinding{1, vk::DescriptorType::eSampledImage, 2, compute},
            vk::DescriptorSetLayoutBinding{2, vk::DescriptorType::eStorageImage, 1, compute}};
        search_set_layout = Check(device.createDescriptorSetLayoutUnique(
            {.flags = vk::DescriptorSetLayoutCreateFlagBits::ePushDescriptorKHR,
             .bindingCount = u32(search_bindings.size()), .pBindings = search_bindings.data()}));
        const vk::PushConstantRange search_push{compute, 0, sizeof(BackdropPush)};
        search_layout = Check(device.createPipelineLayoutUnique(
            {.setLayoutCount = 1, .pSetLayouts = &*search_set_layout,
             .pushConstantRangeCount = 1, .pPushConstantRanges = &search_push}));
        const vk::UniqueShaderModule module{CompileSPV(EFFECT_SEARCH_COMP, device), device};
        search_pipeline = Check(device.createComputePipelineUnique(
            {}, {.stage = {.stage = compute, .module = *module, .pName = "main"}, .layout = *search_layout}));
    }
    const vk::UniqueShaderModule vert{CompileSPV(FS_TRI_VERT, device), device};
    const vk::UniqueShaderModule frag{CompileSPV(EFFECT_BACKDROP_FRAG, device), device};
    const vk::UniqueShaderModule copy_frag{CompileSPV(EFFECT_BACKDROP_COPY_FRAG, device), device};
    std::array stages{
        vk::PipelineShaderStageCreateInfo{.stage = vk::ShaderStageFlagBits::eVertex, .module = *vert, .pName = "main"},
        vk::PipelineShaderStageCreateInfo{.stage = vk::ShaderStageFlagBits::eFragment, .module = *frag, .pName = "main"}};
    const vk::PipelineVertexInputStateCreateInfo vertex_input{};
    const vk::PipelineInputAssemblyStateCreateInfo input_assembly{.topology = vk::PrimitiveTopology::eTriangleList};
    const vk::PipelineViewportStateCreateInfo viewport{};
    const vk::PipelineRasterizationStateCreateInfo raster{.lineWidth = 1.0f};
    const vk::PipelineMultisampleStateCreateInfo multisampling{.rasterizationSamples = vk::SampleCountFlagBits::e1};
    const vk::PipelineDepthStencilStateCreateInfo depth_state{
        .depthTestEnable = true, .depthWriteEnable = true, .depthCompareOp = vk::CompareOp::eAlways};
    std::array<vk::PipelineColorBlendAttachmentState, 2> blend{};
    blend.fill({.colorWriteMask = vk::ColorComponentFlagBits::eR | vk::ColorComponentFlagBits::eG |
                                  vk::ColorComponentFlagBits::eB | vk::ColorComponentFlagBits::eA});
    const vk::PipelineColorBlendStateCreateInfo blending{.attachmentCount = 2, .pAttachments = blend.data()};
    const std::array dynamic_states{vk::DynamicState::eViewportWithCount, vk::DynamicState::eScissorWithCount};
    const vk::PipelineDynamicStateCreateInfo dynamic{.dynamicStateCount = u32(dynamic_states.size()),
                                                     .pDynamicStates = dynamic_states.data()};
    std::array colors{vk::Format::eR16G16B16A16Sfloat, vk::Format::eR32Sfloat};
    const vk::PipelineRenderingCreateInfo rendering{
        .colorAttachmentCount = 2, .pColorAttachmentFormats = colors.data(), .depthAttachmentFormat = depth,
        .stencilAttachmentFormat = HasStencil(depth) ? depth : vk::Format::eUndefined};
    vk::GraphicsPipelineCreateInfo info{
        .pNext = &rendering, .stageCount = u32(stages.size()), .pStages = stages.data(),
        .pVertexInputState = &vertex_input, .pInputAssemblyState = &input_assembly,
        .pViewportState = &viewport, .pRasterizationState = &raster,
        .pMultisampleState = &multisampling, .pDepthStencilState = &depth_state,
        .pColorBlendState = &blending, .pDynamicState = &dynamic, .layout = *pipeline_layout};
    pipeline = Check(device.createGraphicsPipelineUnique({}, info));
    stages[1].module = *copy_frag;
    colors[0] = vk::Format::eUndefined;
    blend[0].colorWriteMask = {};
    copy_pipeline = Check(device.createGraphicsPipelineUnique({}, info));
    return pipeline && copy_pipeline;
}

vk::ImageView EffectMiddle::CopyToRead(u64 id, vk::ImageView view, vk::ImageLayout layout) {
    if (!copy.read.imageView) {
        copy = {id, {{}, view, layout}};
    }
    return copy.id == id ? *middle_copy_read : view;
}

void EffectMiddle::MoveCopy() {
    if (!copy.read.imageView || Now().copied) {
        return;
    }
    const Scene& before = Before();
    DrawBackdrop(copy.read, &Scene::copy, middle_copy, false,
                 step && before.frame + step == frame && before.copied ? &before : nullptr);
    Now().copied = true;
}

void EffectMiddle::Barrier(const Picture& picture, vk::ImageAspectFlags aspect, bool keep) {
    const auto all = vk::AccessFlagBits2::eMemoryRead | vk::AccessFlagBits2::eMemoryWrite;
    const vk::ImageMemoryBarrier2 barrier{
        .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
        .srcAccessMask = keep ? vk::AccessFlagBits2::eMemoryWrite : vk::AccessFlagBits2::eNone,
        .dstStageMask = vk::PipelineStageFlagBits2::eAllCommands,
        .dstAccessMask = all,
        .oldLayout = keep ? vk::ImageLayout::eGeneral : vk::ImageLayout::eUndefined,
        .newLayout = vk::ImageLayout::eGeneral,
        .image = vk::Image(picture.image),
        .subresourceRange = {aspect, 0, 1, 0, 1},
    };
    scheduler.Record([barrier](vk::CommandBuffer cmdbuf) {
        cmdbuf.pipelineBarrier2({.imageMemoryBarrierCount = 1, .pImageMemoryBarriers = &barrier});
    });
}

void EffectMiddle::DrawBackdrop(vk::DescriptorImageInfo depth, Picture Scene::*kept, const Picture& target,
                                bool color, const Scene* before) {
    const Scene& now = Now();
    Barrier(now.*kept, vk::ImageAspectFlagBits::eColor, false);
    Barrier(target, DepthAspects(), false);
    const Scene& other = before ? *before : now;
    const BackdropPush push{{other.jitter[0] - now.jitter[0], other.jitter[1] - now.jitter[1]},
                            Part(), before ? 1u : 0u};
    // Without a frame before, its places hold this one's: the shader does not read them.
    const std::array views{depth.imageView, before ? *(other.*kept).view : depth.imageView,
                           *now.motion.view, *other.motion.view,
                           *now.color.view, *other.color.view, *ways.view};
    if (color) {
        Barrier(ways, vk::ImageAspectFlagBits::eColor, false);
        scheduler.Record([views, push, to = *ways.view, depth_layout = depth.imageLayout,
                          other_layout = before ? vk::ImageLayout::eGeneral : depth.imageLayout, handle = *search_pipeline,
                          layout = *search_layout, w = (width + 15) / 16, h = (height + 15) / 16](vk::CommandBuffer cmdbuf) {
            constexpr auto General = vk::ImageLayout::eGeneral;
            const std::array<vk::DescriptorImageInfo, 5> infos{{{{}, views[0], depth_layout}, {{}, views[1], other_layout},
                                                                {{}, views[2], General}, {{}, views[3], General},
                                                                {{}, to, General}}};
            std::array<vk::WriteDescriptorSet, 3> writes;
            for (u32 i = 0; i < writes.size(); ++i) {
                writes[i] = {.dstBinding = i, .descriptorCount = i < 2 ? 2u : 1u,
                             .descriptorType = i < 2 ? vk::DescriptorType::eSampledImage : vk::DescriptorType::eStorageImage,
                             .pImageInfo = &infos[i * 2]};
            }
            cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, handle);
            cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eCompute, layout, 0, writes);
            cmdbuf.pushConstants(layout, vk::ShaderStageFlagBits::eCompute, 0, sizeof(push), &push);
            cmdbuf.dispatch(w, h, 1);
        });
        Barrier(ways, vk::ImageAspectFlagBits::eColor, true);
    }
    scheduler.Record([w = width, h = height, target = color ? *middle.view : vk::ImageView{},
                      kept = *(now.*kept).view, target_depth = *target.view, stencil = HasStencil(depth_format),
                      views, push, depth_layout = depth.imageLayout,
                      other_layout = before ? vk::ImageLayout::eGeneral : depth.imageLayout,
                      handle = color ? *pipeline : *copy_pipeline, layout = *pipeline_layout](vk::CommandBuffer cmdbuf) {
        std::array<vk::RenderingAttachmentInfo, 2> colors{};
        colors.fill({.imageLayout = vk::ImageLayout::eGeneral,
                     .loadOp = vk::AttachmentLoadOp::eDontCare,
                     .storeOp = vk::AttachmentStoreOp::eStore});
        colors[0].imageView = target;
        colors[1].imageView = kept;
        const vk::RenderingAttachmentInfo depth_target{.imageView = target_depth,
                                                       .imageLayout = vk::ImageLayout::eGeneral,
                                                       .loadOp = vk::AttachmentLoadOp::eClear,
                                                       .storeOp = vk::AttachmentStoreOp::eStore,
                                                       .clearValue = {.depthStencil = {1.0f, 0}}};
        cmdbuf.beginRendering({.renderArea = {{0, 0}, {w, h}}, .layerCount = 1,
                               .colorAttachmentCount = 2, .pColorAttachments = colors.data(),
                               .pDepthAttachment = &depth_target,
                               .pStencilAttachment = stencil ? &depth_target : nullptr});
        std::array<vk::DescriptorImageInfo, 7> infos;
        std::array<vk::WriteDescriptorSet, 4> writes;
        for (u32 i = 0; i < infos.size(); ++i) {
            infos[i] = {{}, views[i], vk::ImageLayout::eGeneral};
        }
        infos[0].imageLayout = depth_layout;
        infos[1].imageLayout = other_layout;
        for (u32 i = 0; i < writes.size(); ++i) {
            writes[i] = {.dstBinding = i, .descriptorCount = i < 3 ? 2u : 1u,
                         .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &infos[i * 2]};
        }
        cmdbuf.bindPipeline(vk::PipelineBindPoint::eGraphics, handle);
        cmdbuf.setViewportWithCount(vk::Viewport{0.0f, 0.0f, float(w), float(h), 0.0f, 1.0f});
        cmdbuf.setScissorWithCount(vk::Rect2D{{0, 0}, {w, h}});
        cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eGraphics, layout, 0, writes);
        cmdbuf.pushConstants(layout, vk::ShaderStageFlagBits::eFragment, 0, sizeof(push), &push);
        cmdbuf.draw(3, 1, 0, 0);
        cmdbuf.endRendering();
    });
    Barrier(now.*kept, vk::ImageAspectFlagBits::eColor, true);
    Barrier(target, DepthAspects(), true);
}

void EffectMiddle::End(const Source& scene) {
    if (scene.width == width && scene.height == height) {
        Copy(scene, vk::Image(Now().effects.image), true);
        Now().drawn = true;
    }
}

void EffectMiddle::Copy(const Source& from, vk::Image to, bool halve) {
    scheduler.EndRendering();
    scheduler.Record([from, to, halve](vk::CommandBuffer cmdbuf) {
        vk::ImageMemoryBarrier2 barrier{
            .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
            .srcAccessMask = vk::AccessFlagBits2::eNone,
            .dstStageMask = vk::PipelineStageFlagBits2::eTransfer,
            .dstAccessMask = vk::AccessFlagBits2::eTransferWrite,
            .oldLayout = vk::ImageLayout::eUndefined,
            .newLayout = vk::ImageLayout::eGeneral,
            .image = to,
            .subresourceRange = {vk::ImageAspectFlagBits::eColor, 0, 1, 0, 1},
        };
        cmdbuf.pipelineBarrier2({.imageMemoryBarrierCount = 1, .pImageMemoryBarriers = &barrier});
        const vk::ImageSubresourceLayers whole{vk::ImageAspectFlagBits::eColor, 0, 0, 1};
        if (halve) {
            const vk::ImageBlit region{
                .srcSubresource = whole,
                .srcOffsets = std::array{vk::Offset3D{}, vk::Offset3D{s32(from.width), s32(from.height), 1}},
                .dstSubresource = whole,
                .dstOffsets = std::array{vk::Offset3D{}, vk::Offset3D{s32(from.width + 1) / 2, s32(from.height + 1) / 2, 1}}};
            cmdbuf.blitImage(from.image, from.layout, to, vk::ImageLayout::eGeneral, region, vk::Filter::eLinear);
        } else {
            cmdbuf.copyImage(from.image, from.layout, to, vk::ImageLayout::eGeneral,
                             vk::ImageCopy{.srcSubresource = whole, .dstSubresource = whole,
                                           .extent = {from.width, from.height, 1}});
        }
        barrier.srcStageMask = vk::PipelineStageFlagBits2::eTransfer;
        barrier.srcAccessMask = vk::AccessFlagBits2::eTransferWrite;
        barrier.dstStageMask = vk::PipelineStageFlagBits2::eAllCommands;
        barrier.dstAccessMask = vk::AccessFlagBits2::eMemoryRead | vk::AccessFlagBits2::eMemoryWrite;
        barrier.oldLayout = vk::ImageLayout::eGeneral;
        cmdbuf.pipelineBarrier2({.imageMemoryBarrierCount = 1, .pImageMemoryBarriers = &barrier});
    });
}

std::optional<EffectMiddle::Vertices> EffectMiddle::Place(const Effects::History::Key& key,
                                                          std::span<const AmdGpu::Buffer> streams,
                                                          u32 first, u32 count,
                                                          const Effects::Affine& view, bool with_more) {
    if (streams.empty() || !count) {
        return std::nullopt;
    }
    VAddr base = streams[0].base_address;
    for (const auto& stream : streams) {
        if (stream.GetStride() != streams[0].GetStride()) {
            return std::nullopt;
        }
        base = std::min(base, VAddr(stream.base_address));
    }
    const auto* layout = Effects::FindLayout(key.vertex_shader);
    const vk::DeviceSize bytes = vk::DeviceSize(count) * streams[0].GetStride();
    if (!layout || layout->stride != streams[0].GetStride() || used + bytes > SlotBytes) {
        return std::nullopt;
    }
    const vk::DeviceSize at = (frame % Slots) * SlotBytes + used;
    staging.resize(bytes / 4);
    history.Middle(key, *layout, reinterpret_cast<const u32*>(base + u64(first) * layout->stride),
                   count, view, staging.data());
    std::memcpy(mapped + at, staging.data(), bytes);
    const auto leaving = history.Leaving();
    const bool room = with_more && used + bytes + leaving.size_bytes() <= SlotBytes;
    if (room) {
        std::memcpy(mapped + at + bytes, leaving.data(), leaving.size_bytes());
    }
    const u32 more = room ? u32(leaving.size_bytes() / layout->stride) : 0;
    used += (bytes + more * layout->stride + 63) & ~vk::DeviceSize{63};
    ticks[frame % Slots] = scheduler.CurrentTick();
    return Vertices{buffer, at, base + u64(first) * layout->stride, more};
}

bool EffectMiddle::PlaceMesh(Effects::Constants::Key key, std::span<const Block> blocks) {
    staging.clear();
    vk::DeviceSize bytes = 0;
    for (const auto& block : blocks) {
        if (key.bone == Effects::Constants::NoBone && block.bytes % 48 == 0 &&
            Motion::ClassifyBuffer(block.bytes) != Motion::BufferRole::Other) {
            key.bone = u32(staging.size());
        }
        staging.insert(staging.end(), block.words, block.words + block.bytes / 4);
        bytes += block.bytes + 512; // aligned
    }
    key.words = u32(staging.size());
    if (staging.empty() || used + bytes > SlotBytes || !constants.Middle(key, staging.data())) {
        return false;
    }
    const u32* from = staging.data();
    for (const auto& block : blocks) {
        used = (used + 255) & ~vk::DeviceSize{255};
        const vk::DeviceSize at = (frame % Slots) * SlotBytes + used;
        std::memcpy(mapped + at + block.adjust, from, block.bytes);
        *block.info = vk::DescriptorBufferInfo{buffer, at, block.adjust + block.bytes};
        used += block.adjust + block.bytes;
        from += block.bytes / 4;
    }
    used = (used + 63) & ~vk::DeviceSize{63};
    ticks[frame % Slots] = scheduler.CurrentTick();
    return true;
}

} // namespace Vulkan
