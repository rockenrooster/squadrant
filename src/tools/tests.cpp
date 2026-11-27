// squadrant_tests: plain checks, no framework (TECH_SPEC 10.2). Exit 0 when every check passed.
//   squadrant_tests <output dir> [content pack]
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "content/mesh.h"
#include "content/pack.h"
#include "core/args.h"
#include "core/png.h"
#include "core/rng.h"
#include "core/tuning.h"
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
