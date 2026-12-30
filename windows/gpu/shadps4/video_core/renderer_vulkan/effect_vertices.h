// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the game's effects (flames, sparks, embers, smoke) half way between two frames, for the
// generated frame between them. Each of their vertices is one particle, with its own place, size
// and colour: the mean of the two frames' is where it is in the middle. Header only, without
// Vulkan: tests/test_effect_vertices.cpp checks it.
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>
#include <optional>
#include <span>
#include <tuple>
#include <vector>

#include "common/types.h"
#include "video_core/renderer_vulkan/camera_matrices.h"

namespace Vulkan::Effects {

using CameraMatrices::Affine;

/// What a vertex of an effect shader holds, in 4-byte words.
struct Layout {
    u32 stride;
    s32 matrix;    ///< word of its 3x4 matrix to the world; -1: a place in the world at word 0
    u32 size;      ///< word with its size
    u32 color;     ///< word with its colour
    u32 means;     ///< bits: words that are floats, the mean of both frames in the middle
    u32 bytes;     ///< bits: words that are four bytes (colours), likewise
    s32 tile;      ///< its flipbook, or none: the picture shown (two words)...
    s32 path = -1; ///< a strip behind something: word with how far along its path a vertex is, and
                   ///< after it the row of its picture
    u32 next = 6;  ///< ...the one after it (two)...
    u32 fade = 9;  ///< ...and how far it has faded into it (the low 16 bits)
    bool fade_float = false; ///< or a float
};

/// None: not an effect whose vertices are known.
inline const Layout* FindLayout(u64 vertex_shader) {
    static constexpr Layout Cards{96, 12, 11, 3, 0x800, 1u << 3, 4};
    // Two or three pictures that slide over each other.
    static constexpr Layout Layered{112, 16, 0, 3, 0xfff0, 1u << 3, -1};
    static constexpr Layout LayeredSoft{128, 20, 17, 3, 0x3fff0, 1u << 3, -1};
    static constexpr Layout Embers{20, -1, 3, 4, 0x8, 1u << 4, -1};
    static constexpr Layout Streaks{48, -1, 0, 4, 0xee0, 1u << 4 | 1u << 8, -1};
    static constexpr Layout Trails{56, -1, 0, 4, 0, 0x78, -1, 7};
    static constexpr Layout Quads{56, -1, 0, 6, 0, 1u << 6, 7, -1, 11, 13, true};
    switch (vertex_shader) {
    case 0x4cd21a0f:
    case 0x4dde1a10:
        return &Cards;
    case 0x8b2c5098:
        return &Layered;
    case 0xd2a80d7a:
        return &LayeredSoft;
    case 0xc863cbbc:
        return &Embers;
    case 0xdf0f1658:
        return &Streaks;
    case 0x41ae600f:
        return &Quads;
    case 0x0934da13: // its bump map
    case 0x4d803411:
        return &Trails;
    }
    return nullptr;
}

/// The inverse of a rotation and translation.
inline Affine InverseRigid(const Affine& m) {
    Affine out{};
    for (int r = 0; r < 3; ++r) {
        for (int c = 0; c < 3; ++c) {
            out[r * 4 + c] = m[c * 4 + r];
            out[r * 4 + 3] -= m[c * 4 + r] * m[c * 4 + 3];
        }
    }
    return out;
}

struct Point {
    float x, y, z;
};
inline Point Transform(const Affine& m, Point p) {
    return {m[0] * p.x + m[1] * p.y + m[2] * p.z + m[3], m[4] * p.x + m[5] * p.y + m[6] * p.z + m[7],
            m[8] * p.x + m[9] * p.y + m[10] * p.z + m[11]};
}

/// What changes at a steady rate, a few frames apart (the picture of a bolt, the point a ribbon
/// starts at): how it is in the middle follows from when it changed before.
struct Steady {
    static constexpr u32 Kept = 32;
    /// After `from`, at `to` at the latest.
    struct Change {
        double from, to;
        u32 nth = 0; ///< of all of them
    };
    /// The time from one change to the next is between these.
    struct Rate {
        double shortest = 0.0, longest = 1e9;
        u32 pictures = 0; ///< of its sheet, as far as seen (ribbons)
    };
    u32 count = 0;
    std::array<Change, Kept> changes{};

    /// It changed between the other frame and this one (`now`: their times), `steps` times: how many
    /// of them half way? `kind`: what others of its kind have shown of their rate; this one adds to it.
    u32 Next(Change now, u32 steps, Rate* kind = nullptr) {
        now.nth = (count ? changes[count - 1].nth : 0) + steps;
        for (const u32 nth : {now.nth - steps + 1, now.nth}) { // the first and the last of them
            if (count == Kept) {
                std::rotate(changes.begin(), changes.begin() + 1, changes.end());
                --count;
            }
            changes[count++] = {now.from, now.to, nth};
            if (steps == 1) {
                break;
            }
        }
        // The rates that fit each two changes fit them all.
        Rate rate{};
        for (u32 i = 0; i < count; ++i) {
            for (u32 k = i + 1; k < count; ++k) {
                rate = Both(rate, {(changes[k].from - changes[i].to) / (changes[k].nth - changes[i].nth),
                                   (changes[k].to - changes[i].from) / (changes[k].nth - changes[i].nth)});
            }
        }
        if (rate.longest < rate.shortest - Slack) { // not steady: from here on
            changes[0] = now;
            count = 1;
            return (steps + 1) / 2;
        }
        if (kind) {
            const Rate alike = Both(rate, *kind);
            const bool fits = alike.longest >= alike.shortest - Slack;
            if (count > 5 && (!fits || rate.longest - rate.shortest < kind->longest - kind->shortest)) {
                kind->shortest = rate.shortest;
                kind->longest = rate.longest;
            }
            rate = fits ? alike : rate;
        }
        if (rate.longest > 1e8) {
            return (steps + 1) / 2; // one change tells nothing yet
        }
        double weight = 0.0, sum = 0.0;
        for (u32 k = 0; k <= 16; ++k) {
            const double each = std::lerp(rate.shortest, rate.longest, k / 16.0);
            double from = now.from, to = now.to;
            for (u32 i = 0; i + 1 < count; ++i) {
                from = std::max(from, changes[i].from + each * (now.nth - changes[i].nth));
                to = std::min(to, changes[i].to + each * (now.nth - changes[i].nth));
            }
            const double fits = std::max(to - from, 0.0) + Slack;
            weight += fits;
            // Of an odd number, the one in their middle: it was before half way or after.
            sum += (0.5 * (from + to) - 0.5 * each * (steps - 1)) * fits;
        }
        return steps / 2 + (steps % 2 && sum < 0.5 * (now.from + now.to) * weight);
    }

private:
    static constexpr double Slack = 1e-6;
    static Rate Both(Rate a, Rate b) {
        return {std::max(a.shortest, b.shortest), std::min(a.longest, b.longest)};
    }
};

/// The rate each kind of effect has shown: a new one knows it from its first change.
struct KindRates {
    std::vector<std::tuple<u64, u64, Steady::Rate>> known;

    Steady::Rate& Of(const auto& key) {
        for (auto& [vertex, pixel, rate] : known) {
            if (vertex == key.vertex_shader && pixel == key.pixel_shader) {
                return rate;
            }
        }
        return std::get<2>(known.emplace_back(key.vertex_shader, key.pixel_shader, Steady::Rate{}));
    }
};

class History {
public:
    struct Key {
        u64 vertex_shader, pixel_shader;
        u32 blend;
        bool operator==(const Key&) const = default;
    };

    /// `step`: the frame `step` frames ago is the other one (tests: 1 in the game).
    explicit History(u32 step = 1) : frames(step + 1) {}

    /// `time`: the effects' own, since the frame before (any unit).
    void NextFrame(double time = 1.0) {
        const double at = frames[0].at + time;
        std::rotate(frames.begin(), frames.end() - 1, frames.end());
        frames[0].at = at;
        frames[0].draws.clear();
        frames[0].words.clear();
        frames[0].moved.clear();
    }
    void Clear() {
        for (auto& frame : frames) {
            frame.draws.clear();
            frame.words.clear();
            frame.moved.clear();
        }
    }

    /// The `count` vertices of a draw, as they are in the middle, into `out` (as many words).
    /// `view`: this frame's world to view matrix. Returns how many were found in the other frame.
    u32 Middle(const Key& key, const Layout& layout, const u32* vertices, u32 count,
               const Affine& view, u32* out) {
        const u32 words = layout.stride / 4;
        leaving.clear();
        Frame& now = frames.front();
        const Draw draw{key, u32(now.words.size()), count, view, false};
        now.draws.push_back(draw);
        now.words.insert(now.words.end(), vertices, vertices + size_t(count) * words);
        now.moved.resize(now.words.size(), std::numeric_limits<float>::quiet_NaN());
        std::memcpy(out, vertices, size_t(count) * layout.stride);

        Frame& before = frames.back();
        const Affine inverse = InverseRigid(view);
        places.resize(count);
        for (u32 i = 0; i < count; ++i) {
            places[i] = Read(layout, vertices + i * words, view);
        }
        if (layout.path >= 0) {
            return Trail(layout, vertices, draw, before, out);
        }
        Draw* other = nullptr;
        float least = 1.0f;
        // All at one point: they are held to something, and go where it goes however fast (the glow of
        // the Tonitrus in a hand that strikes). Their own looks then tell which is which.
        const auto at_one = [](const Point& a, const Point& b) {
            return std::hypot(a.x - b.x, a.y - b.y, a.z - b.z) < 0.01f;
        };
        const bool held = count > 1 && std::ranges::all_of(places, [&](const Particle& p) {
            return at_one(p.world, places[0].world);
        });
        Point way{0.0f, 0.0f, 0.0f}; // what holds them went this far
        float nearest = 1e9f;
        for (Draw& d : before.draws) {
            if ((d.used && !held) || !(d.key == key)) {
                continue;
            }
            // The same emitter: its first particles are near where they were.
            const u32 n = std::min({count, d.count, 8u});
            float sum = std::abs(float(count) - float(d.count)) / float(count + d.count);
            old_places.resize(d.count);
            for (u32 i = 0; i < d.count && (held || i < n); ++i) {
                old_places[i] = Read(layout, &before.words[d.first + i * words], d.view);
            }
            Point went{0.0f, 0.0f, 0.0f};
            if (held && std::ranges::all_of(old_places, [&](const Particle& p) {
                    return at_one(p.world, old_places[0].world);
                })) {
                const Point &to = places[0].world, &from = old_places[0].world;
                const float apart = std::hypot(to.x - from.x, to.y - from.y, to.z - from.z);
                if (apart < 0.3f * std::abs(places[0].seen.z)) {
                    went = {to.x - from.x, to.y - from.y, to.z - from.z};
                    sum += 0.1f * apart; // of two alike, the nearest
                    if (!other && apart < nearest) { // new looks every frame: where at least
                        nearest = apart;
                        way = went;
                    }
                }
            }
            for (u32 i = 0; i < n; ++i) {
                sum += Apart(Gone(old_places[i], went), places[i]) / float(n);
            }
            if (!d.used && sum < least) {
                least = sum;
                other = &d;
                way = went;
            }
        }
        const Affine& old_view = other ? other->view : before.draws.empty() ? view : before.draws[0].view;
        match.assign(count, -1);
        if (other) {
            other->used = true;
            old_places.resize(other->count);
            for (u32 i = 0; i < other->count; ++i) {
                old_places[i] = Gone(Read(layout, &before.words[other->first + i * words], other->view), way);
            }
            Align();
        }
        u32 found = 0;
        for (u32 i = 0; i < count; ++i) {
            const u32* old = match[i] >= 0 ? &before.words[other->first + u32(match[i]) * words] : nullptr;
            found += old != nullptr;
            Mix(layout, vertices + i * words, old, old_view, view, inverse, places[i].seen, out + i * words);
            if (old) {
                const size_t at = other->first + u32(match[i]) * words;
                Bend(layout, vertices + i * words, old, &before.moved[at], &now.moved[draw.first + i * words],
                     out + i * words);
            } else { // just born: with what holds it
                Move(layout, out + i * words, way, -0.5f);
                if (!before.draws.empty()) {
                    // In the middle it was there or not: half of it errs least (measured: 0.3 to 0.6).
                    HalfThere(out[i * words + layout.color]);
                }
            }
        }
        const bool corners = layout.matrix < 0 && layout.tile >= 0; // four vertices each
        if (other && !corners) {
            kept.assign(other->count, false);
            for (const s32 i : match) {
                if (i >= 0) {
                    kept[i] = true;
                }
            }
            for (u32 i = 0; i < other->count; ++i) {
                if (kept[i]) {
                    continue;
                }
                const u32* old = &before.words[other->first + i * words];
                const size_t at = leaving.size();
                leaving.insert(leaving.end(), old, old + words);
                Mix(layout, old, old, old_view, view, inverse, Transform(view, Read(layout, old, view).world),
                    &leaving[at]);
                Move(layout, &leaving[at], way, 0.5f);
                HalfThere(leaving[at + layout.color]);
            }
        }
        return found;
    }
    /// The particles of the last draw's other frame that are gone in this one, as they are in the
    /// middle: to be drawn after its own. In the same layout.
    std::span<const u32> Leaving() const {
        return leaving;
    }

private:
    struct Draw {
        Key key;
        u32 first, count;
        Affine view;
        bool used;
        Steady picture{}, start{}; ///< of a ribbon
        bool starts_held = false;  ///< its start stays for a while, then leaps
    };
    struct Frame {
        double at = 0.0; ///< the effects' time
        std::vector<Draw> draws;
        std::vector<u32> words;
        std::vector<float> moved; ///< of the words that place a particle: since the other frame; NaN: not known
    };

    static float Float(u32 word) {
        float f;
        std::memcpy(&f, &word, 4);
        return f;
    }
    static u32 Word(float f) {
        u32 w;
        std::memcpy(&w, &f, 4);
        return w;
    }
    struct Particle {
        Point world, seen; ///< its place, in the world and in view space
        Point axis;        ///< its turn (matrix), or zero
        float size;        ///< zero: not known
        u32 color;
        std::array<float, 2> picture, next; ///< of its flipbook
    };
    static Particle Read(const Layout& layout, const u32* v, const Affine& view) {
        Particle p{};
        if (layout.matrix >= 0) {
            const u32* m = v + layout.matrix;
            p.world = {Float(m[3]), Float(m[7]), Float(m[11])};
            const Point x{Float(m[0]), Float(m[4]), Float(m[8])};
            const float length = std::sqrt(x.x * x.x + x.y * x.y + x.z * x.z);
            if (length > 0.0f) {
                p.axis = {x.x / length, x.y / length, x.z / length};
            }
        } else {
            p.world = {Float(v[0]), Float(v[1]), Float(v[2])};
        }
        p.seen = Transform(view, p.world);
        p.size = layout.size ? Float(v[layout.size]) : 0.0f;
        p.color = v[layout.color];
        if (layout.tile >= 0) {
            std::memcpy(&p.picture, v + layout.tile, 8);
            std::memcpy(&p.next, v + layout.next, 8);
        }
        return p;
    }
    using Picture = std::array<float, 2>;
    /// Whether a flipbook went two pictures on between two frames: is `now` the one after `next`?
    /// They lie in rows, left to right.
    static bool TwoOn(Picture old, Picture next, Picture now, Picture now_next) {
        const float wide = std::max(next[0] - old[0], now_next[0] - now[0]);
        if (!(wide > 0.0f)) {
            return false;
        }
        const float on = next[0] + wide;
        return on < 1.0f ? now[1] == next[1] && std::abs(now[0] - on) < 0.1f * wide
                         : now[1] > next[1] && now[0] < wide;
    }
    static void Move(const Layout& layout, u32* v, const Point& way, float part) {
        const u32 at = layout.matrix >= 0 ? u32(layout.matrix) + 3 : 0, next = layout.matrix >= 0 ? 4 : 1;
        v[at] = Word(Float(v[at]) + part * way.x);
        v[at + next] = Word(Float(v[at + next]) + part * way.y);
        v[at + 2 * next] = Word(Float(v[at + 2 * next]) + part * way.z);
    }
    static void HalfThere(u32& color) {
        color = (color & 0xffffff) | (color >> 25 << 24);
    }
    static Particle Gone(Particle p, const Point& way) {
        p.world = {p.world.x + way.x, p.world.y + way.y, p.world.z + way.z};
        return p;
    }
    /// How different two particles are, the earlier one first: 1 or more, not the same one a frame later. Flames of one
    /// torch lie closer together than it moves in a frame: size, turn and colour tell them apart.
    static float Apart(const Particle& a, const Particle& b) {
        const float x = a.world.x - b.world.x, y = a.world.y - b.world.y, z = a.world.z - b.world.z;
        float d = std::sqrt(x * x + y * y + z * z) / (0.3f * std::max(std::abs(b.seen.z), 0.1f));
        const float most = std::max(std::abs(a.size), std::abs(b.size));
        if (most > 0.0f) {
            // Not more: what was just born grows fast.
            d += std::min(5.0f * std::abs(a.size - b.size) / most, 0.4f);
        }
        const float ax = a.axis.x - b.axis.x, ay = a.axis.y - b.axis.y, az = a.axis.z - b.axis.z;
        d += std::sqrt(ax * ax + ay * ay + az * az);
        for (u32 byte = 0; byte < 24; byte += 8) { // not its alpha: they fade in and out
            d += std::abs(float(a.color >> byte & 255) - float(b.color >> byte & 255)) / 128.0f;
        }
        // Its flipbook goes on from picture to picture.
        d += a.picture == b.picture || a.next == b.picture || TwoOn(a.picture, a.next, b.picture, b.next)
                 ? 0.0f
                 : 0.5f;
        return d < 1.0f ? d : 1.0f; // NaN: apart
    }

    /// A strip's place at `path`, between its vertices of one side.
    static Point Along(const Layout& layout, const u32* strip, u32 count, u32 side, float path) {
        const u32 words = layout.stride / 4;
        const auto at = [&](u32 i) { return Float(strip[i * words + u32(layout.path)]); };
        u32 b = side + 2;
        while (b + 2 < count && at(b) < path) {
            b += 2;
        }
        const u32 *p = strip + (b - 2) * words, *q = strip + b * words;
        const float gap = at(b) - at(b - 2);
        const float t = gap > 0.0f ? std::clamp((path - at(b - 2)) / gap, 0.0f, 1.0f) : 1.0f;
        const auto mix = [&](u32 k) { return Float(p[k]) + t * (Float(q[k]) - Float(p[k])); };
        return {mix(0), mix(1), mix(2)};
    }
    /// A trail stays where it was drawn: it grows at its end and is forgotten at its start. In the
    /// middle, half way along the same path, but for its end: that moves, half way between both.
    u32 Trail(const Layout& layout, const u32* strip, const Draw& draw, Frame& before, u32* out) {
        const u32 words = layout.stride / 4, count = draw.count, path = u32(layout.path);
        if (count < 4 || count % 2) {
            return 0;
        }
        const auto place = [&](const u32* v, u32 i) {
            return Point{Float(v[i * words]), Float(v[i * words + 1]), Float(v[i * words + 2])};
        };
        Draw* other = nullptr;
        const float far_off = std::max(std::abs(Transform(draw.view, place(strip, 0)).z), 0.1f);
        float least = 0.3f * far_off;
        bool goes_on = false;
        for (Draw& d : before.draws) {
            if (d.used || !(d.key == draw.key) || d.count != count) {
                continue;
            }
            float apart = 0.0f;
            for (u32 i = 0; i < count; ++i) {
                const Point a = place(&before.words[d.first], i), b = place(strip, i);
                apart += std::hypot(a.x - b.x, a.y - b.y, a.z - b.z) / float(count);
            }
            // Several swing side by side: what tells them apart is what they left behind, the old
            // ribbon where the new one still has it.
            const u32* then = &before.words[d.first];
            const float from = Float(then[path]), to = Float(then[(count - 1) * words + path]);
            float off = 0.0f;
            u32 kept = 0;
            for (u32 i = 0; i < count; ++i) {
                const float at = Float(strip[i * words + path]);
                if (at >= from && at <= to) {
                    const Point a = Along(layout, then, count, i % 2, at), b = place(strip, i);
                    off += std::hypot(a.x - b.x, a.y - b.y, a.z - b.z);
                    ++kept;
                }
            }
            if (kept) {
                apart = off / float(kept);
            }
            // One that shares a stretch of its path before any that is only near.
            const bool first = kept && !goes_on && apart < 0.3f * far_off;
            if (first || (apart < least && (kept || !goes_on))) {
                least = apart;
                other = &d;
                goes_on = kept != 0;
            }
        }
        if (!other) {
            return 0;
        }
        other->used = true;
        const u32* old = &before.words[other->first];
        const u32 row = path + 1;
        Draw& now = frames.front().draws.back();
        now.picture = other->picture;
        now.start = other->start;
        const Steady::Change since{before.at, frames.front().at};
        // Its pictures lie one under the other: on by so many, the first after the last.
        Steady::Rate& kind = rates.Of(draw.key);
        const float tall = std::abs(Float(strip[words + row]) - Float(strip[row]));
        const auto nth = [&](const u32* v) { return s32(std::lround(std::min(Float(v[row]), Float(v[words + row])) / tall)); };
        float shown = 0.0f; // half way: so much further down than in this frame
        if (tall > 1e-3f && tall < 1.0f && nth(strip) >= 0 && nth(old) >= 0) {
            kind.pictures = std::max({kind.pictures, u32(nth(strip)) + 1, u32(nth(old)) + 1});
            s32 steps = nth(strip) - nth(old);
            steps += steps < 0 ? s32(kind.pictures) : 0;
            if (steps) {
                const s32 half = (nth(old) + s32(now.picture.Next(since, u32(steps), &kind))) % s32(kind.pictures);
                shown = tall * float(half - nth(strip));
            }
        }
        const float leap = std::abs(Float(old[path]) - Float(strip[path]));
        const auto end = [&](const u32* v) { return Float(v[(count - 1) * words + path]); };
        const float least_leap = 1e-3f * std::abs(end(strip) - Float(strip[path]));
        now.starts_held = other->starts_held || std::ranges::contains(held_kinds, draw.key);
        if (!now.starts_held && leap < least_leap && std::abs(end(strip) - end(old)) > least_leap) {
            now.starts_held = true;
            held_kinds.push_back(draw.key); // the next ones of its kind from their first frame
        }
        // Its points are those of the ribbon that starts where the middle's does.
        const u32* like = leap >= least_leap && !now.start.Next(since, 1, &leaps.Of(draw.key)) ? old : strip;
        // What its end does, along the arc it swings.
        const auto bend = [&](u32 k) {
            const float to = Float(strip[k]) - Float(old[k]);
            frames.front().moved[draw.first + k] = to;
            return Bent(before.moved[other->first + k], to);
        };
        const float end_at = 0.5f * (end(old) + end(strip)) + bend((count - 1) * words + path);
        const Affine inverse = InverseRigid(draw.view);
        Affine half_way;
        for (u32 k = 0; k < 12; ++k) {
            half_way[k] = 0.5f * (draw.view[k] + other->view[k]);
        }
        const bool shared = Float(strip[path]) < end(old) && Float(old[path]) < end(strip);
        for (u32 i = 0; i < count; ++i) {
            const Point a = place(old, i), b = place(strip, i);
            Point p{0.5f * (a.x + b.x) + bend(i * words), 0.5f * (a.y + b.y) + bend(i * words + 1),
                    0.5f * (a.z + b.z) + bend(i * words + 2)};
            float at = 0.5f * (Float(old[i * words + path]) + Float(strip[i * words + path]));
            if (now.starts_held) {
                // A curve through points that stay, one between each two, and its end: only that
                // moves, and with it the two points between that lean on it (Catmull-Rom). Its start
                // stays, in the shortest one too.
                const u32 last = count - 2 + i % 2, from_end = (last - i) / 2;
                const float leans = i < 2 ? 0.0f : from_end == 0 ? 1.0f : from_end == 1 ? 0.5f : from_end == 3 ? -0.0625f : 0.0f;
                const Point tip{
                    0.5f * (Float(old[last * words]) + Float(strip[last * words])) + bend(last * words),
                    0.5f * (Float(old[last * words + 1]) + Float(strip[last * words + 1])) + bend(last * words + 1),
                    0.5f * (Float(old[last * words + 2]) + Float(strip[last * words + 2])) + bend(last * words + 2)};
                const Point was = place(like, last), on = place(like, i);
                p = {on.x + leans * (tip.x - was.x), on.y + leans * (tip.y - was.y), on.z + leans * (tip.z - was.z)};
                at = Float(like[i * words + path]) + leans * (end_at - end(like));
            } else if (shared) {
                const Point on = Along(layout, at < end(old) ? old : strip, count, i % 2, at);
                const float from_start = float(i / 2) / float(count / 2 - 1);
                const float t = from_start * from_start * from_start * from_start;
                p = {on.x + t * (p.x - on.x), on.y + t * (p.y - on.y), on.z + t * (p.z - on.z)};
            }
            p = Transform(inverse, Transform(half_way, p)); // seen from half way too
            u32* to = out + i * words;
            to[0] = Word(p.x);
            to[1] = Word(p.y);
            to[2] = Word(p.z);
            to[path] = Word(at);
            to[row] = Word(Float(strip[i * words + row]) + shown);
            MeanBytes(layout, strip + i * words, old + i * words, to);
        }
        return count;
    }

    /// Pairs the particles in their order, which the game keeps: some die, some are born.
    void Align() {
        const s32 n = s32(places.size()), m = s32(old_places.size());
        if (n == m) {
            bool same = true;
            for (s32 i = 0; i < n && same; ++i) {
                same = Apart(old_places[i], places[i]) < 0.05f;
            }
            if (same) {
                for (s32 i = 0; i < n; ++i) {
                    match[i] = i;
                }
                return;
            }
        }
        constexpr s32 Band = 12;
        constexpr float Gap = 0.35f; // one left out, in either frame
        const s32 low = std::min(m - n, 0) - Band, width = std::abs(m - n) + 2 * Band + 1;
        cost.assign(size_t(n + 1) * width, 1e9f);
        const auto at = [&](s32 i, s32 j) -> float& { return cost[size_t(i) * width + (j - i - low)]; };
        const auto inside = [&](s32 i, s32 j) { return j >= 0 && j <= m && j - i >= low && j - i < low + width; };
        for (s32 i = 0; i <= n; ++i) {
            for (s32 j = std::max(0, i + low); j <= std::min(m, i + low + width - 1); ++j) {
                float best = i == 0 && j == 0 ? 0.0f : 1e9f;
                if (i > 0 && inside(i - 1, j)) best = std::min(best, at(i - 1, j) + Gap);
                if (j > 0 && inside(i, j - 1)) best = std::min(best, at(i, j - 1) + Gap);
                if (i > 0 && j > 0) best = std::min(best, at(i - 1, j - 1) + Apart(old_places[j - 1], places[i - 1]));
                at(i, j) = best;
            }
        }
        for (s32 i = n, j = m; i > 0 && j > 0;) {
            const float here = at(i, j), apart = Apart(old_places[j - 1], places[i - 1]);
            if (here >= at(i - 1, j - 1) + apart - 1e-5f) {
                match[--i] = apart < 1.0f ? j - 1 : -1;
                --j;
            } else if (inside(i - 1, j) && here >= at(i - 1, j) + Gap - 1e-5f) {
                --i;
            } else {
                --j;
            }
        }
    }

    static void Mix(const Layout& layout, const u32* now, const u32* old, const Affine& old_view,
                    const Affine& view, const Affine& inverse, Point seen, u32* out) {
        if (layout.matrix >= 0) {
            // The mean as seen: half way of the camera's own movement too.
            Affine m, before;
            std::memcpy(&m, now + layout.matrix, sizeof(m));
            std::memcpy(&before, (old ? old : now) + layout.matrix, sizeof(before));
            m = CameraMatrices::MultiplyAffine(view, m);
            before = CameraMatrices::MultiplyAffine(old_view, before);
            for (u32 k = 0; k < 12; ++k) {
                m[k] = 0.5f * (m[k] + before[k]);
            }
            m = CameraMatrices::MultiplyAffine(inverse, m);
            std::memcpy(out + layout.matrix, &m, sizeof(m));
        } else {
            const u32* from = old ? old : now;
            const Point before = Transform(old_view, {Float(from[0]), Float(from[1]), Float(from[2])});
            const Point place = Transform(inverse, {0.5f * (seen.x + before.x), 0.5f * (seen.y + before.y),
                                                    0.5f * (seen.z + before.z)});
            out[0] = Word(place.x);
            out[1] = Word(place.y);
            out[2] = Word(place.z);
        }
        if (!old) {
            return;
        }
        if (layout.tile >= 0) {
            const u32 at = u32(layout.tile), next = layout.next, fade = layout.fade;
            const auto picture = [](const u32* v) { return Picture{Float(v[0]), Float(v[1])}; };
            const bool same = std::memcmp(now + at, old + at, 8) == 0;
            const bool two = !same && TwoOn(picture(old + at), picture(old + next), picture(now + at),
                                            picture(now + next));
            if (same || two || std::memcmp(now + at, old + next, 8) == 0) { // or one picture further on
                const auto faded = [&](const u32* v) {
                    return layout.fade_float ? u32(std::clamp(Float(v[fade]), 0.0f, 1.0f) * 65535.0f) : v[fade] & 0xffff;
                };
                const u32 half = (faded(old) + faded(now) + (same ? 0 : two ? 0x20000 : 0x10000)) / 2;
                if (two) {
                    std::memcpy(out + at, old + next, 8);
                    std::memcpy(out + next, now + at, 8);
                } else if (half < 0x10000) {
                    std::memcpy(out + at, old + at, 8);
                    std::memcpy(out + next, old + next, 8);
                }
                out[fade] = layout.fade_float ? Word(float(half & 0xffff) / 65535.0f)
                                              : (now[fade] & 0xffff0000) | (half & 0xffff);
            }
        }
        for (u32 k = 0; k < layout.stride / 4; ++k) {
            if (layout.means >> k & 1) {
                out[k] = Word(0.5f * (Float(now[k]) + Float(old[k])));
            }
        }
        MeanBytes(layout, now, old, out);
    }
    /// What swings goes along an arc: how far the middle of a curve through its last three places is
    /// from the mean of the last two.
    static float Bent(float moved_before, float moved) {
        const float bend = 0.125f * (moved_before - moved); // NaN: not known
        return std::abs(bend) < 0.25f * std::abs(moved) ? bend : 0.0f; // more: a leap, no curve
    }
    static void Bend(const Layout& layout, const u32* now, const u32* old, const float* moved_before,
                     float* moved, u32* out) {
        const u32 first = layout.matrix >= 0 ? u32(layout.matrix) : 0, count = layout.matrix >= 0 ? 12 : 3;
        for (u32 k = first; k < first + count; ++k) {
            moved[k] = Float(now[k]) - Float(old[k]);
            out[k] = Word(Float(out[k]) + Bent(moved_before[k], moved[k]));
        }
    }
    static void MeanBytes(const Layout& layout, const u32* now, const u32* old, u32* out) {
        for (u32 k = 0; k < layout.stride / 4; ++k) {
            if (layout.bytes >> k & 1) {
                out[k] = (now[k] & old[k]) + (((now[k] ^ old[k]) >> 1) & 0x7f7f7f7f); // of each byte
            }
        }
    }

    std::vector<Frame> frames; ///< this one first
    KindRates rates; ///< of the pictures of ribbons
    KindRates leaps; ///< of their starts
    std::vector<Key> held_kinds; ///< ribbons seen to start at points that stay
    std::vector<Particle> places, old_places;
    std::vector<s32> match;
    std::vector<bool> kept;
    std::vector<u32> leaving;
    std::vector<float> cost;
};

/// Meshes (bolts, tentacles, auras): what moves them are their shader's constants, the camera's and
/// their bones' matrices. Half way between two frames, near enough: the mean of each number.
class Constants {
public:
    static constexpr u32 NoBone = ~0u;
    struct Key {
        u64 vertex_shader, pixel_shader, vertices;
        u32 count, words;
        u32 bone = NoBone; ///< where the matrix (3x4) that places it is among the words
        bool operator==(const Key&) const = default;
    };
    explicit Constants(u32 step = 1) : frames(step + 1) {}

    /// `time`: the effects' own, since the frame before (any unit).
    void NextFrame(double time = 1.0) {
        const double at = frames[0].at + time;
        std::rotate(frames.begin(), frames.end() - 1, frames.end());
        frames[0] = {};
        frames[0].at = at;
    }
    void Clear() {
        std::ranges::fill(frames, Frame{});
    }
    /// Makes `words` (key.words of them) the middle's. False: the mesh was not there a frame ago.
    bool Middle(const Key& key, u32* words) {
        Frame& now = frames.front();
        now.draws.push_back({key, u32(now.words.size()), false});
        now.words.insert(now.words.end(), words, words + key.words);
        for (float& grid = Grid(key); const u32 word : std::span{words, key.words}) {
            const float x = Float(word);
            while (InSheet(x) && x * grid != std::floor(x * grid)) {
                grid *= 2.0f;
            }
        }
        Frame& before = frames.back();
        Draw* other = nullptr;
        // Of several alike, the nearest. Each number counts for its own size: a light that flickers is
        // not to outweigh the turn that tells two bolts apart. Past this it is another one.
        // With a bone, only that tells: what follows it may be left over from any other draw.
        float least = key.bone != NoBone ? 0.5f : 0.018f * float(key.words);
        for (Draw& draw : before.draws) {
            if (draw.used || !(draw.key == key)) {
                continue;
            }
            float apart = key.bone != NoBone ? Apart(words + key.bone, &before.words[draw.first + key.bone]) : 0.0f;
            for (u32 i = 0; key.bone == NoBone && i < key.words; ++i) {
                const float a = Float(words[i]), b = Float(before.words[draw.first + i]);
                const float d = std::abs(a - b) / (std::max(std::abs(a), std::abs(b)) + 0.01f);
                apart += d <= 2.0f ? d : 0.0f; // not NaN
            }
            if (apart < least) {
                least = apart;
                other = &draw;
            }
        }
        const auto place = [&](u32* of, u32 axis) -> u32& { return of[key.bone + 4 * axis + 3]; };
        if (!other) {
            if (key.bone == NoBone || before.draws.empty()) {
                return false;
            }
            // A new bolt: as it is, with what holds it. (Over half of them were there half way.)
            for (u32 axis = 0; axis < 3; ++axis) {
                const float at = Float(place(words, axis)) - 0.5f * now.way[axis];
                std::memcpy(&place(words, axis), &at, 4);
            }
            return true;
        }
        other->used = true;
        Draw& mine = now.draws.back();
        for (u32 axis = 0; key.bone != NoBone && axis < 3; ++axis) {
            now.way[axis] = Float(place(words, axis)) - Float(place(&before.words[other->first], axis));
        }
        mine.picture = other->picture;
        std::optional<u32> changed; // so many pictures on, half way
        for (u32 i = 0; i < key.words; ++i) {
            const u32 old = before.words[other->first + i];
            const float a = Float(words[i]), b = Float(old);
            if (words[i] != old && InSheet(a) && InSheet(b)) {
                // Which picture of a sheet it shows (a bolt has eight): the one between, no mean.
                const float grid = Grid(key), ahead = Ahead(a, b, grid);
                const u32 steps = ahead <= 4.0f ? u32(ahead) : 1;
                if (!changed) {
                    changed = mine.picture.Next({before.at, now.at}, steps, &rates.Of(key));
                }
                float half = ahead <= 4.0f ? b + float(*changed) / grid : *changed ? a : b;
                half -= std::floor(half);
                std::memcpy(&words[i], &half, 4);
            } else if (words[i] != old && std::isfinite(a) && std::isfinite(b)) {
                const float mean = 0.5f * a + 0.5f * b;
                std::memcpy(&words[i], &mean, 4);
            }
        }
        return true;
    }

private:
    /// A place in a sheet of pictures: its sides have 2, 4, 8 or 16.
    static bool InSheet(float x) {
        return x >= 0.0f && x < 1.0f && x * 16.0f == std::floor(x * 16.0f);
    }
    /// So many pictures from `b` on to `a`, and from the last one to the first.
    static float Ahead(float a, float b, float grid) {
        return (a - b) * grid + (a < b ? grid : 0.0f);
    }
    /// How many pictures a side of its sheet has, as far as seen.
    float& Grid(const Key& key) {
        for (auto& [vertex, pixel, grid] : grids) {
            if (vertex == key.vertex_shader && pixel == key.pixel_shader) {
                return grid;
            }
        }
        return std::get<2>(grids.emplace_back(key.vertex_shader, key.pixel_shader, 2.0f));
    }
    static float Float(u32 word) {
        float f;
        std::memcpy(&f, &word, 4);
        return f;
    }
    /// Between two bones: the metres, and how much of the turn and size is another.
    static float Apart(const u32* one, const u32* other) {
        float turn = 0.0f, size = 1e-6f, way = 0.0f;
        for (u32 i = 0; i < 12; ++i) {
            const float a = Float(one[i]), b = Float(other[i]);
            if (i % 4 == 3) {
                way += (a - b) * (a - b);
            } else {
                turn += std::abs(a - b);
                size += 0.5f * (std::abs(a) + std::abs(b));
            }
        }
        return turn / size + std::sqrt(way);
    }
    struct Draw {
        Key key;
        u32 first;
        bool used;
        Steady picture{};
    };
    struct Frame {
        std::array<float, 3> way{}; ///< the last bolt that was there before went
        double at = 0.0;
        std::vector<Draw> draws;
        std::vector<u32> words;
    };
    std::vector<Frame> frames; ///< this one first
    std::vector<std::tuple<u64, u64, float>> grids;
    KindRates rates;
};

} // namespace Vulkan::Effects
