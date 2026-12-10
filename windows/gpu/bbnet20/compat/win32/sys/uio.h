// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc (Windows): process_vm_readv on the module's own process, the one use the module has (BBSC's kit
// reads game memory that may be unmapped): ReadProcessMemory fails cleanly where a plain read would fault.
#pragma once
#include <cstddef>
#include <sys/types.h>
#include <windows.h>

struct iovec {
    void* iov_base;
    std::size_t iov_len;
};

inline ssize_t process_vm_readv(int, const iovec* local, unsigned long local_count, const iovec* remote,
                                unsigned long remote_count, unsigned long) {
    if (local_count != 1 || remote_count != 1 || local->iov_len < remote->iov_len) {
        return -1;
    }
    SIZE_T read = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), remote->iov_base, local->iov_base, remote->iov_len, &read)) {
        return -1;
    }
    return static_cast<ssize_t>(read);
}
