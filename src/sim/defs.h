#pragma once
// What the simulation knows of the content (TECH_SPEC 3.3, 3.4; CONTENT 2): the vocabulary as enums and the design tables'
// rows as plain integer records. src/game/content_load.cpp fills them from the pack once, before World::init; the
// simulation never reads the pack or a float.

#include "sim/fixed.h"

namespace sq::sim {

enum class Pattern : u8 { Single, Burst, Auto, SpinUp, Alternate, Fan, FlatRow, ChargeRelease, Beam, Spray, Lob, Place, MeleeArc, Orbit, Salvo };
enum class Proj : u8 {
    Bullet, Slug, Pellet, Nail, Rocket, Grenade, BombletLine, Mortar, Flame, Jet, Fog, Pool, Arc, Beam, Rail, Orb, Disc, Returning,
    Seeker, Foam, Harpoon, Singularity, Wall, Strike
};
enum class Status : u8 { Burn, Shock, Acid, Frost, Mark, Stagger, Pin, Shrunk, Foamed, Gilded, Count, None = 255 };
enum class Move : u8 {
    Chase, Flank, KeepRange, Orbit, Charge, Leap, Burrow, Fly, Dive, Slide, Roll, Phase, Rooted, Pack, Guard, ShunLight, SeekLight, Flee
};
enum class Atk : u8 {
    None, Bite, Spit, Lob, Burst, Slam, Beam, Tether, Grab, Spawn, Hatch, Aura, Heal, Shield, Reflect, Cloud, Trail, Split, Clone, Mark,
    Push, Pull, Mine, Charge
};
enum class Def : u8 { None, FrontArmour, Curl, Parry, Invisible, ImmuneWhile, LinkedRegen, Bubble };
enum class Shape : u8 { Trickle, Build, Peak, Ambush, Siege };
enum class Mission : u8 { Sweep, Hold, Haul, Hunt, Nest, Salvage, Blackout, Rush, LastCall, Boss, Payday };
enum class Telegraph : u8 { None, Disc, Line, Ring };
enum Affix : u16 {
    kArmoured = 1, kVolatile = 2, kSwift = 4, kRegenerating = 8, kSplitting = 16, kShielded = 32, kMagnetic = 64, kFrenzied = 128,
    kVampiric = 256, kGiant = 512, kPhasing = 1024, kCommanding = 2048,
    kClone = 0x8000  // not an affix: a Mirage's copy (one hit kills it, it does no damage, it drops nothing)
};
enum class OvertimeKind : u8 { None, Lockdown, LiveWire, Backdraft, SiteClearance, Triage, Overbuild, DeadAir, BonusRound };

constexpr int kMaxWeapons = 80, kMaxEnemyKinds = 96, kMaxContracts = 130, kMaxWaves = 8, kMaxBeats = 6, kMaxMix = 6;
constexpr int kMaxHeroes = 8, kMaxPowerups = 40, kMaxGadgets = 16, kMaxSuits = 12, kMaxArenas = 64;
constexpr int kMaxBlockers = 64, kMaxSpawners = 32;

struct WeaponDef {
    char id[24];
    u8 heavy;              // the SWAP slot
    Pattern pattern;
    Proj proj;
    Status status;
    i32 periodQ8;          // ticks between shots, x256
    i32 count;             // pellets of a fan
    u16 spread;            // a shot's random spread, half-angle (angle units)
    u16 cone;              // a fan's angle or a spray's or beam's cone (full)
    i32 damage;            // hp units a projectile
    i32 dps;               // hp units a second (streams)
    i32 speed;             // units a tick
    i32 accel;             // units a tick a tick
    i32 range;             // units
    i32 radius;
    i32 blast, blastFalloffQ8, shove;
    i32 spinUpTicks, spinDownTicks;
    i32 applyTicks;        // a stream's ticks between applications
    i32 heatPerTick, coolPerTick;  // heat 0..65536
    i32 ammo;
    i32 moveQ8;
    i32 chains, chainRange;
    u8 aimHelp, pierces, sharedDamage;
    i32 statusEveryTicks;
};

struct AttackDef {
    Atk verb = Atk::None;
    i32 damage = 0, range = 0, radius = 0, width = 0, speed = 0;
    i32 windup = 0, cooldown = 0, trigger = 0, flight = 0, stunAfter = 0;
    Telegraph tele = Telegraph::None;
    i32 teleRadius = 0, teleLength = 0, teleWidth = 0;
    i32 poolRadius = 0, poolTicks = 0, poolDps = 0;
    u8 diesAfter = 0, onLanding = 0;
    i32 hold = 0, dragSpeed = 0;  // pull: how long it holds, how fast it drags (units a tick)
    Status status = Status::None;  // a bite's status on the hero (frost); `stacks` of it a bite
    i32 stacks = 0;
    i32 bounces = 0;               // a charge: times it glances off a wall and goes on
    i32 count = 1;                 // a spit: globs a volley
    // world 5
    u8 gate = 0;                   // 0 always; 1 only as a parry's `then` (the Deckcrab's lunge); 2 only once its tether
                                   // partner died (the Arc Eel's bite); 3 only grown (the Barnacle's mine, armedAtStage)
    i32 poolTractionQ8 = 0;        // its pool is a slick of this traction (the Inker)
    i32 inkTicks = 0, inkQ8 = 0;   // screenInk: seconds and the screen's share for the hero it hits
    i32 gap = 0;                   // a lob's `count` along a line, gapMetres apart (the Gullwing)
    // world 6
    u16 cone = 0;                  // a push's cone (the Bellows)
    i32 pushDist = 0;              // a push's metres
    i32 after = 0;                 // gate 4: ticks after the push that it follows (the Bellows' pull)
    int maxPools = 0;              // a lob's pools at one time (the Ladler; its next puts out its first)
    // world 7
    u16 spread = 0;                // a spit's `count` as a fan this wide (spreadDegrees) instead of side by side
    i32 lock = 0;                  // a beam: its line stops tracking this long before it fires (lockSeconds)
    u8 endless = 0, offCrystal = 0;  // a beam that never stops (Facet); one that bounces off the arena's crystals
    i32 dps = 0;                   // an endless beam's damage a second
    i32 sweep = 0;                 // an endless beam's turn (angle units a tick)
    i32 rolls = 0, openTicks = 0, wallStun = 0;  // a roll: after `rolls` charges (or one into a wall) it lies open
    // world 8
    i32 backstab = 0;              // a bite from behind (over 120 degrees off the hero's aim) does this instead
    i32 stunTicks = 0;             // status stagger: the hero can neither move nor fire this long
    int sprouts = -1;              // a lob's glob grows into this kind where it lands (the Podmortar's Creeper)
    u8 shootable = 0;              // ... and a hero's shot through it in the air bursts it
    // world 9
    u8 poolAcid = 0;               // its pool corrodes (status acid: the Nurse's spit)
    // world 10
    i32 markTicks = 0;             // a mark (the Auditor): the hero its line lands on takes tuning markQ8 of every hit this long
    u8 thenBlink = 0;              // after this attack it blinks to a new perch (move phase)
    i32 throwDist = 0, throwDamage = 0;  // a grab that carries and throws (the HR Mech): at the hold's end, this far, this much
    i32 freeShareQ8 = 0;           // ... and this share of its health in hits on it frees the hero (a dash does not)
};

struct EnemyDef {
    char id[24];
    i32 health, speed, radius;  // hp units, units a tick, units (radius: the body, for pushing and reach)
    i32 hitRadius;              // what shots, flames and blasts hit: the row's hitRadius, else the model's (content_load)
    i32 cost2;                  // threat points x2
    i32 scaleLoQ8, scaleHiQ8;
    u8 large, healthBar;
    u8 arrivalBurrow, arrivalEdge;
    Move move;
    i32 turn;                   // angle units a tick
    i32 keepRange, keepBand;
    i32 leapRange, leapFlight, leapCooldown;
    Telegraph leapTele;
    i32 leapTeleRadius;
    AttackDef attacks[2];
    int attackCount;
    Def defence;
    u16 defenceArc;
    i32 defenceTimesQ8;
    i32 curlTicks, openTicks;  // Curl: shot, it curls this long (shots come back), then stays open this long
    i32 deathBlastRadius, deathBlastEnemies, deathBlastHeroes;  // a death that bursts (unless it swelled)
    i32 scrap;
    i32 burrowStuck;           // a burrower's ticks stuck after it surfaces (move.stuckSeconds)
    u8 toVents;                // a burrower that comes up only at the arena's vents (spawners of kind 6)
    int broodKind;             // an attack `spawn`: the kind it drops (-1 none), how many, how often; its sacs
    i32 broodCount, broodEvery, sacs, sacShareQ8;
    i32 upTicks;               // ... and stays up this long before it goes down again (0: the cooldown's)
    i32 dartSpeed;             // orbit: a dart's speed (units a tick); its period is leapCooldown
    u8 armourIgnore;           // the front armour's ignoredBy: 1 blast, 2 flame, 4 arc
    // a boss (design/bosses.json): its weak point while stunned, a burrow's length by phase, the wounds' adds
    i32 weakQ8;                // damage x256 while it is stunned (256: none)
    int phaseCount;
    i32 phaseBelowQ8[3], phaseUnderTicks[3];  // a phase from this health share down; its burrow (0: the move's)
    int addsKind, addsCount;   // -1: none
    i32 addsFromQ8, addsStepQ8;  // from this health share, each step lost spawns addsCount
    // world 4's rules (rows' attacks and onDeath read as standing rules, not attacks)
    i32 auraRadius, auraTimesQ8;        // `aura`: heroes within take this much damage (the Lantern)
    i32 flashRadius, flashStun;         // onDeath.flash: enemies that shun light within are stunned this long
    i32 cloudRadius, cloudTicks;        // onDeath.cloud: a cloud a hero inside cannot see out of (the view's)
    i32 cloudViewQ8;                    //   ... its heroViewMetres, x256
    u8 targetFiredLast;                 // move.target "fired-last": it goes for whoever fired last
    i32 flyHeight;                      // move `fly`: its height (units)
    int tetherKind;                     // `tether`: a burning line to another of this kind within tetherRange (-1 none)
    i32 tetherRange, tetherDps;
    i32 linkTicks, linkRange;           // linked-regeneration: back after linkTicks unless no partner within linkRange lives
    u8 broodFromCorpses;                // `spawn` fromCorpses: raised from unburnt bodies of the kind within corpseRange
    i32 corpseRange;
    // a rooted boss with nodes (bosses.json `nodes`, the Mother Cap): the node kind at the arena's sites.boss.nodes, its
    // regrowth by phase; all dead inside one Sweep window stuns the boss stunTicks; `arenaRule.sporeRain`
    int nodeKind;                       // -1 none
    i32 nodeRegrow[3], stunTicks;
    int nodeNeed;                       // arms.headUpAfter: this many down at once (0: all inside one Sweep window)
    i32 rainEvery, rainRadius, rainDamage, rainWarn;
    // world 5's moves and defences
    u16 flankAngle;                     // flank: sideDegrees off the line to its target
    i32 parryTicks, parryCone, parryTimesQ8;  // parry: aimed at within parryCone, it holds parryTicks taking this much
                                              // from that hero, then its gate-1 attack
    int growStages;                     // grow: stages over growTicks, each a scale and health share
    i32 growTicks, growScaleQ8[4], growHealthQ8[4];
    i32 diveAway, diveTicks, diveLen, diveHeight;  // dive: away off screen, then down a line this long in diveTicks
    // world 6
    i32 trailTicks, trailDps, trailRadius;  // `trail`: flame on the floor behind it (heroes only)
    int splitInto, splitGens;           // `split` on death: into this many, this many times; each generation's numbers
    i32 splitHealth[3], splitScaleQ8[3], splitSpeed[3], splitDamageQ8[3];
    int splitCap;                       // pieces alive at most (a supervisor's pieceCap; 0 none)
    u8 noSplitIn;                       // a piece dying in lava or a lit flame stack does not split
    u8 targetMostHurt;                  // move.target "most-hurt-enemy" (the Fixer); fleeHeroes: keeps this far from heroes
    i32 fleeHeroes, healDps, healRange; // `heal`: per second within range to its patient
    u8 onRail;                          // move along the arena's sites.boss.rail (the Foreman) at railSpeed by phase
    i32 railSpeed[3];
    i32 ladleShareQ8, ladleSelfQ8;      // hits while it winds up or swings, to this share of its health, stun it
                                        // stunTicks and hurt it ladleSelfQ8 of its health (the Foreman's ladle)
    // world 7
    i32 shatterRadius, shatterDamage;   // onDeath.shatter: this much to everything within (heroes and its own kind)
    u16 reflectArc, reflectSpread;      // attack `reflect`: shots into its front face come back as a fan
    i32 reflectCount, reflectShareQ8;
    int cloneCount;                     // attack `clone`: copies that die in one hit and do no damage, each cloneEvery
    i32 cloneEvery, cloneHealth, cloneDamageQ8;
    i32 openTimesQ8;                    // defence.openDamageTimes: while it lies open after its rolls
    u8 breaksCrystals;                  // a roll that ends in one of the arena's crystals breaks it (The Gem)
    u16 turnStep;                       // `turn`: a mirror pillar turns turnStep clockwise each turnPerDamage on it
    i32 turnPerDamage;
    u8 phaseBeams[3];                   // an endless beam's beams by phase (Facet); their sweep; the spit by phase
    i32 phaseSweep[3], phaseSpitCount[3];
    u16 phaseSpitSpread[3];
    i32 pillarTurnEvery[3];             // every pillar turns an eighth this often (0 never)
    i32 selfShareQ8;                    // its own beam on it: this share of its health, then stunTicks open
    // world 8
    u8 risesNearHero;                   // a burrower that comes up 4 to 7 m from a hero (the Creeper), not at a spawner
    i32 revealDist, revealTicks;        // defence invisible: seen within revealDist of a hero, or revealTicks after a hit
    int auraOf;                         // attack aura on its own: enemies of this kind within auraEnemyRadius run faster
    i32 auraEnemyRadius, auraEnemySpeedQ8;
    int hesitateOf;                     // onDeath.hesitate: enemies of this kind within hesitateRadius stand stunned a while
    i32 hesitateRadius, hesitateTicks;
    i32 shieldHealth;                   // defence.shieldHealth: its front armour holds until this much has hit it
    // world 9
    u8 parryOnHit;                      // parry when "hit" (the Bladeguard): parryAfter after the first hit its blades come up
    i32 parryAfter;                     //   for parryTicks; shots of the kinds in parryDeflects (a bit a Proj) glance off meanwhile
    u32 parryDeflects;
    u8 parryLungeIfHit;                 //   and it lunges only at one who hit it while they were up
    int hatchKind;                      // hatch (the Egg Cluster): hatchCount of this kind when hatchTicks run out (-1 none)
    i32 hatchCount, hatchTicks, hatchHealthQ8;  // ... the hatchlings' share of their kind's health (x256; 0 all of it)
    u8 trailAcid;                       // its trail corrodes (the Reaver's)
    i32 deathPoolRadius, deathPoolTicks, deathPoolDps;  // onDeath.pool: acid where it dies
    u8 broodBehind;                     // spawn behind (the Carrier): it crosses over the squad and drops its brood behind them
    i32 broodHealthQ8;                  // a brood's share of its kind's health (x256; 0 all of it): larvae, fresh from the egg
    int wardKind[3];                    // move guard (the Royal Guard): the kinds it keeps to (-1 none); wardBoss: the boss
    u8 wardBoss;
    i32 guardRadius;                    //   ... within this of its ward
    // the Queen-Regent (bosses.json chambers, at the arena's sites.boss.chambers): her guards' kind and number by phase, how
    // long she keeps to a chamber by phase, the share of her health that sends her on, her time under the floor between
    int guardKind;
    i32 guardsByPhase[3], stayByPhase[3], leaveShareQ8, underTicks;
    // world 3, Permafrost (bosses.json plates, arenaRule lanes): a door a side (front, right, back, left of its facing), each
    // doorShareQ8 of its health; a hit on a standing door takes from it and doorTimesQ8 of it reaches the boss; a door down,
    // that side hits the core (weakQ8); a door falling, it kneels kneelTicks (the core open all round). Its lanes (the arena's
    // sites.boss.lanes): laneCount by phase each laneEvery, frozen laneTicks, laneWidth wide, red laneWarn first
    i32 doorShareQ8, doorTimesQ8, kneelTicks;
    int laneCount[3];
    i32 laneEvery, laneTicks, laneWidth, laneWarn;
    AttackDef laneCharge;               // ... and from phase laneChargePhase, its slide down its own lane (attack 2: a charge)
    int laneChargePhase;
    // world 10
    int groupOf;                        // arrival.group: the director sends this many at once from one spawner (the Interns)
    u8 flyFlow;                         // move fly, path "flow": round the walls by its target's flow field
    i32 perchMin, perchMax, perchFlee;  // move phase (the Auditor): it stands at a perch perchMin..perchMax from its target and
    i32 perchTicks;                     //   blinks to another after a thenBlink attack, a hero within perchFlee, or perchTicks
    i32 auraEnemyDamageQ8;              // attack aura `of: all` (auraOf -3, the Middle Manager): every other enemy within
                                        //   auraEnemyRadius runs auraEnemySpeedQ8 faster and hits this much harder
    i32 domeRadius, domeHealth, domeReturn;  // defence bubble (Legal): a dome nothing fired from outside gets into, worth
                                        //   domeHealth (times the health scale); shock breaks it; back domeReturn after
    int thenKind;                       // a boss's second stage (the Board's Executive Decision), where it fell (-1 none)
    u8 isThen;                          // ... this kind is one: the arena's staged hazards follow its phases
    int podKind;                        // the Board: its pods' kind at the arena's sites.boss.nodes; its health is theirs
    u8 litOpen;                         // a pod (a director's): hurt only while the quadrant it stands in is lit
    i32 sweepShareQ8;                   // ... and each Sweep takes this share of its health, lit or not
};

struct BeatDef {
    Shape shape;
    i32 ticks;
    i32 budget2;               // threat points x2, one player
    struct Mix { int kind; i32 weight; } mix[kMaxMix];
    int mixCount;
    struct Exact { int kind; i32 count; } elites[2], exactly[2];
    int eliteCount, exactCount;
    u16 eliteAffixes;
    u8 fromMask;               // quadrants allowed (bit 0 up, 1 right, 2 down, 3 left)
};

enum class CrateKind : u8 { None, HeavyAmmo, Powerup, Health, Scrap };

struct WaveDef {
    BeatDef beats[kMaxBeats];
    int beatCount;
    CrateKind crate;
};

struct ContractDef {
    char id[8];
    int world, number, index;
    Mission type;
    Mission shown;             // the planner's type for words and icons (type is the rule that runs it: NEST as HUNT ...)
    int arena;
    i32 parTicks;
    int sweepsForStar;
    WaveDef waves[kMaxWaves];
    int waveCount;
    int kitPrimary, kitHeavy, kitGadget, kitSuit;  // -1: the player's own
    u8 guideLines;
    // the mission's numbers (GAME_DESIGN 7)
    i32 objectiveTicks;        // HOLD's upload, LAST CALL's clock, PAYDAY's length
    int marks;                 // HUNT's marked elites
    int bossKind;              // BOSS and the supervisor: the kind, its affixes (-1 none)
    u16 bossAffixes;
    i32 relightTicks, safeRadius;  // BLACKOUT: a lamp's relight, a lit lamp's safe circle (the arena's sites.lamps)
    u8 generated;              // PLACEHOLDER: made by the generator, not the planner's row
    int scaleIndex;            // the index the difficulty curve reads (the index itself for the planner's rows)
    // the missions' own numbers (GAME_DESIGN 7; the rows' `haul`, `salvage`, `nest`): HAUL's hauler (its speed, the hero it
    // needs within haulNear, its stops and how long it waits at each); SALVAGE's quota, crates on the ground at once, a
    // carrier's speed share and throw; NEST's nests (count, health, what they spawn and how often, armour off their glow,
    // the glow's arc and turn)
    i32 haulSpeed, haulNear, haulStopTicks;
    int haulStops;
    int quota, crateCount;
    i32 carryQ8, throwDist;
    int nestCount;
    i32 nestHealth, nestEvery, nestArmourQ8, nestTurn;
    u16 nestArc;
    struct NestMix { int kind; i32 weight; } nestMix[4];
    int nestMixCount;
    int gateCount;              // RUSH: its gates (checkpoints on the way to the far end), the kills each needs to open
    i32 gateKills[4];
};

struct HeroDef {
    char id[16];
    int rank;
    i32 shield;                 // 0: the suit's
    OvertimeKind overtime;
    i32 otTicks, otRadius, otDamage, otWidth, otCount, otRate;
    // passives
    u8 dashKnocksSmall, immuneOwnBlast;
    i32 voltEvery, voltArcDamage, voltArcTargets, voltArcRange;
    i32 reviveTimesQ8;
    i32 firstShotTimesQ8, quietTicks, gadgetCdQ8;
    i32 burnTimesQ8, dashFlameTicks, blastTimesQ8;
};

struct PowerupDef {
    char id[24];
    i32 ticks;
    i32 fireRateQ8;             // 256: none
    i32 absorb;                 // hp units
    u8 nuke;
    i32 nukeEliteShareQ8;
};

struct GadgetDef {
    char id[24];
    i32 cooldownTicks, flightTicks, fuseTicks, bounces;
    i32 damage, radius, falloffQ8, shove;
};

struct SuitDef {
    char id[24];
    i32 health, shield, speedQ8;
};

// An arena's hazard (CONTENT 2): the kinds are tools/content.py's HAZARD_KINDS; the ones this code runs are named.
constexpr int kMaxHazards = 24;
enum class Hz : u8 {
    None, SlowGround, Cloud, FallingProp, DeepWater, Dark, Slick, Crusher, Magnet, ThinIce, Vent, ChainExplosive, HealPool, WaveLane, Lightning,
    Edge, Lava, Conveyor, FlameStack, Reflector, Gust, ExplodingProp, FallingSign, Flood, Acid, RhythmDoor, DropEgg, LaserGrid,
    Turret, LowGravity, BreakableWall
};
struct HazardDef {
    u8 kind, flags;               // flags: 1 lifts enemies, 2 bends bullets, 4 lit by burn, 8 heals enemies, 16 conducts, 32 corrodes,
                                  // 64 heroes only
    i32 x, y, a, b;               // units: a the radius (or width), b the depth
    i32 every, warn, lasts, off;  // ticks
    i32 damage;                   // kHp
    i32 valueQ8;                  // x256: a speed or traction share, a drag in m/s, a heal in hp/s, steps, view metres
    i32 chain;                    // units: the chain's reach, or a region's bound
    i8 region;                    // a region (falling props): 1 x, 2 y, negative for "<"
    i32 phase;                    // ticks into `every` it goes off (phaseSeconds); -1: several of a kind take turns
    i32 count, shareQ8, amount;   // world 9: a drop-egg's hatchlings; a cocoon's teeth, the share that hold them, the others' scrap
    // world 10: the boss stage it waits for (0 none: World::bossStage), a broken window's pull (units a tick) and its reach
    int stage;
    i32 pull, reach;
};

struct ArenaDef {
    char id[24];
    i32 sizeX, sizeY;           // units, centred on 0
    i32 podX, podY;
    struct Blocker { u8 box; i32 x, y, a, b; u16 yaw; u8 low; } blockers[kMaxBlockers];  // low: stops feet, not shots
    int blockerCount;
    struct Spawner { u8 kind; i32 x, y; u8 quadrant; } spawners[kMaxSpawners];  // kind: 0 burrow, 1 edge, 2 nest, 3 pod, 4 door, 5 sky
    int spawnerCount;
    HazardDef hazards[kMaxHazards];
    int hazardCount;
    i32 rx, ry;                 // the playable ellipse's half axes (an `edge` hazard is outside it)
    u8 hasBossSite;             // sites.boss: where a rooted boss stands, its nodes (or arms)
    i32 bossX, bossY;
    i32 nodeX[8], nodeY[8];
    int nodeCount;
    i32 lampX[8], lampY[8];     // sites.lamps (BLACKOUT)
    int lampCount;
    i32 railX[16], railY[16];   // sites.boss.rail: a loop the Foreman runs
    int railCount;
    i32 laneX0[8], laneY0[8], laneX1[8], laneY1[8];  // sites.boss.lanes: where Permafrost freezes the floor (world 3)
    int laneCount;
    i32 haulX[8], haulY[8];     // sites.haul: HAUL's rail, start to end; sites.crates: SALVAGE's crates; sites.nests: NEST's
    int haulCount;
    i32 crateX[8], crateY[8];
    int crateCount;
    i32 nestX[8], nestY[8];
    int nestCount;
    u8 hasRushEnd;              // sites.rush.end: RUSH's pod at the far end; sites.rush.gates: its gates on the way
    i32 rushX, rushY;
    i32 gateX[4], gateY[4];
    int gateCount;
    const u8* ground;           // 0.5 m cells from the arena's -x,-y corner: 0, or 1 + the hazard covering it (in the pack)
    int groundW, groundH;
};

// Every loose number the rules use (design/tuning.json), in the simulation's units.
struct Tuning {
    i32 runSpeed, accelTicks, stopTicks, heroRadius, health, shield, shieldRegen, shieldDelay;
    i32 dashDist, dashTicks, dashSafeTicks, dashCharges, dashRecharge;
    i32 aimTurn, aimHelpCone, aimHelpBend, autoFireRange, shotPad;
    i32 ventTicks, gadgetThrow, pickupRadius, magnetRadius;
    i32 sweepWindow, swShockR, swShockDmg, swKnock, sqShockR, sqShockDmg;
    i32 multSteps[7];
    i32 multDecay, swOvertime, sqOvertime, swShieldGain;
    i32 otMax, otPerKill, otPerElite;  // x256
    i32 aliveCap[3], minSpawnDist, emptyQuadTicks, breatherTicks, breatherCrateQ8, spawnLead, eliteInPlaceOf, farThink;
    i32 eliteHealthQ8, eliteScrap, eliteModQ8;
    i32 threatScaleQ8[4], bossHealthQ8[4], crateScaleQ8[4];
    i32 crawlSpeed, bleedTicks, reviveTicks, reviveRadius, reviveHealth, reviveSafeTicks, podReturnHealth, insuranceClaims,
        insuranceTicks, insuranceKnock;
    i32 healthGrowthQ16, damageGrowthQ16;  // per contract index, x65536
    i32 burnDps, burnTicks, shockStun, shockJumpRange, shockJumpQ8;
    i32 frostSlowQ8, frostMax, frostTicks, freezeTicks;  // frost on a hero: slow a stack, the most, how long they last, the freeze
    i32 healthPack, heavyAmmoQ8, powerupTicks;
    i32 critChanceQ8, critTimesQ8;
    i32 armouredArc, armouredQ8, volatileRadius, volatileDamage, volatileTicks, swiftQ8;
    i32 regenQ16PerTick, regenAfterTicks, shieldedQ8, shieldedReturnTicks, magneticRange, frenziedBelowQ8, vampNeighbourRange,
        giantScaleQ8, phaseDist, phaseTicks, commandRange, commandQ8;
    i32 bossLightsQ8;
    i32 scrapPerThreat;
    i32 overtimeGrowthQ8;  // OVERTIME: the budget's growth a beat, x256
    i32 acidTicks, acidQ8;  // status acid on a hero (corroded): how long, the damage it takes x256
    i32 markQ8;             // status mark on a hero (an Auditor's): the damage it takes x256
};

struct Content {
    Tuning t;
    WeaponDef weapons[kMaxWeapons];
    int weaponCount = 0;
    EnemyDef enemies[kMaxEnemyKinds];
    int enemyCount = 0;
    ContractDef contracts[kMaxContracts];
    int contractCount = 0;
    HeroDef heroes[kMaxHeroes];
    int heroCount = 0;
    PowerupDef powerups[kMaxPowerups];
    int powerupCount = 0;
    GadgetDef gadgets[kMaxGadgets];
    int gadgetCount = 0;
    SuitDef suits[kMaxSuits];
    int suitCount = 0;
    ArenaDef arenas[kMaxArenas];
    int arenaCount = 0;
    // world 9's hazards name kinds the vocabulary fixes: a drop-egg is an Egg Cluster, a cocoon's teeth are Skitters (-1 none)
    int eggKind = -1, toothKind = -1;
    int nestKind = -1;  // NEST's nests: the vocabulary's `nest` row
};

}  // namespace sq::sim
