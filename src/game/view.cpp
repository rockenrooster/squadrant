// The view (TECH_SPEC 6; GAME_DESIGN 11): the simulation's state and events into actors and their clips, effects, lights,
// stamps, damage numbers, the camera, shake, haptics and sounds. It owns nothing the rules read.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

#include "core/log.h"
#include "core/tuning.h"
#include "game/game.h"
#include "platform/platform.h"

namespace sq {

extern sim::Content g_content;
extern sim::World g_world;

namespace {

using namespace sim;

constexpr int kTagHero = 0, kTagEnemy = 1, kTagPickup = 2;
int tagOf(int kind, int i) { return kind * 1024 + i; }

struct WeaponView {
    int mesh = -1;
    int shot = -1, start = -1, loop = -1, stop = -1, tail = -1, chain = -1, blast = -1;
    float flash = 1, tracerLen = 2, kick = 0, shake = 0, blastShake = 0, haptic = 0;
    bool casing = false, heavyLight = false;
};
struct EnemyView {
    int mesh = -1;
    int windup = -1, attack = -1, death = -1, step = -1, idle = -1;
    bool shell = false, metal = false;
    float goo = 1, shake = 0;
    V3 light{};  // an aura's own light (the Lantern): colour times strength, its range
    float lightRange = 0;
};
WeaponView g_wv[kMaxWeapons];
EnemyView g_evw[kMaxEnemyKinds];

// (from sHzCrusher on: the hazards' own, packs S4 to S13; from sSwap on: the feedback's own, pack S14)
enum SoundId {
    sHitFlesh, sHitShell, sHitArmour, sHitShield, sDeathSmall, sDeathMedium, sDeathLarge, sDeathCrowd, sExplSmall, sExplMedium,
    sExplLarge, sSweep, sQuad1, sQuad2, sQuad3, sQuad4, sScrap, sHeavyAmmo, sCrate, sPuGuns, sPuBody, sPuSquad, sHurt, sDown, sRevive,
    sDash, sShieldBreak, sShieldBack, sOvertimeReady, sPodFall, sPodSlam, sPodHatch, sTeleGround, sTeleCharge, sTeleRing, sCasing,
    sUiPress, sUiConfirm, sUiCash, sStep, sHitMetal, sHzCrusher, sHzVent, sHzCrash, sHzIceCrack, sHzIceBreak, sHzThunder, sHzSplash, sHzGlint, sHzShatter, sHzSparks, sHzLaserWarn,
    sHzLaserHit, sHzTurret, sHzTurretOurs, sHzTurretTheirs, sHzAir, sHzSeal, sHzTear, sHzGust, sHzThump, sHzEgg,
    sSwap, sGadgetReady, sDashReady, sHeavyEmpty, sGateOpen, sGatePass, sLampOn, sWaveClear, sBossArrive, sMarkArrive, sMarkDown, sPodWarn,
    sPickupDrop, sHealthPack, sHeroOut, sHeroExtract, sBubblePop, sInkSplat, sGunVent, sEliteArrive, sWeakOpen, sMultDown, sHeartbeat,
    sHitWall, sGadgetThrow, sGrenadeClink, sCount
};
const char* kSoundNames[sCount] = {"hit_flesh", "hit_shell", "hit_armour", "hit_shield", "death_small", "death_medium", "death_large",
                                   "death_crowd", "explosion_small", "explosion_medium", "explosion_large", "sweep_stab", "quadrant_1",
                                   "quadrant_2", "quadrant_3", "quadrant_4", "scrap_tick", "heavy_ammo", "crate_open", "powerup_guns",
                                   "powerup_body", "powerup_squad", "hero_hurt", "hero_down", "hero_revive", "hero_dash",
                                   "shield_break", "shield_return", "overtime_ready", "pod_fall", "pod_slam", "pod_hatch",
                                   "telegraph_ground", "telegraph_charge", "telegraph_ring", "casing_earth", "ui_press", "ui_confirm",
                                   "ui_cash", "step_earth", "hit_metal", "hz_crusher", "hz_vent", "hz_crash", "hz_ice_crack",
                                   "hz_ice_break", "hz_thunder", "hz_splash", "hz_glint", "hz_shatter", "hz_sparks", "hz_laser_warn",
                                   "hz_laser_hit", "hz_turret", "hz_turret_ours", "hz_turret_theirs", "hz_air", "hz_seal", "hz_tear",
                                   "hz_gust", "hz_thump", "hz_egg", "weapon_swap", "gadget_ready", "dash_ready", "heavy_empty",
                                   "gate_open", "gate_pass", "lamp_on", "wave_clear", "boss_arrive", "mark_arrive", "mark_down",
                                   "pod_warn", "pickup_drop", "health_pack", "hero_out", "hero_extract", "bubble_pop", "ink_splat",
                                   "gun_vent", "elite_arrive", "weak_open", "mult_down", "heartbeat", "hit_wall", "gadget_throw",
                                   "grenade_clink"};

float angleRad(u16 a) { return float(a) * (2.0f * kPi / 65536.0f); }
// The Sweep's rings (its white one and the seats') and the Nuke's, and hud.cpp's white overlay: GAME_DESIGN 14's flash
// audit allows at most three brightness swings of 10% in any second, with and without REDUCE FLASHING (scripts\flash-audit.ps1).
// Measured (docs/PROGRESS.md, P9): at 1.0 with a 25% overlay one Sweep lifted the frame's mean brightness by 0.31 (five
// swings in a second alone, seven with four players); at 0.2 with 4% (0.12 and none reduced) a solo fight swings at most
// twice a second, four bots three times. The rings are HDR (x6 additive gain), so they still read as bright light.
constexpr float kSweepRing = 0.2f, kSweepRingReduced = 0.12f;
V3 tele() { return {1.0f, 0.12f, 0.06f}; }

// The feedback's colours, one language (ART_DIRECTION 6; look.json ui health, shield, scrap; powerups.json's family pillars):
// health green, shield and the Bubble blue, scrap and the company's places gold, guns (heavy ammunition, DOUBLE TIME) orange
constexpr V3 kGreen{0.35f, 1.0f, 0.45f}, kBlue{0.47f, 0.82f, 1.0f}, kGold{1.0f, 0.8f, 0.25f}, kOrange{1.0f, 0.54f, 0.12f},
    kRed{1.0f, 0.2f, 0.15f}, kDaze{1.0f, 0.9f, 0.4f};
// an affix's mark by its bit (design/affixes.json order; PLACEHOLDER: a pip in a colour until pack A3's affix marks exist)
constexpr V3 kAffix[12] = {{0.8f, 0.85f, 0.9f}, {1.0f, 0.45f, 0.1f}, {0.4f, 1.0f, 1.0f},  {0.35f, 1.0f, 0.45f},
                           {0.85f, 1.0f, 0.4f}, {0.47f, 0.82f, 1.0f}, {0.6f, 0.5f, 1.0f}, {1.0f, 0.2f, 0.2f},
                           {0.75f, 0.05f, 0.2f}, {1.0f, 1.0f, 1.0f},  {1.0f, 0.5f, 0.75f}, {1.0f, 0.8f, 0.25f}};
V3 g_puColor[kMaxPowerups];  // each power-up's pillar (powerups.json), read once in resetView

V3 hexColor(const char* s, V3 fallback) {
    if (!s || s[0] != '#') return fallback;
    const u32 v = u32(std::strtoul(s + 1, nullptr, 16));
    return {float((v >> 16) & 255) / 255.0f, float((v >> 8) & 255) / 255.0f, float(v & 255) / 255.0f};
}

V3 pickupColor(PickKind k, int powerup, CrateKind crate) {
    switch (k) {
        case PickKind::Health: return kGreen;
        case PickKind::Ammo: return kOrange;
        case PickKind::Powerup: return powerup >= 0 && powerup < kMaxPowerups ? g_puColor[powerup] : V3{1, 1, 1};
        case PickKind::Crate:
            return crate == CrateKind::Health ? kGreen : crate == CrateKind::HeavyAmmo ? kOrange : crate == CrateKind::Scrap ? kGold : V3{1, 1, 1};
        default: return kGold;  // scrap, SALVAGE's crate
    }
}

void upperCopy(char* out, int n, const char* s) {
    int c = 0;
    for (; s && s[c] && c < n - 1; ++c) out[c] = char(s[c] >= 'a' && s[c] <= 'z' ? s[c] - 32 : s[c]);
    out[c] = 0;
}

float height(const Enemy& e) { return clampv(float(e.radius) / kOne * 1.7f, 0.7f, 5.0f); }  // about where its head is

}  // namespace

V3 Game::simPos(i32 x, i32 y, float z) const { return {float(x) / float(kOne), float(y) / float(kOne), z}; }

bool Game::worldToScreen(V3 p, V2& out) const {
    V3 eye, target;
    M4 view, proj;
    camera(eye, target, view, proj);
    const V4 c = mul(proj * view, V4(p, 1));
    if (c.w <= 0.01f) return false;
    out = {(c.x / c.w * 0.5f + 0.5f) * float(env_.frameW), (1.0f - (c.y / c.w * 0.5f + 0.5f)) * float(env_.frameH)};
    return true;
}

u32 Game::sound(int ev, V3 at, float gain, int seat, float pitch) {
    if (ev < 0) return 0;
    V2 s;
    float pan = 0;
    if (worldToScreen(at, s)) pan = clampv((s.x / float(maxv(1, env_.frameW))) * 2.0f - 1.0f, -1.0f, 1.0f) * 0.8f;
    // 1.5 dB quieter for each 4 m beyond 8 m (AUDIO_DIRECTION 2)
    const float d = length(V3{at.x - camTarget_.x, at.y - camTarget_.y, 0});
    if (d > 8) gain *= std::pow(10.0f, -1.5f * (d - 8) / 4 / 20);
    const int bus = seat < 0 ? -1 : (seat == localSeat_ ? audio::kOwnGun : audio::kSquadGuns);
    // the squad's guns: low-passed by distance, 12 kHz at 5 m to 3 kHz at 25 m (AUDIO_DIRECTION 2)
    const float lp = bus == audio::kSquadGuns ? 12000.0f * std::pow(0.25f, clampv((d - 5.0f) / 20.0f, 0.0f, 1.0f)) : 0.0f;
    return mixer_.post(ev, pan, gain, bus, pitch, lp);
}

void Game::shake(float amount, V3 at) {
    const float d = length(V3{at.x - camTarget_.x, at.y - camTarget_.y, 0});
    shakeAmt_ = maxv(shakeAmt_, amount * clampv(1.0f - d / 30.0f, 0.2f, 1.0f));
}

void Game::haptic(float strength) {
    if (strength <= 0.01f || !save_.haptics) return;
    platform::haptic(strength < 0.35f ? 0 : (strength < 0.75f ? 1 : 2));
    ++hapticsSent_;
}

void Game::resetView() {
    scene_.reset();
    fx_.clear();
    renderer_.clearBattlefield();
    for (int& a : heroActor_) a = -1;
    numberCount_ = 0;
    moundCount_ = 0;
    camInit_ = false;
    shakeAmt_ = 0;
    for (auto& s : shock_) s[0] = s[1] = s[2] = s[3] = 0;
    for (auto& h : streamHandle_) h[0] = h[1] = 0;
    seen_.set = false;
    pops_ = Pops{};
    labelCount_ = 0;
    noteTime_ = 0;
    podLandTick_ = 0, heartIn_ = 0, heartAt_ = -10;
    for (u32& g : grenadeDown_) g = 0;
    for (int i = 0; i < g_content.powerupCount && i < kMaxPowerups; ++i) g_puColor[i] = hexColor(textf("powerups.%d.pillar", i), {1, 1, 1});
    // the per-kind view data, once: meshes and sound events by name
    for (int i = 0; i < g_content.weaponCount; ++i) {
        WeaponView& v = g_wv[i];
        v.mesh = scene_.meshIndex(textf("weapons.%d.mesh", i) ? textf("weapons.%d.mesh", i) : "");
        auto ev = [&](const char* k) { const char* n = textf("weapons.%d.sound.%s", i, k); return n ? mixer_.eventIndex(n) : -1; };
        v.shot = ev("shot"), v.start = ev("start"), v.loop = ev("loop"), v.stop = ev("stop"), v.tail = ev("tail"), v.chain = ev("chain"),
        v.blast = ev("blast");
        v.flash = tunf(1, "weapons.%d.fx.flashScale", i);
        v.tracerLen = tunf(2, "weapons.%d.fx.tracerLength", i);
        v.casing = tunf(0, "weapons.%d.fx.casing", i) > 0.5f;
        const char* light = textf("weapons.%d.fx.light", i);
        v.heavyLight = light && !std::strcmp(light, "muzzleHeavy");
        v.kick = tunf(0, "weapons.%d.kick", i);
        v.shake = tunf(0, "weapons.%d.shake", i);
        v.blastShake = tunf(0, "weapons.%d.blastShake", i);
        v.haptic = tunf(tunf(0, "weapons.%d.haptic.continuous", i), "weapons.%d.haptic.strength", i);
    }
    for (int i = 0; i < g_content.enemyCount; ++i) {
        EnemyView& v = g_evw[i];
        v.mesh = scene_.meshIndex(textf("enemies.%d.mesh", i) ? textf("enemies.%d.mesh", i) : "");
        auto ev = [&](const char* k) { const char* n = textf("enemies.%d.sound.%s", i, k); return n ? mixer_.eventIndex(n) : -1; };
        v.windup = ev("windup"), v.attack = ev("attack"), v.death = ev("death"), v.step = ev("step"), v.idle = ev("idle");
        const char* hit = textf("enemies.%d.hit", i);
        v.shell = hit && !std::strcmp(hit, "shell");
        v.metal = hit && !std::strcmp(hit, "metal");
        v.goo = tunf(1, "enemies.%d.gooScale", i);
        v.shake = tunf(0, "enemies.%d.shake", i);
        v.lightRange = 0;
        for (int k = 0; k < g_content.enemies[i].attackCount; ++k)
            if (tunHasf("enemies.%d.attacks.%d.light.range", i, k)) {
                v.lightRange = tunf(0, "enemies.%d.attacks.%d.light.range", i, k);
                v.light = V3{tunf(1, "enemies.%d.attacks.%d.light.color.r", i, k), tunf(1, "enemies.%d.attacks.%d.light.color.g", i, k),
                             tunf(1, "enemies.%d.attacks.%d.light.color.b", i, k)} *
                          tunf(1, "enemies.%d.attacks.%d.light.strength", i, k);
            }
    }
    for (int s = 0; s < sCount; ++s) ev_[s] = mixer_.eventIndex(kSoundNames[s]);
}

// ---------------------------------------------------------------------------------------------------------------- music

void Game::music(float dt) {
    // AUDIO_DIRECTION 5: the theme on the screens and the pay stub; in a contract its world's song, Idle in the drop and the
    // breathers (and the pause), Work in a Trickle or Build, Rush in a Peak, Siege or Ambush or at x4 pay and up, Boss while a
    // supervisor or boss stands. A layer goes up on the next bar; down only after 4 s without its reason.
    audio::Band& band = mixer_.band();
    if (args_.musicSong >= 0) {  // --music S,L (the measures)
        band.setSong(args_.musicSong);
        band.setLayer(args_.musicLayer);
        return;
    }
    const bool inContract = worldActive_ && mode_ == Mode::Play && screen_ != Screen::PayStub && screen_ != Screen::Requisition;
    if (!inContract) {
        band.setSong(0);
        band.setLayer(audio::kIdle);
        band.setDown(false);
        mixer_.setDown(false);
        for (int q = 0; q < 4; ++q) band.setQuadrant(q, 0);
        musicLayer_ = audio::kIdle;
        musicCalm_ = 0;
        return;
    }
    band.setSong(world_ + 1);
    int want = audio::kIdle;
    const bool fighting = g_world.phase() == sim::Phase::Fight && screen_ == Screen::Fight;
    if (fighting) {
        const sim::Shape sh = g_world.beatShape();
        if (g_world.bossKind() >= 0) want = audio::kBoss;
        else if (sh == sim::Shape::Peak || sh == sim::Shape::Siege || sh == sim::Shape::Ambush || g_world.multiplierStep() >= 3)
            want = audio::kRush;
        else want = audio::kWork;
    }
    if (!fighting || want >= musicLayer_) musicLayer_ = want, musicCalm_ = 0;
    else if ((musicCalm_ += dt) >= 4.0f) musicLayer_ = want, musicCalm_ = 0;
    band.setLayer(musicLayer_);
    if (musicLayer_ != musicLogged_ || world_ + 1 != musicSongLogged_) {  // (a line a change: the device runs show the layers)
        static const char* kLayer[4] = {"Idle", "Work", "Rush", "Boss"};
        SQ_LOG("music: %s, %s", audio::Band::songName(world_ + 1), kLayer[musicLayer_ & 3]);
        musicLogged_ = musicLayer_, musicSongLogged_ = world_ + 1;
    }
    const bool down = g_world.player(localSeat_).state == sim::PState::Down;
    band.setDown(down);
    mixer_.setDown(down);
    const float window = float(maxv(1, g_content.t.sweepWindow));
    for (int q = 0; q < 4; ++q) band.setQuadrant(q, clampv(float(g_world.quadrantTicks(q)) / window, 0.0f, 1.0f));
}

// ---------------------------------------------------------------------------------------------------------------- events

void Game::viewEvents() {
    int deaths = 0;
    for (int k = 0; k < g_world.eventCount(); ++k) {
        const Event& e = g_world.event(k);
        const V3 at = simPos(e.x, e.y, 0.6f);
        switch (e.type) {
            case Ev::Shot: {
                const int a = heroActor_[e.seat];
                const WeaponView& v = g_wv[e.value];
                const WeaponDef& w = g_content.weapons[e.value];
                const V3 tint = seat_[e.seat];
                V3 mp = simPos(e.x, e.y, 1.1f), md{std::cos(angleRad(e.angle)), std::sin(angleRad(e.angle)), 0};
                if (a >= 0) {
                    V3 d2;
                    if (scene_.muzzle(scene_.actor(a), mp, d2)) md = normalize(V3{std::cos(angleRad(e.angle)), std::sin(angleRad(e.angle)), d2.z});
                }
                fx_.muzzle(mp, md, v.flash, tint, v.heavyLight);
                const float range = float(w.range) / kOne;
                // a shot into a wall or the arena's rim with no enemy in its way first (its Hit shows that one): the tracer
                // ends on the wall and sparks fly off it (ART_DIRECTION 6: "a spark fan on metal and rock"); the shot's length
                auto wall = [&](V3 from, V3 d, float len, bool& hit) {
                    hit = false;
                    for (float t = 0.6f; t < len; t += 0.4f) {
                        const V3 q = from + d * t;
                        if (!g_world.shotBlocked(i32(q.x * kOne), i32(q.y * kOne))) continue;
                        for (int i = 0; i < kMaxEnemies; ++i) {
                            const Enemy& en = g_world.enemy(i);
                            if (en.state == EState::Dead || en.state == EState::Arriving) continue;
                            const V3 c = simPos(en.x, en.y, from.z) - from;
                            const float along = clampv(c.x * d.x + c.y * d.y, 0.0f, t), rr = float(en.hitRadius) / kOne + 0.15f;
                            const float ox = c.x - d.x * along, oy = c.y - d.y * along;
                            if (ox * ox + oy * oy < rr * rr) return t;
                        }
                        hit = true;
                        return t;
                    }
                    return len;
                };
                const V3 col = lerp(V3{1, 0.72f, 0.3f}, tint, 0.3f);
                if (w.pattern == Pattern::Fan) {
                    bool heard = false;  // (one wall's tick a shot: your own)
                    for (int p = 0; p < w.count; ++p) {
                        const float off = w.count > 1 ? (-0.5f + float(p) / float(w.count - 1)) * angleRad(w.cone) : 0;
                        const float ang = angleRad(e.angle) + off + rng_.range(-0.03f, 0.03f);
                        const V3 d{std::cos(ang), std::sin(ang), 0};
                        bool hit;
                        const float len = wall(mp, d, range * rng_.range(0.7f, 1.0f), hit);
                        if (len > 0.8f) fx_.tracer(mp + d * 0.5f, mp + d * len, col, 55.0f);
                        if (hit && rng_.f01() < 0.35f) fx_.sparks(mp + d * (len - 0.15f), 2, {1.0f, 0.85f, 0.6f}, 4.0f);
                        if (hit && !heard && e.seat == localSeat_) sound(ev_[sHitWall], mp + d * len, 0.8f), heard = true;
                    }
                } else if (w.proj == Proj::Rocket) {
                    // the rocket is drawn as a projectile; its trail by the frame
                } else {
                    const float ang = angleRad(e.angle);
                    bool hit;
                    const float len = wall(mp, V3{std::cos(ang), std::sin(ang), 0}, range, hit);
                    if (len > 0.8f) fx_.tracer(mp + md * 0.6f, mp + md * len, col, float(w.speed) * 60.0f / kOne);
                    if (hit && rng_.f01() < 0.75f) fx_.sparks(mp + md * (len - 0.15f), 3, {1.0f, 0.85f, 0.6f}, 4.0f);
                    if (hit && e.seat == localSeat_) sound(ev_[sHitWall], mp + md * len, 0.8f);
                }
                if (v.casing && a >= 0 && rng_.f01() < 0.7f) {
                    V3 ep, ed;
                    if (scene_.ejectPort(scene_.actor(a), ep, ed)) fx_.casing(ep, ed);
                    if (rng_.f01() < 0.5f) sound(ev_[sCasing], at, 0.35f);  // (the ground's tick: AUDIO_DIRECTION 5, P6 task 5)
                }
                if (w.pattern != Pattern::SpinUp) sound(v.shot, at, 1, e.seat);
                sound(v.tail, at, 0.8f, e.seat);
                if (e.seat == localSeat_) {
                    shakeAmt_ = maxv(shakeAmt_, v.shake);
                    if (v.haptic > 0 && (frame_ % 4 == 0 || w.pattern == Pattern::Single || w.pattern == Pattern::Fan)) haptic(v.haptic);
                }
                lastShot_[e.seat] = time_;
                break;
            }
            case Ev::StreamOn: {
                const WeaponView& v = g_wv[e.value];
                const bool spin = g_content.weapons[e.value].pattern == Pattern::SpinUp;
                if (e.flags & 1) {  // a spin-up's wind-up: only its sound, the shots wait for full spin
                    mixer_.stop(windHandle_[e.seat][e.kind]);
                    windHandle_[e.seat][e.kind] = sound(v.start, at, 1, e.seat);
                    break;
                }
                if (!spin) sound(v.start, at, 1, e.seat);
                if (v.loop >= 0 && !streamHandle_[e.seat][e.kind]) streamHandle_[e.seat][e.kind] = mixer_.post(v.loop, 0, 1, e.seat == localSeat_ ? 0 : 1);
                break;
            }
            case Ev::StreamOff: {
                const WeaponView& v = g_wv[e.value];
                mixer_.stop(windHandle_[e.seat][e.kind]);
                windHandle_[e.seat][e.kind] = 0;
                mixer_.stop(streamHandle_[e.seat][e.kind]);
                streamHandle_[e.seat][e.kind] = 0;
                sound(v.stop, at, 1, e.seat);
                if (e.flags & 1) break;  // let go before full spin: the spin-down, no tail
                sound(v.tail, at, 0.8f, e.seat);
                break;
            }
            case Ev::Hit: {
                const EnemyView& v = g_evw[e.kind];
                const V3 hp = simPos(e.x, e.y, 0.7f);
                if (e.id < kMaxEnemies && g_world.enemy(e.id).parry > 0 && rng_.f01() < 0.5f) fx_.sparks(hp + V3{0, 0, 0.3f}, 5, {1, 1, 1}, 8);  // blades up: a clang
                if (e.id < kMaxEnemies && (g_world.enemy(e.id).affixes & kShielded)) {
                    fx_.sparks(hp, 3, {0.5f, 0.85f, 1}, 6);
                    sound(ev_[sHitShield], hp, 0.7f);
                } else if (e.flags & 2) {
                    fx_.sparks(hp, 4, {1, 0.85f, 0.5f}, 7);
                    sound(ev_[sHitArmour], hp, 0.7f);
                } else if (v.metal) {
                    fx_.sparks(hp, 3, {1, 0.8f, 0.5f}, 6);
                    sound(ev_[sHitMetal], hp, 0.6f);
                } else if (v.shell) {
                    fx_.sparks(hp, 2, {1, 0.7f, 0.3f}, 5);
                    sound(ev_[sHitShell], hp, 0.6f);
                } else {
                    if (rng_.f01() < 0.35f) fx_.splash(hp, faction_ * 0.8f, 0.5f);
                    sound(ev_[sHitFlesh], hp, 0.5f);
                }
                if (e.seat == localSeat_ && numberCount_ < kMaxNumbers && tun("feel.damageNumbers") > 0.5f)
                    numbers_[numberCount_++] = {hp + V3{rng_.range(-0.3f, 0.3f), 0, 0.6f}, (e.value + kHp / 2) / kHp, (e.flags & 1) != 0, 0};
                break;
            }
            case Ev::Kill: {
                ++deaths;
                const int tag = tagOf(kTagEnemy, e.id);
                const EnemyView& v = g_evw[e.kind];
                const float scale = float(e.value) / 256.0f;
                for (int i = 0; i < scene_.count(); ++i) {
                    Actor& a = scene_.actor(i);
                    if (a.tag != tag || !a.alive) continue;
                    const V3 push = V3{float(e.x2) / kOne, float(e.y2) / kOne, 0} * 5.0f + V3{0, 0, 2.5f};
                    scene_.kill(a, push);
                    break;
                }
                fx_.splash(at, faction_ * 0.8f, 1.2f * scale * v.goo);
                fx_.stampGoo(simPos(e.x, e.y), 1.1f * scale * v.goo, faction_ * 0.35f);
                if (g_content.enemies[e.kind].flashRadius > 0)  // a Lantern's death flash (PLACEHOLDER look: a ring in its light)
                    fx_.ring(simPos(e.x, e.y, 0.2f), float(g_content.enemies[e.kind].flashRadius) / kOne * 2.0f,
                             v.lightRange > 0 ? v.light * 0.5f : V3{1, 1, 1}, 0.4f);
                if (deaths <= 3) sound(v.death, at, 1);
                if (v.shake > 0) shake(v.shake, at);
                if (e.flags & 1) {  // an elite: hit-stop, a burst of scrap, shake
                    hitStop_ = maxv(hitStop_, 0.06f);
                    shake(0.2f, at);
                    fx_.sparks(at, 14, {1, 0.8f, 0.2f}, 9);
                    haptic(0.5f);
                }
                if (e.id < kMaxEnemies && g_world.enemy(e.id).mark == 1) {  // HUNT's mark or a nest down: gold, as its ring was
                    sound(ev_[sMarkDown], at, 1);
                    fx_.ring(simPos(e.x, e.y, 0.1f), 6.0f, kGold * 0.6f, 0.5f);
                    fx_.sparks(at, 20, kGold, 8.0f);
                    for (int n = 0; n < 8; ++n)
                        fx_.glow(at + V3{rng_.range(-0.6f, 0.6f), rng_.range(-0.6f, 0.6f), 0}, 0.5f, kGold, 0.9f, V3{0, 0, rng_.range(3.0f, 6.0f)});
                }
                break;
            }
            case Ev::Spawn:
                if (e.id == 0 && moundCount_ < 64) mounds_[moundCount_++] = {simPos(e.x, e.y), float(e.value) / 60.0f + 0.4f, float(e.value) / 60.0f + 0.4f};
                break;
            case Ev::Arrive:
                if (e.id == 0 || true) fx_.smoke(simPos(e.x, e.y, 0.3f), 0.8f, 0.9f, {0, 0, 0.6f});
                if ((e.flags & 1) && e.id < kMaxEnemies && g_world.enemy(e.id).mark == 0) {  // an elite (a mark or a boss: Ev::Mark)
                    sound(ev_[sEliteArrive], at, 1);
                    fx_.ring(simPos(e.x, e.y, 0.1f), 3.0f, kGold * 0.7f, 0.45f);
                    for (int n = 0; n < 6; ++n)
                        fx_.glow(simPos(e.x, e.y, 0.3f) + V3{rng_.range(-0.6f, 0.6f), rng_.range(-0.6f, 0.6f), 0}, 0.45f, kGold, 0.8f, V3{0, 0, rng_.range(2.5f, 5.0f)});
                }
                break;
            case Ev::TeleStart: {
                const Atk verb = Atk(e.flags);
                const EnemyView& v = g_evw[e.kind];
                sound(v.windup, at, 1);
                if (verb == Atk::Charge) sound(ev_[sTeleCharge], at, 1);
                else if (verb == Atk::Slam) sound(ev_[sTeleRing], at, 1);
                else if (verb == Atk::Lob || verb == Atk::Burst) sound(ev_[sTeleGround], simPos(e.x2, e.y2), 0.8f);
                break;
            }
            case Ev::Attack: {
                const EnemyView& v = g_evw[e.kind];
                const Atk verb = Atk(e.flags);
                if (verb == Atk::Grab && e.value == 2) {  // world 10: an HR Mech throws whoever it held: they land in a cloud of dust
                    const V3 land = simPos(e.x2, e.y2, 0.2f);
                    fx_.smoke(land, 0.9f, 0.7f, {0, 0, 0.6f});
                    fx_.ring(simPos(e.x2, e.y2, 0.08f), 2.0f, {1.0f, 0.85f, 0.6f}, 0.3f);
                    sound(ev_[sPodSlam], land, 0.6f);
                    shake(0.2f, land);
                    break;
                }
                if (verb == Atk::Grab && e.value == 1) {  // ... or lets go of them, shot off
                    fx_.sparks(simPos(e.x2, e.y2, 1.2f), 14, {1.0f, 0.85f, 0.5f}, 6.0f);
                    sound(ev_[sHitMetal], at, 0.8f);
                    break;
                }
                if (verb == Atk::Shield) {  // a shield broken (a Riotbot's; world 10, Legal's dome), or a dome back (value: its radius)
                    const float rr = e.value > 0 ? float(e.value) / kOne : 1.5f;
                    fx_.ring(simPos(e.x, e.y, 0.1f), rr, e.value > 0 ? V3{0.55f, 0.8f, 1.0f} : V3{1.0f, 0.9f, 0.7f}, 0.35f);
                    if (e.value == 0) fx_.sparks(at + V3{0, 0, 1.2f}, 24, {0.6f, 0.85f, 1.0f}, 7.0f);
                    sound(ev_[e.value > 0 ? sShieldBack : sShieldBreak], at, 0.8f);
                    break;
                }
                sound(v.attack, at, 1);
                if (verb == Atk::Slam || e.flags == 1) {
                    fx_.ring(simPos(e.x, e.y, 0.1f), float(e.value) / kOne, {1, 0.7f, 0.5f}, 0.35f);
                    shake(0.15f, at);
                } else if (verb == Atk::Push || verb == Atk::Pull) {  // a gust out (or a pull in): a pale ring, dust on the wind
                    const float rr = maxv(2.0f, float(e.value) / kOne);
                    fx_.ring(simPos(e.x, e.y, 0.1f), rr, V3{0.85f, 0.9f, 1.0f} * 0.6f, 0.35f);
                    for (int n = 0; n < 6; ++n) {
                        const V3 d{std::cos(float(n) * 1.047f), std::sin(float(n) * 1.047f), 0};
                        fx_.smoke(simPos(e.x, e.y, 0.3f) + d * (verb == Atk::Push ? 1.0f : rr), 0.5f, 0.5f, d * (verb == Atk::Push ? 6.0f : -6.0f));
                    }
                } else if (verb == Atk::Spawn || verb == Atk::Hatch) {  // a brood, the dead raised, an egg hatching
                    fx_.splash(simPos(e.x, e.y, 0.4f), faction_ * 0.8f, 1.2f);
                    fx_.ring(simPos(e.x, e.y, 0.08f), maxv(1.5f, float(e.value) / kOne), faction_, 0.35f);
                } else if (verb == Atk::Reflect || verb == Atk::Clone) {  // a mirror turned; a Mirage's copies
                    fx_.glow(simPos(e.x, e.y, 1.0f), 1.2f, {0.85f, 0.9f, 1.0f}, 0.15f);
                    fx_.sparks(simPos(e.x, e.y, 1.0f), 6, {0.85f, 0.9f, 1.0f}, 4.0f);
                } else if (verb == Atk::Charge) {
                    fx_.smoke(simPos(e.x, e.y, 0.2f), 0.8f, 0.6f, {0, 0, 0.4f});
                }
                break;
            }
            case Ev::Explosion: {
                const float r = float(e.value) / kOne;
                const V3 p = simPos(e.x, e.y, 0.5f);
                fx_.explosion(p, r * 0.45f);
                fx_.stampScorch(simPos(e.x, e.y), r * 1.3f);
                sound(ev_[r > 3.6f ? sExplLarge : (r > 2.6f ? sExplMedium : sExplSmall)], p, 1);
                shake(clampv(r * 0.08f, 0.1f, 0.4f), p);
                if (length(p - camTarget_) < 12) haptic(0.5f);
                if (r > 3) {
                    for (auto& s : shock_)
                        if (s[3] <= 0) {
                            V2 sp;
                            if (worldToScreen(p, sp)) s[0] = sp.x / float(env_.frameW), s[1] = 1.0f - sp.y / float(env_.frameH), s[2] = 0.01f, s[3] = 0.012f;
                            break;
                        }
                }
                break;
            }
            case Ev::Pool:
                fx_.splash(simPos(e.x, e.y, 0.2f), faction_ * 0.8f, 1.0f);
                break;
            case Ev::Sweep: {
                const bool squared = e.flags & 1;
                fx_.ring(simPos(e.x, e.y, 0.1f), squared ? 24.0f : 18.0f, V3{1, 1, 1} * (args_.reduceFlashing ? kSweepRingReduced : kSweepRing), 0.6f);
                sound(ev_[sSweep], simPos(e.x, e.y), 1, -1, mixer_.band().keyRatioFromE());
                mixer_.band().sweep();  // the band's chord on the next sixteenth (TECH_SPEC 7.4)
                shake(squared ? 0.6f : 0.4f, simPos(e.x, e.y));
                hitStop_ = maxv(hitStop_, squared ? 0.16f : 0.10f);
                sweepFlash_ = 1;
                haptic(0.9f);
                pops_.mult = 1, pops_.multSince = 0;  // (the multiplier's clock starts again, at its top step too)
                for (auto& s : shock_)
                    if (s[3] <= 0) {
                        V2 sp;
                        if (worldToScreen(simPos(e.x, e.y), sp)) s[0] = sp.x / float(env_.frameW), s[1] = 1.0f - sp.y / float(env_.frameH), s[2] = 0.02f, s[3] = 0.03f;
                        break;
                    }
                for (int s = 0; s < players_; ++s) {
                    const Player& p = g_world.player(s);
                    if (p.state == PState::Standing)
                        fx_.ring(simPos(p.x, p.y, 0.1f), 6.0f, seat_[s] * (args_.reduceFlashing ? kSweepRingReduced : kSweepRing), 0.4f);
                }
                break;
            }
            case Ev::Lit: {  // a quadrant lit: a ring where, in the seat's colour; its arc on the HUD's ring flares
                sound(ev_[sQuad1 + clampv(int(e.kind), 0, 3)], camTarget_, 0.8f, -1, mixer_.band().keyRatioFromE());
                const V3 col = e.seat < 4 ? seat_[e.seat] : V3{1, 1, 1};
                fx_.ring(simPos(e.x, e.y, 0.1f), 3.0f, col * 0.6f, 0.35f);
                fx_.sparks(simPos(e.x, e.y, 0.8f), 6, col, 4.0f);
                pops_.lit[e.kind & 3] = 1;
                break;
            }
            case Ev::Pickup: {
                const PickKind k = PickKind(e.kind);
                if (e.seat != localSeat_ && k == PickKind::Scrap) break;
                if (k == PickKind::Scrap) mixer_.post(ev_[sScrap], 0, 0.6f, -1, 1.0f + 0.06f * float(g_world.multiplierStep()));
                else if (k == PickKind::Ammo) sound(ev_[sHeavyAmmo], at, 1);
                else if (k == PickKind::Health) sound(ev_[sHealthPack], at, 1);
                else if (k == PickKind::Crate) sound(ev_[sCrate], at, 1);
                else if (k == PickKind::Salvage) {  // SALVAGE: picked up (flags 0), or handed in at the pod (flags 1: cash, a ring)
                    sound(ev_[e.flags == 1 ? sUiCash : sCrate], at, 1);
                    if (e.flags == 1) fx_.ring(simPos(e.x, e.y, 0.1f), 4.0f, {0.35f, 1.0f, 0.5f}, 0.4f);
                } else sound(ev_[sUiConfirm], at, 0.8f);
                pickupTaken(e);
                break;
            }
            case Ev::Powerup: {
                const char* fam = textf("powerups.%d.family", e.kind);
                const int s = fam && !std::strcmp(fam, "guns") ? sPuGuns : (fam && !std::strcmp(fam, "body") ? sPuBody : sPuSquad);
                sound(ev_[s], at, 1, -1, mixer_.band().keyRatioFromE());
                fx_.ring(simPos(e.x, e.y, 0.1f), 5.0f, e.kind < kMaxPowerups ? g_puColor[e.kind] * 0.7f : V3{1, 1, 1}, 0.4f);
                pickupTaken(e);
                break;
            }
            case Ev::Nuke:
                fx_.ring(simPos(e.x, e.y, 0.1f), 30.0f, V3{1, 1, 1} * (args_.reduceFlashing ? kSweepRingReduced : kSweepRing), 0.8f);
                sweepFlash_ = 1;
                shake(0.6f, at);
                break;
            case Ev::HeroHurt:
                if (e.seat == localSeat_) {
                    hurtEdge_ = 1;
                    sound(ev_[sHurt], at, 1);
                    haptic(0.4f);
                }
                if (heroActor_[e.seat] >= 0) scene_.actor(heroActor_[e.seat]).flash = 1;
                break;
            case Ev::ShieldBreak:  // the shield gone: blue shards off the hero, its plate's shield bar flashes
                if (e.seat == localSeat_) sound(ev_[sShieldBreak], at, 1);
                fx_.sparks(simPos(e.x, e.y, 1.0f), 18, kBlue, 6.0f);
                fx_.ring(simPos(e.x, e.y, 0.1f), 2.4f, kBlue, 0.3f);
                fx_.glow(simPos(e.x, e.y, 1.0f), 1.6f, kBlue, 0.15f);
                if (e.seat < 4) pops_.shield[e.seat] = 1;
                break;
            case Ev::Frost:  // a stack (ice chips and a creak), frozen (a burst and the ice closing), thawed (steam)
                if (e.flags & 2) fx_.smoke(simPos(e.x, e.y, 0.8f), 1.2f, 0.8f, V3{0, 0, 1.5f});
                else fx_.sparks(simPos(e.x, e.y, 0.9f), (e.flags & 1) ? 14 : 4, {0.6f, 0.9f, 1.0f}, (e.flags & 1) ? 7.0f : 4.0f);
                if (e.seat == localSeat_) {
                    if (e.flags & 1) sound(ev_[sHzIceBreak], at, 0.7f), haptic(0.7f);
                    else if (e.flags & 2) sound(ev_[sHzVent], at, 0.35f);
                    else sound(ev_[sHzIceCrack], at, 0.5f);
                }
                break;
            case Ev::ShieldBack:  // the shield full again: a blue ring up the hero
                if (e.seat == localSeat_) sound(ev_[sShieldBack], at, 0.7f);
                fx_.ring(simPos(e.x, e.y, 0.1f), 1.8f, kBlue, 0.35f);
                for (int n = 0; n < 6; ++n)
                    fx_.glow(simPos(e.x, e.y, rng_.range(0.3f, 1.4f)) + V3{rng_.range(-0.4f, 0.4f), rng_.range(-0.4f, 0.4f), 0}, 0.3f, kBlue, 0.45f, V3{0, 0, 1.4f});
                if (e.seat < 4) pops_.shieldBack[e.seat] = 1;
                break;
            case Ev::Ink:  // an Inker's glob on the local hero: ink over a share of the screen, from the side it came
                fx_.splash(simPos(e.x, e.y, 1.2f), {0.04f, 0.04f, 0.06f}, 1.1f);  // (on any hero: a black splash)
                sound(ev_[sInkSplat], at, e.seat == localSeat_ ? 1.0f : 0.6f);
                if (e.seat == localSeat_) {
                    inkTime_ = float(e.value) / kTicksPerSecond;
                    inkShare_ = float(e.kind) * 2.0f / 256.0f;
                    V2 from, to;
                    inkLeft_ = worldToScreen(simPos(e.x2, e.y2), from) && worldToScreen(simPos(e.x, e.y), to) ? from.x < to.x : true;
                    haptic(0.3f);
                }
                break;
            case Ev::Hazard: {  // each hazard's look (PLACEHOLDER where it borrows an effect) and its own sound
                const float r = float(e.value) / kOne;
                switch (Hz(e.kind)) {
                    case Hz::Crusher:
                        fx_.smoke(at + V3{0, 0, 0.3f}, r * 0.4f, 1.0f, {0, 0, 0.6f});
                        sound(ev_[sHzCrusher], at, 1);
                        shake(0.5f, at);
                        break;
                    case Hz::Vent:
                        fx_.smoke(at + V3{0, 0, 0.4f}, r * 0.5f, 1.6f, {0, 0, 3.0f});
                        sound(ev_[sHzVent], at, 1);
                        break;
                    case Hz::FallingProp:
                        fx_.smoke(at + V3{0, 0, 0.3f}, r * 0.5f, 1.0f, {0, 0, 0.5f});
                        sound(ev_[sHzCrash], at, 1);
                        shake(0.3f, at);
                        break;
                    case Hz::ThinIce:
                        if (e.flags == 3) fx_.sparks(at + V3{0, 0, 0.2f}, 10, {0.7f, 0.9f, 1.0f}, 3.0f), sound(ev_[sHzIceCrack], at, 1);
                        if (e.flags == 0) fx_.splash(at + V3{0, 0, 0.2f}, {0.6f, 0.85f, 1.0f}, r), sound(ev_[sHzIceBreak], at, 1);
                        break;
                    case Hz::Lightning:  // the planner's: one white frame (a light, not a full-screen flash) and a scorch
                        fx_.light(at + V3{0, 0, 6.0f}, tunf(3, "look.worlds.%d.sun.lightningStrength", world_) * 4.0f, 6.0f, 30.0f, {0.85f, 0.9f, 1.0f}, 0.06f);
                        fx_.bolt(at + V3{0, 0, 14.0f}, at + V3{0, 0, 0.2f}, {0.85f, 0.9f, 1.0f});
                        fx_.stampScorch(simPos(e.x, e.y), r * 1.2f);
                        sound(ev_[sHzThunder], at, 1);
                        shake(0.3f, at);
                        break;
                    case Hz::Edge:  // over the side
                        fx_.splash(at, {0.7f, 0.85f, 1.0f}, 1.5f);
                        sound(ev_[sHzSplash], at, 1);
                        sound(ev_[sHurt], at, 0.6f);
                        break;
                    case Hz::Reflector:  // world 7's crystal: a glint where a shot glanced off it; broken (The Gem): shards
                        if (e.flags == 4) {
                            fx_.sparks(at + V3{0, 0, 1.0f}, 3, {0.8f, 0.9f, 1.0f}, 5.0f);
                            fx_.glow(at + V3{0, 0, 1.0f}, 0.8f, {0.8f, 0.9f, 1.0f}, 0.12f);
                            if (rng_.f01() < 0.25f) sound(ev_[sHzGlint], at, 0.8f);
                        } else if (e.flags == 0) {
                            fx_.sparks(at + V3{0, 0, 0.8f}, 24, {0.7f, 0.8f, 1.0f}, 7.0f);
                            fx_.smoke(at + V3{0, 0, 0.5f}, r, 1.0f, {0, 0, 0.6f});
                            sound(ev_[sHzShatter], at, 1);
                            shake(0.3f, at);
                        }
                        break;
                    case Hz::ExplodingProp:  // a car goes up (PLACEHOLDER look: the effect atlas's big explosion, fire and smoke)
                        fx_.explosion(at + V3{0, 0, 0.8f}, r * 0.5f);
                        fx_.stampScorch(simPos(e.x, e.y), r * 1.2f);
                        for (int k = 0; k < 6; ++k) fx_.glow(at + V3{rng_.range(-1.5f, 1.5f), rng_.range(-1.0f, 1.0f), rng_.range(0.5f, 2.0f)}, 1.4f, {1.0f, 0.5f, 0.12f}, 0.6f);
                        fx_.smoke(at + V3{0, 0, 1.5f}, 2.0f, 2.5f, {0, 0, 1.2f});
                        fx_.light(at + V3{0, 0, 2.0f}, 4.0f, 2.0f, 12.0f, {1.0f, 0.55f, 0.2f}, 0.5f);
                        sound(ev_[sExplLarge], at, 1);
                        shake(0.5f, at);
                        if (length(at - camTarget_) < 12) haptic(0.7f);
                        break;
                    case Hz::FallingSign:  // a live sign comes down (PLACEHOLDER: sparks, a crash, the pod's slam)
                        fx_.sparks(at + V3{0, 0, 0.4f}, 18, {1.0f, 0.4f, 0.8f}, 6.0f);
                        fx_.smoke(at + V3{0, 0, 0.3f}, r * 0.5f, 0.8f, {0, 0, 0.5f});
                        sound(ev_[sHzCrash], at, 0.9f);
                        sound(ev_[sHzSparks], at, 0.8f);
                        shake(0.25f, at);
                        break;
                    case Hz::LaserGrid:  // world 10: a grid flickers (0.6 s to go), comes on, or catches a hero
                        if (e.flags == 1) sound(ev_[sHzLaserWarn], at, 0.8f);
                        if (e.flags == 0) fx_.sparks(at + V3{0, 0, 0.9f}, 10, {1.0f, 0.25f, 0.35f}, 5.0f), sound(ev_[sHzLaserHit], at, 1);
                        break;
                    case Hz::Turret:  // world 10: a shot from its muzzle; turned to the squad (blue); back to security (red)
                        if (e.flags == 0) {
                            fx_.glow(at + V3{0, 0, 1.05f}, 0.6f, {1.0f, 0.3f, 0.4f}, 0.08f);
                            sound(ev_[sHzTurret], at, 0.8f);
                        } else {
                            const V3 c = e.flags == 1 ? V3{0.35f, 0.75f, 1.0f} : V3{1.0f, 0.25f, 0.35f};
                            fx_.ring(simPos(e.x, e.y, 0.1f), 2.5f, c, 0.4f);
                            fx_.sparks(at + V3{0, 0, 1.0f}, 12, c, 4.0f);
                            sound(ev_[e.flags == 1 ? sHzTurretOurs : sHzTurretTheirs], at, 1);
                        }
                        break;
                    case Hz::BreakableWall:  // shard cover broken: it shatters; a cocoon (world 9) splits, wet
                        if (world_ == 9) {  // world 10's glass: out it goes (shards, a crack of air, the alarm); sealed, a white seam
                            if (e.flags == 0) {
                                fx_.sparks(at + V3{0, 0, 1.6f}, 40, {0.8f, 0.9f, 1.0f}, 9.0f);
                                fx_.smoke(at + V3{0, 0, 1.2f}, r, 0.7f, {0, 0, 0.5f});
                                fx_.light(at + V3{0, 0, 2.0f}, 3.0f, 2.0f, 12.0f, {0.8f, 0.9f, 1.0f}, 0.2f);
                                sound(ev_[sHzShatter], at, 1);
                                sound(ev_[sHzAir], at, 0.9f);
                                shake(0.35f, at);
                            } else if (e.flags == 2) {
                                for (int k = 0; k < 6; ++k) fx_.glow(at + V3{rng_.range(-r, r), 0, rng_.range(0.3f, 4.0f)}, 0.9f, {0.9f, 0.95f, 1.0f}, 0.3f);
                                sound(ev_[sHzSeal], at, 1);
                            }
                            break;
                        }
                        if (world_ == 8) {  // world 9's cocoons
                            fx_.splash(at + V3{0, 0, 1.0f}, {0.85f, 0.72f, 0.5f}, 1.6f);
                            fx_.smoke(at + V3{0, 0, 0.8f}, r + 0.6f, 0.8f, {0, 0, 0.4f});
                            sound(ev_[sHzTear], at, 1);
                            break;
                        }
                        fx_.sparks(at + V3{0, 0, 0.8f}, 20, {0.75f, 0.6f, 1.0f}, 7.0f);
                        fx_.smoke(at + V3{0, 0, 0.5f}, r, 0.9f, {0, 0, 0.6f});
                        sound(ev_[sHzShatter], at, 0.8f);
                        shake(0.2f, at);
                        break;
                    case Hz::Gust:  // the gust's warning: sand on the wind past the squad (its look: hazardsFrame)
                        if (e.flags == 5) sound(ev_[sHzGust], camTarget_, 0.8f);
                        break;
                    case Hz::RhythmDoor:  // a sphincter: it twitches (a ring of flesh-light), shuts with a wet thump
                        if (e.flags == 5) fx_.decal("ring", 0, at + V3{0, 0, 0.05f}, 3.5f, 0, V3{1.0f, 0.3f, 0.4f} * 2.0f, 0.5f, true);
                        if (e.flags == 1) {
                            fx_.smoke(at + V3{0, 0, 0.6f}, 1.2f, 0.6f, {0, 0, 0.3f});
                            if (length(at - camTarget_) < 18) sound(ev_[sHzThump], at, 1);
                        }
                        break;
                    case Hz::DropEgg:  // an egg from the roof lands
                        fx_.splash(at + V3{0, 0, 0.3f}, {0.85f, 0.7f, 0.45f}, r * 1.4f);
                        fx_.smoke(at + V3{0, 0, 0.3f}, r * 0.6f, 0.6f, {0, 0, 0.4f});
                        sound(ev_[sHzEgg], at, 1);
                        shake(0.15f, at);
                        break;
                    default: break;
                }
                break;
            }
            case Ev::Mark:  // world 10: an Auditor's line found a hero (flags 2): a red flash on them; HAUL: the hauler stops (3)
                if (e.flags == 0) {  // HUNT: a mark comes in: a gold ring and sparks going up where it stands
                    sound(ev_[sMarkArrive], at, 1);
                    fx_.ring(simPos(e.x, e.y, 0.1f), 4.0f, kGold * 0.7f, 0.5f);
                    for (int n = 0; n < 8; ++n)
                        fx_.glow(simPos(e.x, e.y, 0.3f) + V3{rng_.range(-0.6f, 0.6f), rng_.range(-0.6f, 0.6f), 0}, 0.45f, kGold, 0.9f, V3{0, 0, rng_.range(3.0f, 6.0f)});
                }
                if (e.flags == 1) {  // a boss comes (or its next stage): a red ring and light where it stands, its name across the middle
                    sound(ev_[sBossArrive], at, 1);
                    fx_.ring(simPos(e.x, e.y, 0.1f), 10.0f, kRed * 0.35f, 0.7f);
                    fx_.light(simPos(e.x, e.y, 3.0f), 4.0f, 3.0f, 16.0f, {1.0f, 0.3f, 0.2f}, 0.5f);
                    shake(0.35f, at);
                    char up[32];
                    upperCopy(up, sizeof up, textf("enemies.%d.name", e.kind));
                    if (up[0]) note(up, kDangerHex, 2.6f);
                }
                if (e.flags == 4) {  // RUSH: a gate passed: green, up
                    sound(ev_[sGatePass], at, 1);
                    fx_.ring(simPos(e.x, e.y, 0.1f), 6.0f, kGreen * 0.6f, 0.5f);
                    for (int n = 0; n < 10; ++n)
                        fx_.glow(simPos(e.x, e.y, 0.3f) + V3{rng_.range(-1.5f, 1.5f), rng_.range(-1.5f, 1.5f), 0}, 0.5f, kGreen, 0.9f, V3{0, 0, rng_.range(3.0f, 7.0f)});
                }
                if (e.flags == 3) {
                    fx_.ring(simPos(e.x, e.y, 0.1f), 6.0f, {1.0f, 0.82f, 0.25f}, 0.5f);
                    sound(ev_[sTeleCharge], at, 0.9f);
                }
                if (e.flags == 2) {
                    fx_.glow(at + V3{0, 0, 1.0f}, 1.4f, {1.0f, 0.2f, 0.35f}, 0.25f);
                    sound(ev_[sTeleRing], at, e.seat == localSeat_ ? 0.9f : 0.5f);
                    if (e.seat == localSeat_) haptic(0.3f);
                }
                break;
            case Ev::Blink: {  // a blink (the Phasing affix; world 10's Auditor): a flash where it was and where it is
                const V3 a = simPos(e.x, e.y, 1.0f), b = simPos(e.x2, e.y2, 1.0f);
                fx_.glow(a, 1.2f, {1.0f, 0.5f, 0.6f}, 0.18f);
                fx_.glow(b, 1.6f, {1.0f, 0.7f, 0.75f}, 0.22f);
                fx_.sparks(b, 8, {1.0f, 0.35f, 0.45f}, 4.0f);
                sound(ev_[sDash], b, 0.5f);
                break;
            }
            case Ev::Beam: {  // a Lancer's beam along its locked line (PLACEHOLDER look: a white bolt and a light)
                const V3 a = simPos(e.x, e.y, 1.2f), b = simPos(e.x2, e.y2, 1.0f);
                if (e.flags == 1) {  // world 10: an Auditor's mark, a thin red line
                    fx_.bolt(a, b, {1.0f, 0.2f, 0.35f});
                    fx_.glow(b, 0.6f, {1.0f, 0.25f, 0.4f}, 0.15f);
                    break;
                }
                fx_.bolt(a, b, {0.9f, 0.95f, 1.0f});
                fx_.bolt(a, b, {0.6f, 0.85f, 1.0f});
                fx_.light(a, 1.5f, 1.2f, 6.0f, {0.8f, 0.9f, 1.0f}, 0.12f);
                fx_.glow(b, 0.9f, {0.9f, 0.95f, 1.0f}, 0.2f);
                break;
            }
            case Ev::HeroDown:  // down: a red ring and sparks off the hero, smoke
                sound(ev_[sDown], at, 1);
                fx_.ring(simPos(e.x, e.y, 0.1f), 3.5f, kRed, 0.5f);
                fx_.sparks(simPos(e.x, e.y, 1.0f), 16, kRed, 5.0f);
                fx_.smoke(simPos(e.x, e.y, 0.5f), 0.9f, 1.0f, {0, 0, 0.6f});
                if (e.seat == localSeat_) haptic(1.0f), shake(0.3f, at);
                break;
            case Ev::Revive:
            case Ev::Insurance:
                sound(ev_[sRevive], at, 1, -1, mixer_.band().keyRatioFromE());
                fx_.ring(simPos(e.x, e.y, 0.1f), 4.0f, seat_[e.seat], 0.5f);
                break;
            case Ev::Dash:  // (its trail: heroLooks)
                sound(ev_[sDash], at, 0.8f);
                fx_.smoke(simPos(e.x, e.y, 0.2f), 0.5f, 0.5f, {0, 0, 0.3f});
                if (e.seat < 4) fx_.ring(simPos(e.x, e.y, 0.08f), 1.6f, seat_[e.seat], 0.25f);
                break;
            case Ev::Gadget:
                sound(ev_[sGadgetThrow], at, e.seat == localSeat_ ? 1.0f : 0.6f);
                if (e.flags == 2) {  // SALVAGE: the crate thrown: dust where it lands
                    fx_.smoke(simPos(e.x2, e.y2, 0.3f), 0.7f, 0.6f, {0, 0, 0.5f});
                    break;
                }
                if (e.seat < 4) {  // a throw: a flash in the seat's colour at the hand
                    const float a = angleRad(e.angle);
                    fx_.glow(simPos(e.x, e.y, 1.3f) + V3{std::cos(a), std::sin(a), 0} * 0.5f, 0.8f, seat_[e.seat], 0.15f);
                    fx_.ring(simPos(e.x, e.y, 0.08f), 1.2f, seat_[e.seat], 0.2f);
                }
                break;
            case Ev::Overtime:
                if (e.flags & 1) {  // ready: the hazard yellow round the hero (and the button pulses)
                    if (e.seat == localSeat_) {
                        sound(ev_[sOvertimeReady], at, 1);
                        fx_.ring(simPos(e.x, e.y, 0.1f), 3.0f, V3{1.0f, 0.82f, 0.12f} * 0.8f, 0.45f);
                        for (int n = 0; n < 8; ++n)
                            fx_.glow(simPos(e.x, e.y, 0.3f) + V3{rng_.range(-0.5f, 0.5f), rng_.range(-0.5f, 0.5f), 0}, 0.4f, {1.0f, 0.82f, 0.12f}, 0.8f,
                                     V3{0, 0, rng_.range(2.5f, 5.0f)});
                    }
                } else {
                    fx_.ring(simPos(e.x, e.y, 0.1f), 9.0f, seat_[e.seat] * (args_.reduceFlashing ? kSweepRingReduced : kSweepRing), 0.5f);
                    sound(ev_[sSweep], at, 0.7f);
                    shake(0.3f, at);
                }
                break;
            case Ev::Bolt:
                fx_.bolt(simPos(e.x, e.y, 1.0f), simPos(e.x2, e.y2, 0.7f), {0.35f, 0.8f, 1.0f});
                if (e.seat < 4 && g_world.player(e.seat).slots[g_world.player(e.seat).active].def >= 0) {
                    const WeaponView& v = g_wv[g_world.player(e.seat).slots[g_world.player(e.seat).active].def];
                    if (rng_.f01() < 0.2f) sound(v.chain, simPos(e.x2, e.y2), 0.6f, e.seat);
                }
                break;
            case Ev::Vent: {  // a burner overheated: the valve hisses, steam off the gun
                fx_.smoke(at + V3{0, 0, 0.6f}, 0.6f, 1.2f, {0, 0, 0.8f});
                if (e.seat < 4) {
                    sound(ev_[sGunVent], at, 1, e.seat);
                    const Player& p = g_world.player(e.seat);
                    const float a = angleRad(p.aim);
                    const V3 gun = simPos(p.x, p.y, 1.2f) + V3{std::cos(a), std::sin(a), 0} * 0.5f;
                    for (int n = 0; n < 4; ++n)
                        fx_.smoke(gun, 0.25f + 0.1f * float(n), 0.7f, V3{rng_.range(-0.8f, 0.8f), rng_.range(-0.8f, 0.8f), rng_.range(1.5f, 2.5f)});
                }
                break;
            }
            case Ev::Wave:
                waveBanner_ = 2.2f;
                bannerWave_ = e.kind;
                if (!std::strcmp(note_, "WAVE CLEAR")) noteTime_ = 0;  // (the next wave's banner takes its place)
                break;
            case Ev::Crate:
                fx_.smoke(simPos(e.x, e.y, 0.5f), 1.0f, 1.0f, {0, 0, 1.0f});
                sound(ev_[sPodSlam], at, 0.6f);
                break;
            case Ev::Drop:  // the squad's pod comes down (2 s, Landing): its shriek (the squad is in it) and a streak onto its spot
                mixer_.post(ev_[sPodFall], 0, 1);
                fx_.comet(simPos(e.x, e.y, 45.0f), simPos(e.x, e.y, 0.6f), 2.0f, {1.0f, 0.75f, 0.4f}, 2.2f);
                break;
            case Ev::Landing:
                sound(ev_[sPodSlam], at, 1);
                sound(ev_[sPodHatch], at, 0.8f);
                fx_.explosion(simPos(e.x, e.y, 0.3f), 1.2f);
                fx_.stampScorch(simPos(e.x, e.y), 4.8f);
                shake(0.5f, at);
                haptic(0.7f);
                break;
            case Ev::Swap: {  // the other gun out: a flash in the seat's colour at the hands; the HUD's weapon panel pops
                if (e.seat >= 4) break;
                const Player& p = g_world.player(e.seat);
                const float a = angleRad(p.aim);
                const V3 hand = simPos(p.x, p.y, 1.15f) + V3{std::cos(a), std::sin(a), 0} * 0.45f;
                fx_.glow(hand, 0.9f, seat_[e.seat], 0.18f);
                fx_.sparks(hand, 6, seat_[e.seat], 3.0f);
                sound(ev_[sSwap], hand, e.seat == localSeat_ ? 1.0f : 0.7f, e.seat);
                if (e.seat == localSeat_) pops_.swap = 1;
                break;
            }
            case Ev::PodWarn:  // LAST CALL, RUSH: the pod is coming: its site rings gold, the radio; its fall (viewChanges) before it lands
                fx_.ring(simPos(e.x, e.y, 0.1f), 9.0f, kGold * 0.5f, 0.6f);
                fx_.light(simPos(e.x, e.y, 3.0f), 3.0f, 3.0f, 14.0f, {1.0f, 0.82f, 0.3f}, 0.4f);
                sound(ev_[sPodWarn], camTarget_, 1);
                podLandTick_ = g_world.tickCount() + u32(maxv(1, e.value));
                podSite_ = simPos(e.x, e.y);
                break;
            case Ev::PodLand:  // ... and it lands (its blast hurts what stands there): the squad's pod's own landing
                sound(ev_[sPodSlam], at, 1);
                fx_.explosion(simPos(e.x, e.y, 0.3f), 1.4f);
                fx_.stampScorch(simPos(e.x, e.y), 5.0f);
                fx_.ring(simPos(e.x, e.y, 0.1f), 8.0f, kGreen * 0.5f, 0.5f);
                shake(0.5f, at);
                if (length(at - camTarget_) < 16) haptic(0.7f);
                break;
            default: break;
        }
    }
    if (deaths > 3) sound(ev_[sDeathCrowd], camTarget_, 1);
    viewChanges();
}

// ---------------------------------------------------------------------------------------------------------------- feedback

// A pickup taken (Ev::Pickup, Ev::Powerup): a burst in its colour where it lay, a word over whoever took it, a pop on its
// plate or your HUD (the owner, 2026-11-29: "We are missing a lot of visual effects for various things like ammo pickups")
void Game::pickupTaken(const Event& e) {
    const int s = e.seat < players_ ? int(e.seat) : -1;
    const Player* p = s >= 0 ? &g_world.player(s) : nullptr;
    const V3 where = simPos(e.x, e.y, 0.1f);
    const V3 head = p ? simPos(p->x, p->y, 1.7f) : simPos(e.x, e.y, 1.7f);
    const bool mine = s == localSeat_;
    char t[24] = {};
    V3 col = kGold;
    if (e.type == Ev::Powerup) {
        col = e.kind < kMaxPowerups ? g_puColor[e.kind] : V3{1, 1, 1};
        upperCopy(t, sizeof t, textf("powerups.%d.name", e.kind));
    } else {
        switch (PickKind(e.kind)) {
            case PickKind::Scrap: {  // (many: a glint into the hero, the counter's pop and one word that adds up)
                if (p) fx_.sparks(simPos(p->x, p->y, 1.0f), 2, kGold, 2.5f);
                if (!mine) return;
                for (int i = 0; i < labelCount_; ++i) {
                    Label& l = labels_[i];
                    if (l.kind != 1 || l.age > 0.45f) continue;
                    l.value += int(e.value);
                    l.age = 0;
                    l.pos = head;
                    std::snprintf(l.text, sizeof l.text, "+%d", l.value);
                    return;
                }
                std::snprintf(t, sizeof t, "+%d", int(e.value));
                label(head, kGold, t, 1);
                labels_[labelCount_ - 1].value = int(e.value);
                return;
            }
            case PickKind::Health: {
                col = kGreen;
                const i32 got = p ? p->health - seen_.health[s] : 0;
                if (got >= kHp / 2) std::snprintf(t, sizeof t, "+%d HP", int((got + kHp / 2) / kHp));
                else std::snprintf(t, sizeof t, "HP FULL");
                if (s >= 0) pops_.heal[s] = 1;
                break;
            }
            case PickKind::Ammo: {
                col = kOrange;
                const bool heavy = p && p->slots[1].def >= 0;
                const i32 got = heavy ? p->slots[1].ammo - seen_.ammo[s] : 0;
                if (got > 0) std::snprintf(t, sizeof t, "+%d AMMO", int(got));
                else std::snprintf(t, sizeof t, heavy ? "AMMO FULL" : "AMMO");
                if (mine) pops_.ammo = 1;
                break;
            }
            case PickKind::Crate: {  // opened: what was in it (its pickups drop beside it)
                const CrateKind ck = CrateKind(e.value);
                col = pickupColor(PickKind::Crate, -1, ck);
                std::snprintf(t, sizeof t, "%s", ck == CrateKind::HeavyAmmo ? "HEAVY AMMO" : ck == CrateKind::Health ? "HEALTH" : ck == CrateKind::Powerup ? "POWER-UP" : "SCRAP");
                fx_.smoke(where + V3{0, 0, 0.4f}, 1.0f, 0.8f, {0, 0, 0.8f});
                break;
            }
            case PickKind::Salvage:  // picked up, or handed in at the pod
                if (e.flags == 1) col = kGreen;
                std::snprintf(t, sizeof t, "%s", e.flags == 1 ? "DELIVERED" : "CRATE");
                break;
            default: return;
        }
    }
    fx_.ring(where, 1.8f, col, 0.3f);
    fx_.sparks(where + V3{0, 0, 0.5f}, 10, col, 4.5f);
    fx_.glow(where + V3{0, 0, 0.5f}, 1.4f, col, 0.18f);
    for (int n = 0; n < 6; ++n)
        fx_.glow(where + V3{rng_.range(-0.3f, 0.3f), rng_.range(-0.3f, 0.3f), rng_.range(0.2f, 1.0f)}, 0.45f, col, 0.6f, V3{0, 0, rng_.range(3.0f, 6.0f)});
    if (t[0]) label(head, col, t);
}

void Game::label(V3 pos, V3 color, const char* text, int kind) {
    if (labelCount_ >= kMaxLabels) {  // full: the oldest goes
        int oldest = 0;
        for (int i = 1; i < labelCount_; ++i)
            if (labels_[i].age > labels_[oldest].age) oldest = i;
        labels_[oldest] = labels_[--labelCount_];
    }
    Label& l = labels_[labelCount_++];
    // (the HUD draws in linear light: the effects' colours made linear so the words keep their hue)
    l.pos = pos, l.color = {std::pow(color.x, 2.2f), std::pow(color.y, 2.2f), std::pow(color.z, 2.2f)}, l.age = 0, l.kind = kind, l.value = 0;
    std::snprintf(l.text, sizeof l.text, "%s", text);
}

void Game::note(const char* text, u32 hex, float seconds) {
    std::snprintf(note_, sizeof note_, "%s", text);
    noteHex_ = hex;
    noteTime_ = seconds;
}

// What changed since the last tick that no event tells: a heal, the heavy run dry, a refill, a dash charge or the gadget back,
// the Bubble spent, a hero bled out or extracted, the pay multiplier, a wave cleared, a RUSH gate open, a lamp lit; an enemy
// healing, its bubble gone or back, its weak point open; the pod's fall before it lands; low health's heartbeat. Each with its
// sound (pack S14) where one makes sense, and its look
void Game::viewChanges() {
    Seen& s = seen_;
    const bool first = !s.set;
    s.set = true;
    const u32 now = g_world.tickCount();
    const i32 ticks = !first && now > s.tick ? i32(now - s.tick) : 0;  // (a co-op client sees a snapshot every few ticks)
    const bool fight = g_world.phase() == Phase::Fight || g_world.phase() == Phase::Breather;
    for (int q = 0; q < players_; ++q) {
        const Player& p = g_world.player(q);
        const V3 at = simPos(p.x, p.y);
        const bool mine = q == localSeat_;
        if (!first) {
            if (p.health > s.health[q] && p.state == PState::Standing && s.state[q] == int(PState::Standing)) {
                pops_.heal[q] = 1;
                if (healCd_[q] <= 0) {  // (Triage and a heal pool heal every tick: a few motes a second)
                    healCd_[q] = 0.15f;
                    for (int n = 0; n < 2; ++n)
                        fx_.glow(at + V3{rng_.range(-0.4f, 0.4f), rng_.range(-0.4f, 0.4f), rng_.range(0.5f, 1.4f)}, 0.35f, kGreen, 0.7f, V3{0, 0, 1.6f});
                }
            }
            if (s.active[q] == 1 && p.active == 0 && p.slots[1].ammo <= 0) {  // the heavy ran dry: back to the primary by itself
                fx_.smoke(at + V3{0, 0, 1.1f}, 0.4f, 0.6f, {0, 0, 0.6f});
                fx_.sparks(at + V3{0, 0, 1.1f}, 4, {0.7f, 0.7f, 0.7f}, 2.0f);
                sound(ev_[sHeavyEmpty], at, mine ? 1.0f : 0.6f, q);
                if (mine) pops_.empty = 1.4f;
            }
            if (mine) {
                if (p.slots[1].ammo > s.ammo[q]) pops_.ammo = 1;
                if (p.scrap > s.scrap[q]) pops_.scrap = 1;
                if (p.dashCharges > s.dash[q] && p.state == PState::Standing) {  // a dash charge back: a tick and a little ring at the feet
                    for (int k = s.dash[q]; k < p.dashCharges && k < 4; ++k) pops_.dash[k] = 1;
                    sound(ev_[sDashReady], at, 1);
                    fx_.ring(at + V3{0, 0, 0.06f}, 1.1f, seat_[q] * 0.6f, 0.2f);
                }
                if (s.gadgetCd[q] > 0 && p.gadgetCd == 0) {  // the gadget back: its latch, a ring round the hero, a glint at the hand
                    pops_.gadget = 1;
                    sound(ev_[sGadgetReady], at, 1);
                    if (p.state == PState::Standing) {
                        const float a = angleRad(p.aim);
                        fx_.ring(at + V3{0, 0, 0.08f}, 1.6f, seat_[q] * 0.7f, 0.3f);
                        fx_.glow(at + V3{std::cos(a) * 0.4f, std::sin(a) * 0.4f, 1.2f}, 0.6f, seat_[q], 0.2f);
                    }
                }
            }
            if (s.bubble[q] > 0 && p.bubble == 0) {  // the Bubble's shell spent (or run out)
                fx_.sparks(at + V3{0, 0, 0.9f}, 14, kBlue, 5.0f);
                fx_.ring(at + V3{0, 0, 0.1f}, 2.2f, kBlue, 0.3f);
                sound(ev_[sBubblePop], at, mine ? 1.0f : 0.6f);
            }
            if (PState(s.state[q]) != p.state && p.state == PState::BledOut) {  // bled out: grey smoke where it lay, a fall into static
                fx_.smoke(at + V3{0, 0, 0.5f}, 1.2f, 1.6f, {0, 0, 0.7f});
                fx_.ring(at + V3{0, 0, 0.08f}, 3.0f, {0.35f, 0.35f, 0.35f}, 0.6f);
                sound(ev_[sHeroOut], at, 1);
            }
            if (PState(s.state[q]) != p.state && p.state == PState::Extracted) {  // into the pod: green, up
                fx_.ring(at + V3{0, 0, 0.08f}, 3.0f, kGreen * 0.7f, 0.5f);
                for (int n = 0; n < 10; ++n)
                    fx_.glow(at + V3{rng_.range(-0.5f, 0.5f), rng_.range(-0.5f, 0.5f), rng_.range(0.2f, 2.0f)}, 0.5f, kGreen, 0.8f, V3{0, 0, rng_.range(3.0f, 6.0f)});
                sound(ev_[sHeroExtract], at, mine ? 1.0f : 0.7f);
            }
        }
        // low health (a quarter left, standing, in the fight): a heartbeat about once a second; hud.cpp's red edge beats with it
        if (mine && fight && p.state == PState::Standing && p.health * 4 < p.maxHealth) {
            heartIn_ -= ticks;
            if (heartIn_ <= 0) {
                sound(ev_[sHeartbeat], at, 1);
                heartIn_ = kTicksPerSecond * 19 / 20;
                heartAt_ = time_;
            }
        } else if (mine) {
            heartIn_ = 0;
        }
        s.health[q] = p.health, s.ammo[q] = p.slots[1].ammo, s.scrap[q] = p.scrap, s.bubble[q] = p.bubble;
        s.active[q] = p.active, s.dash[q] = p.dashCharges, s.gadgetCd[q] = p.gadgetCd, s.state[q] = int(p.state);
    }
    // the pay multiplier: its pop and its bar's clock (the simulation's: a step lost each multiplierDecaySeconds without a Sweep);
    // a step lost: two notes down
    const int m = g_world.multiplierStep();
    if (!first && m != s.mult) {
        pops_.mult = 1;
        if (m < s.mult) pops_.multDrop = 1, sound(ev_[sMultDown], camTarget_, 1);
        pops_.multSince = 0;
    } else {
        pops_.multSince += float(ticks) / float(kTicksPerSecond);
    }
    s.mult = m;
    s.tick = now;
    const int ph = int(g_world.phase());
    if (!first && ph == int(Phase::Breather) && s.phase == int(Phase::Fight)) note("WAVE CLEAR", kAccent, 2.0f), sound(ev_[sWaveClear], camTarget_, 1);
    s.phase = ph;
    // LAST CALL, RUSH: 1.2 s before the pod lands, its fall: the shriek and a streak out of the sky onto its site
    if (podLandTick_ && now + u32(kTicksPerSecond * 6 / 5) >= podLandTick_) {
        const float left = maxv(0.2f, float(i32(podLandTick_ - now)) / float(kTicksPerSecond));
        sound(ev_[sPodFall], podSite_, 1);
        fx_.comet(podSite_ + V3{0, 0, 45.0f}, podSite_ + V3{0, 0, 0.6f}, left, {1.0f, 0.75f, 0.4f}, 2.2f);
        podLandTick_ = 0;
    }
    {  // RUSH: the gate open once its kills are in
        i32 gx, gy, need;
        int gi;
        if (g_world.rushGate(gx, gy, gi, need)) {
            int kills = 0;
            for (int q = 0; q < players_; ++q) kills += g_world.player(q).kills;
            const bool open = kills >= need;
            if (!first && gi == s.gate && open && !s.gateOpen) {
                fx_.ring(simPos(gx, gy, 0.1f), 8.0f, kGreen * 0.6f, 0.5f);
                for (int n = 0; n < 10; ++n)
                    fx_.glow(simPos(gx, gy, 0.3f) + V3{rng_.range(-1.5f, 1.5f), rng_.range(-1.5f, 1.5f), 0}, 0.5f, kGreen, 0.9f, V3{0, 0, rng_.range(3.0f, 7.0f)});
                note("GATE OPEN", 0x5BE36A, 1.6f);
                sound(ev_[sGateOpen], camTarget_, 1);
            }
            s.gate = gi, s.gateOpen = open;
        } else {
            s.gate = -1, s.gateOpen = false;
        }
    }
    if (g_world.contract().type == Mission::Blackout) {  // BLACKOUT: a lamp lit flares, its breaker and hum
        const ArenaDef& ar = g_world.arena();
        u32 lamps = 0;
        for (int l = 0; l < ar.lampCount && l < 8; ++l) lamps |= u32(g_world.lampLit(l)) << l;
        for (int l = 0; l < ar.lampCount && l < 8 && !first; ++l)
            if (((lamps & ~s.lamps) >> l) & 1) {
                const V3 c = simPos(ar.lampX[l], ar.lampY[l], 0.1f);
                fx_.ring(c, 5.0f, lampColor_ * 0.6f, 0.5f);
                fx_.light(c + V3{0, 0, 2.5f}, 3.0f, 2.5f, 10.0f, lampColor_, 0.4f);
                for (int n = 0; n < 8; ++n)
                    fx_.glow(c + V3{rng_.range(-0.6f, 0.6f), rng_.range(-0.6f, 0.6f), 0.2f}, 0.45f, lampColor_, 0.8f, V3{0, 0, rng_.range(2.0f, 4.0f)});
                sound(ev_[sLampOn], c, 1);
            }
        s.lamps = lamps;
    }
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = g_world.enemy(i);
        if (e.state == EState::Dead || e.state == EState::Arriving) {
            s.eKind[i] = -1;
            s.eWeak[i] = false;
            continue;
        }
        const EnemyDef& d = g_content.enemies[e.kind];
        const bool weak = (e.state == EState::Stunned && d.weakQ8 > 256) || (e.open > 0 && d.openTimesQ8 > 256);
        if (!first && s.eKind[i] == e.kind) {
            const V3 c = simPos(e.x, e.y);
            const float r = float(e.radius) / kOne, h = height(e);
            if (e.health > s.eHealth[i] && rng_.f01() < 0.35f)  // healing (Regenerating, Vampiric, a Fixer's beam, a heal pool)
                fx_.glow(c + V3{rng_.range(-r, r), rng_.range(-r, r), rng_.range(0.3f, h)}, 0.4f, kGreen, 0.6f, V3{0, 0, 1.5f});
            if (s.eBubble[i] > 0 && e.bubble <= 0) {  // Shielded: its bubble burst
                fx_.sparks(c + V3{0, 0, h * 0.5f}, 16, kBlue, 6.0f);
                fx_.ring(c + V3{0, 0, 0.1f}, r * 2.8f + 0.7f, kBlue, 0.3f);
                sound(ev_[sBubblePop], c, 0.7f);
            } else if (s.eBubble[i] <= 0 && e.bubble > 0) {  // ... and back
                fx_.ring(c + V3{0, 0, 0.1f}, r * 2.8f + 0.7f, kBlue * 0.8f, 0.4f);
            }
            if (weak && !s.eWeak[i]) {  // its weak point just opened: a gold burst and the bell (the ring stays: enemyLooks)
                fx_.ring(c + V3{0, 0, 0.1f}, r * 2.0f + 2.0f, kGold * 0.7f, 0.4f);
                fx_.sparks(c + V3{0, 0, h}, 18, kGold, 6.0f);
                sound(ev_[sWeakOpen], c, 1);
            }
        }
        s.eKind[i] = e.kind, s.eHealth[i] = e.health, s.eBubble[i] = e.bubble, s.eWeak[i] = weak;
    }
}

// An enemy's states that last, each frame (ART_DIRECTION 6: "Burn: flames on it. Shock: arcs"); an elite's gold ring (its bar:
// hud.cpp drawFeedback) and its affixes' marks
void Game::enemyLooks(const Enemy& e, V3 at, bool moving) {
    const EnemyDef& d = g_content.enemies[e.kind];
    const Tuning& tn = g_content.t;
    const float t = time_, r = maxv(0.3f, float(e.radius) / kOne), h = height(e);
    if (e.burnTicks > 0) {
        if (rng_.f01() < 0.5f)
            fx_.flame(at + V3{rng_.range(-r, r) * 0.6f, rng_.range(-r, r) * 0.6f, rng_.range(0.15f, h * 0.6f)}, rng_.range(0.55f, 0.85f) * minv(2.5f, 0.6f + r));
        if (rng_.f01() < 0.05f) fx_.smoke(at + V3{0, 0, h}, 0.3f + r * 0.4f, 1.0f, {0, 0, 1.0f});
    }
    if (e.shockTicks > 0 && rng_.f01() < 0.4f) {
        const V3 a = at + V3{rng_.range(-r, r) * 0.8f, rng_.range(-r, r) * 0.8f, rng_.range(0.2f, h)};
        const float s = minv(1.5f, 0.4f + r * 0.5f);
        fx_.bolt(a, a + V3{rng_.range(-s, s), rng_.range(-s, s), rng_.range(-s, s) * 0.6f}, {0.45f, 0.8f, 1.0f}, false);
    }
    if (e.bubble > 0) {  // Shielded: its bubble (Shock strips it)
        const float br = r * 1.4f + 0.35f;
        fx_.decal("ring", 0, at + V3{0, 0, 0.05f}, br * 2.0f, t * 1.5f, kBlue * 1.8f, 0.5f, true);
        fx_.spot("glow", at + V3{0, 0, h * 0.5f}, br * 2.0f, kBlue * 0.12f, 0.35f);
        if (rng_.f01() < 0.3f) {
            const float a = rng_.range(0.0f, 6.283f), up = rng_.range(0.1f, 1.3f);
            fx_.glow(at + V3{std::cos(a) * br * std::cos(up), std::sin(a) * br * std::cos(up), h * 0.15f + br * std::sin(up)}, 0.3f, kBlue, 0.2f);
        }
    }
    if (e.affixes & kVolatile)  // it goes up when it dies: its core glows and beats
        fx_.spot("glow", at + V3{0, 0, h * 0.5f}, r * 1.8f + 0.4f, kAffix[1] * (0.18f + 0.12f * std::sin(t * 9.0f)), 0.7f);
    if ((e.affixes & kFrenzied) && i64(e.health) * 256 < i64(e.maxHealth) * tn.frenziedBelowQ8 && rng_.f01() < 0.3f)
        fx_.glow(at + V3{rng_.range(-r, r) * 0.7f, rng_.range(-r, r) * 0.7f, rng_.range(0.3f, h)}, 0.3f, kAffix[7], 0.5f, V3{0, 0, 2.2f});
    if (e.affixes & kCommanding)  // its aura: the ring the others are quickened in
        fx_.decal("ring", 0, at + V3{0, 0, 0.04f}, float(tn.commandRange) / kOne * 2.0f, t * 0.3f, kAffix[11] * 0.7f, 0.2f, true);
    if (e.affixes & kMagnetic)  // the ring it bends shots in
        fx_.decal("ring", 0, at + V3{0, 0, 0.04f}, float(tn.magneticRange) / kOne * 2.0f, -t * 0.8f, kAffix[6] * 0.9f, 0.22f, true);
    if ((e.affixes & kSwift) && moving && rng_.f01() < 0.15f) fx_.smoke(at + V3{0, 0, 0.15f}, 0.3f + r * 0.3f, 0.5f, {0, 0, 0.3f});
    if ((e.affixes & kVampiric) && rng_.f01() < 0.08f)
        fx_.glow(at + V3{rng_.range(-r, r) * 0.6f, rng_.range(-r, r) * 0.6f, rng_.range(0.3f, h)}, 0.3f, kAffix[8], 0.6f, V3{0, 0, 0.8f});
    if (e.elite && e.mark == 0 && !d.healthBar)  // an elite (not a boss, not a mark: they have their own)
        fx_.decal("ring", 0, at + V3{0, 0, 0.05f}, r * 2.0f + 1.0f, -t * 1.2f, kGold * 2.2f, 0.65f, true);
    const u16 marks = u16(e.affixes & 0x0FFF);
    if (marks) {  // a pip an affix, circling over it
        int n = 0, count = 0;
        for (int b = 0; b < 12; ++b) count += (marks >> b) & 1;
        for (int b = 0; b < 12; ++b) {
            if (!((marks >> b) & 1)) continue;
            const float a = t * 1.8f + float(n++) * 6.283f / float(count);
            fx_.spot("glow", at + V3{std::cos(a) * (r * 0.5f + 0.3f), std::sin(a) * (r * 0.5f + 0.3f), h + 0.4f}, 0.34f, kAffix[b], 0.95f);
        }
    }
    const bool open = e.open > 0 && d.openTimesQ8 > 256;
    if (e.state == EState::Stunned)  // dazed: three sparks circling over it
        for (int k = 0; k < 3; ++k) {
            const float a = t * 5.0f + float(k) * 2.094f;
            fx_.spot("glow", at + V3{std::cos(a) * (r * 0.5f + 0.25f), std::sin(a) * (r * 0.5f + 0.25f), h + 0.2f}, 0.3f, kDaze, 0.9f);
        }
    if ((e.state == EState::Stunned && d.weakQ8 > 256) || open) {  // its weak point open: gold, shoot it now
        fx_.decal("ring", 0, at + V3{0, 0, 0.06f}, r * 2.6f, t * 3.0f, kGold * (2.0f + std::sin(t * 10.0f)), 0.7f, true);
        fx_.light(at + V3{0, 0, h}, 1.5f, 1.0f, 4.0f + r, {1.0f, 0.82f, 0.35f}, 0);
    }
}

// A hero's states that last, each frame: a dash's trail, dazed (a baton), acid eating at it, DOUBLE TIME, DEAD AIR
void Game::heroLooks(const Player& p, int s, V3 at) {
    if (p.state != PState::Standing) return;
    const float t = time_;
    if (p.dashTicks > 0)
        for (int k = 0; k < 2; ++k)
            fx_.glow(at + V3{rng_.range(-0.25f, 0.25f), rng_.range(-0.25f, 0.25f), rng_.range(0.4f, 1.5f)}, 0.55f, seat_[s] * 0.8f, 0.22f);
    if (p.stagger > 0)
        for (int k = 0; k < 3; ++k) {
            const float a = t * 6.0f + float(k) * 2.094f;
            fx_.spot("glow", at + V3{std::cos(a) * 0.45f, std::sin(a) * 0.45f, 2.15f}, 0.3f, kDaze, 0.9f);
        }
    if (p.corrode > 0 && rng_.f01() < 0.25f)  // green drops
        fx_.glow(at + V3{rng_.range(-0.35f, 0.35f), rng_.range(-0.35f, 0.35f), rng_.range(0.8f, 1.6f)}, 0.22f, {0.62f, 1.0f, 0.18f}, 0.5f, V3{0, 0, -2.0f});
    if (p.powerTicks[0] > 0) {  // DOUBLE TIME: its orange at the feet, sparks coming off
        fx_.decal("ring", 0, at + V3{0, 0, 0.03f}, 1.9f + 0.15f * std::sin(t * 12.0f), t * 4.0f, kOrange * 2.2f, 0.6f, true);
        if (rng_.f01() < 0.2f)
            fx_.glow(at + V3{rng_.range(-0.4f, 0.4f), rng_.range(-0.4f, 0.4f), rng_.range(0.3f, 1.4f)}, 0.3f, kOrange, 0.4f, V3{0, 0, 1.5f});
    }
    if (p.otTicks > 0 && g_content.heroes[p.hero].overtime == OvertimeKind::DeadAir) {  // unseen: a pale shimmer where it is
        fx_.decal("glow", 0, at + V3{0, 0, 0.04f}, 2.4f, 0, V3{0.75f, 0.85f, 1.0f} * 0.6f, 0.3f, true);
        if (rng_.f01() < 0.35f)
            fx_.glow(at + V3{rng_.range(-0.5f, 0.5f), rng_.range(-0.5f, 0.5f), rng_.range(0.3f, 1.9f)}, 0.4f, {0.8f, 0.9f, 1.0f}, 0.3f);
    }
}

// ---------------------------------------------------------------------------------------------------------------- the frame

void Game::syncActors(float alpha, float dt) {
    auto lerpPos = [&](i32 px, i32 py, i32 x, i32 y, float z) {
        return simPos(px, py, z) + (simPos(x, y, z) - simPos(px, py, z)) * alpha;
    };
    // pickups first: a taken one leaves at once (the swap changes the indices below)
    for (int i = scene_.count() - 1; i >= 0; --i) {
        const Actor& a = scene_.actor(i);
        if (a.tag < 0 || a.tag / 1024 != kTagPickup) continue;
        const Pickup& p = g_world.pickup(a.tag % 1024);
        if (p.kind == PickKind::None || p.kind == PickKind::Scrap || int(p.gen) != a.lastState) {
            if (a.life < 0.6f) {  // it ran out (one taken leaves with its burst: pickupTaken)
                fx_.smoke(a.pos + V3{0, 0, 0.4f}, 0.7f, 0.7f, {0, 0, 0.8f});
                fx_.sparks(a.pos + V3{0, 0, 0.4f}, 6, {0.8f, 0.8f, 0.8f}, 2.5f);
            }
            scene_.remove(i);
        }
    }
    int enemyActor[kMaxEnemies];
    int pickupActor[kMaxPickups];
    for (int& x : enemyActor) x = -1;
    for (int& x : pickupActor) x = -1;
    for (int& x : heroActor_) x = -1;
    for (int i = 0; i < scene_.count(); ++i) {
        const Actor& a = scene_.actor(i);
        if (a.tag < 0 || !a.alive) continue;
        const int kind = a.tag / 1024, idx = a.tag % 1024;
        if (kind == kTagHero) heroActor_[idx] = i;
        else if (kind == kTagEnemy) enemyActor[idx] = i;
        else if (kind == kTagPickup) pickupActor[idx] = i;
    }
    // heroes
    for (int s = 0; s < players_; ++s) {
        const Player& p = g_world.player(s);
        if (p.state == PState::Out || p.state == PState::BledOut || p.state == PState::Extracted) continue;
        if (heroActor_[s] < 0) {
            Actor* a = scene_.add("hero", simPos(p.x, p.y), angleRad(p.body));
            if (!a) continue;
            a->tag = tagOf(kTagHero, s);
            a->seat = s;
            a->stride = kStrideRun;
            heroActor_[s] = scene_.count() - 1;
        }
        Actor& a = scene_.actor(heroActor_[s]);
        a.pos = lerpPos(p.px, p.py, p.x, p.y, 0);
        a.aim = angleRad(p.aim);
        a.speed = p.state == PState::Down ? 0 : length(V3{float(p.vx), float(p.vy), 0}) * 60.0f / kOne;
        if (p.dashTicks > 0) a.speed = 12;
        // The legs (the owner, 2026-11-27: "legs do not backpedal or strafe. make sure hip angles make sense"): by the run's
        // angle to the aim, within 50 degrees a forward run, past 130 a backpedal (the legs face the aim's way, the run
        // behind them), between them a side shuffle with the legs square to the aim; 8 degrees of hysteresis between them.
        // So the hips never twist much past 50 degrees and the chest always faces the gun. Standing, the legs stay put
        // until the twist passes 55 degrees, then step round toward the aim.
        auto wrap = [](float r) {
            while (r > kPi) r -= 2 * kPi;
            while (r < -kPi) r += 2 * kPi;
            return r;
        };
        const SceneMesh& hm = scene_.meshAt(a.mesh);
        const bool legs = hm.clipBack >= 0 && hm.clipStrafeL >= 0 && hm.clipStrafeR >= 0 && p.state != PState::Down;
        if (a.loco < 0) a.legYaw = angleRad(p.body);
        int clip = hm.clipIdle;
        float want = a.legYaw;
        if (legs && a.speed > 0.3f) {
            const float move = angleRad(p.body), rel = wrap(move - a.aim), ar = std::fabs(rel);
            const float fwd = 0.87f, back = 2.27f, hy = 0.14f;
            int sec = a.sector;
            if (sec == 0 && ar > fwd + hy) sec = ar >= back ? 1 : 2;
            else if (sec == 1 && ar < back - hy) sec = ar <= fwd ? 0 : 2;
            else if (sec == 2 && (ar < fwd - hy || ar > back + hy)) sec = ar < fwd - hy ? 0 : 1;
            a.sector = sec;
            if (sec == 0) want = move, clip = hm.clipRun, a.stride = kStrideRun;
            else if (sec == 1) want = move + kPi, clip = hm.clipBack, a.stride = kStrideBack;
            else want = move - (rel > 0 ? 0.5f : -0.5f) * kPi, clip = rel > 0 ? hm.clipStrafeL : hm.clipStrafeR, a.stride = kStrideStep;
        } else if (legs) {
            a.sector = 0;
            const float tw = wrap(a.aim - a.legYaw);
            if (std::fabs(tw) > 0.96f) want = a.legYaw + tw;  // step round (below at most 7 rad a second)
        } else {
            // (a pack without the hero's back and strafe clips: the legs face the run, the old way)
            clip = a.speed > 0.3f ? hm.clipRun : hm.clipIdle;
            want = a.aim + clampv(wrap(angleRad(p.body) - a.aim), -1.3f, 1.3f);
        }
        const float step = (a.speed > 0.3f ? 14.0f : 7.0f) * maxv(dt, 1.0f / 240.0f);
        const float dl = wrap(want - a.legYaw);
        a.legYaw = wrap(a.legYaw + clampv(dl, -step, step));
        a.yaw = a.legYaw;
        if (clip >= 0 && clip != a.loco) a.locoPrev = a.loco, a.loco = clip, a.locoFade = a.locoPrev >= 0 ? 0.0f : 1.0f;
        const int def = p.slots[p.active].def;
        a.weapon = def >= 0 ? g_wv[def].mesh : -1;
        if (p.slots[p.active].firing && def >= 0 && g_content.weapons[def].pattern == Pattern::SpinUp) a.spin += 0.5f;
        else if (def >= 0 && g_content.weapons[def].pattern == Pattern::SpinUp && p.slots[p.active].spin > 0) a.spin += 0.2f;
        a.z = p.state == PState::Dropping ? 0 : 0;
        a.flash = maxv(a.flash, p.hurtFlash > 8 ? 0.6f : 0.0f);
    }
    // enemies
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = g_world.enemy(i);
        if (e.state == EState::Dead) continue;
        const EnemyView& v = g_evw[e.kind];
        if (enemyActor[i] < 0) {
            if (v.mesh < 0) continue;
            Actor* a = scene_.add(scene_.meshAt(v.mesh).name, simPos(e.x, e.y), angleRad(e.yaw), float(e.scaleQ8) / 256.0f);
            if (!a) continue;
            a->tag = tagOf(kTagEnemy, i);
            a->stride = g_content.enemies[e.kind].large ? 3.6f : 1.4f;
            enemyActor[i] = scene_.count() - 1;
        }
        Actor& a = scene_.actor(enemyActor[i]);
        a.pos = lerpPos(e.px, e.py, e.x, e.y, 0);
        a.z = float(e.z) / kOne;
        a.scale = float(e.scaleQ8) / 256.0f;  // (a Barnacle grows)
        if (g_content.enemies[e.kind].revealDist > 0) {
            // a Stalker out of sight: only a shimmer where it is (the same rule as the simulation's: within revealDist of
            // a hero, or just hit; a co-op client has no burn or shock ticks, so those show it only on the host)
            bool seen = e.flash > 0 || e.state == EState::Attacking || e.state == EState::Windup;
            for (int s = 0; s < players_ && !seen; ++s)
                seen = g_world.player(s).state == PState::Standing &&
                       within(g_world.player(s).x, g_world.player(s).y, e.x, e.y, g_content.enemies[e.kind].revealDist);
            if (!seen) {
                a.scale = 0.001f;
                if (rng_.f01() < 0.3f) fx_.glow(a.pos + V3{rng_.range(-0.4f, 0.4f), rng_.range(-0.4f, 0.4f), rng_.range(0.4f, 1.1f)}, 0.35f, {0.6f, 0.75f, 0.7f}, 0.12f);
            }
        }
        if (e.state == EState::Arriving && e.arrival == 0) a.z = -0.9f * float(e.timer) / 24.0f;  // out of its burrow
        a.yaw = a.aim = angleRad(e.yaw);
        const bool moving = e.state == EState::Moving || e.state == EState::Charging;
        a.speed = moving ? float(e.speed) * 60.0f / kOne * (e.state == EState::Charging ? 3.0f : 1.0f) : 0;
        if (e.flash > 0 && a.flashWait <= 0) a.flash = 1, a.flashWait = 0.12f;  // at most one flash in 0.12 s
        if (g_content.enemies[e.kind].hatchKind >= 0 && e.hatchTotal > 0) {  // an Egg Cluster: it beats faster as its clock runs out
            const float prog = 1.0f - float(e.hatchIn) / float(e.hatchTotal);
            a.eggPhase += (0.8f + 4.0f * prog) * maxv(dt, 0.0f);
            const float b = std::pow(maxv(0.0f, std::sin(a.eggPhase * 2.0f * kPi)), 4.0f);
            a.scale *= 1.0f + (0.04f + 0.1f * prog) * b;
            if (prog > 0.75f && b > 0.9f && rng_.f01() < 0.2f) fx_.glow(a.pos + V3{0, 0, 0.6f}, 0.5f, faction_, 0.15f);
        }
        const int look = int(e.state) + (e.parry > 0 ? 16 : 0);  // (a parry holds its guard: the special clip)
        if (look != a.lastState) {
            const SceneMesh& m = scene_.meshAt(a.mesh);
            if (e.state == EState::Windup && g_content.enemies[e.kind].cloneCount > 0 && m.clipSpecial >= 0)
                a.act = (e.affixes & kClone) ? m.clipIdle : m.clipSpecial, a.actTime = 0;  // the Mirage's glint: the real one's
            else if (e.state == EState::Windup || e.state == EState::Swelling || e.state == EState::Leaping)
                a.act = m.clipWindup >= 0 ? m.clipWindup : m.clipAttack, a.actTime = 0;
            else if (e.state == EState::Attacking) a.act = m.clipAttack, a.actTime = 0;
            else if (e.state == EState::Stunned && m.clipSpecial >= 0) a.act = m.clipSpecial, a.actTime = 0;  // stuck: the weak point open
            if (e.parry > 0 && m.clipSpecial >= 0) a.act = m.clipSpecial, a.actTime = 0;  // blades (claws) up
            a.lastState = look;
        }
        if (a.scale > 0.01f) enemyLooks(e, a.pos + V3{0, 0, a.z}, moving);  // (not a Stalker out of sight)
    }
    // the dead whose death came with no event (a restart): gone without parts
    for (int i = scene_.count() - 1; i >= 0; --i) {
        Actor& a = scene_.actor(i);
        if (a.tag >= 0 && a.tag / 1024 == kTagEnemy && g_world.enemy(a.tag % 1024).state == EState::Dead) scene_.kill(a, {0, 0, 1});
    }
    // pickups with a mesh (scrap is a glint, drawn by drawZones). ART_DIRECTION 6: each a light pillar in its colour, seen
    // from across the arena, a ring turning under it and (near the camera) its light, look.json effectLights.pickupPillar;
    // in its last 4 s it blinks, faster in the last 1.5; a new one pops up in its colour
    int lit = 0;
    for (int i = 0; i < kMaxPickups; ++i) {
        const Pickup& p = g_world.pickup(i);
        if (p.kind == PickKind::None || p.kind == PickKind::Scrap) continue;
        const char* mesh = p.kind == PickKind::Health ? "health_pack" : p.kind == PickKind::Ammo ? "heavy_ammo"
                         : p.kind == PickKind::Crate || p.kind == PickKind::Salvage ? "crate" : "powerup";  // (SALVAGE's crate: a crate)
        const V3 col = pickupColor(p.kind, p.powerup, p.crate);
        if (pickupActor[i] < 0) {
            Actor* a = scene_.add(mesh, simPos(p.x, p.y), 0);
            if (!a) continue;
            a->tag = tagOf(kTagPickup, i);
            a->lastState = p.gen;
            pickupActor[i] = scene_.count() - 1;
            if (g_world.contractTicks() > kTicksPerSecond) {
                fx_.ring(simPos(p.x, p.y, 0.08f), 1.6f, col, 0.3f);
                fx_.sparks(simPos(p.x, p.y, 0.5f), 6, col, 3.0f);
                if (p.kind != PickKind::Crate && p.kind != PickKind::Salvage) sound(ev_[sPickupDrop], simPos(p.x, p.y), 1);  // (a crate: its slam)
            }
        }
        Actor& a = scene_.actor(pickupActor[i]);
        const bool spin = p.kind != PickKind::Crate && p.kind != PickKind::Salvage;
        a.pos = simPos(p.x, p.y);
        a.z = spin ? 0.25f + 0.12f * std::sin(time_ * 3.0f + float(i)) : 0;
        if (spin) a.yaw = a.aim = time_ * 1.8f + float(i);
        const float left = float(p.ticks) / float(kTicksPerSecond);
        const bool on = p.kind == PickKind::Salvage || left > 4.0f || std::sin(time_ * (left > 1.5f ? 12.0f : 24.0f)) > -0.3f;
        a.life = left;
        a.scale = on ? 1.0f : 0.001f;
        const V3 g = simPos(p.x, p.y, 0.04f);
        const float k = on ? 1.0f : 0.3f, tall = p.kind == PickKind::Health || p.kind == PickKind::Ammo ? 3.0f : 4.5f;
        fx_.standing("pillar", g, 0.6f, tall, col * (0.6f * k), 0.4f);
        fx_.decal("ring", 0, g, 1.4f, time_ * 1.5f + float(i), col * (2.2f * k), 0.6f, true);
        fx_.decal("glow", 0, g, 1.8f, 0, col * (0.7f * k), 0.35f, true);
        if (lit < 6 && length(g - camTarget_) < 20.0f)
            fx_.light(g + V3{0, 0, 1.0f}, pickupLight_[0] * k, pickupLight_[1], pickupLight_[2], col, 0), ++lit;
    }
}

void Game::hazardsFrame() {
    // The arena's hazards between their events (sim/hazards.cpp). PLACEHOLDER: their looks are the planner's; the effect
    // atlas's discs, rings and glows stand in, and point lights for a lamp's cone (the renderer has no spot lights).
    const ArenaDef& ar = g_world.arena();
    const u32 mask = g_world.hazardMask();
    const i32 fight = g_world.contractTicks();
    storm_ = 0;
    bool cave = false, capsChanged = false;
    u32 doors = 0;
    for (int i = 0; i < ar.hazardCount; ++i) {
        const HazardDef& h = ar.hazards[i];
        const V3 p = simPos(h.x, h.y, 0.06f);
        const float r = float(h.a) / kOne;
        const bool on = (mask >> i) & 1;
        switch (Hz(h.kind)) {
            case Hz::Dark:  // a storm or blizzard on the contract's clock, in and out over 2 s; a dark with no clock is a cave
                if (h.every <= 0) cave = true;
                else if (h.lasts > 0 && fight % h.every < h.lasts) {
                    const i32 at = fight % h.every;
                    storm_ = maxv(storm_, minv(1.0f, float(minv(at, h.lasts - at)) / float(2 * kTicksPerSecond)));
                }
                break;
            case Hz::Magnet:
                fx_.decal("ring", 0, p, r * 2, on ? time_ * 2.0f : 0.0f, V3{0.4f, 0.7f, 1.0f} * (on ? 2.5f : 0.6f), on ? 0.5f : 0.2f, true);
                if (on) fx_.light(simPos(h.x, h.y, 2.0f), 1.5f, 2.0f, r, {0.4f, 0.7f, 1.0f}, 0);
                break;
            case Hz::ThinIce:
                fx_.decal("ring", 0, p, r * 2, 0, V3{0.7f, 0.9f, 1.0f} * (on ? 0.2f : 0.9f), 0.35f, true);
                if (on) fx_.decal("telegraph_disc", 0, p, r * 2, 0, V3{0.02f, 0.05f, 0.08f}, 0.85f, false);
                break;
            case Hz::HealPool:
                fx_.decal("glow", 0, p, r * 2.2f, 0, V3{0.3f, 1.0f, 0.5f} * 0.8f, 0.3f, true);
                break;
            case Hz::FlameStack:  // the planner's: lit, a ring of fire `radius` wide, 1.5 m high (fire glows stand in)
                if (!on) break;
                for (int k = 0; k < 3; ++k) {
                    const float a = rng_.range(0.0f, 6.283f), d = r * std::sqrt(rng_.f01());
                    fx_.glow(p + V3{std::cos(a) * d, std::sin(a) * d, rng_.range(0.2f, 1.5f)}, 1.0f, {1.0f, 0.5f, 0.12f}, 0.4f);
                }
                fx_.light(simPos(h.x, h.y, 1.5f), 1.5f, 1.5f, r * 2.5f, {1.0f, 0.5f, 0.15f}, 0);
                break;
            case Hz::WaveLane: {  // the planner's: a white band 2 m deep moving up the lane
                const i32 at = (fight + g_world.hazardOffset(i)) % maxv(1, h.every);
                if (at >= h.lasts) break;
                const bool alongY = h.region == 2 || h.region == -2;
                const float sign = h.region < 0 ? -1.0f : 1.0f, len = float(h.b) / kOne, wide = float(h.a) / kOne;
                const float front = (-len * 0.5f + len * float(at) / float(maxv(1, h.lasts))) * sign;
                const V3 c = simPos(h.x, h.y, 0.08f) + (alongY ? V3{0, front - sign, 0} : V3{front - sign, 0, 0});
                fx_.decalRect("telegraph_line", c, alongY ? wide : 2.0f, alongY ? 2.0f : wide, 0, V3{1, 1, 1} * 1.2f, 0.8f, true);
                break;
            }
            case Hz::LaserGrid: {  // world 10: on, a curtain of red beams across its way; in its last 0.6 s off, a flicker
                if (h.stage > g_world.bossStage()) break;
                const i32 every = maxv(1, h.every), at = (fight + g_world.hazardOffset(i)) % every;
                const bool warn = !on && h.warn > 0 && at >= every - h.warn;
                const float k = on ? 1.0f : (warn && std::sin(time_ * 45.0f) > 0.0f ? 0.3f : 0.0f);
                if (k <= 0) break;
                const bool alongX = h.a > h.b;
                const float len = float(alongX ? h.a : h.b) / kOne;
                fx_.decalRect("telegraph_line", p, alongX ? len : 0.3f, alongX ? 0.3f : len, 0, V3{1.0f, 0.15f, 0.3f} * (3.5f * k), 0.9f, true);
                for (int n = 0; n < (on ? 4 : 1); ++n) {
                    const float t = rng_.range(-0.5f, 0.5f) * len;
                    const float z = n % 3 == 0 ? 0.35f : (n % 3 == 1 ? 0.8f : 1.25f);
                    fx_.glow(p + (alongX ? V3{t, 0, z} : V3{0, t, z}), 0.35f, {1.0f, 0.2f, 0.35f}, 0.06f);
                }
                if (on) fx_.light(p + V3{0, 0, 0.9f}, 1.0f, 0.9f, len * 0.6f + 2.0f, {1.0f, 0.2f, 0.35f}, 0);
                break;
            }
            case Hz::Turret: {  // world 10: its sight on what it aims at, red (security's) or blue (turned to the squad)
                if (h.stage > g_world.bossStage()) break;
                const V3 col = on ? V3{0.35f, 0.75f, 1.0f} : V3{1.0f, 0.22f, 0.35f};
                fx_.light(simPos(h.x, h.y, 1.1f), 0.7f, 1.1f, 3.0f, col, 0);
                i64 best = sq64(h.a);
                i32 tx = 0, ty = 0;
                bool got = false;
                for (int s = 0; s < players_ && !on; ++s) {
                    const Player& pl = g_world.player(s);
                    const i64 d2 = dist2(pl.x, pl.y, h.x, h.y);
                    if (pl.state == PState::Standing && d2 < best) best = d2, tx = pl.x, ty = pl.y, got = true;
                }
                for (int j = 0; j < kMaxEnemies && on; ++j) {
                    const Enemy& en = g_world.enemy(j);
                    const i64 d2 = dist2(en.x, en.y, h.x, h.y);
                    if (en.state != EState::Dead && en.state != EState::Arriving && d2 < best) best = d2, tx = en.x, ty = en.y, got = true;
                }
                if (!got) break;
                const V3 a = simPos(h.x, h.y, 0.08f), b = simPos(tx, ty, 0.08f);
                const float len = length(b - a), ang = std::atan2(b.y - a.y, b.x - a.x);
                fx_.decalRect("telegraph_line", (a + b) * 0.5f, 0.07f, len, ang - kPi * 0.5f, col * 2.5f, 0.55f, true);
                break;
            }
            case Hz::LowGravity:  // world 10: specks hang in the air over it, near the camera; its edge, a faint ring
                if (h.stage > g_world.bossStage()) break;
                for (int n = 0; n < 2; ++n) {
                    const V3 q = camTarget_ + V3{rng_.range(-14.0f, 14.0f), rng_.range(-9.0f, 9.0f), 0};
                    if (g_world.lowGravityQ8(i32(q.x * kOne), i32(q.y * kOne)) > 0)
                        fx_.glow(q + V3{0, 0, rng_.range(0.1f, 1.8f)}, 0.12f, {0.75f, 0.85f, 1.0f}, 0.9f);
                }
                if (r > 0 && r < 20) fx_.decal("ring", 0, p, r * 2, time_ * 0.2f, V3{0.6f, 0.8f, 1.0f} * 0.9f, 0.25f, true);
                break;
            case Hz::ChainExplosive:
            case Hz::BreakableWall:
            case Hz::ExplodingProp:
            case Hz::Reflector:  // (a broken crystal, shard cover or a car gone up leaves the props too)
                if (h.kind == u8(Hz::BreakableWall) && (h.flags & 128) && on) {  // world 10: a window venting: the air streams out, the alarm
                    const V3 hole = simPos(h.x, h.y, 1.2f);
                    const float reach = maxv(2.5f, float(h.reach) / kOne);
                    for (int n = 0; n < 3; ++n) {
                        const float a = rng_.range(0.0f, 6.283f), d = rng_.range(2.0f, reach);
                        const V3 q = hole + V3{std::cos(a) * d, std::sin(a) * d, rng_.range(-0.8f, 0.8f)};
                        fx_.smoke(q, rng_.range(0.15f, 0.35f), 0.45f, (hole - q) * (rng_.range(6.0f, 12.0f) / d));
                    }
                    fx_.light(hole + V3{0, 0, 1.0f}, 1.2f + 0.8f * std::sin(time_ * 8.0f), 2.2f, 10.0f, {1.0f, 0.18f, 0.35f}, 0);
                }
                capsChanged |= on != (((capsSeen_ >> i) & 1) != 0);
                break;
            case Hz::RhythmDoor:  // a sphincter's flesh is there only while it is shut
                doors |= 1u << i;
                capsChanged |= !on != (((capsSeen_ >> i) & 1) != 0);
                break;
            case Hz::Acid:  // acid: now and then a bubble comes up through it near the squad
                for (int k = 0; k < 2; ++k) {
                    const V3 q = camTarget_ + V3{rng_.range(-14.0f, 14.0f), rng_.range(-9.0f, 9.0f), 0};
                    const HazardDef* g = g_world.groundHazard(i32(q.x * kOne), i32(q.y * kOne));
                    if (g == &h && rng_.f01() < 0.5f) fx_.glow(q + V3{0, 0, 0.05f}, rng_.range(0.12f, 0.3f), {0.7f, 1.0f, 0.25f}, 0.4f);
                }
                break;
            case Hz::Gust:  // PLACEHOLDER look: sand streaming downwind past the camera's spot while it blows
                if (!on) break;
                for (int k = 0; k < 4; ++k) {
                    const bool alongY = h.region == 2 || h.region == -2;
                    const float sgn = h.region < 0 ? -1.0f : 1.0f;
                    const V3 w = alongY ? V3{0, sgn, 0} : V3{sgn, 0, 0};
                    const V3 p0 = camTarget_ + V3{rng_.range(-16.0f, 16.0f), rng_.range(-10.0f, 10.0f), rng_.range(0.2f, 2.0f)};
                    fx_.smoke(p0, rng_.range(0.3f, 0.7f), 0.6f, w * rng_.range(9.0f, 14.0f));
                }
                break;
            default: break;
        }
    }
    // a Creeper's vine round the hero it holds (PLACEHOLDER look: a green line and a few leaves)
    for (int s = 0; s < players_; ++s) {
        const Player& p = g_world.player(s);
        if (p.held <= 0 || p.heldBy < 0 || p.heldBy >= kMaxEnemies) continue;
        const Enemy& c = g_world.enemy(p.heldBy);
        if (c.state == EState::Dead) continue;
        if (p.gripped) {  // world 10: in an HR Mech's claw (carried there by the simulation): sparks where it grips
            if (rng_.f01() < 0.3f) fx_.sparks(simPos(p.x, p.y, 1.0f), 3, {1.0f, 0.8f, 0.4f}, 3.0f);
            continue;
        }
        const V3 a = simPos(c.x, c.y, 0.9f), b = simPos(p.x, p.y, 0.6f);
        const float len = length(b - a), ang = std::atan2(b.y - a.y, b.x - a.x);
        fx_.decalRect("telegraph_line", (a + b) * 0.5f, 0.35f, len, ang - kPi * 0.5f, V3{0.25f, 0.7f, 0.2f} * 1.4f, 0.9f, false);
        if (rng_.f01() < 0.2f) fx_.glow(a + (b - a) * rng_.f01(), 0.4f, {0.4f, 0.9f, 0.3f}, 0.2f);
    }
    // Facet's beams: each frame from its place, facing and the pillars (the same trace as the simulation's)
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& en = g_world.enemy(i);
        const EnemyDef& d = g_content.enemies[en.kind];
        if (en.state == EState::Dead || en.state == EState::Arriving || en.state == EState::Stunned || d.phaseBeams[0] == 0) continue;
        const AttackDef* bm = nullptr;
        for (int k = 0; k < d.attackCount; ++k)
            if (d.attacks[k].verb == Atk::Beam && d.attacks[k].endless) bm = &d.attacks[k];
        if (!bm) continue;
        int ph = 0;
        for (int k = 0; k < d.phaseCount; ++k)
            if (i64(en.health) * 256 <= i64(en.maxHealth) * d.phaseBelowQ8[k]) ph = k;
        const int beams = maxv(1, int(d.phaseBeams[ph]));
        const i32 step = degToA(60);
        for (int b = 0; b < beams; ++b) {
            BeamSeg seg[8];
            const int n = g_world.traceBeam(en.x, en.y, u16(i32(en.yaw) + (b * 2 - (beams - 1)) * step / 2), bm->range, bm->bounces, i, true,
                                            seg, 8, nullptr);
            for (int k = 0; k < n; ++k) {
                const V3 a = simPos(seg[k].x0, seg[k].y0, 0.1f), c = simPos(seg[k].x1, seg[k].y1, 0.1f);
                const float len = length(c - a), ang = std::atan2(c.y - a.y, c.x - a.x);
                if (len < 0.05f) continue;
                fx_.decalRect("telegraph_line", (a + c) * 0.5f, float(bm->width) / kOne * 1.4f, len, ang - kPi * 0.5f, V3{1.0f, 0.95f, 1.0f} * 3.0f,
                              0.9f, true);
                if (rng_.f01() < 0.5f) fx_.glow(a + (c - a) * rng_.f01() + V3{0, 0, 1.0f}, 0.7f, {0.9f, 0.85f, 1.0f}, 0.15f);
                if (k > 0) fx_.glow(a + V3{0, 0, 1.2f}, 1.4f, {1.0f, 0.95f, 1.0f}, 0.06f);  // where it bent
            }
        }
        fx_.light(simPos(en.x, en.y, 2.5f), 1.5f, 2.5f, 12.0f, {0.9f, 0.85f, 1.0f}, 0);
    }
    // inside a Sporeling's cloud the local hero sees about heroViewMetres (PLACEHOLDER: fog x6 and the vignette +0.5)
    const Player& me = g_world.player(localSeat_);
    cloud_ = 0;
    for (int zi = 0; zi < kMaxZones; ++zi) {
        const Zone& z = g_world.zone(zi);
        if (z.kind == ZoneKind::Cloud && within(me.x, me.y, z.x, z.y, z.radius))
            cloud_ = maxv(cloud_, minv(1.0f, float(z.ticks) / 30.0f));
    }
    // world 4's enemies: a Lantern's own light; a Rootling's burning tether to its partner (each pair once, as the sim)
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& en = g_world.enemy(i);
        if (en.state == EState::Dead || en.state == EState::Arriving) continue;
        const EnemyView& v = g_evw[en.kind];
        if (v.lightRange > 0) fx_.light(simPos(en.x, en.y, 1.7f), 1.0f, 1.7f, v.lightRange, v.light, 0);
        const EnemyDef& d = g_content.enemies[en.kind];
        if (d.healDps > 0 && en.patient >= 0 && rng_.f01() < 0.35f) {  // the Fixer's beam to its patient (PLACEHOLDER look)
            const Enemy& o = g_world.enemy(en.patient);
            if (o.state != EState::Dead && within(o.x, o.y, en.x, en.y, d.healRange + o.radius))
                fx_.bolt(simPos(en.x, en.y, float(en.z) / kOne), simPos(o.x, o.y, 0.8f), {1.0f, 0.35f, 0.08f});
        }
        if (d.tetherKind < 0) continue;
        int best = -1;
        i64 bestD = sq64(d.tetherRange) + 1;
        for (int j = 0; j < kMaxEnemies; ++j) {
            const Enemy& o = g_world.enemy(j);
            if (j == i || o.kind != d.tetherKind || o.state == EState::Dead || o.state == EState::Arriving) continue;
            const i64 d2 = dist2(o.x, o.y, en.x, en.y);
            if (d2 < bestD) bestD = d2, best = j;
        }
        if (best < i) continue;
        const V3 a = simPos(en.x, en.y, 0.6f), b = simPos(g_world.enemy(best).x, g_world.enemy(best).y, 0.6f);
        const V3 mid = (a + b) * 0.5f;
        const float len = length(b - a), ang = std::atan2(b.y - a.y, b.x - a.x);
        fx_.decalRect("telegraph_line", mid, 0.5f, len, ang - kPi * 0.5f, V3{1.0f, 0.45f, 0.1f} * 3.0f, 0.7f, true);
        if (rng_.f01() < 0.3f) fx_.glow(a + (b - a) * rng_.f01(), 0.6f, {1.0f, 0.5f, 0.15f}, 0.25f);
    }
    // world 10: Legal's dome (a pale ring at its edge, a glow over it, glints on its skin); a director's pod while it is open
    // (a gold ring and light: shoot it now); a marked hero (a red ring, turning)
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& en = g_world.enemy(i);
        if (en.state == EState::Dead || en.state == EState::Arriving) continue;
        const EnemyDef& d = g_content.enemies[en.kind];
        if (d.domeRadius > 0 && en.dome > 0) {
            const V3 c = simPos(en.x, en.y, 0.05f);
            const float rr = float(d.domeRadius) / kOne;
            fx_.decal("ring", 0, c, rr * 2, time_ * 0.5f, V3{0.55f, 0.8f, 1.0f} * 1.8f, 0.5f, true);
            fx_.decal("glow", 0, c, rr * 2.1f, 0, V3{0.4f, 0.65f, 1.0f} * 0.35f, 0.18f, true);
            fx_.light(simPos(en.x, en.y, 2.0f), 0.8f, 2.0f, rr * 1.4f, {0.5f, 0.75f, 1.0f}, 0);
            if (rng_.f01() < 0.35f) {
                const float a = rng_.range(0.0f, 6.283f), up = rng_.range(0.15f, 1.2f);
                fx_.glow(c + V3{std::cos(a) * rr * std::cos(up), std::sin(a) * rr * std::cos(up), rr * std::sin(up)}, 0.35f, {0.6f, 0.85f, 1.0f}, 0.2f);
            }
        }
        if (d.doorShareQ8 > 0 && en.doorsDown) {  // world 3: Permafrost's doors down: the core's cold light through each gap
            for (int s = 0; s < 4; ++s) {
                if (!((en.doorsDown >> s) & 1)) continue;
                const float a = angleRad(en.yaw) + (s == 0 ? 0.0f : s == 1 ? -kPi * 0.5f : s == 2 ? kPi : kPi * 0.5f);
                const V3 q = simPos(en.x, en.y, 2.0f) + V3{std::cos(a), std::sin(a), 0} * (float(en.radius) / kOne * 0.9f);
                fx_.light(q, 1.6f, 2.0f, 5.0f, {0.55f, 0.85f, 1.0f}, 0);
                if (rng_.f01() < 0.3f) fx_.glow(q, 0.9f, {0.6f, 0.9f, 1.0f}, 0.15f);
            }
        }
        if (d.litOpen && !en.guarded) {
            fx_.light(simPos(en.x, en.y, 1.5f), 2.0f, 1.5f, 6.0f, {1.0f, 0.8f, 0.35f}, 0);
            fx_.decal("ring", 0, simPos(en.x, en.y, 0.05f), float(en.radius) / kOne * 2.6f, time_ * 2.0f, V3{1.0f, 0.82f, 0.4f} * 2.4f, 0.65f, true);
        }
    }
    for (int s = 0; s < players_; ++s) {
        const Player& pl = g_world.player(s);
        if (pl.state != PState::Standing || pl.marked <= 0) continue;
        fx_.decal("ring", 0, simPos(pl.x, pl.y, 0.05f), 1.7f + 0.15f * std::sin(time_ * 10.0f), -time_ * 3.0f, V3{1.0f, 0.18f, 0.35f} * 2.6f, 0.75f, true);
        fx_.light(simPos(pl.x, pl.y, 1.0f), 0.7f, 1.0f, 3.0f, {1.0f, 0.2f, 0.35f}, 0);
    }
    // a spent puff cap leaves the props (the cap's prop stands on the hazard's spot); a new contract brings it back
    if (capsChanged) {
        for (int i = 0; i < ar.hazardCount; ++i) {
            const HazardDef& h = ar.hazards[i];
            if (h.kind != u8(Hz::ChainExplosive) && h.kind != u8(Hz::BreakableWall) && h.kind != u8(Hz::Reflector) && h.kind != u8(Hz::ExplodingProp) &&
                h.kind != u8(Hz::RhythmDoor))
                continue;
            const float x = float(h.x) / kOne, y = float(h.y) / kOne, tol = h.kind == u8(Hz::ChainExplosive) ? 0.25f : 0.6f;
            for (int k = 0; k < propCount_; ++k) {
                StaticInst& s = props_[k];
                if (std::fabs(s.posScale[0] - x) > tol || std::fabs(s.posScale[1] - y) > tol) continue;
                if (((mask ^ doors) >> i) & 1) s.posScale[3] = 0;
                else
                    for (int j = 0; j < arena_.props; ++j) {  // its scale back from the arena
                        const ArenaProp ap = arena_.prop(j);
                        if (std::fabs(ap.x - s.posScale[0]) < 0.01f && std::fabs(ap.y - s.posScale[1]) < 0.01f) s.posScale[3] = ap.scale;
                    }
            }
        }
        capsSeen_ = mask ^ doors;
        renderer_.setStatic(props_, propMesh_, propCount_);
    }
    // BLACKOUT: the arena's lamps (PLACEHOLDER look: a pulsing ring on an unlit one, the safe circle round a lit one); the
    // arena's fixed lights at an unlit lamp are dark until it is lit
    const bool blackout = g_world.contract().type == Mission::Blackout;
    for (int k = 0; k < fixedLightCount_; ++k) {
        LightIn& L = fixedLights_[k];
        bool dark = false;
        for (int l = 0; blackout && l < ar.lampCount; ++l)
            if (!g_world.lampLit(l) && std::fabs(L.pos.x - float(ar.lampX[l]) / kOne) < 2.0f && std::fabs(L.pos.y - float(ar.lampY[l]) / kOne) < 2.0f)
                dark = true;
        if (dark == (((fixedDim_ >> k) & 1) != 0)) continue;
        L.color = L.color * (dark ? 0.05f : 20.0f);
        fixedDim_ ^= 1u << k;
    }
    for (int l = 0; blackout && l < ar.lampCount; ++l) {
        const V3 p = simPos(ar.lampX[l], ar.lampY[l], 0.06f);
        if (g_world.lampLit(l)) fx_.decal("ring", 0, p, float(g_world.contract().safeRadius) / kOne * 2, 0, lampColor_ * 1.5f, 0.35f, true);
        else fx_.decal("ring", 0, p, 4.0f, time_ * 1.5f, V3{1.0f, 0.8f, 0.3f} * (1.5f + std::sin(time_ * 4.0f)), 0.5f, true);
    }
    // the mission's places (GAME_DESIGN 7), so they read from across the arena: HOLD's beacon (red while an enemy is on it and
    // the upload stops), LAST CALL's pod site (pulsing while it comes, green once it is down), HUNT's marks (a ring, a pillar)
    if (g_world.hasBeacon()) {
        const i32 bx = g_world.beaconX(), by = g_world.beaconY();
        bool touched = false;
        for (int i = 0; i < kMaxEnemies && !touched; ++i) {
            const Enemy& en = g_world.enemy(i);
            touched = en.state != EState::Dead && en.state != EState::Arriving && within(en.x, en.y, bx, by, kOne * 5 / 2 + en.radius);
        }
        const V3 b = simPos(bx, by, 0.06f), col = touched ? V3{1.0f, 0.25f, 0.3f} : V3{1.0f, 0.82f, 0.25f};
        fx_.decal("ring", 0, b, 5.0f, time_ * 0.8f, col * 2.2f, 0.7f, true);
        fx_.standing("pillar", b, 0.7f, 7.0f, col * 0.8f, 0.45f);
        fx_.light(b + V3{0, 0, 1.5f}, 1.4f, 1.5f, 6.0f, col, 0);
    }
    {
        i32 sx, sy;
        if (g_world.podSite(sx, sy)) {
            const bool down = g_world.podDown();
            const V3 c = simPos(sx, sy, 0.06f), col = down ? V3{0.35f, 1.0f, 0.5f} : V3{1.0f, 0.82f, 0.25f};
            const float k = down ? 1.0f : 0.6f + 0.4f * std::sin(time_ * 6.0f);
            fx_.decal("ring", 0, c, 8.0f, -time_ * 0.6f, col * (2.4f * k), 0.75f, true);
            fx_.standing("pillar", c, 1.4f, 12.0f, col * 0.7f, 0.4f);
            fx_.light(c + V3{0, 0, 2.0f}, 2.0f, 2.0f, 9.0f, col, 0);
        }
    }
    {  // RUSH: the gate the squad heads for: a ring and a pillar, amber while its kills are still owed, green once it is open
        i32 gx, gy, need;
        int gi;
        if (g_world.rushGate(gx, gy, gi, need)) {
            int kills = 0;
            for (int s = 0; s < players_; ++s) kills += g_world.player(s).kills;
            const bool open = kills >= need;
            const V3 c = simPos(gx, gy, 0.06f), col = open ? V3{0.35f, 1.0f, 0.5f} : V3{1.0f, 0.6f, 0.2f};
            fx_.decal("ring", 0, c, 8.0f, time_ * (open ? 1.5f : 0.3f), col * (open ? 2.6f : 1.4f), 0.75f, true);
            fx_.standing("pillar", c, 1.2f, open ? 12.0f : 5.0f, col * 0.6f, 0.4f);
            if (open) fx_.light(c + V3{0, 0, 2.0f}, 1.8f, 2.0f, 8.0f, col, 0);
        }
    }
    if (g_world.contract().type == Mission::Salvage) {  // SALVAGE: the pod's ring, where crates go (green while one is carried);
        bool carried = false;                            // a carrier's own ring and glow
        for (int s = 0; s < players_; ++s) {
            const Player& pl = g_world.player(s);
            if (pl.state != PState::Standing || !pl.carrying) continue;
            carried = true;
            fx_.decal("ring", 0, simPos(pl.x, pl.y, 0.06f), 2.2f, time_ * 2.0f, V3{1.0f, 0.82f, 0.25f} * 2.2f, 0.7f, true);
            fx_.glow(simPos(pl.x, pl.y, 1.9f), 0.9f, {1.0f, 0.82f, 0.3f}, 0.05f);
        }
        const V3 pod = simPos(ar.podX, ar.podY, 0.06f), col = carried ? V3{0.35f, 1.0f, 0.5f} : V3{1.0f, 0.82f, 0.25f};
        fx_.decal("ring", 0, pod, 8.0f, -time_ * 0.5f, col * (carried ? 2.6f : 1.4f), 0.7f, true);
        if (carried) fx_.standing("pillar", pod, 1.2f, 10.0f, col * 0.6f, 0.4f);
    }
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& en = g_world.enemy(i);
        if (en.state == EState::Dead || en.mark != 1) continue;
        const V3 c = simPos(en.x, en.y, 0.06f);
        if (en.kind == g_content.nestKind && g_world.contract().type == Mission::Nest) {  // NEST: its glowing side, the one to shoot
            const float a = angleRad(en.yaw);
            const V3 side = simPos(en.x, en.y, 0.9f) + V3{std::cos(a), std::sin(a), 0} * (float(en.radius) / kOne + 0.3f);
            fx_.light(side, 2.0f, 0.9f, 5.0f, {1.0f, 0.55f, 0.2f}, 0);
            if (rng_.f01() < 0.4f) fx_.glow(side, 0.8f, {1.0f, 0.6f, 0.25f}, 0.12f);
        }
        fx_.decal("ring", 0, c, float(en.radius) / kOne * 2.0f + 1.6f, time_ * 1.5f, V3{1.0f, 0.82f, 0.25f} * 2.4f, 0.75f, true);
        fx_.standing("pillar", c, 0.5f, 6.0f, V3{1.0f, 0.82f, 0.25f} * 0.6f, 0.35f);
    }
    // a cave: each hero's lamp, a pool at the feet and two lights along the aim for the cone (BLACKOUT's own length)
    if (cave) {
        const float half = std::tan(lampDegrees_ * 0.5f * kPi / 180.0f);
        const float cone = blackout ? tunf(lampCone_, "contracts.%d.blackout.heroConeMetres", contract_) : lampCone_;
        for (int s = 0; s < players_; ++s) {
            const Player& pl = g_world.player(s);
            if (pl.state != PState::Standing && pl.state != PState::Down) continue;
            const V3 at = simPos(pl.x, pl.y);
            const float a = angleRad(pl.aim);
            const V3 dir{std::cos(a), std::sin(a), 0};
            fx_.light(at + V3{0, 0, 1.5f}, lampStrength_, 1.5f, lampPool_, lampColor_, 0);
            for (float share : {0.3f, 0.7f}) {
                const float d = cone * share;
                fx_.light(at + dir * d + V3{0, 0, 2.5f}, lampStrength_, 2.5f, d * half + 2.5f, lampColor_, 0);
            }
        }
    }
}

void Game::drawZones() {
    const float t = time_;
    // telegraphs, pools, grenades, walls, strikes, fields
    for (int i = 0; i < kMaxZones; ++i) {
        const Zone& z = g_world.zone(i);
        if (z.kind != ZoneKind::Grenade && i < 128) grenadeDown_[i >> 5] &= ~(1u << (i & 31));  // (a grenade's clink: once a landing)
        if (z.kind == ZoneKind::None) continue;
        const V3 p = simPos(z.x, z.y, 0.05f);
        const float r = float(z.radius) / kOne;
        const float fill = z.total > 0 ? 1.0f - float(z.ticks) / float(z.total) : 1.0f;
        switch (z.kind) {
            case ZoneKind::Telegraph:
                if (z.tele == Telegraph::Disc || z.tele == Telegraph::Ring) {
                    fx_.decal("telegraph_disc", 0, p, r * 2, 0, tele() * 1.4f, 0.35f, false);
                    fx_.decal("telegraph_disc", 0, p, r * 2 * fill, 0, tele() * 2.0f, 0.55f, false);
                    fx_.decal("ring", 0, p, r * 2.05f, 0, tele() * 3.0f, 0.5f + 0.4f * fill, true);
                } else if (z.tele == Telegraph::Line) {
                    const float len = float(z.length) / kOne, w = float(z.width) / kOne;
                    const float a = angleRad(z.angle);
                    const V3 c = p + V3{std::cos(a), std::sin(a), 0} * (len * 0.5f);
                    fx_.decalRect("telegraph_line", c, w, len, a - kPi * 0.5f, V3{1, 1, 1} * 1.5f, 0.35f + 0.5f * fill, false);
                }
                break;
            case ZoneKind::Pool:
                if (z.length == 1) {  // a Cinder's trail: flame, not a glob (PLACEHOLDER look)
                    if (rng_.f01() < 0.3f) fx_.glow(p + V3{rng_.range(-r, r) * 0.5f, rng_.range(-r, r) * 0.5f, 0.2f}, 0.7f, {1, 0.45f, 0.1f}, 0.35f);
                    break;
                }
                {
                    const V3 col = z.length == 2 ? V3{0.62f, 1.0f, 0.18f} : faction_;  // acid (world 9) is lime, a glob the fauna's colour
                    fx_.decal("goo", 2, p, r * 2.2f, float(i), col * 0.6f, 0.85f * minv(1.0f, float(z.ticks) / 20.0f), false);
                    fx_.decal("glow", 0, p, r * 2.4f, 0, col * 1.4f, 0.4f * minv(1.0f, float(z.ticks) / 20.0f), true);
                    if (z.length == 2 && rng_.f01() < 0.08f) fx_.glow(p + V3{rng_.range(-r, r) * 0.6f, rng_.range(-r, r) * 0.6f, 0.05f}, 0.2f, {0.7f, 1.0f, 0.25f}, 0.4f);
                }
                break;
            case ZoneKind::Grenade: {
                const V3 g = simPos(z.x, z.y, 0.3f + float(z.z) / kOne);
                fx_.decal("glow", 0, g, 0.6f, 0, seat_[z.owner] * 6.0f, 1.0f, true);
                if (z.z == 0 && z.vz == 0) {
                    if (i < 128 && !((grenadeDown_[i >> 5] >> (i & 31)) & 1)) {  // come to rest: a clink, a little dust
                        grenadeDown_[i >> 5] |= 1u << (i & 31);
                        sound(ev_[sGrenadeClink], p, 1);
                        fx_.smoke(p + V3{0, 0, 0.1f}, 0.3f, 0.5f, {0, 0, 0.4f});
                        fx_.sparks(p + V3{0, 0, 0.15f}, 3, {1.0f, 0.85f, 0.6f}, 2.5f);
                    }
                    const float fuse = 1.0f - float(z.health) / maxv(1.0f, float(g_content.gadgets[g_world.player(z.owner).gadget].fuseTicks));
                    fx_.decal("telegraph_disc", 0, p, r * 2 * fuse, 0, seat_[z.owner] * 1.5f, 0.35f, false);
                    fx_.decal("ring", 0, p, r * 2.05f, 0, seat_[z.owner] * 3.0f, 0.6f, true);
                }
                break;
            }
            case ZoneKind::Strike: {
                const V3 col = z.owner == 255 ? tele() : seat_[z.owner];
                fx_.decal("telegraph_disc", 0, p, r * 2 * fill, 0, col * 1.6f, 0.45f, false);
                fx_.decal("ring", 0, p, r * 2.05f, 0, col * 3.0f, 0.6f, true);
                break;
            }
            case ZoneKind::Wall: {
                const float a = angleRad(z.angle);
                const float len = float(z.length) / kOne;
                fx_.standing("pillar", p, len * 0.9f, 2.2f, seat_[z.owner] * 0.6f, 0.8f);
                fx_.decalRect("telegraph_line", p, len, 0.4f, a, seat_[z.owner] * 2.0f, 0.8f, true);
                break;
            }
            case ZoneKind::Fire:
                if (rng_.f01() < 0.5f) fx_.glow(p + V3{rng_.range(-r, r) * 0.6f, rng_.range(-r, r) * 0.6f, 0.2f}, 0.8f, {1, 0.5f, 0.15f}, 0.3f);
                break;
            case ZoneKind::Field:
                fx_.decal("ring", 0, p, r * 2, t, seat_[z.owner] * 2.0f, 0.5f, true);
                fx_.decal("glow", 0, p, r * 2, 0, seat_[z.owner] * 0.6f, 0.25f, true);
                break;
            case ZoneKind::Lane: {  // world 3: a lane Permafrost froze: once past its red line, a sheet of slick ice along it
                if (z.total - z.ticks < z.health) break;
                const float a = angleRad(z.angle), len = float(z.length) / kOne, wid = float(z.width) / kOne;
                const V3 dir{std::cos(a), std::sin(a), 0};
                const V3 c = simPos(z.x, z.y, 0.05f) + dir * (len * 0.5f);
                fx_.decalRect("telegraph_line", c, len, wid, a, V3{0.75f, 0.92f, 1.0f} * 1.3f, 0.5f * minv(1.0f, float(z.ticks) / 30.0f), true);
                if (rng_.f01() < 0.3f) fx_.glow(c + dir * (rng_.range(-0.5f, 0.5f) * len) + V3{0, 0, 0.1f}, 0.5f, {0.8f, 0.95f, 1.0f}, 0.3f);
                break;
            }
            case ZoneKind::Cloud:  // a Sporeling's cloud (PLACEHOLDER look: smoke in the fauna's glow)
                if (rng_.f01() < 0.25f)
                    fx_.smoke(p + V3{rng_.range(-r, r) * 0.6f, rng_.range(-r, r) * 0.6f, 0.6f}, r * 0.6f, 1.2f, V3{0, 0, 0.3f});
                fx_.decal("glow", 0, p, r * 2, 0, faction_ * 0.5f, 0.3f * minv(1.0f, float(z.ticks) / 30.0f), true);
                break;
            default: break;
        }
    }
    // rockets and globs in flight
    for (int i = 0; i < kMaxProjectiles; ++i) {
        const Projectile& pr = g_world.projectile(i);
        if (!pr.alive) continue;
        if (pr.fromEnemy) {
            const float total = maxv(1.0f, float(pr.ticks));
            (void)total;
            const V3 g = simPos(pr.x, pr.y, 1.2f + 0.8f * std::sin(float(pr.ticks) * 0.1f));
            fx_.decal("glow", 0, g, 0.6f, 0, faction_ * 8.0f, 1.0f, true);
        } else if (pr.kind == Proj::Rocket || pr.kind == Proj::Grenade) {
            const V3 g = simPos(pr.x, pr.y, 1.1f);
            fx_.decal("glow", 0, g, 0.7f, 0, V3{1, 0.6f, 0.25f} * 8.0f, 1.0f, true);
            if (rng_.f01() < 0.6f) fx_.smoke(g, 0.3f, 0.7f, {0, 0, 0.3f});
        }
    }
    // scrap: glints, each player's own
    for (int i = 0; i < kMaxPickups; ++i) {
        const Pickup& p = g_world.pickup(i);
        if (p.kind != PickKind::Scrap || p.seat != localSeat_) continue;
        const V3 at = simPos(p.x, p.y, 0.15f + 0.05f * std::sin(t * 6 + float(i)));
        fx_.decal("glow", 0, at, 0.45f, 0, V3{1.0f, 0.75f, 0.2f} * 3.0f, 0.9f, true);
        if ((frame_ + i) % 20 == 0) fx_.sparks(at, 1, {1, 0.85f, 0.3f}, 1.5f);
    }
    // burrow mounds before an arrival
    for (int i = 0; i < moundCount_;) {
        Mound& m = mounds_[i];
        m.life -= 1.0f / 60.0f;
        if (m.life <= 0) {
            mounds_[i] = mounds_[--moundCount_];
            continue;
        }
        const float k = 1.0f - m.life / m.total;
        fx_.decal("scorch", 0, m.pos + V3{0, 0, 0.03f}, 0.6f + 1.0f * k, float(i), {0.6f, 0.5f, 0.4f}, 0.7f, false);
        if (rng_.f01() < 0.15f) fx_.sparks(m.pos + V3{0, 0, 0.1f}, 1, {0.5f, 0.4f, 0.3f}, 2.5f);
        ++i;
    }
    // under the heroes: the seat rings; a downed hero's ring pulses; Backdraft's ring
    for (int s = 0; s < players_; ++s) {
        const Player& p = g_world.player(s);
        if (p.state == PState::Out || p.state == PState::BledOut) continue;
        const V3 at = simPos(p.x, p.y, 0.04f) + (simPos(p.x, p.y, 0.04f) - simPos(p.px, p.py, 0.04f)) * (alpha_ - 1.0f);
        if (p.state == PState::Down) {
            const float pulse = 0.5f + 0.5f * std::sin(t * 8);
            fx_.decal("seat_ring", s, at, 2.4f + 0.4f * pulse, 0, V3{1, 0.15f, 0.1f} * 2.0f, 1.0f, false);
            const float prog = float(p.reviveProgress) / maxv(1.0f, float(g_content.t.reviveTicks));
            if (prog > 0) fx_.decal("ring", 0, at, float(g_content.t.reviveRadius) / kOne * 2 * prog, 0, seat_[s] * 3.0f, 0.8f, true);
        } else {
            fx_.decal("seat_ring", s, at, 2.4f, 0, seat_[s] * 1.6f, 1.0f, false);
        }
        // frost (world 3): a pale-blue glow under the hero growing with the stacks, bright while frozen
        if (p.frozen > 0) fx_.decal("glow", 0, at, 2.6f, 0, V3{0.55f, 0.85f, 1.0f} * 2.0f, 0.7f, true);
        else if (p.frost > 0) fx_.decal("glow", 0, at, 1.6f + 0.15f * float(p.frost), 0, V3{0.55f, 0.85f, 1.0f}, 0.12f * float(p.frost), true);
        const HeroDef& h = g_content.heroes[p.hero];
        if (p.otTicks > 0 && h.overtime == OvertimeKind::Backdraft) {
            const float r = float(p.otAim) / kOne;
            fx_.decal("ring", 0, at, r * 2, t, V3{1, 0.45f, 0.1f} * 4.0f, 0.9f, true);
            for (int k = 0; k < 3; ++k) {
                const float a = rng_.range(0, 2 * kPi);
                fx_.glow(at + V3{std::cos(a) * r, std::sin(a) * r, 0.3f}, 1.0f, {1, 0.45f, 0.12f}, 0.25f);
            }
        }
        if (p.otTicks > 0 && h.overtime == OvertimeKind::Triage) fx_.decal("glow", 0, at, float(h.otRadius) / kOne * 2, 0, seat_[s], 0.3f, true);
        if (p.bubble > 0) fx_.decal("ring", 0, at + V3{0, 0, 0.9f}, 2.0f, t, V3{0.47f, 0.82f, 1.0f} * 2.0f, 0.6f, true);
        heroLooks(p, s, at);
    }
    // (the quadrant guide lines on the ground, an X from the squad, are gone: the owner, 2026-11-27, "pretty distracting";
    // the HUD's Sweep ring and the first contracts' hint still teach the rule)
}

void Game::ambientSounds(float dt) {
    // (P6 task 1) steps and idle voices come from no event: from the motion the view already has
    const Player& me = g_world.player(localSeat_);
    const float run = float(length(me.x - me.px, me.y - me.py)) / kOne * 60.0f;  // metres a second
    stepClock_ += dt;
    if (me.state == PState::Standing && run > 1.0f && stepClock_ > 1.1f / run) {
        stepClock_ = 0;
        sound(ev_[sStep], simPos(me.x, me.y), 0.4f);
        fx_.smoke(simPos(me.x, me.y, 0.08f) + V3{rng_.range(-0.2f, 0.2f), rng_.range(-0.2f, 0.2f), 0}, 0.18f, 0.45f, {0, 0, 0.25f});  // a puff of dust
    }
    fauna_ += dt;
    if (fauna_ < 0.45f) return;
    fauna_ = 0;
    // the nearest moving enemy with steps of its own (the Maul's), and now and then an idle voice near the camera
    int stepper = -1, voice = -1;
    float best = 1e9f;
    int seen = 0;
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& en = g_world.enemy(i);
        if (en.state == EState::Dead) continue;
        const float d = length(V3{float(en.x) / kOne - camTarget_.x, float(en.y) / kOne - camTarget_.y, 0});
        if (d > 16) continue;
        if (g_evw[en.kind].step >= 0 && (en.x != en.px || en.y != en.py) && d < best) best = d, stepper = i;
        if (g_evw[en.kind].idle >= 0 && rng_.rangei(0, ++seen) == 0) voice = i;
    }
    if (stepper >= 0) {  // (a big one's step: dust round its feet)
        const Enemy& st = g_world.enemy(stepper);
        sound(g_evw[st.kind].step, simPos(st.x, st.y), 0.9f);
        const float r = float(st.radius) / kOne;
        for (int n = 0; n < 2; ++n)
            fx_.smoke(simPos(st.x, st.y, 0.1f) + V3{rng_.range(-r, r), rng_.range(-r, r), 0}, 0.3f + r * 0.3f, 0.7f, {0, 0, 0.35f});
    }
    if (voice >= 0 && rng_.f01() < 0.35f) sound(g_evw[g_world.enemy(voice).kind].idle, simPos(g_world.enemy(voice).x, g_world.enemy(voice).y), 0.6f);
}

void Game::viewFrame(float dt, float alpha) {
    V3 eye, target;
    M4 view, proj;
    if (worldActive_) {
        syncActors(alpha, dt);
        if (screen_ == Screen::Fight) ambientSounds(dt);
        // the fire streams: a burner's puffs and light each frame it fires
        for (int s = 0; s < players_; ++s) {
            const Player& p = g_world.player(s);
            const WeaponState& w = p.slots[p.active];
            if (!w.firing || w.def < 0 || heroActor_[s] < 0) continue;
            const WeaponDef& d = g_content.weapons[w.def];
            if (d.pattern != Pattern::Spray) continue;
            V3 mp, md;
            if (scene_.muzzle(scene_.actor(heroActor_[s]), mp, md)) {
                md = normalize(V3{std::cos(angleRad(p.aim)), std::sin(angleRad(p.aim)), md.z});
                fx_.fireStream(mp, md, float(d.range) / kOne * 0.8f, dt);
            }
        }
    }
    camera(eye, target, view, proj);
    fx_.update(dt, target);
    scene_.update(dt);
    if (worldActive_) drawZones(), hazardsFrame();
    else storm_ = cloud_ = 0;
    // the weather: a written contract's, else the arena's (its kind, colour and density), else the world's in look.json.
    // PLACEHOLDER: how a kind moves is ours (snow falls, dust blows, rain pours, embers rise, the rest drift), and its colour
    // where the arena names none; "none" draws nothing; a storm (storm_) brings twice as much (the planner's), faster
    const char* wx = weather_[0] ? weather_ : textf("arenas.%s.weather.kind", stageArena_);
    if (!wx) wx = textf("look.worlds.%d.weather", world_);
    if (!wx || std::strcmp(wx, "none")) {
        struct Kind { const char* id; V3 color, drift; float size; };
        static const Kind kKinds[] = {
            {"spores", {0.85f, 1.0f, 0.6f}, {0, 0, 0}, 0.11f},       {"dust", {1.0f, 0.82f, 0.6f}, {3.5f, 0.6f, 0}, 0.09f},
            {"snow", {1.0f, 1.0f, 1.0f}, {0.6f, 0.2f, -1.1f}, 0.08f}, {"rain", {0.7f, 0.8f, 1.0f}, {0.8f, 0, -9.0f}, 0.04f},
            {"embers", {1.0f, 0.5f, 0.15f}, {0.2f, 0.1f, 0.9f}, 0.06f}, {"glitter", {1.0f, 0.9f, 0.7f}, {0, 0, -0.2f}, 0.05f},
            {"motes", {1.0f, 0.6f, 0.7f}, {0, 0, 0.1f}, 0.08f},
        };
        const Kind* k = &kKinds[0];
        for (const Kind& c : kKinds)
            if (wx && !std::strcmp(wx, c.id)) k = &c;
        V3 col = k->color;
        if (tunHasf("arenas.%s.weather.color.r", stageArena_))
            col = {tunf(1, "arenas.%s.weather.color.r", stageArena_), tunf(1, "arenas.%s.weather.color.g", stageArena_),
                   tunf(1, "arenas.%s.weather.color.b", stageArena_)};
        const float density = tunf(1, "arenas.%s.weather.density", stageArena_);
        const int n = int(float(tier_ == 0 ? 60 : 160) * density * (1.0f + storm_));
        fx_.weather(n, col, k->drift * (1.0f + storm_), k->size);
    }
    fx_.build(fixedLights_, fixedLightCount_);
    // the camera follows the local hero, 2.5 m ahead toward the aim; shake decays
    if (worldActive_) {
        const Player& me = g_world.player(localSeat_);
        // the hero followed closely; the lead toward the aim eases in over lookAheadSeconds, so turning the aim (or letting
        // go of the aim stick) slides the view gently instead of jumping (the owner, 2026-11-27)
        const V3 lead = V3{std::cos(angleRad(me.aim)), std::sin(angleRad(me.aim)), 0} * lookAhead_;
        if (!camInit_) camLead_ = lead;
        camLead_ = camLead_ + (lead - camLead_) * (1.0f - std::exp(-dt / maxv(lookAheadSeconds_, 0.01f)));
        const V3 want = simPos(me.x, me.y, targetZ_) + camLead_;
        if (!camInit_) camTarget_ = want, camInit_ = true;
        const float k = 1.0f - std::exp(-dt / maxv(followSeconds_, 0.01f));
        camTarget_ = camTarget_ + (want - camTarget_) * k;
    } else {
        camTarget_ = {0.0f, 0.9f, targetZ_};
    }
    shakeAmt_ = maxv(0.0f, shakeAmt_ - dt * 2.5f);
    const float m = shakeAmt_ * 0.35f * float(save_.shakePct) / 100.0f;
    shake_ = {rng_.range(-m, m), rng_.range(-m, m), 0};
    for (auto& s : shock_) {
        if (s[3] <= 0) continue;
        s[2] += dt * 0.9f;
        s[3] = maxv(0.0f, s[3] - dt * 0.05f);
    }
    hurtEdge_ = maxv(0.0f, hurtEdge_ - dt * 2.5f);
    inkTime_ = maxv(0.0f, inkTime_ - dt);
    sweepFlash_ = maxv(0.0f, sweepFlash_ - dt * 2.0f);
    waveBanner_ = maxv(0.0f, waveBanner_ - dt);
    for (int i = 0; i < numberCount_;) {
        Number& n = numbers_[i];
        n.age += dt;
        n.pos.z += dt * 1.2f;
        if (n.age > 0.8f) {
            numbers_[i] = numbers_[--numberCount_];
            continue;
        }
        ++i;
    }
    // the feedback's pulses fall back; a pickup's word rises 1.2 s; the health bars' white trail drains after a hit
    auto fall = [&](float& v, float rate) { v = maxv(0.0f, v - dt * rate); };
    for (int s = 0; s < 4; ++s) {
        fall(pops_.heal[s], 2.5f), fall(pops_.shield[s], 2.5f), fall(pops_.shieldBack[s], 2.0f), fall(healCd_[s], 1.0f);
        fall(pops_.dash[s], 3.0f), fall(pops_.lit[s], 2.5f);
    }
    fall(pops_.ammo, 3.0f), fall(pops_.empty, 1.0f), fall(pops_.scrap, 4.0f), fall(pops_.mult, 2.0f), fall(pops_.multDrop, 1.5f);
    fall(pops_.gadget, 2.5f), fall(pops_.swap, 4.0f), fall(noteTime_, 1.0f);
    if (worldActive_)
        for (int s = 0; s < players_; ++s) {
            const Player& p = g_world.player(s);
            const float hf = clampv(float(p.health) / float(maxv(1, p.maxHealth)), 0.0f, 1.0f);
            pops_.shown[s] = hf >= pops_.shown[s] ? hf : maxv(hf, pops_.shown[s] - dt * 0.5f);
        }
    for (int i = 0; i < labelCount_;) {
        Label& l = labels_[i];
        l.age += dt;
        l.pos.z += dt * 0.5f;
        if (l.age > 1.0f) {
            labels_[i] = labels_[--labelCount_];
            continue;
        }
        ++i;
    }
}

void Game::camera(V3& eye, V3& target, M4& view, M4& proj) const {
    const float aspect = float(env_.frameW) / float(maxv(1, env_.frameH));
    const float fovY = 2.0f * std::atan(std::tan(fovX_ * 0.5f) / aspect);
    target = mode_ == Mode::Concept ? V3{0.0f, 0.9f, targetZ_} : camTarget_;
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
    const V3 L = sunTo_ * -1.0f;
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

}  // namespace sq
