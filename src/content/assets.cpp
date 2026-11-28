#include "content/assets.h"

#include <cstring>

#include "core/log.h"

namespace sq {

namespace {
template <typename T>
T rd(const u8* p) {
    T v;
    std::memcpy(&v, p, sizeof v);
    return v;
}
constexpr u32 kPropBytes = 40, kBlockerBytes = 24, kSpawnerBytes = 16, kLightBytes = 32, kArenaHeader = 4 + 4 + 7 * 4 + 5 * 4;
}  // namespace

bool readTex(const PackEntry& e, TexEntry& t) {
    t = TexEntry{};
    if (!e.data || e.size < 16 + 33) return false;
    t.w = int(rd<u32>(e.data));
    t.h = int(rd<u32>(e.data + 4));
    t.channels = int(rd<u32>(e.data + 8));
    t.crc = rd<u32>(e.data + 12);
    t.png = e.data + 16;
    t.pngSize = e.size - 16;
    return t.w > 0 && t.h > 0 && (t.channels == 1 || t.channels == 3 || t.channels == 4);
}

ArenaProp ArenaView::prop(int i) const {
    ArenaProp p;
    std::memcpy(&p, propData + kPropBytes * u32(i), sizeof p);
    p.mesh[23] = 0;
    return p;
}
ArenaBlocker ArenaView::blocker(int i) const { return rd<ArenaBlocker>(blockerData + kBlockerBytes * u32(i)); }
ArenaSpawner ArenaView::spawner(int i) const { return rd<ArenaSpawner>(spawnerData + kSpawnerBytes * u32(i)); }
ArenaLight ArenaView::light(int i) const { return rd<ArenaLight>(lightData + kLightBytes * u32(i)); }

bool parseArena(const PackEntry& e, ArenaView& a, const char* what) {
    static_assert(sizeof(ArenaProp) == kPropBytes && sizeof(ArenaBlocker) == kBlockerBytes && sizeof(ArenaSpawner) == kSpawnerBytes &&
                      sizeof(ArenaLight) == kLightBytes,
                  "TECH_SPEC 9.3");
    a = ArenaView{};
    if (!e.data || e.size < kArenaHeader || std::memcmp(e.data, "SQAR", 4) != 0 || rd<u32>(e.data + 4) != 1) {
        SQ_ERR("arena %s: not an arena", what);
        return false;
    }
    float f[7];
    std::memcpy(f, e.data + 8, sizeof f);
    a.sizeX = f[0], a.sizeY = f[1], a.rx = f[2], a.ry = f[3], a.podX = f[4], a.podY = f[5], a.podYaw = f[6];
    a.world = rd<u32>(e.data + 36);
    a.props = int(rd<u32>(e.data + 40));
    a.blockers = int(rd<u32>(e.data + 44));
    a.spawners = int(rd<u32>(e.data + 48));
    a.lights = int(rd<u32>(e.data + 52));
    const u64 need = kArenaHeader + u64(a.props) * kPropBytes + u64(a.blockers) * kBlockerBytes + u64(a.spawners) * kSpawnerBytes +
                     u64(a.lights) * kLightBytes;
    if (need != e.size || a.world < 1 || a.world > 10) {
        SQ_ERR("arena %s: %u bytes, the header asks for %llu", what, e.size, (unsigned long long)need);
        return false;
    }
    a.propData = e.data + kArenaHeader;
    a.blockerData = a.propData + kPropBytes * u32(a.props);
    a.spawnerData = a.blockerData + kBlockerBytes * u32(a.blockers);
    a.lightData = a.spawnerData + kSpawnerBytes * u32(a.spawners);
    return true;
}

HazardRec HazardView::rec(int i) const { return rd<HazardRec>(recData + sizeof(HazardRec) * u32(i)); }

bool parseHazards(const PackEntry& e, HazardView& h, const char* what) {
    static_assert(sizeof(HazardRec) == 72, "tools/content.py hazard_entries");
    h = HazardView{};
    if (!e.data || e.size < 20 || std::memcmp(e.data, "SQHZ", 4) != 0 || rd<u32>(e.data + 4) != 2) {
        SQ_ERR("hazards %s: not a hazard entry", what);
        return false;
    }
    h.count = int(rd<u32>(e.data + 8));
    h.gridW = int(rd<u32>(e.data + 12));
    h.gridH = int(rd<u32>(e.data + 16));
    if (20 + u64(h.count) * sizeof(HazardRec) + u64(h.gridW) * u64(h.gridH) != e.size) {
        SQ_ERR("hazards %s: %u bytes, the header asks otherwise", what, e.size);
        return false;
    }
    h.recData = e.data + 20;
    h.grid = h.recData + sizeof(HazardRec) * u32(h.count);
    return true;
}

int parseFx(const PackEntry& e, FxSprite* out, int cap) {
    if (!e.data || e.size < 4) return -1;
    const u32 n = rd<u32>(e.data);
    constexpr u32 kSprite = 52;
    if (4 + u64(n) * kSprite != e.size) return -1;
    int k = 0;
    for (u32 i = 0; i < n && k < cap; ++i) {
        const u8* p = e.data + 4 + kSprite * i;
        FxSprite s;
        std::memcpy(s.name, p, 24);
        s.name[23] = 0;
        u16 v[7];
        std::memcpy(v, p + 24, sizeof v);
        s.x = v[0], s.y = v[1], s.w = v[2], s.h = v[3], s.cols = v[4], s.rows = v[5], s.frames = v[6];
        s.blend = p[38];
        float fl[3];
        std::memcpy(fl, p + 40, sizeof fl);
        s.fps = fl[0], s.pivotX = fl[1], s.pivotY = fl[2];
        if (s.cols == 0 || s.rows == 0 || s.frames == 0 || s.frames > s.cols * s.rows) return -1;
        out[k++] = s;
    }
    return k;
}

u32 crc32(const u8* data, size_t n) {
    static u32 table[256];
    static bool made = false;
    if (!made) {
        for (u32 i = 0; i < 256; ++i) {
            u32 c = i;
            for (int k = 0; k < 8; ++k) c = c & 1 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            table[i] = c;
        }
        made = true;
    }
    u32 c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; ++i) c = table[(c ^ data[i]) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}

}  // namespace sq
