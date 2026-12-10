// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc (Windows): mprotect, the one memory call the module makes (BBSC's byte patches in the game's code),
// over VirtualProtect.
#pragma once
#include <cstddef>
#include <windows.h>

#define PROT_NONE 0
#define PROT_READ 1
#define PROT_WRITE 2
#define PROT_EXEC 4

inline int mprotect(void* address, std::size_t size, int protection) {
    DWORD flags = PAGE_NOACCESS;
    const bool r = protection & PROT_READ, w = protection & PROT_WRITE, x = protection & PROT_EXEC;
    if (x) {
        flags = w ? PAGE_EXECUTE_READWRITE : r ? PAGE_EXECUTE_READ : PAGE_EXECUTE;
    } else if (r || w) {
        flags = w ? PAGE_READWRITE : PAGE_READONLY;
    }
    DWORD old = 0;
    return VirtualProtect(address, size, flags, &old) ? 0 : -1;
}
