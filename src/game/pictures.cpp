// The picture `concept` (TECH_SPEC 10.1; ART_DIRECTION 3): the moment of docs/concept/look_B_clean.png placed by a script,
// its heroes, crowd, Maul, rocket, chain, flame and flora from docs/concept/look_scene.py. No rules run.
#include <cmath>
#include <cstring>
#include <initializer_list>

#include "core/tuning.h"
#include "game/game.h"

namespace sq {

namespace {
float deg(float d) { return d * kPi / 180.0f; }
float angleTo(V3 from, V3 to) { return std::atan2(to.y - from.y, to.x - from.x); }
struct HeroSpot {
    float x, y, yawDeg;
    const char* weapon;
};
constexpr HeroSpot kHeroes[4] = {{-2.7f, 0.7f, 13.0f, "wpn_accountant"}, {0.3f, 3.0f, 58.0f, "wpn_jumper"}, {1.3f, -1.9f, -10.0f, "wpn_leafblower"},
                                 {-4.6f, -2.0f, 28.0f, "wpn_finalnotice"}};
const V3 kBrute{7.7f, 4.5f, 0};
}  // namespace

void Game::conceptFlora() {
    auto prop = [this](const char* mesh, float x, float y, float yaw, float scale) { addProp(mesh, x, y, yaw, scale); };
    // The target picture's flora (its smaller clearing, its counts, its near edge of big leaves and trunk bases) from the
    // arena's prop meshes; the arena's own layout is for play.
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
    prop("crate", -5.6f, 2.9f, 0.5f, 1.0f);
}

void Game::setupConcept() {
    scene_.reset();
    fx_.clear();
    renderer_.clearBattlefield();
    for (int s = 0; s < 4; ++s) {
        const HeroSpot& h = kHeroes[s];
        Actor* a = scene_.add("hero", {h.x, h.y, 0}, deg(h.yawDeg));
        if (!a) continue;
        a->seat = s;
        a->weapon = scene_.meshIndex(h.weapon);
        a->stride = kStrideRun;
    }
    // look_scene.py's crowd: 46 Skitters in a sector to the right, six more behind, five Spitters, the Maul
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
    for (const V3& p : {V3{-8.2f, -3.4f, 0}, V3{-9.3f, -1.9f, 0}, V3{-7.4f, -5.0f, 0}, V3{-10.4f, -4.0f, 0}, V3{-6.6f, 5.6f, 0}, V3{-8.0f, 6.6f, 0}})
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
    for (int k = 0; k < 16; ++k) {
        const float a = deg(rng_.range(-50, 120)), r = rng_.range(2.2f, 5.5f);
        fx_.stampGoo({std::cos(a) * r, 0.5f + std::sin(a) * r * 0.75f, 0}, rng_.range(0.7f, 1.6f), faction_ * 0.35f);
    }
    fx_.stampScorch({1.3f + 3.6f * std::cos(deg(-10)), -1.9f + 3.6f * std::sin(deg(-10)), 0}, 5.2f);
    fx_.stampScorch({arena_.podX + 0.6f, arena_.podY - 0.4f, 0}, 4.8f);
    // the explosion on the Maul is young (0.15 s) when the picture is taken
    boomCd_ = std::fmod(float(maxv(args_.frames, 1)) / 60.0f - 0.15f, 1.0f);
    boltCd_ = 0;
}

void Game::conceptFire(Actor& a, float dt) {
    if (a.weapon < 0) return;
    const SceneMesh& w = scene_.meshAt(a.weapon);
    V3 mp, md;
    if (!scene_.muzzle(a, mp, md)) return;
    const V3 tint = seat_[a.seat < 0 ? 0 : a.seat];
    if (!std::strcmp(w.name, "wpn_leafblower")) {
        fx_.fireStream(mp, md, 5.6f, dt);
        return;
    }
    if (std::strcmp(w.name, "wpn_accountant")) return;
    a.spin += dt * 30.0f;
    a.fireCd -= dt;
    if (a.fireCd > 0) return;
    a.fireCd += 1.0f / 30.0f;
    fx_.muzzle(mp, md, 1.15f, tint, true);
    const V3 dir = normalize(md + V3{rng_.range(-0.05f, 0.05f), rng_.range(-0.05f, 0.05f), rng_.range(-0.02f, 0.0f)});
    fx_.tracer(mp + dir * 0.6f, mp + dir * 22.0f, lerp(V3{1, 0.72f, 0.3f}, tint, 0.3f), 70.0f);
    V3 ep, ed;
    if (scene_.ejectPort(a, ep, ed) && rng_.f01() < 0.6f) fx_.casing(ep, ed);
}

void Game::scriptConcept(float dt) {
    for (int i = 0; i < scene_.count(); ++i) {
        Actor& a = scene_.actor(i);
        if (a.seat >= 0 && a.alive) conceptFire(a, dt);
    }
    boltCd_ -= dt;
    if (boltCd_ <= 0) {  // the chain of look_scene.py, redrawn 30 times a second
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
    static const V3 from[3] = {{6.2f, 7.6f, 1.9f}, {10.6f, 1.6f, 1.9f}, {-2.2f, 7.4f, 1.9f}};
    static const V3 to[3] = {{0.3f, 3.0f, 1.9f}, {1.3f, -1.9f, 1.9f}, {0.3f, 3.0f, 1.9f}};
    for (int k = 0; k < 3; ++k) fx_.decal("glow", 0, lerp(from[k], to[k], 0.42f), 0.6f, 0, faction_ * 8.0f, 1.0f, true);
    fx_.standing("pillar", {-5.6f, 2.9f, 0.6f}, 0.7f, 10.4f, V3{0.6f, 0.2f, 1.0f} * 0.5f, 1.0f);
    for (int i = 0; i < scene_.count(); ++i) {
        const Actor& a = scene_.actor(i);
        if (a.seat >= 0 && a.alive) fx_.decal("seat_ring", a.seat, a.pos + V3{0, 0, 0.04f}, 2.4f, 0, seat_[a.seat] * 1.6f, 1.0f, false);
    }
}

}  // namespace sq
