#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
# tools/mlfg/build_bench.sh <out file>: mlfg_bench with FSR 3.1 (--fsr3), from the engine's build (linux/out/gpu)
set -euo pipefail
cd "$(dirname "$0")/../../gpu"
lib=../out/gpu/third_party/fsr-vulkan
g++ -std=c++20 -O2 -Wall -DMLFG_FSR3 -I. -I../out/gpu/include -Ithird_party/fsr-vulkan/include \
    ../tools/mlfg/mlfg_bench.cpp upscale/ffx_shaders.cpp -o "$1" -static-libstdc++ -static-libgcc \
    -Wl,--start-group "$lib"/libffx_vulkan_{portable,fsr3_host_1_1_4,fsr3_vk_backend_1_1_4,fsr4_v07_vulkan,fsr4_v07_assets}.a -Wl,--end-group -lvulkan
