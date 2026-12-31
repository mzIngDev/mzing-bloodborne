// SPDX-License-Identifier: GPL-2.0-or-later
// mzing: effects that act on every update (SpEffectParam motionInterval below 1/30 s) act 30 times
// a second at any frame rate.
//
// Each effect on a character counts its interval down by the frame's time (0x17ea980: [effect + 8])
// and acts at 0, then starts the interval again from the table. With an interval of 0 it acted on
// every frame, made for 30 FPS: the brain's gaze in the Nightmare of Mensis (4691) drained twice as
// much health at 60 FPS, and bosses' own health changes (10029..) went as much faster. Such an
// interval starts again at 1/30 s, less what the last one went over, so the rate holds at uneven
// frame times. Only for effects that change an amount (health, bullets, stamina, build-ups): what
// is merely on while it lasts keeps the game's own timing.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace BbFrameRate {
/// `vmovss xmm1, [rcx + 0xc]; vmovss [rdi + 8], xmm1`: rcx the effect's row, rdi the effect.
constexpr std::uint64_t EffectIntervalSite = 0x17ea9de;
constexpr std::size_t EffectIntervalJump = 5; ///< bytes changed at the site

/// Makes the load at `image + EffectIntervalSite` a jump to a stub at `stub` (within 2 GiB; not run
/// yet). The bytes the stub takes, or 0, and nothing written, for other code at the site.
inline std::size_t DetourEffectInterval(unsigned char* image, unsigned char* stub) {
    static constexpr unsigned char expected[] = {0xc5, 0xfa, 0x10, 0x49, 0x0c,
                                                 0xc5, 0xfa, 0x11, 0x4f, 0x08};
    unsigned char* code = image + EffectIntervalSite;
    if (std::memcmp(code, expected, sizeof(expected)) != 0) {
        return 0;
    }
    unsigned char s[] = {
        0xc5, 0xfa, 0x10, 0x49, 0x0c,             //  0 vmovss xmm1, [rcx + 0xc]
        0xc5, 0xf8, 0x2e, 0x0d, 107, 0, 0, 0,     //  5 vucomiss xmm1, [rip + frame]
        0x73, 0x61,                               // 13 jae back
        0x50,                                     // 15 push rax
        0x8b, 0x81, 0x9c, 0, 0, 0,                // 16 mov eax, [rcx + 0x9c] changeHpRate
        0x0b, 0x81, 0xa0, 0, 0, 0,                // 22 or eax, .. changeHpPoint
        0x0b, 0x81, 0xa4, 0, 0, 0,                // 28 changeMpRate
        0x0b, 0x81, 0xa8, 0, 0, 0,                // 34 changeMpPoint
        0x0b, 0x81, 0xb0, 0, 0, 0,                // 40 changeStaminaRate
        0x0b, 0x81, 0xb4, 0, 0, 0,                // 46 changeStaminaPoint
        0x0b, 0x81, 0xcc, 0, 0, 0,                // 52 poizonAttackPower
        0x0b, 0x81, 0xd0, 0, 0, 0,                // 58 registIllness
        0x0b, 0x81, 0xd4, 0, 0, 0,                // 64 registBlood
        0x0b, 0x81, 0xd8, 0, 0, 0,                // 70 registCurse
        0x0b, 0x81, 0x7d, 0x01, 0, 0,             // 76 registTherianthrope
        0x0b, 0x81, 0x00, 0x02, 0, 0,             // 82 the two amounts after them
        0x0b, 0x81, 0x04, 0x02, 0, 0,             // 88
        0x85, 0xc0,                               // 94 test eax, eax
        0x58,                                     // 96 pop rax
        0x74, 0x0d,                               // 97 je back
        0xc5, 0xfa, 0x10, 0x0d, 13, 0, 0, 0,      // 99 vmovss xmm1, [rip + frame]
        0xc5, 0xf2, 0x58, 0x4f, 0x08,             // 107 vaddss xmm1, xmm1, [rdi + 8]
        0xe9, 0, 0, 0, 0,                         // 112 back: jmp to the store
        0x90, 0x90, 0x90,                         // 117
        0x89, 0x88, 0x08, 0x3d,                   // 120 frame: 1/30 s
    };
    static_assert(sizeof(s) == 124);
    const auto rel = [](const unsigned char* end, const unsigned char* to) {
        return std::int64_t(reinterpret_cast<std::uintptr_t>(to)) -
               std::int64_t(reinterpret_cast<std::uintptr_t>(end));
    };
    const std::int64_t there = rel(code + 5, stub), back = rel(stub + 117, code + 5);
    if (there != std::int32_t(there) || back != std::int32_t(back)) {
        return 0;
    }
    const std::int32_t there32 = std::int32_t(there), back32 = std::int32_t(back);
    std::memcpy(s + 113, &back32, 4);
    std::memcpy(stub, s, sizeof(s));
    code[0] = 0xe9;
    std::memcpy(code + 1, &there32, 4);
    return sizeof(s);
}
} // namespace BbFrameRate
