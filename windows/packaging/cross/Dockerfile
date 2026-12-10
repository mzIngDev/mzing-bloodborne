# SPDX-License-Identifier: GPL-2.0-or-later
# Cross-builds the Windows package on Linux (packaging/cross/build.sh, from ../../compilar.sh): llvm-mingw
# with MSYS2's CLANG64 packages as the sysroot (packaging/windows/README.md's list), and python.org's
# Windows Python under Wine for PyInstaller (the launcher, Bloodborne.exe). From the container of
# bloodborne-windows-mejoras (its packaging/windows/Dockerfile).
FROM docker.io/library/archlinux:base-devel
RUN printf '\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' >> /etc/pacman.conf \
    && pacman -Syu --noconfirm --needed git cmake ninja python glslang spirv-tools curl zip unzip patch wine \
    && pacman -Scc --noconfirm
RUN curl -fsSL --retry 3 -o /tmp/l.tar.xz https://github.com/mstorsjo/llvm-mingw/releases/download/20261202/llvm-mingw-20261202-ucrt-ubuntu-22.04-x86_64.tar.xz \
    && echo 'a6e2251b0e80035795726afe6b8f5be7c095826ff28434188ce18c4b82f0802b  /tmp/l.tar.xz' | sha256sum -c \
    && mkdir /opt/llvm-mingw && tar xf /tmp/l.tar.xz -C /opt/llvm-mingw --strip-components=1 && rm /tmp/l.tar.xz
# Retried: MSYS2's mirrors drop slow downloads. Packages are checked by the database's SHA-256, fetched over HTTPS (MSYS2's keyring is not in Arch).
RUN mkdir -p /opt/sysroot/var/lib/pacman \
    && printf '[options]\nArchitecture=any\nSigLevel=Never\n[clang64]\nServer=https://mirror.msys2.org/mingw/clang64\nServer=https://repo.msys2.org/mingw/clang64\n' > /etc/pacman-msys2.conf \
    && p=mingw-w64-clang-x86_64 \
    && for try in 1 2 3; do pacman --config /etc/pacman-msys2.conf --root /opt/sysroot --dbpath /opt/sysroot/var/lib/pacman \
        -Sy --noconfirm --noscriptlet --needed --disable-download-timeout \
        $p-vulkan-headers $p-vulkan-loader $p-vulkan-memory-allocator $p-glslang \
        $p-sdl3 $p-fmt $p-boost $p-robin-map $p-xxhash $p-ffmpeg $p-zydis \
        $p-spirv-tools $p-spirv-headers $p-spirv-cross \
        $p-protobuf $p-openssl $p-zlib $p-miniupnpc $p-nlohmann-json $p-libc++ && break; \
        [ $try = 3 ] && exit 1; sleep 10; done \
    && rm -rf /opt/sysroot/var/cache
# protoc of the sysroot's protobuf version: its generated code must match the headers.
RUN v=$(ls -d /opt/sysroot/var/lib/pacman/local/mingw-w64-clang-x86_64-protobuf-[0-9]* | sed -E 's/.*protobuf-([0-9.]+)-.*/\1/') \
    && curl -fsSL --retry 3 -o /tmp/p.zip "https://github.com/protocolbuffers/protobuf/releases/download/v$v/protoc-$v-linux-x86_64.zip" \
    && unzip -q /tmp/p.zip -d /opt/protoc && rm /tmp/p.zip && chmod -R a+rX /opt/protoc
# Windows Python 3.14 (package.sh's PYTHON_VERSION; python.org's full package, with tkinter) for
# PyInstaller under Wine. build.sh copies the prefix into the builder's home: Wine wants it owned by
# the user that runs it.
RUN curl -fsSL --retry 3 -o /tmp/py.zip https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip \
    && echo '3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e  /tmp/py.zip' | sha256sum -c \
    && mkdir -p /opt/winpython && unzip -q /tmp/py.zip -d /opt/winpython && rm /tmp/py.zip && chmod -R a+rX /opt/winpython
COPY toolchain.cmake /opt/toolchain.cmake
# Windows' headers in the capitalisation some sources use (Windows.h, Shlobj.h, Ws2tcpip.h): Windows finds
# them in any case, Linux only in the one llvm-mingw ships.
RUN mkdir /opt/wincase && for h in Windows.h Shlobj.h Ws2tcpip.h; do \
        printf '#include <%s>\n' "$(echo "$h" | tr A-Z a-z)" > "/opt/wincase/$h"; done
ENV PATH=/opt/llvm-mingw/bin:/opt/protoc/bin:/usr/local/bin:/usr/bin WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml="
RUN install -d -m777 /home/builder
# A virtual display for the launcher's tests under Wine (Tk windows): xvfb-run. Its own layer at the end, so that
# the layers above stay cached.
RUN pacman -Sy --noconfirm --needed xorg-server-xvfb xorg-xauth && pacman -Scc --noconfirm
