// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the scene's effects half way between two game frames, for FSR 3.1 frame generation. No
// motion vectors fit flames and sparks: a mean of the two frames shows them twice. The game draws
// them one vertex a particle, so each of their draws is drawn once more, over a copy of the scene
// without effects, with every particle in the middle of its two places (effect_vertices.h).
#pragma once

#include <array>
#include <functional>
#include <initializer_list>
#include <optional>
#include <span>
#include <vector>

#include "video_core/amdgpu/resource.h"
#include "video_core/texture_cache/image.h"
#include "video_core/renderer_vulkan/effect_vertices.h"
#include "video_core/renderer_vulkan/vk_common.h"

namespace Vulkan {

class Instance;
class Scheduler;

class EffectMiddle {
public:
    EffectMiddle(const Instance& instance, Scheduler& scheduler);
    ~EffectMiddle();

    /// Chosen, with a frame generation that uses it.
    [[nodiscard]] static bool Wanted();

    void OnFrameStart();

    /// The scene's image (RGBA16F), ready to be copied from.
    struct Source {
        vk::Image image;
        vk::ImageLayout layout;
        u32 width, height;
    };
    /// Its depth, ready to be read by a shader (General layout).
    struct Depth {
        vk::ImageView view;
        vk::Format format;
    };
    /// The first effect of the frame is about to be drawn: keeps the scene without them, and moves
    /// it and its depth half way to the frame before. `motion(view)` records the motion vectors;
    /// `jitter`, the frame's, in pixels. False when that failed.
    bool Begin(const Source& scene, const Depth& depth, std::array<float, 2> jitter,
               const std::function<void(vk::ImageView)>& motion);
    [[nodiscard]] bool Begun() const noexcept {
        return begun;
    }
    /// One of this frame's effects cannot be drawn again: the middle is not used.
    void Drop() noexcept {
        complete = false;
    }
    /// The effects are drawn, in the scene and in the middle: keeps the scene with them.
    void End(const Source& scene);

    struct Vertices {
        vk::Buffer buffer;
        vk::DeviceSize offset; ///< of the draw's vertex 0
        VAddr base;            ///< the guest address that vertex 0 stands for
        u32 more;              ///< vertices after the draw's own: what is gone in this frame
    };
    /// The vertices of an effect's draw in the middle; none when their layout is not known.
    std::optional<Vertices> Place(const Effects::History::Key& key,
                                  std::span<const AmdGpu::Buffer> streams, u32 first, u32 count,
                                  const Effects::Affine& view, bool with_more);

    /// The constants a mesh's vertex shader reads, in the middle.
    struct Block {
        const u32* words;
        u32 bytes, adjust;              ///< `adjust`: from the descriptor's start to them
        vk::DescriptorBufferInfo* info; ///< becomes the middle's
    };
    bool PlaceMesh(Effects::Constants::Key key, std::span<const Block> blocks);

    /// The effects are drawn this often, each time moved by a part of a pixel, and the mean of it is
    /// shown: bolts and embers are thinner than a pixel of the scene, and the upscaler, that makes
    /// them whole from frame to frame, does not see these.
    /// (Four were no nearer to the real middle than two.)
    static constexpr std::array<std::array<float, 2>, 2> Samples{{{-0.25f, -0.25f}, {0.25f, 0.25f}}};
    /// The render target of the second draws (General layout).
    [[nodiscard]] vk::ImageView Target(u32 sample) const noexcept {
        return *(sample ? more : middle).view;
    }
    /// That of the effects Place() does not know, besides.
    [[nodiscard]] vk::ImageView Unplaced() noexcept {
        return *Now().unplaced.view;
    }
    [[nodiscard]] vk::ImageView DepthTarget() const noexcept {
        return *middle_depth.view;
    }
    /// The same depth for the effects that fade near what is behind them (General layout).
    [[nodiscard]] vk::ImageView DepthToRead() const noexcept {
        return *middle_depth_read;
    }
    /// The game keeps a copy of the depth from before some things are drawn (what is held in a hand),
    /// and most effects fade near what is in that. `view` is it, of the image `id`: the one to read
    /// in its place, half way once MoveCopy() ran; or `view`, for a second copy.
    vk::ImageView CopyToRead(u64 id, vk::ImageView view, vk::ImageLayout layout);
    void MoveCopy();

    struct Picture {
        VideoCore::UniqueImage image;
        vk::UniqueImageView view;
    };
    Picture middle;
    Picture more;                 ///< its other sample
    Picture backdrop;             ///< `middle` before its effects, half the size
    Picture middle_depth;         ///< General layout
    Picture middle_copy;          ///< likewise, of the game's copy
    Picture ways;                 ///< half the size: which texels come around there (effect_search.comp)
    /// The scene of this frame and of the one before: without effects, and with them (General
    /// layout).
    struct Scene {
        Picture color, depth, motion;
        Picture effects;  ///< half the size
        Picture copy;     ///< the game's copy of the depth
        Picture unplaced; ///< over grey, the effects drawn where they are now: their vertices are not known
        std::array<float, 2> jitter{};
        u64 frame = 0;
        bool drawn = false; ///< `effects` holds this frame's
        bool copied = false; ///< `copy` does
    };
    std::vector<Scene> scenes;
    [[nodiscard]] Scene& Now() noexcept {
        return scenes[frame % scenes.size()];
    }
    [[nodiscard]] const Scene& Before() const noexcept {
        return scenes[(frame + 1) % scenes.size()];
    }
    /// This frame's scene, once the middle is whole and there is one before it; or none.
    [[nodiscard]] const Scene* Ready() const {
        return begun && complete && step && scenes[frame % scenes.size()].drawn && Before().drawn &&
                       Before().frame + step == frame
                   ? &scenes[frame % scenes.size()]
                   : nullptr;
    }
    /// The same of the frame that ended last, and the one before it: the presenter makes its generated
    /// frame after OnFrameStart(). Until the next Begin().
    const Scene* finished = nullptr;
    const Scene* finished_before = nullptr;
    vk::UniqueImageView middle_depth_read, middle_copy_read;
    u32 width = 0, height = 0;
    /// How much of this frame's motion vectors leads half way to the frame before.
    [[nodiscard]] float Part() const noexcept {
        return 0.5f * float(step);
    }

private:
    void Create(Picture& picture, vk::Format format, vk::ImageUsageFlags usage, vk::ImageAspectFlags aspect,
                u32 part = 1); ///< of the scene's size
    [[nodiscard]] vk::ImageAspectFlags DepthAspects() const;
    bool EnsurePipeline(vk::Format depth);
    void Barrier(const Picture& picture, vk::ImageAspectFlags aspect, bool keep);
    /// A depth, with the scene's colour or without, half way into `target` (its colour into `middle`).
    /// The one with colour goes first: it looks for where things come from, and the other uses that.
    /// `kept` is where each scene keeps that depth.
    void DrawBackdrop(vk::DescriptorImageInfo depth, Picture Scene::*kept, const Picture& target, bool color,
                      const Scene* before);
    void Copy(const Source& from, vk::Image to, bool halve = false);

    static constexpr u32 Slots = 4;
    static constexpr vk::DeviceSize SlotBytes = 1u << 20;

    const Instance& instance;
    Scheduler& scheduler;
    const u32 step; ///< 1; tests: BB_FG_EFFECTS_STEP
    Effects::History history;
    Effects::Constants constants;
    bool begun = false;
    bool complete = false;
    u64 frame = 0;
    std::array<double, 2> effects_at{}; ///< BbFrameRate::EffectClock at its start
    vk::Buffer buffer{};
    VmaAllocation allocation{};
    u8* mapped{};
    std::array<u64, Slots> ticks{};
    vk::DeviceSize used = 0;
    bool slot_free = false;
    vk::Format depth_format{};
    vk::UniqueDescriptorSetLayout set_layout;
    vk::UniquePipelineLayout pipeline_layout;
    vk::UniquePipeline pipeline, copy_pipeline; ///< the second one: without colour
    vk::UniqueSampler sampler;
    vk::UniqueDescriptorSetLayout search_set_layout;
    vk::UniquePipelineLayout search_layout;
    vk::UniquePipeline search_pipeline;
    struct {
        u64 id;
        vk::DescriptorImageInfo read; ///< this frame's, or none
    } copy{};
    std::vector<u32> staging; ///< a draw's, before they go to the uncached memory
};

} // namespace Vulkan
