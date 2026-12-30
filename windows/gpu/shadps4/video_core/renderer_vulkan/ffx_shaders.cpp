// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the frame interpolation passes built in this tree (CMake add_ffx_shader) in place of the
// packaged ones (the FFX Vulkan backend's ffxVkShaderOverride): the SDK's GLSL with its resources
// and bindings unchanged, cleaner around what moves fast and lighter (no optical flow search). The
// same files as the Linux port's. AMD's own way is another library (FSR 3.1.6, vk_frame_generation).
#include "video_core/renderer_vulkan/ffx_shaders.h"

#include <cstddef>
#include <cstdint>

#include "video_core/host_shaders/ffx_fi_dilate.h"
#include "video_core/host_shaders/ffx_fi_field.h"
#include "video_core/host_shaders/ffx_fi_mask.h"
#include "video_core/host_shaders/ffx_fi_neighbours.h"
#include "video_core/host_shaders/ffx_fi_setup.h"

extern "C" bool (*ffxVkShaderOverride)(uint32_t effect, uint32_t pass, uint32_t permutationOptions,
                                       const uint32_t** words, size_t* size);
extern "C" bool ffxVkGameMotionOnly;

namespace FfxShaders {

namespace {

// ffx_types.h FfxEffect; ffx_frameinterpolation.h FfxFrameInterpolationPass.
constexpr uint32_t EffectFrameInterpolation = 18;
constexpr uint32_t PassDilate = 0, PassSetup = 1, PassMotionField = 3, PassDisocclusionMask = 5,
                   PassInterpolation = 6;

template <size_t N>
bool Use(const uint32_t (&code)[N], const uint32_t** words, size_t* size) {
    *words = code;
    *size = sizeof(code);
    return true;
}

bool Override(uint32_t effect, uint32_t pass, uint32_t options, const uint32_t** words,
              size_t* size) {
    if (effect != EffectFrameInterpolation) {
        return false;
    }
    // The first pass is built for the port's inputs: low resolution movements, depth not inverted.
    return pass == PassDilate && (options & 7u) == 1u ? Use(FFX_FI_DILATE, words, size)
           : pass == PassSetup                        ? Use(FFX_FI_SETUP, words, size)
           : pass == PassMotionField                  ? Use(FFX_FI_FIELD, words, size)
           : pass == PassDisocclusionMask             ? Use(FFX_FI_MASK, words, size)
           : pass == PassInterpolation                ? Use(FFX_FI_NEIGHBOURS, words, size)
                                                      : false;
}

} // namespace

void Install() {
    ffxVkGameMotionOnly = true;
    ffxVkShaderOverride = &Override;
}

} // namespace FfxShaders
