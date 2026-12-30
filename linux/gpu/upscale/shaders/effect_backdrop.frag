// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the scene without effects, and its depth, half way to the frame before: what the effects
// of the middle are drawn over, and hidden by (vk_effect_middle.cpp).
// COPY: another depth of the same scene, without its colour.
#version 450
#extension GL_EXT_samplerless_texture_functions : require

// This frame's, then the one before.
layout(binding = 0) uniform texture2D depth_tex[2];
layout(binding = 1) uniform texture2D motion_tex[2]; // pixels, previous - current
layout(binding = 2) uniform texture2D color_tex[2];
layout(binding = 3) uniform texture2D way_tex; // effect_search.comp
layout(binding = 4) uniform sampler smooth_clamp;

layout(push_constant) uniform Constants {
    vec2 shift; // of the frame before's pixels: both jitters' difference
    float part; // of the motion vector, 0.5: half way
    uint both;  // the frame before is there
};

layout(location = 1) out float kept_depth; // this frame's, for the next one
#ifdef COPY
vec4 color;
#else
layout(location = 0) out vec4 color;
#endif

ivec2 inside(vec2 at) {
    return clamp(ivec2(round(at)), ivec2(0), textureSize(depth_tex[0], 0) - 1);
}
vec4 smooth_color(int frame, vec2 from) {
#ifdef COPY
    return vec4(0.0);
#else
    return textureLod(sampler2D(color_tex[frame], smooth_clamp), (from + 0.5) / vec2(textureSize(depth_tex[0], 0)), 0.0);
#endif
}

struct Found {
    float depth; // of the nearest texel that comes here; over 1: none does
    vec2 at;
    float far_depth; // of the farthest one tried
    vec2 far_at;
};

// Which texel of the frame comes here? One of those that come to the places around (effect_search.comp):
// the nearest one wins.
Found search(int frame, vec2 here, float part) {
    const vec2 place = gl_FragCoord.xy * 0.5 - 0.5;
    const ivec2 corner = ivec2(floor(place)), last = textureSize(way_tex, 0) - 1;
    Found found = Found(2.0, here, -1.0, here);
    vec2 tried = vec2(-1e9);
    for (int i = 0; i < 4; ++i) {
        const vec4 ways = texelFetch(way_tex, clamp(corner + ivec2(i & 1, i >> 1), ivec2(0), last), 0);
        const vec2 way = frame == 0 ? ways.xy : ways.zw;
        if (all(lessThan(abs(way - tried), vec2(0.25)))) {
            continue; // as the one before
        }
        tried = way;
        const vec2 at = here - texelFetch(motion_tex[frame], inside(here + way), 0).xy * part;
        const ivec2 texel = inside(at);
        const float depth = texelFetch(depth_tex[frame], texel, 0).r;
        const vec2 miss = abs(at + texelFetch(motion_tex[frame], texel, 0).xy * part - here);
        if (max(miss.x, miss.y) < 0.8 && depth < found.depth) {
            found.depth = depth;
            found.at = at;
        }
        if (depth > found.far_depth) {
            found.far_depth = depth;
            found.far_at = at;
        }
    }
    return found;
}

void main() {
    const vec2 here = gl_FragCoord.xy - 0.5;
    const Found now = search(0, here, part);
    Found old = Found(2.0, here, -1.0, here);
    if (both != 0u) {
        old = search(1, here + shift, -part);
    }
    if (now.depth > 1.0 && old.depth > 1.0) { // none in either: what lies behind
        color = smooth_color(0, now.far_at);
        gl_FragDepth = now.far_depth;
    } else if (max(now.depth, old.depth) < 1.0 &&
               abs((1.0 - now.depth) / (1.0 - old.depth) - 1.0) < 0.15) {
        // The same thing in both: half way in depth too, or it hides what touches it.
        color = 0.5 * (smooth_color(0, now.at) + smooth_color(1, old.at));
        gl_FragDepth = 0.5 * (now.depth + old.depth);
    } else if (now.depth <= old.depth) {
        color = smooth_color(0, now.at);
        gl_FragDepth = now.depth;
    } else {
        color = smooth_color(1, old.at);
        gl_FragDepth = old.depth;
    }
    kept_depth = texelFetch(depth_tex[0], ivec2(gl_FragCoord.xy), 0).r;
}
