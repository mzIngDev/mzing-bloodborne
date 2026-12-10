/* Discord Rich Presence (BB_PRESENCE_DIR, scripts/discord_presence.py): what the player does, read
 * from the game every 2 s and written to BB_PRESENCE_DIR/game when it changes:
 *   boss <id>                                   the boss bar's name id, -1 without a boss fight
 *   stats <level> <str> <skill> <blood> <arcane> only while a loaded hunter's numbers add up
 * Where the game keeps them (game 1.09) is the Windows port's (src/runtime_discord.c there, after
 * BBSC's "Discord status" in bloodborne_re.cpp): the boss gauge's slots +0x1658 name id / +0x165C
 * handle, and the player data [[0x553B130]+8] (attributes +0x40..+0x70, level +0x90, level =
 * attributes - 50). Reads go through process_vm_readv: the structures come and go while loading. */
#define _GNU_SOURCE
#include "runtime.h"
#include "../gpu/shim/bb_env.h"
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/uio.h>
#include <unistd.h>

#define GAME_DATA_MAN 0x553B130u
#define BOSS_GAUGE 0x5562878u
enum { LEVEL = 0x90 };

static unsigned char *image;

static int read_at(uintptr_t at, void *out, size_t size) {
    if (at < 0x10000) return 0;
    struct iovec local = {out, size}, remote = {(void *)at, size};
    return process_vm_readv(getpid(), &local, 1, &remote, 1, 0) == (ssize_t)size;
}
static uint64_t read64(uintptr_t at) { uint64_t v = 0; return read_at(at, &v, 8) ? v : 0; }
static int32_t read32(uintptr_t at) { int32_t v = -1; return read_at(at, &v, 4) ? v : -1; }

static int32_t current_boss(void) {
    const uint64_t gauge = read64((uintptr_t)image + BOSS_GAUGE);
    if (!gauge) return -1;
    for (int slot = 0; slot < 3; ++slot)
        if (read32(gauge + 0x165C + slot * 0x14) != -1) return read32(gauge + 0x1658 + slot * 0x14);
    return -1;
}

/* "stats ..." or "" when no hunter is loaded. */
static void stats_line(char *out, size_t size) {
    static const int attribute[] = {0x40, 0x48, 0x58, 0x60, 0x68, 0x70};
    const uint64_t manager = read64((uintptr_t)image + GAME_DATA_MAN);
    const uint64_t player = manager ? read64(manager + 8) : 0;
    int value[6], sum = 0;
    out[0] = 0;
    if (!player) return;
    for (int i = 0; i < 6; ++i) {
        value[i] = read32(player + attribute[i]);
        if (value[i] < 1 || value[i] > 99) return;
        sum += value[i];
    }
    const int32_t level = read32(player + LEVEL);
    if (level != sum - 50) return;
    snprintf(out, size, "stats %d %d %d %d %d\n", level, value[2], value[3], value[4], value[5]);
}

static void *presence_thread(void *dir) {
    char written[160] = "";
    for (;;) {
        sleep(2);
        char text[160], stats[96];
        stats_line(stats, sizeof(stats));
        snprintf(text, sizeof(text), "boss %d\n%s", current_boss(), stats);
        if (!strcmp(text, written)) continue;
        char path[1024], temp[1040];
        snprintf(path, sizeof(path), "%s/game", (const char *)dir);
        snprintf(temp, sizeof(temp), "%s.tmp", path);
        FILE *f = fopen(temp, "w");
        if (!f) continue;
        fputs(text, f);
        if (fclose(f) == 0 && rename(temp, path) == 0) snprintf(written, sizeof(written), "%s", text);
    }
    return NULL;
}

void runtime_presence_start(unsigned char *base) {
    const char *dir = bb_env("BB_PRESENCE_DIR");
    if (!dir || !dir[0]) return;
    image = base;
    pthread_t thread;
    if (pthread_create(&thread, NULL, presence_thread, (void *)dir) == 0) pthread_detach(thread);
}
