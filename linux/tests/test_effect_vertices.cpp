// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// The effects' vertices half way between two frames (gpu/upscale/effect_vertices.h).
#undef NDEBUG
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

#include "gpu/upscale/effect_vertices.h"

using namespace Vulkan::Effects;

namespace {
constexpr Affine Still{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};
constexpr u64 Cards = 0x4cd21a0f, LayeredSoft = 0xd2a80d7a, Embers = 0xc863cbbc, Trails = 0x4d803411,
              Quads = 0x41ae600f;

u32 W(float f) {
    u32 w;
    std::memcpy(&w, &f, 4);
    return w;
}
float F(u32 w) {
    float f;
    std::memcpy(&f, &w, 4);
    return f;
}
bool Near(u32 word, float value) {
    return std::abs(F(word) - value) < 1e-3f;
}

/// The middle of a draw whose vertices were `old` a frame ago; how many were found there.
std::vector<u32> Middle(u64 shader, const std::vector<u32>& old, const std::vector<u32>& now, u32 expected,
                        const Affine& old_view = Still, const Affine& view = Still) {
    const Layout& layout = *FindLayout(shader);
    const u32 words = layout.stride / 4;
    const History::Key key{shader, 1, 2};
    History history;
    std::vector<u32> out(std::max(old.size(), now.size()));
    history.NextFrame();
    history.Middle(key, layout, old.data(), u32(old.size()) / words, old_view, out.data());
    history.NextFrame();
    out.resize(now.size());
    const u32 found = history.Middle(key, layout, now.data(), u32(now.size()) / words, view, out.data());
    assert(found == expected);
    return out;
}

void Card(std::vector<u32>& v, const Layout& layout, float x, float z, float size, u32 color) {
    const size_t at = v.size();
    v.resize(at + layout.stride / 4);
    u32* p = &v[at];
    u32* m = p + layout.matrix;
    m[0] = m[5] = m[10] = W(1.0f);
    m[3] = W(x);
    m[11] = W(z);
    p[layout.size] = W(size);
    p[layout.color] = color;
}
} // namespace

int main() {
    assert(!FindLayout(0x1234));

    { // Two cards of a flame move; a third is born between them and stays where it is.
        const Layout& cards = *FindLayout(Cards);
        std::vector<u32> old, now;
        Card(old, cards, 0.0f, 10.0f, 1.0f, 0x10203040);
        Card(old, cards, 1.0f, 10.0f, 2.0f, 0xff0000ff);
        Card(now, cards, 0.2f, 10.0f, 1.0f, 0x10203040);
        Card(now, cards, 5.0f, 10.0f, 0.2f, 0x0000ff00);
        Card(now, cards, 1.2f, 10.0f, 2.2f, 0xff0000ff);
        // The first one's picture fades from 7 to 8, the last one's goes on to the next one.
        old[4] = now[4] = 7, old[6] = now[6] = 8, old[9] = 0xabcd1000, now[9] = 0xabcd3000;
        old[24 + 4] = 1, old[24 + 6] = 2, old[24 + 9] = 0xe000;
        now[48 + 4] = 2, now[48 + 6] = 3, now[48 + 9] = 0x1000;
        const auto out = Middle(Cards, old, now, 2);
        assert(Near(out[15], 0.1f) && out[9] == 0xabcd2000 && out[4] == 7);
        assert(Near(out[24 + 15], 5.0f));
        assert(Near(out[48 + 15], 1.1f) && Near(out[48 + 11], 2.1f));
        assert(out[48 + 4] == 1 && out[48 + 6] == 2 && out[48 + 9] == 0xf800);
        // The camera moved instead: half of that.
        Affine moved = Still;
        moved[3] = 1.0f;
        const auto seen = Middle(Cards, old, old, 2, Still, moved);
        assert(Near(seen[15], -0.5f));
    }
    { // A flipbook of 8 by 4 went two pictures on: the one between them, also from row to row.
        const Layout& cards = *FindLayout(Cards);
        const auto card = [&](u32 picture, u32 faded) {
            std::vector<u32> v;
            Card(v, cards, 0.0f, 10.0f, 1.0f, 0xffffffff);
            for (u32 k = 0; k < 2; ++k) {
                v[4 + 2 * k] = W(float((picture + k) % 8) / 8.0f + 0.0625f);
                v[5 + 2 * k] = W(float((picture + k) / 8) / 4.0f + 0.125f);
            }
            v[9] = faded;
            return v;
        };
        for (u32 first = 0; first < 28; ++first) {
            assert(Middle(Cards, card(first, 0xe000), card(first + 2, 0x2000), 1) == card(first + 1, 0x8000));
        }
    }
    { // What swings: the middle of its arc, not of the straight line.
        const Layout& cards = *FindLayout(Cards);
        History history;
        std::vector<u32> out;
        for (const float t : {0.0f, 1.0f, 2.0f}) {
            std::vector<u32> v;
            Card(v, cards, 0.1f * t * t, 10.0f, 1.0f, 0xffffffff);
            out.resize(v.size());
            history.NextFrame();
            history.Middle({Cards, 1, 2}, cards, v.data(), 1, Still, out.data());
        }
        assert(Near(out[15], 0.1f * 1.5f * 1.5f));
    }
    { // Layered pictures slide.
        const Layout& layered = *FindLayout(LayeredSoft);
        std::vector<u32> old, now;
        Card(old, layered, 0.0f, 10.0f, 1.0f, 0xffffffff);
        Card(now, layered, 0.4f, 10.0f, 1.1f, 0xffffffff);
        old[6] = W(0.5f), now[6] = W(0.7f);
        const auto out = Middle(LayeredSoft, old, now, 1);
        assert(Near(out[23], 0.2f) && Near(out[17], 1.05f) && Near(out[6], 0.6f));
    }
    { // A quad: its corners move, its picture changes.
        std::vector<u32> old(4 * 14), now(4 * 14);
        for (u32 i = 0; i < 4; ++i) {
            const float x = float(i & 1), y = float(i >> 1);
            old[i * 14] = W(x), old[i * 14 + 1] = W(y), old[i * 14 + 2] = W(5.0f);
            now[i * 14] = W(x + 0.1f), now[i * 14 + 1] = W(y), now[i * 14 + 2] = W(5.0f);
            old[i * 14 + 7] = W(0.2f * x), old[i * 14 + 11] = W(0.2f * x + 0.2f);
            now[i * 14 + 7] = W(0.2f * x + 0.2f), now[i * 14 + 11] = W(0.2f * x + 0.4f);
            old[i * 14 + 8] = old[i * 14 + 12] = now[i * 14 + 8] = now[i * 14 + 12] = W(y);
            old[i * 14 + 13] = W(0.75f), now[i * 14 + 13] = W(0.75f);
        }
        const auto out = Middle(Quads, old, now, 4);
        for (u32 i = 0; i < 4; ++i) {
            assert(Near(out[i * 14], float(i & 1) + 0.05f));
            assert(out[i * 14 + 7] == now[i * 14 + 7] && Near(out[i * 14 + 13], 0.25f));
        }
    }
    { // A trail stays where it was drawn and grows at its end.
        const auto strip = [](float from, float to) {
            std::vector<u32> v(8 * 14);
            for (u32 i = 0; i < 8; ++i) {
                const float at = from + (to - from) * float(i / 2) / 3.0f;
                v[i * 14] = W(at), v[i * 14 + 1] = W(float(i & 1)), v[i * 14 + 2] = W(10.0f), v[i * 14 + 7] = W(at);
            }
            return v;
        };
        const auto out = Middle(Trails, strip(0.0f, 3.0f), strip(1.0f, 4.0f), 8);
        for (u32 i = 0; i < 8; ++i) {
            assert(Near(out[i * 14], 0.5f + float(i / 2)) && Near(out[i * 14 + 1], float(i & 1)));
        }
    }
    // A bolt's pictures: 24 a second at 60 frames a second. The middle's, once some were seen. Then
    // with frames that take longer and shorter.
    for (const bool uneven : {false, true}) {
        const Layout& layout = *FindLayout(Trails);
        History history;
        u32 right = 0, changes = 0;
        float at = 0.0f;
        for (u32 n = 0; n < 60; ++n) {
            const float length = uneven ? std::array{1.0f, 1.6f, 0.7f, 2.1f, 0.9f}[n % 5] : 1.0f;
            at += length;
            const auto picture = [](float frame) { return std::floor((frame + 0.3f) / 2.5f); };
            std::vector<u32> strip(4 * 14), out(4 * 14);
            for (u32 i = 0; i < 4; ++i) {
                strip[i * 14] = W(float(i / 2)), strip[i * 14 + 1] = W(float(i & 1)), strip[i * 14 + 2] = W(10.0f);
                strip[i * 14 + 7] = W(float(i / 2)), strip[i * 14 + 8] = W((picture(at) + float(i & 1)) / 32.0f);
            }
            history.NextFrame(length);
            history.Middle({Trails, 1, 2}, layout, strip.data(), 4, Still, out.data());
            if (n > 5 && picture(at) == picture(at - length) + 1.0f) {
                ++changes;
                right += Near(out[8], picture(at - 0.5f * length) / 32.0f);
            }
        }
        std::printf("pictures: %u of %u\n", right, changes);
        assert(changes > 20 && right >= (uneven ? changes * 3 / 4 : changes - 1));
    }
    { // A mesh moves with its constants; of two alike, each with its own.
        Constants constants;
        const Constants::Key key{1, 2, 3, 4, 100};
        const auto place = [&](float x) {
            u32 words[100]{W(x), 7};
            constants.Middle(key, words);
            assert(words[1] == 7);
            return F(words[0]);
        };
        constants.NextFrame();
        assert(place(1.0f) == 1.0f && place(10.0f) == 10.0f); // new ones stay
        constants.NextFrame();
        assert(place(12.0f) == 11.0f && place(2.0f) == 1.5f);
        assert(place(12.0f) == 12.0f); // a third one is new
    }
    { // A glow held in a hand that strikes goes with it however fast, what is just born in it too.
        const Layout& layout = *FindLayout(Cards);
        std::vector<u32> old, now;
        for (float size : {0.5f, 1.0f, 2.0f}) {
            Card(old, layout, 0.0f, 5.0f, size, 0xff102030);
            Card(now, layout, 1.2f, 5.0f, size, 0xff102030);
        }
        Card(now, layout, 1.2f, 5.0f, 9.0f, 0xff102030);
        const auto out = Middle(Cards, old, now, 3);
        for (u32 i = 0; i < 4; ++i) {
            assert(Near(out[i * layout.stride / 4 + layout.matrix + 3], 0.6f));
            assert(out[i * layout.stride / 4 + layout.color] >> 24 == (i < 3 ? 0xff : 0x7f)); // half there
        }
    }
    { // Bolts around a weapon: told apart by how each is turned, whatever the bone after it holds.
        Constants constants;
        const Constants::Key key{1, 2, 3, 4, 24, 0};
        const auto turned = [&](float angle, float rest) {
            u32 words[24]{W(std::cos(angle)), W(-std::sin(angle)), 0, W(5.0f), W(std::sin(angle)), W(std::cos(angle)), 0, 0, 0, 0, W(1.0f), 0};
            for (u32 i = 12; i < 24; ++i) {
                words[i] = W(rest);
            }
            constants.Middle(key, words);
            return std::atan2(F(words[4]), F(words[0]));
        };
        constants.NextFrame();
        turned(0.0f, 1.0f), turned(2.0f, 50.0f);
        constants.NextFrame();
        assert(std::abs(turned(2.2f, 1.0f) - 2.1f) < 0.01f && std::abs(turned(0.2f, 50.0f) - 0.1f) < 0.01f);
    }
    { // What is gone in this frame is half there in the middle, and goes with what held it.
        const Layout& layout = *FindLayout(Cards);
        const u32 words = layout.stride / 4;
        std::vector<u32> old, now;
        for (float size : {0.5f, 9.0f, 1.0f, 2.0f}) {
            Card(old, layout, 0.0f, 5.0f, size, 0xff102030);
        }
        for (float size : {0.5f, 1.0f, 2.0f}) {
            Card(now, layout, 1.2f, 5.0f, size, 0xff102030);
        }
        std::vector<u32> out(old.size());
        History history;
        history.NextFrame();
        history.Middle({Cards, 1, 2}, layout, old.data(), 4, Still, out.data());
        assert(history.Leaving().empty());
        history.NextFrame();
        assert(history.Middle({Cards, 1, 2}, layout, now.data(), 3, Still, out.data()) == 3);
        const auto leaving = history.Leaving();
        assert(leaving.size() == words && Near(leaving[layout.matrix + 3], 0.6f));
        assert(Near(leaving[layout.size], 9.0f) && leaving[layout.color] == 0x7f102030);
        history.NextFrame();
        history.Middle({Cards, 1, 2}, layout, now.data(), 3, Still, out.data());
        assert(history.Leaving().empty());
    }
    // A new ribbon of a kind whose rate is known: soon always right. Its frames as far apart as its
    // pictures or further too, and first at another frame rate.
    for (const double each : {2.125, 1.3, 5.14}) {
        Steady::Rate kind;
        for (int k = 0; k < 40; ++k) {
            Steady clock;
            u32 wrong = 0;
            const auto shown = [&](double at) { return u32(std::floor((at + k * 0.05) / each)); };
            double at = 0.0;
            for (int n = 0; n < 400; ++n) {
                const double old = at;
                at += n < 100 ? 3.1 : 2.0;
                if (const u32 steps = shown(at) - shown(old)) {
                    wrong += clock.Next({old, at}, steps, &kind) != shown(0.5 * (old + at)) - shown(old) && n > 100;
                }
            }
            assert(wrong <= 8); // of over 100
        }
    }
    { // A bolt shows one of eight pictures: the one between, from the last one to the first too.
        Constants constants;
        const Constants::Key key{1, 2, 3, 4, 13, 0};
        const auto shown = [&](float picture) {
            u32 words[13]{W(1.0f), 0, 0, 0, 0, W(1.0f), 0, 0, 0, 0, W(1.0f), 0, W(picture)};
            constants.NextFrame();
            constants.Middle(key, words);
            return F(words[12]);
        };
        shown(0.125f);
        assert(shown(0.375f) == 0.25f && shown(0.875f) == 0.625f && shown(0.125f) == 0.0f);
        const float one_on = shown(0.25f);
        assert(one_on == 0.125f || one_on == 0.25f);
    }
    { // An ember that is gone is not taken for another one far away.
        std::vector<u32> old{W(0.0f), W(0.0f), W(10.0f), W(1.0f), 0}, now{W(9.0f), W(0.0f), W(10.0f), W(1.0f), 0};
        assert(Middle(Embers, old, now, 0) == now);
    }
    std::puts("effect vertices: ok");
}
