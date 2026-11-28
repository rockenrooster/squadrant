#pragma once
// The pack's texture, arena and effect-atlas entries (TECH_SPEC 9.3; written by tools/content.py).

#include "content/pack.h"

namespace sq {

// tex/<name>: the PNG with its size, channels and the CRC-32 of its decoded pixels (0 when the pack did not know it).
struct TexEntry {
    int w = 0, h = 0, channels = 0;
    u32 crc = 0;
    const u8* png = nullptr;
    u32 pngSize = 0;
};
bool readTex(const PackEntry& e, TexEntry& out);

struct ArenaProp {
    char mesh[24];
    float x, y, yaw, scale;
};
struct ArenaBlocker {
    u32 kind;  // 0 circle, 1 box
    float x, y, a, b, yaw;  // circle: a = radius; box: a = width, b = depth
};
struct ArenaSpawner {
    u32 kind;  // 0 burrow, 1 edge, 2 nest, 3 pod, 4 door, 5 sky
    float x, y;
    u32 quadrant;  // 0 up, 1 right, 2 down, 3 left, 255 none
};
struct ArenaLight {
    float x, y, z, r, g, b, strength, range;
};

// An arena read in place; the records may be unaligned, so they are copied out one at a time.
struct ArenaView {
    float sizeX = 0, sizeY = 0, rx = 0, ry = 0, podX = 0, podY = 0, podYaw = 0;
    u32 world = 1;
    int props = 0, blockers = 0, spawners = 0, lights = 0;
    ArenaProp prop(int i) const;
    ArenaBlocker blocker(int i) const;
    ArenaSpawner spawner(int i) const;
    ArenaLight light(int i) const;
    const u8* propData = nullptr;
    const u8* blockerData = nullptr;
    const u8* spawnerData = nullptr;
    const u8* lightData = nullptr;
};
bool parseArena(const PackEntry& e, ArenaView& out, const char* what);

// hazard/<arena> (tools/content.py hazard_entries): the records, then the ground grid
struct HazardRec {
    u32 kind, flags;
    float x, y, a, b, every, warn, lasts, off, damage, value, chain, region, phase;  // phase: phaseSeconds, -1 none
    float count, share, amount;  // (version 2, world 9) a drop-egg's hatchlings; a cocoon's teeth, the share that hold them, scrap
    float stage, pull, reach;    // (version 3, world 10) the boss stage it waits for; a broken window's pull (m/s) and reach (m)
};
struct HazardView {
    int count = 0, gridW = 0, gridH = 0;
    const u8* recData = nullptr;
    const u8* grid = nullptr;
    HazardRec rec(int i) const;
};
bool parseHazards(const PackEntry& e, HazardView& out, const char* what);

struct FxSprite {
    char name[24];
    u16 x, y, w, h, cols, rows, frames;
    u8 blend;  // 0 add, 1 alpha
    float fps, pivotX, pivotY;
};
// The atlas's sprites into `out` (up to `cap`); the count, or -1 on a bad entry.
int parseFx(const PackEntry& e, FxSprite* out, int cap);

u32 crc32(const u8* data, size_t n);

}  // namespace sq
