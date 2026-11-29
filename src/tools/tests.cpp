// squadrant_tests: plain checks, no framework (TECH_SPEC 10.2). Exit 0 when every check passed.
//   squadrant_tests <output dir> [content pack]
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "content/assets.h"
#include "content/mesh.h"
#include "content/pack.h"
#include "core/args.h"
#include "core/clock.h"
#include "core/png.h"
#include "core/png_decode.h"
#include "core/rng.h"
#include "core/tuning.h"
#include "game/anim.h"
#include "tools/test_check.h"

namespace sq::test {
int g_failures = 0, g_checks = 0;
const char* g_test = "";
void runNetTests();
}  // namespace sq::test
using namespace sq;

static void testRng() {
    test::g_test = "rng";
    Rng a(42), b(42), c(43);
    const u32 a0 = a.next();
    SQ_CHECK(a0 == b.next());
    SQ_CHECK(a0 != c.next());
    Rng s(12345);
    for (int i = 0; i < 1000; ++i) {
        const int v = s.rangei(2, 5);
        SQ_CHECK(v >= 2 && v <= 5);
    }
}

static void testArgs() {
    test::g_test = "args";
    Args a;
    const char* argv[] = {"x", "--scenario", "bench_horde", "--res", "2400x1080", "--set", "hero.runSpeed=7", "--tier", "low"};
    SQ_CHECK(parseArgs(9, const_cast<char**>(argv), a));
    SQ_CHECK(!std::strcmp(a.scenario, "bench_horde") && a.resW == 2400 && a.resH == 1080 && a.tier == 0 && a.setCount == 1);
    Args b;
    const char* bad[] = {"x", "--scenario", "nope"};
    SQ_CHECK(!parseArgs(3, const_cast<char**>(bad), b));
    Args c;
    const char* bad2[] = {"x", "--set", "noEquals"};
    SQ_CHECK(!parseArgs(3, const_cast<char**>(bad2), c));
}

static void testPng(const char* dir) {
    test::g_test = "png";
    u8 px[4 * 3 * 2];
    for (int i = 0; i < 6; ++i) {
        px[i * 4] = u8(i * 40);
        px[i * 4 + 1] = 200;
        px[i * 4 + 2] = 7;
        px[i * 4 + 3] = 255;
    }
    char path[512];
    std::snprintf(path, sizeof path, "%s/test_png.png", dir);
    SQ_CHECK(writePng(path, px, 3, 2, false));
}

// The content pack (TECH_SPEC 9.2): it opens, the tuning table answers, --set overrides, every mesh and clip set parses,
// and a damaged pack is refused.
static void testPack(const char* path) {
    test::g_test = "pack";
    FILE* f = std::fopen(path, "rb");
    SQ_CHECK(f != nullptr);
    if (!f) return;
    std::fseek(f, 0, SEEK_END);
    const long n = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    u8* data = static_cast<u8*>(std::malloc(size_t(n)));
    SQ_CHECK(data && std::fread(data, 1, size_t(n), f) == size_t(n));
    std::fclose(f);
    Pack p;
    SQ_CHECK(p.open(data, u64(n)));
    const PackEntry t = p.find("tuning");
    SQ_CHECK(t.data && tuningLoad(t.data, t.size));
    SQ_CHECK(tun("hero.runSpeed") == 6.0f && tun("look.camera.pitchDegrees") == 57.0f);
    SQ_CHECK(std::fabs(tun("look.seats.0.color.r") - 1.0f) < 1e-6f);  // #FF8A1F: red is full
    SQ_CHECK(setTuningPair("hero.runSpeed=7.5") && tun("hero.runSpeed") == 7.5f);
    SQ_CHECK(!setTuningPair("hero.noSuchValue=1") && !setTuningPair("hero.runSpeed=fast"));
    int meshes = 0, clips = 0;
    for (int i = 0; i < p.count(); ++i) {
        const char* name = p.name(i);
        const PackEntry e = p.find(name);
        if (!std::strncmp(name, "mesh/", 5)) {
            MeshView m;
            SQ_CHECK(parseMesh(e.data, e.size, m, name));
            ++meshes;
        } else if (!std::strncmp(name, "anim/", 5)) {
            ClipSet c;
            SQ_CHECK(parseClips(e.data, e.size, c, name));
            char mesh[64];
            std::snprintf(mesh, sizeof mesh, "mesh/%s", name + 5);
            MeshView m;
            const PackEntry me = p.find(mesh);
            SQ_CHECK(parseMesh(me.data, me.size, m, mesh) && m.bones == c.bones);
            ++clips;
        }
    }
    SQ_CHECK(meshes >= 30 && clips >= 6);
    // Clips (TECH_SPEC 5.3): the rest pose puts every bone's frame at the instance; a looping clip wraps; the aim turn moves
    // only the upper body.
    test::g_test = "anim";
    {
        const PackEntry me = p.find("mesh/hero"), ce = p.find("anim/hero");
        MeshView m;
        ClipSet c;
        SQ_CHECK(parseMesh(me.data, me.size, m, "hero") && parseClips(ce.data, ce.size, c, "hero"));
        Pose rest, a, b;
        BoneXf xf[kMaxBones];
        restPose(m, rest);
        poseToWorld(m, rest, {2, 3, 0}, 0, 1, xf);
        for (int i = 0; i < m.bones; ++i) SQ_CHECK(length(xf[i].t - V3{2, 3, 0}) < 1e-4f && std::fabs(xf[i].q.w) > 0.9999f);
        const int run = c.find("run");
        SQ_CHECK(run >= 0);
        const float len = clipSeconds(c, run);
        sampleClip(c, run, 0.1f, a);
        sampleClip(c, run, 0.1f + len, b);
        for (int i = 0; i < m.bones; ++i) SQ_CHECK(length(a.pos[i] - b.pos[i]) < 1e-3f && std::fabs(a.q[i].w - b.q[i].w) < 1e-3f);
        int torso = -1, lower = 0;
        for (int i = 0; i < m.bones; ++i) torso = !std::strncmp(m.bone[i].name, "torso", 16) ? i : torso;
        SQ_CHECK(torso >= 0);
        b = a;
        aimTurn(m, b, torso, 1.2f);
        for (int i = 0; i < m.bones; ++i)
            if (!(m.bone[i].flags & 1)) {
                ++lower;
                SQ_CHECK(length(a.pos[i] - b.pos[i]) < 1e-6f && a.q[i].w == b.q[i].w);
            }
        SQ_CHECK(lower > 0 && lower < m.bones);
        // The legs (the owner, 2026-11-29: "need to fix the legs again"): the cycle's phase reaches into the clip (from
        // 2026-11-27 it sampled frame 0 only, the legs frozen), and each legs clip's standing foot keeps still on the
        // ground while the body covers the stride the view plays it at.
        SQ_CHECK(std::fabs(phaseSeconds(c, run, 3.25f) - 0.25f * len) < 1e-4f);
        const struct {
            const char* name;
            float stride;
            V3 dir;
        } legs[] = {{"run", kStrideRun, {1, 0, 0}}, {"back", kStrideBack, {-1, 0, 0}}, {"strafe_l", kStrideStep, {0, 1, 0}},
                    {"strafe_r", kStrideStep, {0, -1, 0}}};
        int feet[2] = {-1, -1};
        for (int i = 0; i < m.bones; ++i)
            for (int k = 0; k < 2; ++k)
                if (!std::strncmp(m.bone[i].name, k ? "foot_r" : "foot_l", 16)) feet[k] = i;
        SQ_CHECK(feet[0] >= 0 && feet[1] >= 0);
        for (const auto& l : legs) {
            const int k = c.find(l.name);
            SQ_CHECK(k >= 0);
            if (k < 0 || feet[0] < 0 || feet[1] < 0) continue;
            const int frames = c.readClip(k).frames;
            V3 was[2];
            int planted = 0;
            float worst = 0;
            for (int f = 0; f <= frames; ++f) {  // the sole under each ankle, the body moving at the stride
                sampleClip(c, k, phaseSeconds(c, k, float(f % frames) / float(frames)), a);
                poseToWorld(m, a, l.dir * (l.stride * float(f) / float(frames)), 0, 1, xf);
                for (int s = 0; s < 2; ++s) {
                    const SqmBone& bn = m.bone[feet[s]];
                    const V3 at = xf[feet[s]].t + qrot(xf[feet[s]].q, V3{bn.pivot[0], bn.pivot[1], 0});
                    if (f > 0 && at.z < 0.005f && was[s].z < 0.005f) ++planted, worst = maxv(worst, length(at - was[s]));
                    was[s] = at;
                }
            }
            SQ_CHECK(planted >= 4 && worst < 0.01f);
            std::printf("  legs %s: %d planted steps, the standing foot moves at most %.1f mm a frame\n", l.name, planted,
                        double(worst) * 1000.0);
        }
    }
    // Every texture decodes to the pixels Pillow read (the pack's CRC-32), the arena reads, the atlas's sprites read.
    test::g_test = "textures";
    int textures = 0;
    double ms = 0;
    for (int i = 0; i < p.count(); ++i) {
        const char* name = p.name(i);
        if (std::strncmp(name, "tex/", 4) != 0) continue;
        TexEntry t;
        SQ_CHECK(readTex(p.find(name), t));
        Image8 im;
        const double t0 = nowSeconds();
        const bool ok = decodePng(t.png, t.pngSize, im, name);
        ms += (nowSeconds() - t0) * 1000.0;
        SQ_CHECK(ok && im.w == t.w && im.h == t.h && im.channels == t.channels);
        if (ok && t.crc) SQ_CHECK(crc32(im.pixels, size_t(im.w) * size_t(im.h) * size_t(im.channels)) == t.crc);
        std::free(im.pixels);
        ++textures;
    }
    std::printf("  textures: %d decoded in %.0f ms, each matching the pixels Pillow read\n", textures, ms);
    SQ_CHECK(textures >= 11);
    test::g_test = "arena";
    ArenaView arena;
    SQ_CHECK(parseArena(p.find("arena/w01_clearing"), arena, "w01_clearing") && arena.props > 100 && arena.spawners == 16);
    bool propsKnown = true;
    for (int i = 0; i < arena.props; ++i) {
        char mesh[48];
        std::snprintf(mesh, sizeof mesh, "mesh/%s", arena.prop(i).mesh);
        propsKnown = propsKnown && p.find(mesh).data != nullptr;
    }
    SQ_CHECK(propsKnown);
    FxSprite sprites[64];
    const int ns = parseFx(p.find("fx"), sprites, 64);
    SQ_CHECK(ns >= 20);
    bool fire = false;
    for (int i = 0; i < ns; ++i) fire = fire || (!std::strcmp(sprites[i].name, "fire") && sprites[i].frames == 16 && sprites[i].blend == 0);
    SQ_CHECK(fire);
    // The inflater on its own: a stored block (zlib's own stored block for "SQ!").
    test::g_test = "inflate";
    const u8 stored[] = {0x78, 0x01, 0x01, 0x03, 0x00, 0xFC, 0xFF, 'S', 'Q', '!', 0x01, 0xBF, 0x00, 0xC6};
    u8 o[32] = {};
    SQ_CHECK(inflateZlib(stored, sizeof stored, o, 3) && o[0] == 'S' && o[2] == '!');
    SQ_CHECK(!inflateZlib(stored, sizeof stored - 1, o, 3));
    MeshView hero;
    const PackEntry he = p.find("mesh/hero");
    SQ_CHECK(parseMesh(he.data, he.size, hero, "hero") && hero.findAttach("grip") >= 0 && hero.lods == 2);
    std::printf("  pack: %d entries, %d meshes, %d clip sets, %d tuning values, hash %016llx\n", p.count(), meshes, clips, tuningCount(),
                (unsigned long long)p.contentHash());
    // A mesh cut short, and a pack with a wrong size, are refused.
    SQ_CHECK(!parseMesh(he.data, he.size - 2, hero, "hero (short)"));
    SQ_CHECK(!p.open(data, u64(n) - 1));
    std::free(data);
}

int main(int argc, char** argv) {
    const char* dir = argc > 1 ? argv[1] : ".";
    const char* pack = argc > 2 ? argv[2] : "squadrant.sqpack";
    testRng();
    testArgs();
    testPng(dir);
    testPack(pack);
    test::runNetTests();
    std::printf("tests: %d checks, %d failed\n", test::g_checks, test::g_failures);
    return test::g_failures ? 1 : 0;
}
