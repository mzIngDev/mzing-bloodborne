// fgcap.exe [version] [render WxH] [output WxH] [frames]: records AMD's ML frame generation
#define main fsr4cap_main
#include "fsr4cap.c"
#undef main
#include "ffx_framegeneration.h"
#include <math.h>
int main(int argc, char** argv) {
    char p[MAX_PATH]; GetModuleFileNameA(NULL, p, MAX_PATH); strcpy(strrchr(p, '\\') + 1, "fsr4cap.log");
    freopen(p, "w", stdout); setvbuf(stdout, NULL, _IONBF, 0); *stderr = *stdout;
    uint32_t rw = 1280, rh = 720, ow = 1920, oh = 1080; const char* want = argc > 1 ? argv[1] : "4.0";
    if (argc > 2) sscanf(argv[2], "%ux%u", &rw, &rh);
    if (argc > 3) sscanf(argv[3], "%ux%u", &ow, &oh);
    int frames = argc > 4 ? atoi(argv[4]) : 3;
    CHECK(D3D12CreateDevice(NULL, D3D_FEATURE_LEVEL_12_0, &IID_ID3D12Device, (void**)&device));
    D3D12_COMMAND_QUEUE_DESC qd = {.Type = D3D12_COMMAND_LIST_TYPE_DIRECT};
    CHECK(ID3D12Device_CreateCommandQueue(device, &qd, &IID_ID3D12CommandQueue, (void**)&queue));
    CHECK(ID3D12Device_CreateCommandAllocator(device, qd.Type, &IID_ID3D12CommandAllocator, (void**)&allocator));
    CHECK(ID3D12Device_CreateCommandList(device, 0, qd.Type, allocator, NULL, &IID_ID3D12GraphicsCommandList, (void**)&list));
    CHECK(ID3D12Device_CreateFence(device, 0, D3D12_FENCE_FLAG_NONE, &IID_ID3D12Fence, (void**)&fence));
    fence_event = CreateEventA(NULL, FALSE, FALSE, NULL);
    snprintf(strrchr(p, '\\') + 1, 64, "capture_%ux%u_%ux%u", rw, rh, ow, oh);
    CaptureInstall(device, list, p);
    HMODULE api = LoadLibraryA("amd_fidelityfx_framegeneration_dx12.dll");
    if (!api) { printf("no dll %lu\n", GetLastError()); return 1; }
    ffxFunctions ffx; ffxLoadFunctions(&ffx, api);
    uint64_t count = 0, ids[32], chosen = 0; const char* names[32];
    struct ffxQueryDescGetVersions v = {0};
    v.header.type = FFX_API_QUERY_DESC_TYPE_GET_VERSIONS; v.createDescType = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION;
    v.device = device; v.outputCount = &count; ffx.Query(NULL, &v.header); if (count > 32) count = 32;
    v.versionIds = ids; v.versionNames = names; ffx.Query(NULL, &v.header);
    for (uint64_t i = 0; i < count; ++i) { printf("version %s\n", names[i]); if (!chosen && strstr(names[i], want)) chosen = ids[i]; }
    if (!chosen) { printf("no version matching '%s'\n", want); return 1; }
    struct ffxCreateBackendDX12Desc backend = {0}; backend.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_BACKEND_DX12; backend.device = device;
    struct ffxOverrideVersion ov = {0}; ov.header.type = FFX_API_DESC_TYPE_OVERRIDE_VERSION; ov.versionId = chosen; ov.header.pNext = &backend.header;
    struct ffxCreateContextDescFrameGenerationVersion av = {0}; av.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION_VERSION;
    av.version = FFX_FRAMEGENERATION_VERSION; av.header.pNext = &ov.header;
    struct ffxCreateContextDescFrameGeneration c = {0}; c.header.type = FFX_API_CREATE_CONTEXT_DESC_TYPE_FRAMEGENERATION; c.header.pNext = &av.header;
    c.displaySize.width = ow; c.displaySize.height = oh; c.maxRenderSize.width = rw; c.maxRenderSize.height = rh;
    c.backBufferFormat = FFX_API_SURFACE_FORMAT_R8G8B8A8_UNORM;
    ffxContext context = NULL; ffxReturnCode_t rc = ffx.CreateContext(&context, &c.header, NULL);
    printf("create context: %d\n", (int)rc); if (rc) return 1;
    ID3D12Resource* color = Texture(DXGI_FORMAT_R8G8B8A8_UNORM, ow, oh, false);
    ID3D12Resource* depth = Texture(DXGI_FORMAT_R32_FLOAT, rw, rh, false);
    ID3D12Resource* motion = Texture(DXGI_FORMAT_R16G16_FLOAT, rw, rh, false);
    ID3D12Resource* output = Texture(DXGI_FORMAT_R8G8B8A8_UNORM, ow, oh, true);
    CaptureNoteResource(color, "color"); CaptureNoteResource(depth, "depth"); CaptureNoteResource(motion, "motion"); CaptureNoteResource(output, "output");
    // MLFG_CAMERAS=file: a game's cameras (game_scene.py), a line a frame, in place of scene.py's.
    FILE* cameras = getenv("MLFG_CAMERAS") ? fopen(getenv("MLFG_CAMERAS"), "r") : NULL;
    for (int f = 0; f < frames; ++f) {
        int restart = f == 0;
        char mark[32]; snprintf(mark, sizeof mark, "frame %d", f); CaptureMark(mark);
        struct FfxApiRect2D rect = {0, 0, (int)ow, (int)oh};
        struct ffxConfigureDescFrameGeneration g = {0}; g.header.type = FFX_API_CONFIGURE_DESC_TYPE_FRAMEGENERATION;
        g.frameGenerationEnabled = true; g.flags = FFX_FRAMEGENERATION_FLAG_NO_SWAPCHAIN_CONTEXT_NOTIFY; g.generationRect = rect; g.frameID = f;
        rc = ffx.Configure(&context, &g.header); if (rc) { printf("configure %d\n", (int)rc); return 1; }
        struct ffxDispatchDescFrameGenerationPrepareV2 q = {0}; q.header.type = FFX_API_DISPATCH_DESC_TYPE_FRAMEGENERATION_PREPARE_V2;
        q.commandList = list; q.frameID = f; q.flags = g.flags; q.renderSize.width = rw; q.renderSize.height = rh;
        q.motionVectorScale.x = q.motionVectorScale.y = 1; // no jitter: scene.py has none
        q.frameTimeDelta = 16.6f; q.reset = f == 0; q.cameraNear = 0.05f; q.cameraFar = 3000; q.cameraFovAngleVertical = 0.75f; q.viewSpaceToMetersFactor = 1;
        q.depth = Resource(depth, FFX_API_SURFACE_FORMAT_R32_FLOAT, FFX_API_RESOURCE_STATE_COMPUTE_READ);
        q.motionVectors = Resource(motion, FFX_API_SURFACE_FORMAT_R16G16_FLOAT, FFX_API_RESOURCE_STATE_COMPUTE_READ);
        q.cameraUp[1] = q.cameraRight[0] = q.cameraForward[2] = 1; { // scene.py's pan as the camera's own movement (its background's depth is 0.995, 9.967 away)
            // MLFG_FRAME=WxH: the frames the pan is of, when the network's are smaller (smaller_net.py).
            uint32_t fw = ow, fh = oh; if (getenv("MLFG_FRAME")) sscanf(getenv("MLFG_FRAME"), "%ux%u", &fw, &fh);
            float away = 2 * 9.967f * tanf(0.375f) / fh, right = 24 * away, down = 6 * away;
            q.cameraPosition[0] = right * f; q.cameraPosition[1] = -down * f; }
        if (cameras) {
            float v[16];
            if (fscanf(cameras, "%d", &restart) != 1) { printf("no camera for frame %d\n", f); return 1; }
            for (int i = 0; i < 16; ++i) if (fscanf(cameras, "%f", &v[i]) != 1) return 1;
            q.jitterOffset.x = v[0] * rw; q.jitterOffset.y = v[1] * rh; q.cameraNear = v[2]; q.cameraFovAngleVertical = v[3];
            for (int i = 0; i < 3; ++i) { q.cameraPosition[i] = v[4 + i]; q.cameraUp[i] = v[7 + i]; q.cameraRight[i] = v[10 + i]; q.cameraForward[i] = v[13 + i]; }
            q.reset = restart;
        }
        rc = ffx.Dispatch(&context, &q.header); if (rc) { printf("prepare %d\n", (int)rc); return 1; }
        CaptureMark("generate");
        struct ffxDispatchDescFrameGeneration d = {0}; d.header.type = FFX_API_DISPATCH_DESC_TYPE_FRAMEGENERATION;
        d.commandList = list; d.frameID = f; d.numGeneratedFrames = 1; d.reset = restart; d.minMaxLuminance[1] = 1000; d.generationRect = rect;
        d.presentColor = Resource(color, FFX_API_SURFACE_FORMAT_R8G8B8A8_UNORM, FFX_API_RESOURCE_STATE_COMPUTE_READ);
        d.outputs[0] = Resource(output, FFX_API_SURFACE_FORMAT_R8G8B8A8_UNORM, FFX_API_RESOURCE_STATE_UNORDERED_ACCESS);
        rc = ffx.Dispatch(&context, &d.header); if (rc) { printf("generate %d\n", (int)rc); return 1; }
        Submit();
    }
    printf("%d frames done\n", frames); CaptureMark("end"); return 0;
}
