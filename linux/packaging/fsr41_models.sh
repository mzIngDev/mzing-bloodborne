#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
# packaging/fsr41_models.sh: FSR 4.1.1's and 4.1.2's models: INT8 and, for RX 9000, FP8 (fsr4_411/, not in the repository)
# for the AppImage, from the upscaler DLL of AMD's FSR SDK 2.4.0, which AMD's license file lists
# under the MIT license. Needs Proton (tools/fsr4cap/build_assets.sh), so it runs before
# appimage-sharun.sh, outside its container; the models only change with the DLL. The converter and
# fsr4cap.exe come from an AppImage built before (BB_FSR4CAP_TOOLS: a folder holding both).
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
python3 ../windows/packaging/windows/fetch_fsr24_upscaling.py
rm -rf out/fsr41-models
BB_FSR4_SDK=1 BB_FSR4_DRIVER_MODELS="navi2 lite fp8" BB_FSR411_OUT=$PWD/out/fsr41-models BB_FSR4CAP_TOOLS=${BB_FSR4CAP_TOOLS:-$PWD/out/appimage/AppDir/share/bbport/tools/fsr4cap/bin} \
    bash tools/fsr4cap/build_assets.sh ../windows/out/fsr24/amd_fidelityfx_upscaler_dx12.dll
cp ../windows/packaging/windows/licenses/AMD-FSR-SDK-2.4-LICENSE.md out/fsr41-models/LICENSE-AMD-FSR-SDK.md
rm -rf fsr4_411
mv out/fsr41-models fsr4_411
