// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <vector>

namespace Vulkan::UiComposition {

enum class Background { None, Copy, Temporal };

// UI composition must not require scene depth/camera or an active FSR context.
constexpr Background Choose(bool scaled, bool ui_draw, bool scene_ready, bool fsr_active) {
    if (!scaled || !ui_draw) {
        return Background::None;
    }
    return scene_ready && fsr_active ? Background::Temporal : Background::Copy;
}

using Size = std::array<uint32_t, 2>;
constexpr Size Stage{1920, 1080}; ///< the game's UI movies

// Sharp UI (bbport.ini sharp_ui), as in the Windows port: the movies' viewport gets the output's size (BbGuestHooks' ViewportAdjust), so
// Scaleform draws text and shapes for its pixels instead of for 1080 lines stretched afterwards.
// The stage's size when off, and never below it.
inline Size CanvasFor(bool sharp, uint32_t output_width, uint32_t output_height) {
    return sharp && output_width >= Stage[0] && output_height >= Stage[1] ? Size{output_width, output_height} : Stage;
}
inline std::atomic<uint64_t> canvas{uint64_t(Stage[0]) << 32 | Stage[1]}; ///< set each frame, read by both threads
inline void SetCanvas(Size size) {
    canvas.store(uint64_t(size[0]) << 32 | size[1], std::memory_order_relaxed);
}
inline Size Canvas() {
    const uint64_t size = canvas.load(std::memory_order_relaxed);
    return {uint32_t(size >> 32), uint32_t(size)};
}

inline bool ViewportIs(float width, float height, Size size) {
    return std::abs(std::abs(width) - float(size[0])) < 0.5f &&
           std::abs(std::abs(height) - float(size[1])) < 0.5f;
}

inline bool NativeViewport(float width, float height) {
    return ViewportIs(width, height, Stage);
}
/// The movies' whole viewport, with Sharp UI too (a scene drawn at the output's size has it as well).
inline bool MovieViewport(float width, float height) {
    return NativeViewport(width, height) || ViewportIs(width, height, Canvas());
}

// Scaleform draws, including the first stencil/movie pass. A native-size viewport
// alone also matches every fullscreen post pass when guest targets stay at 1080p.
constexpr bool MovieShader(uint64_t hash) {
    return hash == 0x34e8a281 || hash == 0x81d336ce || hash == 0x09957251 ||
           hash == 0x24042a9b || hash == 0xa400228b ||
           // The title menu while it animates (its highlight): without these its frames were
           // shown at the game's 1080p between output-size ones, a flicker (BB_UI_TRACE=1).
           hash == 0xbb4d5f8c || hash == 0xe94b5b06 || hash == 0x9951d199 ||
           hash == 0x44072322 || hash == 0xa334a845 ||
           hash == 0x17e76c08; // the character creation's background, its first draw
}

// Where a pass drawn into the output-size image goes: it fills the output. The game's UI is drawn
// for the output's aspect ratio already: its Scaleform movies show their wider (taller) view
// squeezed into the 1920x1080 frame (BbGuestHooks: their viewport has the output's pixel aspect
// ratio), which the output stretches back.
inline std::array<float, 2> Scale(uint32_t guest_width, uint32_t guest_height, uint32_t output_width,
                                  uint32_t output_height, bool native_coordinates) {
    return {float(output_width) / float(native_coordinates ? 1920 : guest_width),
            float(output_height) / float(native_coordinates ? 1080 : guest_height)};
}

// The scale of one draw into a UI pass's output-size image and whether its coordinates are the
// movies' (they fill the output). Its viewport is as the registers give it.
//
// Without Sharp UI: the stage's viewport (or window space) is in UI coordinates, anything else in
// the guest target's pixels. With it a pass mixes viewports: the canvas, a picture's own rectangle
// in it (an item icon) and window-space vertices are in the canvas's pixels, the stage's viewport is
// the stage, and only the one over the whole guest target is in that target's pixels.
struct Placement {
    std::array<float, 2> scale;
    bool movie;
};
inline Placement Place(float width, float height, bool window_space, bool native_ui, Size guest,
                       Size output) {
    const Size size = Canvas();
    const bool stage = !window_space && ViewportIs(width, height, Stage);
    if (size == Stage || !native_ui || stage) {
        const bool movie = native_ui && (stage || window_space);
        return {Scale(guest[0], guest[1], output[0], output[1], movie), movie};
    }
    const float w = std::abs(width), h = std::abs(height);
    const bool whole = window_space || ViewportIs(w, h, size);
    const bool target = std::abs(w - float(guest[0])) < 8.0f && std::abs(h - float(guest[1])) < 8.0f;
    const bool inner = !target && w >= 1.0f && h >= 1.0f && w <= float(size[0]) && h <= float(size[1]);
    if (!whole && !inner) {
        return {Scale(guest[0], guest[1], output[0], output[1], false), false};
    }
    return {{float(output[0]) / float(size[0]), float(output[1]) / float(size[1])}, whole};
}

// Where the game's 16:9 screen ends in such a frame (normalized, at most 1): x on a wider output,
// y on a taller one.
inline std::array<float, 2> ScreenEdges(uint32_t output_width, uint32_t output_height) {
    const float k = float(output_width) * 1080.0f / (float(output_height) * 1920.0f);
    return {std::min(1.0f, 1.0f / k), std::min(1.0f, k)};
}

// One more draw of a picture over the game's whole 16:9 screen, for a bar past that screen: the
// picture's outer 2 % stretched over the bar. Normalized: position * scale + offset in x and y, kept
// in area (x0, y0, x1, y1). Top and bottom mirrored, so that the picture goes on without a seam; a
// viewport cannot mirror x, and its width is limited (max_width): a wide bar in several parts.
struct Bar {
    std::array<float, 2> x{1, 0}, y{1, 0};
    std::array<float, 4> area{-1, -1, 1, 1};
};
inline std::vector<Bar> Bars(float edge_x, float edge_y, float width, float max_width) {
    constexpr float In = 0.003f, Strip = 0.04f; // of half the screen: past its anti-aliased rim, and the 2 %
    std::vector<Bar> bars;
    const auto line = [](float p0, float o0, float p1, float o1) {
        const float k = (o1 - o0) / (p1 - p0);
        return std::array<float, 2>{k, o0 - k * p0};
    };
    for (const float side : {-1.0f, 1.0f}) {
        if (edge_y < 1.0f) {
            const float e = side * edge_y;
            bars.push_back({.y = line(e * (1 - In), e, e * (1 - Strip), side), .area = {-1, std::min(e, side), 1, std::max(e, side)}});
        }
        if (edge_x < 1.0f) {
            const float strip = edge_x * (Strip - In), bar = 1.0f - edge_x;
            const int parts = std::max(1, int(std::ceil(bar / strip * width / max_width)));
            for (int i = 0; i < parts; ++i) {
                const float o0 = side * (edge_x + bar * float(i) / float(parts));
                const float o1 = side * (edge_x + bar * float(i + 1) / float(parts));
                bars.push_back({.x = line(side * edge_x * (1 - Strip), o0, side * edge_x * (1 - In), o1),
                                .area = {std::min(o0, o1), -1, std::max(o0, o1), 1}});
            }
        }
    }
    return bars;
}

// The UI's full-screen fills and backgrounds (the menus' dimming, fades) reach the output's
// edges: their vertices in the corners of the game's screen, or past them, are moved to the
// output's corners by the vertex shader (push constant motion_param: the screen's edges, x in the
// high 16 bits, y in bits 1-15, bit 0 set when clip space +y is the bottom of the screen (the
// draw's viewport y scale positive); EmitUiEdgeStretch). 0: none.
inline uint32_t EdgeParam(float edge_x, float edge_y, bool y_down) {
    const auto q = [](float f, float max) { return uint32_t(std::lround(std::clamp(f, 0.0f, 1.0f) * max)); };
    return std::max(2u, q(edge_x, 65535.0f) << 16 | q(edge_y, 32767.0f) << 1) | (y_down ? 1u : 0u);
}

} // namespace Vulkan::UiComposition
