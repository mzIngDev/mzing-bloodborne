// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the scene without effects, and its depth, half way to the frame before: what the effects
// of the middle are drawn over, and hidden by (vk_effect_middle.cpp).
// COPY: another depth of the same scene, from where the first one came.
#version 450
#extension GL_EXT_samplerless_texture_functions : require

// This frame's, then the one before.
layout(binding = 0) uniform texture2D depth_tex[2];
layout(binding = 1) uniform texture2D motion_tex[2]; // pixels, previous - current
layout(binding = 2) uniform texture2D color_tex[2];
#ifdef COPY
layout(binding = 3) uniform texture2D from_tex;
#endif

layout(push_constant) uniform Constants {
    vec2 shift; // of the frame before's pixels: both jitters' difference
    float part; // of the motion vector, 0.5: half way
    uint both;  // the frame before is there
};

layout(location = 1) out float kept_depth; // this frame's, for the next one
#ifndef COPY
layout(location = 0) out vec4 color;
layout(location = 2) out vec4 came_from; // the way there, in this frame and in the one before
const float None = 9999.0;
#endif

ivec2 inside(vec2 at) {
    return clamp(ivec2(round(at)), ivec2(0), textureSize(depth_tex[0], 0) - 1);
}
#ifdef COPY
void main() {
    const vec2 here = gl_FragCoord.xy - 0.5;
    const vec4 from = texelFetch(from_tex, ivec2(here), 0);
    const bool now = from.x < 9000.0, old = from.z < 9000.0 && both != 0u;
    const float mine = now || !old ? texelFetch(depth_tex[0], inside(here + (now ? from.xy : vec2(0.0))), 0).r : 0.0;
    const float its = old ? texelFetch(depth_tex[1], inside(here + from.zw), 0).r : mine;
    gl_FragDepth = now && old ? 0.5 * (mine + its) : old ? its : mine;
    kept_depth = texelFetch(depth_tex[0], ivec2(here), 0).r;
}
#else
vec4 smooth_color(int frame, vec2 from) {
    const vec2 corner = floor(from), t = from - corner;
#define AT(x, y) texelFetch(color_tex[frame], inside(corner + vec2(x, y)), 0)
    return mix(mix(AT(0, 0), AT(1, 0), t.x), mix(AT(0, 1), AT(1, 1), t.x), t.y);
}

struct Found {
    float depth; // of the nearest texel that comes here; over 1: none does
    vec2 at;
    float far_depth; // of the farthest one tried
    vec2 far_at;
};

// Which texels of the frame come here? Those with the vectors found here and around: the nearest
// one wins. Three rings: something thin and fast is far from where it will be.
Found search(int frame, vec2 here, float part) {
    const float rings[3] = float[](10.0, 20.0, 34.0);
    Found found = Found(2.0, here, -1.0, here);
    vec2 tried = vec2(-1e9);
    for (int i = 0; i < 27; ++i) {
        const vec2 around = vec2(i % 3 - 1, i / 3 % 3 - 1) * rings[i / 9];
        const vec2 step = texelFetch(motion_tex[frame], inside(here + around), 0).xy * part;
        if (all(lessThan(abs(step - tried), vec2(0.25)))) {
            continue; // as the one before
        }
        tried = step;
        vec2 at = here - step;
        at = here - texelFetch(motion_tex[frame], inside(at), 0).xy * part;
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
    came_from = vec4(None);
    if (now.depth > 1.0 && old.depth > 1.0) { // none in either: what lies behind
        came_from.xy = now.far_at - here;
        color = smooth_color(0, now.far_at);
        gl_FragDepth = now.far_depth;
    } else if (max(now.depth, old.depth) < 1.0 &&
               abs((1.0 - now.depth) / (1.0 - old.depth) - 1.0) < 0.15) {
        // The same thing in both: half way in depth too, or it hides what touches it.
        color = 0.5 * (smooth_color(0, now.at) + smooth_color(1, old.at));
        gl_FragDepth = 0.5 * (now.depth + old.depth);
        came_from = vec4(now.at, old.at) - here.xyxy;
    } else if (now.depth <= old.depth) {
        color = smooth_color(0, now.at);
        gl_FragDepth = now.depth;
        came_from.xy = now.at - here;
    } else {
        color = smooth_color(1, old.at);
        gl_FragDepth = old.depth;
        came_from.zw = old.at - here;
    }
    kept_depth = texelFetch(depth_tex[0], ivec2(gl_FragCoord.xy), 0).r;
}
#endif
