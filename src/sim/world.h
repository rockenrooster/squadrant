#pragma once
// The world (TECH_SPEC 3): one contract's rules at 60 ticks a second. Integers only, fixed pools, no allocation after
// init. The view reads the pools and the tick's events; the net layer (P3) carries inputs and events.

#include "sim/defs.h"

namespace sq::sim {

constexpr int kMaxPlayers = 4, kMaxEnemies = 192, kMaxProjectiles = 512, kMaxPickups = 256, kMaxZones = 128, kMaxEvents = 512;
constexpr int kFlowW = 160, kFlowH = 128;  // 0.5 m cells
constexpr i32 kCell = kOne / 2;

enum Button : u8 { kFire = 1, kDash = 2, kGadget = 4, kSwap = 8, kOvertime = 16, kAiming = 32 };

struct Input {
    i16 moveX = 0, moveY = 0;  // -1024..1024
    u16 aim = 0;
    u8 buttons = 0;
};

struct WeaponState {
    int def = -1;
    i32 ammo = 0;
    i32 heat = 0;             // 0..65536
    i32 cooldownQ8 = 0;       // ticks x256 to the next shot
    i32 spin = 0;             // spin-up ticks gathered
    i32 applyIn = 0;          // a stream's ticks to the next application
    i32 statusIn = 0;
    bool firing = false;      // fired this tick
    bool held = false;        // the trigger held last tick (a spin-up's wind-up starts on the press)
};

enum class PState : u8 { Out, Dropping, Standing, Down, BledOut, Extracted };

struct Player {
    PState state = PState::Out;
    int hero = 0, suit = 0, gadget = 0;
    i32 x = 0, y = 0, px = 0, py = 0;
    i32 vx = 0, vy = 0;
    u16 aim = 0, body = 0;        // where it aims; where its legs run
    i32 health = 0, maxHealth = 0, shield = 0, maxShield = 0;
    i32 shieldWait = 0;
    i32 dashCharges = 0, dashRecharge = 0, dashTicks = 0, safeTicks = 0;
    i32 dashVx = 0, dashVy = 0;
    WeaponState slots[2];
    int active = 0;
    i32 vent = 0;
    i32 gadgetCd = 0;
    i32 overtime = 0;             // x256, to tuning otMax
    i32 otTicks = 0, otTimer = 0;
    i32 otX = 0, otY = 0;
    u16 otAim = 0;
    i32 bleed = 0, reviveProgress = 0;
    i32 claims = 0, claimTimer = 0;
    i32 powerTicks[4] = {};       // the squad's power-ups on this hero: fire rate, bubble, (spare)
    i32 bubble = 0;
    i32 kills = 0, sinceVolt = 0, scrap = 0, eliteKills = 0;
    i32 quietTicks = 0;
    i32 hurtFlash = 0;
    i32 frost = 0, frostTicks = 0, frozen = 0;  // frost stacks, ticks till they melt, ticks frozen in place (a full stack)
    i32 held = 0, heldDps = 0;    // world 8: held by a Creeper's vine this long (a dash or a hit on it frees), its damage a second
    int heldBy = -1;
    i32 stagger = 0;              // staggered (a Riotbot's baton): neither moving nor firing this long
    i32 corrode = 0;              // world 9: corroded by acid (status acid) this long: it takes tuning acidQ8 of every hit
    u8 inLava = 0;                // in molten metal (pushed or carried over a lip): the lips do not hold it till it is out
    // world 10: marked by an Auditor this long (tuning markQ8 of every hit); in an HR Mech's claw (gripped: carried, a dash
    // does not free it, gripFree of hits on the mech does; at the hold's end thrown throwDist for throwDmg)
    i32 marked = 0;
    u8 gripped = 0;
    u8 carrying = 0;              // SALVAGE: a crate in its arms (slower, no dash, no heavy; GADGET throws it)
    i32 gripHits = 0, gripFree = 0, throwDist = 0, throwDmg = 0;
    u8 buttonsPrev = 0;
    Input in;
};

enum class EState : u8 { Dead, Arriving, Moving, Windup, Attacking, Leaping, Charging, Stunned, Swelling };

struct Enemy {
    u16 gen = 0;
    EState state = EState::Dead;
    int kind = 0;
    u16 affixes = 0;
    u8 elite = 0, arrival = 0;
    i32 x = 0, y = 0, z = 0, px = 0, py = 0;
    i32 vx = 0, vy = 0;
    i32 tx = 0, ty = 0;           // a leap's or a charge's goal
    u16 yaw = 0;
    i32 health = 0, maxHealth = 0;
    i32 speed = 0, radius = 0, damageQ8 = 256;
    i32 hitRadius = 0;            // the kind's hit radius at this one's scale
    i32 curl = 0, curlWait = 0;   // Curl: ticks curled (shots come back), ticks till it can curl again
    i32 bounces = 0;              // a charge's bounces off walls so far
    i32 broodIn = 0;              // ticks since its last brood (EnemyDef::broodEvery)
    i32 cloneIn = 0;              // ticks since its last copies (a Mirage)
    u8 rolls = 0;                 // a roller's charges since it last lay open
    i32 open = 0;                 // ticks it lies open (a Geode after its rolls: openDamageTimes; Facet struck by its beam)
    i32 turnAcc = 0;              // a mirror pillar: damage toward its next turn
    i32 shieldHp = 0;             // a Riotbot's shield left (front armour until it is gone)
    u8 hidden = 0;                // a Stalker out of sight (defence invisible)
    // world 9
    i32 parryWait = 0;            // the Bladeguard: ticks till its blades come up (parryAfter after a first hit)
    int parryHit = -1;            // ... who hit it while they were up (its lunge's mark)
    i32 hatchIn = 0, hatchTotal = 0;  // an Egg Cluster: ticks to hatching, of how many; hatchCount: what comes out
    int hatchCount = 0;
    int ward = -1;                // the Royal Guard: the enemy it keeps to
    u8 tunnel = 0;                // the Queen-Regent between chambers: under the floor (a Leaping that is a burrow)
    u8 guarded = 0;               // ... while a guard of hers lives in her chamber: nothing hurts her
    u8 noReward = 0;              // it hatched: no scrap, no drops
    // world 10
    i32 dome = 0, domeWait = 0;   // Legal: its dome's health left; ticks till it is back once broken
    u8 blinkNext = 0;             // the Auditor: its beam fired, it blinks to a new perch when it can
    u8 alone = 0;                 // the Middle Manager: nobody of its own within 14 m to hide behind
    // world 3, Permafrost: its doors' health (front, right, back, left), the ones down (bits); ticks to its next lanes
    i32 doorHp[4] = {};
    u8 doorsDown = 0;
    i32 laneIn = 0;
    i32 scaleQ8 = 256;
    i32 timer = 0;                // the state's ticks left
    int attack = 0;               // which attack the windup is for
    i32 cooldown[2] = {};
    i32 moveCd = 0;
    int target = 0;               // a seat
    i32 burnTicks = 0, burnDps = 0, shockTicks = 0;
    int burnBy = -1;
    i32 flash = 0;
    i32 shoveX = 0, shoveY = 0;
    int lastHitBy = -1;
    u8 swelled = 0;
    u8 raised = 0;                // raised from a body (fromCorpses): it leaves none to raise again
    i32 parry = 0, parryCd = 0;   // parry: ticks of claws up, ticks till it can again; whose aim raised them
    int parrySeat = -1;
    u8 widowed = 0;               // its tether partner died (the Arc Eel bites, Frenzied)
    u8 stage = 0;                 // grow: the stage it has reached; its age, full health and scale
    i32 age = 0, growBase = 0, growScale = 0;
    u32 waveHit = 0;              // the last wave (its start tick + 1) that hit it
    u8 splitGen = 0;              // split: the generation this piece is (0 the whole one)
    int patient = -1;             // heal (the Fixer): the enemy it keeps alive
    i32 ladleHits = 0;            // the Foreman: damage on it while it winds up or swings, toward its ladle tipping
    i32 pushedIn = 0;             // ticks till the Bellows' pull follows its push
    u8 chargeHits = 0;
    u8 mark = 0;                  // HUNT's mark, the boss
    i32 bubble = 0, bubbleWait = 0;  // Shielded
    u32 hurtTick = 0;             // Regenerating waits for quiet
    i32 blinkCd = 0;              // Phasing
    i32 lastTenth = 10;           // a boss lights its quadrant each tenth it loses
    i32 addsNextQ8 = 0;           // a boss's next health share that drops adds
    i32 dartTicks = 0;            // orbit: a dart's ticks left
    SimRng rng;
};

struct Projectile {
    u16 gen = 0;
    bool alive = false;
    u8 owner = 0;                 // seat; 255 an enemy's
    u8 fromEnemy = 0;
    int weapon = -1;
    Proj kind = Proj::Bullet;
    i32 x = 0, y = 0, z = 0, px = 0, py = 0;
    i32 vx = 0, vy = 0, vz = 0;
    i32 speed = 0, accel = 0;
    i32 ticks = 0;                // left
    i32 damage = 0, radius = 0, blast = 0, falloffQ8 = 0, shove = 0;
    i32 poolRadius = 0, poolTicks = 0, poolDps = 0;
    i32 poolTractionQ8 = 0, inkTicks = 0, inkQ8 = 0;  // an enemy glob's slick pool; its ink on the hero it hits
    int src = -1, maxPools = 0;   // the enemy that threw it, its pools at most (the Ladler)
    u8 crit = 0, pierce = 0;
    u16 hitMask = 0;              // pierced enemies (low bits of index), so one is hit once
    u8 bounced = 0;               // a hero's shot sent back off a crystal: it can hit heroes too
    int sprout = -1;              // an enemy's glob that grows into this kind where it lands
    u8 shootable = 0;             // ... and that a hero's shot bursts in the air
    u8 poolAcid = 0;              // its pool corrodes (world 9)
};

// A beam's path (traceBeam): straight segments, bent at mirror pillars and (when it may) the arena's crystals.
struct BeamSeg {
    i32 x0, y0, x1, y1;
};

// Cloud: a hero inside sees `width` (view). A Pool's `length`: 0 a glob, 1 flame (the Cinder's trail), 2 acid (it corrodes).
// Lane (world 3, Permafrost): a frozen strip from (x, y) along `angle`, `length` by `width`, a slide once `health` ticks of
// it have gone (its red line first)
enum class ZoneKind : u8 { None, Pool, Telegraph, Grenade, Wall, Strike, Fire, Field, Cloud, Lane };

struct Zone {
    u16 gen = 0;
    ZoneKind kind = ZoneKind::None;
    u8 owner = 255;               // seat; 255 the fauna
    Telegraph tele = Telegraph::None;
    i32 x = 0, y = 0, z = 0;
    i32 vx = 0, vy = 0, vz = 0;
    i32 radius = 0, length = 0, width = 0;
    u16 angle = 0;
    i32 ticks = 0, total = 0;
    i32 dps = 0, damage = 0, falloffQ8 = 0, shove = 0;
    i32 health = 0;
    int source = -1;              // the enemy whose attack it shows
};

enum class PickKind : u8 { None, Scrap, Health, Ammo, Powerup, Crate, Salvage };  // Salvage: SALVAGE's crate (carried to the pod)

struct Pickup {
    u16 gen = 0;
    PickKind kind = PickKind::None;
    i32 x = 0, y = 0;
    i32 value = 0;
    int powerup = -1;
    i32 ticks = 0;
    u8 seat = 255;                // scrap is each player's own: whose it is (255 the squad's)
    CrateKind crate = CrateKind::None;
};

enum class Ev : u8 {
    Shot, StreamOn, StreamOff, Hit, Kill, Spawn, Arrive, TeleStart, Attack, Explosion, Pool, Sweep, Lit, Pickup, Powerup, HeroHurt,
    HeroDown, Revive, Dash, Gadget, Overtime, OvertimeHit, Wave, Crate, End, ShieldBreak, ShieldBack, Bolt, Vent, Swap, Insurance,
    Drop, Landing, Nuke, Mark, PodWarn, PodLand, Blink,
    Frost,  // a hero's frost stacks changed (value: the stacks; flags 1: frozen, 2: thawed)
    Hazard,  // an arena hazard went off (kind: Hz; id: its index; flags 0 struck, 1 on, 2 off, 3 cracked, 4 a shot glanced
             // off it, 5 warned; value: a radius)
    Ink,     // a hero hit by ink (value: ticks; kind: the screen's share x256 / 2; x2, y2: where it came from)
    Beam,    // an enemy's beam fired (x, y to x2, y2, one segment an event; value: its width; kind: the enemy kind)
    Last = Beam
};

struct Event {
    Ev type;
    u8 seat = 255;
    u8 flags = 0;                 // crit, elite, squared...
    u8 kind = 0;
    i32 x = 0, y = 0;
    i32 x2 = 0, y2 = 0;
    i32 value = 0;
    u16 angle = 0;
    u16 id = 0;
};

enum class Phase : u8 { Drop, Fight, Breather, Done, Failed };

struct WorldConfig {
    const Content* content = nullptr;
    int contract = 0;
    int players = 1;
    int hero[4] = {0, 1, 2, 3};
    int primary[4] = {-1, -1, -1, -1}, heavy[4] = {-1, -1, -1, -1}, gadget[4] = {-1, -1, -1, -1}, suit[4] = {-1, -1, -1, -1};
    i32 weaponDamageQ8[4][2] = {{256, 256}, {256, 256}, {256, 256}, {256, 256}};  // level and rarity, from the kit
    u8 aimHelp[4] = {1, 1, 1, 1};  // a setting (GAME_DESIGN 2)
    u64 seed = 1;
    int tier = 2;                 // the director's cap
    int rank = 0;                 // 0 standard, 1 hazard, 2 hellpay
    bool endless = false;         // beats forever (OVERTIME, the benchmarks)
    bool overtime = false;        // OVERTIME mode (GAME_DESIGN 9): endless, and the budget grows a beat
};

// moves (x, y) out of the circle (cx, cy, r) to its rim
inline void pushOutOf(i32& x, i32& y, i32 cx, i32 cy, i32 r) {
    if (!within(x, y, cx, cy, r)) return;
    const u16 a = length(x - cx, y - cy) > 8 ? atan2A(y - cy, x - cx) : u16(0);
    x = cx + dirX(a, r + 1);
    y = cy + dirY(a, r + 1);
}

class World {
public:
    void init(const WorldConfig& cfg);
    void tick(const Input* inputs);  // one input a seat

    const Content& content() const { return *c_; }
    const ContractDef& contract() const { return *k_; }
    const ArenaDef& arena() const { return *a_; }
    int players() const { return cfg_.players; }
    u32 tickCount() const { return tick_; }
    Phase phase() const { return phase_; }
    int wave() const { return wave_; }
    // the director's beat in its wave; its shape drives the band's layer (AUDIO_DIRECTION 5); co-op sends the index
    int beatIndex() const { return beat_; }
    Shape beatShape() const {
        const WaveDef& w = k_->waves[wave_];
        return w.beatCount > 0 ? w.beats[clampv(beat_, 0, w.beatCount - 1)].shape : Shape::Trickle;
    }
    void netBeat(int beat) { beat_ = clampv(beat, 0, kMaxBeats - 1); }
    int waveCount() const { return k_->waveCount; }

    Player& player(int s) { return p_[s]; }
    const Player& player(int s) const { return p_[s]; }
    const Enemy& enemy(int i) const { return e_[i]; }
    const Projectile& projectile(int i) const { return pr_[i]; }
    const Zone& zone(int i) const { return z_[i]; }
    const Pickup& pickup(int i) const { return pk_[i]; }
    int aliveCount() const { return alive_; }
    int eventCount() const { return evCount_; }
    const Event& event(int i) const { return ev_[i]; }

    // The Sweep (GAME_DESIGN 3).
    i32 quadrantTicks(int q) const { return quad_[q]; }
    int quadrantSeat(int q) const { return quadSeat_[q]; }
    i32 anchorX() const { return ax_; }
    i32 anchorY() const { return ay_; }
    int multiplierStep() const { return mult_; }
    int sweeps() const { return sweeps_; }
    int beatsPlayed() const { return beatsPlayed_; }  // OVERTIME's score: the beats started
    i32 dropTicks() const { return dropTicks_; }
    int insuranceLeft(int s) const { return p_[s].claims; }
    i32 contractTicks() const { return fightTicks_; }
    i32 bossHealthShare() const;     // the biggest health bar on screen, x256 (-1 none)
    int bossKind() const;
    // the mission (GAME_DESIGN 7): its progress 0..256, the beacon, the marks left, LAST CALL's pod
    i32 objectiveQ8() const;
    i32 beaconX() const { return beaconX_; }
    i32 beaconY() const { return beaconY_; }
    bool hasBeacon() const { return k_->type == Mission::Hold || k_->type == Mission::Haul; }  // (HAUL's beacon is its hauler)
    int marksLeft() const { return marksTotal_ - marksKilled_; }
    bool podSite(i32& x, i32& y) const {
        x = siteX_, y = siteY_;
        return siteTicks_ > 0 || siteDown_;
    }
    bool podDown() const { return siteDown_; }
    // RUSH: the gate the squad heads for (its place; open once the kills reach `need`), or false past the last one
    bool rushGate(i32& x, i32& y, int& index, i32& need) const;

    u64 hash() const;
    const WorldConfig& config() const { return cfg_; }
    // Co-op (src/game/coop.cpp): a client's world is the host's, written by its snapshots; it never ticks.
    void netHeader(u32 tick, u8 phase, int wave, int mult, int sweeps, i32 fight, i32 drop, const i32* quadTicks, const int* quadSeats,
                   i32 ax, i32 ay, i32 objectiveQ8, int marksLeft, bool site, bool siteDown, i32 sx, i32 sy);
    // The host: a seat whose player left goes down where it stood (GAME_DESIGN 8).
    void forceDown(int seat);
    i32 threatSpent() const { return spent2_; }
    // The arena's hazards (hazards.cpp): bit i of the mask set while hazard i is on (a magnet), open (thin ice) or spent
    // (a puff cap); co-op sends the mask, the clocks follow contractTicks()
    u32 hazardMask() const { return hzMask_; }
    void netHazards(u32 mask) { hzMask_ = mask; }
    void netBeacon(i32 x, i32 y) { beaconX_ = x, beaconY_ = y; }  // (HAUL's hauler moves)
    const HazardDef* groundHazard(i32 x, i32 y) const;
    i32 hazardOffset(int i) const { return hz_[i].offset; }
    bool inFire(i32 x, i32 y) const;  // in lava or a lit flame stack (hazards.cpp)  // a clocked hazard's place in its cycle: (contract ticks + this) % every
    // BLACKOUT (mission.cpp): lamp l of the arena's sites.lamps is lit (hazardMask's bits 24 up); the nearest unlit one
    bool lampLit(int l) const { return (hzMask_ >> (24 + l)) & 1; }
    bool lampSite(i32 fromX, i32 fromY, i32& x, i32& y) const;
    // world 7 (enemies.cpp): a beam's path from (x, y) along `ang`, at most `range` long and `bounces` bends, off mirror
    // pillars (and the arena's unbroken crystals when `crystals`); it stops at a wall, or at enemy `self` once it has bent.
    // Returns the segments written (at most `cap`); *selfHit when it came back to `self`. The view draws Facet's with it.
    int traceBeam(i32 x, i32 y, u16 ang, i32 range, int bounces, int self, bool crystals, BeamSeg* out, int cap, bool* selfHit) const;
    // a blocker taken out (a broken shard cover or crystal): bit b of the arena's blockers
    bool blockerGone(int b) const { return (blockerOff_ >> b) & 1; }
    // a shot at (x, y) would stop on a wall or the arena's rim (the view ends a tracer there and sparks fly off it)
    bool shotBlocked(i32 x, i32 y) const { return blocked(x, y, 0, true); }
    // world 10: 0 while a boss with a second stage (the Board) stands, then 1 + that stage's phase (Executive Decision);
    // read from the enemies, so a co-op client gets the same. The arena's hazards with a `stage` wait for it.
    int bossStage() const;
    // in low gravity (a `low-gravity` hazard, its stage come): its traction x256, else 0
    i32 lowGravityQ8(i32 x, i32 y) const;

private:
    friend struct WorldAccess;
    // world.cpp
    void emit(const Event& e);
    void tickPlayers();
    void tickPlayer(int s);
    void tickPickups();
    void tickSweep();
    void tickContract();
    void tickMission();
    void startMission();
    void tickAffixes(int i);
    void lightQuadrant(i32 x, i32 y, int seat);
    void doSweep();
    void hurtPlayer(int s, i32 dmg, i32 fromX, i32 fromY);
    void frostPlayer(int s, i32 stacks);
    void reflectShot(int enemy, int seat, i32 dmg);
    // an enemy's shot from (x, y) along `ang` landing `dist` away, at `speed` units a tick (0: 0.5 m a tick)
    void enemyShot(int src, i32 x, i32 y, u16 ang, i32 dist, i32 speed, i32 dmg, i32 radius);
    void facetBeam(int i, u16 toTarget);     // Facet's endless beams (enemies.cpp)
    void turnPillars(u16 by, bool random);   // every mirror pillar turns `by` (or a random eighth each)
    void breakBlockerAt(i32 x, i32 y, i32 r);  // the blockers within r of (x, y) go (and the flow fields' cells)
    void setBlocker(int b, bool off);        // blocker b in or out (a sphincter door), and the flow fields' cells under it
    bool inBlocker(int b, i32 x, i32 y, i32 r) const;  // a body of radius r at (x, y) overlaps blocker b
    int freeZones() const;
    void hatch(int i);                       // an Egg Cluster's clock ran out (enemies.cpp)
    void dropBrood(int i);                   // a Carrier's brood falls where it is
    void tickChambers();                     // the Queen-Regent: her chambers and guards (mission.cpp)
    int chamber_ = 0;                        // ... the chamber she keeps to; when she came; her health then; under the floor
    i32 chamberSince_ = -1, chamberHealth_ = 0;
    bool hopping_ = false;
    void hitProp(int h, i32 dmg, int seat);  // shard cover or a live car takes damage; at none it breaks (hazards.cpp)
    void staggerPlayer(int s, i32 ticks);
    int howlers_[8] = {};                    // world 8: this tick's enemies whose aura speeds their kind (tickEnemies)
    int howlerCount_ = 0;
    int domes_[8] = {};                      // world 10: this tick's Legals whose dome stands (tickEnemies)
    int domeCount_ = 0;
    int stage_ = 0;                          // ... bossStage() this tick (tickHazards)
    int podIdx_[8] = {-1, -1, -1, -1, -1, -1, -1, -1};  // the Board's pods (tickBossNodes)
    bool podsUp_ = false;
    bool domeStops(i32 x0, i32 y0, i32 x1, i32 y1, i32 dmg, bool shock);  // a hero's shot from outside into a dome (weapons.cpp)
    void blinkPerch(int i);                  // the Auditor to a new perch (enemies.cpp)
    void turretHit(int h, i32 dmg, int seat);  // shots on a turret's post (hazards.cpp)
    struct Shatter { i32 x, y, r, dmg; int seat; } shatter_[32];  // shatters waiting for the next tick (a chain ripples)
    int shatterCount_ = 0;
    u64 blockerOff_ = 0;
    void giveScrap(int seat, i32 amount, i32 x, i32 y);
    void dropPickup(PickKind k, i32 x, i32 y, i32 value, int powerup, CrateKind crate, int seat);
    void applyPowerup(int pu, int seat);
    void anchor();
    bool blocked(i32 x, i32 y, i32 r, bool shot = false) const;
    void pushOut(i32& x, i32& y, i32 r, bool overLow = false) const;  // overLow: "low" blockers (water, lava) do not hold it
    // weapons.cpp
    void fire(int s, i32 dt);
    void tickProjectiles();
    void tickZones();
    void streamCone(int s, const WeaponDef& w, i32 dmg);
    void arcChain(int s, const WeaponDef& w, i32 dmg);
    int aimTarget(int s, u16 aim, u16 cone, i32 range) const;
    void spawnProjectile(int s, int weapon, u16 a, i32 damage, bool crit);
    void blast(i32 x, i32 y, i32 r, i32 dmg, i32 falloffQ8, i32 shove, int seat, bool hurtsHeroes, i32 heroDmg);
    void startOvertime(int s);
    void tickOvertime(int s);
    void throwGadget(int s);
    int addZone(ZoneKind k);
    // enemies.cpp
    int spawnEnemy(int kind, i32 x, i32 y, u16 affixes, bool elite, u8 arrival);
    void tickEnemies();
    void tickEnemy(int i, bool think);
    void enemyAttack(int i);
    void killEnemy(int i, int seat, i32 pushX, i32 pushY, bool lights);
    void buildFlow(int field);
    u16 flowDir(int field, i32 x, i32 y, bool& ok) const;
    int nearestPlayer(i32 x, i32 y, i32* d2 = nullptr) const;
    void separate();
    void buildGrid();
    void tickDirector();
    void startBeat();
    bool pickSpawn(const BeatDef& b, int kind, i32& x, i32& y, u8& arrival);
    i32 damageScaleQ8() const;
    i32 healthScaleQ8() const;
    i32 seatScaleQ8() const;
    // hazards.cpp
    void initHazards();
    void tickHazards();
    void lightPuffCap(int i, int seat, i32 fuse);
    i32 groundSpeedQ8(i32 x, i32 y) const;  // slow ground: the speed's share there, x256
public:
    // weapons.cpp: the one damage() (TECH_SPEC 3.2 step 5)
    i32 damageEnemy(int i, i32 dmg, int seat, Status st, i32 fromX, i32 fromY, i32 shove, bool crit, bool blastDamage);

private:
    WorldConfig cfg_;
    const Content* c_ = nullptr;
    const ContractDef* k_ = nullptr;
    const ArenaDef* a_ = nullptr;
    SimRng rng_, dirRng_, dropRng_, hzRng_;
    // world 4's rules (enemies.cpp): who fired last; bodies to raise; the linked ones coming back
    int lastFired_ = -1;
    struct Corpse { int kind; i32 x, y; u8 burnt; } corpse_[32];
    int corpseNext_ = 0;
    struct Regrow { int kind; i32 x, y, at; } regrow_[16];
    int regrowCount_ = 0;
    void tickTether(int i);
    // a rooted boss's nodes and arena rule (mission.cpp): which enemy each node is, when it fell, when it grows back
    void tickBossNodes();
    int bossIdx_ = -1;
    int nodeIdx_[8] = {-1, -1, -1, -1, -1, -1, -1, -1};
    u16 nodeGen_[8] = {};
    i32 nodeBack_[8] = {}, nodeDied_[8] = {};
    bool nodesStunned_ = false;
    i32 lampTicks_[8] = {};  // BLACKOUT: how long a hero has stood at each unlit lamp
    struct HzState { i32 offset, t, x, y; u8 steps, inside; i8 seat; i8 blocker; } hz_[kMaxHazards];  // blocker: a door's
    u32 hzMask_ = 0;
    u32 tick_ = 0;
    Phase phase_ = Phase::Drop;
    i32 dropTicks_ = 0, fightTicks_ = 0;

    Player p_[kMaxPlayers];
    Enemy e_[kMaxEnemies];
    Projectile pr_[kMaxProjectiles];
    Zone z_[kMaxZones];
    Pickup pk_[kMaxPickups];
    Event ev_[kMaxEvents];
    int evCount_ = 0;
    int alive_ = 0;

    // the Sweep
    i32 quad_[4] = {};
    int quadSeat_[4] = {-1, -1, -1, -1};
    u8 quadSeats_ = 0;
    i32 ax_ = 0, ay_ = 0;
    int mult_ = 0;
    i32 multDecay_ = 0;
    int sweeps_ = 0;

    // the director
    int wave_ = 0, beat_ = 0;
    i32 beatTick_ = 0;
    i32 beatSpent2_ = 0;
    int beatsPlayed_ = 0;
    i64 overtimeQ8_ = 256;  // OVERTIME: the budget's growth so far
    i32 spent2_ = 0;
    i32 breather_ = 0;
    i32 quadEmpty_[4] = {};
    int exactLeft_[2] = {}, eliteLeft_[2] = {};
    struct Pending { i32 at; int kind; i32 x, y; u16 affixes; u8 elite, arrival; } pend_[64];
    int pendCount_ = 0;
    bool waveDone_ = false;

    // the mission
    i32 objective_ = 0, objectiveTotal_ = 1;
    int haulLeg_ = 0, haulStopsLeft_ = 0;    // HAUL: the rail point the hauler heads for; the stops it has still to make
    i32 haulStop_ = 0;                       // ... ticks it still waits at this stop (an ambush)
    i32 nestSpawnIn_ = 0;                    // NEST: ticks till the nests next spawn
    i32 gateX_[4] = {}, gateY_[4] = {}, rushEndX_ = 0, rushEndY_ = 0;  // RUSH: its gates and its far end
    void haulAmbush();                       // HAUL: a stop's ambush round the hauler (mission.cpp)
    void throwCrate(int s);                  // SALVAGE: a carried crate thrown down the aim (mission.cpp)
    bool netClient_ = false;
    i32 netObjectiveQ8_ = 0;
    i32 beaconX_ = 0, beaconY_ = 0;
    int marksTotal_ = 0, marksSpawned_ = 0, marksKilled_ = 0;
    i32 markCd_ = 0;
    i32 siteX_ = 0, siteY_ = 0, siteTicks_ = 0;
    bool siteDown_ = false;
    bool bossSpawned_ = false, bossDead_ = false;
    i32 crateCd_ = 0;
    bool commanders_ = false;

    // flow fields: one a seat and one the objective's (index 4); rebuilt one a tick
    static constexpr int kFields = kMaxPlayers + 1;
    u16 flow_[kFields][kFlowW * kFlowH];
    u8 solid_[kFlowW * kFlowH];
    int flowNext_ = 0;
    i32 flowX0_ = 0, flowY0_ = 0;
    u16 queue_[kFlowW * kFlowH];

    // the enemies' collision grid, 2 m cells
    static constexpr int kGridW = 40, kGridH = 32;
    i16 gridHead_[kGridW * kGridH];
    i16 gridNext_[kMaxEnemies];
};

}  // namespace sq::sim
