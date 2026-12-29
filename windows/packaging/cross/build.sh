#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# The Windows package built on Linux, in the bbport-pc-cross container (packaging/cross/Dockerfile;
# ../../compilar.sh runs it): build.sh's MINGW branch with llvm-mingw and the CLANG64 sysroot, then
# packaging/windows/package.sh's steps with Linux tools (llvm-objdump for the DLLs, Wine's Windows
# Python for PyInstaller). Leaves dist/mzing-bloodborne-windows.zip.
set -euo pipefail
cd -- "$(dirname -- "$0")/../.."
sysroot=/opt/sysroot/clang64
mkdir -p out

# --- the engine (build.sh, MINGW) ---------------------------------------------------------------
if [[ ! -f gpu/third_party/fsr-vulkan/CMakeLists.txt || ! -f gpu/third_party/imgui/imgui.h ||
      ! -f gpu/third_party/xbyak/xbyak/xbyak.h ]]; then
    git submodule update --init --recursive
fi
for patch in gpu/patches/fsr-vulkan/*.patch; do
    if ! git -C gpu/third_party/fsr-vulkan apply --reverse --check "$PWD/$patch" 2>/dev/null; then
        git -C gpu/third_party/fsr-vulkan apply "$PWD/$patch"
    fi
done
cmake -S gpu -B out/gpu -G Ninja -DCMAKE_TOOLCHAIN_FILE=/opt/toolchain.cmake \
    -DCMAKE_BUILD_TYPE=RelWithDebInfo -DBB_PGO=off -DBB_LTO="${BB_LTO:-OFF}" > out/gpu-cmake.log
echo "GPU library and loader: LTO ${BB_LTO:-OFF}"
if ! ninja -C out/gpu bb-probe bbnet20 bb-gpu-capabilities bb-fg401-capabilities bb-play > out/gpu-build.log 2>&1; then
    grep -v '^\[' out/gpu-build.log | tail -40 >&2
    echo 'Build failed (full log: out/gpu-build.log)' >&2; exit 1
fi
cp out/gpu/bb-probe.exe out/gpu/bbnet20.dll out/gpu/bb-gpu-capabilities.exe out/gpu/bb-fg401-capabilities.exe out/gpu/bb-play.exe out/
echo "Built out/bb-probe.exe"

# --- the package (packaging/windows/package.sh) ---------------------------------------------------
# Windows Python under Wine for PyInstaller: a copy in the builder's home (the cache between builds),
# with PyInstaller and Pillow; Wine's prefix there too (Wine wants it owned by the user running it).
export WINEPREFIX=$HOME/wine
if [[ ! -f $WINEPREFIX/system.reg ]]; then
    wineboot -i > /dev/null 2>&1
    wineserver -w
fi
winpython=$HOME/winpython
if [[ ! -x $winpython/python.exe ]] || ! cmp -s /opt/winpython/python.exe "$winpython/python.exe"; then
    rm -rf "$winpython" && cp -r /opt/winpython "$winpython"
fi
winpy() { wine "$winpython/python.exe" "$@"; }
w() { winepath -w "$1" 2>/dev/null; }
# pyside6-essentials: Qt's Core, Gui, Widgets and Svg for the shared launcher (comun/launcher_qt).
winpy -m pip install -q --disable-pip-version-check --no-warn-script-location pyinstaller pillow pyside6-essentials
echo "Freezing the launcher with Python $(winpy -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' | tr -d '\r')," \
     "PyInstaller $(winpy -m PyInstaller --version | tr -d '\r')"
hidden=()
for module in argparse base64 bisect collections contextlib hashlib json re shutil struct tempfile \
              xml.etree.ElementTree urllib.request ctypes.wintypes \
              http.server secrets uuid datetime traceback; do  # the last: scripts/bbsc_gameserver
    hidden+=(--hidden-import "$module")
done
rm -rf out/pyi-dist out/pyi-work out/pyi-check out/pyi-check-work
# Qt parts the launcher does not use; both bundles leave them out (the check compares their native files).
qt_out=(--exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick)
# package.sh's console-only frozen check first (missing SSL data or native libraries), then its runtime
# check of the real bundle.
winpy -m PyInstaller --noconfirm --clean --log-level WARN --console \
    --name launcher-runtime-check --distpath "$(w "$PWD/out/pyi-check")" --workpath "$(w "$PWD/out/pyi-check-work")" \
    --specpath "$(w "$PWD/out/pyi-check-work")" --paths "$(w "$PWD/launcher")" "${qt_out[@]}" \
    "$(w "$PWD/packaging/windows/check_launcher_runtime.py")"
wine out/pyi-check/launcher-runtime-check/launcher-runtime-check.exe
winpy -m PyInstaller --noconfirm --clean --log-level WARN --windowed \
    --name Bloodborne --icon "$(w "$PWD/launcher/bloodborne.ico")" --distpath "$(w "$PWD/out/pyi-dist")" \
    --workpath "$(w "$PWD/out/pyi-work")" --specpath "$(w "$PWD/out/pyi-work")" --paths "$(w "$PWD/scripts")" \
    "${hidden[@]}" --add-data "$(w "$PWD/launcher/assets");assets" \
    --paths "$(w "$PWD/../comun/launcher_qt")" --hidden-import mzing_launcher \
    --add-data "$(w "$PWD/../comun/launcher_qt/icons");icons" --add-data "$(w "$PWD/../comun/launcher_qt/fonts");fonts" \
    "${qt_out[@]}" \
    "$(w "$PWD/launcher/bbport_launcher_win.py")"
[[ -f out/pyi-dist/Bloodborne/Bloodborne.exe ]] || { echo 'PyInstaller made no Bloodborne.exe' >&2; exit 1; }
wine out/pyi-check/launcher-runtime-check/launcher-runtime-check.exe --launcher \
    "$(w "$PWD/out/pyi-dist/Bloodborne/Bloodborne.exe")" "$(w "$PWD/packaging/windows/check_launcher_runtime.py")"

dest=out/stage/bbport-windows
rm -rf -- out/stage
mkdir -p "$dest/bin" "$dest/launcher"
cp -r out/pyi-dist/Bloodborne/. "$dest/"
llvm-strip -o "$dest/Play Bloodborne.exe" out/bb-play.exe
cp launcher/bloodborne.ico launcher/bloodborne.png "$dest/launcher/"
for exe in bb-probe.exe bbnet20.dll bb-gpu-capabilities.exe bb-fg401-capabilities.exe; do  # bbnet20.dll: the online module (src/runtime_net.c)
    llvm-strip --strip-debug -o "$dest/bin/$exe" "out/$exe"
done
# The DLLs they load (ldd on Windows): from the sysroot first, then llvm-mingw; Windows' own are not
# found there and stay out. MSYS2's libc++.dll, not llvm-mingw's: MSYS2's DLLs import _Unwind_Resume
# from it (with llvm-mingw's a real Windows 10 stopped at start, 0xC0000139; bloodborne-windows-mejoras).
search=("$sysroot/bin" /opt/llvm-mingw/x86_64-w64-mingw32/bin)
queue=("$dest/bin/bb-probe.exe" "$dest/bin/bbnet20.dll" "$dest/bin/bb-gpu-capabilities.exe" "$dest/bin/bb-fg401-capabilities.exe")
declare -A seen
while ((${#queue[@]})); do
    file=${queue[0]}; queue=("${queue[@]:1}")
    for dll in $(llvm-objdump -p "$file" | sed -n 's/^ *DLL Name: //p'); do
        key=${dll,,}
        [[ -n ${seen[$key]:-} ]] && continue
        seen[$key]=1
        for dir in "${search[@]}"; do
            found=$(find "$dir" -maxdepth 1 -iname "$dll" -print -quit)
            if [[ -n $found ]]; then cp "$found" "$dest/bin/"; queue+=("$found"); break; fi
        done
    done
done
rm -f "$dest/bin/vulkan-1.dll"  # the graphics driver's loader in System32, as every release
cp -r scripts patches extras "$dest/"
# Install from PKG: the Linux port's own scripts, pkgextract and the runtime DLL it loads.
cp ../linux/scripts/{pkg_install,game_check}.py "$dest/scripts/"
python3 packaging/windows/fetch_pkgextract.py
mkdir -p "$dest/tools/pkgextract"
cp out/pkgextract/pkgextract.exe out/pyi-dist/Bloodborne/_internal/VCRUNTIME140.dll "$dest/tools/pkgextract/"
python3 packaging/windows/fetch_fsr411_dx12.py
cp out/fsr411-dx12/amd_fidelityfx_upscaler_dx12.dll "$dest/bin/"
python3 packaging/windows/fetch_fsr24_upscaling.py
mkdir -p "$dest/bin/fsr24"
cp out/fsr24/amd_fidelityfx_upscaler_dx12.dll out/fsr24/amd_fidelityfx_upscaler_vk.dll "$dest/bin/fsr24/"
python3 packaging/windows/fetch_fg401_dx12.py
cp out/fsr411-dx12/amd_fidelityfx_framegeneration_dx12.dll \
   out/fsr411-dx12/amd_fidelityfx_loader_dx12.dll out/fsr411-dx12/D3D12Core.dll "$dest/bin/"
python3 packaging/windows/fetch_fg402_sdk24.py
cp out/fsr24/amd_fidelityfx_framegeneration_dx12.dll "$dest/bin/fsr24/"
python3 packaging/windows/prepare_fsr4vk.py --stage "$dest/fsr4vk"
mkdir -p "$dest/tools" && cp tools/legacy-cpu-plan.json "$dest/tools/"
cp run.py LICENSE README.md packaging/windows/README-Windows.txt "$dest/"
mkdir -p "$dest/bin/LocalChalice"
cp data/local_chalice/catalog.bin "$dest/bin/LocalChalice/"
mkdir -p "$dest/docs"
cp docs/RX6000_OBJECT_MOTION.md "$dest/docs/"
cp packaging/windows/BB-Report-Tool.bat "$dest/"
if [[ -d fsr4_shaders ]]; then cp -r fsr4_shaders "$dest/"; fi
# DLSS (NVIDIA RTX): without these files the game does not offer it.
bash packaging/cross/build_dlss.sh
cp out/bbport_dlss.dll out/nvngx_dlss.dll out/nvngx_dlssg.dll "$dest/bin/"
mkdir -p "$dest/licenses" && cp out/NVIDIA-DLSS-LICENSE.txt "$dest/licenses/"
cp gpu/dlss_bridge/LICENSE.txt "$dest/licenses/bbport_dlss-LICENSE.txt"
mkdir -p "$dest/licenses"
cp gpu/third_party/wepoll/LICENSE "$dest/licenses/wepoll-LICENSE.txt"
cp gpu/third_party/smaa/LICENSE.txt "$dest/licenses/SMAA-LICENSE.txt"
cp gpu/third_party/httplib/LICENSE "$dest/licenses/cpp-httplib-LICENSE.txt"
cp packaging/windows/licenses/*.txt "$dest/licenses/"
cp packaging/windows/licenses/AMD-FSR-SDK-*.md "$dest/licenses/"
cp data/local_chalice/LICENSE-BB.Chalices.Reborn.txt "$dest/licenses/"
cp docs/FSR41_WINDOWS.md docs/FSR411_WINDOWS.md docs/OBJECT_MOTION_CACHE.md docs/ML_FRAME_GENERATION_WINDOWS.md \
   docs/FSR24_UPSCALING.md docs/SDK24_ML_FG.md "$dest/docs/"
mkdir -p "$dest/docs/benchmarks"
cp docs/benchmarks/fsr411-vulkan-20261016.json docs/benchmarks/object-motion-cache-20261016.json \
   docs/benchmarks/fsr-sewer-20261016.json docs/benchmarks/fsr411-sharpen-warehouse-20261020.json \
   docs/benchmarks/ml-fg401-20261017.json docs/benchmarks/mlfg-sharpen-warehouse-20261020.json \
   docs/benchmarks/ml-fg401-profile.ini "$dest/docs/benchmarks/"
cp launcher/assets/fonts/Inter-LICENSE.txt "$dest/licenses/Inter-OFL.txt"
cp gpu/bbnet/SHADNET-PORT.md "$dest/licenses/online-code-NOTICE.md"
for package in protobuf abseil-cpp openssl miniupnpc zlib; do
    license=$sysroot/share/licenses/$package/LICENSE
    if [[ -f $license ]]; then cp "$license" "$dest/licenses/$package-LICENSE.txt"; fi
done
find "$dest" -name __pycache__ -prune -exec rm -r {} +
python3 scripts/package_files.py --write "$dest" "$(sed -n "s/^VERSION = '\(.*\)'$/\1/p" launcher/bbport_launcher_win.py)"
mkdir -p dist
cp out/fsr4vk/fsr4vk-v0.4.3-amdfix-src.zip dist/
rm -f dist/mzing-bloodborne-windows.zip
python3 -c "import shutil; shutil.make_archive('dist/mzing-bloodborne-windows', 'zip', 'out/stage')"
du -sh "$dest" dist/mzing-bloodborne-windows.zip
