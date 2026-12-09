// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#version 450

layout (location = 0) in vec2 uv;
layout (location = 0) out vec4 color;

layout (binding = 0) uniform sampler2D texSampler;

layout (push_constant) uniform settings {
    float gamma;
    bool hdr;
    bool srgb_input;
    bool sdr_on_hdr;
    uint display; // bbport-pc: 0 tv, 1 monitor, 2 dark (bbport.ini display)
} pp;

const float cutoff = 0.0031308, a = 1.055, b = 0.055, d = 12.92;
vec3 gamma(vec3 rgb) {
    return mix(
        a * pow(rgb, vec3(1.0 / (2.4 + 1.0 - pp.gamma))) - b,
        d * rgb / pp.gamma,
        lessThan(rgb, vec3(cutoff))
    );
}

// Exact inverse of gamma() at unit gamma, for buffers that are sRGB encoded but must be sampled
// through a UNORM view because Vulkan has no sRGB variant of the 10-bit format.
vec3 degamma(vec3 rgb) {
    return mix(
        pow(max(rgb + b, 0.0) / a, vec3(2.4)),
        rgb / d,
        lessThan(rgb, vec3(d * cutoff))
    );
}

// bbport: Windows decodes an SDR swapchain on an HDR display with the piecewise sRGB curve, while
// an SDR display (and the TV the game was graded on) applies gamma 2.2. Near black the sRGB curve
// is several times brighter, which lifts the blacks. Re-encode so that decode gives gamma 2.2.
vec3 gamma22_for_srgb_decode(vec3 encoded) {
    vec3 rgb = pow(max(encoded, 0.0), vec3(2.2));
    return mix(a * pow(rgb, vec3(1.0 / 2.4)) - b, d * rgb, lessThan(rgb, vec3(cutoff)));
}

// bbport-pc, from the Linux port: display 1 (monitor) the picture a TV makes of the signal (BT.1886, a
// 2.4 power, as the game is graded) re-encoded for an sRGB monitor; display 2 (dark) for a monitor that
// shows everything too dark (about 2.75 where 2.2 is expected): the signal raised to 2.2 / 2.75.
vec3 for_display(vec3 signal) {
    vec3 s = clamp(signal, 0.0, 1.0);
    if (pp.display == 1u) {
        vec3 rgb = pow(s, vec3(2.4));
        return mix(a * pow(rgb, vec3(1.0 / 2.4)) - b, d * rgb, lessThan(rgb, vec3(cutoff)));
    }
    return pp.display == 2u ? pow(s, vec3(2.2 / 2.75)) : signal;
}

void main() {
    // bbport: the outermost pixel ring takes the colour of the ring inside it. The UI is drawn
    // at the output size, twice its 1080p canvas at 4K, so the anti-aliased fringe Scaleform most
    // likely puts around its shapes covers the first row of a full-screen fade only 3/4: the picture
    // behind showed through as a light line along the top during cutscenes.
    vec2 inner = 1.5 / vec2(textureSize(texSampler, 0));
    vec4 color_linear = texture(texSampler, clamp(uv, inner, 1.0 - inner));
    if (pp.hdr) {
        color = color_linear;
    } else {
        if (pp.srgb_input) color_linear.rgb = degamma(color_linear.rgb);
        vec3 encoded = for_display(gamma(color_linear.rgb));
        if (pp.sdr_on_hdr) encoded = gamma22_for_srgb_decode(encoded);
        color = vec4(encoded, color_linear.a);
    }
}
