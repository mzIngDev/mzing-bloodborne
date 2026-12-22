// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// Bloodborne: the GParam integer blends with equal values kept (bbport_gparam_blend.h), from the
// Linux port (gpu/games/bloodborne/hooks_gparam.cpp).

#include "bbport_gparam_blend.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "../bbgpu.h"

namespace {

/// The game's pfnBlend: (self, id, backup, destination, t); false when the GParam has no `id`.
template <typename T, std::uint64_t ValueOffset>
bool __attribute__((sysv_abi)) GParamBlend(std::uint64_t self, std::uint32_t id, const T* backup,
                                           T* destination, float t) {
    const std::uint8_t* node = BbGParamBlend::FindNode(self, id);
    if (!node) {
        return false;
    }
    T value;
    std::memcpy(&value, node + ValueOffset, sizeof(value));
    *destination = BbGParamBlend::Blend<T>(value, *backup, t);
    return true;
}

bool __attribute__((sysv_abi)) GParamBlendRgba8(std::uint64_t self, std::uint32_t id,
                                                const std::uint32_t* backup,
                                                std::uint32_t* destination, float t) {
    const std::uint8_t* node = BbGParamBlend::FindNode(self, id);
    if (!node) {
        return false;
    }
    std::uint32_t value;
    std::memcpy(&value, node + 0x1c, sizeof(value));
    *destination = BbGParamBlend::BlendRgba8(value, *backup, t);
    return true;
}

struct BlendSite {
    std::uint64_t offset;
    std::uint64_t host;
};

// mov rax, [rdi + 0x30]; jmp +0xe; a 10-byte nop; the loop's mov rax, [rax + 0x10]: only this
// function's own code reaches what the 14-byte jump replaces.
constexpr std::array<std::uint8_t, 20> Entry = {0x48, 0x8b, 0x47, 0x30, 0xeb, 0x0e, 0x66,
                                                0x2e, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00,
                                                0x00, 0x00, 0x48, 0x8b, 0x40, 0x10};

} // namespace

/// probe.c, with the image mapped and still writable: each of the nine blends jumps to its host
/// version. All or none: a build whose code differs anywhere keeps the game's nine.
extern "C" void bbgpu_gparam_blend_patch(unsigned char* image, uint64_t size) {
    if (const char* off = std::getenv("BB_GPARAM_BLEND_FIX"); off && off[0] == '0') {
        std::printf("GParam integer blends: the game's (BB_GPARAM_BLEND_FIX=0)\n");
        return;
    }
    const std::array<BlendSite, 9> sites{{
        {0x291b690, reinterpret_cast<std::uint64_t>(&GParamBlendRgba8)},
        {0x2922a30, reinterpret_cast<std::uint64_t>(&GParamBlend<std::uint64_t, 0x20>)},
        {0x29235e0, reinterpret_cast<std::uint64_t>(&GParamBlend<std::uint32_t, 0x1c>)},
        {0x2924140, reinterpret_cast<std::uint64_t>(&GParamBlend<std::uint16_t, 0x1c>)},
        {0x2924c80, reinterpret_cast<std::uint64_t>(&GParamBlend<std::uint8_t, 0x1c>)},
        {0x29257c0, reinterpret_cast<std::uint64_t>(&GParamBlend<std::int64_t, 0x20>)},
        {0x29262f0, reinterpret_cast<std::uint64_t>(&GParamBlend<std::int32_t, 0x1c>)},
        {0x2926e50, reinterpret_cast<std::uint64_t>(&GParamBlend<std::int16_t, 0x1c>)},
        {0x2927980, reinterpret_cast<std::uint64_t>(&GParamBlend<std::int8_t, 0x1c>)},
    }};
    for (const BlendSite& site : sites) {
        if (!image || site.offset + Entry.size() > size ||
            std::memcmp(image + site.offset, Entry.data(), Entry.size()) != 0) {
            std::printf("GParam integer blends: the game's (not the expected code)\n");
            return;
        }
    }
    for (const BlendSite& site : sites) {
        std::uint8_t jump[14] = {0xff, 0x25}; // jmp [rip + 0]; the address
        std::memcpy(jump + 6, &site.host, sizeof(site.host));
        std::memcpy(image + site.offset, jump, sizeof(jump));
    }
    std::printf("GParam integer blends: equal values kept at %zu\n", sites.size());
}
