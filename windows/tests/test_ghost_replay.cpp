// Test of gpu/shim/bbport_ghost_replay.h, running its stubs in a copy of the playback's shape: a
// ghost reaches the next recorded point every 1/3 s at any frame rate, moving evenly.
#include "gpu/shim/bbport_ghost_replay.h"

#include <cmath>
#include <cstdio>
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

struct alignas(16) Ghost {
    unsigned char bytes[0x200] = {};
    float* Vec(int at) { return reinterpret_cast<float*>(bytes + at); }
    int& Counter() { return *reinterpret_cast<int*>(bytes + 0xf8); }
};
using CountFn = SYSV int (*)(Ghost*, float dt);             // 1: time for the next point
using StepFn = SYSV void (*)(Ghost*, float dt, float* out); // out: the step, the turn

static CountFn count;
static StepFn step;

/// A replay whose points are `speed` apart, for `seconds`: the points reached and the way made.
static void Play(float dt, float uneven, float seconds, int& points, float& way, float& most) {
    Ghost g;
    points = 0;
    float at = 0, turn = 0, time = 0;
    most = 0;
    for (int i = 0; time < seconds - dt / 2; ++i) {
        const float t = dt + (i & 1 ? uneven : -uneven);
        if (count(&g, t)) {
            ++points;
            g.Vec(0xd0)[0] = (float(points) - at) * 0.1f; // the way to the next point
            g.Vec(0xe0)[1] = (float(points) - turn) * 0.1f;
        }
        alignas(16) float out[8] = {};
        step(&g, t, out);
        CHECK(std::fabs(out[0] - out[5]) < 1e-4f && out[1] == 0 && out[4] == 0);
        most = std::fmax(most, out[0] / t);
        at += out[0];
        turn += out[5];
        time += t;
    }
    way = at;
}

int main() {
    constexpr std::size_t size = 0x1600000;
#ifdef _WIN32
    auto* image = static_cast<unsigned char*>(
        VirtualAlloc(nullptr, size + 4096, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE));
#else
    auto* image = static_cast<unsigned char*>(mmap(nullptr, size + 4096, PROT_READ | PROT_WRITE | PROT_EXEC,
                                                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0));
#endif
    CHECK(!DetourGhostReplay(image, image + size) && image[size] == 0);
    // The sites with just enough around them to be called: count(ghost, dt), then step(..).
    const auto put = [&](std::uint64_t at, std::initializer_list<unsigned char> b) {
        for (const unsigned char x : b) image[at++] = x;
    };
    const auto site = [&](int i) { std::memcpy(image + GhostSites[i].at, GhostSites[i].code, GhostSites[i].length); };
    // push rbx; mov rbx, rdi; mov edx, [rbx + 0xf8]; nop
    put(0x152c3dc - 3, {0x53, 0x48, 0x89, 0xfb, 0x8b, 0x93, 0xf8, 0, 0, 0, 0x90, 0x90, 0x90, 0x90});
    site(0);
    put(0x152c3ef, {0x31, 0xc0, 0x85, 0xd2, 0x7f, 0x19, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90}); // xor eax, eax; test edx, edx; jg `pop rbx`
    site(1);
    put(0x152c409, {0xb8, 1, 0, 0, 0, 0x5b, 0xc3}); // mov eax, 1; pop rbx; ret
    // push rbp; mov rbp, rsp; push rbx; push r12; sub rsp, 0xb0; mov rbx, rdi; mov r12, rsi;
    // vmovss [rbp - 0xa4], xmm0
    put(0x152c817 - 32, {0x55, 0x48, 0x89, 0xe5, 0x53, 0x41, 0x54, 0x48, 0x81, 0xec, 0xb0, 0, 0, 0, 0x48,
                         0x89, 0xfb, 0x49, 0x89, 0xf4, 0xc5, 0xfa, 0x11, 0x85, 0x5c, 0xff, 0xff, 0xff,
                         0x90, 0x90, 0x90, 0x90});
    site(2);
    put(0x152c81e, {0x0f, 0x10, 0x0e, 0x90, 0x90}); // movups xmm1, [rsi]
    site(3);
    put(0x152c82b, {0x41, 0x0f, 0x11, 0x0c, 0x24,             // movups [r12], xmm1
                    0x41, 0x0f, 0x11, 0x44, 0x24, 0x10,       // movups [r12 + 16], xmm0
                    0x48, 0x81, 0xc4, 0xb0, 0, 0, 0, 0x41, 0x5c, 0x5b, 0x5d, 0xc3});
    count = reinterpret_cast<CountFn>(image + 0x152c3dc - 3);
    step = reinterpret_cast<StepFn>(image + 0x152c817 - 32);

    int points = 0;
    float way = 0, most = 0;
    Play(1 / 30.0f, 0, 10, points, way, most);
    CHECK(points == 30 && std::fabs(way - 30) < 0.2f); // the game's own at 30 FPS
    Play(1 / 60.0f, 0, 10, points, way, most);
    CHECK(points == 60); // and at 60: twice as fast

    CHECK(DetourGhostReplay(image, image + size));
    for (const float fps : {30.0f, 45.0f, 60.0f, 90.0f, 144.0f, 240.0f}) {
        for (const float uneven : {0.0f, 0.2f / fps}) {
            Play(1 / fps, fps == 30 ? 0 : uneven, 10, points, way, most);
            CHECK(std::abs(points - 30) <= 1 && std::fabs(way - 30) < 1.2f);
            CHECK(most < 3.0f * 1.35f); // 3 points a second: no jumps
        }
    }
    std::printf(failed ? "%d failed\n" : "ghost replay: all passed\n", failed);
    return failed != 0;
}
