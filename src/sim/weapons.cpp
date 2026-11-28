// Weapons, projectiles, zones, the one damage() and the heroes' moves (TECH_SPEC 3.4; GAME_DESIGN 2, 4; CONTENT 2).
#include "sim/world.h"

namespace sq::sim {

int World::addZone(ZoneKind k) {
    for (int i = 0; i < kMaxZones; ++i)
        if (z_[i].kind == ZoneKind::None) {
            const u16 g = z_[i].gen;
            z_[i] = Zone{};
            z_[i].gen = u16(g + 1);
            z_[i].kind = k;
            return i;
        }
    return -1;
}

int World::aimTarget(int s, u16 aim, u16 cone, i32 range) const {
    const Player& p = p_[s];
    int best = -1;
    i64 bestD = sq64(range);
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = e_[i];
        if (e.state == EState::Dead || e.state == EState::Arriving || e.z > kOne * 2 || e.z < 0 || e.curl > 0 || e.hidden || e.guarded) continue;  // not a curled, unseen or guarded one
        const i64 d2 = dist2(e.x, e.y, p.x, p.y);
        if (d2 >= bestD) continue;
        const i32 da = angleDiff(aim, atan2A(e.y - p.y, e.x - p.x));
        if ((da < 0 ? -da : da) > cone / 2) continue;
        best = i;
        bestD = d2;
    }
    return best;
}

void World::spawnProjectile(int s, int weapon, u16 a, i32 damage, bool crit) {
    const WeaponDef& w = c_->weapons[weapon];
    const Player& p = p_[s];
    for (Projectile& pr : pr_) {
        if (pr.alive) continue;
        const u16 g = pr.gen;
        pr = Projectile{};
        pr.gen = u16(g + 1);
        pr.alive = true;
        pr.owner = u8(s);
        pr.weapon = weapon;
        pr.kind = w.proj;
        pr.x = pr.px = p.x + dirX(a, kOne * 7 / 10);
        pr.y = pr.py = p.y + dirY(a, kOne * 7 / 10);
        pr.z = kOne;
        pr.speed = w.speed;
        pr.accel = w.accel;
        pr.vx = dirX(a, w.speed);
        pr.vy = dirY(a, w.speed);
        // ticks to cover the range (a rocket speeds up as it goes)
        i32 dist = 0, v = w.speed, n = 0;
        while (dist < w.range && n < 600) dist += v, v += w.accel, ++n;
        pr.ticks = maxv(1, n);
        pr.damage = damage;
        pr.radius = w.radius;
        const HeroDef& h = c_->heroes[p.hero];
        pr.blast = w.blast * h.blastTimesQ8 / 256;
        pr.falloffQ8 = w.blastFalloffQ8;
        pr.shove = w.shove;
        pr.crit = crit;
        pr.pierce = w.pierces || w.proj == Proj::Rail;
        return;
    }
}

void World::fire(int s, i32) {
    Player& p = p_[s];
    const Tuning& t = c_->t;
    WeaponState& w = p.slots[p.active];
    WeaponState& other = p.slots[p.active ^ 1];
    // the other gun cools and spins down
    if (other.def >= 0) {
        const WeaponDef& od = c_->weapons[other.def];
        other.heat = maxv(0, other.heat - od.coolPerTick);
        other.spin = maxv(0, other.spin - 2);
        // swapped away mid-stream or mid-wind-up: its sound ends too
        const bool stream = od.pattern == Pattern::Spray || od.pattern == Pattern::Beam || od.pattern == Pattern::SpinUp;
        if (stream && other.firing) emit({Ev::StreamOff, u8(s), 0, u8(p.active ^ 1), p.x, p.y, 0, 0, other.def});
        else if (od.pattern == Pattern::SpinUp && other.held) emit({Ev::StreamOff, u8(s), 1, u8(p.active ^ 1), p.x, p.y, 0, 0, other.def});
        other.firing = false;
        other.held = false;
    }
    if (w.def < 0) return;
    const WeaponDef& d = c_->weapons[w.def];
    bool want = (p.in.buttons & kFire) && p.state == PState::Standing && (phase_ == Phase::Fight || phase_ == Phase::Breather) && p.stagger == 0;
    if (p.vent > 0) {
        if (--p.vent == 0) w.heat = 0;
        want = false;
    }
    if (!want) {
        w.heat = maxv(0, w.heat - d.coolPerTick);
        p.quietTicks = minv(p.quietTicks + 1, 100000);
    }
    const i32 rateQ8 = p.powerTicks[0] > 0 ? 512 : 256;
    const bool wasFiring = w.firing;
    w.firing = false;
    if (d.pattern == Pattern::Spray || d.pattern == Pattern::Beam) {
        if (want) {
            w.firing = true;
            if (!wasFiring) emit({Ev::StreamOn, u8(s), 0, u8(p.active), p.x, p.y, 0, 0, w.def, p.aim});
            w.heat += d.heatPerTick;
            if (w.heat >= 65536) {
                w.heat = 65536;
                p.vent = t.ventTicks;
                emit({Ev::Vent, u8(s), 0, 0, p.x, p.y});
            }
            if (--w.applyIn <= 0) {
                w.applyIn = maxv(1, d.applyTicks * 256 / rateQ8);
                i32 dmg = i32(i64(d.dps) * d.applyTicks / kTicksPerSecond);
                dmg = i32(i64(dmg) * cfg_.weaponDamageQ8[s][p.active] / 256);
                if (d.pattern == Pattern::Beam) arcChain(s, d, dmg);
                else streamCone(s, d, dmg);
            }
        } else if (wasFiring) {
            emit({Ev::StreamOff, u8(s), 0, u8(p.active), p.x, p.y, 0, 0, w.def});
        }
        return;
    }
    if (d.pattern == Pattern::SpinUp) {
        // flags 1: the wind-up (the press, before full spin) and its cut-off (let go before full spin); flags 0: the
        // stream itself, from full spin on (the owner, 2026-11-27: the wind-up sound came with the first shots)
        const bool trig = want;
        if (want) w.spin = minv(d.spinUpTicks, w.spin + 1);
        else w.spin = maxv(0, w.spin - maxv(1, d.spinUpTicks / maxv(1, d.spinDownTicks)));
        if (w.spin < d.spinUpTicks) want = false;
        if (trig && !w.held && !want) emit({Ev::StreamOn, u8(s), 1, u8(p.active), p.x, p.y, 0, 0, w.def, p.aim});
        if (!trig && w.held && !wasFiring) emit({Ev::StreamOff, u8(s), 1, u8(p.active), p.x, p.y, 0, 0, w.def});
        w.held = trig;
        if (want && !wasFiring) emit({Ev::StreamOn, u8(s), 0, u8(p.active), p.x, p.y, 0, 0, w.def, p.aim});
        if (!want && wasFiring) emit({Ev::StreamOff, u8(s), 0, u8(p.active), p.x, p.y, 0, 0, w.def});
    }
    w.cooldownQ8 -= rateQ8;
    if (w.cooldownQ8 < 0 && !want) w.cooldownQ8 = 0;
    if (!want || w.cooldownQ8 > 0) {
        if (d.pattern == Pattern::SpinUp && want) w.firing = true;
        return;
    }
    if (d.heavy && w.ammo <= 0) return;
    w.cooldownQ8 += d.periodQ8;
    w.firing = true;
    if (d.heavy) --w.ammo;
    // aim help: a shot bends up to hero.aimHelpBendDegrees toward the nearest enemy inside hero.aimHelpConeDegrees
    u16 a = p.aim;
    if (d.aimHelp && cfg_.aimHelp[s]) {
        const int tgt = aimTarget(s, p.aim, u16(t.aimHelpCone), d.range);
        if (tgt >= 0) {
            const u16 to = atan2A(e_[tgt].y - p.y, e_[tgt].x - p.x);
            a = turnToward(a, to, t.aimHelpBend);
        }
    }
    // the damage: level and rarity (the kit), a crit 8% of the time, Spook's first shot after 2 s quiet
    i32 dmg = i32(i64(d.damage) * cfg_.weaponDamageQ8[s][p.active] / 256);
    const HeroDef& h = c_->heroes[p.hero];
    if (h.firstShotTimesQ8 > 256 && p.quietTicks >= h.quietTicks) dmg = i32(i64(dmg) * h.firstShotTimesQ8 / 256);
    p.quietTicks = 0;
    const bool crit = rng_.range(0, 255) < t.critChanceQ8;
    if (crit) dmg = i32(i64(dmg) * t.critTimesQ8 / 256);
    if (d.pattern == Pattern::Fan) {
        for (int k = 0; k < d.count; ++k) {
            const i32 off = d.count > 1 ? -i32(d.cone) / 2 + i32(d.cone) * k / (d.count - 1) : 0;
            spawnProjectile(s, w.def, u16(a + off + rng_.range(-i32(d.spread), i32(d.spread))), dmg, crit);
        }
    } else {
        spawnProjectile(s, w.def, u16(a + rng_.range(-i32(d.spread), i32(d.spread))), dmg, crit);
    }
    emit({Ev::Shot, u8(s), u8(crit ? 1 : 0), u8(p.active), p.x, p.y, 0, 0, w.def, a});
}

void World::streamCone(int s, const WeaponDef& w, i32 dmg) {
    const Player& p = p_[s];
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = e_[i];
        if (e.state == EState::Dead || e.state == EState::Arriving || e.z > kOne * 2 || e.z < 0) continue;
        if (!within(e.x, e.y, p.x, p.y, w.range + e.hitRadius)) continue;
        const i32 da = angleDiff(p.aim, atan2A(e.y - p.y, e.x - p.x));
        if ((da < 0 ? -da : da) > w.cone / 2) continue;
        damageEnemy(i, dmg, s, w.status, p.x, p.y, w.shove, false, false);
    }
}

void World::arcChain(int s, const WeaponDef& w, i32 dmg) {
    const Player& p = p_[s];
    int tgt = aimTarget(s, p.aim, w.cone, w.range);
    if (tgt < 0) return;
    i32 fx = p.x + dirX(p.aim, kOne * 7 / 10), fy = p.y + dirY(p.aim, kOne * 7 / 10);
    u32 hit = 0;
    const int links = 1 + maxv(0, w.chains);
    const i32 each = w.sharedDamage ? dmg : dmg;  // the planner's "sharedDamage": every link takes the stream's damage
    for (int k = 0; k < links && tgt >= 0; ++k) {
        const Enemy& e = e_[tgt];
        emit({Ev::Bolt, u8(s), 0, 0, fx, fy, e.x, e.y});
        fx = e.x, fy = e.y;
        hit |= 1u << (tgt & 31);
        damageEnemy(tgt, each, s, w.status, fx, fy, 0, false, false);
        int next = -1;
        i64 best = sq64(w.chainRange);
        for (int i = 0; i < kMaxEnemies; ++i) {
            const Enemy& o = e_[i];
            if (o.state == EState::Dead || o.state == EState::Arriving || (hit >> (i & 31)) & 1) continue;
            const i64 d2 = dist2(o.x, o.y, fx, fy);
            if (d2 < best) best = d2, next = i;
        }
        tgt = next;
    }
}

void World::blast(i32 x, i32 y, i32 r, i32 dmg, i32 falloffQ8, i32 shove, int seat, bool hurtsHeroes, i32 heroDmg) {
    for (int i = 0; i < kMaxEnemies; ++i) {
        Enemy& e = e_[i];
        if (e.state == EState::Dead || e.state == EState::Arriving) continue;
        const i64 d2 = dist2(e.x, e.y, x, y);
        if (d2 > sq64(r + e.hitRadius)) continue;
        const i32 d = i32(isqrt64(u64(d2)));
        const i32 share = 256 - i32(i64(falloffQ8) * minv(d, r) / maxv(1, r));
        if (dmg > 0) damageEnemy(i, i32(i64(dmg) * share / 256), seat, Status::None, x, y, shove, false, true);
        else if (shove > 0 && !c_->enemies[e.kind].large) {
            const u16 a = atan2A(e.y - y, e.x - x);
            e.shoveX += dirX(a, shove / 6);
            e.shoveY += dirY(a, shove / 6);
        }
    }
    if (!hurtsHeroes) return;
    for (int s = 0; s < cfg_.players; ++s)
        if (within(p_[s].x, p_[s].y, x, y, r)) hurtPlayer(s, heroDmg, x, y);
}

// A curled enemy sends a shot back: an enemy shot from it to where the shooter stands now, at 30 m/s, 0.8 m wide, the
// shot's damage (dodge it by moving). PLACEHOLDER numbers: the row's defence has no speed or share for it.
void World::reflectShot(int enemy, int seat, i32 dmg) {
    const Enemy& e = e_[enemy];
    const Player& h = p_[seat];
    enemyShot(enemy, e.x, e.y, atan2A(h.y - e.y, h.x - e.x), length(h.x - e.x, h.y - e.y), kOne / 2, dmg, kOne * 8 / 10);
}

bool World::domeStops(i32 x0, i32 y0, i32 x1, i32 y1, i32 dmg, bool shock) {
    // world 10, Legal's dome: something from (x0, y0) outside it to (x1, y1) inside it stops on its skin, which takes the damage;
    // shock breaks it at once; broken, it is back domeReturn later (tickEnemy)
    for (int k = 0; k < domeCount_; ++k) {
        Enemy& L = e_[domes_[k]];
        const EnemyDef& d = c_->enemies[L.kind];
        if (L.dome <= 0 || L.state == EState::Dead || !within(x1, y1, L.x, L.y, d.domeRadius) || within(x0, y0, L.x, L.y, d.domeRadius)) continue;
        L.dome = shock ? 0 : L.dome - maxv(0, dmg);
        if (L.dome <= 0) {
            L.dome = 0, L.domeWait = maxv(1, d.domeReturn);
            emit({Ev::Attack, 255, u8(Atk::Shield), u8(L.kind), L.x, L.y, 0, 0, 0, L.yaw, u16(domes_[k])});  // it breaks
        }
        return true;
    }
    return false;
}

i32 World::damageEnemy(int i, i32 dmg, int seat, Status st, i32 fromX, i32 fromY, i32 shove, bool crit, bool blastDamage) {
    Enemy& e = e_[i];
    if (e.state == EState::Dead || e.state == EState::Arriving || dmg <= 0) return 0;
    const EnemyDef& d = c_->enemies[e.kind];
    if (e.state == EState::Leaping && (d.move == Move::Burrow || e.tunnel)) return 0;  // under the ground
    if (e.guarded) {  // the Queen-Regent while a guard of hers lives in her chamber: it glances off
        e.flash = 2;
        emit({Ev::Hit, u8(seat < 0 ? 255 : seat), 2, u8(e.kind), e.x, e.y, 0, 0, 0, atan2A(fromY - e.y, fromX - e.x), u16(i)});
        return 0;
    }
    if (domeCount_ > 0 && domeStops(fromX, fromY, e.x, e.y, dmg, st == Status::Shock)) {  // world 10: in a Legal's dome, from outside
        emit({Ev::Hit, u8(seat < 0 ? 255 : seat), 2, u8(e.kind), e.x, e.y, 0, 0, 0, atan2A(fromY - e.y, fromX - e.x), u16(i)});
        return 0;
    }
    if (d.turnPerDamage > 0) {
        // a mirror pillar (Facet's bowl): never hurt; each turnPerDamage on it turns its mirror an eighth, clockwise
        e.turnAcc += dmg;
        while (e.turnAcc >= d.turnPerDamage) {
            e.turnAcc -= d.turnPerDamage;
            e.yaw = u16(e.yaw - d.turnStep);
            emit({Ev::Attack, 255, u8(Atk::Reflect), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(i)});
        }
        e.flash = 2;
        return 0;
    }
    if (e.affixes & kClone) dmg = maxv(dmg, e.health);  // a Mirage's copy: one hit
    const u16 from = atan2A(fromY - e.y, fromX - e.x);
    const i32 off = angleDiff(e.yaw, from);
    const i32 aoff = off < 0 ? -off : off;
    // world 3, Permafrost: the side a hit comes from (front, right, back, left of its facing). A door standing there takes
    // it, and doorTimesQ8 of it reaches the boss; that door gone, the hit finds the core (its weak point). A door falling,
    // it kneels kneelTicks, the core open all round (Stunned: below)
    bool core = false;
    if (d.doorShareQ8 > 0) {
        const int side = aoff <= 8192 ? 0 : (aoff >= 24576 ? 2 : (off < 0 ? 1 : 3));
        if ((e.doorsDown >> side) & 1) {
            core = true;
        } else if (e.state != EState::Stunned) {
            e.doorHp[side] -= dmg;
            if (e.doorHp[side] <= 0) {
                e.doorsDown = u8(e.doorsDown | (1 << side));
                e.state = EState::Stunned, e.timer = maxv(1, d.kneelTicks);
                emit({Ev::Attack, 255, u8(Atk::Shield), u8(e.kind), e.x, e.y, side + 1, 0, 0, e.yaw, u16(i)});  // (x2: the side)
            }
            dmg = i32(i64(dmg) * d.doorTimesQ8 / 256);
        }
    }
    if (e.kind == c_->nestKind && k_->type == Mission::Nest && aoff > k_->nestArc / 2)  // NEST: armoured but on its glowing side
        dmg = i32(i64(dmg) * k_->nestArmourQ8 / 256);
    const bool weak = (e.state == EState::Stunned && d.weakQ8 != 256) || core;  // a boss's weak point, open while it is stuck
    if (weak) dmg = i32(i64(dmg) * d.weakQ8 / 256);
    const bool opened = e.open > 0 && d.openTimesQ8 > 0;  // a Geode lying open after its rolls: its core
    if (opened) dmg = i32(i64(dmg) * d.openTimesQ8 / 256);
    if (e.parry > 0 && seat == e.parrySeat && !d.parryOnHit) dmg = maxv(1, i32(i64(dmg) * d.parryTimesQ8 / 256));  // claws up against that hero
    // front armour (the kind's defence, the Armoured affix): blasts go round it, and the weak point; flame or arc too
    // when the kind's defence says so (ignoredBy)
    const bool around = (st == Status::Burn && (d.armourIgnore & 2)) || (st == Status::Shock && (d.armourIgnore & 4));
    for (int s = 0; s < cfg_.players; ++s)  // a hit on a Creeper frees whoever its vine holds; an HR Mech lets go after gripFree
        if (p_[s].heldBy == i) {
            if (p_[s].gripped && (p_[s].gripHits += dmg) < p_[s].gripFree) continue;
            if (p_[s].gripped) emit({Ev::Attack, 255, u8(Atk::Grab), u8(e.kind), e.x, e.y, p_[s].x, p_[s].y, 1, e.yaw, u16(i)});  // freed
            p_[s].held = 0, p_[s].heldBy = -1, p_[s].gripped = 0;
        }
    if (!blastDamage && !weak && !opened && !around) {
        const bool shield = d.shieldHealth > 0;  // a riot shield: the front armour holds only while it has some left
        if (d.defence == Def::FrontArmour && aoff <= d.defenceArc / 2 && (!shield || e.shieldHp > 0)) {
            if (shield) {
                e.shieldHp -= dmg;
                if (e.shieldHp <= 0) emit({Ev::Attack, 255, u8(Atk::Shield), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(i)});  // it breaks
            }
            dmg = i32(i64(dmg) * d.defenceTimesQ8 / 256);
        }
        if ((e.affixes & kArmoured) && aoff <= c_->t.armouredArc / 2) dmg = i32(i64(dmg) * c_->t.armouredQ8 / 256);
    }
    if (st == Status::Shock && e.bubble > 0) e.bubble = 0, e.bubbleWait = c_->t.shieldedReturnTicks;  // Shock strips a bubble
    if (e.bubble > 0) {
        const i32 take = minv(e.bubble, dmg);
        e.bubble -= take;
        dmg -= take;
        if (e.bubble <= 0) e.bubbleWait = c_->t.shieldedReturnTicks;
    }
    // the Foreman's ladle: hits while it winds up or swings add up; at ladle.healthShare of its health the ladle tips on
    // its cab: stunned (the weak point open) and selfDamageShare of its health off. PLACEHOLDER: any hit counts, not
    // only those on the ladle bone (no bone hit boxes yet)
    if (d.ladleShareQ8 > 0 && (e.state == EState::Windup || e.state == EState::Attacking)) {
        e.ladleHits += dmg;
        if (i64(e.ladleHits) * 256 >= i64(e.maxHealth) * d.ladleShareQ8) {
            e.ladleHits = 0;
            e.state = EState::Stunned;
            e.timer = maxv(1, d.stunTicks);
            dmg += i32(i64(e.maxHealth) * d.ladleSelfQ8 / 256);
            emit({Ev::Attack, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, 0, 0, e.radius * 2, e.yaw, u16(i)});
        }
    }
    e.health -= dmg;
    e.flash = 2;
    e.lastHitBy = seat;
    e.hurtTick = tick_;
    // a boss lights the quadrant it stands in each time it loses a tenth of its health (GAME_DESIGN 3.1)
    if (e.mark == 2 && seat >= 0) {
        const i32 tenth = i32(i64(maxv(0, e.health)) * 10 / maxv(1, e.maxHealth));
        while (e.lastTenth > tenth) {
            --e.lastTenth;
            lightQuadrant(e.x, e.y, seat);
        }
    }
    if (shove > 0 && !d.large && !(e.affixes & kGiant)) {
        const u16 a = u16(from + 32768);
        e.shoveX += dirX(a, shove / 6);
        e.shoveY += dirY(a, shove / 6);
    }
    if (st == Status::Burn) {
        const HeroDef& h = c_->heroes[p_[seat < 0 ? 0 : seat].hero];
        e.burnTicks = c_->t.burnTicks * h.burnTimesQ8 / 256;
        e.burnDps = c_->t.burnDps;
        e.burnBy = seat;
    } else if (st == Status::Shock && e.shockTicks <= 0) {
        e.shockTicks = c_->t.shockStun;
        // world 8: a flooded street carries it: everything else standing in the water within 6 m is shocked too
        const HazardDef* g = e.z == 0 ? groundHazard(e.x, e.y) : nullptr;
        if (g && (g->flags & 16))
            for (int j = 0; j < kMaxEnemies; ++j) {
                Enemy& o = e_[j];
                if (j == i || o.state == EState::Dead || o.state == EState::Arriving || o.z != 0 || o.shockTicks > 0 || !within(o.x, o.y, e.x, e.y, kOne * 6))
                    continue;
                if (groundHazard(o.x, o.y) != g) continue;
                o.shockTicks = c_->t.shockStun;
                emit({Ev::Bolt, u8(seat < 0 ? 255 : seat), 0, 0, e.x, e.y, o.x, o.y});
            }
    }
    emit({Ev::Hit, u8(seat < 0 ? 255 : seat), u8((crit ? 1 : 0) | (aoff <= d.defenceArc / 2 && d.defence == Def::FrontArmour ? 2 : 0)),
          u8(e.kind), e.x, e.y, 0, 0, dmg, from, u16(i)});
    if (e.health <= 0) killEnemy(i, seat, dirX(u16(from + 32768), kOne), dirY(u16(from + 32768), kOne), seat >= 0);
    return dmg;
}

void World::tickProjectiles() {
    for (int pi = 0; pi < kMaxProjectiles; ++pi) {
        Projectile& p = pr_[pi];
        if (!p.alive) continue;
        if (p.fromEnemy) {
            p.x += p.vx;
            p.y += p.vy;
            if (p.kind == Proj::Pellet) {  // a shard (the Barnacle's mine): straight on, into the first hero it meets
                bool hit = false;
                for (int s = 0; s < cfg_.players && !hit; ++s)
                    if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, p.x, p.y, p.radius + c_->t.heroRadius))
                        hurtPlayer(s, p.damage, p.x - p.vx, p.y - p.vy), hit = true;
                if (hit || --p.ticks <= 0 || blocked(p.x, p.y, 0, true)) p.alive = false;
                continue;
            }
            // a lobbed glob: flies to its mark, lands, hurts whoever is under it, leaves a pool (a slick if it has a
            // traction); an ink glob covers part of the screen of a hero it hits
            if (--p.ticks > 0) continue;
            p.alive = false;
            if (p.sprout >= 0) {  // the Podmortar's seed: a Creeper comes up where it lands
                i32 sx = p.x, sy = p.y;
                pushOut(sx, sy, c_->enemies[p.sprout].radius);
                spawnEnemy(p.sprout, sx, sy, 0, false, 0);
            }
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, p.x, p.y, p.radius)) {
                    hurtPlayer(s, p.damage, p.x, p.y);
                    if (p.inkTicks > 0 && p_[s].state == PState::Standing)
                        emit({Ev::Ink, u8(s), 0, u8(minv(p.inkQ8 / 2, 255)), p.x, p.y, p.x - p.vx * 8, p.y - p.vy * 8, p.inkTicks});
                }
            emit({Ev::Pool, 255, 0, 0, p.x, p.y, 0, 0, p.poolRadius});
            if (p.poolTicks > 0) {
                if (p.maxPools > 0) {  // the Ladler: at most maxPools of its own; the next puts out its first
                    int n = 0, oldest = -1;
                    for (int zi = 0; zi < kMaxZones; ++zi)
                        if (z_[zi].kind == ZoneKind::Pool && z_[zi].source == p.src) {
                            ++n;
                            if (oldest < 0 || z_[zi].ticks < z_[oldest].ticks) oldest = zi;
                        }
                    if (n >= p.maxPools && oldest >= 0) z_[oldest].kind = ZoneKind::None;
                }
                const int zi = addZone(ZoneKind::Pool);
                if (zi >= 0) {
                    Zone& z = z_[zi];
                    z.x = p.x, z.y = p.y, z.radius = p.poolRadius, z.ticks = z.total = p.poolTicks, z.dps = p.poolDps;
                    z.width = p.poolTractionQ8;  // a slick pool's traction (0: none)
                    z.source = p.src;
                    z.length = p.poolAcid ? 2 : 0;  // acid (the Nurse's): it corrodes
                }
            }
            continue;
        }
        if (p.blast == 0 && (p.kind == Proj::Bullet || p.kind == Proj::Pellet || p.kind == Proj::Slug))
            for (const Enemy& m : e_)
                if (m.state != EState::Dead && (m.affixes & kMagnetic) && within(m.x, m.y, p.x, p.y, c_->t.magneticRange)) {
                    const u16 a = turnToward(atan2A(p.vy, p.vx), atan2A(m.y - p.y, m.x - p.x), 900);
                    p.vx = dirX(a, p.speed);
                    p.vy = dirY(a, p.speed);
                    break;
                }
        p.speed += p.accel;
        if (p.accel) {
            const u16 a = atan2A(p.vy, p.vx);
            p.vx = dirX(a, p.speed);
            p.vy = dirY(a, p.speed);
        }
        const i32 ox = p.x, oy = p.y;
        p.x += p.vx;
        p.y += p.vy;
        // world 7: a crystal (`reflector`) sends a shot (not a rocket's) off at the mirror angle with keepsDamageShare of
        // its damage, and from then on it can hit heroes too
        if (p.blast == 0)
            for (int h = 0; h < a_->hazardCount; ++h) {
                const HazardDef& hz = a_->hazards[h];
                if (hz.kind != u8(Hz::Reflector) || ((hzMask_ >> h) & 1) || !within(p.x, p.y, hz.x, hz.y, hz.a + p.radius)) continue;
                const u16 n = atan2A(p.y - hz.y, p.x - hz.x);
                const u16 a = u16(2 * i32(n) - i32(atan2A(p.vy, p.vx)) + 32768);
                p.vx = dirX(a, p.speed), p.vy = dirY(a, p.speed);
                p.x = hz.x + dirX(n, hz.a + p.radius + kOne / 16), p.y = hz.y + dirY(n, hz.a + p.radius + kOne / 16);
                p.damage = i32(i64(p.damage) * hz.valueQ8 / 256);
                p.bounced = 1;
                emit({Ev::Hazard, 255, 4, hz.kind, p.x, p.y, 0, 0, hz.a, 0, u16(h)});
                break;
            }
        bool done = --p.ticks <= 0 || blocked(p.x, p.y, 0, true);
        if (done && p.ticks > 0) {
            // into a wall: shard cover or a live car takes the shot's damage (hitProp: at none it breaks or goes up)
            for (int h = 0; h < a_->hazardCount; ++h) {
                const HazardDef& hz = a_->hazards[h];
                if (hz.kind == u8(Hz::Turret) && within(p.x, p.y, hz.x, hz.y, hz.b + kOne / 2)) {  // world 10: a turret's post
                    turretHit(h, p.damage, p.owner);
                    break;
                }
                if ((hz.kind != u8(Hz::BreakableWall) && hz.kind != u8(Hz::ExplodingProp)) || ((hzMask_ >> h) & 1) ||
                    !within(p.x, p.y, hz.x, hz.y, hz.a + (hz.kind == u8(Hz::ExplodingProp) ? kOne * 2 : kOne / 2)))
                    continue;
                hitProp(h, p.damage, p.owner);
                break;
            }
        }
        if (!done && domeCount_ > 0 &&  // world 10: into a Legal's dome from outside: it stops on the skin (a rocket bursts there)
            domeStops(ox, oy, p.x, p.y, p.damage, p.weapon >= 0 && c_->weapons[p.weapon].status == Status::Shock)) {
            emit({Ev::Hit, u8(p.owner < cfg_.players ? p.owner : 255), 2, 0, ox, oy, 0, 0, 0, atan2A(-p.vy, -p.vx), 0xFFFF});
            p.x = ox, p.y = oy;
            done = true;
        }
        if (!done)  // world 8: a shot through a Podmortar's seed in the air bursts it (and the shot)
            for (Projectile& q : pr_) {
                if (!q.alive || !q.shootable || segDist2(ox, oy, p.x, p.y, q.x, q.y) > sq64(p.radius + kOne / 2)) continue;
                q.alive = false;
                emit({Ev::Explosion, u8(p.owner), 4, 0, q.x, q.y, 0, 0, kOne / 2});
                done = true;
                break;
            }
        if (!done && p.bounced)  // sent back off a crystal: it hits a hero as well as an enemy
            for (int s = 0; s < cfg_.players && !done; ++s)
                if (p_[s].state == PState::Standing && segDist2(ox, oy, p.x, p.y, p_[s].x, p_[s].y) <= sq64(c_->t.heroRadius + p.radius)) {
                    hurtPlayer(s, p.damage, ox, oy);
                    done = true;
                }
        // the enemies under the path, in the 2 m grid's cells round it
        if (!done) {
            const int gx0 = clampv(int((minv(ox, p.x) - flowX0_ - kOne * 2) / (kOne * 2)), 0, kGridW - 1);
            const int gx1 = clampv(int((maxv(ox, p.x) - flowX0_ + kOne * 2) / (kOne * 2)), 0, kGridW - 1);
            const int gy0 = clampv(int((minv(oy, p.y) - flowY0_ - kOne * 2) / (kOne * 2)), 0, kGridH - 1);
            const int gy1 = clampv(int((maxv(oy, p.y) - flowY0_ + kOne * 2) / (kOne * 2)), 0, kGridH - 1);
            for (int gy = gy0; gy <= gy1 && !done; ++gy)
                for (int gx = gx0; gx <= gx1 && !done; ++gx)
                    for (int i = gridHead_[gy * kGridW + gx]; i >= 0 && !done; i = gridNext_[i]) {
                        Enemy& e = e_[i];
                        if (e.state == EState::Dead || e.state == EState::Arriving || e.z > kOne * 2 || e.z < 0) continue;
                        if (p.pierce && ((p.hitMask >> (i & 15)) & 1)) continue;
                        if (segDist2(ox, oy, p.x, p.y, e.x, e.y) > sq64(e.hitRadius + p.radius + c_->t.shotPad)) continue;
                        if (p.blast > 0) {
                            p.x = e.x, p.y = e.y;
                            done = true;
                            break;
                        }
                        const WeaponDef& w = c_->weapons[p.weapon];
                        const EnemyDef& ed = c_->enemies[e.kind];
                        if (ed.reflectCount > 0) {
                            // a Prism's front face sends the shot back as a fan of reflectCount (reflectSpread wide) at
                            // reflectShare of its damage, toward where it came from; it takes nothing from it
                            const u16 back = atan2A(oy - e.y, ox - e.x);
                            const i32 off = angleDiff(e.yaw, back);
                            if ((off < 0 ? -off : off) <= ed.reflectArc / 2) {
                                const i32 dist = p.owner < cfg_.players ? maxv(kOne * 4, length(p_[p.owner].x - e.x, p_[p.owner].y - e.y))
                                                                        : kOne * 10;
                                const i32 dmg = i32(i64(p.damage) * ed.reflectShareQ8 / 256);
                                // one fan each 0.25 s; the shots between stop on its face (as the curl's)
                                const int fans = tick_ - e.hurtTick >= 15 ? ed.reflectCount : 0;
                                if (fans) e.hurtTick = tick_;
                                for (int k = 0; k < fans; ++k) {
                                    const i32 a = ed.reflectCount > 1 ? -i32(ed.reflectSpread) / 2 + i32(ed.reflectSpread) * k / (ed.reflectCount - 1) : 0;
                                    enemyShot(i, e.x, e.y, u16(back + a), dist, kOne / 2, dmg, kOne / 2);
                                }
                                emit({Ev::Hazard, 255, 4, u8(Hz::Reflector), e.x, e.y, 0, 0, e.radius, 0, 255});
                                done = true;
                                break;
                            }
                        }
                        if (ed.parryOnHit && ((ed.parryDeflects >> u32(p.kind)) & 1)) {
                            // the Bladeguard: blades up, the shot glances off (and who fired it has earned the lunge); down, the
                            // first hit of a burst brings them up parryAfter later
                            if (e.parry > 0) {
                                if (e.parryHit < 0 && p.owner < cfg_.players) e.parryHit = p.owner;
                                emit({Ev::Hit, u8(p.owner < cfg_.players ? p.owner : 255), 2, u8(e.kind), e.x, e.y, 0, 0, 0, atan2A(oy - e.y, ox - e.x), u16(i)});
                                done = true;
                                break;
                            }
                            if (e.parryWait == 0 && e.parryCd == 0 && e.state != EState::Charging && p.owner < cfg_.players)
                                e.parryWait = maxv(1, ed.parryAfter), e.parrySeat = p.owner;
                        }
                        if (ed.defence == Def::Curl && e.curl > 0) {
                            // curled: the shot comes back at whoever fired it ("YOUR BULLETS COME BACK", 3.2's hint)
                            // one shot back each 0.25 s; the rest stop on the shell (PLACEHOLDER rate)
                            if (p.owner < cfg_.players && tick_ - e.hurtTick >= 15) reflectShot(i, p.owner, p.damage), e.hurtTick = tick_;
                            done = true;
                            break;
                        }
                        damageEnemy(i, p.damage, p.owner, w.status, ox, oy, p.shove, p.crit, false);
                        if (ed.defence == Def::Curl && e.state != EState::Dead && e.curlWait == 0 && ed.curlTicks > 0) {
                            e.curl = ed.curlTicks;  // shot: it curls (this shot still hits), then stays open openSeconds
                            e.curlWait = ed.curlTicks + ed.openTicks;
                            e.state = EState::Stunned;  // the view's `special` clip; it neither moves nor bites
                            e.timer = ed.curlTicks;
                            emit({Ev::Attack, 255, u8(Atk::Reflect), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(i)});
                        }
                        if (p.pierce) p.hitMask |= u16(1 << (i & 15));
                        else done = true;
                    }
        }
        if (done) {
            p.alive = false;
            if (p.blast > 0) {
                emit({Ev::Explosion, p.owner, 0, 0, p.x, p.y, 0, 0, p.blast});
                blast(p.x, p.y, p.blast, p.damage, p.falloffQ8, p.shove, p.owner, false, 0);
                for (int s = 0; s < cfg_.players; ++s)  // a team-mate's explosion pushes you 1 m and does nothing else
                    if (s != p.owner && within(p_[s].x, p_[s].y, p.x, p.y, p.blast)) {
                        const u16 a = atan2A(p_[s].y - p.y, p_[s].x - p.x);
                        p_[s].x += dirX(a, c_->t.heroRadius * 2);
                        p_[s].y += dirY(a, c_->t.heroRadius * 2);
                    }
            }
        }
    }
}

void World::tickZones() {
    const Tuning& t = c_->t;
    for (int zi = 0; zi < kMaxZones; ++zi) {
        Zone& z = z_[zi];
        if (z.kind == ZoneKind::None) continue;
        switch (z.kind) {
            case ZoneKind::Pool:
                if (tick_ % 6 == 0)
                    for (int s = 0; s < cfg_.players; ++s)
                        if (within(p_[s].x, p_[s].y, z.x, z.y, z.radius)) {
                            hurtPlayer(s, z.dps / 10, z.x, z.y);
                            if (z.length == 2 && p_[s].state == PState::Standing && p_[s].safeTicks == 0)  // acid: corroded
                                p_[s].corrode = maxv(p_[s].corrode, c_->t.acidTicks);
                        }
                break;
            case ZoneKind::Fire:
                if (tick_ % 6 == 0)
                    for (int i = 0; i < kMaxEnemies; ++i)
                        if (e_[i].state != EState::Dead && within(e_[i].x, e_[i].y, z.x, z.y, z.radius + e_[i].radius))
                            damageEnemy(i, z.dps / 10, z.owner, Status::Burn, z.x, z.y, 0, false, true);
                break;
            case ZoneKind::Grenade: {
                // flies to its mark (an arc), then the fuse, then the blast
                if (z.vz != 0 || z.z > 0) {
                    z.x += z.vx, z.y += z.vy, z.z += z.vz;
                    z.vz -= kOne * 20 / (kTicksPerSecond * kTicksPerSecond);
                    if (z.z <= 0) z.z = 0, z.vz = 0, z.vx = z.vy = 0, pushOut(z.x, z.y, kOne / 8);
                    break;
                }
                if (--z.health > 0) break;
                const int s = z.owner;
                const GadgetDef& g = c_->gadgets[p_[s].gadget];
                const i32 r = g.radius * c_->heroes[p_[s].hero].blastTimesQ8 / 256;
                emit({Ev::Explosion, u8(s), 1, 0, z.x, z.y, 0, 0, r});
                blast(z.x, z.y, r, i32(i64(g.damage) * cfg_.weaponDamageQ8[s][0] / 256), g.falloffQ8, g.shove, s, false, 0);
                z.kind = ZoneKind::None;
                continue;
            }
            case ZoneKind::Strike:
                if (z.ticks == 1) {
                    emit({Ev::Explosion, z.owner, 2, 0, z.x, z.y, 0, 0, z.radius});
                    blast(z.x, z.y, z.radius, z.damage, 128, kOne * 2, z.owner, false, 0);
                }
                break;
            case ZoneKind::Wall:
                // Lockdown: nothing passes in; an enemy against it is pushed back
                for (int i = 0; i < kMaxEnemies; ++i) {
                    Enemy& e = e_[i];
                    if (e.state == EState::Dead) continue;
                    const i32 dx = e.x - z.x, dy = e.y - z.y;
                    const i32 lx = i32((i64(dx) * cosA(z.angle) + i64(dy) * sinA(z.angle)) >> 14);
                    const i32 ly = i32((-i64(dx) * sinA(z.angle) + i64(dy) * cosA(z.angle)) >> 14);
                    const i32 hx = z.width / 2 + e.radius, hy = z.length / 2 + e.radius;
                    if (lx > -hx && lx < hx && ly > -hy && ly < hy) {
                        const i32 nx = lx < 0 ? -hx : hx;
                        e.x = z.x + i32((i64(nx) * cosA(z.angle) - i64(ly) * sinA(z.angle)) >> 14);
                        e.y = z.y + i32((i64(nx) * sinA(z.angle) + i64(ly) * cosA(z.angle)) >> 14);
                        if (e.state == EState::Attacking || e.state == EState::Charging) z.health -= kHp * 2;
                    }
                }
                if (z.health <= 0) z.ticks = 1;
                break;
            case ZoneKind::Field:
                if (tick_ % 6 == 0)
                    for (int s = 0; s < cfg_.players; ++s)
                        if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, z.x, z.y, z.radius))
                            p_[s].health = minv(p_[s].maxHealth, p_[s].health + z.dps / 10);
                break;
            default: break;
        }
        if (z.ticks > 0 && --z.ticks == 0) z.kind = ZoneKind::None;
    }
    (void)t;
}

void World::throwGadget(int s) {
    Player& p = p_[s];
    const GadgetDef& g = c_->gadgets[p.gadget];
    const HeroDef& h = c_->heroes[p.hero];
    // the mark: the nearest enemy in the aim's cone inside the throw, else the throw's full length
    i32 dist = c_->t.gadgetThrow;
    const int tgt = aimTarget(s, p.aim, degToA(30), c_->t.gadgetThrow);
    if (tgt >= 0) dist = length(e_[tgt].x - p.x, e_[tgt].y - p.y);
    const int zi = addZone(ZoneKind::Grenade);
    if (zi < 0) return;
    Zone& z = z_[zi];
    z.owner = u8(s);
    z.x = p.x, z.y = p.y, z.z = kOne;
    const i32 n = maxv(1, g.flightTicks);
    z.vx = dirX(p.aim, dist) / n;
    z.vy = dirY(p.aim, dist) / n;
    z.vz = kOne * 20 / (kTicksPerSecond * kTicksPerSecond) * n / 2;
    z.health = g.fuseTicks;
    z.radius = g.radius * h.blastTimesQ8 / 256;
    z.tele = Telegraph::Disc;
    p.gadgetCd = g.cooldownTicks * h.gadgetCdQ8 / 256;
    emit({Ev::Gadget, u8(s), 0, 0, p.x, p.y, p.x + dirX(p.aim, dist), p.y + dirY(p.aim, dist), z.radius, p.aim});
}

void World::startOvertime(int s) {
    Player& p = p_[s];
    const HeroDef& h = c_->heroes[p.hero];
    p.overtime = 0;
    p.otTicks = maxv(1, h.otTicks);
    p.otTimer = 0;
    p.otX = p.x, p.otY = p.y, p.otAim = p.aim;
    emit({Ev::Overtime, u8(s), 0, u8(h.overtime), p.x, p.y, 0, 0, 0, p.aim});
    if (h.overtime == OvertimeKind::Lockdown) {
        // four panels across the aim, 3 m in front
        const i32 cx = p.x + dirX(p.aim, kOne * 3), cy = p.y + dirY(p.aim, kOne * 3);
        const i32 pw = h.otWidth / maxv(1, h.otCount);
        for (int k = 0; k < h.otCount; ++k) {
            const int zi = addZone(ZoneKind::Wall);
            if (zi < 0) break;
            Zone& z = z_[zi];
            const i32 off = -h.otWidth / 2 + pw / 2 + pw * k;
            z.owner = u8(s);
            z.x = cx + dirX(u16(p.aim + 16384), off);
            z.y = cy + dirY(u16(p.aim + 16384), off);
            z.angle = p.aim;
            z.width = kOne / 3;
            z.length = pw;
            z.health = h.otDamage;  // a panel's health
            z.ticks = z.total = h.otTicks;
        }
    } else if (h.overtime == OvertimeKind::SiteClearance) {
        for (int k = 0; k < h.otCount; ++k) {
            const int zi = addZone(ZoneKind::Strike);
            if (zi < 0) break;
            Zone& z = z_[zi];
            z.owner = u8(s);
            z.x = p.x + dirX(p.aim, kOne * 4 + k * kOne * 3);
            z.y = p.y + dirY(p.aim, kOne * 4 + k * kOne * 3);
            pushOut(z.x, z.y, 0);
            z.radius = h.otRadius * h.blastTimesQ8 / 256;
            z.damage = i32(i64(h.otDamage) * cfg_.weaponDamageQ8[s][0] / 256);
            z.tele = Telegraph::Disc;
            z.ticks = z.total = 30 + k * h.otTicks / maxv(1, h.otCount);
        }
    } else if (h.overtime == OvertimeKind::Triage) {
        const int zi = addZone(ZoneKind::Field);
        if (zi >= 0) {
            Zone& z = z_[zi];
            z.owner = u8(s);
            z.x = p.x, z.y = p.y, z.radius = h.otRadius, z.dps = h.otDamage, z.ticks = z.total = h.otTicks;
        }
    }
}

void World::tickOvertime(int s) {
    Player& p = p_[s];
    const HeroDef& h = c_->heroes[p.hero];
    ++p.otTimer;
    const i32 dmgQ8 = cfg_.weaponDamageQ8[s][0];
    switch (h.overtime) {
        case OvertimeKind::LiveWire:
            // lightning from her to every enemy within 9 m, four times a second, chaining once
            if (p.otTimer % maxv(1, kTicksPerSecond / maxv(1, h.otRate)) == 0)
                for (int i = 0; i < kMaxEnemies; ++i) {
                    const Enemy& e = e_[i];
                    if (e.state == EState::Dead || e.state == EState::Arriving || !within(e.x, e.y, p.x, p.y, h.otRadius)) continue;
                    emit({Ev::Bolt, u8(s), 1, 0, p.x, p.y, e.x, e.y});
                    damageEnemy(i, i32(i64(h.otDamage) * dmgQ8 / 256), s, Status::Shock, p.x, p.y, 0, false, true);
                }
            break;
        case OvertimeKind::Backdraft: {
            // a ring of fire walks out to 10 m and back
            const i32 half = maxv(1, h.otTicks / 2);
            const i32 r = p.otTimer <= half ? h.otRadius * p.otTimer / half : h.otRadius * (h.otTicks - p.otTimer) / half;
            if (p.otTimer % 6 == 0)
                for (int i = 0; i < kMaxEnemies; ++i) {
                    const Enemy& e = e_[i];
                    if (e.state == EState::Dead || e.state == EState::Arriving) continue;
                    const i32 d = length(e.x - p.x, e.y - p.y);
                    if (d > r - kOne - e.radius && d < r + kOne + e.radius)
                        damageEnemy(i, i32(i64(h.otDamage) * dmgQ8 / 256 / 10), s, Status::Burn, p.x, p.y, 0, false, true);
                }
            p.otX = p.x, p.otY = p.y, p.otAim = u16(r);
            break;
        }
        case OvertimeKind::Triage:
            p.otX = p.x, p.otY = p.y;
            break;
        default: break;
    }
    if (--p.otTicks <= 0) p.otTicks = 0;
}

}  // namespace sq::sim
