// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
#include <cassert>
#include <cstdio>
#include "gpu/upscale/ui_composition.h"

int main() {
    using namespace Vulkan::UiComposition;
    // Title/loading menus have no depth/camera. UI must still go to the native target.
    assert(Choose(true, true, false, true) == Background::Copy);
    assert(Choose(true, true, false, false) == Background::Copy);
    // In-game HUD: first reconstruct the scene, then draw the native UI over it.
    assert(Choose(true, true, true, true) == Background::Temporal);
    // Runtime FSR disable/failure must not change UI resolution.
    assert(Choose(true, true, true, false) == Background::Copy);
    assert(Choose(true, false, true, true) == Background::None);
    assert(Choose(false, true, true, true) == Background::None);
    assert(NativeViewport(1920, -1080));
    assert(!NativeViewport(960, -540));
    assert(MovieShader(0x34e8a281) && MovieShader(0x24042a9b) && MovieShader(0x17e76c08));
    assert(!MovieShader(0x0b0acf50)); // fullscreen post/tonemap also has a native viewport
    assert(!MovieShader(0x6c62a79f)); // shadow geometry
    const auto display = Scale(960, 540, 1920, 1080, false);
    assert(display[0] == 2 && display[1] == 2);
    const auto ui = Scale(960, 540, 1920, 1080, true);
    assert(ui[0] == 1 && ui[1] == 1); // don't double an already native UI viewport
    const auto larger = Scale(960, 540, 3840, 2160, true);
    assert(larger[0] == 2 && larger[1] == 2);
    // Sharp UI: the canvas is the output's size, the stage's when off or on a smaller output.
    assert(CanvasFor(false, 2560, 1440) == Stage && CanvasFor(true, 1280, 800) == Stage);
    for (const Size output : {Size{2560, 1440}, Size{3840, 2160}, Size{2560, 1600}}) {
        SetCanvas(CanvasFor(true, output[0], output[1]));
        assert(Canvas() == output);
        assert(MovieViewport(float(output[0]), -float(output[1])) && MovieViewport(1920, -1080) && !MovieViewport(1280, -720));
        const float w = float(output[0]), h = float(output[1]);
        const auto movie = Place(w, -h, false, true, {1280, 720}, output);
        assert(movie.movie && movie.scale[0] == 1 && movie.scale[1] == 1);
        const auto icon = Place(100, -100, false, true, {1280, 720}, output); // a picture's own viewport
        assert(!icon.movie && icon.scale[0] == 1 && icon.scale[1] == 1);
        const auto stage = Place(1920, -1080, false, true, {1280, 720}, output);
        assert(stage.movie && stage.scale[0] == w / 1920 && stage.scale[1] == h / 1080);
        const auto target = Place(1280, -720, false, true, {1280, 720}, output);
        assert(!target.movie && target.scale[0] == w / 1280 && target.scale[1] == h / 720);
    }
    SetCanvas(Stage);
    const auto plain = Place(1920, -1080, false, true, {1280, 720}, {3840, 2160});
    assert(plain.movie && plain.scale[0] == 2 && plain.scale[1] == 2);
    // The bars past the 16:9 screen: none at 16:9, the outer 2 % of a picture over each otherwise.
    assert(Bars(1, 1, 2560, 16384).empty());
    const auto near = [](float a, float b) { return std::abs(a - b) < 1e-3f; };
    const auto tall = Bars(1, 0.9f, 1280, 16384);
    assert(tall.size() == 2);
    for (const auto& bar : tall) {
        const float side = bar.area[1] < 0 ? -1.0f : 1.0f;
        assert(bar.x[0] == 1 && bar.x[1] == 0 && bar.y[0] < 0); // mirrored
        assert(near(side * 0.9f * 0.997f * bar.y[0] + bar.y[1], side * 0.9f));
        assert(near(side * 0.9f * 0.96f * bar.y[0] + bar.y[1], side));
    }
    const auto wide = Bars(0.5f, 1, 5120, 16384);
    float covered = 0;
    for (const auto& bar : wide) {
        assert(bar.x[0] > 0 && bar.x[0] * 5120 <= 16384 * 1.001f);
        covered += bar.area[2] - bar.area[0];
    }
    assert(near(covered, 1.0f)); // both bars, whole
    std::puts("UI composition: PASS (menu without camera, HUD, FSR off, viewport scaling)");
}
