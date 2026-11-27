#include "content/mesh.h"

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

bool goodName(const char* n, int cap) {
    if (!std::memchr(n, 0, size_t(cap)) || !n[0]) return false;
    for (const char* c = n; *c; ++c)
        if (!((*c >= '0' && *c <= '9') || (*c >= 'a' && *c <= 'z') || *c == '_')) return false;
    return true;
}

}  // namespace

bool parseMesh(const u8* d, u32 size, MeshView& m, const char* what) {
    m = MeshView{};
    if (!d || size < 48 || std::memcmp(d, "SQM1", 4) != 0) {
        SQ_ERR("mesh %s: not a mesh", what);
        return false;
    }
    const u16 version = rd<u16>(d + 4), nb = rd<u16>(d + 6), na = rd<u16>(d + 8), nm = rd<u16>(d + 10), nl = rd<u16>(d + 12);
    const u32 nv = rd<u32>(d + 16), ni = rd<u32>(d + 20);
    if (version != 1 || nb < 1 || nb > kMaxBones || nm < 1 || nm > kMaxMaterials || nl < 1 || nl > 2 || nv == 0 || nv > 65535 ||
        ni % 3) {
        SQ_ERR("mesh %s: version %u, %u bones, %u materials, %u lods, %u vertices, %u indices", what, version, nb, nm, nl, nv, ni);
        return false;
    }
    u64 off = 48;
    const u64 need = off + 32ull * nb + 44ull * na + 8ull * nm + 8ull * nl + 24ull * nv + 2ull * ni;
    if (need != size) {
        SQ_ERR("mesh %s: %u bytes, the header asks for %llu", what, size, (unsigned long long)need);
        return false;
    }
    float b[6];
    std::memcpy(b, d + 24, sizeof b);
    m.boundsMin = {b[0], b[1], b[2]};
    m.boundsMax = {b[3], b[4], b[5]};
    m.bone = reinterpret_cast<const SqmBone*>(d + off);
    off += 32ull * nb;
    m.attach = reinterpret_cast<const SqmAttach*>(d + off);
    off += 44ull * na;
    m.material = reinterpret_cast<const SqmMaterial*>(d + off);
    off += 8ull * nm;
    m.lod = reinterpret_cast<const SqmLod*>(d + off);
    off += 8ull * nl;
    m.vertices = d + off;
    off += 24ull * nv;
    m.indices = d + off;
    m.bones = nb;
    m.attachCount = na;
    m.materials = nm;
    m.lods = nl;
    m.vertexCount = nv;
    m.indexCount = ni;
    // The pack aligns an entry to 16 and these sections to 4 or 8: the structs are read in place.
    for (int i = 0; i < nb; ++i) {
        const SqmBone& bn = m.bone[i];
        if (!goodName(bn.name, 16) || bn.parent >= i || bn.parent < -1) {
            SQ_ERR("mesh %s: bone %d", what, i);
            return false;
        }
    }
    for (int i = 0; i < na; ++i) {
        const SqmAttach a = rd<SqmAttach>(d + 48 + 32ull * nb + 44ull * i);
        if (!goodName(a.name, 16) || a.bone >= nb) {
            SQ_ERR("mesh %s: attach point %d", what, i);
            return false;
        }
    }
    for (int i = 0; i < nl; ++i)
        if (u64(m.lod[i].first) + m.lod[i].count > ni || m.lod[i].count % 3) {
            SQ_ERR("mesh %s: lod %d", what, i);
            return false;
        }
    for (u32 i = 0; i < nv; ++i) {
        const u8* v = m.vertices + 24ull * i;
        if (v[15] >= nb || v[20] >= nm) {
            SQ_ERR("mesh %s: vertex %u names bone %u, material %u", what, i, v[15], v[20]);
            return false;
        }
    }
    for (u32 i = 0; i < ni; ++i)
        if (rd<u16>(m.indices + 2ull * i) >= nv) {
            SQ_ERR("mesh %s: index %u out of range", what, i);
            return false;
        }
    return true;
}

int MeshView::findAttach(const char* name) const {
    for (int i = 0; i < attachCount; ++i) {
        const u8* p = reinterpret_cast<const u8*>(attach) + 44 * i;
        if (std::strncmp(reinterpret_cast<const char*>(p), name, 16) == 0) return i;
    }
    return -1;
}

bool parseClips(const u8* d, u32 size, ClipSet& c, const char* what) {
    c = ClipSet{};
    if (!d || size < 12 || std::memcmp(d, "SQA1", 4) != 0) {
        SQ_ERR("clips %s: not a clip set", what);
        return false;
    }
    const u16 version = rd<u16>(d + 4), nb = rd<u16>(d + 6), nc = rd<u16>(d + 8);
    if (version != 1 || nb < 1 || nb > kMaxBones || nc < 1) {
        SQ_ERR("clips %s: version %u, %u bones, %u clips", what, version, nb, nc);
        return false;
    }
    u64 frames = 0;
    for (int i = 0; i < nc; ++i) {
        const SqaClip k = rd<SqaClip>(d + 12 + 28ull * i);
        if (!goodName(k.name, 16) || k.frames < 1 || k.fps < 1 || k.first != frames) {
            SQ_ERR("clips %s: clip %d", what, i);
            return false;
        }
        frames += k.frames;
    }
    if (12 + 28ull * nc + frames * nb * 20 != size) {
        SQ_ERR("clips %s: %u bytes do not match %llu frames", what, size, (unsigned long long)frames);
        return false;
    }
    c.bones = nb;
    c.clips = nc;
    c.clip = reinterpret_cast<const SqaClip*>(d + 12);
    c.frames = d + 12 + 28ull * nc;
    return true;
}

int ClipSet::find(const char* name) const {
    for (int i = 0; i < clips; ++i)
        if (std::strncmp(readClip(i).name, name, 16) == 0) return i;
    return -1;
}

SqaClip ClipSet::readClip(int i) const { return rd<SqaClip>(reinterpret_cast<const u8*>(clip) + 28 * i); }

}  // namespace sq
