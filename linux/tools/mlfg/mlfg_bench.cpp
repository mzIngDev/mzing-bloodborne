// SPDX-FileCopyrightText: Copyright 2026 mzing contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// Runs a recipe of recipe.py (AMD's ML frame generation as Vulkan passes) with no window, and times it.
//
//     mlfg_bench <recipe dir> [--fsr3] [--input dir] [--dump dir] [--repeat N] [--passes file.csv]
//                [--trace file, with a recipe of trace_recipe.py]
//
// --input: color<F>.bin, depth<F>.bin, motion<F>.bin per recorded frame F (raw texels; the recipe's
// sizes and formats). --dump: output<F>.bin after each. --repeat: the last frame N times more, timed
// as a whole. --fsr3: the port's own FSR 3.1 frame generation instead, with the recipe's images and
// sizes (built with MLFG_FSR3, build_bench.sh). --waits, only for the times (the picture would be wrong):
// "all" waits for every kind of work between passes, "margins" does not wait before the passes that
// clear a layer's margin, "none" never waits: what the waits cost. --passes: then each pass alone (with a wait after each, so their sum is larger).
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
#include <vulkan/vulkan.h>
#ifdef MLFG_FSR3
#include "ffx_vk_portable.h"
#include "upscale/ffx_shaders.h"
extern "C" bool (*ffxVkShaderOverride)(uint32_t, uint32_t, uint32_t, const uint32_t**, size_t*);
extern "C" bool ffxVkGameMotionOnly;
extern "C" void (*ffxVkJobMark)(uint32_t, uint32_t, uint32_t);
#endif

#define VK(x) do { VkResult r_ = (x); if (r_ != VK_SUCCESS) { \
    std::fprintf(stderr, "%s:%d: %s = %d\n", __FILE__, __LINE__, #x, r_); std::exit(1); } } while (0)

namespace {

// The time between two input frames, for --fsr3 (MLFG_FRAME_MS, 33.3 for 30 FPS).
const float kFrameMs = std::getenv("MLFG_FRAME_MS") ? std::atof(std::getenv("MLFG_FRAME_MS")) : 16.6f;

struct Resource {
    VkBuffer buffer{};
    VkDeviceSize size{};
    void* mapped{};
    VkImage image{};
    VkFormat format{};
    uint32_t w{}, h{}, texel{};
    std::map<VkFormat, VkImageView> views;
};
struct Shader {
    VkPipeline pipeline{};
    VkPipelineLayout layout{};
    std::vector<std::pair<uint32_t, std::string>> bindings;
};
struct Step {
    enum { Pass, Copy, Blit, Clear, Wait, Fsr3 } kind;
    std::string name; // shader, or the target
    std::string from;
    uint32_t groups[3];
    std::map<uint32_t, std::string> bound;
};

VkInstance instance;
VkPhysicalDevice gpu;
VkDevice device;
VkQueue queue;
VkCommandBuffer cmd;
VkSampler sampler;
VkPhysicalDeviceMemoryProperties memory;
PFN_vkCmdPushDescriptorSetKHR push;
std::map<std::string, Resource> resources;
std::map<std::string, Shader> shaders;
std::map<std::string, std::string> named; ///< color, depth, motion, output

std::vector<char> ReadFile(const std::string& path, bool needed = true) {
    std::ifstream f(path, std::ios::binary);
    if (!f) {
        if (needed) { std::fprintf(stderr, "cannot read %s\n", path.c_str()); std::exit(1); }
        return {};
    }
    return {std::istreambuf_iterator<char>(f), {}};
}

VkDeviceMemory Allocate(VkMemoryRequirements req, VkMemoryPropertyFlags flags) {
    for (uint32_t i = 0; i < memory.memoryTypeCount; ++i) {
        if (!(req.memoryTypeBits >> i & 1) || (memory.memoryTypes[i].propertyFlags & flags) != flags) continue;
        VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, nullptr, req.size, i};
        VkDeviceMemory m;
        VK(vkAllocateMemory(device, &info, nullptr, &m));
        return m;
    }
    std::fprintf(stderr, "no memory type\n");
    std::exit(1);
}

Resource MakeBuffer(VkDeviceSize size, bool host) {
    Resource r;
    r.size = size;
    VkBufferCreateInfo info{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    info.size = size;
    info.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT | VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT |
                 VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT;
    VK(vkCreateBuffer(device, &info, nullptr, &r.buffer));
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(device, r.buffer, &req);
    const VkDeviceMemory m = Allocate(req, host ? VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT
                                                : VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    VK(vkBindBufferMemory(device, r.buffer, m, 0));
    if (host) VK(vkMapMemory(device, m, 0, VK_WHOLE_SIZE, 0, &r.mapped));
    return r;
}

Resource MakeImage(uint32_t w, uint32_t h, int dxgi) {
    static const std::map<int, std::pair<VkFormat, uint32_t>> formats{
        {28, {VK_FORMAT_R8G8B8A8_UNORM, 4}}, {34, {VK_FORMAT_R16G16_SFLOAT, 4}}, {41, {VK_FORMAT_R32_SFLOAT, 4}},
        {17, {VK_FORMAT_R32G32_UINT, 8}}, {49, {VK_FORMAT_R8G8_UNORM, 2}}};
    Resource r;
    r.w = w;
    r.h = h;
    std::tie(r.format, r.texel) = formats.at(dxgi);
    VkImageCreateInfo info{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    info.flags = VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT;
    info.imageType = VK_IMAGE_TYPE_2D;
    info.format = r.format;
    info.extent = {w, h, 1};
    info.mipLevels = info.arrayLayers = 1;
    info.samples = VK_SAMPLE_COUNT_1_BIT;
    info.usage = VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT |
                 VK_IMAGE_USAGE_TRANSFER_DST_BIT;
    VK(vkCreateImage(device, &info, nullptr, &r.image));
    VkMemoryRequirements req;
    vkGetImageMemoryRequirements(device, r.image, &req);
    VK(vkBindImageMemory(device, r.image, Allocate(req, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT), 0));
    return r;
}

VkImageView View(Resource& r, bool wide) {
    const VkFormat format = wide ? VK_FORMAT_R64_UINT : r.format;
    VkImageView& view = r.views[format];
    if (!view) {
        VkImageViewCreateInfo info{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
        info.image = r.image;
        info.viewType = VK_IMAGE_VIEW_TYPE_2D;
        info.format = format;
        info.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
        VK(vkCreateImageView(device, &info, nullptr, &view));
    }
    return view;
}

void Begin() {
    VkCommandBufferBeginInfo info{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VK(vkBeginCommandBuffer(cmd, &info));
}

void Submit() {
    VK(vkEndCommandBuffer(cmd));
    VkSubmitInfo info{VK_STRUCTURE_TYPE_SUBMIT_INFO};
    info.commandBufferCount = 1;
    info.pCommandBuffers = &cmd;
    VK(vkQueueSubmit(queue, 1, &info, VK_NULL_HANDLE));
    VK(vkQueueWaitIdle(queue));
}

/// Between two passes only the shaders' caches need care; around copies and clears, everything.
void Barrier(bool passes = false) {
    VkMemoryBarrier b{VK_STRUCTURE_TYPE_MEMORY_BARRIER, nullptr, VK_ACCESS_MEMORY_WRITE_BIT,
                      VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT};
    VkPipelineStageFlags stages = VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT | VK_PIPELINE_STAGE_TRANSFER_BIT;
    if (passes) {
        b.srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT;
        b.dstAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT;
        stages = VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT;
    }
    vkCmdPipelineBarrier(cmd, stages, stages, 0, 1, &b, 0, nullptr, 0, nullptr);
}

/// Copies between an image and a mapped buffer, or two images.
void CopyImage(Resource& image, Resource& buffer, bool upload) {
    VkBufferImageCopy c{};
    c.imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
    c.imageExtent = {image.w, image.h, 1};
    if (upload) vkCmdCopyBufferToImage(cmd, buffer.buffer, image.image, VK_IMAGE_LAYOUT_GENERAL, 1, &c);
    else vkCmdCopyImageToBuffer(cmd, image.image, VK_IMAGE_LAYOUT_GENERAL, buffer.buffer, 1, &c);
}

#ifdef MLFG_FSR3
FfxVkPortableFrameGenerationContext* fsr3 = nullptr;

std::map<uint32_t, std::vector<uint32_t>> own_passes;
bool (*port_shaders)(uint32_t, uint32_t, uint32_t, const uint32_t**, size_t*) = nullptr;

/// MLFG_FI_PASSES="6=file.spv 3=...": other interpolation passes (FfxFrameInterpolationPass) in place of the
/// port's, to compare them.
void UseOwnPasses(const char* list) {
    std::istringstream in(list);
    for (std::string item; in >> item;) {
        const auto code = ReadFile(item.substr(item.find('=') + 1));
        auto& words = own_passes[uint32_t(std::stoul(item))];
        words.resize(code.size() / 4);
        std::memcpy(words.data(), code.data(), words.size() * 4);
    }
    port_shaders = ffxVkShaderOverride;
    ffxVkShaderOverride = [](uint32_t effect, uint32_t pass, uint32_t options, const uint32_t** words, size_t* size) {
        const auto own = own_passes.find(pass);
        if (effect != 18 || own == own_passes.end()) return port_shaders && port_shaders(effect, pass, options, words, size);
        *words = own->second.data();
        *size = own->second.size() * 4;
        return true;
    };
}

void Check(FfxVkPortableResult result, const char* what) {
    if (result == FFX_VK_PORTABLE_OK) return;
    std::fprintf(stderr, "FSR 3.1: %s failed (%d)\n", what, int(result));
    std::exit(1);
}

/// As gpu/upscale/vk_frame_generation.cpp calls it (BuildFsr, RecordJob), with scene.py's camera.
void RecordFsr3() {
    static uint64_t id = 0;
    const auto describe = [&](const char* role, FfxVkPortableResourceState state) {
        const Resource& r = resources.at(named.at(role));
        FfxVkPortableImage out{};
        out.structSize = sizeof(out);
        out.image = r.image;
        out.format = r.format;
        out.extent = {r.w, r.h};
        out.mipCount = out.arrayLayers = 1;
        out.usage = VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_STORAGE_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT |
                    VK_IMAGE_USAGE_TRANSFER_DST_BIT;
        out.aspect = VK_IMAGE_ASPECT_COLOR_BIT;
        out.state = state;
        return out;
    };
    const Resource &output = resources.at(named.at("output")), &depth = resources.at(named.at("depth"));
    if (!fsr3) {
        FfxShaders::Install();
        if (const char* path = std::getenv("MLFG_FI_PASSES")) UseOwnPasses(path);
        if (const char* only = std::getenv("MLFG_GAME_MOTION")) ffxVkGameMotionOnly = *only == '1';
        FfxVkPortableDeviceInfo info{};
        info.structSize = sizeof(info);
        info.instance = instance;
        info.physicalDevice = gpu;
        info.device = device;
        info.getDeviceProcAddr = vkGetDeviceProcAddr;
        info.queue = queue;
        info.shaderFloat16Enabled = info.subgroupSizeControlEnabled = VK_TRUE;
        info.synchronization2Enabled = info.shaderStorageImageWriteWithoutFormatEnabled = VK_TRUE;
        FfxVkPortableFrameGenerationCreateInfo create{};
        create.structSize = sizeof(create);
        create.maxRenderSize = {depth.w, depth.h};
        create.displaySize = {output.w, output.h};
        create.interpolationSourceFormat = create.outputFormat = output.format;
        Check(ffxVkPortableFrameGenerationContextCreate(&info, &create, &fsr3), "the context");
    }
    FfxVkPortableFrameGenerationPrepareInfo prepare{};
    prepare.structSize = sizeof(prepare);
    prepare.commandBuffer = cmd;
    prepare.depth = describe("depth", FFX_VK_PORTABLE_RESOURCE_STATE_GENERIC_READ);
    prepare.motionVectors = describe("motion", FFX_VK_PORTABLE_RESOURCE_STATE_GENERIC_READ);
    prepare.renderSize = {depth.w, depth.h};
    prepare.motionVectorScale = {1.0f, 1.0f};
    prepare.frameTimeMilliseconds = kFrameMs;
    prepare.cameraNear = 0.05f;
    prepare.cameraFar = 3000.0f;
    prepare.cameraVerticalFovRadians = 0.75f;
    prepare.viewSpaceToMeters = prepare.maxLuminance = 1.0f;
    prepare.transferFunction = FFX_VK_PORTABLE_TRANSFER_FUNCTION_SRGB;
    // scene.py's pan as the camera's movement, as in fgcap.c.
    const float away = 2 * 9.967f * std::tan(0.375f) / float(output.h);
    prepare.cameraPosition = {24 * away * float(id), -6 * away * float(id), 0};
    prepare.cameraUp = {0, 1, 0};
    prepare.cameraRight = {1, 0, 0};
    prepare.cameraForward = {0, 0, 1};
    static std::ifstream cameras(std::getenv("MLFG_CAMERAS") ? std::getenv("MLFG_CAMERAS") : "");
    bool restart = id == 0;
    if (float v[17]; cameras.is_open()) { // a game's cameras (game_scene.py), as in fgcap.c
        for (float& x : v) if (!(cameras >> x)) break;
        if (cameras) {
            restart = v[0] != 0;
            prepare.jitterOffset = {v[1] * float(depth.w), v[2] * float(depth.h)};
            prepare.cameraNear = v[3];
            prepare.cameraVerticalFovRadians = v[4];
            prepare.cameraPosition = {v[5], v[6], v[7]};
            prepare.cameraUp = {v[8], v[9], v[10]};
            prepare.cameraRight = {v[11], v[12], v[13]};
            prepare.cameraForward = {v[14], v[15], v[16]};
        }
    }
    prepare.reset = restart;
    prepare.frameId = id;
    FfxVkPortableFrameGenerationDispatchInfo dispatch{};
    dispatch.structSize = sizeof(dispatch);
    dispatch.commandBuffer = cmd;
    dispatch.currentColor = describe("color", FFX_VK_PORTABLE_RESOURCE_STATE_GENERIC_READ);
    dispatch.hudlessColor.structSize = dispatch.distortionField.structSize = sizeof(FfxVkPortableImage);
    // MLFG_HUD=1: the frame with a HUD beside the one without (pieces of the frame laid elsewhere).
    static const bool hud = std::getenv("MLFG_HUD") != nullptr;
    if (hud) {
        const Resource& color = resources.at(named.at("color"));
        static Resource with = MakeImage(color.w, color.h, 28);
        VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        b.dstAccessMask = VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT;
        b.newLayout = VK_IMAGE_LAYOUT_GENERAL;
        b.srcQueueFamilyIndex = b.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        b.image = with.image;
        b.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
        vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, 0, 0, nullptr, 0,
                             nullptr, 1, &b);
        VkImageCopy whole{}, piece{};
        whole.srcSubresource = whole.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        whole.extent = {color.w, color.h, 1};
        piece = whole;
        piece.srcOffset = {int32_t(color.w / 2), int32_t(color.h / 2), 0};
        piece.dstOffset = {int32_t(color.w / 20), int32_t(color.h / 20), 0};
        piece.extent = {color.w / 4, color.h / 6, 1};
        vkCmdCopyImage(cmd, color.image, VK_IMAGE_LAYOUT_GENERAL, with.image, VK_IMAGE_LAYOUT_GENERAL, 1, &whole);
        Barrier();
        vkCmdCopyImage(cmd, color.image, VK_IMAGE_LAYOUT_GENERAL, with.image, VK_IMAGE_LAYOUT_GENERAL, 1, &piece);
        Barrier();
        dispatch.hudlessColor = dispatch.currentColor;
        dispatch.currentColor.image = with.image;
    }
    dispatch.output = describe("output", FFX_VK_PORTABLE_RESOURCE_STATE_UNORDERED_ACCESS);
    dispatch.displaySize = {output.w, output.h};
    dispatch.interpolationRect = {0, 0, output.w, output.h};
    dispatch.frameTimeMilliseconds = kFrameMs;
    dispatch.cameraNear = prepare.cameraNear;
    dispatch.cameraFar = 3000.0f;
    dispatch.cameraVerticalFovRadians = prepare.cameraVerticalFovRadians;
    dispatch.viewSpaceToMeters = dispatch.maxLuminance = 1.0f;
    dispatch.transferFunction = FFX_VK_PORTABLE_TRANSFER_FUNCTION_SRGB;
    dispatch.reset = restart;
    dispatch.frameId = id++;
    Check(ffxVkPortableFrameGenerationContextPrepare(fsr3, &prepare, hud ? &dispatch.hudlessColor : &dispatch.currentColor), "prepare");
    Check(ffxVkPortableFrameGenerationContextRecordDispatch(fsr3, &dispatch), "dispatch");
}
#endif

void Record(const Step& step) {
#ifdef MLFG_FSR3
    if (step.kind == Step::Fsr3) return RecordFsr3();
#endif
    if (step.kind == Step::Copy) {
        VkImageCopy c{};
        c.srcSubresource = c.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        Resource& to = resources.at(step.name);
        c.extent = {to.w, to.h, 1};
        vkCmdCopyImage(cmd, resources.at(step.from).image, VK_IMAGE_LAYOUT_GENERAL, to.image, VK_IMAGE_LAYOUT_GENERAL, 1, &c);
        return;
    }
    if (step.kind == Step::Blit) {
        const Resource &to = resources.at(step.name), &from = resources.at(step.from);
        VkImageBlit b{};
        b.srcSubresource = b.dstSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1};
        b.srcOffsets[1] = {int32_t(from.w), int32_t(from.h), 1};
        b.dstOffsets[1] = {int32_t(to.w), int32_t(to.h), 1};
        vkCmdBlitImage(cmd, from.image, VK_IMAGE_LAYOUT_GENERAL, to.image, VK_IMAGE_LAYOUT_GENERAL, 1, &b, VK_FILTER_LINEAR);
        return;
    }
    if (step.kind == Step::Clear) {
        const VkClearColorValue zero{};
        const VkImageSubresourceRange all{VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
        vkCmdClearColorImage(cmd, resources.at(step.name).image, VK_IMAGE_LAYOUT_GENERAL, &zero, 1, &all);
        return;
    }
    const Shader& shader = shaders.at(step.name);
    VkDescriptorBufferInfo buffers[16];
    VkDescriptorImageInfo images[16];
    VkWriteDescriptorSet writes[16];
    uint32_t n = 0;
    for (const auto& [binding, kind] : shader.bindings) {
        VkWriteDescriptorSet& w = writes[n];
        w = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};
        w.dstBinding = binding;
        w.descriptorCount = 1;
        w.pBufferInfo = &buffers[n];
        w.pImageInfo = &images[n];
        if (kind == "sampler") {
            w.descriptorType = VK_DESCRIPTOR_TYPE_SAMPLER;
            images[n] = {sampler, VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED};
        } else {
            Resource& r = resources.at(step.bound.at(binding));
            if (r.buffer) {
                w.descriptorType = kind == "uniform" ? VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER : VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
                buffers[n] = {r.buffer, 0, VK_WHOLE_SIZE};
            } else {
                w.descriptorType = binding >= 32 ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
                images[n] = {VK_NULL_HANDLE, View(r, kind == "image64"), VK_IMAGE_LAYOUT_GENERAL};
            }
        }
        ++n;
    }
    vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, shader.pipeline);
    push(cmd, VK_PIPELINE_BIND_POINT_COMPUTE, shader.layout, 0, n, writes);
    vkCmdDispatch(cmd, step.groups[0], step.groups[1], step.groups[2]);
}

void MakeShader(const std::string& dir, const std::string& name, bool subgroup32, Shader& s) {
    std::vector<VkDescriptorSetLayoutBinding> layout;
    for (const auto& [binding, kind] : s.bindings) {
        const VkDescriptorType type = kind == "sampler" ? VK_DESCRIPTOR_TYPE_SAMPLER
                                      : kind == "uniform" ? VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER
                                      : kind == "buffer" ? VK_DESCRIPTOR_TYPE_STORAGE_BUFFER
                                      : binding >= 32 ? VK_DESCRIPTOR_TYPE_STORAGE_IMAGE : VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
        layout.push_back({binding, type, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr});
    }
    VkDescriptorSetLayoutCreateInfo set_info{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, nullptr,
        VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR, uint32_t(layout.size()), layout.data()};
    VkDescriptorSetLayout set;
    VK(vkCreateDescriptorSetLayout(device, &set_info, nullptr, &set));
    VkPipelineLayoutCreateInfo layout_info{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
    layout_info.setLayoutCount = 1;
    layout_info.pSetLayouts = &set;
    VK(vkCreatePipelineLayout(device, &layout_info, nullptr, &s.layout));
    const auto code = ReadFile(dir + "/shaders/" + name + ".spv");
    VkShaderModuleCreateInfo module_info{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
    module_info.codeSize = code.size();
    module_info.pCode = reinterpret_cast<const uint32_t*>(code.data());
    VkPipelineShaderStageRequiredSubgroupSizeCreateInfo size{
        VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_REQUIRED_SUBGROUP_SIZE_CREATE_INFO, nullptr, 32};
    VkComputePipelineCreateInfo info{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
    info.layout = s.layout;
    info.stage = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO};
    info.stage.stage = VK_SHADER_STAGE_COMPUTE_BIT;
    info.stage.pName = "main";
    if (subgroup32) {
        info.stage.pNext = &size;
        info.stage.flags = VK_PIPELINE_SHADER_STAGE_CREATE_REQUIRE_FULL_SUBGROUPS_BIT;
    }
    VK(vkCreateShaderModule(device, &module_info, nullptr, &info.stage.module));
    VK(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &info, nullptr, &s.pipeline));
}

} // namespace

int main(int argc, char** argv) {
    std::string dir, input, dump, passes_file;
    int repeat = 0;
    std::string waits, trace;
    bool fsr3_mode = false;
    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        const auto next = [&] { return i + 1 < argc ? argv[++i] : ""; };
        if (a == "--input") input = next();
        else if (a == "--dump") dump = next();
        else if (a == "--repeat") repeat = std::atoi(next());
        else if (a == "--passes") passes_file = next();
        else if (a == "--trace") trace = next();
        else if (a == "--waits") waits = next();
        else if (a == "--fsr3") fsr3_mode = true;
        else dir = a;
    }
    if (dir.empty()) { std::fprintf(stderr, "usage: mlfg_bench <recipe dir> [options]\n"); return 1; }

    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.apiVersion = VK_API_VERSION_1_3;
    VkInstanceCreateInfo instance_info{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    instance_info.pApplicationInfo = &app;
    VK(vkCreateInstance(&instance_info, nullptr, &instance));
    uint32_t count = 16;
    VkPhysicalDevice gpus[16];
    vkEnumeratePhysicalDevices(instance, &count, gpus);
    if (!count) { std::fprintf(stderr, "no GPU\n"); return 1; }
    gpu = gpus[0]; // a discrete one first
    for (uint32_t i = count; i-- > 0;) {
        VkPhysicalDeviceProperties p;
        vkGetPhysicalDeviceProperties(gpus[i], &p);
        if (p.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU) gpu = gpus[i];
    }
    VkPhysicalDeviceDriverProperties driver{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
    VkPhysicalDeviceProperties2 properties{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, &driver};
    vkGetPhysicalDeviceProperties2(gpu, &properties);
    std::printf("gpu: %s\ndriver: %s %s\n", properties.properties.deviceName, driver.driverName, driver.driverInfo);
    vkGetPhysicalDeviceMemoryProperties(gpu, &memory);

    // Every feature the GPU has, on; the extensions the shaders can use.
    uint32_t extension_count = 0;
    vkEnumerateDeviceExtensionProperties(gpu, nullptr, &extension_count, nullptr);
    std::vector<VkExtensionProperties> extensions(extension_count);
    vkEnumerateDeviceExtensionProperties(gpu, nullptr, &extension_count, extensions.data());
    const auto has = [&](const char* name) {
        return std::any_of(extensions.begin(), extensions.end(),
                           [&](const auto& e) { return !std::strcmp(e.extensionName, name); });
    };
    VkPhysicalDeviceCooperativeMatrixFeaturesKHR matrix{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_COOPERATIVE_MATRIX_FEATURES_KHR};
    VkPhysicalDeviceShaderFloatControls2FeaturesKHR controls2{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT_CONTROLS_2_FEATURES_KHR};
    VkPhysicalDeviceShaderImageAtomicInt64FeaturesEXT atomic{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_IMAGE_ATOMIC_INT64_FEATURES_EXT};
    VkPhysicalDeviceShaderMixedFloatDotProductFeaturesVALVE mixed{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_MIXED_FLOAT_DOT_PRODUCT_FEATURES_VALVE, &atomic};
    VkPhysicalDeviceVulkan13Features v13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, &mixed};
    VkPhysicalDeviceVulkan12Features v12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, &v13};
    VkPhysicalDeviceVulkan11Features v11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, &v12};
    VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &v11};
    std::vector<const char*> enabled{VK_KHR_PUSH_DESCRIPTOR_EXTENSION_NAME, VK_EXT_SHADER_IMAGE_ATOMIC_INT64_EXTENSION_NAME,
                                     VK_VALVE_SHADER_MIXED_FLOAT_DOT_PRODUCT_EXTENSION_NAME, VK_AMD_SHADER_BALLOT_EXTENSION_NAME};
    void** tail = &atomic.pNext;
    if (has(VK_KHR_COOPERATIVE_MATRIX_EXTENSION_NAME)) {
        enabled.push_back(VK_KHR_COOPERATIVE_MATRIX_EXTENSION_NAME);
        *tail = &matrix;
        tail = &matrix.pNext;
    }
    if (has(VK_KHR_SHADER_FLOAT_CONTROLS_2_EXTENSION_NAME)) {
        enabled.push_back(VK_KHR_SHADER_FLOAT_CONTROLS_2_EXTENSION_NAME);
        *tail = &controls2;
    }
    vkGetPhysicalDeviceFeatures2(gpu, &features);
    features.features.robustBufferAccess = VK_FALSE;
    std::printf("cooperative matrices: %s\n", matrix.cooperativeMatrix ? "yes" : "no");
    const float priority = 1;
    VkDeviceQueueCreateInfo queue_info{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, nullptr, 0, 0, 1, &priority};
    VkDeviceCreateInfo device_info{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, &features};
    device_info.queueCreateInfoCount = 1;
    device_info.pQueueCreateInfos = &queue_info;
    device_info.enabledExtensionCount = uint32_t(enabled.size());
    device_info.ppEnabledExtensionNames = enabled.data();
    VK(vkCreateDevice(gpu, &device_info, nullptr, &device));
    vkGetDeviceQueue(device, 0, 0, &queue);
    push = reinterpret_cast<PFN_vkCmdPushDescriptorSetKHR>(vkGetDeviceProcAddr(device, "vkCmdPushDescriptorSetKHR"));
    VkCommandPoolCreateInfo pool_info{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, nullptr,
                                      VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, 0};
    VkCommandPool pool;
    VK(vkCreateCommandPool(device, &pool_info, nullptr, &pool));
    VkCommandBufferAllocateInfo cmd_info{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, nullptr, pool,
                                         VK_COMMAND_BUFFER_LEVEL_PRIMARY, 1};
    VK(vkAllocateCommandBuffers(device, &cmd_info, &cmd));
    // One sampler serves: the "nearest" one is not used by the recorded passes' code paths that
    // matter for size, and linear at texel centres is the same.
    VkSamplerCreateInfo sampler_info{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
    sampler_info.magFilter = sampler_info.minFilter = VK_FILTER_LINEAR;
    sampler_info.addressModeU = sampler_info.addressModeV = sampler_info.addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
    VK(vkCreateSampler(device, &sampler_info, nullptr, &sampler));

    std::vector<std::vector<Step>> frames;
    std::vector<std::pair<std::string, std::string>> data;
    std::vector<std::pair<std::string, bool>> building;
    std::ifstream recipe(dir + "/recipe.txt");
    if (!recipe) { std::fprintf(stderr, "no recipe.txt in %s\n", dir.c_str()); return 1; }
    for (std::string line; std::getline(recipe, line);) {
        std::istringstream in(line);
        std::string what, name;
        in >> what >> name;
        if (what == "buffer") {
            uint64_t size;
            in >> size;
            resources[name] = MakeBuffer((size + 3) & ~3ull, false);
        } else if (what == "image") {
            uint32_t w, h;
            int format;
            std::string role;
            in >> w >> h >> format >> role;
            resources[name] = MakeImage(w, h, format);
            named[role] = name;
        } else if (what == "data") {
            std::string file;
            in >> file;
            data.emplace_back(name, file);
        } else if (what == "shader") {
            int subgroup, n;
            in >> subgroup >> n;
            Shader& s = shaders[name];
            for (uint32_t binding; n-- > 0;) {
                std::string kind;
                in >> binding >> kind;
                s.bindings.emplace_back(binding, kind);
            }
            building.emplace_back(name, subgroup != 0);
        } else if (what == "wait") {
            frames.back().push_back({Step::Wait, "wait", {}, {}, {}});
        } else if (what == "mark") {
            if (name.rfind("frame", 0) == 0) frames.emplace_back();
        } else if (what == "copy" || what == "blit" || what == "clear") {
            Step s{what == "copy" ? Step::Copy : what == "blit" ? Step::Blit : Step::Clear, name, {}, {}, {}};
            in >> s.from;
            if (!frames.empty()) frames.back().push_back(s);
        } else if (what == "pass") {
            Step s{Step::Pass, name, {}, {}, {}};
            int n;
            in >> s.groups[0] >> s.groups[1] >> s.groups[2] >> n;
            for (uint32_t binding; n-- > 0;) {
                std::string r;
                in >> binding >> r;
                s.bound[binding] = r;
                if (r.rfind("data_", 0) == 0 && !resources.count(r)) {
                    const auto bytes = ReadFile(dir + "/" + r);
                    resources[r] = MakeBuffer(bytes.size(), true);
                    std::memcpy(resources[r].mapped, bytes.data(), bytes.size());
                }
            }
            frames.back().push_back(s);
        }
    }

    if (fsr3_mode) {
#ifdef MLFG_FSR3
        building.clear();
        for (auto& steps : frames) steps = {Step{Step::Fsr3, "fsr3", {}, {}, {}}};
#else
        std::fprintf(stderr, "built without FSR 3.1\n");
        return 1;
#endif
    }
    {
        std::atomic<size_t> next{0};
        std::vector<std::thread> threads;
        for (unsigned t = 0; t < std::max(1u, std::thread::hardware_concurrency()); ++t) {
            threads.emplace_back([&] {
                for (size_t i; (i = next++) < building.size();) {
                    const auto start = std::chrono::steady_clock::now();
                    MakeShader(dir, building[i].first, building[i].second, shaders.at(building[i].first));
                    const double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
                    if (s > 5) std::printf("slow to compile: %s, %.1f s\n", building[i].first.c_str(), s);
                }
            });
        }
        for (auto& t : threads) t.join();
    }

    Resource staging = MakeBuffer(64 << 20, true);
    Begin();
    for (auto& [name, r] : resources) {
        if (r.image) {
            VkImageMemoryBarrier b{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
            b.dstAccessMask = VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT;
            b.newLayout = VK_IMAGE_LAYOUT_GENERAL;
            b.srcQueueFamilyIndex = b.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
            b.image = r.image;
            b.subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1};
            vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, 0, 0,
                                 nullptr, 0, nullptr, 1, &b);
            Record({Step::Clear, name, {}, {}, {}});
        } else if (!r.mapped) {
            vkCmdFillBuffer(cmd, r.buffer, 0, VK_WHOLE_SIZE, 0);
        }
    }
    Submit();
    const auto upload = [&](const std::string& name, const std::vector<char>& bytes) {
        Resource& r = resources.at(name);
        const size_t need = r.image ? size_t(r.w) * r.h * r.texel : bytes.size();
        if (bytes.size() < need) { std::fprintf(stderr, "%s: %zu bytes, %zu needed\n", name.c_str(), bytes.size(), need); std::exit(1); }
        std::memcpy(staging.mapped, bytes.data(), need);
        Begin();
        if (r.image) CopyImage(r, staging, true);
        else {
            const VkBufferCopy c{0, 0, need};
            vkCmdCopyBuffer(cmd, staging.buffer, r.buffer, 1, &c);
        }
        Submit();
    };
    for (const auto& [name, file] : data) upload(name, ReadFile(dir + "/" + file));

    // With `wait` lines (schedule.py) only they wait; without, every step waits for the one before.
    const auto run = [&](const std::vector<Step>& steps, const auto& after) {
        const bool scheduled = std::any_of(steps.begin(), steps.end(), [](const Step& s) { return s.kind == Step::Wait; });
        const auto only_passes = [&](size_t i, int way) { // from i to the next wait that way
            for (; i < steps.size() && steps[i].kind != Step::Wait; i += size_t(way)) if (steps[i].kind != Step::Pass) return false;
            return true;
        };
        Barrier();
        for (size_t i = 0; i < steps.size(); ++i) {
            const Step& s = steps[i];
            if (s.kind == Step::Wait) {
                Barrier(only_passes(i - 1, -1) && only_passes(i + 1, 1));
            } else {
                if (!scheduled && i) {
                    const bool passes = s.kind == Step::Pass && steps[i - 1].kind == Step::Pass;
                    // The passes that only write a layer's margin: one row of groups.
                    const bool margin = passes && s.groups[1] == 1 && s.groups[2] == 1;
                    if (!(passes && waits == "none") && !(margin && waits == "margins")) Barrier(passes && waits != "all");
                }
                Record(s);
            }
            after();
        }
    };
    for (size_t f = 0; f < frames.size(); ++f) {
        if (!input.empty()) {
            for (const char* role : {"color", "depth", "motion"}) {
                upload(named.at(role), ReadFile(input + "/" + role + std::to_string(f) + ".bin"));
            }
        }
        Begin();
        run(frames[f], [] {});
        Barrier();
        Resource& output = resources.at(named.at("output"));
        CopyImage(output, staging, false);
        Submit();
        if (!dump.empty()) {
            std::ofstream(dump + "/output" + std::to_string(f) + ".bin", std::ios::binary)
                .write(static_cast<const char*>(staging.mapped), std::streamsize(output.w) * output.h * output.texel);
        }
    }

    if (!trace.empty()) {
        // The last frame again, pass by pass: the scratch dwords each reads (R) and writes (W), as ranges.
        std::ofstream list(trace);
        Resource& bits = resources.at("trace");
        const uint32_t half = uint32_t(bits.size / 8);
        const auto* words = static_cast<const uint32_t*>(staging.mapped);
        for (size_t p = 0; p < frames.back().size(); ++p) {
            const Step& s = frames.back()[p];
            Begin();
            vkCmdFillBuffer(cmd, bits.buffer, 0, VK_WHOLE_SIZE, 0);
            Barrier();
            Record(s);
            Barrier();
            const VkBufferCopy c{0, 0, bits.size};
            vkCmdCopyBuffer(cmd, bits.buffer, staging.buffer, 1, &c);
            Submit();
            for (uint32_t side = 0; side < 2; ++side) {
                const auto set = [&](uint32_t d) { return words[side * half + d / 32] >> (d % 32) & 1; };
                for (uint32_t d = 0; d < half * 32;) {
                    if (!words[side * half + d / 32]) { d = (d / 32 + 1) * 32; continue; }
                    if (!set(d)) { ++d; continue; }
                    const uint32_t from = d;
                    while (d < half * 32 && set(d)) ++d;
                    list << p << (side ? " W " : " R ") << from << ' ' << d << '\n';
                }
            }
        }
        return 0;
    }
    if (repeat <= 0) return 0;
    const auto& last = frames.back();
    const double period = properties.properties.limits.timestampPeriod / 1e6; // ms
    VkQueryPoolCreateInfo query_info{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
    query_info.queryType = VK_QUERY_TYPE_TIMESTAMP;
    query_info.queryCount = uint32_t(last.size()) + 1;
    VkQueryPool queries;
    VK(vkCreateQueryPool(device, &query_info, nullptr, &queries));
    Resource busy = MakeBuffer(64 << 20, false);
    const auto timed = [&](bool each) {
        // The GPU busy before the first timestamp: a short frame alone lets the clocks fall.
        Begin();
        for (int i = 0; i < 6; ++i) {
            vkCmdFillBuffer(cmd, busy.buffer, 0, VK_WHOLE_SIZE, uint32_t(i));
            Barrier();
        }
        vkCmdResetQueryPool(cmd, queries, 0, query_info.queryCount);
        vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, queries, 0);
        uint32_t n = 1;
        run(last, [&] { if (each) vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, queries, n++); });
        if (!each) vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, queries, n++);
        Submit();
        std::vector<uint64_t> t(n);
        VK(vkGetQueryPoolResults(device, queries, 0, n, n * 8, t.data(), 8, VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
        std::vector<double> ms;
        for (uint32_t i = 1; i < n; ++i) ms.push_back(double(t[i] - t[i - 1]) * period);
        return ms;
    };
    const auto median = [](std::vector<double> v) {
        std::sort(v.begin(), v.end());
        return v[v.size() / 2];
    };
    for (int i = 0; i < 20; ++i) timed(false); // the clocks go up
    std::vector<double> whole;
    for (int i = 0; i < repeat; ++i) whole.push_back(timed(false)[0]);
    std::printf("frame: median %.3f ms, min %.3f, max %.3f (%d runs)\n", median(whole),
                *std::min_element(whole.begin(), whole.end()), *std::max_element(whole.begin(), whole.end()), repeat);
#ifdef MLFG_FSR3
    if (!passes_file.empty() && fsr3_mode) {
        // FSR 3.1's dispatches, each up to the next one (its barriers and copies with the one before).
        static VkQueryPool marks;
        static std::vector<std::string> names;
        query_info.queryCount = 64;
        VK(vkCreateQueryPool(device, &query_info, nullptr, &marks));
        std::vector<std::vector<double>> each;
        for (int i = 0; i < repeat; ++i) {
            names.clear();
            Begin();
            for (int k = 0; k < 6; ++k) {
                vkCmdFillBuffer(cmd, busy.buffer, 0, VK_WHOLE_SIZE, uint32_t(k));
                Barrier();
            }
            vkCmdResetQueryPool(cmd, marks, 0, 64);
            ffxVkJobMark = [](uint32_t x, uint32_t y, uint32_t z) {
                vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, marks, uint32_t(names.size()));
                names.push_back(std::to_string(x) + "x" + std::to_string(y) + "x" + std::to_string(z));
            };
            run(last, [] {});
            ffxVkJobMark(0, 0, 0);
            ffxVkJobMark = nullptr;
            Submit();
            std::vector<uint64_t> t(names.size());
            VK(vkGetQueryPoolResults(device, marks, 0, uint32_t(t.size()), t.size() * 8, t.data(), 8, VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
            each.resize(t.size() - 1);
            for (size_t p = 0; p + 1 < t.size(); ++p) each[p].push_back(double(t[p + 1] - t[p]) * period);
        }
        std::ofstream csv(passes_file);
        csv << "step,groups,ms\n";
        for (size_t p = 0; p < each.size(); ++p) csv << p << ',' << names[p] << ',' << median(each[p]) << '\n';
        return 0;
    }
#endif
    if (!passes_file.empty()) {
        std::vector<std::vector<double>> each(last.size());
        for (int i = 0; i < repeat; ++i) {
            const auto t = timed(true);
            for (size_t p = 0; p < t.size(); ++p) each[p].push_back(t[p]);
        }
        std::ofstream csv(passes_file);
        csv << "step,kind,name,groups,ms\n";
        for (size_t p = 0; p < last.size(); ++p) {
            const Step& s = last[p];
            csv << p << ',' << (s.kind == Step::Pass ? "pass" : s.kind == Step::Copy ? "copy" : s.kind == Step::Blit ? "blit" : s.kind == Step::Wait ? "wait" : "clear") << ',' << s.name
                << ',' << s.groups[0] << 'x' << s.groups[1] << 'x' << s.groups[2] << ',' << median(each[p]) << '\n';
        }
    }
}
