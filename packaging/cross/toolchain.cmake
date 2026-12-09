set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_PROCESSOR x86_64)
set(CMAKE_C_COMPILER x86_64-w64-mingw32-clang)
set(CMAKE_CXX_COMPILER x86_64-w64-mingw32-clang++)
set(CMAKE_RC_COMPILER x86_64-w64-mingw32-windres)
set(CMAKE_FIND_ROOT_PATH /opt/sysroot/clang64)
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(ENV{PKG_CONFIG_LIBDIR} /opt/sysroot/clang64/lib/pkgconfig)
set(ENV{PKG_CONFIG_SYSROOT_DIR} /opt/sysroot)
# Windows 10 as MSYS2's CLANG64 (llvm-mingw's default is 7; cpp-httplib needs 10), and the headers'
# capitalisation aliases (Dockerfile, /opt/wincase).
set(CMAKE_C_FLAGS_INIT "-D_WIN32_WINNT=0x0A00 -idirafter /opt/wincase")
set(CMAKE_CXX_FLAGS_INIT "-D_WIN32_WINNT=0x0A00 -idirafter /opt/wincase")
# The sysroot's libraries on the linker's path, as MSYS2's own: some packages name theirs bare (-lZycore).
set(CMAKE_EXE_LINKER_FLAGS_INIT "-L/opt/sysroot/clang64/lib")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-L/opt/sysroot/clang64/lib")
