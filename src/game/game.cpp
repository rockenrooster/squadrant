#include "game/game.h"

#include <SDL3/SDL.h>

#include <cmath>
#include <cstdio>
#include <cstring>
#include <initializer_list>

#include "build_stamp.h"
#include "core/log.h"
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

// The P0 arena's cast: who stands where (metres), facing where, in which seat (-1: fauna).
struct Placed {
    const char* mesh;
    const char* weapon;
    float x, y, yaw;
    int seat;
};
constexpr Placed kCast[] = {
    {"hero", "wpn_accountant", -3.2f, 2.6f, 0.6f, 1},  {"hero", "wpn_leafblower", 3.4f, 2.2f, 2.4f, 2},
    {"hero", "wpn_finalnotice", -1.2f, -3.4f, -1.2f, 3}, {"skitter", nullptr, 6.5f, 5.2f, 3.6f, -1},
    {"skitter", nullptr, 7.6f, 3.6f, 3.3f, -1},          {"skitter", nullptr, 5.2f, 6.8f, 3.9f, -1},
    {"spitter", nullptr, 9.8f, 6.4f, 3.7f, -1},          {"burster", nullptr, -7.0f, 5.6f, -0.6f, -1},
    {"hopper", nullptr, -8.4f, -2.4f, 0.2f, -1},         {"maul", nullptr, 10.5f, -1.5f, 2.9f, -1},
};

}  // namespace

V2 Game::Stick::value() const {
    if (!on) return {};
    V2 d = knob - base;
    return d;
}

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
    if (!font_.data) {
        SQ_ERR("content: no font");
        return false;
    }
    meshCount_ = 0;
    for (int i = 0; i < pack_.count() && meshCount_ < kMaxMeshes; ++i) {
        const char* n = pack_.name(i);
        if (std::strncmp(n, "mesh/", 5) != 0) continue;
        const PackEntry e = pack_.find(n);
        if (!parseMesh(e.data, e.size, mesh_[meshCount_], n)) return false;
        std::snprintf(meshName_[meshCount_], sizeof meshName_[0], "%s", n + 5);
        ++meshCount_;
    }
    SQ_LOG("content: %s, %d entries, hash %016llx, %d tuning values, %d meshes", path, pack_.count(),
           (unsigned long long)pack_.contentHash(), tuningCount(), meshCount_);
    return true;
}

int Game::meshIndex(const char* name) const {
    for (int i = 0; i < meshCount_; ++i)
        if (!std::strcmp(meshName_[i], name)) return i;
    return -1;
}

bool Game::init(const Args& args, const GameEnv& env) {
    args_ = args;
    env_ = env;
    layout_ = {env.frameW, env.frameH, env.dpScale, env.safe};
    if (!loadPack()) return false;
    // The look (design/look.json) and the hero (design/tuning.json), read once.
    pitch_ = tun("look.camera.pitchDegrees") * kPi / 180.0f;
    fovX_ = tun("look.camera.fovHorizontalDegrees") * kPi / 180.0f;
    distance_ = tun("look.camera.distance");
    lookAhead_ = tun("look.camera.lookAheadMetres");
    targetZ_ = tun("look.camera.targetHeight");
    sunTo_ = normalize(V3{tun("look.sun.travelsToward.0"), tun("look.sun.travelsToward.1"), tun("look.sun.travelsToward.2")}) * -1.0f;
    sunColor_ = tunColor("look.worlds.0.sun.color");
    sunStrength_ = tun("look.worlds.0.sun.strength");
    ambient_ = tunColor("look.worlds.0.ambient.color") * tun("look.worlds.0.ambient.strength");
    fogColor_ = tunColor("look.worlds.0.fog.color");
    fogDensity_ = tun("look.worlds.0.fog.density");
    exposure_ = tun("look.worlds.0.exposure");
    faction_ = tunColor("look.worlds.0.fauna.glow");
    for (int s = 0; s < 4; ++s) {
        char n[48];
        std::snprintf(n, sizeof n, "look.seats.%d.color", s);
        seat_[s] = tunColor(n);
    }
    runSpeed_ = tun("hero.runSpeed");
    accelSeconds_ = tun("hero.accelSeconds");
    mixer_.init(48000);
    return true;
}

void Game::setAudio(bool open, float latencySeconds) {
    SQ_LOG("audio: %s, %.0f ms ahead of the speaker", open ? "open" : "none", double(latencySeconds) * 1000.0);
}

bool Game::initGraphics() {
    if (!renderer_.init(env_.frameW, env_.frameH, reinterpret_cast<const char*>(font_.data), font_.size)) return false;
    for (int i = 0; i < meshCount_; ++i) {
        meshGpu_[i] = renderer_.addMesh(mesh_[i]);
        if (meshGpu_[i] < 0) return false;
    }
    graphicsReady_ = true;
    return true;
}

void Game::destroyGraphics() {
    renderer_.destroy();
    graphicsReady_ = false;
}

void Game::resize(const GameEnv& env) {
    env_ = env;
    layout_ = {env.frameW, env.frameH, env.dpScale, env.safe};
}

void Game::pointer(const PointerEvent& e) {
    // TECH_SPEC 4: a stick is born where a finger lands in its side of the screen; the knob follows the finger and drags the
    // base when pulled past the rim.
    const float w = float(env_.frameW);
    const float radius = layout_.px(tun("hero.stickRadiusDp"));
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
    (void)fixedStep;  // P0 has no rules to tick (P2: the 60 Hz simulation)
}

void Game::update(float dt, float alpha) {
    (void)alpha;
    time_ += dt;
    ++frame_;
    // The move: the stick (its travel over the radius) or the keys, at the run speed, reached in accelSeconds.
    const float radius = layout_.px(tun("hero.stickRadiusDp"));
    const float dead = tun("hero.stickDeadZone");
    V2 in;
    if (move_.on) {
        const V2 d = move_.value();
        in = {d.x / radius, -d.y / radius};  // screen y runs down, the world's y away from the camera
    } else {
        in = {float(keys_[3]) - float(keys_[2]), float(keys_[0]) - float(keys_[1])};
    }
    float len = std::sqrt(in.x * in.x + in.y * in.y);
    if (len < dead) in = {}, len = 0;
    if (len > 1.0f) in = in * (1.0f / len), len = 1.0f;
    const V2 want = in * runSpeed_;
    const float k = clampv(dt / maxv(accelSeconds_, 1e-3f), 0.0f, 1.0f);
    heroVel_ = heroVel_ + (want - heroVel_) * k;
    heroPos_ = heroPos_ + heroVel_ * dt;
    heroPos_.x = clampv(heroPos_.x, -19.0f, 19.0f);
    heroPos_.y = clampv(heroPos_.y, -19.0f, 19.0f);
    // The aim: the right stick's direction (past the dead zone), else the way the hero runs.
    if (aim_.on) {
        const V2 d = aim_.value();
        if (std::sqrt(d.x * d.x + d.y * d.y) > radius * dead) heroYaw_ = std::atan2(-d.y, d.x);
    } else if (len > 0.2f) {
        heroYaw_ = std::atan2(in.y, in.x);
    }
}

void Game::frameShown(float intervalSeconds) { frameMs_ = mixf(frameMs_, intervalSeconds * 1000.0f, 0.1f); }

void Game::buildFrame(FrameDraw& d) {
    const float aspect = float(env_.frameW) / float(maxv(1, env_.frameH));
    const float fovY = 2.0f * std::atan(std::tan(fovX_ * 0.5f) / aspect);
    const V3 target{heroPos_.x + std::cos(heroYaw_) * lookAhead_, heroPos_.y + std::sin(heroYaw_) * lookAhead_, targetZ_};
    const V3 eye = target + V3{0, -std::cos(pitch_) * distance_, std::sin(pitch_) * distance_};
    const M4 vp = perspective(fovY, aspect, 1.0f, 120.0f) * lookAt(eye, target, {0, 0, 1});
    std::memcpy(d.fu.viewProj, vp.m, sizeof vp.m);
    d.fu.camPos = V4(eye, 0);
    d.fu.time = V4(std::fmod(time_, 1000.0f), 1, 0, 0);
    d.fu.hdr = V4(1, 2, args_.reduceFlashing ? 1.0f : 0.0f, 0);
    d.fu.sunDir = V4(sunTo_, sunStrength_);
    d.fu.sunColor = V4(sunColor_, 0);
    d.fu.ambient = V4(ambient_, 0);
    d.fu.fog = V4(fogColor_, fogDensity_);
    d.clear = fogColor_ * 0.3f;
    d.ground = true;
    d.groundRect = V4(-20, -20, 20, 20);
    d.groundBase = V3(0.16f, 0.15f, 0.14f);
    d.faction = faction_;

    // The cast: the player's hero (seat 1), three more, the Skitterkind; weapons at each hero's grip.
    drawCount_ = 0;
    auto put = [&](const char* mesh, V2 p, float yaw, int seat) -> M4 {
        const int mi = meshIndex(mesh);
        const M4 model = translation({p.x, p.y, 0}) * rotationZ(yaw);
        if (mi >= 0 && drawCount_ < kMaxDraws) {
            MeshDraw& md = draws_[drawCount_++];
            md.mesh = meshGpu_[mi];
            md.model = model;
            md.seat = seat >= 0 ? seat_[seat] : V3{1, 1, 1};
            md.lod = 0;
        }
        return model;
    };
    auto weapon = [&](const char* hero, const M4& model, const char* wpn, int seat) {
        const int hi = meshIndex(hero), wi = meshIndex(wpn);
        if (hi < 0 || wi < 0 || drawCount_ >= kMaxDraws) return;
        const int g = mesh_[hi].findAttach("grip");
        if (g < 0) return;
        SqmAttach a;
        std::memcpy(&a, reinterpret_cast<const u8*>(mesh_[hi].attach) + 44 * g, sizeof a);
        MeshDraw& md = draws_[drawCount_++];
        md.mesh = meshGpu_[wi];
        md.model = model * translation({a.pos[0], a.pos[1], a.pos[2]});
        md.seat = seat_[seat];
    };
    const M4 me = put("hero", heroPos_, heroYaw_, 0);
    weapon("hero", me, "wpn_timecard", 0);
    for (const Placed& c : kCast) {
        const M4 m = put(c.mesh, {c.x, c.y}, c.yaw, c.seat);
        if (c.weapon) weapon(c.mesh, m, c.weapon, c.seat);
    }
    d.meshes = draws_;
    d.meshCount = drawCount_;
    d.comp.exposure = exposure_ * 2.0f;  // PLACEHOLDER: P1 grades to look.json (ART_DIRECTION 3)
    d.comp.bloomStrength = 0.5f;
    d.comp.vignette = 0.26f;
    d.comp.grain = 1.0f;
    d.comp.bloomLevels = 5;
    d.comp.fxaa = true;
    d.frameIndex = frame_;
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
    TextStyle small;
    small.cap = L.px(11);
    small.top = small.bottom = hexLinear(kPaper);
    char line[96];
    std::snprintf(line, sizeof line, "P0  %s  %.1f MS  %d DRAWS", SQ_VERSION, double(frameMs_), renderer_.lastDrawCalls());
    if (debugReadout_) renderer_.font().draw(hudLines_, x0, y0 + title.cap + L.px(20), small, line);
    // The sticks, where the thumbs are.
    const float radius = L.px(tun("hero.stickRadiusDp"));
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
    buildFrame(d);
    if (!args_.noHud) {
        drawHud();
        d.hudLines = &hudLines_;
        d.hudGlows = &hudGlows_;
        d.uiTop = &ui_;
    }
    renderer_.draw(d, fbo, w, h);
}

}  // namespace sq
