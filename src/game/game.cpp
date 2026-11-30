// The game's start, its flow between screens, and input (TECH_SPEC 4, 11).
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
#include "game/content_load.h"
#include "game/refresh.h"
#include "net/wire.h"
#include "platform/platform.h"

namespace sq {

// The content and the world are big fixed blocks (TECH_SPEC 3.1): static, not on any stack.
sim::Content g_content;
sim::World g_world;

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

// The scene's light units against the concept's (Blender's sun in its own units against the engine's world-1 sun): measured
// in P1 so that the picture `concept` meets the target's light numbers (docs/PROGRESS.md, P1: look.json's exposure 0.59 x
// 2.71 gave dark share 0.108 and mean luminance 0.351 against 0.152 and 0.387). Measured again once the shadow pass's depth
// offset stopped big props shadowing themselves whole (2026-11-27): x 2.62 gives 0.105 and 0.350 (x 2.55: 0.114, 0.343).
constexpr float kSceneToLook = 2.62f;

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
    const PackEntry t = pack_.find("tuning"), tx = pack_.find("text");
    if (!tuningLoad(t.data, t.size) || !textLoad(tx.data, tx.size)) return false;
    for (int i = 0; i < args_.setCount; ++i)
        if (!setTuningPair(args_.sets[i])) {
            SQ_ERR("args: --set %s: unknown name or bad value", args_.sets[i]);
            return false;
        }
    font_ = pack_.find("font");
    if (!font_.data || !parseArena(pack_.find("arena/w01_clearing"), arena_, "w01_clearing")) {  // (the stage's fallback)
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
    if (meshCount_ == kMaxMeshes) SQ_WARN("content: more meshes than %d; the rest are left out", kMaxMeshes);
    if (!loadContent(pack_, g_content)) return false;
    const PackEntry au = pack_.find("audio"), snd = pack_.find("snd");
    if (!mixer_.load(au.data, au.size, snd.data, snd.size)) SQ_WARN("audio: the pack's sounds did not load");
    SQ_LOG("content: %s, %d entries, hash %016llx, %d tuning values, %d meshes, %d props, %d sprites", path, pack_.count(),
           (unsigned long long)pack_.contentHash(), tuningCount(), meshCount_, arena_.props, spriteCount_);
    return true;
}

void Game::readLook(int world) {
    // look.json's row of the contract's world (TECH_SPEC 5; P7): its sun, sky, fog, fauna glow and grade. World 1's value
    // where a row has none (every world's ground, arenas, props and fauna are its own pack's: A1 to A13).
    world_ = clampv(world, 0, 9);
    char wn[80];
    auto W = [&](const char* field) {
        std::snprintf(wn, sizeof wn, "look.worlds.%d.%s", world_, field);
        if (!tunHas(wn) && !tunHasf("%s.r", wn) && !tunHasf("%s.0", wn)) std::snprintf(wn, sizeof wn, "look.worlds.0.%s", field);
        return wn;
    };
    pitch_ = deg(tun("look.camera.pitchDegrees"));
    fovX_ = deg(tun("look.camera.fovHorizontalDegrees"));
    // the picture `concept` keeps the concept's camera; play sees tuning.json's ground width across the screen at the
    // target (camera.groundWidthMetres, wider at the owner's word, 2026-11-27) and its lead
    distance_ = tun("look.camera.distance");
    if (mode_ != Mode::Concept) distance_ = tun("camera.groundWidthMetres") * 0.5f / std::tan(fovX_ * 0.5f);
    lookAhead_ = tun("camera.lookAheadMetres");
    lookAheadSeconds_ = tun("camera.lookAheadSeconds");
    targetZ_ = tun("look.camera.targetHeight");
    followSeconds_ = tun("camera.followSeconds");
    pickupLight_[0] = tunf(0.9f, "look.effectLights.pickupPillar.strength");
    pickupLight_[1] = tunf(1.0f, "look.effectLights.pickupPillar.atMetres");
    pickupLight_[2] = tunf(3.5f, "look.effectLights.pickupPillar.range");
    sunTo_ = normalize(tunVec("look.sun.travelsToward")) * -1.0f;
    sunColor_ = tunColor(W("sun.color"));
    sunStrength_ = tun(W("sun.strength"));
    if (sunStrength_ < 0.05f) {
        // PLACEHOLDER (P7, P8): worlds 4, 5, 6 and 9 have no sun; their light is the fixed lights of their own arena files
        // (packs A7 to A12, the planner's). On world 1's arena they would be black, so a dim light in the fauna's glow
        // stands in until those arenas exist.
        sunColor_ = lerp(tunColor(W("fauna.glow")), V3{1, 1, 1}, 0.5f);
        sunStrength_ = 0.4f;
    }
    // look.json's ambient is the sky's radiance against the sun's strength (world 1: 0.22, the concept's 1.3 sky over its 6.4
    // sun); a sky of radiance L lights an open floor by pi x L, which is the engine's flat ambient term.
    const float ambientStrength = tun(W("ambient.strength"));  // (one W a statement: it reuses its buffer)
    ambient_ = tunColor(W("ambient.color")) * (ambientStrength * kPi);
    pulseSeconds_ = tunf(0, "look.worlds.%d.ambient.pulseSeconds", world_);
    pulseDepth_ = tunf(0, "look.worlds.%d.ambient.pulseDepth", world_);
    fogColor_ = tunColor(W("fog.color"));
    fogDensity_ = tun(W("fog.density"));
    // a cave's lamp on each hero (an arena's `dark` with no clock): look.worlds.N.heroLamp when the planner names it, else
    // the numbers asked for in docs/FABLE_TODO.md item 0 (a 14 m cone of 70 degrees, #FFE8C0, a 3 m pool at the feet);
    // PLACEHOLDER: its strength, 1 (times the sun at the light's height)
    lampColor_ = tunHasf("look.worlds.%d.heroLamp.color.r", world_) ? tunColor(W("heroLamp.color")) : V3{1.0f, 0.81f, 0.53f};
    lampCone_ = tunf(14, "look.worlds.%d.heroLamp.coneMetres", world_);
    lampDegrees_ = tunf(70, "look.worlds.%d.heroLamp.coneDegrees", world_);
    lampPool_ = tunf(3, "look.worlds.%d.heroLamp.poolMetres", world_);
    lampStrength_ = tunf(1, "look.worlds.%d.heroLamp.strength", world_);
    faction_ = tunColor(W("fauna.glow"));
    goboStrength_ = tun(W("goboStrength"));
    goboTile_ = tun("look.sun.goboTileMetres");
    goboDrift_ = {tun("look.sun.goboDriftMetresPerSecond.0"), tun("look.sun.goboDriftMetresPerSecond.1")};
    rim_ = tun("look.rim.strength");
    mixer_.setRoom(tun(W("reverb.seconds")), tun(W("reverb.lowpassHz")), tun(W("reverb.send")));
    for (int s = 0; s < 4; ++s) {
        char n[48];
        std::snprintf(n, sizeof n, "look.seats.%d.color", s);
        seat_[s] = tunColor(n);
    }
    grade_.exposure = tun(W("exposure")) * kSceneToLook;
    grade_.bloomStrength = tun(W("grade.bloom"));
    grade_.saturation = tun(W("grade.saturation"));
    grade_.contrast = tun(W("grade.contrast"));
    grade_.shadowTint = tunVec(W("grade.shadowTint"));
    grade_.highlightTint = tunVec(W("grade.highlightTint"));
    grade_.vignette = tun(W("grade.vignette"));
    grade_.grain = tun(W("grade.grain")) * 255.0f;
    grade_.aberrationPx = tun(W("grade.aberrationPx"));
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
    stickRadiusDp_ = tun("hero.stickRadiusDp");
    deadZone_ = tun("hero.stickDeadZone");
}

namespace {
// The UI's dp: the display's, shrunk on a screen shorter or narrower than the layouts were made for (410 x 880 dp: a phone
// held sideways at 1080 px and dp 2.625, where every screen fits). A 360 dp tall phone (dp 3) ran rows off its bottom
// and overlapped panels; there the whole UI scales down a little instead (its 48 dp buttons are about 42 dp).
float uiDp(const GameEnv& env) {
    const float d = maxv(0.5f, env.dpScale);
    return d * minv(1.0f, minv(float(env.frameH) / d / 410.0f, float(env.frameW) / d / 880.0f));
}
}  // namespace

bool Game::init(const Args& args, const GameEnv& env) {
    args_ = args;
    env_ = env;
    layout_ = {env.frameW, env.frameH, uiDp(env), env.safe};
    if (!loadPack()) return false;
    mode_ = !std::strcmp(args_.picture, "concept") ? Mode::Concept : Mode::Play;
    readLook(0);
    // The tier (TECH_SPEC 5.9): --tier; else High on a computer, Medium on a phone or a touch browser.
    tier_ = args_.tier >= 0 ? args_.tier : (platform::isAndroid() || (platform::isWeb() && !platform::hasKeyboard()) ? 1 : 2);
    if (args_.seed >= 0) rng_.reseed(u64(args_.seed));
    if (!std::strcmp(args_.scenario, "sim_hash")) {
        // TECH_SPEC 3.5: four careful bots on 1.1 for 3600 ticks from seed 7; the hash must match on every platform
        sim::WorldConfig cfg;
        cfg.content = &g_content;
        cfg.players = 4;
        cfg.seed = 7;
        for (int s = 0; s < 4; ++s) cfg.hero[s] = s % g_content.heroCount;
        g_world.init(cfg);
        sim::Input in[4];
        for (int s = 0; s < 4; ++s) bots_[s].init(s, sim::BotPolicy::Careful, 7);
        for (int t = 0; t < 3600 && g_world.phase() != sim::Phase::Done && g_world.phase() != sim::Phase::Failed; ++t) {
            for (int s = 0; s < 4; ++s) in[s] = bots_[s].think(g_world);
            g_world.tick(in);
        }
        SQ_TAG("SQSIM", "sim_hash %016llx after %u ticks", (unsigned long long)g_world.hash(), g_world.tickCount());
        quit_ = true;
    }
    mixer_.init(48000);
    mixer_.setVoiceLimit(tier_ == 0 ? 24 : 32);
    reduceFlashingArg_ = args_.reduceFlashing;
    loadProgress();
    if (save_.tier >= 0 && args_.tier < 0) tier_ = save_.tier;
    mixer_.setVoiceLimit(tier_ == 0 ? 24 : 32);
    if (args_.tierProbe || (platform::isAndroid() && save_.tier < 0 && args_.tier < 0 && !args_.flowTest && !args_.bot[0] &&
                            args_.frames <= 0 && !args_.picture[0] && !args_.coop[0] && !std::strcmp(args_.scenario, "play"))) {
        probeTier_ = tier_ = 2;
        mixer_.setVolumes(0, 0, 0);  // the probe's fight is not heard
        SQ_TAG("SQLIFE", "tier probe: starting at High");
    }
    screen_ = save_.noticeSeen || args_.frames > 0 ? Screen::Title : Screen::Notice;
    if (args_.coop[0]) screen_ = Screen::Title;  // --coop: the co-op screens from the command line (coopFrame)
    // --picture screen_<name> shows that screen (the flow test and the layout lint's pictures)
    static const struct {
        const char* name;
        Screen s;
    } kPictures[] = {{"screen_title", Screen::Title}, {"screen_board", Screen::Board}, {"screen_briefing", Screen::Briefing},
                     {"screen_locker", Screen::Locker}, {"screen_crew", Screen::Crew}, {"screen_settings", Screen::Settings},
                     {"screen_notice", Screen::Notice}, {"screen_coop", Screen::Coop}};
    for (const auto& p : kPictures)
        if (!std::strcmp(args_.picture, p.name)) screen_ = p.s;
    if (!std::strcmp(args_.picture, "screen_title_update")) screen_ = Screen::Title, updateOverride_ = 999;  // the pill's layout
    return true;
}

void Game::setAudio(bool open, float latencySeconds) {
    SQ_LOG("audio: %s, %.0f ms ahead of the speaker", open ? "open" : "none", double(latencySeconds) * 1000.0);
}

void Game::addProp(const char* mesh, float x, float y, float yaw, float scale) {
    const int mi = scene_.meshIndex(mesh);
    if (mi < 0 || propCount_ >= kMaxProps) return;
    props_[propCount_] = {{x, y, 0, scale}, {0, 0, std::sin(yaw * 0.5f), std::cos(yaw * 0.5f)}, {1, 1, 1, 0}};
    propMesh_[propCount_++] = scene_.meshAt(mi).gpu;
}

bool Game::loadStage() {
    // The arena: the planner's file when the pack has it, else The Clearing
    char an[48];
    std::snprintf(an, sizeof an, "arena/%s", stageArena_);
    if (!parseArena(pack_.find(an), arena_, stageArena_)) {
        std::snprintf(stageArena_, sizeof stageArena_, "w01_clearing");
        if (!parseArena(pack_.find("arena/w01_clearing"), arena_, "w01_clearing")) return false;
    }
    fixedLightCount_ = 0;
    fixedDim_ = 0;
    for (int i = 0; i < arena_.lights && fixedLightCount_ < 24; ++i) {
        const ArenaLight L = arena_.light(i);
        fixedLights_[fixedLightCount_++] = {{L.x, L.y, L.z}, L.range, V3{L.r, L.g, L.b} * L.strength};
    }
    // The ground set, the splat map, the gobo: decoded here and freed after the upload (a lost context decodes again:
    // TECH_SPEC 5.1); the world's own files, else world 1's
    Image8 albedo[4], nrh[4], splat, gobo;
    bool ok = true;
    auto has = [&](const char* name) {
        char n[64];
        std::snprintf(n, sizeof n, "tex/%s", name);
        return pack_.find(n).data != nullptr;
    };
    auto load = [&](const char* name, const char* fallback, Image8& im) {
        const char* use = has(name) ? name : fallback;
        TexEntry t;
        char n[64];
        std::snprintf(n, sizeof n, "tex/%s", use);
        if (!readTex(pack_.find(n), t) || !decodePng(t.png, t.pngSize, im, use)) {
            SQ_ERR("content: texture %s", use);
            ok = false;
        }
    };
    const double t0 = double(SDL_GetTicksNS()) * 1e-9;
    char a[40], b[40], fa[40], fb[40];
    for (int k = 0; k < 4; ++k) {
        std::snprintf(a, sizeof a, "w%02d_albedo_%d", stageWorld_, k);
        std::snprintf(b, sizeof b, "w%02d_nrh_%d", stageWorld_, k);
        std::snprintf(fa, sizeof fa, "w01_albedo_%d", k);
        std::snprintf(fb, sizeof fb, "w01_nrh_%d", k);
        load(a, fa, albedo[k]);
        load(b, fb, nrh[k]);
    }
    std::snprintf(a, sizeof a, "%s_splat", stageArena_);
    load(a, "w01_clearing_splat", splat);
    std::snprintf(a, sizeof a, "w%02d_gobo", stageWorld_);
    load(a, "w01_gobo", gobo);
    if (ok) {
        const V4 rect(-arena_.sizeX * 0.5f, -arena_.sizeY * 0.5f, arena_.sizeX * 0.5f, arena_.sizeY * 0.5f);
        ok = renderer_.setGround(albedo, nrh, splat, gobo, rect);
    }
    for (Image8* im : {&albedo[0], &albedo[1], &albedo[2], &albedo[3], &nrh[0], &nrh[1], &nrh[2], &nrh[3], &splat, &gobo})
        std::free(im->pixels);
    SQ_LOG("stage: %s on world %d's ground, decoded and uploaded in %.0f ms", stageArena_, stageWorld_,
           (double(SDL_GetTicksNS()) * 1e-9 - t0) * 1000.0);
    if (!ok) return false;
    // The arena's props, drawn instanced (one draw a mesh); the picture `concept` has the target's own flora.
    propCount_ = 0;
    if (mode_ == Mode::Concept) {
        conceptFlora();
    } else {
        for (int i = 0; i < arena_.props; ++i) {
            const ArenaProp p = arena_.prop(i);
            addProp(p.mesh, p.x, p.y, p.yaw, p.scale);
        }
    }
    addProp("pod", arena_.podX, arena_.podY, arena_.podYaw, 1.0f);
    renderer_.setStatic(props_, propMesh_, propCount_);
    renderer_.clearBattlefield();
    return true;
}

bool Game::uiImage(int slot, float u0, float v0, float u1, float v1, float cx, float cy, float w, float h, u32 tint, bool colour,
                   float angle) {
    if (slot < 0 || slot > 3 || uiImgW_[slot] <= 0) return false;
    uiBatch_.image(cx, cy, w, h, slot, u0, v0, u1, v1, rgba(tint), colour, angle);
    return true;
}

bool Game::uiIcon(const char* name, float cx, float cy, float size, u32 tint) {
    char n[64];
    std::snprintf(n, sizeof n, "ui.icons.%s.0", name);
    if (!tunHas(n) || uiImgW_[1] <= 0) return false;
    const float x = tunf(0, "ui.icons.%s.0", name), y = tunf(0, "ui.icons.%s.1", name), w = tunf(96, "ui.icons.%s.2", name),
                h = tunf(96, "ui.icons.%s.3", name), W = float(uiImgW_[1]), H = float(uiImgH_[1]);
    return uiImage(1, x / W, y / H, (x + w) / W, (y + h) / H, cx, cy, size, size * h / w, tint, false);
}

bool Game::uiStamp(const char* name, float cx, float cy, float height, u32 tint, float angle) {
    char n[64];
    std::snprintf(n, sizeof n, "ui.stamps.%s.0", name);
    if (!tunHas(n) || uiImgW_[2] <= 0) return false;
    const float x = tunf(0, "ui.stamps.%s.0", name), y = tunf(0, "ui.stamps.%s.1", name), w = tunf(1, "ui.stamps.%s.2", name),
                h = tunf(1, "ui.stamps.%s.3", name), W = float(uiImgW_[2]), H = float(uiImgH_[2]);
    return uiImage(2, x / W, y / H, (x + w) / W, (y + h) / H, cx, cy, height * w / h, height, tint, false, angle);
}

void Game::applyLight(int contract) {
    wetnessAdd_ = 0;
    weather_[0] = 0;
    // the contract's own row (written rows come first in the table, in order); generated ones have none
    const char* id = textf("contracts.%d.id", contract);
    if (!id || std::strcmp(id, g_content.contracts[contract].id) || !tunHasf("contracts.%d.light.sunTimes", contract)) return;
    char n[64];
    std::snprintf(n, sizeof n, "contracts.%d.light.sunColour", contract);
    if (tunHasf("%s.r", n)) sunColor_ = tunColor(n);
    sunStrength_ *= tunf(1, "contracts.%d.light.sunTimes", contract);
    ambient_ = ambient_ * tunf(1, "contracts.%d.light.ambientTimes", contract);
    const float fl = tunf(1, "contracts.%d.light.fixedLightTimes", contract);
    for (int i = 0; i < fixedLightCount_; ++i) fixedLights_[i].color = fixedLights_[i].color * fl;
    wetnessAdd_ = tunf(0, "contracts.%d.light.wetnessAdd", contract);
    if (const char* w = textf("contracts.%d.light.weather", contract)) std::snprintf(weather_, sizeof weather_, "%s", w);
}

void Game::setStage(int contract) {
    const sim::ContractDef& k = g_content.contracts[clampv(contract, 0, g_content.contractCount - 1)];
    const char* id = g_content.arenas[clampv(k.arena, 0, g_content.arenaCount - 1)].id;
    if (!std::strcmp(id, stageArena_) && k.world == stageWorld_) return;
    std::snprintf(stageArena_, sizeof stageArena_, "%s", id);
    stageWorld_ = k.world;
    if (graphicsReady_ && !loadStage()) SQ_WARN("stage: %s did not load", id);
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
    Image8 atlas;
    TexEntry at;
    if (!readTex(pack_.find("tex/fx_atlas"), at) || !decodePng(at.png, at.pngSize, atlas, "fx_atlas") || !renderer_.setAtlas(atlas)) {
        SQ_ERR("content: texture fx_atlas");
        std::free(atlas.pixels);
        return false;
    }
    const int atlasW = atlas.w, atlasH = atlas.h;
    std::free(atlas.pixels);
    // pack A3's interface images (a missing one leaves its slot empty: the screens draw their plain shapes instead)
    static const char* kUi[4] = {"ui_logo", "ui_icons", "ui_stamps", "ui_paper_tile"};
    for (int k = 0; k < 4; ++k) {
        char n[48];
        std::snprintf(n, sizeof n, "tex/%s", kUi[k]);
        Image8 im;
        TexEntry te;
        uiImgW_[k] = uiImgH_[k] = 0;
        if (readTex(pack_.find(n), te) && decodePng(te.png, te.pngSize, im, kUi[k]) && renderer_.setUiImage(k, im, k == 3))
            uiImgW_[k] = im.w, uiImgH_[k] = im.h;
        std::free(im.pixels);
    }
    const int budget = tier_ == 0 ? 1024 : (tier_ == 1 ? 2048 : 4096);
    if (!fx_.init(sprites_, spriteCount_, atlasW, atlasH, budget, fxLook_)) return false;
    if (!loadStage()) return false;
    graphicsReady_ = true;
    if (mode_ == Mode::Concept) {
        setupConcept();
    } else if (screen_ == Screen::Title && !worldActive_) {
        // a run straight into a contract: a benchmark, or a capture of play from the command line
        const bool bench = !std::strncmp(args_.scenario, "bench_", 6);
        if (bench || (args_.frames > 0 && !args_.picture[0] && !args_.coop[0]))
            startContract(args_.contract[0] ? maxv(0, contractIndex(g_content, args_.contract)) : 0);
        else resetView();
    } else {
        resetView();
    }
    return true;
}

void Game::destroyGraphics() {
    renderer_.destroy();
    graphicsReady_ = false;
}

void Game::resize(const GameEnv& env) {
    env_ = env;
    layout_ = {env.frameW, env.frameH, uiDp(env), env.safe};
}

// ---------------------------------------------------------------------------------------------------------------- the flow

void Game::startWorld(const sim::WorldConfig& cfg, int localSeat, bool client) {
    // co-op: the host's world (it ticks with the clients' inputs) or a client's (the host's snapshots write it)
    contract_ = cfg.contract;
    players_ = cfg.players;
    g_world.init(cfg);
    worldActive_ = true;
    run_ = Run::Contract;
    readLook(g_content.contracts[contract_].world - 1);
    setStage(contract_);
    applyLight(contract_);
    coopClient_ = client;
    hostLeft_ = false;
    localSeat_ = localSeat;
    playedRank_ = cfg.rank;
    for (int s = 0; s < 4; ++s) {
        botSeat_[s] = s == localSeat_ && args_.bot[0];
        bots_[s].init(s, sim::BotPolicy::Careful, cfg.seed + u64(s));
    }
    tickAcc_ = 0;
    hitStop_ = 0;
    resultsAt_ = -1;
    screen_ = Screen::Fight;
    resetView();
    viewEvents();  // init's own events (Drop: the pod's fall): the first tick clears them before the view saw them
}

void Game::startContract(int contract, Run run) {
    contract_ = clampv(contract, 0, g_content.contractCount - 1);
    run_ = run;
    const bool bench = probeTier_ >= 0 || !std::strncmp(args_.scenario, "bench_", 6);
    players_ = bench ? 4 : 1;
    coopClient_ = false;
    hostLeft_ = false;
    sim::WorldConfig cfg;
    cfg.content = &g_content;
    cfg.contract = contract_;
    cfg.players = players_;
    cfg.seed = args_.seed >= 0 ? u64(args_.seed) : u64(SDL_GetTicksNS() & 0xFFFFFFFF);
    if (run == Run::Daily) cfg.seed = dailySeed(todayUtc());  // the same fight on every device that day
    cfg.tier = tier_;
    cfg.endless = bench || run == Run::Overtime;
    cfg.overtime = run == Run::Overtime;
    if (run != Run::Contract) playedRank_ = 0;  // both modes are played at Standard
    readLook(g_content.contracts[contract_].world - 1);
    setStage(contract_);
    applyLight(contract_);
    // the kit (the save): hero, the two guns at their level and rarity, gadget, suit
    if (!bench) {
        for (int h = 0; h < g_content.heroCount; ++h)
            if (!std::strcmp(g_content.heroes[h].id, save_.hero)) cfg.hero[0] = h;
        static const char* rk[5] = {"issue", "shop", "custom", "prototype", "illegal"};
        const char* ids[2] = {save_.primary, save_.heavy};
        for (int k = 0; k < 2; ++k) {
            const int w = weaponIndex(g_content, ids[k]);
            if (w < 0) continue;
            (k == 0 ? cfg.primary[0] : cfg.heavy[0]) = w;
            const int slot = saveWeapon(save_, ids[k], true);
            const float m = std::pow(tun("economy.damagePerLevel"), float(save_.weaponLevel[slot] - 1)) *
                            tunf(1, "economy.rarityDamage.%s", rk[save_.weaponRarity[slot]]);
            cfg.weaponDamageQ8[0][k] = i32(std::lround(m * 256));
        }
        cfg.aimHelp[0] = save_.aimHelp;
    }
    for (int s = 1; s < 4; ++s) cfg.hero[s] = s % g_content.heroCount;
    if (bench)
        for (int s = 0; s < 4; ++s) cfg.hero[s] = s % g_content.heroCount;
    g_world.init(cfg);
    worldActive_ = true;
    localSeat_ = 0;
    // --bot plays the local seat too (pictures, the flow test, benchmarks)
    const sim::BotPolicy pol = !std::strcmp(args_.bot, "novice") ? sim::BotPolicy::Novice
                                                                 : (!std::strcmp(args_.bot, "reckless") ? sim::BotPolicy::Reckless : sim::BotPolicy::Careful);
    for (int s = 0; s < 4; ++s) {
        botSeat_[s] = s != localSeat_ || bench || args_.bot[0] || args_.flowTest;
        bots_[s].init(s, pol, cfg.seed + u64(s));
    }
    tickAcc_ = 0;
    hitStop_ = 0;
    resultsAt_ = -1;
    screen_ = Screen::Fight;
    resetView();
    viewEvents();  // init's own events (Drop: the pod's fall): the first tick clears them before the view saw them
}

void Game::toScreen(Screen s) {
    const bool fightBehind = s == Screen::Pause || s == Screen::PayStub || s == Screen::Requisition || s == Screen::Fight ||
                             (s == Screen::Settings && settingsFrom_ == Screen::Pause);
    if (!fightBehind && worldActive_) {
        worldActive_ = false;
        for (auto& h : streamHandle_) mixer_.stop(h[0]), mixer_.stop(h[1]), h[0] = h[1] = 0;
        resetView();
    }
    move_.on = aim_.on = false;
    screen_ = s;
    screenTime_ = 0;
}

sim::Input Game::localInput() {
    sim::Input in;
    const sim::Player& me = g_world.player(localSeat_);
    const float radius = layout_.px(stickRadiusDp_ * float(save_.stickPct) / 100.0f);
    V2 mv;
    if (move_.on) {
        const V2 d = move_.knob - move_.base;
        mv = {d.x / radius, -d.y / radius};  // screen y runs down, the world's y away from the camera
    } else {
        mv = {float(keys_[3]) - float(keys_[2]), float(keys_[0]) - float(keys_[1])};
    }
    float len = std::sqrt(mv.x * mv.x + mv.y * mv.y);
    if (len < deadZone_) mv = {}, len = 0;
    if (len > 1.0f) mv = mv * (1.0f / len);
    in.moveX = i16(std::lround(mv.x * 1024));
    in.moveY = i16(std::lround(mv.y * 1024));
    if (aim_.on) {
        // a finger on the aim stick fires, whatever the knob's travel (the owner, 2026-11-27: "if the right thumbstick is
        // being touched, then it should be shooting period"); the knob aims once it is off the middle, else the aim holds
        const V2 d = aim_.knob - aim_.base;
        const float l = std::sqrt(d.x * d.x + d.y * d.y);
        in.aim = l > radius * deadZone_ ? sim::atan2A(i32(std::lround(-d.y * 64)), i32(std::lround(d.x * 64))) : me.aim;
        in.buttons |= sim::kAiming | sim::kFire;
    } else if (mouseAim_) {
        // the pointer aims from the hero's place on the screen; the left button fires
        V2 hs;
        if (worldToScreen(simPos(me.x, me.y, 1.0f), hs)) {
            in.aim = sim::atan2A(i32(std::lround((hs.y - mouse_.y) * 16)), i32(std::lround((mouse_.x - hs.x) * 16)));
            in.buttons |= sim::kAiming;
        }
        if (mouseFire_) in.buttons |= sim::kFire;
    }
    // AUTO-FIRE (a setting): with the right stick idle, the hero fires at the nearest enemy in range
    if (save_.autoFire && !(in.buttons & sim::kAiming)) {
        i64 best = i64(g_content.t.autoFireRange) * g_content.t.autoFireRange;
        int target = -1;
        for (int i = 0; i < sim::kMaxEnemies; ++i) {
            const sim::Enemy& e = g_world.enemy(i);
            if (e.state == sim::EState::Dead || e.state == sim::EState::Arriving || e.curl > 0) continue;  // not a curled one
            const i64 d = sim::dist2(e.x, e.y, me.x, me.y);
            if (d < best) best = d, target = i;
        }
        if (target >= 0) {
            in.aim = sim::atan2A(g_world.enemy(target).y - me.y, g_world.enemy(target).x - me.x);
            in.buttons |= sim::kAiming | sim::kFire;
        }
    }
    in.buttons |= keyButtons_ | buttonsHeld_;
    return in;
}

void Game::tickWorld() {
    sim::Input inputs[4];
    const bool hosting = coop_.role() == CoopSession::Role::Host;
    for (int s = 0; s < players_; ++s) {
        if (hosting && s != localSeat_) continue;
        inputs[s] = botSeat_[s] ? bots_[s].think(g_world) : localInput();
    }
    if (hosting) coop_.hostInputs(inputs, players_);
    const double t0 = double(SDL_GetTicksNS()) * 1e-9;
    g_world.tick(inputs);
    tickSeconds_ = maxv(tickSeconds_, float(double(SDL_GetTicksNS()) * 1e-9 - t0));
    if (hosting) {
        coop_.hostAfterTick(g_world);
        coop_.hostSend(g_world);
    }
    viewEvents();
}

void Game::advance(double frameSeconds, bool fixedStep) {
    tickSeconds_ = 0;
    if (mode_ != Mode::Play || !graphicsReady_ || !worldActive_ || coopClient_) return;
    if (screen_ != Screen::Fight && !(players_ > 1 && (screen_ == Screen::Pause || screen_ == Screen::Settings))) return;
    // hit-stop pauses the rules alone (in co-op only the view: TECH_SPEC 5.8)
    if (hitStop_ > 0 && players_ == 1) {
        hitStop_ -= float(frameSeconds);
        return;
    }
    if (fixedStep) {
        tickWorld();
        alpha_ = 1;
        return;
    }
    const int cap = args_.flowTest ? 64 : 4;  // the flow test plays its contracts fast
    tickAcc_ += frameSeconds * (args_.flowTest ? 16.0 : 1.0);
    int n = 0;
    while (tickAcc_ >= 1.0 / 60.0 && n < cap) {
        tickWorld();
        tickAcc_ -= 1.0 / 60.0;
        ++n;
    }
    if (n == cap) tickAcc_ = 0;
    alpha_ = float(tickAcc_ * 60.0);
}

// ---------------------------------------------------------------------------------------------------------------- input

void Game::pointer(const PointerEvent& e) {
    if (e.id == -1 && platform::hasKeyboard() && screen_ == Screen::Fight && !ui_.hitsControl(e.x, e.y) && e.type != PtrType::Move) {
        // a computer: the mouse aims and its button fires
        mouseAim_ = true;
        mouseFire_ = e.type == PtrType::Down;
        mouse_ = {e.x, e.y};
        return;
    }
    if (e.type == PtrType::Down && ui_.pointerDown(e.id, e.x, e.y)) return;
    if (e.type == PtrType::Move) ui_.pointerMove(e.id, e.x, e.y);
    if (e.type == PtrType::Up && ui_.pointerUp(e.id, e.x, e.y)) return;
    if (screen_ != Screen::Fight) return;
    const float w = float(env_.frameW);
    if (e.type == PtrType::Down) {
        // a finger in a side of the screen takes that side's stick (mirrored when left-handed); the stick stays put
        // (stickBase: fixed sticks, the owner 2026-11-27), the knob goes where the finger is
        Stick* left = save_.leftHanded ? &aim_ : &move_;
        Stick* right = save_.leftHanded ? &move_ : &aim_;
        Stick* s = e.x < w * 0.45f ? left : (e.x > w * 0.55f ? right : nullptr);
        if (s && !s->on) {
            s->on = true;
            s->id = e.id;
            s->base = stickBase(s);
            s->knob = {e.x, e.y};
            mouseAim_ = false;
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
    }
}

void Game::mouseMove(float x, float y) {
    mouse_ = {x, y};
    ui_.hover(x, y);
    if (screen_ == Screen::Fight && platform::hasKeyboard() && !aim_.on) mouseAim_ = true;
}

void Game::key(Key k, bool down) {
    lastKeyTime_ = time_;
    auto bit = [&](u8 b) { keyButtons_ = down ? u8(keyButtons_ | b) : u8(keyButtons_ & ~b); };
    switch (k) {
        case Key::MoveUp: keys_[0] = down; break;
        case Key::MoveDown: keys_[1] = down; break;
        case Key::MoveLeft: keys_[2] = down; break;
        case Key::MoveRight: keys_[3] = down; break;
        case Key::Dash: bit(sim::kDash); break;
        case Key::Gadget: bit(sim::kGadget); break;
        case Key::Swap: bit(sim::kSwap); break;
        case Key::Overtime: bit(sim::kOvertime); break;
        case Key::Debug:
            if (down) debugReadout_ = !debugReadout_;
            break;
        case Key::Back:
            if (down) goBack();
            break;
        case Key::Pause:
            if (down && screen_ == Screen::Fight) toScreen(Screen::Pause);
            break;
        default: break;
    }
}

// ---------------------------------------------------------------------------------------------------------------- frames

void Game::update(float dt, float alpha) {
    (void)alpha;
    if (!graphicsReady_) return;
    if (leaving_.exchange(false) && worldActive_ && (screen_ == Screen::Fight || screen_ == Screen::Pause)) {
        if (screen_ == Screen::Fight) toScreen(Screen::Pause);
        SQ_TAG("SQLIFE", "resumed on PAUSE");
    }
    if (probeTier_ >= 0 && !worldActive_) startContract(0);  // the probe's scene: four bots on 1.1
    time_ += dt;
    ++frame_;
    if (mode_ == Mode::Concept) {
        V3 eye, target;
        M4 view, proj;
        camera(eye, target, view, proj);
        fx_.update(dt, target);
        scriptConcept(dt);
        scene_.update(dt);
        fx_.weather(tier_ == 0 ? 60 : 160, V3{0.85f, 1.0f, 0.6f});  // PLACEHOLDER: the spores' colour (look.json has none)
        fx_.build(fixedLights_, fixedLightCount_);
        return;
    }
    if (coopClient_) alpha_ = clampv(float(coop_.snapshotAge(double(net::wireNowUs()) * 1e-6) / 0.05), 0.0f, 1.0f);
    viewFrame(dt, alpha_);
    music(dt);
    screenTime_ += dt;
    if (args_.flowTest) flowStep(dt);
    coopFrame(dt);
    if (screen_ == Screen::Fight && worldActive_ && (g_world.phase() == sim::Phase::Done || g_world.phase() == sim::Phase::Failed)) {
        if (resultsAt_ < 0) resultsAt_ = time_ + 2.5f;
        if (time_ >= resultsAt_) {
            finishContract();
            for (auto& h : streamHandle_) mixer_.stop(h[0]), mixer_.stop(h[1]), h[0] = h[1] = 0;
            screen_ = Screen::PayStub;
        }
    }
}

void Game::frameShown(float intervalSeconds) {
    frameMs_ = mixf(frameMs_, intervalSeconds * 1000.0f, 0.1f);
    if (probeTier_ < 0 || !worldActive_) return;
    // a second a tier after a quarter second to settle; kept when under 2% of its frames are late
    ++probeFrames_;
    if (probeFrames_ > 15 && lateFrame(intervalSeconds, env_.refreshHz)) ++probeLate_;
    if (probeFrames_ < 15 + int(env_.refreshHz)) return;
    const int counted = probeFrames_ - 15;
    SQ_TAG("SQLIFE", "tier probe: tier %d, %d of %d frames late", probeTier_, probeLate_, counted);
    if (probeLate_ * 50 < counted || probeTier_ == 0) {
        save_.tier = probeTier_;
        probeTier_ = -1;
        persist();
        toScreen(save_.noticeSeen ? Screen::Title : Screen::Notice);  // (stops the scene and its loops)
        applySettings();
    } else {
        tier_ = --probeTier_;
        rebuild_ = true;
    }
    probeFrames_ = probeLate_ = 0;
}

void Game::setTier(int tier) {
    // the setting: the renderer's sizes change, so every GL object is rebuilt between frames; the director's cap follows at
    // the next contract
    if (tier == tier_) return;
    tier_ = save_.tier = clampv(tier, 0, 2);
    mixer_.setVoiceLimit(tier_ == 0 ? 24 : 32);
    rebuild_ = true;
}

void Game::drawProbeCard() {
    // behind the probe's scene: the loading card (the page's own words)
    const Layout& L = layout_;
    uiBatch_.rect(float(L.w) * 0.5f, float(L.h) * 0.5f, float(L.w), float(L.h), 0, rgba(kInk, 255));
    TextStyle st;
    st.cap = L.px(40);
    st.top = st.bottom = hexLinear(kAccent);
    renderer_.font().draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.5f, st, "SQUADRANT", TextAlign::Center);
    ui_.text("Loading...", float(L.w) * 0.5f, float(L.h) * 0.5f + L.px(40), 14, kWhite);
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
    // the props' see-through (mesh.frag SQ_SEE_THROUGH): the local hero's chest in the three spare w's, z -100 for none
    V3 focus{0, 0, -100};
    if (worldActive_ && mode_ == Mode::Play) {
        const sim::Player& me = g_world.player(localSeat_);
        if (me.state == sim::PState::Standing || me.state == sim::PState::Down) focus = simPos(me.x, me.y, 1.2f);
    }
    d.fu.camPos = V4(eye, focus.x);
    d.fu.camRight = V4(r, focus.y);
    d.fu.camUp = V4(u, focus.z);
    d.fu.time = V4(std::fmod(time_, 1000.0f), 1, 0, 0);
    d.fu.hdr = V4(1, float(tier_), args_.reduceFlashing ? 1.0f : 0.0f, wetnessAdd_);
    // world 9's heart: a double beat on the fight's clock (the sphincters shut on its first), half as deep with REDUCE FLASHING
    float beat = 1.0f;
    if (pulseSeconds_ > 0.05f) {
        const float secs = screen_ == Screen::Fight ? float(g_world.contractTicks()) / sim::kTicksPerSecond : time_;
        const float t = std::fmod(secs / pulseSeconds_, 1.0f);
        const float lub = std::exp(-(t * 14.0f) * (t * 14.0f)) + std::exp(-((1.0f - t) * 14.0f) * ((1.0f - t) * 14.0f)) +
                          0.6f * std::exp(-((t - 0.22f) * 14.0f) * ((t - 0.22f) * 14.0f));
        beat = 1.0f + pulseDepth_ * (args_.reduceFlashing ? 0.5f : 1.0f) * (lub - 0.25f);
    }
    d.fu.sunDir = V4(sunTo_, sunStrength_ * beat);
    d.fu.sunColor = V4(sunColor_, 0);
    d.fu.ambient = V4(ambient_ * beat, rim_);
    d.fu.fog = V4(fogColor_, fogDensity_ * (1.0f + 1.5f * storm_ + 5.0f * cloud_));  // a storm: x2.5 (the planner's); a cloud: PLACEHOLDER
    d.fu.gobo = V4(goboDrift_.x * time_, goboDrift_.y * time_, 1.0f / goboTile_, goboStrength_);
    d.fu.arena = V4(-arena_.sizeX * 0.5f, -arena_.sizeY * 0.5f, 1.0f / arena_.sizeX, 1.0f / arena_.sizeY);
    d.clear = fogColor_ * 0.3f;
    d.ground = true;
    d.groundRect = V4(-70, -50, 70, 70);
    scene_.setViewDistance(distance_);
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
    d.comp.vignette = grade_.vignette + 0.15f * storm_ + 0.5f * cloud_;
    d.comp.bloomLevels = tier_ == 0 ? 4 : (tier_ == 1 ? 5 : 6);
    d.comp.fxaa = tier_ > 0;
    if (tier_ == 0) d.comp.grain = 0, d.comp.aberrationPx = 0;
    std::memcpy(d.comp.shock, shock_, sizeof shock_);
    d.frameIndex = frame_;
    hudLines_.clear();
    hudGlows_.clear();
    uiBatch_.clear();
    if (!args_.noHud && mode_ == Mode::Play) {
        ui_.begin(&uiBatch_, layout_);
        switch (screen_) {
            case Screen::Notice: drawNotice(); break;
            case Screen::Title: drawTitle(); break;
            case Screen::Board: drawBoard(); break;
            case Screen::Briefing: drawBriefing(); break;
            case Screen::Locker: drawLocker(); break;
            case Screen::Crew: drawCrew(); break;
            case Screen::Settings: drawSettings(); break;
            case Screen::Coop: drawCoop(); break;
            case Screen::Lobby: drawLobby(); break;
            case Screen::Fight: probeTier_ >= 0 ? drawProbeCard() : drawHud(); break;
            case Screen::Pause: drawPause(); break;
            case Screen::PayStub: drawPayStub(); break;
            case Screen::Requisition: drawRequisition(); break;
        }
        ui_.end();
        if (args_.lint) {
            lintRan_ = true;
            lintProblems_ = maxv(lintProblems_, ui_.lint(layout_));
        }
    }
    d.hudLines = &hudLines_;
    d.hudGlows = &hudGlows_;
    d.ui = &uiBatch_;  // panels under the HUD's stroke text, which adds light over them
    renderer_.draw(d, fbo, w, h);
}

}  // namespace sq
