#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# DLSS for the Windows package, without Visual Studio: fetches what the bridge needs of the NVIDIA DLSS
# SDK (headers, the static NGX loader, the DLSS and DLSS Frame Generation libraries; once, into
# ~/.cache/bbport), builds gpu/dlss_bridge with llvm-mingw (msvc_runtime_shim.cpp has the few pieces of
# Microsoft's C++ runtime NVIDIA's library wants) and leaves all in out/, where build.sh takes it.
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
version=310.9.1
sdk=${XDG_CACHE_HOME:-$HOME/.cache}/bbport/dlss-sdk-windows-$version
base=https://raw.githubusercontent.com/NVIDIA/DLSS/v$version
fetch() {
    [[ -s $sdk/$1 ]] && return
    mkdir -p "$(dirname "$sdk/$1")"
    curl -fsSL --retry 3 -o "$sdk/$1.part" "$base/$1"
    mv "$sdk/$1.part" "$sdk/$1"
}
headers=(nvsdk_ngx.h nvsdk_ngx_defs.h nvsdk_ngx_defs_vk.h nvsdk_ngx_defs_dlssd.h nvsdk_ngx_defs_dlssg.h
         nvsdk_ngx_helpers.h nvsdk_ngx_helpers_vk.h nvsdk_ngx_helpers_cuda.h nvsdk_ngx_helpers_d3d.h
         nvsdk_ngx_helpers_dlssd.h nvsdk_ngx_helpers_dlssd_vk.h nvsdk_ngx_helpers_dlssd_cuda.h
         nvsdk_ngx_helpers_dlssd_d3d.h nvsdk_ngx_helpers_dlssg.h nvsdk_ngx_helpers_dlssg_vk.h
         nvsdk_ngx_helpers_dlssg_d3d.h nvsdk_ngx_loader.h nvsdk_ngx_params.h nvsdk_ngx_params_dlssd.h
         nvsdk_ngx_params_dlssg.h nvsdk_ngx_standalone_common.h nvsdk_ngx_standalone_cuda.h
         nvsdk_ngx_vk.h)
for header in "${headers[@]}"; do fetch "include/$header"; done
fetch LICENSE.txt
fetch lib/Windows_x86_64/x64/nvsdk_ngx_s.lib
echo "DLSS: NVIDIA DLSS $version libraries…"
for dll in nvngx_dlss.dll nvngx_dlssg.dll; do fetch "lib/Windows_x86_64/rel/$dll"; done
mkdir -p out/dlss-bridge/include
cp -r /opt/sysroot/clang64/include/{vulkan,vk_video} out/dlss-bridge/include/
# NVIDIA's library asks for Microsoft's runtime by name: empty ones (the shim has what it uses of them).
mkdir -p out/dlss-bridge/lib
for lib in LIBCMT OLDNAMES libcpmt; do llvm-ar rc "out/dlss-bridge/lib/lib$lib.a"; done
x86_64-w64-mingw32-clang++ -std=c++20 -O2 -shared -static -s -DNOMINMAX -DWIN32_LEAN_AND_MEAN \
    -I"$sdk/include" -Iout/dlss-bridge/include gpu/dlss_bridge/bbport_dlss_bridge.cpp \
    gpu/dlss_bridge/msvc_runtime_shim.cpp "$sdk/lib/Windows_x86_64/x64/nvsdk_ngx_s.lib" \
    -o out/bbport_dlss.dll -Lout/dlss-bridge/lib -lversion -lshlwapi -lsetupapi -lcfgmgr32 -ladvapi32 -luser32
cp "$sdk"/lib/Windows_x86_64/rel/nvngx_dlss{,g}.dll out/
cp "$sdk/LICENSE.txt" out/NVIDIA-DLSS-LICENSE.txt
echo "DLSS bridge ready: out/bbport_dlss.dll, out/nvngx_dlss.dll, out/nvngx_dlssg.dll"
