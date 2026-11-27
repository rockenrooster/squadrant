#include "game/game.h"

#include <SDL3/SDL.h>

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

#include "build_stamp.h"
#include "core/log.h"
#include "core/png_decode.h"
#include "core/tuning.h"
#include "platform/platform.h"

namespace sq {

namespace {

V3 tunColor(const char* name) {
    char r[96], g[96], b[96];
    std::snprintf(r, sizeof r, "%s.r", name);
    std::snprintf(g, sizeof g, "%s.g", name);
    std::snprintf(b, sizeof b, "%s.b", name);
    return {tun(r), tun(g), tun(b)};
}
V3 tunVec(const char* name) {
    char a[96], b[96], c[96];
    std::snprintf(a, sizeof a, "%s.0", name);
    std::snprintf(b, sizeof b, "%s.1", name);
    std::snprintf(c, sizeof c, "%s.2", name);
    return {tun(a), tun(b), tun(c)};
}
float deg(float d) { return d * kPi / 180.0f; }
float angleTo(V3 from, V3 to) { return std::atan2(to.y - from.y, to.x - from.x); }

// The scene's light units against the concept's (Blender's sun in its own units against the engine's world-1 sun): measured
// in P1 so that the picture `concept` meets the target's light numbers (docs/PROGRESS.md, P1: look.json's exposure 0.59 x
// 2.71 gave dark share 0.108 and mean luminance 0.351 against 0.152 and 0.387).
constexpr float kSceneToLook = 2.71f;

// The concept's cast (docs/concept/look_scene.py): the four heroes and their guns.
struct HeroSpot {
    float x, y, yawDeg;
    const char* weapon;
};
constexpr HeroSpot kHeroes[4] = {{-2.7f, 0.7f, 13.0f, "wpn_accountant"}, {0.3f, 3.0f, 58.0f, "wpn_jumper"}, {1.3f, -1.9f, -10.0f, "wpn_leafblower"},
                                 {-4.6f, -2.0f, 28.0f, "wpn_finalnotice"}};
const V3 kBrute{7.7f, 4.5f, 0};

}  // namespace

Game::~Game() { SDL_free(packData_); }

bool Game::loadPack() {
    char path[600];
    if (args_.pack[0]) std::snprintf(path, sizeof path, "%s", args_.pack);
    else if (platform::isAndroid()) std::snprintf(path, sizeof path, "squadrant.sqpack");  // the APK's assets (SDL reads them)
    else {
        const char* base = SDL_GetBasePath();
        std::snprintf(path, sizeof path, "%ssquadrant.sqpack", base ? base : "");
    }
    size_t size = 0;
    packData_ = static_cast<u8*>(SDL_LoadFile(path, &size));
    if (!packData_) {
        SQ_ERR("content: cannot read %s (%s): run tools/content.py", path, SDL_GetError());
        return false;
    }
    if (!pack_.open(packData_, size)) return false;
    const PackEntry t = pack_.find("tuning");
    if (!tuningLoad(t.data, t.size)) return false;
    for (int i = 0; i < args_.setCount; ++i)
        if (!setTuningPair(args_.sets[i])) {
            SQ_ERR("args: --set %s: unknown name or bad value", args_.sets[i]);
            return false;
        }
    font_ = pack_.find("font");
    if (!font_.data || !parseArena(pack_.find("arena/w01_clearing"), arena_, "w01_clearing")) {
        SQ_ERR("content: no font or no arena");
        return false;
    }
    spriteCount_ = parseFx(pack_.find("fx"), sprites_, 64);
    if (spriteCount_ <= 0) {
        SQ_ERR("content: no effect atlas table");
        return false;
    }
    meshCount_ = 0;
    for (int i = 0; i < pack_.count() && meshCount_ < kMaxMeshes; ++i) {
        const char* n = pack_.name(i);
        if (std::strncmp(n, "mesh/", 5) != 0) continue;
        const PackEntry e = pack_.find(n);
        if (!parseMesh(e.data, e.size, mesh_[meshCount_], n)) return false;
        std::snprintf(meshName_[meshCount_], sizeof meshName_[0], "%s", n + 5);
        char an[64];
        std::snprintf(an, sizeof an, "anim/%s", n + 5);
        const PackEntry a = pack_.find(an);
        hasClips_[meshCount_] = a.data && parseClips(a.data, a.size, clips_[meshCount_], an);
        ++meshCount_;
    }
    fixedLightCount_ = 0;
    for (int i = 0; i < arena_.lights && fixedLightCount_ < 24; ++i) {
        const ArenaLight L = arena_.light(i);
        fixedLights_[fixedLightCount_++] = {{L.x, L.y, L.z}, L.range, V3{L.r, L.g, L.b} * L.strength};
    }
    SQ_LOG("content: %s, %d entries, hash %016llx, %d tuning values, %d meshes, %d props, %d sprites", path, pack_.count(),
           (unsigned long long)pack_.contentHash(), tuningCount(), meshCount_, arena_.props, spriteCount_);
    return true;
}

void Game::readLook() {
    pitch_ = deg(tun("look.camera.pitchDegrees"));
    fovX_ = deg(tun("look.camera.fovHorizontalDegrees"));
    distance_ = tun("look.camera.distance");
    lookAhead_ = tun("look.camera.lookAheadMetres");
    targetZ_ = tun("look.camera.targetHeight");
    sunTo_ = normalize(tunVec("look.sun.travelsToward")) * -1.0f;
    // world 1's row (P7 picks the world's)
    sunColor_ = tunColor("look.worlds.0.sun.color");
    sunStrength_ = tun("look.worlds.0.sun.strength");
    // look.json's ambient is the sky's radiance against the sun's strength (world 1: 0.22, the concept's 1.3 sky over its 6.4
    // sun); a sky of radiance L lights an open floor by pi x L, which is the engine's flat ambient term.
    ambient_ = tunColor("look.worlds.0.ambient.color") * (tun("look.worlds.0.ambient.strength") * kPi);
    fogColor_ = tunColor("look.worlds.0.fog.color");
    fogDensity_ = tun("look.worlds.0.fog.density");
    faction_ = tunColor("look.worlds.0.fauna.glow");
    goboStrength_ = tun("look.worlds.0.goboStrength");
    goboTile_ = tun("look.sun.goboTileMetres");
    goboDrift_ = {tun("look.sun.goboDriftMetresPerSecond.0"), tun("look.sun.goboDriftMetresPerSecond.1")};
    rim_ = tun("look.rim.strength");
    for (int s = 0; s < 4; ++s) {
        char n[48];
        std::snprintf(n, sizeof n, "look.seats.%d.color", s);
        seat_[s] = tunColor(n);
    }
    grade_.exposure = tun("look.worlds.0.exposure") * kSceneToLook;
    grade_.bloomStrength = tun("look.worlds.0.grade.bloom");
    grade_.saturation = tun("look.worlds.0.grade.saturation");
    grade_.contrast = tun("look.worlds.0.grade.contrast");
    grade_.shadowTint = tunVec("look.worlds.0.grade.shadowTint");
    grade_.highlightTint = tunVec("look.worlds.0.grade.highlightTint");
    grade_.vignette = tun("look.worlds.0.grade.vignette");
    grade_.grain = tun("look.worlds.0.grade.grain") * 255.0f;
    grade_.aberrationPx = tun("look.worlds.0.grade.aberrationPx");
    for (int i = 0; i < 4; ++i) {
        char n[48];
        std::snprintf(n, sizeof n, "look.bloom.weights.%d", i);
        grade_.bloomWeights[i] = tun(n);
    }
    fxLook_.muzzle = tun("look.effectLights.muzzle.strength");
    fxLook_.muzzleAt = tun("look.effectLights.muzzle.atMetres");
    fxLook_.muzzleRange = tun("look.effectLights.muzzle.range");
    fxLook_.heavy = tun("look.effectLights.muzzleHeavy.strength");
    fxLook_.heavyRange = tun("look.effectLights.muzzleHeavy.range");
    fxLook_.explosion = tun("look.effectLights.explosion.strength");
    fxLook_.explosionAt = tun("look.effectLights.explosion.atMetres");
    fxLook_.explosionRange = tun("look.effectLights.explosion.range");
    fxLook_.explosionSeconds = tun("look.effectLights.explosion.seconds");
    fxLook_.fire = tun("look.effectLights.fireStream.strength");
    fxLook_.fireAt = tun("look.effectLights.fireStream.atMetres");
    fxLook_.fireRange = tun("look.effectLights.fireStream.range");
    fxLook_.bolt = tun("look.effectLights.bolt.strength");
    fxLook_.boltRange = tun("look.effectLights.bolt.range");
    fxLook_.spark = tun("look.effectLights.hitSpark.strength");
    fxLook_.sparkRange = tun("look.effectLights.hitSpark.range");
    fxLook_.sun = sunStrength_;
    fxLook_.addGain = tun("look.hdr.additiveSpriteGain");
    fxLook_.tracerGain = tun("look.hdr.tracerGain");
    fxLook_.boltGain = tun("look.hdr.boltGain");
    fxLook_.flashGain = tun("look.hdr.flashGain");
    runSpeed_ = tun("hero.runSpeed");
    accelSeconds_ = tun("hero.accelSeconds");
    stickRadiusDp_ = tun("hero.stickRadiusDp");
    deadZone_ = tun("hero.stickDeadZone");
}

bool Game::init(const Args& args, const GameEnv& env) {
    args_ = args;
    env_ = env;
    layout_ = {env.frameW, env.frameH, env.dpScale, env.safe};
    if (!loadPack()) return false;
    readLook();
    // The tier (TECH_SPEC 5.9): --tier; else High on a computer, Medium on a phone or a touch browser (the first-launch
    // probe is open: docs/PROGRESS.md, P1).
    tier_ = args_.tier >= 0 ? args_.tier : (platform::isAndroid() || (platform::isWeb() && !platform::hasKeyboard()) ? 1 : 2);
    if (!std::strcmp(args_.picture, "concept")) mode_ = Mode::Concept;
    else if (!std::strcmp(args_.scenario, "bench_horde") || !std::strcmp(args_.scenario, "bench_play")) mode_ = Mode::Horde;
    else mode_ = Mode::Play;
    if (args_.seed >= 0) rng_.reseed(u64(args_.seed));
    mixer_.init(48000);
    return true;
}

void Game::setAudio(bool open, float latencySeconds) {
    SQ_LOG("audio: %s, %.0f ms ahead of the speaker", open ? "open" : "none", double(latencySeconds) * 1000.0);
}

bool Game::initGraphics() {
    if (!renderer_.init(env_.frameW, env_.frameH, reinterpret_cast<const char*>(font_.data), font_.size, tier_)) return false;
    scene_.clearMeshes();
    for (int i = 0; i < meshCount_; ++i) {
        const int gpu = renderer_.addMesh(mesh_[i]);
        if (gpu < 0) return false;
        scene_.addMesh(meshName_[i], mesh_[i], hasClips_[i] ? &clips_[i] : nullptr, gpu);
    }
    // The ground set, the splat map, the gobo, the atlas: decoded here and freed after the upload (a lost context decodes
    // again: TECH_SPEC 5.1).
    Image8 albedo[4], nrh[4], splat, gobo, atlas;
    bool ok = true;
    auto load = [&](const char* name, Image8& im) {
        TexEntry t;
        char n[64];
        std::snprintf(n, sizeof n, "tex/%s", name);
        if (!readTex(pack_.find(n), t) || !decodePng(t.png, t.pngSize, im, name)) {
            SQ_ERR("content: texture %s", name);
            ok = false;
        }
    };
    const double t0 = double(SDL_GetTicksNS()) * 1e-9;
    for (int k = 0; k < 4; ++k) {
        char a[32], b[32];
        std::snprintf(a, sizeof a, "w01_albedo_%d", k);
        std::snprintf(b, sizeof b, "w01_nrh_%d", k);
        load(a, albedo[k]);
        load(b, nrh[k]);
    }
    load("w01_clearing_splat", splat);
    load("w01_gobo", gobo);
    load("fx_atlas", atlas);
    const int atlasW = atlas.w, atlasH = atlas.h;
    if (ok) {
        const V4 rect(-arena_.sizeX * 0.5f, -arena_.sizeY * 0.5f, arena_.sizeX * 0.5f, arena_.sizeY * 0.5f);
        ok = renderer_.setGround(albedo, nrh, splat, gobo, rect) && renderer_.setAtlas(atlas);
    }
    for (Image8* im : {&albedo[0], &albedo[1], &albedo[2], &albedo[3], &nrh[0], &nrh[1], &nrh[2], &nrh[3], &splat, &gobo, &atlas})
        std::free(im->pixels);
    SQ_LOG("textures: decoded and uploaded in %.0f ms", (double(SDL_GetTicksNS()) * 1e-9 - t0) * 1000.0);
    if (!ok) return false;
    const int budget = tier_ == 0 ? 1024 : (tier_ == 1 ? 2048 : 4096);
    if (!fx_.init(sprites_, spriteCount_, atlasW, atlasH, budget, fxLook_)) return false;
    // The arena's props (and the concept's crate): drawn instanced, one draw a mesh.
    static StaticInst inst[1024];
    static int instMesh[1024];
    int n = 0;
    auto prop = [&](const char* mesh, float x, float y, float yaw, float scale) {
        const int mi = scene_.meshIndex(mesh);
        if (mi < 0 || n >= 1024) return;
        inst[n] = {{x, y, 0, scale}, {0, 0, std::sin(yaw * 0.5f), std::cos(yaw * 0.5f)}, {1, 1, 1, 0}};
        instMesh[n++] = scene_.meshAt(mi).gpu;
    };
    if (mode_ == Mode::Concept) {
        conceptFlora(prop);
        prop("crate", -5.6f, 2.9f, 0.5f, 1.0f);
    } else {
        for (int i = 0; i < arena_.props; ++i) {
            const ArenaProp p = arena_.prop(i);
            prop(p.mesh, p.x, p.y, p.yaw, p.scale);
        }
    }
    prop("pod", arena_.podX, arena_.podY, arena_.podYaw, 1.0f);
    renderer_.setStatic(inst, instMesh, n);
    setupScene();
    graphicsReady_ = true;
    return true;
}

template <class Prop>
void Game::conceptFlora(Prop&& prop) {
    // The target picture's flora (docs/concept/look_scene.py, make_flora: its smaller clearing, its counts, its near edge of
    // big leaves and its trunk bases) from the arena's prop meshes; the arena's own layout is for play.
    auto clearing = [](float x, float y) { return (x / 11.5f) * (x / 11.5f) + ((y - 0.6f) / 6.6f) * ((y - 0.6f) / 6.6f); };
    fixedLightCount_ = 0;
    auto place = [&](std::initializer_list<const char*> meshes, int n, float cmin, float cmax, float smin, float smax) {
        for (int k = 0, tries = 0; k < n && tries < n * 60; ++tries) {
            const float x = rng_.range(-22, 22), y = rng_.range(-9, 22), c = clearing(x, y);
            if (c < cmin || c > cmax) continue;
            const char* mesh = meshes.begin()[rng_.rangei(0, int(meshes.size()) - 1)];
            const float s = rng_.range(smin, smax);
            prop(mesh, x, y, rng_.range(0, 6.28f), s);
            if (!std::strcmp(mesh, "w01_bulb") && fixedLightCount_ < 24)  // the arena's bulb light (tools/art/make_ground.py)
                fixedLights_[fixedLightCount_++] = {{x, y, 1.3f * s}, 3.5f, V3{0.050f, 0.807f, 1.0f} * 0.5f};
            ++k;
        }
    };
    place({"w01_plant_big_a", "w01_plant_big_b"}, 70, 1.02f, 3.2f, 0.8f, 1.5f);
    place({"w01_plant_big_a", "w01_plant_big_b"}, 9, 0.82f, 1.02f, 0.6f, 0.9f);
    place({"w01_fern"}, 130, 0.80f, 3.0f, 0.8f, 1.6f);
    place({"w01_fern"}, 14, 0.25f, 0.8f, 0.5f, 0.8f);
    place({"w01_grass"}, 520, 0.55f, 2.6f, 0.8f, 1.7f);
    place({"w01_grass"}, 150, 0.0f, 0.55f, 0.6f, 1.1f);
    place({"w01_bulb"}, 26, 0.86f, 2.2f, 0.9f, 1.6f);
    place({"w01_shroom_a", "w01_shroom_b"}, 22, 0.78f, 2.0f, 0.7f, 1.5f);
    place({"w01_rock_a", "w01_rock_b", "w01_rock_c"}, 22, 0.92f, 2.6f, 0.7f, 2.1f);
    place({"w01_rock_a", "w01_rock_b", "w01_rock_c"}, 5, 0.35f, 0.9f, 0.3f, 0.55f);
    for (float x : {-11.5f, -8.0f, -3.5f, 3.0f, 7.5f, 11.0f})
        prop(rng_.f01() < 0.5f ? "w01_plant_big_a" : "w01_plant_big_b", x + rng_.range(-0.8f, 0.8f), -7.4f + rng_.range(-0.4f, 0.5f),
             rng_.range(0, 6.28f), rng_.range(1.3f, 1.8f));
    const float trunks[8][3] = {{-13.5f, 9.5f, 1.3f}, {-4.0f, 12.5f, 1.6f}, {6.5f, 12.0f, 1.2f}, {14.0f, 8.0f, 1.5f},
                                {-16.5f, 1.0f, 1.2f}, {16.5f, -1.5f, 1.4f}, {12.0f, 15.0f, 1.7f}, {-10.0f, 16.0f, 1.5f}};
    for (const auto& t : trunks) prop("w01_trunk", t[0], t[1], rng_.range(0, 6.28f), t[2] / 1.3f);
}

void Game::destroyGraphics() {
    renderer_.destroy();
    graphicsReady_ = false;
}

void Game::resize(const GameEnv& env) {
    env_ = env;
    layout_ = {env.frameW, env.frameH, env.dpScale, env.safe};
}

void Game::setupScene() {
    scene_.reset();
    fx_.clear();
    renderer_.clearBattlefield();
    for (int s = 0; s < 4; ++s) {
        const HeroSpot& h = kHeroes[s];
        V3 at{h.x, h.y, 0};
        if (mode_ == Mode::Play && s == 0) at = {0, 0, 0};
        Actor* a = scene_.add("hero", at, deg(h.yawDeg));
        if (!a) continue;
        a->seat = s;
        a->weapon = scene_.meshIndex(mode_ == Mode::Play && s == 0 ? "wpn_timecard" : h.weapon);
        a->stride = 2.2f;
    }
    if (mode_ == Mode::Concept) {
        // docs/concept/look_scene.py's crowd: 46 Skitters in a sector to the right, six more behind, five Spitters, the Maul.
        int placed = 0;
        V3 pts[64];
        for (int tries = 0; placed < 46 && tries < 5000; ++tries) {
            const float a = deg(rng_.range(-62, 128)), r = rng_.range(3.4f, 12.5f);
            const V3 p{0.2f + std::cos(a) * r * 1.15f, 0.4f + std::sin(a) * r * 0.72f, 0};
            if (p.x < -6 || p.y > 8.2f || p.y < -6 || p.x > 13) continue;
            if (length(p - V3{7.6f, 4.4f, 0}) < 3.2f) continue;
            bool clear = true;
            for (int k = 0; k < placed && clear; ++k) clear = length(p - pts[k]) >= 0.95f;
            for (int k = 0; k < 4 && clear; ++k) clear = length(p - V3{kHeroes[k].x, kHeroes[k].y, 0}) >= 2.0f;
            if (clear) pts[placed++] = p;
        }
        for (const V3& p : {V3{-8.2f, -3.4f, 0}, V3{-9.3f, -1.9f, 0}, V3{-7.4f, -5.0f, 0}, V3{-10.4f, -4.0f, 0}, V3{-6.6f, 5.6f, 0},
                            V3{-8.0f, 6.6f, 0}})
            pts[placed++] = p;
        const float scales[6] = {0.85f, 1.0f, 1.0f, 1.15f, 1.3f, 1.55f};
        for (int k = 0; k < placed; ++k) {
            V3 nearest{kHeroes[0].x, kHeroes[0].y, 0};
            for (const HeroSpot& h : kHeroes)
                if (length(V3{h.x, h.y, 0} - pts[k]) < length(nearest - pts[k])) nearest = {h.x, h.y, 0};
            Actor* a = scene_.add("skitter", pts[k], angleTo(pts[k], nearest) + rng_.range(-0.3f, 0.3f), scales[rng_.rangei(0, 5)]);
            if (a) a->speed = 3.0f, a->stride = 1.4f;
        }
        for (const V3& p : {V3{3.2f, 6.9f, 0}, V3{6.2f, 7.6f, 0}, V3{10.6f, 1.6f, 0}, V3{-2.2f, 7.4f, 0}, V3{11.4f, -3.0f, 0}}) {
            Actor* a = scene_.add("spitter", p, angleTo(p, V3{0, 0.5f, 0}), rng_.range(1.0f, 1.2f));
            if (a) {
                a->act = scene_.meshAt(a->mesh).clipWindup;
                a->actTime = rng_.range(0.0f, 0.35f);
            }
        }
        if (Actor* a = scene_.add("maul", kBrute, angleTo(kBrute, V3{-2.0f, 0.6f, 0}))) {
            a->act = scene_.meshAt(a->mesh).clipWindup;
            a->actTime = 0.5f;
        }
        // The fight's leftovers: goo, the flame's scorch, the pod's scorch.
        for (int k = 0; k < 16; ++k) {
            const float a = deg(rng_.range(-50, 120)), r = rng_.range(2.2f, 5.5f);
            fx_.stampGoo({std::cos(a) * r, 0.5f + std::sin(a) * r * 0.75f, 0}, rng_.range(0.7f, 1.6f), faction_ * 0.35f);
        }
        fx_.stampScorch({1.3f + 3.6f * std::cos(deg(-10)), -1.9f + 3.6f * std::sin(deg(-10)), 0}, 5.2f);
        fx_.stampScorch({arena_.podX + 0.6f, arena_.podY - 0.4f, 0}, 4.8f);
        // The explosion on the Maul is young (0.15 s) when the picture is taken.
        boomCd_ = std::fmod(float(maxv(args_.frames, 1)) / 60.0f - 0.15f, 1.0f);
    } else if (mode_ == Mode::Horde) {
        for (int k = 0; k < 150; ++k) spawnEnemy(rng_.range(8.0f, 22.0f));
        boomCd_ = 1.0f;
        sweepCd_ = 8.0f;
    } else {
        // P0's little cast, now posed by its clips.
        for (const V3& p : {V3{6.5f, 5.2f, 0}, V3{7.6f, 3.6f, 0}, V3{5.2f, 6.8f, 0}}) scene_.add("skitter", p, 3.6f);
        scene_.add("spitter", {9.8f, 6.4f, 0}, 3.7f);
        scene_.add("burster", {-7.0f, 5.6f, 0}, -0.6f);
        scene_.add("hopper", {-8.4f, -2.4f, 0}, 0.2f);
        scene_.add("maul", {10.5f, -1.5f, 0}, 2.9f);
    }
}

void Game::spawnEnemy(float radius) {
    // bench_horde (PLAN 5): enemies walk in from round the arena toward the squad, mostly Skitters, at most three Mauls.
    static const char* kinds[] = {"skitter", "skitter", "skitter", "skitter", "skitter", "skitter", "skitter", "skitter",
                                  "spitter", "burster", "hopper", "skitter"};
    const char* kind = kinds[rng_.rangei(0, 11)];
    const int maul = scene_.meshIndex("maul");
    int mauls = 0;
    for (int i = 0; i < scene_.count(); ++i) mauls += scene_.actor(i).alive && scene_.actor(i).mesh == maul;
    if (mauls < 3 && rng_.f01() < 0.05f) kind = "maul";
    const float a = rng_.range(0, 2 * kPi);
    const V3 p{std::cos(a) * radius * 1.2f, 0.5f + std::sin(a) * radius * 0.8f, 0};
    const bool skitter = !std::strcmp(kind, "skitter");
    Actor* e = scene_.add(kind, p, a + kPi, skitter ? rng_.range(0.9f, 1.3f) : 1.0f);
    if (!e) return;
    e->speed = skitter ? 4.6f : !std::strcmp(kind, "burster") ? 5.6f : !std::strcmp(kind, "maul") ? 3.2f : 3.0f;
    e->stride = !std::strcmp(kind, "maul") ? 3.6f : 1.4f;
    const float ring = rng_.range(4.5f, 7.5f);  // where it stops: a ring round the squad, on its own side
    e->target = {std::cos(a) * ring, 0.5f + std::sin(a) * ring * 0.8f, 0};
}

void Game::killNear(V3 at, float radius, int limit) {
    for (int i = 0; i < scene_.count() && limit > 0; ++i) {
        Actor& e = scene_.actor(i);
        if (!e.alive || e.seat >= 0) continue;
        const V3 d = e.pos - at;
        if (length(d) > radius) continue;
        scene_.kill(e, normalize(d + V3{0, 0, 0.5f}) * 6.0f);
        fx_.splash(e.pos + V3{0, 0, 0.5f}, faction_ * 0.8f, 1.2f * e.scale);
        fx_.stampGoo(e.pos, 1.1f * e.scale, faction_ * 0.35f);
        --limit;
    }
}

void Game::heroFire(Actor& a, float dt, bool firing) {
    if (!firing || a.weapon < 0) return;
    const SceneMesh& w = scene_.meshAt(a.weapon);
    V3 mp, md;
    if (!scene_.muzzle(a, mp, md)) return;
    const bool accountant = !std::strcmp(w.name, "wpn_accountant");
    const V3 tint = seat_[a.seat < 0 ? 0 : a.seat];
    if (!std::strcmp(w.name, "wpn_leafblower")) {
        fx_.fireStream(mp, md, 5.6f, dt);
        return;
    }
    if (!std::strcmp(w.name, "wpn_jumper")) {
        if (mode_ == Mode::Concept || boltCd_ > 0) return;  // the concept draws its own chain
        V3 from = mp;  // a chain from the muzzle to the nearest three in front
        int hops = 0;
        for (int i = 0; i < scene_.count() && hops < 3; ++i) {
            Actor& e = scene_.actor(i);
            if (!e.alive || e.seat >= 0) continue;
            const V3 d = e.pos - from;
            if (length(d) > 9.0f || dot(normalize(d), md) < 0.3f) continue;
            const V3 to = e.pos + V3{0, 0, 0.6f * e.scale};
            fx_.bolt(from, to, {0.35f, 0.8f, 1.0f});
            e.flash = 1;
            from = to;
            ++hops;
        }
        return;
    }
    if (!std::strcmp(w.name, "wpn_finalnotice")) return;  // its rocket is scripted
    if (accountant) a.spin += dt * 30.0f;
    a.fireCd -= dt;
    if (a.fireCd > 0) return;
    a.fireCd += accountant ? 1.0f / 30.0f : 1.0f / 8.0f;
    fx_.muzzle(mp, md, accountant ? 1.15f : 1.0f, tint, accountant);
    const V3 spread{rng_.range(-0.05f, 0.05f), rng_.range(-0.05f, 0.05f), rng_.range(-0.02f, 0.0f)};
    const V3 dir = normalize(md + spread);
    fx_.tracer(mp + dir * 0.6f, mp + dir * 22.0f, lerp(V3{1, 0.72f, 0.3f}, tint, 0.3f), 70.0f);
    V3 ep, ed;
    if (scene_.ejectPort(a, ep, ed) && rng_.f01() < 0.6f) fx_.casing(ep, ed);
}

void Game::scriptConcept(float dt) {
    // The target picture's moment, kept going (ART_DIRECTION 3): every hero firing, the Maul hit by rockets.
    for (int i = 0; i < scene_.count(); ++i) {
        Actor& a = scene_.actor(i);
        if (a.seat >= 0 && a.alive) heroFire(a, dt, true);
    }
    boltCd_ -= dt;
    if (boltCd_ <= 0) {  // the chain of docs/concept/look_scene.py, redrawn 30 times a second
        V3 mp, md;
        if (scene_.muzzle(scene_.actor(1), mp, md)) {
            const V3 chain[5] = {mp, {3.0f, 6.7f, 1.3f}, {5.0f, 5.6f, 0.5f}, {6.2f, 7.5f, 1.3f}, {3.6f, 8.3f, 0.5f}};
            for (int k = 0; k < 4; ++k) fx_.bolt(chain[k], chain[k + 1], {0.35f, 0.8f, 1.0f});
        }
        boltCd_ += 1.0f / 30.0f;
    }
    boomCd_ -= dt;
    if (boomCd_ <= 0) {
        fx_.explosion(kBrute + V3{0.9f, 1.3f, 1.2f}, 1.6f);
        boomCd_ += 1.0f;
    }
    V3 mp, md;
    if (scene_.muzzle(scene_.actor(3), mp, md) && rng_.f01() < 0.5f) {  // the rocket's smoke trail
        const V3 hit = kBrute + V3{0.9f, 1.3f, 2.6f};
        fx_.smoke(lerp(mp, hit, rng_.range(0.05f, 0.5f)) + V3{0, 0, 0.2f}, 0.35f, 0.9f, {0, 0, 0.4f});
    }
    // The Spitters' globs in flight, the crate's pillar.
    static const V3 from[3] = {{6.2f, 7.6f, 1.9f}, {10.6f, 1.6f, 1.9f}, {-2.2f, 7.4f, 1.9f}};
    static const V3 to[3] = {{0.3f, 3.0f, 1.9f}, {1.3f, -1.9f, 1.9f}, {0.3f, 3.0f, 1.9f}};
    for (int k = 0; k < 3; ++k) fx_.decal("glow", 0, lerp(from[k], to[k], 0.42f), 0.6f, 0, faction_ * 8.0f, 1.0f, true);
    fx_.standing("pillar", {-5.6f, 2.9f, 0.6f}, 0.7f, 10.4f, V3{0.6f, 0.2f, 1.0f} * 0.5f, 1.0f);
}

void Game::scriptHorde(float dt) {
    // PLAN 5's graded scene, scripted: the squad turning and firing, 150 alive, an explosion a second, a Sweep every 8 s.
    int alive = 0;
    for (int i = 0; i < scene_.count(); ++i) {
        Actor& e = scene_.actor(i);
        if (!e.alive) continue;
        if (e.seat >= 0) {
            e.aim = deg(kHeroes[e.seat].yawDeg) + std::sin(time_ * 0.7f + float(e.seat) * 1.7f) * 1.1f;
            heroFire(e, dt, true);
            continue;
        }
        ++alive;
        // walk to the squad; die close to it, at the rate they arrive
        const V3 d = e.target - e.pos;
        const float l = length(d);
        if (l > 0.3f) {
            e.yaw = e.aim = std::atan2(d.y, d.x);
            e.pos = e.pos + d * (e.speed * dt / l);
        } else {
            e.speed = 0;
            e.life = minv(e.life, rng_.range(0.2f, 1.2f));
        }
        e.life -= dt;
        if (e.life <= 0) {
            scene_.kill(e, normalize(V3{d.x, d.y, 0}) * -5.0f + V3{0, 0, 2});
            fx_.splash(e.pos + V3{0, 0, 0.5f}, faction_ * 0.8f, 1.2f * e.scale);
            fx_.sparks(e.pos + V3{0, 0, 0.5f}, 5, {1, 0.7f, 0.3f}, 6);
            fx_.stampGoo(e.pos, 1.1f * e.scale, faction_ * 0.35f);
            --alive;
        }
    }
    for (int k = alive; k < 150; ++k) spawnEnemy(22.0f);
    boltCd_ -= dt;
    if (boltCd_ <= 0) boltCd_ += 1.0f / 30.0f;
    boomCd_ -= dt;
    if (boomCd_ <= 0) {
        boomCd_ += 1.0f;
        for (int i = 0; i < scene_.count(); ++i) {  // on a crowd: the first enemy 4-12 m out
            const Actor& e = scene_.actor(i);
            if (!e.alive || e.seat >= 0) continue;
            const float l = length(e.pos);
            if (l < 4 || l > 12) continue;
            const V3 at = e.pos;
            fx_.explosion(at, 1.8f);
            killNear(at, 3.0f, 6);
            shakeAmt_ = maxv(shakeAmt_, 0.5f);
            break;
        }
    }
    sweepCd_ -= dt;
    if (sweepCd_ <= 0) {
        sweepCd_ += 8.0f;
        fx_.ring({0, 0.5f, 0.06f}, 20.0f, {1, 1, 1}, 0.6f);
        shakeAmt_ = 1.0f;
        shock_[1][0] = 0.5f, shock_[1][1] = 0.5f, shock_[1][2] = 0.02f, shock_[1][3] = 0.03f;
    }
}

void Game::scriptPlay(float dt) {
    // The player's hero (seat 1): the move by the left stick or the keys, the aim by the right stick, fire while it aims.
    Actor& me = scene_.actor(0);
    const float radius = layout_.px(stickRadiusDp_);
    V2 in;
    if (move_.on) {
        const V2 d = move_.knob - move_.base;
        in = {d.x / radius, -d.y / radius};  // screen y runs down, the world's y away from the camera
    } else {
        in = {float(keys_[3]) - float(keys_[2]), float(keys_[0]) - float(keys_[1])};
    }
    float len = std::sqrt(in.x * in.x + in.y * in.y);
    if (len < deadZone_) in = {}, len = 0;
    if (len > 1.0f) in = in * (1.0f / len), len = 1.0f;
    const V2 want = in * runSpeed_;
    heroVel_ = heroVel_ + (want - heroVel_) * clampv(dt / maxv(accelSeconds_, 1e-3f), 0.0f, 1.0f);
    me.pos = {clampv(me.pos.x + heroVel_.x * dt, -22.0f, 22.0f), clampv(me.pos.y + heroVel_.y * dt, -16.0f, 16.0f), 0};
    me.speed = std::sqrt(heroVel_.x * heroVel_.x + heroVel_.y * heroVel_.y);
    if (me.speed > 0.3f) me.yaw = std::atan2(heroVel_.y, heroVel_.x);
    bool firing = false;
    if (aim_.on) {
        const V2 d = aim_.knob - aim_.base;
        const float l = std::sqrt(d.x * d.x + d.y * d.y);
        if (l > radius * deadZone_) {
            me.aim = std::atan2(-d.y, d.x);
            firing = true;
        }
    } else if (me.speed > 0.3f) {
        me.aim = me.yaw;
    }
    heroFire(me, dt, firing);
}

void Game::pointer(const PointerEvent& e) {
    // TECH_SPEC 4: a stick is born where a finger lands in its side of the screen; the knob follows the finger and drags the
    // base when pulled past the rim.
    const float w = float(env_.frameW);
    const float radius = layout_.px(stickRadiusDp_);
    if (e.type == PtrType::Down) {
        Stick* s = e.x < w * 0.45f ? &move_ : (e.x > w * 0.55f ? &aim_ : nullptr);
        if (s && !s->on) {
            s->on = true;
            s->id = e.id;
            s->base = s->knob = {e.x, e.y};
        }
        return;
    }
    for (Stick* s : {&move_, &aim_}) {
        if (!s->on || s->id != e.id) continue;
        if (e.type == PtrType::Up) {
            s->on = false;
            continue;
        }
        s->knob = {e.x, e.y};
        V2 d = s->knob - s->base;
        const float len = std::sqrt(d.x * d.x + d.y * d.y);
        if (len > radius) s->base = s->knob - d * (radius / len);
    }
}

void Game::key(Key k, bool down) {
    switch (k) {
        case Key::MoveUp: keys_[0] = down; break;
        case Key::MoveDown: keys_[1] = down; break;
        case Key::MoveLeft: keys_[2] = down; break;
        case Key::MoveRight: keys_[3] = down; break;
        case Key::Debug:
            if (down) debugReadout_ = !debugReadout_;
            break;
        case Key::Back:
            if (down && !platform::isWeb()) quit_ = true;
            break;
        default: break;
    }
}

void Game::advance(double frameSeconds, bool fixedStep) {
    (void)frameSeconds;
    (void)fixedStep;  // no rules to tick until P2 (the 60 Hz simulation)
}

void Game::update(float dt, float alpha) {
    (void)alpha;
    if (!graphicsReady_) return;
    time_ += dt;
    ++frame_;
    V3 eye, target;
    M4 view, proj;
    camera(eye, target, view, proj);
    fx_.update(dt, target);
    if (mode_ == Mode::Concept) scriptConcept(dt);
    else if (mode_ == Mode::Horde) scriptHorde(dt);
    else scriptPlay(dt);
    scene_.update(dt);
    // This frame's decals: each hero's seat ring; on Low, blob shadows in place of the shadow map.
    for (int i = 0; i < scene_.count(); ++i) {
        const Actor& a = scene_.actor(i);
        if (!a.alive) continue;
        if (a.seat >= 0) fx_.decal("seat_ring", a.seat, a.pos + V3{0, 0, 0.04f}, 2.4f, 0, seat_[a.seat] * 1.6f, 1.0f, false);
        if (tier_ == 0) fx_.decal("glow", 0, a.pos + V3{0.3f, -0.25f, 0.03f}, 1.6f * a.scale, 0, {0, 0, 0}, 0.55f, false);
    }
    fx_.weather(tier_ == 0 ? 60 : 160, V3{0.85f, 1.0f, 0.6f});  // PLACEHOLDER: the spores' colour (look.json has none)
    fx_.build(fixedLights_, fixedLightCount_);
    // Shake (GAME_DESIGN 11): the camera moves, never the HUD; none in pictures (they compare with a still).
    shakeAmt_ = maxv(0.0f, shakeAmt_ - dt * 3.0f);
    const float m = mode_ == Mode::Concept ? 0.0f : shakeAmt_ * 0.25f;  // PLACEHOLDER: look.feel has no shake row yet
    shake_ = {rng_.range(-m, m), rng_.range(-m, m), 0};
    for (auto& s : shock_) {
        if (s[3] <= 0) continue;
        s[2] += dt * 0.9f;
        s[3] = maxv(0.0f, s[3] - dt * 0.05f);
    }
}

void Game::frameShown(float intervalSeconds) { frameMs_ = mixf(frameMs_, intervalSeconds * 1000.0f, 0.1f); }

void Game::camera(V3& eye, V3& target, M4& view, M4& proj) const {
    const float aspect = float(env_.frameW) / float(maxv(1, env_.frameH));
    const float fovY = 2.0f * std::atan(std::tan(fovX_ * 0.5f) / aspect);
    if (mode_ == Mode::Play && scene_.count() > 0) {
        const Actor& me = scene_.actorAt(0);
        target = {me.pos.x + std::cos(me.aim) * lookAhead_, me.pos.y + std::sin(me.aim) * lookAhead_, targetZ_};
    } else {
        target = {0.0f, 0.9f, targetZ_};  // the concept's camera (docs/concept/look_scene.py)
    }
    target = target + shake_;
    eye = target + V3{0, -std::cos(pitch_) * distance_, std::sin(pitch_) * distance_};
    view = lookAt(eye, target, {0, 0, 1});
    proj = perspective(fovY, aspect, 1.0f, 150.0f);
}

M4 Game::shadowFit(V3 eye, V3 target) const {
    // The camera's footprint (rays through the screen's corners to z = 0 and z = 3) plus 6 m, seen from the sun, in a square
    // box snapped to the map's texels so the shadows do not crawl as the camera moves (TECH_SPEC 5.2 pass 1).
    const float aspect = float(env_.frameW) / float(maxv(1, env_.frameH));
    const float tx = std::tan(fovX_ * 0.5f), ty = tx / aspect;
    const V3 f = normalize(target - eye), r = normalize(cross(f, {0, 0, 1})), u = cross(r, f);
    const V3 L = sunTo_ * -1.0f;  // toward the sun
    const M4 lv = lookAt(L * 80.0f, {0, 0, 0}, std::fabs(L.z) > 0.99f ? V3{0, 1, 0} : V3{0, 0, 1});
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f, zFar = -1e9f;
    for (int c = 0; c < 4; ++c) {
        const V3 d = f + r * (c & 1 ? tx : -tx) + u * (c & 2 ? ty : -ty);
        for (float z : {0.0f, 3.0f}) {
            const float t = d.z < -1e-3f ? (z - eye.z) / d.z : 60.0f;
            const V3 g = eye + d * minv(t, 60.0f);
            for (float mx : {-6.0f, 6.0f})
                for (float my : {-6.0f, 6.0f}) {
                    const V3 q = transformPoint(lv, g + V3{mx, my, 0});
                    x0 = minv(x0, q.x), x1 = maxv(x1, q.x), y0 = minv(y0, q.y), y1 = maxv(y1, q.y), zFar = maxv(zFar, -q.z);
                }
        }
    }
    const float ext = maxv(x1 - x0, y1 - y0);
    const float texel = ext / float(maxv(renderer_.shadowSize(), 16));
    x0 = std::floor(x0 / texel) * texel;
    y0 = std::floor(y0 / texel) * texel;
    return ortho(x0, x0 + ext, y0, y0 + ext, 1.0f, zFar + 20.0f) * lv;
}

void Game::drawHud() {
    hudLines_.clear();
    hudGlows_.clear();
    ui_.clear();
    const Layout& L = layout_;
    const float x0 = L.safe.left + L.px(16), y0 = L.top() + L.px(16);
    TextStyle title;
    title.cap = L.px(22);
    title.top = title.bottom = hexLinear(kAccent);
    renderer_.font().draw(hudLines_, x0, y0 + title.cap, title, "SQUADRANT");
    if (debugReadout_) {
        TextStyle small;
        small.cap = L.px(11);
        small.top = small.bottom = hexLinear(kPaper);
        static const char* tiers[3] = {"LOW", "MEDIUM", "HIGH"};
        int alive = 0;
        for (int i = 0; i < scene_.count(); ++i) alive += scene_.actorAt(i).alive;
        char line[128];
        std::snprintf(line, sizeof line, "P1  %s  %.1f MS  %d DRAWS  %s  %d ALIVE  %d FX  %d LIGHTS", SQ_VERSION, double(frameMs_),
                      renderer_.lastDrawCalls(), tiers[tier_], alive, fx_.alive(), fx_.lightCount());
        renderer_.font().draw(hudLines_, x0, y0 + title.cap + L.px(20), small, line);
    }
    // The sticks, where the thumbs are.
    const float radius = L.px(stickRadiusDp_);
    const Stick* sticks[2] = {&move_, &aim_};
    for (int i = 0; i < 2; ++i) {
        const Stick& s = *sticks[i];
        if (!s.on) continue;
        const V3 col = i == 0 ? V3{0.8f, 0.8f, 0.85f} : seat_[0];
        const int seg = 40;
        for (int k = 0; k < seg; ++k) {
            const float a0 = 2 * kPi * float(k) / seg, a1 = 2 * kPi * float(k + 1) / seg;
            hudLines_.line({s.base.x + std::cos(a0) * radius, s.base.y + std::sin(a0) * radius},
                           {s.base.x + std::cos(a1) * radius, s.base.y + std::sin(a1) * radius}, L.px(2), col * 0.6f);
        }
        hudLines_.disc(s.knob, radius * 0.42f, col * 0.8f);
    }
}

void Game::render(unsigned fbo, int w, int h) {
    if (!graphicsReady_) return;
    FrameDraw d;
    V3 eye, target;
    M4 view, proj;
    camera(eye, target, view, proj);
    const M4 vp = proj * view;
    std::memcpy(d.fu.viewProj, vp.m, sizeof vp.m);
    d.lightVP = shadowFit(eye, target);
    const M4 sm = translation({0.5f, 0.5f, 0.5f}) * scaling({0.5f, 0.5f, 0.5f}) * d.lightVP;
    std::memcpy(d.fu.shadowMat, sm.m, sizeof sm.m);
    const V3 f = normalize(target - eye), r = normalize(cross(f, {0, 0, 1})), u = cross(r, f);
    d.fu.camPos = V4(eye, 0);
    d.fu.camRight = V4(r, 0);
    d.fu.camUp = V4(u, 0);
    d.fu.time = V4(std::fmod(time_, 1000.0f), 1, 0, 0);
    d.fu.hdr = V4(1, float(tier_), args_.reduceFlashing ? 1.0f : 0.0f, 0);
    d.fu.sunDir = V4(sunTo_, sunStrength_);
    d.fu.sunColor = V4(sunColor_, 0);
    d.fu.ambient = V4(ambient_, rim_);
    d.fu.fog = V4(fogColor_, fogDensity_);
    d.fu.gobo = V4(goboDrift_.x * time_, goboDrift_.y * time_, 1.0f / goboTile_, goboStrength_);
    d.fu.arena = V4(-arena_.sizeX * 0.5f, -arena_.sizeY * 0.5f, 1.0f / arena_.sizeX, 1.0f / arena_.sizeY);
    d.clear = fogColor_ * 0.3f;
    d.ground = true;
    d.groundRect = V4(-70, -50, 70, 70);
    skinCount_ = scene_.build(renderer_, skins_, kMaxSkins, eye, seat_, boneRows_);
    d.skins = skins_;
    d.skinCount = skinCount_;
    d.boneRows = boneRows_;
    d.fxAlpha = fx_.alpha();
    d.fxAlphaCount = fx_.alphaCount();
    d.fxAdd = fx_.add();
    d.fxAddCount = fx_.addCount();
    d.stamps = fx_.stamps();
    d.stampCount = fx_.stampCount();
    d.lights = fx_.lights();
    d.lightCount = fx_.lightCount();
    d.faction = faction_;
    d.glowGain = tun("look.hdr.glowMaterialGain");
    d.comp = grade_;
    d.comp.bloomLevels = tier_ == 0 ? 4 : (tier_ == 1 ? 5 : 6);
    d.comp.fxaa = tier_ > 0;
    if (tier_ == 0) d.comp.grain = 0, d.comp.aberrationPx = 0;
    std::memcpy(d.comp.shock, shock_, sizeof shock_);
    d.frameIndex = frame_;
    if (!args_.noHud) {
        drawHud();
        d.hudLines = &hudLines_;
        d.hudGlows = &hudGlows_;
        d.uiTop = &ui_;
    }
    renderer_.draw(d, fbo, w, h);
}

}  // namespace sq
