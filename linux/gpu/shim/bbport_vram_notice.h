// SPDX-License-Identifier: GPL-2.0-or-later
// When the "Video memory is full" notice comes up (texture_cache_memory.cpp). Plain data, so
// tests/test_notices.cpp checks it without a GPU. The game fills video memory on purpose, with
// copies it gives back (up to 95 % of the budget): only what stays full after that counts.
#pragma once
#include <cstdint>

namespace BbVramNotice {

constexpr uint64_t FullPercent = 97;
constexpr uint64_t HoldSeconds = 5;    // an area load fills it for a moment
constexpr uint64_t RepeatSeconds = 300;

struct State {
    uint64_t full_since = 0; // 0: not full
    uint64_t quiet_until = 0;

    /// Once a second. `refused`: the driver turned an allocation down just now.
    bool Check(uint64_t second, uint64_t used, uint64_t budget, bool refused) {
        if (!refused && (budget == 0 || used < budget / 100 * FullPercent)) {
            full_since = 0;
            return false;
        }
        if (full_since == 0) {
            full_since = second;
        }
        if (second - full_since < HoldSeconds || second < quiet_until) {
            return false;
        }
        quiet_until = second + RepeatSeconds;
        return true;
    }
};

} // namespace BbVramNotice
