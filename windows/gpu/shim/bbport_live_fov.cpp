// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc: the live field of view (bbport.ini fov_scale, the menus' 0..10), from the Linux port
// (gpu/games/bloodborne/hooks_camera.cpp). Bloodborne 1.09 copies the camera parameters into the current
// camera every frame (+0x50 vertical field of view, +0x54 aspect ratio, +0x58 near, +0x5c far: four plain
// copies at four places, and a blend of two cameras at a fifth); the projection, the culling and the HUD's
// markers read them there. A hook at each copy widens the field of view the game put there:
// 2 atan(tan(fov / 2) * scale), the scale fov_scale / 100. Every frame starts again from the game's own
// value, so a change applies at once and nothing accumulates. Replaces Supermedo's fov.py (degrees, a
// camera table changed at start). Also the camera fade (bbport.ini camera_fade), from the same port.

#include "bbport_guest_code_hooks.h"
#include "bbport_settings.h"

#include <algorithm>
#include <array>
#include <atomic>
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

std::atomic<std::uint64_t> current_camera{0}; ///< rbx at the last camera copy: +0x40 the eye's position
std::uint64_t image_base = 0;

float Widened(float fov, float scale) {
    const float wider = 2.0f * std::atan(std::tan(fov * 0.5f) * scale);
    return std::isfinite(wider) && wider > 0.0f && wider < 3.1f ? wider : fov;
}

void __attribute__((sysv_abi)) OnCameraStore(std::uint64_t index, const Core::GuestRegisterSnapshot* registers) {
    if (!CameraStores[index].blend) {
        current_camera.store(registers->rbx, std::memory_order_relaxed);
    }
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

/// The stick camera's turn speed (bbport.ini camera_speed_x / camera_speed_y), from the Linux port's look
/// hook (hooks_camera.cpp): the follow camera's update multiplies (pitch, yaw) by the turn speed at
/// 0x143cde0, vmulps xmm1, xmm10, xmm1; the hook runs before it and scales xmm1. The direct mouse camera
/// writes the angles itself (bloodborne_cam.cpp) and is not scaled.
constexpr std::uint64_t CameraTurnSite = 0x143cde0;
constexpr std::array<std::uint8_t, 12> CameraTurnCode = {0xc5, 0xa8, 0x59, 0xc9,                          // vmulps xmm1, xmm10, xmm1
                                                         0xc5, 0xf8, 0x28, 0x95, 0x10, 0xfc, 0xff, 0xff}; // vmovaps xmm2, [rbp-0x3f0]

void __attribute__((sysv_abi)) OnCameraTurn(std::uint64_t, const Core::GuestRegisterSnapshot* registers) {
    const auto& settings = BbSettings::Get();
    const float speed[2] = {settings.camera_speed_y.load(std::memory_order_relaxed),
                            settings.camera_speed_x.load(std::memory_order_relaxed)};
    if (speed[0] == 1.0f && speed[1] == 1.0f) {
        return;
    }
    auto* xmm1 = const_cast<Core::GuestRegisterSnapshot*>(registers)->ymm[1].data();
    float turn[2];
    std::memcpy(turn, xmm1, sizeof(turn));
    turn[0] *= speed[0];
    turn[1] *= speed[1];
    std::memcpy(xmm1, turn, sizeof(turn));
}

/// Camera fade, as Sekiro does it (a linear dither between two camera distances): a character the camera
/// comes close to turns see-through with the game's own dither, never quite gone. The distances are to
/// the character's capsule (NpcParam hitHeight/hitRadius). Its draw alpha is +0x208 * +0x20c * +0x214;
/// three places compute it, each ending in `* [chr+0x214]`: the hook there multiplies xmm0 (the product so
/// far) by the fade first. Feet: [[[[chr+0x58]+0x08]+0x3b0]+0x68]+0x1e0; the camera's eye: +0x40.
struct ChrAlphaSite {
    std::uint64_t offset;
    std::array<std::uint8_t, 9> code;
    std::uint8_t size;
    bool r15; ///< the character in r15, else rbx
};
constexpr std::array<ChrAlphaSite, 3> ChrAlphaSites = {{
    {0x18c006f, {0xc5, 0xfa, 0x59, 0x83, 0x14, 0x02, 0x00, 0x00}, 8, false},      // vmulss xmm0, xmm0, [rbx+0x214]
    {0x18e6492, {0xc5, 0xfa, 0x59, 0x83, 0x14, 0x02, 0x00, 0x00}, 8, false},      // the same, a subclass
    {0x18f877d, {0xc4, 0xc1, 0x7a, 0x59, 0x87, 0x14, 0x02, 0x00, 0x00}, 9, true}, // vmulss xmm0, xmm0, [r15+0x214]
}};

/// [base + offset] when it is mapped and looks like a pointer into the game's memory, else 0.
std::uint64_t GamePointer(std::uint64_t base, std::uint64_t offset) {
    constexpr std::uint64_t top = std::uint64_t(1) << 47;
    if (base < 0x10000 || base >= top || base % 8 || !runtime_memory_is_mapped(base + offset, 8)) return 0;
    const std::uint64_t p = *reinterpret_cast<const std::uint64_t*>(base + offset);
    return p >= 0x10000 && p < top && p % 8 == 0 ? p : 0;
}

/// The character's capsule: its NpcParam row's hitHeight (+0x10) and hitRadius (+0x14), the row
/// [chr->vtable[0x168](chr) + 8] (the game's kill reward 0x18c5070 makes that lookup); players have none.
void ChrSize(std::uint64_t chr, float& height, float& radius) {
    height = 1.7f;
    radius = 0.4f;
    const std::uint64_t info_fn = GamePointer(GamePointer(chr, 0), 0x168);
    if (info_fn < image_base || info_fn >= image_base + 0x4900000) return; // the game's code only
    const std::uint64_t info = reinterpret_cast<std::uint64_t(__attribute__((sysv_abi)) *)(std::uint64_t)>(info_fn)(chr);
    const std::uint64_t row = GamePointer(info, 8);
    if (!row || !runtime_memory_is_mapped(row + 0x10, 8)) return;
    const auto* size = reinterpret_cast<const float*>(row + 0x10);
    if (size[0] >= 0.3f && size[0] <= 40.0f && size[1] >= 0.05f && size[1] <= 15.0f && size[1] <= size[0]) {
        height = size[0];
        radius = size[1];
    }
}

/// Sekiro's curve: opaque from 1 m out, 0.2 from 0.1 m in, linear between; from the character's surface.
float CameraFadeAlpha(float distance) {
    constexpr float MaxDist = 1.0f, MinDist = 0.1f, Floor = 0.2f;
    if (distance >= MaxDist) return 1.0f;
    if (distance <= MinDist) return Floor;
    return Floor + (1.0f - Floor) * (distance - MinDist) / (MaxDist - MinDist);
}

void __attribute__((sysv_abi)) OnChrAlpha(std::uint64_t index, const Core::GuestRegisterSnapshot* registers) {
    const std::uint64_t camera = current_camera.load(std::memory_order_relaxed);
    if (!BbSettings::Get().camera_fade.load(std::memory_order_relaxed) || !camera ||
        !runtime_memory_is_mapped(camera + 0x40, 12)) {
        return;
    }
    const std::uint64_t chr = ChrAlphaSites[index].r15 ? registers->r15 : registers->rbx;
    std::uint64_t body = GamePointer(chr, 0x58);
    for (const std::uint64_t offset : {std::uint64_t{0x08}, std::uint64_t{0x3b0}, std::uint64_t{0x68}}) {
        body = GamePointer(body, offset);
    }
    if (!body || !runtime_memory_is_mapped(body + 0x1e0, 12)) return;
    const auto* eye = reinterpret_cast<const float*>(camera + 0x40);
    const auto* feet = reinterpret_cast<const float*>(body + 0x1e0);
    float height, radius;
    ChrSize(chr, height, radius);
    // The nearest point of the capsule's axis, then its surface.
    const float bottom = feet[1] + radius, top = std::max(bottom, feet[1] + height - radius);
    const float dx = eye[0] - feet[0], dy = eye[1] - std::clamp(eye[1], bottom, top), dz = eye[2] - feet[2];
    const float distance = std::sqrt(dx * dx + dy * dy + dz * dz) - radius;
    if (!std::isfinite(distance)) return;
    const float fade = CameraFadeAlpha(distance);
    if (fade >= 1.0f) return;
    // xmm0 goes back from the snapshot (bbport_guest_code_hooks.cpp), then the game's own multiply.
    auto* snapshot = const_cast<Core::GuestRegisterSnapshot*>(registers);
    float alpha;
    std::memcpy(&alpha, snapshot->ymm[0].data(), 4);
    alpha *= fade;
    std::memcpy(snapshot->ymm[0].data(), &alpha, 4);
}

} // namespace

/// runtime_pad.c, each read of the pad: swap the sticks, invert the camera sideways, up and down, even diagonals.
extern "C" void bbgpu_pad_options(int out[4]) {
    const auto& v = BbSettings::Get();
    out[0] = v.pad_swap_sticks;
    out[1] = v.pad_invert_look_x;
    out[2] = v.pad_invert_look_y;
    out[3] = v.pad_camera_diagonal;
}

/// probe.c, with the image mapped and before its protection: how many of the five camera copies are hooked.
extern "C" int bbgpu_live_fov_install(unsigned char* image) {
    int installed = 0;
    for (std::size_t i = 0; i < CameraStores.size(); ++i) {
        const auto& site = CameraStores[i];
        installed += Core::InstallGuestCodeHook(image + site.offset, site.code, i, &OnCameraStore);
    }
    std::printf("Field of view: live at %d of %zu camera copies (fov_scale %d%%)\n", installed,
                CameraStores.size(), BbSettings::Get().fov.load());
    const bool turn = Core::InstallGuestCodeHook(image + CameraTurnSite, CameraTurnCode, 0, &OnCameraTurn);
    std::printf("Camera speed: %s (camera_speed_x %.2f, camera_speed_y %.2f)\n", turn ? "live" : "not available",
                BbSettings::Get().camera_speed_x.load(), BbSettings::Get().camera_speed_y.load());
    image_base = reinterpret_cast<std::uint64_t>(image);
    int fades = 0;
    if (installed) { // the fade needs the camera the copies give
        for (std::size_t i = 0; i < ChrAlphaSites.size(); ++i) {
            const auto& site = ChrAlphaSites[i];
            fades += Core::InstallGuestCodeHook(image + site.offset, std::span(site.code.data(), site.size), i,
                                                &OnChrAlpha);
        }
    }
    std::printf("Camera fade: at %d of %zu character alphas (camera_fade %d)\n", fades, ChrAlphaSites.size(),
                int(BbSettings::Get().camera_fade.load()));
    return installed;
}
