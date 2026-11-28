#include "game/content_load.h"

#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
#include <cstring>

#include "content/assets.h"
#include "content/mesh.h"
#include "core/log.h"
#include "core/tuning.h"

namespace sq {

using namespace sim;

namespace {

bool g_ok = true;

// float design numbers into the simulation's units (rounded once, here; the same float gives the same integer everywhere)
i32 rnd(double v) { return i32(std::floor(v + 0.5)); }
i32 metres(float m) { return rnd(double(m) * kOne); }
i32 speedU(float mps) { return rnd(double(mps) * kOne / kTicksPerSecond); }
i32 ticks(float s) { return rnd(double(s) * kTicksPerSecond); }
i32 hp(float v) { return rnd(double(v) * kHp); }
i32 q8(float v) { return rnd(double(v) * 256); }
u16 angle(float deg) { return u16(rnd(double(deg) * 65536.0 / 360.0)); }

int pick(const char* s, const char* const* names, int n, const char* where) {
    if (s)
        for (int i = 0; i < n; ++i)
            if (!std::strcmp(s, names[i])) return i;
    SQ_ERR("content: %s: %s is not in the vocabulary", where, s ? s : "(none)");
    g_ok = false;
    return 0;
}

const char* kPatterns[] = {"single", "burst", "auto", "spin-up", "alternate", "fan", "flat-row", "charge-release", "beam", "spray",
                           "lob", "place", "melee-arc", "orbit", "salvo"};
const char* kProjs[] = {"bullet", "slug", "pellet", "nail", "rocket", "grenade", "bomblet-line", "mortar", "flame", "jet", "fog", "pool",
                        "arc", "beam", "rail", "orb", "disc", "returning", "seeker", "foam", "harpoon", "singularity", "wall", "strike"};
const char* kStatuses[] = {"burn", "shock", "acid", "frost", "mark", "stagger", "pin", "shrunk", "foamed", "gilded"};
const char* kMoves[] = {"chase", "flank", "keep-range", "orbit", "charge", "leap", "burrow", "fly", "dive", "slide", "roll", "phase",
                        "rooted", "pack", "guard", "shun-light", "seek-light", "flee"};
const char* kAtks[] = {"none", "bite", "spit", "lob", "burst", "slam", "beam", "tether", "grab", "spawn", "hatch", "aura", "heal", "shield",
                       "reflect", "cloud", "trail", "split", "clone", "mark", "push", "pull", "mine", "charge"};
const char* kDefs[] = {"none", "front-armour", "curl", "parry", "invisible", "immune-while", "linked-regeneration", "bubble"};
const char* kShapes[] = {"trickle", "build", "peak", "ambush", "siege"};
const char* kMissions[] = {"sweep", "hold", "haul", "hunt", "nest", "salvage", "blackout", "rush", "last-call", "boss", "payday"};
const char* kTeles[] = {"none", "disc", "line", "ring"};
const char* kAffixes[] = {"armoured", "volatile", "swift", "regenerating", "splitting", "shielded", "magnetic", "frenzied", "vampiric",
                          "giant", "phasing", "commanding"};
const char* kQuads[] = {"up", "right", "down", "left"};
const char* kOvertimes[] = {"none", "lockdown", "live_wire", "backdraft", "site_clearance", "triage", "overbuild", "dead_air", "bonus_round"};

void copyId(char* dst, int n, const char* src) { std::snprintf(dst, size_t(n), "%s", src ? src : ""); }

void loadTuning(Tuning& t) {
    t.runSpeed = speedU(tun("hero.runSpeed"));
    t.accelTicks = maxv(1, ticks(tun("hero.accelSeconds")));
    t.stopTicks = maxv(1, ticks(tun("hero.stopSeconds")));
    t.heroRadius = metres(tun("hero.radius"));
    t.health = hp(tun("hero.health"));
    t.shield = hp(tun("hero.shield"));
    t.shieldRegen = rnd(double(tun("hero.shieldRegenPerSecond")) * kHp / kTicksPerSecond);
    t.shieldDelay = ticks(tun("hero.shieldDelay"));
    t.dashDist = metres(tun("hero.dashMetres"));
    t.dashTicks = maxv(1, ticks(tun("hero.dashSeconds")));
    t.dashSafeTicks = ticks(tun("hero.dashSafeSeconds"));
    t.dashCharges = rnd(tun("hero.dashCharges"));
    t.dashRecharge = ticks(tun("hero.dashRechargeSeconds"));
    t.aimTurn = rnd(double(tun("hero.aimTurnDegreesPerSecond")) * 65536.0 / 360.0 / kTicksPerSecond);
    t.aimHelpCone = angle(tun("hero.aimHelpConeDegrees"));
    t.aimHelpBend = angle(tun("hero.aimHelpBendDegrees"));
    t.shotPad = metres(tunf(0, "hero.shotPaddingMetres"));
    t.autoFireRange = metres(tun("hero.autoFireRange"));
    t.ventTicks = ticks(tun("hero.ventSeconds"));
    t.gadgetThrow = metres(tun("hero.gadgetThrowMetres"));
    t.pickupRadius = metres(tun("hero.pickupRadius"));
    t.magnetRadius = metres(tun("hero.scrapMagnetRadius"));
    t.sweepWindow = ticks(tun("sweep.windowSeconds"));
    t.swShockR = metres(tun("sweep.shockwaveMetres"));
    t.swShockDmg = hp(tun("sweep.shockwaveDamage"));
    t.swKnock = metres(tun("sweep.shockwaveKnockback"));
    t.sqShockR = metres(tun("sweep.squaredMetres"));
    t.sqShockDmg = hp(tun("sweep.squaredDamage"));
    for (int k = 0; k < 7; ++k) t.multSteps[k] = rnd(tunf(1, "sweep.multiplierSteps.%d", k));
    t.multDecay = ticks(tun("sweep.multiplierDecaySeconds"));
    t.swOvertime = q8(tun("sweep.overtime"));
    t.sqOvertime = q8(tun("sweep.overtimeSquared"));
    t.swShieldGain = hp(tun("sweep.shieldGain"));
    t.otMax = q8(tun("overtime.max"));
    t.otPerKill = q8(tun("overtime.perKill"));
    t.otPerElite = q8(tun("overtime.perElite"));
    t.aliveCap[0] = rnd(tun("director.aliveCap.low"));
    t.aliveCap[1] = rnd(tun("director.aliveCap.medium"));
    t.aliveCap[2] = rnd(tun("director.aliveCap.high"));
    t.minSpawnDist = metres(tun("director.minSpawnDistance"));
    t.emptyQuadTicks = ticks(tun("director.emptyQuadrantSeconds"));
    t.breatherTicks = ticks(tun("director.breatherSeconds"));
    t.breatherCrateQ8 = q8(tun("director.breatherCrateChance"));
    t.spawnLead = rnd(tun("director.spawnLeadTicks"));
    t.eliteInPlaceOf = rnd(tun("director.eliteInPlaceOf"));
    t.farThink = metres(tun("director.farThinkMetres"));
    t.eliteHealthQ8 = q8(tun("elite.healthTimes"));
    t.eliteScrap = rnd(tun("elite.scrapTimes"));
    t.eliteModQ8 = q8(tun("elite.modChance"));
    for (int k = 0; k < 4; ++k) {
        t.threatScaleQ8[k] = q8(tunf(1, "coop.threatScale.%d", k));
        t.bossHealthQ8[k] = q8(tunf(1, "coop.bossHealthScale.%d", k));
        t.crateScaleQ8[k] = q8(tunf(1, "coop.crateScale.%d", k));
    }
    t.crawlSpeed = speedU(tun("coop.crawlSpeed"));
    t.bleedTicks = ticks(tun("coop.bleedOutSeconds"));
    t.reviveTicks = ticks(tun("coop.reviveSeconds"));
    t.reviveRadius = metres(tun("coop.reviveRadius"));
    t.reviveHealth = hp(tun("coop.reviveHealth"));
    t.reviveSafeTicks = ticks(tun("coop.reviveSafeSeconds"));
    t.podReturnHealth = hp(tun("coop.podReturnHealth"));
    t.insuranceClaims = rnd(tun("coop.insuranceClaims"));
    t.insuranceTicks = ticks(tun("coop.insuranceSeconds"));
    t.insuranceKnock = metres(tun("coop.insuranceKnockback"));
    t.healthGrowthQ16 = rnd(double(tun("difficulty.healthGrowth")) * 65536);
    t.damageGrowthQ16 = rnd(double(tun("difficulty.damageGrowth")) * 65536);
    t.burnDps = hp(tun("statuses.burn.damagePerSecond"));
    t.burnTicks = ticks(tun("statuses.burn.seconds"));
    t.shockStun = ticks(tun("statuses.shock.stunSeconds"));
    t.shockJumpRange = metres(tun("statuses.shock.jumpMetres"));
    t.shockJumpQ8 = q8(tun("statuses.shock.jumpDamageShare"));
    t.frostSlowQ8 = q8(tunf(0, "statuses.frost.slowPerStack"));
    t.frostMax = rnd(tunf(0, "statuses.frost.maxStacks"));
    t.frostTicks = ticks(tunf(0, "statuses.frost.stackSeconds"));
    t.freezeTicks = ticks(tunf(0, "statuses.frost.freezeSeconds"));
    t.healthPack = hp(tun("pickups.healthPack"));
    t.heavyAmmoQ8 = q8(tun("pickups.heavyAmmoShare"));
    t.powerupTicks = ticks(tun("pickups.powerupSeconds"));
    t.critChanceQ8 = q8(tun("feel.critChance"));
    t.critTimesQ8 = q8(tun("feel.critTimes"));
    t.scrapPerThreat = rnd(tun("economy.scrapPerThreat"));
    t.overtimeGrowthQ8 = q8(tun("modes.overtimeBudgetGrowth"));
    t.acidTicks = ticks(tunf(5, "statuses.acid.seconds"));  // a corroded hero (world 9's acid)
    t.acidQ8 = q8(tunf(1.15f, "statuses.acid.damageTakenTimes"));
    t.markQ8 = q8(tunf(1.3f, "statuses.mark.damageTakenTimes"));  // a marked hero (world 10's Auditor)
    // the affixes P2 uses (design/affixes.json)
    t.armouredArc = angle(tun("affixes.0.frontArcDegrees", 140));
    t.armouredQ8 = q8(tun("affixes.0.damageTimes", 0.5f));
    t.volatileRadius = metres(tun("affixes.1.onDeath.blastRadius", 4));
    t.volatileDamage = hp(tun("affixes.1.onDeath.damage", 30));
    t.volatileTicks = ticks(tun("affixes.1.onDeath.telegraphSeconds", 0.5f));
    t.swiftQ8 = q8(tun("affixes.2.speedTimes", 1.5f));
    t.regenQ16PerTick = rnd(double(tun("affixes.3.healSharePerSecond", 0.03f)) * 65536 / kTicksPerSecond);
    t.regenAfterTicks = ticks(tun("affixes.3.afterUnhurtSeconds", 3));
    t.shieldedQ8 = q8(tun("affixes.5.bubbleHealthShare", 0.3f));
    t.shieldedReturnTicks = ticks(tun("affixes.5.returnsAfterSeconds", 6));
    t.magneticRange = metres(tun("affixes.6.bendsBulletsMetres", 4));
    t.frenziedBelowQ8 = q8(tun("affixes.7.belowHealthShare", 0.5f));
    t.vampNeighbourRange = metres(tun("affixes.8.healsNeighboursMetres", 5));
    t.giantScaleQ8 = q8(tun("affixes.9.scaleTimes", 1.6f));
    t.phaseDist = metres(tun("affixes.10.blinkMetres", 5));
    t.phaseTicks = ticks(tun("affixes.10.everySeconds", 4));
    t.commandRange = metres(tun("affixes.11.auraMetres", 8));
    t.commandQ8 = q8(tun("affixes.11.othersSpeedTimes", 1.3f));
    t.bossLightsQ8 = q8(tun("sweep.bossLightsPerHealthFraction"));
}

// PLACEHOLDER (docs/PROGRESS.md, "Waiting on the planner"): the campaign's contracts the planner has not written yet are
// made here from CONTENT 9's mission table and contract 1.1's shape, so the board can be played end to end. Every row the
// planner adds to design/contracts.json replaces its generated twin. The same generator makes the Daily Contract (P8).
void generateContract(const Content& c, int world, int number, ContractDef& k) {
    // CONTENT 9: the twelve contracts of each world by mission type
    static const char* kTable[10][12] = {
        {"SW", "HO", "SW", "NE", "SA", "PD", "HA", "HU", "SW", "LC", "SV", "BO"}, {"SW", "RU", "HO", "HU", "SA", "PD", "NE", "HA", "RU", "LC", "SV", "BO"},
        {"HA", "SW", "HO", "RU", "NE", "PD", "SA", "HU", "HO", "LC", "SV", "BO"}, {"BL", "SW", "NE", "BL", "HO", "PD", "HU", "SA", "BL", "LC", "SV", "BO"},
        {"HO", "SW", "SA", "RU", "HU", "PD", "HA", "NE", "LC", "HO", "SV", "BO"}, {"RU", "HO", "SA", "SW", "HA", "PD", "NE", "HU", "RU", "LC", "SV", "BO"},
        {"HU", "SW", "BL", "HO", "RU", "PD", "SA", "NE", "HA", "LC", "SV", "BO"}, {"SW", "HA", "HU", "BL", "SA", "PD", "RU", "HO", "NE", "LC", "SV", "BO"},
        {"NE", "SW", "HO", "NE", "BL", "PD", "HU", "RU", "SA", "LC", "SV", "BO"}, {"SW", "HO", "RU", "SA", "HU", "PD", "BL", "HA", "NE", "LC", "SV", "BO"}};
    const char* code = kTable[clampv(world, 1, 10) - 1][clampv(number, 1, 12) - 1];
    k = ContractDef{};
    std::snprintf(k.id, sizeof k.id, "%d.%d", world, number);
    k.world = world;
    k.number = number;
    k.index = (world - 1) * 12 + number;
    k.generated = 1;
    // PLACEHOLDER: with six weapons (at most x2.77 by level, x1.35 by rarity) the planner's curve (health x26.7 at 120) cannot
    // be met; generated contracts read the curve at 0.4 of their index until the planner's weapons and rows arrive.
    k.scaleIndex = 1 + ((world - 1) * 12 + number - 1) * 3 / 10;
    // the world's own arenas in turn once the planner has made them (assets/arena/wNN_*), else arena 0
    k.arena = 0;
    {
        char prefix[8];
        std::snprintf(prefix, sizeof prefix, "w%02d_", world);
        int found = 0;
        for (int a = 0; a < c.arenaCount; ++a) found += !std::strncmp(c.arenas[a].id, prefix, 4);
        for (int a = 0, seen = 0; a < c.arenaCount && found > 0; ++a)
            if (!std::strncmp(c.arenas[a].id, prefix, 4) && seen++ == (number - 1) % found) k.arena = a;
    }
    k.kitPrimary = k.kitHeavy = -1;
    k.kitGadget = k.kitSuit = 0;
    // the rules this build has; the rest run as their nearest (NE as HUNT, SA and HA as HOLD, RU as LAST CALL, BL as SWEEP)
    struct Map {
        const char* code;
        Mission m;
    };
    static const Map kMap[] = {{"SW", Mission::Sweep}, {"HO", Mission::Hold}, {"HU", Mission::Hunt}, {"LC", Mission::LastCall},
                               {"PD", Mission::Payday}, {"SV", Mission::Boss}, {"BO", Mission::Boss}, {"NE", Mission::Hunt},
                               {"SA", Mission::Hold}, {"HA", Mission::Hold}, {"RU", Mission::LastCall}, {"BL", Mission::Sweep}};
    k.type = Mission::Sweep;
    for (const Map& m : kMap)
        if (!std::strcmp(m.code, code)) k.type = m.m;
    static const Map kShown[] = {{"NE", Mission::Nest}, {"SA", Mission::Salvage}, {"HA", Mission::Haul}, {"RU", Mission::Rush},
                                 {"BL", Mission::Blackout}};
    k.shown = k.type;
    for (const Map& m : kShown)
        if (!std::strcmp(m.code, code)) k.shown = m.m;
    const double grow = 1.0 + 0.008 * (k.index - 1);
    k.parTicks = ticks(float(180 + 8 * number + 12 * (world - 1)));
    k.sweepsForStar = 2 + (world - 1) * 4 / 9;
    k.objectiveTicks = ticks(k.type == Mission::Payday ? 75.0f : (k.type == Mission::LastCall ? 150.0f + 6 * world : 110.0f + 5 * world));
    k.marks = 3 + world / 3;
    // par by the mission's own clock (the bake's window is 0.8 to 1.3 of it)
    if (k.type == Mission::Hunt) k.parTicks = ticks(float(25 * k.marks + 5));
    if (k.type == Mission::Payday) k.parTicks = ticks(80.0f);
    if (k.type == Mission::LastCall) k.parTicks = k.objectiveTicks + ticks(15.0f);
    if (k.type == Mission::Hold) k.parTicks = rnd(double(k.objectiveTicks) * 2.0);
    if (k.type == Mission::Boss) k.parTicks = ticks(float(95 + 5 * world));
    // the world's fauna: this build has world 1's five; a world's first four contracts bring them in one or two at a time
    const int skitter = enemyIndex(c, "skitter"), spitter = enemyIndex(c, "spitter"), burster = enemyIndex(c, "burster"),
              hopper = enemyIndex(c, "hopper"), maul = enemyIndex(c, "maul");
    const int kinds = world == 1 ? minv(number + 1, 5) : 5;
    k.bossKind = (k.type == Mission::Boss) ? maul : -1;
    k.bossAffixes = number == 11 ? u16(kGiant | kCommanding) : u16(kGiant | kArmoured);  // the supervisor of CONTENT 3.11; the boss a stand-in
    const int waves = k.type == Mission::Payday ? 1 : (3 + (world >= 4) + (number >= 7));
    k.waveCount = waves;
    for (int w = 0; w < waves; ++w) {
        WaveDef& wd = k.waves[w];
        wd = WaveDef{};
        wd.crate = w == 1 ? CrateKind::HeavyAmmo : (w == 2 ? CrateKind::Powerup : CrateKind::None);
        const bool siege = k.type == Mission::LastCall || k.type == Mission::Hold;
        const Shape shapes[3] = {siege ? Shape::Siege : Shape::Trickle, siege ? Shape::Siege : Shape::Build, Shape::Peak};
        const i32 secs[3] = {10, 26, 14};
        const double budgets[3] = {14, 70, 60};
        wd.beatCount = k.type == Mission::Payday ? 1 : 3;
        for (int b = 0; b < wd.beatCount; ++b) {
            BeatDef& bd = wd.beats[b];
            bd = BeatDef{};
            bd.shape = k.type == Mission::Payday ? Shape::Trickle : shapes[b];
            bd.ticks = ticks(float(k.type == Mission::Payday ? 75 : secs[b] + 2 * w));
            bd.budget2 = rnd(2.0 * budgets[b] * (1.0 + 0.25 * w) * grow * (k.type == Mission::Payday ? 0.4 : 1.0));
            bd.fromMask = (b == 0 && w == 2 && k.type == Mission::Sweep) ? u8(1 | 4) : u8(15);
            if (b == 0 && w == 2 && k.type == Mission::Sweep) bd.shape = Shape::Ambush;
            auto add = [&](int kind, i32 weight) {
                if (kind >= 0 && bd.mixCount < kMaxMix) bd.mix[bd.mixCount++] = {kind, weight};
            };
            add(skitter, 6);
            if (kinds >= 2) add(spitter, 2);
            if (kinds >= 3) add(burster, 2);
            if (kinds >= 4) add(hopper, 2);
            if (bd.shape == Shape::Peak && k.index >= 3) {
                bd.elites[bd.eliteCount++] = {skitter, 1 + (k.index >= 30) + (k.index >= 70)};
                bd.eliteAffixes = u16(1 << (k.index % 12));
            }
            if (bd.shape == Shape::Peak && w == waves - 1 && kinds >= 5 && maul >= 0 && k.type != Mission::Boss) {
                add(maul, 3);
                bd.exactly[bd.exactCount++] = {maul, 1 + (k.index >= 40)};
            }
        }
    }
}

Telegraph tele(const char* base) {
    const char* k = textf("%s.kind", base);
    return k ? Telegraph(pick(k, kTeles, countOf(kTeles), base)) : Telegraph::None;
}

void loadWeapon(int i, WeaponDef& w) {
    char where[48];
    std::snprintf(where, sizeof where, "weapons.%d", i);
    copyId(w.id, sizeof w.id, textf("weapons.%d.id", i));
    w.heavy = std::strcmp(textf("weapons.%d.slot", i) ? textf("weapons.%d.slot", i) : "", "heavy") == 0;
    w.pattern = Pattern(pick(textf("weapons.%d.pattern.kind", i), kPatterns, countOf(kPatterns), where));
    w.proj = Proj(pick(textf("weapons.%d.projectile.kind", i), kProjs, countOf(kProjs), where));
    const char* st = textf("weapons.%d.projectile.status", i);
    w.status = st ? Status(pick(st, kStatuses, countOf(kStatuses), where)) : Status::None;
    const float rate = tunf(1, "weapons.%d.pattern.rate", i);
    w.periodQ8 = rnd(double(kTicksPerSecond) * 256 / double(maxv(rate, 0.01f)));
    w.count = rnd(tunf(1, "weapons.%d.pattern.count", i));
    w.spread = angle(tunf(0, "weapons.%d.projectile.spreadDegrees", i));
    w.cone = angle(tunf(tunf(0, "weapons.%d.pattern.angleDegrees", i), "weapons.%d.pattern.coneDegrees", i));
    w.damage = hp(tunf(0, "weapons.%d.projectile.damage", i));
    w.dps = hp(tunf(0, "weapons.%d.projectile.damagePerSecond", i));
    w.speed = speedU(tunf(0, "weapons.%d.projectile.speed", i));
    w.accel = rnd(double(tunf(0, "weapons.%d.projectile.accel", i)) * kOne / (kTicksPerSecond * kTicksPerSecond));
    w.range = metres(tunf(tunf(10, "weapons.%d.pattern.range", i), "weapons.%d.projectile.range", i));
    w.radius = metres(tunf(0.1f, "weapons.%d.projectile.radius", i));
    w.blast = metres(tunf(0, "weapons.%d.projectile.blastMetres", i));
    w.blastFalloffQ8 = q8(tunf(0, "weapons.%d.projectile.blastFalloff", i));
    w.shove = metres(tunf(0, "weapons.%d.projectile.shoveMetres", i));
    w.spinUpTicks = ticks(tunf(0, "weapons.%d.pattern.spinUpSeconds", i));
    w.spinDownTicks = ticks(tunf(0, "weapons.%d.pattern.spinDownSeconds", i));
    w.applyTicks = maxv(1, rnd(kTicksPerSecond / double(maxv(tunf(10, "weapons.%d.pattern.ticksPerSecond", i), 1.0f))));
    w.heatPerTick = rnd(double(tunf(0, "weapons.%d.heat.perSecond", i)) * 65536 / kTicksPerSecond);
    w.coolPerTick = rnd(double(tunf(0, "weapons.%d.heat.coolPerSecond", i)) * 65536 / kTicksPerSecond);
    w.ammo = rnd(tunf(0, "weapons.%d.ammo", i));
    w.moveQ8 = q8(tunf(1, "weapons.%d.moveSpeed", i));
    w.chains = rnd(tunf(0, "weapons.%d.projectile.chains", i));
    w.chainRange = metres(tunf(0, "weapons.%d.projectile.chainMetres", i));
    w.aimHelp = tunf(0, "weapons.%d.aimHelp", i) > 0.5f;
    w.pierces = tunf(0, "weapons.%d.projectile.pierces", i) > 0.5f;
    w.sharedDamage = tunf(0, "weapons.%d.projectile.sharedDamage", i) > 0.5f;
    w.statusEveryTicks = ticks(tunf(0, "weapons.%d.projectile.statusEverySeconds", i));
}

void loadAttack(const char* base, AttackDef& a) {
    a.verb = Atk(pick(textf("%s.verb", base), kAtks, countOf(kAtks), base));
    a.damage = hp(tunf(0, "%s.damage", base));
    a.range = metres(tunf(0, "%s.range", base));
    a.radius = metres(tunf(0, "%s.radius", base));
    a.width = metres(tunf(0, "%s.width", base));
    a.speed = speedU(tunf(0, "%s.speed", base));
    a.windup = ticks(tunf(0, "%s.windup", base));
    a.cooldown = ticks(tunf(0, "%s.cooldown", base));
    a.trigger = metres(tunf(0, "%s.trigger", base));
    a.flight = ticks(tunf(0, "%s.flightSeconds", base));
    a.stunAfter = ticks(tunf(0, "%s.stunnedAfterSeconds", base));
    char tb[96];
    std::snprintf(tb, sizeof tb, "%s.telegraph", base);
    a.tele = tele(tb);
    a.teleRadius = metres(tunf(0, "%s.telegraph.radius", base));
    a.teleLength = metres(tunf(0, "%s.telegraph.length", base));
    a.teleWidth = metres(tunf(0, "%s.telegraph.width", base));
    a.poolRadius = metres(tunf(0, "%s.pool.radius", base));
    a.poolTicks = ticks(tunf(0, "%s.pool.seconds", base));
    a.poolDps = hp(tunf(0, "%s.pool.damagePerSecond", base));
    a.diesAfter = tunf(0, "%s.diesAfter", base) > 0.5f;
    const char* on = textf("%s.on", base);
    a.onLanding = on && !std::strcmp(on, "landing");
    a.hold = ticks(tunf(0, "%s.seconds", base));
    a.dragSpeed = speedU(tunf(0, "%s.dragSpeed", base));
    const char* st = textf("%s.status", base);
    a.status = st ? Status(pick(st, kStatuses, countOf(kStatuses), base)) : Status::None;
    a.stacks = rnd(tunf(st ? 1 : 0, "%s.stacks", base));
    a.bounces = rnd(tunf(0, "%s.bounces", base));
    a.count = maxv(1, rnd(tunf(1, "%s.count", base)));
    a.poolTractionQ8 = q8(tunf(0, "%s.pool.traction", base));
    a.inkTicks = ticks(tunf(0, "%s.screenInk.seconds", base));
    a.inkQ8 = q8(tunf(0, "%s.screenInk.share", base));
    a.gap = metres(tunf(0, "%s.gapMetres", base));
    if (tunHasf("%s.armedAtStage", base)) a.gate = 3;
    if (a.verb == Atk::Mine) a.count = maxv(1, rnd(tunf(8, "%s.shards", base)));
    a.cone = angle(tunf(0, "%s.coneDegrees", base));
    a.pushDist = metres(tunf(0, "%s.metres", base));
    a.maxPools = rnd(tunf(0, "%s.maxPools", base));
    a.after = ticks(tunf(0, "%s.afterPushSeconds", base));
    if (a.after > 0) a.gate = 4;  // the Bellows' pull: only after its push
    if (a.verb == Atk::Pull && a.dragSpeed == 0 && a.pushDist > 0) {  // `metres` over `seconds` (1 s when the row has none)
        if (a.hold == 0) a.hold = kTicksPerSecond;
        a.dragSpeed = maxv(1, a.pushDist / a.hold);
    }
    // world 7: a fan of shards, a beam that tracks then locks (or never stops), a roll that ends open
    a.spread = angle(tunf(0, "%s.spreadDegrees", base));
    a.lock = ticks(tunf(0, "%s.lockSeconds", base));
    a.endless = tunf(0, "%s.endless", base) > 0.5f;
    a.offCrystal = tunf(0, "%s.reflectsOffCrystal", base) > 0.5f;
    a.dps = hp(tunf(0, "%s.damagePerSecond", base));
    a.sweep = rnd(double(tunf(0, "%s.sweepDegreesPerSecond", base)) * 65536.0 / 360.0 / kTicksPerSecond);
    a.rolls = rnd(tunf(0, "%s.rolls", base));
    a.openTicks = ticks(tunf(0, "%s.thenOpenSeconds", base));
    a.wallStun = ticks(tunf(0, "%s.wallStunSeconds", base));
    // world 8: a backstab, a stagger, a grab's hold, a seed that sprouts (its kind by id once every kind is loaded)
    a.backstab = hp(tunf(0, "%s.backstabDamage", base));
    a.stunTicks = ticks(tunf(0, "%s.stunSeconds", base));
    a.shootable = tunf(0, "%s.shootable", base) > 0.5f;
    if (a.verb == Atk::Grab) a.hold = ticks(tunf(2, "%s.holdSeconds", base));
    a.sprouts = textf("%s.sprouts", base) ? -2 : -1;
    // world 9: a pool that corrodes (the Nurse's spit)
    const char* ps = textf("%s.pool.status", base);
    a.poolAcid = ps && !std::strcmp(ps, "acid");
    // world 10: a mark's length, a blink after it (then: phase), a grab that carries and throws and what frees its hero
    a.markTicks = ticks(tunf(0, "%s.markSeconds", base));
    const char* then = textf("%s.then", base);
    a.thenBlink = then && !std::strcmp(then, "phase");
    a.throwDist = metres(tunf(0, "%s.throw.metres", base));
    a.throwDamage = hp(tunf(0, "%s.throw.damage", base));
    a.freeShareQ8 = q8(tunf(0, "%s.freeAfterHealthShare", base));
}

void loadEnemy(int i, EnemyDef& e) {
    e = EnemyDef{};  // every field a row leaves out is zero (toVents, upTicks...)
    char where[48];
    std::snprintf(where, sizeof where, "enemies.%d", i);
    copyId(e.id, sizeof e.id, textf("enemies.%d.id", i));
    e.health = hp(tunf(10, "enemies.%d.health", i));
    e.speed = speedU(tunf(3, "enemies.%d.speed", i));
    e.radius = metres(tunf(0.5f, "enemies.%d.radius", i));
    e.hitRadius = metres(tunf(0, "enemies.%d.hitRadius", i));  // 0: from the model (loadContent)
    e.cost2 = rnd(double(tunf(1, "enemies.%d.cost", i)) * 2);
    const float sc = tunf(1, "enemies.%d.scale", i);
    e.scaleLoQ8 = q8(sc * tunf(1, "enemies.%d.scaleJitter.0", i));
    e.scaleHiQ8 = q8(sc * tunf(1, "enemies.%d.scaleJitter.1", i));
    const char* size = textf("enemies.%d.size", i);
    e.large = size && !std::strcmp(size, "large");
    e.healthBar = tunf(0, "enemies.%d.healthBar", i) > 0.5f;
    for (int k = 0; k < 4; ++k) {
        const char* a = textf("enemies.%d.arrival.%d", i, k);
        if (!a) break;
        if (!std::strcmp(a, "burrow")) e.arrivalBurrow = 1;
        if (!std::strcmp(a, "edge")) e.arrivalEdge = 1;
    }
    if (!e.arrivalBurrow && !e.arrivalEdge) e.arrivalEdge = 1;
    char base[64];
    std::snprintf(base, sizeof base, "enemies.%d.move", i);
    e.move = Move(pick(textf("%s.verb", base), kMoves, countOf(kMoves), base));
    e.turn = rnd(double(tunf(360, "%s.turnDegreesPerSecond", base)) * 65536.0 / 360.0 / kTicksPerSecond);
    e.keepRange = metres(tunf(0, "%s.range", base));
    e.keepBand = metres(tunf(1, "%s.band", base));
    e.leapRange = e.keepRange;
    e.leapFlight = ticks(tunf(0.7f, "%s.flightSeconds", base));
    e.leapCooldown = ticks(tunf(3, "%s.cooldown", base));
    char tb[96];
    std::snprintf(tb, sizeof tb, "%s.telegraph", base);
    e.leapTele = tele(tb);
    e.leapTeleRadius = metres(tunf(0, "%s.telegraph.radius", base));
    e.burrowStuck = ticks(tunf(0, "%s.stuckSeconds", base));
    e.dartSpeed = speedU(tunf(0, "%s.dartSpeed", base));
    if (e.move == Move::Orbit) e.leapCooldown = ticks(tunf(2.5f, "%s.dartEverySeconds", base));
    if (e.move == Move::Burrow) {  // a burrow travels under the ground to its mark (TECH_SPEC; bosses.json's burrow steps)
        e.leapRange = metres(tunf(40, "%s.range", base));
        e.leapFlight = ticks(tunf(2.5f, "%s.underSeconds", base));
        e.leapCooldown = ticks(tunf(6, "%s.cooldown", base));  // PLACEHOLDER: the row has no cooldown; bosses.json loops it
        const char* between = textf("%s.between", base);
        e.toVents = between && !std::strcmp(between, "sites.vents");  // the Ventworm: up only at the arena's vents
        e.upTicks = ticks(tunf(0, "%s.upSeconds", base));
    }
    e.weakQ8 = 256;
    e.phaseCount = 0;
    e.addsKind = -1;
    e.attackCount = 0;
    for (int k = 0; k < 2; ++k) {
        std::snprintf(base, sizeof base, "enemies.%d.attacks.%d", i, k);
        if (!textf("%s.verb", base)) break;
        loadAttack(base, e.attacks[k]);
        ++e.attackCount;
    }
    e.armourIgnore = 0;
    for (int k = 0; k < 6; ++k) {
        const char* by = textf("enemies.%d.defence.ignoredBy.%d", i, k);
        if (!by) break;
        if (!std::strcmp(by, "blast")) e.armourIgnore |= 1;
        if (!std::strcmp(by, "flame")) e.armourIgnore |= 2;
        if (!std::strcmp(by, "arc")) e.armourIgnore |= 4;
    }
    std::snprintf(base, sizeof base, "enemies.%d.defence", i);
    const char* dv = textf("%s.verb", base);
    e.defence = dv ? Def(pick(dv, kDefs, countOf(kDefs), base)) : Def::None;
    e.defenceArc = angle(tunf(0, "%s.arcDegrees", base));
    e.defenceTimesQ8 = q8(tunf(1, "%s.damageTimes", base));
    e.curlTicks = ticks(tunf(0, "%s.reflectSeconds", base));
    e.openTicks = ticks(tunf(0, "%s.openSeconds", base));
    e.deathBlastRadius = metres(tunf(0, "enemies.%d.onDeath.unlessSwelling.blast.radius", i));
    e.deathBlastEnemies = hp(tunf(0, "enemies.%d.onDeath.unlessSwelling.blast.damageToEnemies", i));
    e.deathBlastHeroes = hp(tunf(0, "enemies.%d.onDeath.unlessSwelling.blast.damageToHeroes", i));
    e.scrap = rnd(tunf(1, "enemies.%d.scrap", i));
    // world 4's standing rules (the attack verbs aura and tether are not swung: tickEnemy skips them)
    e.tetherKind = e.nodeKind = -1;
    for (int k = 0; k < e.attackCount; ++k) {
        if (e.attacks[k].verb == Atk::Aura) {
            e.auraRadius = metres(tunf(0, "enemies.%d.attacks.%d.radius", i, k));
            e.auraTimesQ8 = q8(tunf(1, "enemies.%d.attacks.%d.heroDamageTakenTimes", i, k));
        }
        if (e.attacks[k].verb == Atk::Tether) {
            e.tetherRange = metres(tunf(10, "enemies.%d.attacks.%d.range", i, k));
            e.tetherDps = hp(tunf(0, "enemies.%d.attacks.%d.damagePerSecond", i, k));
            e.tetherKind = -2;  // by id once every kind is loaded (loadContent)
        }
        if (e.attacks[k].verb == Atk::Spawn && tunf(0, "enemies.%d.attacks.%d.fromCorpses", i, k) > 0.5f) {
            e.broodFromCorpses = 1;
            e.corpseRange = metres(tunf(12, "enemies.%d.attacks.%d.corpseMetres", i, k));
        }
    }
    // world 7: a Shardling's shatter, a Prism's reflection, a Mirage's copies, a Geode's open core, a mirror pillar's
    // turn, Facet's endless beam (its phases from bosses.json)
    e.shatterRadius = metres(tunf(0, "enemies.%d.onDeath.shatter.radius", i));
    e.shatterDamage = hp(tunf(0, "enemies.%d.onDeath.shatter.damage", i));
    for (int k = 0; k < e.attackCount; ++k) {
        const Atk v = e.attacks[k].verb;
        if (v == Atk::Reflect) {
            e.reflectArc = angle(tunf(120, "enemies.%d.attacks.%d.arcDegrees", i, k));
            e.reflectCount = maxv(1, rnd(tunf(1, "enemies.%d.attacks.%d.returns.count", i, k)));
            e.reflectSpread = angle(tunf(0, "enemies.%d.attacks.%d.returns.spreadDegrees", i, k));
            e.reflectShareQ8 = q8(tunf(1, "enemies.%d.attacks.%d.returns.damageShare", i, k));
        }
        if (v == Atk::Clone) {
            e.cloneCount = maxv(1, rnd(tunf(1, "enemies.%d.attacks.%d.count", i, k)));
            e.cloneEvery = maxv(1, ticks(tunf(10, "enemies.%d.attacks.%d.everySeconds", i, k)));
            e.cloneHealth = hp(tunf(1, "enemies.%d.attacks.%d.cloneHealth", i, k));
            e.cloneDamageQ8 = q8(tunf(0, "enemies.%d.attacks.%d.cloneDamageShare", i, k));
        }
        if (v == Atk::Beam && e.attacks[k].endless)
            for (int p = 0; p < 3; ++p) e.phaseBeams[p] = 1, e.phaseSweep[p] = e.attacks[k].sweep;
    }
    e.openTimesQ8 = q8(tunf(0, "enemies.%d.defence.openDamageTimes", i));
    // world 8: where a Creeper rises, a Stalker's cover, a howl's reach, a pack's pause, a riot shield
    const char* rises = textf("enemies.%d.rises", i);
    e.risesNearHero = rises && !std::strcmp(rises, "near-a-hero");
    e.revealDist = e.defence == Def::Invisible ? metres(tunf(4, "enemies.%d.defence.revealMetres", i)) : 0;
    e.revealTicks = ticks(tunf(1, "enemies.%d.defence.revealSeconds", i));
    e.auraOf = e.hesitateOf = -1;
    for (int k = 0; k < e.attackCount; ++k)
        if (e.attacks[k].verb == Atk::Aura && textf("enemies.%d.attacks.%d.of", i, k)) {
            e.auraOf = -2;  // by id once every kind is loaded (loadContent)
            e.auraEnemyRadius = metres(tunf(10, "enemies.%d.attacks.%d.radius", i, k));
            e.auraEnemySpeedQ8 = q8(tunf(1, "enemies.%d.attacks.%d.enemySpeedTimes", i, k));
        }
    if (textf("enemies.%d.onDeath.hesitate.of", i)) {
        e.hesitateOf = -2;
        e.hesitateRadius = metres(tunf(15, "enemies.%d.onDeath.hesitate.radius", i));
        e.hesitateTicks = ticks(tunf(2, "enemies.%d.onDeath.hesitate.seconds", i));
    }
    e.shieldHealth = hp(tunf(0, "enemies.%d.defence.shieldHealth", i));
    e.turnStep = angle(tunf(0, "enemies.%d.turn.degrees", i));
    e.turnPerDamage = hp(tunf(0, "enemies.%d.turn.perDamage", i));
    e.flashRadius = metres(tunf(0, "enemies.%d.onDeath.flash.radius", i));
    e.flashStun = ticks(tunf(0, "enemies.%d.onDeath.flash.stunSeconds", i));
    e.cloudRadius = metres(tunf(0, "enemies.%d.onDeath.cloud.radius", i));
    e.cloudTicks = ticks(tunf(0, "enemies.%d.onDeath.cloud.seconds", i));
    e.cloudViewQ8 = q8(tunf(0, "enemies.%d.onDeath.cloud.heroViewMetres", i));
    const char* target = textf("enemies.%d.move.target", i);
    e.targetFiredLast = target && !std::strcmp(target, "fired-last");
    if (e.move == Move::Fly) e.flyHeight = metres(tunf(1.5f, "enemies.%d.move.height", i));
    // world 5: flank, parry and its lunge, the Arc Eel's bite once widowed, grow, dive
    e.flankAngle = angle(tunf(60, "enemies.%d.move.sideDegrees", i));
    if (e.defence == Def::Parry) {
        e.parryTicks = ticks(tunf(1, "enemies.%d.defence.holdSeconds", i));
        e.parryCone = angle(tunf(12, "enemies.%d.defence.aimConeDegrees", i));
        e.parryTimesQ8 = q8(tunf(0.1f, "enemies.%d.defence.damageTimes", i));
        if (e.attackCount < 2 && textf("enemies.%d.defence.then.verb", i)) {
            AttackDef& a = e.attacks[e.attackCount++];
            a = AttackDef{};
            a.verb = Atk::Charge, a.gate = 1;
            a.range = metres(tunf(5, "enemies.%d.defence.then.metres", i));
            a.speed = speedU(tunf(11, "enemies.%d.defence.then.speed", i));
            a.damage = hp(tunf(0, "enemies.%d.defence.then.damage", i));
            a.width = e.radius * 2, a.windup = 1, a.stunAfter = ticks(0.4f);  // PLACEHOLDER: 0.4 s still after the lunge
        }
    }
    for (int k = 0; k < e.attackCount && e.attackCount < 2; ++k)
        if (tunHasf("enemies.%d.attacks.%d.onPartnerDeath.bite.damage", i, k)) {
            AttackDef& a = e.attacks[e.attackCount++];
            a = AttackDef{};
            a.verb = Atk::Bite, a.gate = 2;
            a.damage = hp(tunf(10, "enemies.%d.attacks.%d.onPartnerDeath.bite.damage", i, k));
            a.range = metres(tunf(1, "enemies.%d.attacks.%d.onPartnerDeath.bite.range", i, k));
            a.cooldown = ticks(tunf(0.6f, "enemies.%d.attacks.%d.onPartnerDeath.bite.cooldown", i, k));
            a.windup = ticks(0.2f);  // PLACEHOLDER: the row names no windup
            break;
        }
    e.growStages = minv(4, rnd(tunf(0, "enemies.%d.grow.stages", i)));
    e.growTicks = ticks(tunf(0, "enemies.%d.grow.seconds", i));
    for (int s = 0; s < e.growStages; ++s) {
        e.growScaleQ8[s] = q8(tunf(1, "enemies.%d.grow.scales.%d", i, s));
        e.growHealthQ8[s] = q8(tunf(1, "enemies.%d.grow.healthShares.%d", i, s));
    }
    // world 6: trail, split, heal and its patient, the rail
    for (int k = 0; k < e.attackCount; ++k) {
        char ab[48];
        std::snprintf(ab, sizeof ab, "enemies.%d.attacks.%d", i, k);
        const Atk v = e.attacks[k].verb;
        if (v == Atk::Trail) {
            e.trailTicks = ticks(tunf(2, "%s.seconds", ab));
            e.trailDps = hp(tunf(0, "%s.damagePerSecond", ab));
            e.trailRadius = metres(tunf(1, "%s.width", ab)) / 2;
            const char* ts = textf("%s.status", ab);
            e.trailAcid = ts && !std::strcmp(ts, "acid");  // the Reaver's
        }
        if (v == Atk::Split) {
            e.splitInto = rnd(tunf(2, "%s.into", ab));
            e.splitGens = minv(3, rnd(tunf(1, "%s.generations", ab)));
            const float base = maxv(1.0f, tunf(1, "enemies.%d.attacks.0.damage", i));
            for (int g = 0; g < 3; ++g) {
                e.splitHealth[g] = hp(tunf(10, "%s.healths.%d", ab, g));
                e.splitScaleQ8[g] = q8(tunf(0.5f, "%s.scales.%d", ab, g));
                e.splitSpeed[g] = speedU(tunf(3, "%s.speeds.%d", ab, g));
                e.splitDamageQ8[g] = q8(tunf(base, "%s.damages.%d", ab, g) / base);
            }
        }
        if (v == Atk::Heal) {
            e.healDps = hp(tunf(0, "%s.perSecond", ab));
            e.healRange = metres(tunf(6, "%s.range", ab));
        }
    }
    e.targetMostHurt = target && !std::strcmp(target, "most-hurt-enemy");
    e.fleeHeroes = metres(tunf(0, "enemies.%d.move.fleeHeroesMetres", i));
    const char* along = textf("enemies.%d.move.along", i);
    e.onRail = along && !std::strcmp(along, "sites.boss.rail");
    for (i32& s : e.railSpeed) s = e.speed;
    if (e.move == Move::Dive) {
        e.diveAway = ticks(tunf(4, "enemies.%d.move.awaySeconds", i));
        e.diveTicks = ticks(tunf(1.5f, "enemies.%d.move.diveSeconds", i));
        e.diveLen = metres(tunf(30, "enemies.%d.move.lineMetres", i));
        e.diveHeight = metres(tunf(2, "enemies.%d.move.height", i));
    }
    if (e.defence == Def::LinkedRegen) {
        e.linkTicks = ticks(tunf(3, "enemies.%d.defence.unlessPartnersDieWithinSeconds", i));
        e.linkRange = metres(tunf(10, "enemies.%d.defence.linkMetres", i));
    }
    // world 9: a parry that comes on a hit, a hatch, acid where it dies, a flier's crash, a guard and its wards, a pass over
    // the squad (kinds named by id are found once every kind is loaded: loadContent)
    if (e.defence == Def::Parry) {
        const char* when = textf("enemies.%d.defence.when", i);
        e.parryOnHit = when && !std::strcmp(when, "hit");
        e.parryAfter = ticks(tunf(0.6f, "enemies.%d.defence.afterSeconds", i));
        for (int k = 0; k < 8; ++k) {
            const char* pk = textf("enemies.%d.defence.deflects.%d", i, k);
            if (!pk) break;
            e.parryDeflects |= 1u << pick(pk, kProjs, countOf(kProjs), where);
        }
        e.parryLungeIfHit = tunf(0, "enemies.%d.defence.then.onlyIfHitWhileParrying", i) > 0.5f;
    }
    e.hatchKind = e.guardKind = -1;
    for (int k = 0; k < e.attackCount; ++k) {
        if (e.attacks[k].verb == Atk::Hatch) {
            e.hatchKind = -2;
            e.hatchCount = maxv(1, rnd(tunf(6, "enemies.%d.attacks.%d.count", i, k)));
            e.hatchTicks = ticks(tunf(8, "enemies.%d.attacks.%d.seconds", i, k));
            e.hatchHealthQ8 = q8(tunf(0, "enemies.%d.attacks.%d.healthShare", i, k));
        }
        if (e.attacks[k].verb == Atk::Spawn && tunf(0, "enemies.%d.attacks.%d.behind", i, k) > 0.5f) e.broodBehind = 1;
        if (e.attacks[k].verb == Atk::Spawn) e.broodHealthQ8 = q8(tunf(0, "enemies.%d.attacks.%d.healthShare", i, k));
    }
    e.deathPoolRadius = metres(tunf(0, "enemies.%d.onDeath.pool.radius", i));
    e.deathPoolTicks = ticks(tunf(0, "enemies.%d.onDeath.pool.seconds", i));
    e.deathPoolDps = hp(tunf(0, "enemies.%d.onDeath.pool.damagePerSecond", i));
    if (tunHasf("enemies.%d.onDeath.crash.radius", i)) {  // shot down, it falls on heroes and its own alike
        e.deathBlastRadius = metres(tunf(3, "enemies.%d.onDeath.crash.radius", i));
        e.deathBlastEnemies = e.deathBlastHeroes = hp(tunf(0, "enemies.%d.onDeath.crash.damage", i));
    }
    // world 10: a group's size, a perch, an aura on every other kind, a dome, a director's pod (a boss's pods and second
    // stage are bosses.json's: loadContent)
    e.groupOf = maxv(1, rnd(tunf(1, "enemies.%d.arrivalGroup", i)));
    const char* path = textf("enemies.%d.move.path", i);
    e.flyFlow = path && !std::strcmp(path, "flow");
    if (e.move == Move::Phase) {
        e.perchMin = metres(tunf(9, "enemies.%d.move.perchMinMetres", i));
        e.perchMax = metres(tunf(13, "enemies.%d.move.perchMaxMetres", i));
        e.perchFlee = metres(tunf(5, "enemies.%d.move.fleeHeroesMetres", i));
        e.perchTicks = ticks(tunf(8, "enemies.%d.move.perchSeconds", i));
    }
    for (int k = 0; k < e.attackCount; ++k) {
        const char* of = e.attacks[k].verb == Atk::Aura ? textf("enemies.%d.attacks.%d.of", i, k) : nullptr;
        if (!of || std::strcmp(of, "all")) continue;
        e.auraOf = -3, e.auraRadius = 0;
        e.auraEnemyDamageQ8 = q8(tunf(1, "enemies.%d.attacks.%d.enemyDamageTimes", i, k));
    }
    if (e.defence == Def::Bubble) {
        e.domeRadius = metres(tunf(5, "enemies.%d.defence.radius", i));
        e.domeHealth = hp(tunf(100, "enemies.%d.defence.health", i));
        e.domeReturn = ticks(tunf(10, "enemies.%d.defence.returnsAfterSeconds", i));
    }
    e.thenKind = e.podKind = -1;
    e.litOpen = tunf(0, "enemies.%d.openWhenLit", i) > 0.5f;
    e.sweepShareQ8 = q8(tunf(0, "enemies.%d.sweepHealthShare", i));
    e.wardKind[0] = e.wardKind[1] = e.wardKind[2] = -1;
    if (e.move == Move::Guard) {
        e.guardRadius = metres(tunf(6, "enemies.%d.move.radius", i));
        for (int k = 0; k < 3; ++k) {
            const char* w = textf("enemies.%d.move.wards.%d", i, k);
            if (!w) break;
            if (!std::strcmp(w, "boss")) e.wardBoss = 1;
            else e.wardKind[k] = -2;
        }
    }
}

u8 quadMask(const char* base) {
    u8 m = 0;
    for (int k = 0; k < 4; ++k) {
        const char* q = textf("%s.%d", base, k);
        if (!q) break;
        m |= u8(1 << pick(q, kQuads, 4, base));
    }
    return m ? m : 15;
}

// "contracts.0.waves.1.beats.0.mix." walked by name: enemy id -> weight
template <typename F>
void walkPrefix(const char* prefix, F f) {
    const size_t n = std::strlen(prefix);
    for (int i = tunLowerBound(prefix); i < tuningCount(); ++i) {
        const char* name = tunNameAt(i);
        if (std::strncmp(name, prefix, n) != 0) break;
        f(name + n, tunValueAt(i));
    }
}

void loadContract(const Content& c, int i, ContractDef& k) {
    char where[48];
    std::snprintf(where, sizeof where, "contracts.%d", i);
    copyId(k.id, sizeof k.id, textf("contracts.%d.id", i));
    k.world = rnd(tunf(1, "contracts.%d.world", i));
    k.number = rnd(tunf(1, "contracts.%d.number", i));
    k.index = rnd(tunf(1, "contracts.%d.index", i));
    k.type = Mission(pick(textf("contracts.%d.type", i), kMissions, countOf(kMissions), where));
    k.shown = k.type;
    // the mission types this build has no rule for run as their nearest, as generated rows do (docs/FABLE_TODO.md, "For the
    // coder" 1): NEST as HUNT (the nests stand in as marked elites), SALVAGE and HAUL as HOLD, BLACKOUT as SWEEP, RUSH as
    // LAST CALL. PLACEHOLDER until their own rules (the rows' nest, salvage and haul numbers; the arenas' sites).
    // (HAUL, SALVAGE, NEST and RUSH run their own rules where the arena has their sites: below)
    const char* arena = textf("contracts.%d.arena", i);
    k.arena = 0;
    for (int a = 0; a < c.arenaCount; ++a)
        if (arena && !std::strcmp(c.arenas[a].id, arena)) k.arena = a;
    const ArenaDef& ka = c.arenas[k.arena];
    if (k.type == Mission::Haul && ka.haulCount < 2) k.type = Mission::Hold;
    if (k.type == Mission::Salvage && ka.crateCount == 0) k.type = Mission::Hold;
    if (k.type == Mission::Nest && (ka.nestCount == 0 || c.nestKind < 0)) k.type = Mission::Hunt;
    // the missions' own numbers (GAME_DESIGN 7; the rows' haul, salvage and nest)
    k.haulSpeed = speedU(tunf(1.5f, "contracts.%d.haul.speed", i));
    k.haulNear = metres(tunf(5, "contracts.%d.haul.withinMetres", i));
    k.haulStops = rnd(tunf(3, "contracts.%d.haul.stops", i));
    k.haulStopTicks = ticks(tunf(14, "contracts.%d.haul.stopSeconds", i));
    k.quota = maxv(1, rnd(tunf(5, "contracts.%d.salvage.quota", i)));
    k.crateCount = maxv(1, rnd(tunf(5, "contracts.%d.salvage.crates", i)));
    k.carryQ8 = q8(tunf(0.8f, "contracts.%d.salvage.carrySpeedTimes", i));
    k.throwDist = metres(tunf(5, "contracts.%d.salvage.throwMetres", i));
    k.nestCount = rnd(tunf(4, "contracts.%d.nest.count", i));
    k.nestHealth = hp(tunf(500, "contracts.%d.nest.health", i));
    k.nestEvery = ticks(tunf(5, "contracts.%d.nest.spawnEverySeconds", i));
    k.nestArmourQ8 = q8(tunf(0.25f, "contracts.%d.nest.armourTimes", i));
    k.nestArc = angle(tunf(120, "contracts.%d.nest.glowArcDegrees", i));
    k.nestTurn = rnd(double(tunf(40, "contracts.%d.nest.glowTurnDegreesPerSecond", i)) * 65536.0 / 360.0 / kTicksPerSecond);
    k.gateCount = 0;  // RUSH: a gate for each kill count (sites.rush.gates where the arena has them, else along the way)
    for (; k.gateCount < 4 && tunHasf("contracts.%d.rush.killsToOpen.%d", i, k.gateCount); ++k.gateCount)
        k.gateKills[k.gateCount] = rnd(tunf(30, "contracts.%d.rush.killsToOpen.%d", i, k.gateCount));
    if (k.type == Mission::Rush && k.gateCount == 0) k.type = Mission::LastCall;
    k.nestMixCount = 0;
    {
        char np[64];
        std::snprintf(np, sizeof np, "contracts.%d.nest.spawn.", i);
        walkPrefix(np, [&](const char* id, float v) {
            if (k.nestMixCount < 4) k.nestMix[k.nestMixCount++] = {enemyIndex(c, id), rnd(v)};
        });
    }
    // BLACKOUT relights the arena's sites.lamps (contracts.N.blackout); an arena without lamps runs it as SWEEP
    k.relightTicks = ticks(tunf(3, "contracts.%d.blackout.relightSeconds", i));
    k.safeRadius = metres(tunf(6, "contracts.%d.blackout.safeMetres", i));
    if (k.type == Mission::Blackout && c.arenas[k.arena].lampCount == 0) k.type = Mission::Sweep;
    k.parTicks = ticks(tunf(240, "contracts.%d.par", i));
    // a boss row: its kind and affixes (design/contracts.json `boss`; bosses.json's moves are not read yet)
    k.bossKind = -1;
    k.bossAffixes = 0;
    if (const char* bk = textf("contracts.%d.boss.kind", i)) {
        k.bossKind = enemyIndex(c, bk);
        if (k.bossKind < 0) {
            SQ_ERR("content: %s.boss.kind %s is no enemy", where, bk);
            g_ok = false;
        }
        for (int a = 0; a < 4; ++a) {
            const char* af = textf("contracts.%d.boss.affixes.%d", i, a);
            if (!af) break;
            k.bossAffixes |= u16(1 << pick(af, kAffixes, countOf(kAffixes), where));
        }
    }
    k.marks = rnd(tunf(3, "contracts.%d.marks", i));
    if (const float nests = tunf(0, "contracts.%d.nest.count", i); nests > 0) k.marks = rnd(nests);  // NEST as HUNT: a mark a nest
    k.objectiveTicks = ticks(tunf(120, "contracts.%d.objectiveSeconds", i));
    k.generated = 0;
    k.scaleIndex = k.index;
    k.sweepsForStar = rnd(tunf(2, "contracts.%d.sweepsForStar", i));
    k.kitPrimary = weaponIndex(c, textf("contracts.%d.kit.primary", i));
    k.kitHeavy = weaponIndex(c, textf("contracts.%d.kit.heavy", i));
    k.kitGadget = 0;
    k.kitSuit = 0;
    const char* gid = textf("contracts.%d.kit.gadget", i);
    const char* sid = textf("contracts.%d.kit.suit", i);
    for (int g = 0; g < c.gadgetCount; ++g)
        if (gid && !std::strcmp(c.gadgets[g].id, gid)) k.kitGadget = g;
    for (int s = 0; s < c.suitCount; ++s)
        if (sid && !std::strcmp(c.suits[s].id, sid)) k.kitSuit = s;
    k.guideLines = tunf(0, "contracts.%d.firstTime.guideLines", i) > 0.5f;
    k.waveCount = 0;
    for (int w = 0; w < kMaxWaves; ++w) {
        if (!tunHasf("contracts.%d.waves.%d.beats.0.seconds", i, w)) break;
        WaveDef& wd = k.waves[w];
        wd = WaveDef{};
        const char* crate = textf("contracts.%d.waves.%d.crate", i, w);
        wd.crate = !crate ? CrateKind::None
                          : (!std::strcmp(crate, "heavy_ammo") ? CrateKind::HeavyAmmo
                                                                : (!std::strcmp(crate, "powerup") ? CrateKind::Powerup : CrateKind::Health));
        for (int b = 0; b < kMaxBeats; ++b) {
            char base[64];
            std::snprintf(base, sizeof base, "contracts.%d.waves.%d.beats.%d", i, w, b);
            if (!tunHasf("%s.seconds", base)) break;
            BeatDef& bd = wd.beats[wd.beatCount++];
            bd = BeatDef{};
            bd.shape = Shape(pick(textf("%s.shape", base), kShapes, countOf(kShapes), base));
            bd.ticks = ticks(tunf(10, "%s.seconds", base));
            bd.budget2 = rnd(double(tunf(10, "%s.budget", base)) * 2);
            char fromBase[80];
            std::snprintf(fromBase, sizeof fromBase, "%s.from", base);
            bd.fromMask = quadMask(fromBase);
            char px[80];
            std::snprintf(px, sizeof px, "%s.mix.", base);
            walkPrefix(px, [&](const char* id, float v) {
                if (bd.mixCount < kMaxMix) bd.mix[bd.mixCount++] = {enemyIndex(c, id), rnd(v)};
            });
            std::snprintf(px, sizeof px, "%s.elites.", base);
            walkPrefix(px, [&](const char* id, float v) {
                if (bd.eliteCount < 2) bd.elites[bd.eliteCount++] = {enemyIndex(c, id), rnd(v)};
            });
            std::snprintf(px, sizeof px, "%s.exactly.", base);
            walkPrefix(px, [&](const char* id, float v) {
                if (bd.exactCount < 2) bd.exactly[bd.exactCount++] = {enemyIndex(c, id), rnd(v)};
            });
            for (int a = 0; a < 2; ++a) {
                const char* af = textf("%s.eliteAffixes.%d", base, a);
                if (!af) break;
                bd.eliteAffixes |= u16(1 << pick(af, kAffixes, countOf(kAffixes), base));
            }
            for (int m = 0; m < bd.mixCount; ++m)
                if (bd.mix[m].kind < 0) g_ok = false;
        }
        ++k.waveCount;
    }
    if (k.waveCount == 0) {
        SQ_ERR("content: %s has no waves", where);
        g_ok = false;
    }
}

void loadHero(int i, HeroDef& h) {
    char where[48];
    std::snprintf(where, sizeof where, "heroes.%d", i);
    copyId(h.id, sizeof h.id, textf("heroes.%d.id", i));
    h.rank = rnd(tunf(1, "heroes.%d.rank", i));
    h.shield = hp(tunf(0, "heroes.%d.shield", i));
    h.overtime = OvertimeKind(pick(textf("heroes.%d.overtime.id", i), kOvertimes, countOf(kOvertimes), where));
    h.otTicks = ticks(tunf(8, "heroes.%d.overtime.seconds", i));
    h.otRadius = metres(tunf(tunf(0, "heroes.%d.overtime.maxRadius", i), "heroes.%d.overtime.radius", i));
    h.otDamage = hp(tunf(tunf(tunf(tunf(0, "heroes.%d.overtime.healPerSecond", i), "heroes.%d.overtime.panelHealth", i),
                              "heroes.%d.overtime.damagePerSecond", i),
                         "heroes.%d.overtime.damage", i));
    h.otWidth = metres(tunf(0, "heroes.%d.overtime.widthMetres", i));
    h.otCount = rnd(tunf(tunf(1, "heroes.%d.overtime.panels", i), "heroes.%d.overtime.strikes", i));
    h.otRate = rnd(tunf(4, "heroes.%d.overtime.ticksPerSecond", i));
    h.dashKnocksSmall = tunf(0, "heroes.%d.passive.dashKnocksDownSmall", i) > 0.5f;
    h.immuneOwnBlast = tunf(0, "heroes.%d.passive.immuneToOwnBlasts", i) > 0.5f;
    h.voltEvery = rnd(tunf(0, "heroes.%d.passive.everyKills", i));
    h.voltArcDamage = hp(tunf(0, "heroes.%d.passive.arcDamage", i));
    h.voltArcTargets = rnd(tunf(0, "heroes.%d.passive.arcTargets", i));
    h.voltArcRange = metres(tunf(0, "heroes.%d.passive.arcMetres", i));
    h.burnTimesQ8 = q8(tunf(1, "heroes.%d.passive.burnSecondsTimes", i));
    h.dashFlameTicks = ticks(tunf(0, "heroes.%d.passive.dashFlameSeconds", i));
    h.blastTimesQ8 = q8(tunf(1, "heroes.%d.passive.blastRadiusTimes", i));
    h.reviveTimesQ8 = q8(tunf(1, "heroes.%d.passive.reviveSecondsTimes", i));
    h.firstShotTimesQ8 = q8(tunf(1, "heroes.%d.passive.firstShotTimes", i));
    h.quietTicks = ticks(tunf(0, "heroes.%d.passive.quietSeconds", i));
    h.gadgetCdQ8 = q8(tunf(1, "heroes.%d.passive.gadgetCooldownTimes", i));
}

}  // namespace

int weaponIndex(const Content& c, const char* id) {
    if (id)
        for (int i = 0; i < c.weaponCount; ++i)
            if (!std::strcmp(c.weapons[i].id, id)) return i;
    return -1;
}
int enemyIndex(const Content& c, const char* id) {
    if (id)
        for (int i = 0; i < c.enemyCount; ++i)
            if (!std::strcmp(c.enemies[i].id, id)) return i;
    if (id) SQ_ERR("content: no enemy %s", id);
    return -1;
}
int dailyContractIndex(const sim::Content& c, int date) {
    u32 h = u32(date) * 2654435761u;
    h ^= h >> 15;
    return int(h % u32(c.contractCount < 36 ? c.contractCount : 36));
}

int contractIndex(const Content& c, const char* id) {
    if (id)
        for (int i = 0; i < c.contractCount; ++i)
            if (!std::strcmp(c.contracts[i].id, id)) return i;
    return -1;
}

bool loadContent(const Pack& pack, Content& c) {
    g_ok = true;
    loadTuning(c.t);
    c.arenaCount = 0;
    for (int i = 0; i < pack.count() && c.arenaCount < kMaxArenas; ++i) {
        const char* n = pack.name(i);
        if (std::strncmp(n, "arena/", 6) != 0) continue;
        ArenaView v;
        if (!parseArena(pack.find(n), v, n)) return false;
        ArenaDef& a = c.arenas[c.arenaCount++];
        a = ArenaDef{};
        copyId(a.id, sizeof a.id, n + 6);
        a.sizeX = metres(v.sizeX);
        a.sizeY = metres(v.sizeY);
        a.podX = metres(v.podX);
        a.podY = metres(v.podY);
        for (int b = 0; b < v.blockers && a.blockerCount < kMaxBlockers; ++b) {
            const ArenaBlocker bl = v.blocker(b);
            a.blockers[a.blockerCount++] = {u8(bl.kind & 1), metres(bl.x), metres(bl.y), metres(bl.a), metres(bl.b),
                                            u16(rnd(double(bl.yaw) * 65536.0 / 6.283185307179586)), u8((bl.kind & 2) ? 1 : 0)};
        }
        for (int s = 0; s < v.spawners && a.spawnerCount < kMaxSpawners; ++s) {
            const ArenaSpawner sp = v.spawner(s);
            a.spawners[a.spawnerCount++] = {u8(sp.kind), metres(sp.x), metres(sp.y), u8(sp.quadrant)};
        }
        // sites.boss (the arena file, packed into the table): a rooted boss's spot and its nodes
        a.hasBossSite = tunHasf("arenas.%s.sites.boss.at.0", a.id);
        a.bossX = metres(tunf(0, "arenas.%s.sites.boss.at.0", a.id));
        a.bossY = metres(tunf(0, "arenas.%s.sites.boss.at.1", a.id));
        const char* parts = tunHasf("arenas.%s.sites.boss.arms.0.0", a.id)      ? "arms"
                            : tunHasf("arenas.%s.sites.boss.mirrors.0.0", a.id) ? "mirrors"
                                                                                : "nodes";
        for (a.nodeCount = 0; a.nodeCount < 8 && tunHasf("arenas.%s.sites.boss.%s.%d.0", a.id, parts, a.nodeCount); ++a.nodeCount) {
            a.nodeX[a.nodeCount] = metres(tunf(0, "arenas.%s.sites.boss.%s.%d.0", a.id, parts, a.nodeCount));
            a.nodeY[a.nodeCount] = metres(tunf(0, "arenas.%s.sites.boss.%s.%d.1", a.id, parts, a.nodeCount));
        }
        a.rx = metres(v.rx), a.ry = metres(v.ry);
        for (a.railCount = 0; a.railCount < 16 && tunHasf("arenas.%s.sites.boss.rail.%d.0", a.id, a.railCount); ++a.railCount) {
            a.railX[a.railCount] = metres(tunf(0, "arenas.%s.sites.boss.rail.%d.0", a.id, a.railCount));
            a.railY[a.railCount] = metres(tunf(0, "arenas.%s.sites.boss.rail.%d.1", a.id, a.railCount));
        }
        if (a.railCount == 0)  // the Queen-Regent's chambers ride in the rail arrays: she keeps to them in turn
            for (; a.railCount < 16 && tunHasf("arenas.%s.sites.boss.chambers.%d.0", a.id, a.railCount); ++a.railCount) {
                a.railX[a.railCount] = metres(tunf(0, "arenas.%s.sites.boss.chambers.%d.0", a.id, a.railCount));
                a.railY[a.railCount] = metres(tunf(0, "arenas.%s.sites.boss.chambers.%d.1", a.id, a.railCount));
            }
        // the missions' places: HAUL's rail (start to end), SALVAGE's crates, NEST's nests, RUSH's far end
        for (a.haulCount = 0; a.haulCount < 8 && tunHasf("arenas.%s.sites.haul.%d.0", a.id, a.haulCount); ++a.haulCount)
            a.haulX[a.haulCount] = metres(tunf(0, "arenas.%s.sites.haul.%d.0", a.id, a.haulCount)),
            a.haulY[a.haulCount] = metres(tunf(0, "arenas.%s.sites.haul.%d.1", a.id, a.haulCount));
        for (a.crateCount = 0; a.crateCount < 8 && tunHasf("arenas.%s.sites.crates.%d.0", a.id, a.crateCount); ++a.crateCount)
            a.crateX[a.crateCount] = metres(tunf(0, "arenas.%s.sites.crates.%d.0", a.id, a.crateCount)),
            a.crateY[a.crateCount] = metres(tunf(0, "arenas.%s.sites.crates.%d.1", a.id, a.crateCount));
        for (a.nestCount = 0; a.nestCount < 8 && tunHasf("arenas.%s.sites.nests.%d.0", a.id, a.nestCount); ++a.nestCount)
            a.nestX[a.nestCount] = metres(tunf(0, "arenas.%s.sites.nests.%d.0", a.id, a.nestCount)),
            a.nestY[a.nestCount] = metres(tunf(0, "arenas.%s.sites.nests.%d.1", a.id, a.nestCount));
        for (a.gateCount = 0; a.gateCount < 4 && tunHasf("arenas.%s.sites.rush.gates.%d.0", a.id, a.gateCount); ++a.gateCount)
            a.gateX[a.gateCount] = metres(tunf(0, "arenas.%s.sites.rush.gates.%d.0", a.id, a.gateCount)),
            a.gateY[a.gateCount] = metres(tunf(0, "arenas.%s.sites.rush.gates.%d.1", a.id, a.gateCount));
        a.hasRushEnd = tunHasf("arenas.%s.sites.rush.end.0", a.id);
        a.rushX = metres(tunf(0, "arenas.%s.sites.rush.end.0", a.id)), a.rushY = metres(tunf(0, "arenas.%s.sites.rush.end.1", a.id));
        for (a.laneCount = 0; a.laneCount < 8 && tunHasf("arenas.%s.sites.boss.lanes.%d.3", a.id, a.laneCount); ++a.laneCount) {  // (Permafrost's)
            a.laneX0[a.laneCount] = metres(tunf(0, "arenas.%s.sites.boss.lanes.%d.0", a.id, a.laneCount));
            a.laneY0[a.laneCount] = metres(tunf(0, "arenas.%s.sites.boss.lanes.%d.1", a.id, a.laneCount));
            a.laneX1[a.laneCount] = metres(tunf(0, "arenas.%s.sites.boss.lanes.%d.2", a.id, a.laneCount));
            a.laneY1[a.laneCount] = metres(tunf(0, "arenas.%s.sites.boss.lanes.%d.3", a.id, a.laneCount));
        }
        for (a.lampCount = 0; a.lampCount < 8 && tunHasf("arenas.%s.sites.lamps.%d.0", a.id, a.lampCount); ++a.lampCount) {
            a.lampX[a.lampCount] = metres(tunf(0, "arenas.%s.sites.lamps.%d.0", a.id, a.lampCount));
            a.lampY[a.lampCount] = metres(tunf(0, "arenas.%s.sites.lamps.%d.1", a.id, a.lampCount));
        }
        char hn[48];
        std::snprintf(hn, sizeof hn, "hazard/%s", a.id);
        const PackEntry he = pack.find(hn);
        HazardView hv;
        if (!he.data) continue;
        if (!parseHazards(he, hv, hn)) return false;
        for (int h = 0; h < hv.count && a.hazardCount < kMaxHazards; ++h) {
            const HazardRec r = hv.rec(h);
            a.hazards[a.hazardCount++] = {u8(r.kind), u8(r.flags), metres(r.x), metres(r.y), metres(r.a), metres(r.b), ticks(r.every),
                                          ticks(r.warn), ticks(r.lasts), ticks(r.off), hp(r.damage), q8(r.value), metres(r.chain),
                                          i8(r.region), r.phase < 0 ? -1 : ticks(r.phase), rnd(r.count), q8(r.share), rnd(r.amount),
                                          rnd(r.stage), speedU(r.pull), metres(r.reach)};
        }
        a.ground = hv.grid, a.groundW = hv.gridW, a.groundH = hv.gridH;
    }
    c.weaponCount = 0;
    while (c.weaponCount < kMaxWeapons && textf("weapons.%d.id", c.weaponCount)) loadWeapon(c.weaponCount, c.weapons[c.weaponCount]), ++c.weaponCount;
    c.enemyCount = 0;
    while (c.enemyCount < kMaxEnemyKinds && textf("enemies.%d.id", c.enemyCount)) loadEnemy(c.enemyCount, c.enemies[c.enemyCount]), ++c.enemyCount;
    // an attack `spawn` (the Frostmother's brood): its kind by id, now that every kind is loaded
    for (int k = 0; k < c.enemyCount; ++k) {
        EnemyDef& e = c.enemies[k];
        if (e.tetherKind == -2) {  // a tether's partner kind by id
            e.tetherKind = k;
            for (int j = 0; j < e.attackCount; ++j) {
                const char* to = e.attacks[j].verb == Atk::Tether ? textf("enemies.%d.attacks.%d.to", k, j) : nullptr;
                for (int o = 0; to && o < c.enemyCount; ++o)
                    if (!std::strcmp(c.enemies[o].id, to)) e.tetherKind = o;
            }
        }
        // world 8's kinds named by id: a seed's sprout, a howl's pack, a death's pause
        auto byId = [&](const char* id) {
            for (int o = 0; id && o < c.enemyCount; ++o)
                if (!std::strcmp(c.enemies[o].id, id)) return o;
            return -1;
        };
        for (int j = 0; j < e.attackCount; ++j)
            if (e.attacks[j].sprouts == -2) e.attacks[j].sprouts = byId(textf("enemies.%d.attacks.%d.sprouts", k, j));
        if (e.auraOf == -2)
            for (int j = 0; j < e.attackCount; ++j)
                if (e.attacks[j].verb == Atk::Aura && textf("enemies.%d.attacks.%d.of", k, j)) e.auraOf = byId(textf("enemies.%d.attacks.%d.of", k, j));
        if (e.hesitateOf == -2) e.hesitateOf = byId(textf("enemies.%d.onDeath.hesitate.of", k));
        for (int j = 0; j < e.attackCount && e.hatchKind == -2; ++j)  // world 9's: a hatch's kind, a guard's wards
            if (e.attacks[j].verb == Atk::Hatch) e.hatchKind = byId(textf("enemies.%d.attacks.%d.kind", k, j));
        for (int w = 0; w < 3; ++w)
            if (e.wardKind[w] == -2) e.wardKind[w] = byId(textf("enemies.%d.move.wards.%d", k, w));
        e.broodKind = -1, e.broodCount = e.broodEvery = e.sacs = 0, e.sacShareQ8 = 256;
        for (int j = 0; j < e.attackCount; ++j) {
            if (e.attacks[j].verb != Atk::Spawn) continue;
            const char* kind = textf("enemies.%d.attacks.%d.kind", k, j);
            for (int o = 0; kind && o < c.enemyCount; ++o)
                if (!std::strcmp(c.enemies[o].id, kind)) e.broodKind = o;
            e.broodCount = rnd(tunf(1, "enemies.%d.attacks.%d.count", k, j));
            e.broodEvery = ticks(tunf(0, "enemies.%d.attacks.%d.everySeconds", k, j));
            while (textf("enemies.%d.attacks.%d.sacs.%d", k, j, e.sacs)) ++e.sacs;
            e.sacShareQ8 = q8(tunf(0.2f, "enemies.%d.attacks.%d.sacHealthShare", k, j));
        }
    }
    // world 9's hazards drop the world's egg and hold its brood (the vocabulary's, not a row's): the Hatchling, world 1's
    // Skitter when a pack has none
    c.eggKind = c.toothKind = c.nestKind = -1;
    for (int k = 0; k < c.enemyCount; ++k) {
        if (!std::strcmp(c.enemies[k].id, "nest")) c.nestKind = k;  // NEST's nests
        if (!std::strcmp(c.enemies[k].id, "egg_cluster")) c.eggKind = k;
        if (!std::strcmp(c.enemies[k].id, "skitter") && c.toothKind < 0) c.toothKind = k;
        if (!std::strcmp(c.enemies[k].id, "hatchling")) c.toothKind = k;
    }
    // the hit radius a row does not give: the radius on the ground that holds 80% of its model's vertices (the rest pose at
    // the row's scale), never less than the body's. Shots that cross the legs or the tail now hit (the owner, 2026-11-27).
    // In whole millimetres, so every platform gets the same number.
    for (int k = 0; k < c.enemyCount; ++k) {
        EnemyDef& e = c.enemies[k];
        if (e.hitRadius > 0) continue;
        e.hitRadius = e.radius;
        char mn[48];
        std::snprintf(mn, sizeof mn, "mesh/%s", textf("enemies.%d.mesh", k) ? textf("enemies.%d.mesh", k) : "");
        const PackEntry me = pack.find(mn);
        MeshView m;
        if (!me.data || !parseMesh(me.data, me.size, m, mn) || m.vertexCount == 0) continue;
        const double sc = tunf(1, "enemies.%d.scale", k);
        std::vector<i64> d2(m.vertexCount);
        for (u32 v = 0; v < m.vertexCount; ++v) {
            SqmVertex sv;
            std::memcpy(&sv, m.vertices + size_t(v) * sizeof(SqmVertex), sizeof sv);
            const i64 x = std::llround(double(sv.pos[0]) * sc * 1000.0), y = std::llround(double(sv.pos[1]) * sc * 1000.0);
            d2[v] = x * x + y * y;
        }
        const size_t at = size_t(m.vertexCount) * 8 / 10;
        std::nth_element(d2.begin(), d2.begin() + at, d2.end());
        const i64 mm = i64(isqrt64(u64(d2[at])));
        e.hitRadius = maxv(e.radius, i32(mm * kOne / 1000));
    }
    // design/bosses.json onto the rows it names: the weak point, each phase's threshold and burrow, the wounds' adds. Lanes,
    // churned ground and per-phase targets wait for the arenas' sites (PLACEHOLDER: they run as the row's own attacks).
    for (int b = 0; textf("bosses.%d.id", b); ++b) {
        const int k = enemyIndex(c, textf("bosses.%d.enemy", b));
        if (k < 0) {
            SQ_ERR("content: bosses.%d.enemy is no enemy", b);
            g_ok = false;
            continue;
        }
        EnemyDef& e = c.enemies[k];
        e.weakQ8 = q8(tunf(1, "bosses.%d.weakPoint.damageTimes", b));
        for (int p = 0; p < 3 && tunHasf("bosses.%d.phases.%d.belowHealthShare", b, p); ++p) {
            e.phaseBelowQ8[p] = q8(tunf(1, "bosses.%d.phases.%d.belowHealthShare", b, p));
            e.phaseUnderTicks[p] = 0;
            for (int s = 0; s < 6; ++s) {
                const char* verb = textf("bosses.%d.phases.%d.loop.%d.verb", b, p, s);
                if (verb && !std::strcmp(verb, "burrow")) e.phaseUnderTicks[p] = ticks(tunf(2.5f, "bosses.%d.phases.%d.loop.%d.seconds", b, p, s));
            }
            if (const char* ak = textf("bosses.%d.phases.%d.adds.kind", b, p)) {
                e.addsKind = enemyIndex(c, ak);
                e.addsCount = rnd(tunf(4, "bosses.%d.phases.%d.adds.count", b, p));
                e.addsFromQ8 = e.phaseBelowQ8[p];
                // PLACEHOLDER: the row says "each 5% of its health lost" in words; a number (adds.everyHealthShare) replaces it
                e.addsStepQ8 = q8(tunf(0.05f, "bosses.%d.phases.%d.adds.everyHealthShare", b, p));
            }
            e.phaseCount = p + 1;
        }
        // Facet: its beams, their sweep and its spit by phase; its pillars' turns; what its own beam takes from it
        for (int p = 0; e.phaseBeams[0] > 0 && p < e.phaseCount; ++p) {
            e.phaseBeams[p] = u8(maxv(1, rnd(tunf(p > 0 ? float(e.phaseBeams[p - 1]) : 1.0f, "bosses.%d.phases.%d.arenaRule.beams", b, p))));
            e.pillarTurnEvery[p] = ticks(tunf(0, "bosses.%d.phases.%d.arenaRule.pillarsTurnEverySeconds", b, p));
            if (p > 0) e.phaseSweep[p] = e.phaseSweep[p - 1], e.phaseSpitCount[p] = e.phaseSpitCount[p - 1], e.phaseSpitSpread[p] = e.phaseSpitSpread[p - 1];
            for (int s = 0; s < 6; ++s) {
                const char* verb = textf("bosses.%d.phases.%d.loop.%d.verb", b, p, s);
                if (!verb) break;
                if (!std::strcmp(verb, "beam") && tunHasf("bosses.%d.phases.%d.loop.%d.sweepDegreesPerSecond", b, p, s))
                    e.phaseSweep[p] = rnd(double(tunf(20, "bosses.%d.phases.%d.loop.%d.sweepDegreesPerSecond", b, p, s)) * 65536.0 / 360.0 /
                                          kTicksPerSecond);
                if (!std::strcmp(verb, "spit")) {
                    e.phaseSpitCount[p] = maxv(1, rnd(tunf(5, "bosses.%d.phases.%d.loop.%d.count", b, p, s)));
                    e.phaseSpitSpread[p] = angle(tunf(40, "bosses.%d.phases.%d.loop.%d.spreadDegrees", b, p, s));
                }
            }
        }
        e.selfShareQ8 = q8(tunf(0, "bosses.%d.weakPoint.selfDamageShare", b));
        // its parts: the Mother Cap's `nodes`, Undertow's `arms`, Facet's `mirrors` (at the arena's sites.boss.*)
        const char* parts = textf("bosses.%d.arms.kind", b) ? "arms" : (textf("bosses.%d.mirrors.kind", b) ? "mirrors" : "nodes");
        e.nodeKind = textf("bosses.%d.%s.kind", b, parts) ? enemyIndex(c, textf("bosses.%d.%s.kind", b, parts)) : -1;
        for (int p = 0; p < 3; ++p)
            e.nodeRegrow[p] = ticks(tunf(tunf(8, "bosses.%d.%s.regrowSeconds", b, parts), "bosses.%d.phases.%d.%s.regrowSeconds", b, p, parts));
        for (int p = 1; p < 3; ++p)  // a phase without its own regrowth keeps the one before
            if (!tunHasf("bosses.%d.phases.%d.%s.regrowSeconds", b, p, parts)) e.nodeRegrow[p] = e.nodeRegrow[p - 1];
        e.nodeNeed = rnd(tunf(0, "bosses.%d.%s.headUpAfter", b, parts));
        // the Foreman: its rail speed by phase (a phase without one keeps the one before), its ladle
        for (int p = 0; p < 3; ++p)
            e.railSpeed[p] = speedU(tunf(p > 0 ? float(e.railSpeed[p - 1]) * kTicksPerSecond / kOne : tunf(3, "bosses.%d.arenaRule.railSpeed", b),
                                         "bosses.%d.phases.%d.arenaRule.railSpeed", b, p));
        e.ladleShareQ8 = q8(tunf(0, "bosses.%d.ladle.healthShare", b));
        e.ladleSelfQ8 = q8(tunf(0, "bosses.%d.ladle.selfDamageShare", b));
        e.stunTicks = ticks(tunf(tunf(tunf(6, "bosses.%d.weakPoint.upSeconds", b), "bosses.%d.%s.headUpSeconds", b, parts),
                                 "bosses.%d.weakPoint.stunSeconds", b));
        e.rainEvery = ticks(tunf(0, "bosses.%d.arenaRule.sporeRain.everySeconds", b));
        e.rainRadius = metres(tunf(2.5f, "bosses.%d.arenaRule.sporeRain.radius", b));
        e.rainDamage = hp(tunf(0, "bosses.%d.arenaRule.sporeRain.damage", b));
        e.rainWarn = ticks(tunf(1, "bosses.%d.arenaRule.sporeRain.warnSeconds", b));
        // the Queen-Regent's chambers: her guards (their number by phase), how long she keeps to one, what sends her on
        if (const char* gk = textf("bosses.%d.chambers.guards.kind", b)) {
            e.guardKind = enemyIndex(c, gk);
            for (int p = 0; p < 3; ++p) {
                e.guardsByPhase[p] = rnd(tunf(p > 0 ? float(e.guardsByPhase[p - 1]) : tunf(2, "bosses.%d.chambers.guards.count", b),
                                              "bosses.%d.phases.%d.chambers.guards", b, p));
                e.stayByPhase[p] = ticks(tunf(p > 0 ? float(e.stayByPhase[p - 1]) / kTicksPerSecond : tunf(26, "bosses.%d.chambers.stayMaxSeconds", b),
                                              "bosses.%d.phases.%d.chambers.stayMaxSeconds", b, p));
            }
            e.leaveShareQ8 = q8(tunf(0.15f, "bosses.%d.chambers.leaveAfterHealthShare", b));
            e.underTicks = ticks(tunf(2.5f, "bosses.%d.chambers.underSeconds", b));
        }
        // world 3, Permafrost: its doors (plates) and the lanes it freezes (arenaRule; each phase's count from its `trail` step)
        e.doorShareQ8 = q8(tunf(0, "bosses.%d.plates.doorHealthShare", b));
        e.doorTimesQ8 = q8(tunf(0.25f, "bosses.%d.plates.doorDamageTimes", b));
        e.kneelTicks = ticks(tunf(4, "bosses.%d.weakPoint.kneelSeconds", b));
        if (textf("bosses.%d.arenaRule.lanes", b)) {
            e.laneTicks = ticks(tunf(10, "bosses.%d.arenaRule.laneSeconds", b));
            e.laneWidth = metres(tunf(4, "bosses.%d.arenaRule.laneWidth", b));
            e.laneEvery = ticks(tunf(8, "bosses.%d.arenaRule.laneEverySeconds", b));
            e.laneWarn = ticks(1.2f);
            for (int p = 0; p < 3; ++p) {
                e.laneCount[p] = p > 0 ? e.laneCount[p - 1] : 1;
                for (int s = 0; s < 6; ++s) {
                    const char* verb = textf("bosses.%d.phases.%d.loop.%d.verb", b, p, s);
                    if (verb && !std::strcmp(verb, "charge") && textf("bosses.%d.phases.%d.loop.%d.along", b, p, s) && e.laneCharge.verb == Atk::None) {
                        // the slide down its own lane: a charge along the newest lane, its line on the floor first, stuck after it
                        AttackDef& a = e.laneCharge;
                        a.verb = Atk::Charge;
                        a.damage = hp(tunf(30, "bosses.%d.phases.%d.loop.%d.damage", b, p, s));
                        a.speed = speedU(tunf(12, "bosses.%d.phases.%d.loop.%d.speed", b, p, s));
                        a.range = metres(tunf(30, "bosses.%d.phases.%d.loop.%d.telegraph.length", b, p, s));
                        a.width = metres(tunf(5, "bosses.%d.phases.%d.loop.%d.telegraph.width", b, p, s));
                        a.windup = ticks(tunf(1, "bosses.%d.phases.%d.loop.%d.telegraph.seconds", b, p, s));
                        a.stunAfter = ticks(tunf(1.2f, "bosses.%d.phases.%d.loop.%d.stuckSeconds", b, p, s));
                        a.tele = Telegraph::Line, a.teleLength = a.range, a.teleWidth = a.width;
                        e.laneChargePhase = p;
                    }
                    if (!verb || std::strcmp(verb, "trail")) continue;
                    e.laneCount[p] = maxv(1, rnd(tunf(1, "bosses.%d.phases.%d.loop.%d.count", b, p, s)));
                    e.laneWarn = ticks(tunf(1.2f, "bosses.%d.phases.%d.loop.%d.telegraph.seconds", b, p, s));
                }
            }
        }
        // world 10, the Board: its pods at the arena's sites.boss.nodes, its second stage
        if (const char* pk = textf("bosses.%d.pods.kind", b)) e.podKind = enemyIndex(c, pk);
        if (const char* tk = textf("bosses.%d.then", b)) {
            e.thenKind = enemyIndex(c, tk);
            if (e.thenKind >= 0) c.enemies[e.thenKind].isThen = 1;
            else g_ok = false;
        }
    }
    // supervisors' rules: Old Shambles raises every body within reach, not `count`. PLACEHOLDER: at most 8 a time (all 32
    // the ring keeps filled the arena to the director's cap and lost every bake); rule.raiseMax sets it
    for (int s = 0; textf("supervisors.%d.id", s); ++s) {
        const int k = enemyIndex(c, textf("supervisors.%d.enemy", s));
        if (k >= 0 && tunf(0, "supervisors.%d.rule.raisesAll", s) > 0.5f)
            c.enemies[k].broodCount = rnd(tunf(8, "supervisors.%d.rule.raiseMax", s));
        if (k >= 0 && tunf(0, "supervisors.%d.rule.breaksCrystals", s) > 0.5f) {  // The Gem: its rolls break crystals
            EnemyDef& e = c.enemies[k];
            e.breaksCrystals = 1;
            e.openTimesQ8 = q8(tunf(float(e.openTimesQ8) / 256.0f, "supervisors.%d.rule.openDamageTimes", s));
            for (int j = 0; j < e.attackCount; ++j)
                if (e.attacks[j].rolls > 0) e.attacks[j].openTicks = ticks(tunf(float(e.attacks[j].openTicks) / kTicksPerSecond, "supervisors.%d.rule.openSeconds", s));
        }
        if (k >= 0 && tunHasf("supervisors.%d.rule.splitInto", s)) {  // the Shift Boss: its split, a cap, none in fire
            EnemyDef& e = c.enemies[k];
            e.splitInto = rnd(tunf(float(e.splitInto), "supervisors.%d.rule.splitInto", s));
            e.splitGens = minv(3, rnd(tunf(float(e.splitGens), "supervisors.%d.rule.generations", s)));
            e.splitCap = rnd(tunf(0, "supervisors.%d.rule.pieceCap", s));
            e.noSplitIn = textf("supervisors.%d.rule.noSplitIn.0", s) != nullptr;
        }
        if (k >= 0 && tunHasf("supervisors.%d.rule.parrySeconds", s)) {  // The Harbourmaster: a parry, then its charge
            EnemyDef& e = c.enemies[k];
            e.defence = Def::Parry;
            e.parryTicks = ticks(tunf(1.5f, "supervisors.%d.rule.parrySeconds", s));
            e.parryTimesQ8 = q8(tunf(0.1f, "supervisors.%d.rule.parryDamageTimes", s));
            e.parryCone = angle(12);  // PLACEHOLDER: the Deckcrab's cone (the rule names none)
        }
    }
    c.heroCount = 0;
    while (c.heroCount < kMaxHeroes && textf("heroes.%d.id", c.heroCount)) loadHero(c.heroCount, c.heroes[c.heroCount]), ++c.heroCount;
    c.powerupCount = 0;
    while (c.powerupCount < kMaxPowerups && textf("powerups.%d.id", c.powerupCount)) {
        const int i = c.powerupCount;
        PowerupDef& p = c.powerups[c.powerupCount++];
        copyId(p.id, sizeof p.id, textf("powerups.%d.id", i));
        p.ticks = ticks(tunf(tun("pickups.powerupSeconds"), "powerups.%d.seconds", i));
        p.fireRateQ8 = q8(tunf(1, "powerups.%d.effect.fireRateTimes", i));
        p.absorb = hp(tunf(0, "powerups.%d.effect.absorb", i));
        p.nuke = tunf(0, "powerups.%d.effect.killOrdinaryOnScreen", i) > 0.5f;
        p.nukeEliteShareQ8 = q8(tunf(0, "powerups.%d.effect.eliteHealthShare", i));
    }
    c.gadgetCount = 0;
    while (c.gadgetCount < kMaxGadgets && textf("gadgets.%d.id", c.gadgetCount)) {
        const int i = c.gadgetCount;
        GadgetDef& g = c.gadgets[c.gadgetCount++];
        copyId(g.id, sizeof g.id, textf("gadgets.%d.id", i));
        g.cooldownTicks = ticks(tunf(10, "gadgets.%d.cooldown", i));
        g.flightTicks = ticks(tunf(0.6f, "gadgets.%d.throw.flightSeconds", i));
        g.fuseTicks = ticks(tunf(0.5f, "gadgets.%d.throw.fuseSeconds", i));
        g.bounces = rnd(tunf(0, "gadgets.%d.throw.bounces", i));
        g.damage = hp(tunf(0, "gadgets.%d.blast.damage", i));
        g.radius = metres(tunf(3, "gadgets.%d.blast.radius", i));
        g.falloffQ8 = q8(tunf(0, "gadgets.%d.blast.falloff", i));
        g.shove = metres(tunf(0, "gadgets.%d.blast.shoveMetres", i));
    }
    c.suitCount = 0;
    while (c.suitCount < kMaxSuits && textf("suits.%d.id", c.suitCount)) {
        const int i = c.suitCount;
        SuitDef& s = c.suits[c.suitCount++];
        copyId(s.id, sizeof s.id, textf("suits.%d.id", i));
        s.health = hp(tunf(100, "suits.%d.health", i));
        s.shield = hp(tunf(50, "suits.%d.shield", i));
        s.speedQ8 = q8(tunf(1, "suits.%d.speedTimes", i));
    }
    c.contractCount = 0;
    while (c.contractCount < kMaxContracts && textf("contracts.%d.id", c.contractCount))
        loadContract(c, c.contractCount, c.contracts[c.contractCount]), ++c.contractCount;
    // the planner's rows first; the rest of the 120 generated (PLACEHOLDER, see generateContract)
    const int written = c.contractCount;
    for (int w = 1; w <= 10; ++w)
        for (int n = 1; n <= 12 && c.contractCount < kMaxContracts; ++n) {
            char id[8];
            std::snprintf(id, sizeof id, "%d.%d", w, n);
            bool have = false;
            for (int i = 0; i < written; ++i) have |= !std::strcmp(c.contracts[i].id, id);
            if (!have) generateContract(c, w, n, c.contracts[c.contractCount++]);
        }
    if (!c.weaponCount || !c.enemyCount || !c.heroCount || !c.contractCount || !c.arenaCount || !c.suitCount || !c.gadgetCount) {
        SQ_ERR("content: a table is empty");
        g_ok = false;
    }
    SQ_LOG("content: %d weapons, %d enemies, %d heroes, %d contracts, %d arenas, %d power-ups", c.weaponCount, c.enemyCount, c.heroCount,
           c.contractCount, c.arenaCount, c.powerupCount);
    return g_ok;
}

}  // namespace sq
