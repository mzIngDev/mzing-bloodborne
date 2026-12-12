// SPDX-License-Identifier: GPL-2.0-or-later
// Frame generation kept to the display's refresh rate (frame_gen_fit_display; the presenter): how
// many generated frames fit between two of the game's. The rule of the Windows port. Plain data,
// so tests/test_notices.cpp checks it without a GPU.
#pragma once
#include <cstdint>

namespace BbFrameGenFit {

struct State {
    static constexpr uint32_t Max = 3; // FrameGeneration::MaxGenerated
    uint32_t limit = Max;
    uint32_t frames = 0, up_seconds = 0;
    double window = 0.0;

    /// Each frame of the game, `seconds` after the one before. Decided once a second from that
    /// second's frame rate: down at once when 10 % short, up after two seconds with 5 % to spare.
    uint32_t Frame(double seconds, uint32_t hz) {
        ++frames;
        window += seconds;
        if (window < 1.0) {
            return limit;
        }
        const double ratio = hz * window / frames; // refreshes per frame of the game
        const bool pause = window >= 2.0;          // a load or a pause, not a frame rate
        window = 0.0;
        frames = 0;
        if (pause || hz == 0) {
            return limit;
        }
        if (limit > 0 && ratio < (limit + 1) * 0.9) {
            while (limit > 0 && ratio < (limit + 1) * 0.9) {
                --limit;
            }
            up_seconds = 0;
        } else if (limit < Max && ratio >= (limit + 2) * 0.95) {
            if (++up_seconds >= 2) {
                ++limit;
                up_seconds = 0;
            }
        } else {
            up_seconds = 0;
        }
        return limit;
    }
};

} // namespace BbFrameGenFit
