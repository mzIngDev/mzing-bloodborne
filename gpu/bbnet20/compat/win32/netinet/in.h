// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc (Windows): the module's POSIX network headers are Winsock's (compat/win32, Windows only).
#pragma once
#include <winsock2.h>
#include <ws2tcpip.h>
