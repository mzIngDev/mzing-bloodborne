// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc: the live field of view (bbport.ini fov_scale, the menus' 0..10), from the Linux port
// (gpu/games/bloodborne/hooks_camera.cpp). Bloodborne 1.09 copies the camera parameters into the current
// camera every frame (+0x50 vertical field of view, +0x54 aspect ratio, +0x58 near, +0x5c far: four plain
// copies at four places, and a blend of two cameras at a fifth); the projection, the culling and the HUD's
// markers read them there. A hook at each copy widens the field of view the game put there:
// 2 atan(tan(fov / 2) * scale), the scale fov_scale / 100. Every frame starts again from the game's own
// value, so a change applies at once and nothing accumulates. Replaces Supermedo's fov.py (degrees, a
// camera table changed at start).

#include "bbport_guest_code_hooks.h"
#include "bbport_settings.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

extern "C" int runtime_memory_is_mapped(uintptr_t address, uint64_t size);

namespace {

struct CameraStore {
    std::uint64_t offset;
    std::array<std::uint8_t, 5> code;
    bool blend; ///< vmovups xmm1, [rbx+0x50]: the field of view is xmm1's first float, not yet stored
};
// The hook runs before the instruction: at the +0x5c stores (the last of the four copies) the field of
// view is in memory already; at the blend it is still in xmm1.
constexpr std::array<CameraStore, 5> CameraStores = {{
    {0x1436c2c, {0xc5, 0xfa, 0x11, 0x43, 0x5c}, false}, // vmovss [rbx+0x5c], xmm0: the follow camera
    {0x1436d8a, {0xc5, 0xfa, 0x11, 0x43, 0x5c}, false},
    {0x1436e68, {0xc5, 0xf8, 0x11, 0x4b, 0x50}, true},  // vmovups [rbx+0x50], xmm1: a blend of two
    {0x1436eec, {0xc5, 0xfa, 0x11, 0x43, 0x5c}, false},
    {0x1436f4b, {0xc5, 0xfa, 0x11, 0x43, 0x5c}, false},
}};

float Widened(float fov, float scale) {
    const float wider = 2.0f * std::atan(std::tan(fov * 0.5f) * scale);
    return std::isfinite(wider) && wider > 0.0f && wider < 3.1f ? wider : fov;
}

void __attribute__((sysv_abi)) OnCameraStore(std::uint64_t index, const Core::GuestRegisterSnapshot* registers) {
    const int percent = BbSettings::Get().fov.load(std::memory_order_relaxed);
    if (percent <= BbSettings::FovMin) {
        return; // the game's own
    }
    const float scale = float(percent) / 100.0f;
    // The trampoline loads the registers back from the snapshot after the call (bbport_guest_code_hooks.cpp):
    // a changed xmm1 reaches the game's store.
    auto* snapshot = const_cast<Core::GuestRegisterSnapshot*>(registers);
    if (CameraStores[index].blend) {
        float fov;
        std::memcpy(&fov, snapshot->ymm[1].data(), 4);
        fov = Widened(fov, scale);
        std::memcpy(snapshot->ymm[1].data(), &fov, 4);
        return;
    }
    const std::uint64_t camera = snapshot->rbx;
    if (!runtime_memory_is_mapped(camera + 0x50, 4)) {
        return;
    }
    auto* fov = reinterpret_cast<float*>(camera + 0x50);
    *fov = Widened(*fov, scale);
}

} // namespace

/// probe.c, with the image mapped and before its protection: how many of the five copies are hooked.
extern "C" int bbgpu_live_fov_install(unsigned char* image) {
    int installed = 0;
    for (std::size_t i = 0; i < CameraStores.size(); ++i) {
        const auto& site = CameraStores[i];
        installed += Core::InstallGuestCodeHook(image + site.offset, site.code, i, &OnCameraStore);
    }
    std::printf("Field of view: live at %d of %zu camera copies (fov_scale %d%%)\n", installed,
                CameraStores.size(), BbSettings::Get().fov.load());
    return installed;
}
