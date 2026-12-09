// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
/* bbport-pc: online play (BB_ONLINE=1) through the online module from the Linux port (gpu/bbnet20:
 * bbnet20.dll beside bb-probe.exe, with BBSC), loaded here on the first network or PSN import. When
 * it is missing or fails to start, or with BB_NET_MODULE=0, the engine's built-in online
 * (gpu/bbnet) answers instead, as before. Only one of them runs: the built-in one's session
 * (bbnet_initialize) does not start while the module is in use. */
#include "runtime.h"
#include "../gpu/bbnet20/bbnet.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#endif

int32_t runtime_thread_spawn(void **out, void *(ABI *entry)(void *), void *argument, uint64_t stack,
                             const char *name);
int32_t runtime_thread_join_spawned(void *thread, void **result);
void runtime_thread_exit(void *value);

static char game_folder[1024], game_serial[16], game_title[128], game_version[16];

void runtime_net_configure(const char *app0, const char *serial, const char *title, const char *version) {
    snprintf(game_folder,sizeof(game_folder),"%s",app0 ? app0 : "");
    snprintf(game_serial,sizeof(game_serial),"%s",serial ? serial : "");
    snprintf(game_title,sizeof(game_title),"%s",title ? title : "");
    snprintf(game_version,sizeof(game_version),"%s",version ? version : "");
}

#ifdef _WIN32
static HMODULE module_handle;
#define MODULE_FN(type, name) (module_handle ? (type)(void *)GetProcAddress(module_handle, name) : NULL)

/* The module: BB_NET_MODULE (a path; 0 = the built-in online), else bbnet20.dll beside bb-probe.exe
   (its DLLs are bb-probe's own, in the same folder). */
static BbNetResolveFn module_resolve(void) {
    static int tried;
    static BbNetResolveFn resolve;
    if (tried) return resolve;
    tried=1;
    const char *forced=getenv("BB_NET_MODULE");
    if (forced && !strcmp(forced,"0")) {
        printf("Online: BB_NET_MODULE=0: the built-in online\n");
        return NULL;
    }
    wchar_t path[MAX_PATH];
    if (forced && forced[0]) {
        if (!MultiByteToWideChar(CP_UTF8,0,forced,-1,path,MAX_PATH)) return NULL;
    } else {
        const DWORD n=GetModuleFileNameW(NULL,path,MAX_PATH);
        if (!n || n>=MAX_PATH) return NULL;
        wchar_t *slash=wcsrchr(path,L'\\');
        if (!slash || (size_t)(slash-path)+16>=MAX_PATH) return NULL;
        wcscpy(slash+1,L"bbnet20.dll");
    }
    HMODULE module=LoadLibraryExW(path,NULL,LOAD_WITH_ALTERED_SEARCH_PATH);
    if (!module) {
        printf("Online: the online module is not available (error %lu): the built-in online\n",GetLastError());
        return NULL;
    }
    const BbNetInitFn init=(BbNetInitFn)(void *)GetProcAddress(module,"bbnet_init");
    const BbNetResolveFn found=(BbNetResolveFn)(void *)GetProcAddress(module,"bbnet_resolve");
    const BbNetHost host={
        .abi=BBNET_ABI_VERSION, .app0=game_folder, .serial=game_serial, .title=game_title,
        .app_ver=game_version, .thread_spawn=runtime_thread_spawn,
        .thread_join=runtime_thread_join_spawned,
        .thread_exit=runtime_thread_exit, .memory_is_mapped=runtime_memory_is_mapped,
    };
    if (!init || !found || init(&host)!=0) {
        printf("Online: the online module did not start: the built-in online\n");
        FreeLibrary(module);
        return NULL;
    }
    printf("Online: module bbnet20.dll (BBSC)\n");
    module_handle=module;
    resolve=found;
    return resolve;
}
#else
#define MODULE_FN(type, name) ((type)NULL)
static int module_handle;
static BbNetResolveFn module_resolve(void) { return NULL; } /* the Windows build is the one that ships */
#endif

int runtime_net_module_active(void) { return module_handle!=0; }

/* The game's image is mapped and relocated, its code not yet patched (probe.c). */
void runtime_net_image_mapped(uint8_t *image, uint64_t size) {
    const BbNetImageMappedFn mapped=MODULE_FN(BbNetImageMappedFn,"bbnet_image_mapped");
    if (mapped) mapped(image,size);
}

/* The game's image is ready (probe.c): the module's hooks in it (BBSC) go in now. */
void runtime_net_image_ready(uintptr_t base, uint64_t size) {
    const BbNetImageReadyFn ready=MODULE_FN(BbNetImageReadyFn,"bbnet_image_ready");
    if (ready) ready(base,size);
}

/* The game is loaded and about to run (probe.c): online sessions start. */
void runtime_net_start(void) {
    const BbNetStartFn start=MODULE_FN(BbNetStartFn,"bbnet_start");
    if (start) start();
}

/* An online import (runtime_services.c decides which): the module's version, or 0. */
uintptr_t runtime_net_resolve(const char *name) {
    const BbNetResolveFn resolve=module_resolve();
    return resolve ? resolve(name) : 0;
}
