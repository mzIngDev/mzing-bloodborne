// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: puts the effects drawn half way between two frames (EffectMiddle) into the frame FSR 3.1
// generated between them (shaders/effect_picture.comp).
#pragma once

#include <array>
#include <functional>
#include <initializer_list>

#include "video_core/texture_cache/image.h"
#include "video_core/renderer_vulkan/vk_common.h"

typedef struct VmaAllocation_T* VmaAllocation;

namespace Vulkan {

class EffectMiddle;
class Instance;
class Scheduler;

class EffectPicture {
public:
    /// `shared` completes the creation of an image the generation's queue reads.
    EffectPicture(const Instance& instance, Scheduler& scheduler,
                  std::function<vk::ImageCreateInfo(vk::ImageCreateInfo)> shared);
    ~EffectPicture();

    /// The game's queue, once the frame is finished but for its UI (`shown`, General layout): the
    /// middle as this frame shows it, into set `slot`. False: there is none this frame.
    /// `idle` waits for everything that reads the images, before they are made anew.
    bool Prepare(const EffectMiddle& middle, vk::ImageView shown, u32 width, u32 height, u32 slot,
                 const std::function<void()>& idle);
    /// The generation's queue: into the generated frame `out` (all General layout). `with_ui` and
    /// `without_ui`: the real frame after it.
    void Compose(vk::CommandBuffer cmdbuf, u32 slot, vk::ImageView out, vk::ImageView with_ui,
                 vk::ImageView without_ui);

private:
    struct Push { ///< effect_picture.comp
        std::array<float, 2> jitter, shift, size;
        float part;
    };
    struct Picture {
        VideoCore::UniqueImage image;
        vk::UniqueImageView view;
    };
    bool EnsurePipelines();
    void Create(Picture& picture, vk::Format format, u32 width, u32 height);
    void Dispatch(vk::CommandBuffer cmdbuf, u32 pass, std::initializer_list<vk::ImageView> read,
                  vk::ImageView write, const Push& push, u32 width, u32 height) const;

    const Instance& instance;
    Scheduler& scheduler;
    std::function<vk::ImageCreateInfo(vk::ImageCreateInfo)> shared;
    std::array<Picture, 2> pictures;
    std::array<Push, 2> pushes{};
    std::array<Picture, 2> low; ///< an eighth of the frame, before and after the blur
    Picture change;             ///< half the scene's size: how much its effects change
    /// Likewise: what the effects add to the scene of a frame, by its number.
    struct Added : Picture {
        u64 frame = ~0ull;
    };
    std::array<Added, 3> added;
    u32 scene_w = 0, scene_h = 0, shown_w = 0, shown_h = 0;
    vk::UniqueSampler sampler;
    vk::UniqueDescriptorSetLayout set_layout;
    vk::UniquePipelineLayout layout;
    std::array<vk::UniquePipeline, 8> pipelines;
    vk::Buffer curve{};
    VmaAllocation curve_allocation{};
};

} // namespace Vulkan
