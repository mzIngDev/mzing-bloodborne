#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
# tools/mlfg/record.sh <amd_fidelityfx_framegeneration_dx12.dll> <stand-in dir> <folder> <render WxH> <output WxH> [frames]
#
# Records AMD's ML frame generation 4.0.2 (FSR SDK 2.4.0, MIT) under Proton, on any GPU, into
# <folder>/capture_<render>_<output>; recipe.py makes native Vulkan passes of it. The DLL's own
# device check is answered in a copy, and the pipelines this GPU cannot make are replaced by the
# stand-in (standin.dxil, standin_root.bin: a shader of an INT8 recording; tools/fsr4cap/capture.c).
# Needs what tools/fsr4cap/build_tools.sh and proton.sh need. No window.
set -euo pipefail
[[ $# -ge 5 ]] || { sed -n '4,12s/^# \?//p' "$0"; exit 1; }
here=$(cd -- "$(dirname -- "$0")" && pwd)
cap=$here/../fsr4cap
sdk=$here/../../../windows/gpu/fsr24/sdk
dll=$(realpath "$1") standin=$(realpath "$2") render=$4 output=$5 frames=${6:-3}
mkdir -p "$3"
dir=$(realpath "$3")
cp "$standin/standin.dxil" "$standin/standin_root.bin" "$dir/"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$cap python3 - "$dll" "$dir/amd_fidelityfx_framegeneration_dx12.dll" <<'PY'
import sys
import driver_model
data = bytearray(open(sys.argv[1], 'rb').read())
at = driver_model.Pe(bytes(data)).check('.?AVffxProvider_MLFrameGeneration@@')
if at is None:
    sys.exit('no ML frame generation in this DLL')
data[at:at + 3] = driver_model.YES
open(sys.argv[2], 'wb').write(data)
PY
x86_64-w64-mingw32-gcc -std=c11 -O1 -w -I"$cap" -I"$sdk/api/include" -I"$sdk/upscalers/include" \
    -I"$sdk/framegeneration/include" "$here/fgcap.c" "$cap/capture.c" "$cap/rootsig.c" \
    -o "$dir/fsr4cap.exe" -ld3d12 -ldxguid -static

source "$cap/proton.sh"
mapfile -t protons < <(proton_candidates)
export PROTONPATH=${protons[0]} FSR4_UPGRADE=0 MLFG_STILL=1 VKD3D_DISABLE_EXTENSIONS=
export DXVK_CONFIG="dxgi.customVendorId = 1002; dxgi.customDeviceId = 7550" # an RX 9070 XT
fsr4cap_run "$dir" 4.0 "$render" "$output" "$frames"
tail -1 "$dir/fsr4cap.log"
