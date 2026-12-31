// Test of gpu/shim/bbport_effect_interval.h, running its stub: an effect that acts on every update
// acts 30 times a second at any frame rate; others keep the game's own timing.
#include "gpu/shim/bbport_effect_interval.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#ifdef _WIN32
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#define SYSV __attribute__((sysv_abi))
#else
#include <sys/mman.h>
#define SYSV
#endif

using namespace BbFrameRate;
static int failed = 0;
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            std::printf("FAIL line %d: %s\n", __LINE__, #c);                                       \
            ++failed;                                                                              \
        }                                                                                          \
    } while (0)

using Restart = SYSV std::uint64_t (*)(void* effect, void*, void*, void* row);
static Restart restart;

/// How often an effect acts in `seconds` at frames of `dt` (every second one longer by `uneven`).
static int Acts(float interval, std::size_t amount_at, float dt, float seconds, float uneven = 0) {
    alignas(4) unsigned char row[0x210] = {};
    float effect[4] = {};
    std::memcpy(row + 0xc, &interval, 4);
    if (amount_at) {
        const float amount = 0.3f;
        std::memcpy(row + amount_at, &amount, 4);
    }
    int acts = 0;
    float time = 0;
    for (int i = 0; time < seconds - dt / 2; ++i) {
        const float step = dt + (i & 1 ? uneven : -uneven);
        if (effect[2] <= 0) { // 0x17ea9c0
            ++acts;
            CHECK(restart(effect, nullptr, nullptr, row) == 0x1234); // rax is kept
        }
        if (effect[2] > 0) effect[2] -= step; // 0x17ea9fe
        time += step;
    }
    return acts;
}

int main() {
    constexpr std::size_t size = 0x1800000;
#ifdef _WIN32
    auto* image = static_cast<unsigned char*>(
        VirtualAlloc(nullptr, size + 4096, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE));
#else
    auto* image = static_cast<unsigned char*>(mmap(nullptr, size + 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
                                                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0));
#endif
    unsigned char* stub = image + size;
    CHECK(DetourEffectInterval(image, stub) == 0 && stub[0] == 0); // other code: nothing written
    unsigned char* site = image + EffectIntervalSite;
    const unsigned char before[] = {0xb8, 0x34, 0x12, 0, 0}; // mov eax, 0x1234
    const unsigned char code[] = {0xc5, 0xfa, 0x10, 0x49, 0x0c, 0xc5, 0xfa, 0x11, 0x4f, 0x08, 0xc3};
    std::memcpy(site - 5, before, 5);
    std::memcpy(site, code, sizeof(code));
    restart = reinterpret_cast<Restart>(site - 5);
    CHECK(Acts(0, 0x9c, 1 / 60.0f, 10) == 600); // the game's own: twice as often at 60 FPS

    CHECK(DetourEffectInterval(image, stub) > 0);
    CHECK(std::memcmp(site + 5, code + 5, 6) == 0);
    for (const float fps : {30.0f, 40.0f, 60.0f, 90.0f, 144.0f, 240.0f}) {
        for (const std::size_t at : {0x9c, 0xa0, 0xa4, 0xa8, 0xb0, 0xb4, 0xcc, 0xd0, 0xd4, 0xd8, 0x17d, 0x200, 0x204}) {
            CHECK(std::abs(Acts(0, at, 1 / fps, 10) - 300) <= 2);
        }
        CHECK(std::abs(Acts(0.03f, 0x9c, 1 / fps, 10) - 300) <= 2);
        CHECK(std::abs(Acts(0, 0x9c, 1 / fps, 10, 0.2f / fps) - 300) <= 2);
        CHECK(std::abs(Acts(0, 0, 1 / fps, 10) - int(10 * fps)) <= 1);   // no amount: as it was
        CHECK(std::abs(Acts(0.5f, 0x9c, 1 / fps, 10) - 20) <= 1);        // a real interval too
    }
    std::printf(failed ? "%d failed\n" : "effect interval: all passed\n", failed);
    return failed != 0;
}
