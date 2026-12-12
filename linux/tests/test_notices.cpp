// SPDX-License-Identifier: GPL-2.0-or-later
// The "Video memory is full" notice (bbport_vram_notice.h) and frame generation kept to the
// display's refresh rate (bbport_frame_gen_fit.h): their rules, without a GPU.
#include <cassert>
#include <cstdio>
#include "bbport_frame_gen_fit.h"
#include "bbport_vram_notice.h"

static uint32_t Play(BbFrameGenFit::State& state, double fps, uint32_t hz, int seconds) {
    uint32_t limit = state.limit;
    for (int i = 0; i < int(fps * seconds) + seconds; ++i) {
        limit = state.Frame(1.0 / fps, hz);
    }
    return limit;
}

int main() {
    {
        BbVramNotice::State state;
        uint64_t t = 1000;
        // Normal play: the copies fill 95 % of the budget, an area load all of it for a moment.
        for (int i = 0; i < 60; ++i) assert(!state.Check(t++, 950, 1000, false));
        for (int i = 0; i < 4; ++i) assert(!state.Check(t++, 1000, 1000, false));
        assert(!state.Check(t++, 900, 1000, false));
        // Still full after five seconds: once, again only after five minutes.
        int told = 0;
        for (int i = 0; i < 300; ++i) told += state.Check(t++, 990, 1000, false);
        assert(told == 1);
        for (int i = 0; i < 10; ++i) told += state.Check(t++, 990, 1000, false);
        assert(told == 2);
        // Allocations refused count as full whatever the figures say; no budget alone does not.
        BbVramNotice::State refused;
        for (int i = 0; i < 5; ++i) assert(!refused.Check(t++, 10, 0, true));
        assert(refused.Check(t++, 10, 0, true));
        BbVramNotice::State unknown;
        for (int i = 0; i < 60; ++i) assert(!unknown.Check(t++, 5000, 0, false));
    }
    {
        BbFrameGenFit::State state;
        assert(Play(state, 60, 60, 3) == 0);   // no room
        assert(Play(state, 60, 144, 6) == 1);  // 120 of 144
        assert(Play(state, 60, 240, 8) == 3);  // 4x
        assert(Play(state, 70, 144, 3) == 1);  // 140 of 144
        assert(Play(state, 75, 144, 6) == 1);  // 4 % short: kept, not back and forth
        assert(Play(state, 90, 144, 3) == 0);  // 180 of 144
        assert(Play(state, 60, 0, 5) == 0);    // unknown rate: as it was
        // A load (a frame of three seconds) decides nothing.
        assert(Play(state, 60, 144, 6) == 1);
        assert(state.Frame(3.0, 144) == 1);
    }
    std::puts("notices: ok");
    return 0;
}
