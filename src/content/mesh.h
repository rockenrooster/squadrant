#pragma once
// A mesh (.sqm) and a clip set (.sqa) read in place from the pack (TECH_SPEC 9.3; tools/art/sq_check.py is the Python
// reader of the same format). Everything is checked once at parse; after that the views are plain pointers.

#include "core/mathx.h"

namespace sq {

constexpr int kMaxBones = 32;
constexpr int kMaxMaterials = 8;

enum MaterialFlag : u8 { kMatSeatTint = 1, kMatSeatGlow = 2, kMatFactionGlow = 4, kMatTwoSided = 8 };

struct SqmBone {
    char name[16];
    i16 parent;
    u16 flags;  // bit 0: upper body (turns with the aim)
    float pivot[3];
};
struct SqmAttach {
    char name[16];
    u16 bone, zero;
    float pos[3], dir[3];
};
struct SqmMaterial {
    u8 rough, metal, glow, flags, coat, pad[3];  // glow strength = glow / 16
};
struct SqmLod {
    u32 first, count;
};
struct SqmVertex {
    float pos[3];
    i8 normal[3];
    u8 bone;
    u8 rgb[3];  // sRGB
    u8 ao;
    u8 material, pad[3];
};
static_assert(sizeof(SqmBone) == 32 && sizeof(SqmAttach) == 44 && sizeof(SqmMaterial) == 8 && sizeof(SqmLod) == 8 &&
                  sizeof(SqmVertex) == 24,
              "TECH_SPEC 9.3");

struct MeshView {
    int bones = 0, attachCount = 0, materials = 0, lods = 0;
    u32 vertexCount = 0, indexCount = 0;
    V3 boundsMin, boundsMax;
    const SqmBone* bone = nullptr;
    const SqmAttach* attach = nullptr;
    const SqmMaterial* material = nullptr;
    const SqmLod* lod = nullptr;
    const u8* vertices = nullptr;  // vertexCount * 24 bytes (may be unaligned for direct struct access: copy, or upload)
    const u8* indices = nullptr;   // indexCount u16
    // The attach point of this name, or -1.
    int findAttach(const char* name) const;
};

// Parses and checks; false (and logs why, with `what` naming the entry) on any problem.
bool parseMesh(const u8* data, u32 size, MeshView& out, const char* what);

struct SqaClip {
    char name[16];
    u16 frames, fps, flags, zero;  // flags bit 0: loops
    u32 first;
};
static_assert(sizeof(SqaClip) == 28, "TECH_SPEC 9.3");

struct ClipSet {
    int bones = 0, clips = 0;
    const SqaClip* clip = nullptr;  // may be unaligned: read through readClip
    const u8* frames = nullptr;     // per frame per bone: f32 pos[3], i16 quat[4] (20 bytes)
    int find(const char* name) const;
    SqaClip readClip(int i) const;
};

bool parseClips(const u8* data, u32 size, ClipSet& out, const char* what);

}  // namespace sq
