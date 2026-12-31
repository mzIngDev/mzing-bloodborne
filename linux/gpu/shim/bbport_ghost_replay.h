// SPDX-License-Identifier: GPL-2.0-or-later
// mzing: other hunters' ghosts (ReplayManipulator, 0x152c390) move at their recorded pace at any
// frame rate.
//
// A replay is one point every 1/3 s (ReplayRecorder, 0x1909b40, takes them by the real time). Its
// playback counts 10 updates a point and moves and turns the ghost a tenth of the way in each:
// right at 30 FPS, twice as fast at 60. The counter [ghost + 0xf8] now counts the time instead, in
// 1/65536 of a 30 FPS frame (what a point went over is taken off the next), and the steps are those
// of the update's own length. Nothing else reads the counter.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>

namespace BbFrameRate {
struct GhostSite {
    std::uint64_t at;
    std::size_t length;
    unsigned char code[10];
};
inline constexpr GhostSite GhostSites[] = {
    {0x152c3e7, 8, {0xff, 0xca, 0x89, 0x93, 0xf8, 0, 0, 0}},     // dec edx; mov [rbx + 0xf8], edx
    {0x152c3ff, 10, {0xc7, 0x83, 0xf8, 0, 0, 0, 10, 0, 0, 0}},   // mov dword [rbx + 0xf8], 10
    {0x152c817, 7, {0x48, 0x8d, 0xb3, 0xd0, 0, 0, 0}},           // lea rsi, [rbx + 0xd0]: the step
    {0x152c823, 8, {0xc5, 0xf8, 0x28, 0x83, 0xe0, 0, 0, 0}},     // vmovaps xmm0, [rbx + 0xe0]: the turn
};
/// The bytes the sites lie in.
constexpr std::uint64_t GhostFirst = GhostSites[0].at;
constexpr std::size_t GhostSpan = GhostSites[3].at + GhostSites[3].length - GhostFirst;
constexpr std::size_t GhostStubSize = 192;

/// Makes the four sites jumps to stubs at `stub` (GhostStubSize bytes, 16-byte aligned, within
/// 2 GiB; not run yet). False, and nothing written, for other code at any of them.
inline bool DetourGhostReplay(unsigned char* image, unsigned char* stub) {
    for (const GhostSite& g : GhostSites) {
        if (std::memcmp(image + g.at, g.code, g.length) != 0) {
            return false;
        }
    }
    const std::int64_t far = std::int64_t(reinterpret_cast<std::uintptr_t>(stub)) -
                             std::int64_t(reinterpret_cast<std::uintptr_t>(image + GhostSites[0].at));
    if (far > 0x7ff00000 || far < -0x7ff00000) {
        return false;
    }
    const float constants[] = {30.0f * 65536, 30.0f}; // units and 30 FPS frames in a second
    std::memcpy(stub, constants, sizeof(constants));
    std::size_t at = 16;
    const auto put = [&](std::initializer_list<unsigned char> bytes) {
        for (const unsigned char b : bytes) {
            stub[at++] = b;
        }
    };
    const auto rel32 = [](unsigned char* where, const unsigned char* to) {
        const std::int32_t d = std::int32_t(to - (where + 4));
        std::memcpy(where, &d, 4);
    };
    const auto constant = [&](int index) { // the operand of the instruction just put
        rel32(stub + at, stub + 4 * index);
        at += 4;
    };
    std::size_t starts[4];
    const auto begin = [&](int site) { starts[site] = at; };
    const auto end = [&](int site) {
        put({0xe9});
        rel32(stub + at, image + GhostSites[site].at + GhostSites[site].length);
        at += 4;
    };
    begin(0); // xmm0 the update's time (kept), edx the counter; xmm1 and r8 are free here
    put({0xc5, 0xfa, 0x59, 0x0d}), constant(0);  // vmulss xmm1, xmm0, [units]
    put({0xc5, 0x7a, 0x2d, 0xc1});               // vcvtss2si r8d, xmm1
    put({0x44, 0x29, 0xc2});                     // sub edx, r8d
    put({0x89, 0x93, 0xf8, 0, 0, 0});            // mov [rbx + 0xf8], edx
    end(0);
    begin(1); // edx the counter, 0 or less; loaded anew after
    put({0x81, 0xc2, 0, 0, 10, 0});              // add edx, 10 * 65536
    put({0x89, 0x93, 0xf8, 0, 0, 0});            // mov [rbx + 0xf8], edx
    end(1);
    const auto scaled = [&](unsigned char offset) { // xmm0 = [rbx + offset] x the update's frames
        put({0xc5, 0xfa, 0x10, 0x85, 0x5c, 0xff, 0xff, 0xff}); // vmovss xmm0, [rbp - 0xa4]: its time
        put({0xc5, 0xfa, 0x59, 0x05}), constant(1);            // vmulss xmm0, xmm0, [30]
        put({0xc5, 0xf8, 0xc6, 0xc0, 0});                      // vshufps xmm0, xmm0, xmm0, 0
        put({0xc5, 0xf8, 0x59, 0x83, offset, 0, 0, 0});        // vmulps xmm0, xmm0, [rbx + offset]
    };
    begin(2); // rsi: the vector to move by; [rbp - 0xa0] is the other branch's
    scaled(0xd0);
    put({0x48, 0x8d, 0xb5, 0x60, 0xff, 0xff, 0xff}); // lea rsi, [rbp - 0xa0]
    put({0xc5, 0xf8, 0x29, 0x06});                   // vmovaps [rsi], xmm0
    end(2);
    begin(3);
    scaled(0xe0);
    end(3);
    for (int i = 0; i < 4; ++i) {
        unsigned char* code = image + GhostSites[i].at;
        code[0] = 0xe9;
        rel32(code + 1, stub + starts[i]);
        std::memset(code + 5, 0x90, GhostSites[i].length - 5);
    }
    return true;
}
} // namespace BbFrameRate
