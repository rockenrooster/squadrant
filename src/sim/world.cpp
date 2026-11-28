// The world's tick, the heroes, pickups, the Sweep and the contract (TECH_SPEC 3.2; GAME_DESIGN 1 to 3, 8).
#include "sim/world.h"

#include <cstring>

namespace sq::sim {

namespace {
bool edge(const Player& p, u8 b) { return (p.in.buttons & b) && !(p.buttonsPrev & b); }
}  // namespace

void World::init(const WorldConfig& cfg) {
    cfg_ = cfg;
    c_ = cfg.content;
    k_ = &c_->contracts[cfg.contract];
    a_ = &c_->arenas[k_->arena];
    rng_.seed(cfg.seed, 1);
    dirRng_.seed(cfg.seed, 2);
    dropRng_.seed(cfg.seed, 3);
    tick_ = 0;
    phase_ = Phase::Drop;
    dropTicks_ = 2 * kTicksPerSecond;
    fightTicks_ = 0;
    evCount_ = 0;
    alive_ = 0;
    blockerOff_ = 0;
    shatterCount_ = 0;
    for (Enemy& e : e_) e = Enemy{};
    for (Projectile& p : pr_) p = Projectile{};
    for (Zone& z : z_) z = Zone{};
    for (Pickup& p : pk_) p = Pickup{};
    for (int q = 0; q < 4; ++q) quad_[q] = 0, quadSeat_[q] = -1, quadEmpty_[q] = 0;
    mult_ = 0;
    multDecay_ = 0;
    sweeps_ = 0;
    wave_ = 0;
    beat_ = 0;
    beatTick_ = 0;
    beatSpent2_ = 0;
    beatsPlayed_ = 0;
    overtimeQ8_ = 256;
    spent2_ = 0;
    breather_ = 0;
    pendCount_ = 0;
    waveDone_ = false;
    lastFired_ = -1;
    for (Corpse& b : corpse_) b = {-1, 0, 0, 0};
    corpseNext_ = regrowCount_ = 0;
    bossIdx_ = -1;
    chamber_ = 0, chamberSince_ = -1, chamberHealth_ = 0, hopping_ = false;
    for (int n = 0; n < 8; ++n) nodeIdx_[n] = -1, nodeGen_[n] = 0, nodeBack_[n] = nodeDied_[n] = 0;
    nodesStunned_ = false;
    for (int& p : podIdx_) p = -1;
    podsUp_ = false;
    stage_ = domeCount_ = 0;
    const Tuning& t = c_->t;
    for (int s = 0; s < kMaxPlayers; ++s) {
        Player& p = p_[s];
        p = Player{};
        if (s >= cfg.players) continue;
        p.state = PState::Dropping;
        p.hero = clampv(cfg.hero[s], 0, c_->heroCount - 1);
        p.suit = cfg.suit[s] >= 0 ? cfg.suit[s] : (k_->kitSuit >= 0 ? k_->kitSuit : 0);
        p.gadget = cfg.gadget[s] >= 0 ? cfg.gadget[s] : (k_->kitGadget >= 0 ? k_->kitGadget : 0);
        const SuitDef& suit = c_->suits[p.suit];
        const HeroDef& h = c_->heroes[p.hero];
        p.maxHealth = p.health = suit.health;
        p.maxShield = p.shield = h.shield > 0 ? h.shield : suit.shield;
        p.x = p.px = a_->podX + (s % 2 ? kOne * 2 : -kOne * 2);
        p.y = p.py = a_->podY - kOne * 2 + (s / 2) * kOne * 2;
        p.aim = p.body = 16384;  // up the screen
        p.dashCharges = t.dashCharges;
        p.claims = cfg.players == 1 ? t.insuranceClaims : 0;
        int prim = cfg.primary[s] >= 0 ? cfg.primary[s] : k_->kitPrimary;
        int heavy = cfg.heavy[s] >= 0 ? cfg.heavy[s] : k_->kitHeavy;
        for (int w = 0; w < c_->weaponCount && (prim < 0 || heavy < 0); ++w) {  // no kit named: the first of each slot
            if (prim < 0 && !c_->weapons[w].heavy) prim = w;
            if (heavy < 0 && c_->weapons[w].heavy) heavy = w;
        }
        p.slots[0].def = prim;
        p.slots[1].def = heavy;
        if (heavy >= 0) p.slots[1].ammo = c_->weapons[heavy].ammo;
    }
    startMission();
    anchor();
    // the flow fields' grid: the arena's rectangle in 0.5 m cells, blockers marked solid
    flowX0_ = -a_->sizeX / 2;
    flowY0_ = -a_->sizeY / 2;
    for (int cy = 0; cy < kFlowH; ++cy)
        for (int cx = 0; cx < kFlowW; ++cx) {
            const i32 x = flowX0_ + cx * kCell + kCell / 2, y = flowY0_ + cy * kCell + kCell / 2;
            const bool out = x > a_->sizeX / 2 - kOne || y > a_->sizeY / 2 - kOne || x < -a_->sizeX / 2 + kOne || y < -a_->sizeY / 2 + kOne;
            solid_[cy * kFlowW + cx] = out || blocked(x, y, kOne / 4) ? 1 : 0;
        }
    for (int f = 0; f < kFields; ++f) buildFlow(f);
    flowNext_ = 0;
    initHazards();
    emit({Ev::Drop, 255, 0, 0, a_->podX, a_->podY});
}

void World::emit(const Event& e) {
    if (evCount_ < kMaxEvents) ev_[evCount_++] = e;
}

void World::tick(const Input* inputs) {
    evCount_ = 0;
    ++tick_;
    for (int s = 0; s < cfg_.players; ++s) {
        p_[s].buttonsPrev = p_[s].in.buttons;
        p_[s].in = inputs[s];
        p_[s].px = p_[s].x;
        p_[s].py = p_[s].y;
    }
    for (Enemy& e : e_) e.px = e.x, e.py = e.y;
    for (Projectile& p : pr_) p.px = p.x, p.py = p.y;
    if (phase_ == Phase::Done || phase_ == Phase::Failed) {
        tickPlayers();
        return;
    }
    if (phase_ == Phase::Drop) {
        if (--dropTicks_ <= 0) {
            phase_ = Phase::Fight;
            for (int s = 0; s < cfg_.players; ++s) p_[s].state = PState::Standing;
            emit({Ev::Landing, 255, 0, 0, a_->podX, a_->podY});
            emit({Ev::Wave, 255, 0, 0, 0, 0, 0, 0, 0});
            startBeat();
        }
        return;
    }
    ++fightTicks_;
    tickContract();
    // the flow field of one seat a tick, in rotation (TECH_SPEC 3.3)
    {
        const int nf = cfg_.players + (hasBeacon() ? 1 : 0);
        const int f = flowNext_ % maxv(1, nf);
        buildFlow(f < cfg_.players ? f : kMaxPlayers);
        flowNext_ = (flowNext_ + 1) % maxv(1, nf);
    }
    tickEnemies();
    tickPlayers();
    tickProjectiles();
    tickZones();
    tickHazards();
    tickPickups();
    tickSweep();
}

void World::anchor() {
    if (hasBeacon()) {  // HOLD: the quadrants are the beacon's
        ax_ = beaconX_, ay_ = beaconY_;
        return;
    }
    i64 sx = 0, sy = 0;
    int n = 0;
    for (int s = 0; s < cfg_.players; ++s)
        if (p_[s].state == PState::Standing) sx += p_[s].x, sy += p_[s].y, ++n;
    if (n) ax_ = i32(sx / n), ay_ = i32(sy / n);
}

bool World::blocked(i32 x, i32 y, i32 r, bool shot) const {
    for (int i = 0; i < a_->blockerCount; ++i) {
        if ((blockerOff_ >> i) & 1) continue;  // broken (shard cover, a crystal)
        const ArenaDef::Blocker& b = a_->blockers[i];
        if (shot && b.low) continue;  // water, a trench's lip: shots pass over
        if (!b.box) {
            if (within(x, y, b.x, b.y, b.a + r)) return true;
        } else {
            const i32 dx = x - b.x, dy = y - b.y;
            const i32 lx = i32((i64(dx) * cosA(b.yaw) + i64(dy) * sinA(b.yaw)) >> 14);
            const i32 ly = i32((-i64(dx) * sinA(b.yaw) + i64(dy) * cosA(b.yaw)) >> 14);
            if (lx > -b.a / 2 - r && lx < b.a / 2 + r && ly > -b.b / 2 - r && ly < b.b / 2 + r) return true;
        }
    }
    return false;
}

void World::pushOut(i32& x, i32& y, i32 r, bool overLow) const {
    for (int i = 0; i < a_->blockerCount; ++i) {
        const ArenaDef::Blocker& b = a_->blockers[i];
        if ((overLow && b.low) || ((blockerOff_ >> i) & 1)) continue;
        if (!b.box) {
            const i32 dx = x - b.x, dy = y - b.y, rr = b.a + r;
            const i64 d2 = sq64(dx) + sq64(dy);
            if (d2 >= sq64(rr)) continue;
            const i32 d = length(dx, dy);
            if (d == 0) {
                x = b.x + rr;
                continue;
            }
            x = b.x + i32(i64(dx) * rr / d);
            y = b.y + i32(i64(dy) * rr / d);
        } else {
            const i32 dx = x - b.x, dy = y - b.y;
            const i32 c = cosA(b.yaw), s = sinA(b.yaw);
            i32 lx = i32((i64(dx) * c + i64(dy) * s) >> 14), ly = i32((-i64(dx) * s + i64(dy) * c) >> 14);
            const i32 hx = b.a / 2 + r, hy = b.b / 2 + r;
            if (lx <= -hx || lx >= hx || ly <= -hy || ly >= hy) continue;
            const i32 ox = hx - (lx < 0 ? -lx : lx), oy = hy - (ly < 0 ? -ly : ly);
            if (ox < oy) lx = lx < 0 ? -hx : hx;
            else ly = ly < 0 ? -hy : hy;
            x = b.x + i32((i64(lx) * c - i64(ly) * s) >> 14);
            y = b.y + i32((i64(lx) * s + i64(ly) * c) >> 14);
        }
    }
    const i32 mx = a_->sizeX / 2 - kOne - r, my = a_->sizeY / 2 - kOne - r;
    x = clampv(x, -mx, mx);
    y = clampv(y, -my, my);
}

// ---------------------------------------------------------------------------------------------------------------- heroes

void World::tickPlayers() {
    for (int s = 0; s < cfg_.players; ++s) tickPlayer(s);
    anchor();
    // all down: the contract fails (an insurance claim in hand is not down yet)
    if (phase_ == Phase::Fight || phase_ == Phase::Breather) {
        bool anyUp = false;
        for (int s = 0; s < cfg_.players; ++s)
            anyUp |= p_[s].state == PState::Standing || (p_[s].state == PState::Down && p_[s].claimTimer > 0);
        if (!anyUp) {
            phase_ = Phase::Failed;
            mult_ = 0;
            emit({Ev::End, 255, 0, 0});
        }
    }
}

void World::tickPlayer(int s) {
    Player& p = p_[s];
    const Tuning& t = c_->t;
    if (p.hurtFlash > 0) --p.hurtFlash;
    if (p.state == PState::Down) {
        // crawl, bleed, an insurance claim, or a team-mate's revive
        const i32 len = length(p.in.moveX, p.in.moveY);
        if (len > 100) {
            p.x += i32(i64(p.in.moveX) * t.crawlSpeed / maxv(len, 1024));
            p.y += i32(i64(p.in.moveY) * t.crawlSpeed / maxv(len, 1024));
            pushOut(p.x, p.y, t.heroRadius);
        }
        if (p.claimTimer > 0) {
            if (--p.claimTimer == 0) {
                p.state = PState::Standing;
                p.health = t.reviveHealth;
                p.safeTicks = t.reviveSafeTicks;
                blast(p.x, p.y, t.insuranceKnock, 0, 0, t.insuranceKnock, s, false, 0);
                emit({Ev::Insurance, u8(s), 0, 0, p.x, p.y});
            }
            return;
        }
        bool reviving = false;
        for (int o = 0; o < cfg_.players; ++o) {
            const Player& q = p_[o];
            if (o == s || q.state != PState::Standing) continue;
            const bool heavyFire = q.active == 1 && (q.in.buttons & kFire);
            if (!heavyFire && within(q.x, q.y, p.x, p.y, t.reviveRadius)) {
                reviving = true;
                const i32 rate = c_->heroes[q.hero].reviveTimesQ8 < 256 ? 2 : 1;  // Patch revives in half the time
                p.reviveProgress += rate;
            }
        }
        if (!reviving) p.reviveProgress = maxv(0, p.reviveProgress - 2);
        if (p.reviveProgress >= t.reviveTicks) {
            p.state = PState::Standing;
            p.health = t.reviveHealth;
            p.safeTicks = t.reviveSafeTicks;
            p.reviveProgress = 0;
            emit({Ev::Revive, u8(s), 0, 0, p.x, p.y});
        } else if (--p.bleed <= 0) {
            p.state = PState::BledOut;
            p.bleed = 0;
        }
        return;
    }
    if (p.state == PState::BledOut) {
        // back by pod at the next breather while anyone stands
        if (phase_ == Phase::Breather) {
            p.state = PState::Standing;
            p.health = t.podReturnHealth;
            p.shield = p.maxShield;
            p.x = a_->podX;
            p.y = a_->podY - kOne * 2;
            p.safeTicks = t.reviveSafeTicks;
            emit({Ev::Revive, u8(s), 1, 0, p.x, p.y});
        }
        return;
    }
    if (p.state != PState::Standing) return;
    if (phase_ == Phase::Done || phase_ == Phase::Failed) {
        p.vx = p.vy = 0;
        return;
    }

    // the move (GAME_DESIGN 2): the stick's travel times the run speed, reached in accelSeconds, stopped in stopSeconds
    const SuitDef& suit = c_->suits[p.suit];
    const WeaponState& held = p.slots[p.active];
    const i32 wMove = held.def >= 0 ? c_->weapons[held.def].moveQ8 : 256;
    i32 speed = i32(i64(t.runSpeed) * suit.speedQ8 * wMove >> 16);
    if (p.otTicks > 0 && c_->heroes[p.hero].overtime == OvertimeKind::DeadAir) speed = speed * 333 / 256;
    // frost (frostPlayer): slower a stack, still while frozen; the stacks melt together; fire thaws at once (standing in
    // flame, or firing a burning gun: "FIRE THAWS YOU", contract 3.1's hint)
    if (p.frost > 0 || p.frozen > 0) {
        bool fire = held.def >= 0 && held.firing && c_->weapons[held.def].status == Status::Burn;
        for (int zi = 0; zi < kMaxZones && !fire; ++zi)
            fire = z_[zi].kind == ZoneKind::Fire && z_[zi].ticks > 0 && within(z_[zi].x, z_[zi].y, p.x, p.y, z_[zi].radius + t.heroRadius);
        if (fire) {
            p.frost = p.frozen = 0;
            emit({Ev::Frost, u8(s), 2, 0, p.x, p.y});
        } else {
            if (p.frozen > 0) --p.frozen;
            if (p.frost > 0 && --p.frostTicks <= 0) p.frost = 0;
        }
        speed = p.frozen > 0 ? 0 : i32(i64(speed) * maxv(0, 256 - p.frost * t.frostSlowQ8) / 256);
    }
    if (p.held > 0) {  // world 8: a Creeper's vine holds the hero where they stand (a dash breaks it), its damage a second
        --p.held;
        speed = 0, p.vx = p.vy = 0;
        if (tick_ % 6 == 0) hurtPlayer(s, p.heldDps / 10, p.x, p.y);
        const Enemy* by = p.heldBy >= 0 && p.heldBy < kMaxEnemies ? &e_[p.heldBy] : nullptr;
        if (p.gripped && by && by->state != EState::Dead) {
            // world 10: in an HR Mech's claw, carried in front of it; at the hold's end thrown down its facing
            const i32 reach = by->radius + t.heroRadius;
            p.x = by->x + dirX(by->yaw, reach), p.y = by->y + dirY(by->yaw, reach);
            pushOut(p.x, p.y, t.heroRadius);
            if (p.held == 0 && p.state == PState::Standing) {
                p.x += dirX(by->yaw, p.throwDist), p.y += dirY(by->yaw, p.throwDist);
                pushOut(p.x, p.y, t.heroRadius);
                emit({Ev::Attack, 255, u8(Atk::Grab), u8(by->kind), by->x, by->y, p.x, p.y, 2, by->yaw, u16(p.heldBy)});
                hurtPlayer(s, p.throwDmg, by->x, by->y);
                staggerPlayer(s, kTicksPerSecond / 2);
            }
        }
        if (p.held == 0) p.heldBy = -1, p.gripped = 0;
    }
    if (p.stagger > 0) --p.stagger, speed = 0;  // a Riotbot's baton
    if (p.carrying) {  // SALVAGE: a crate in its arms: slower, no heavy (no dash: below)
        speed = i32(i64(speed) * k_->carryQ8 / 256);
        if (p.active == 1) p.slots[1].firing = false, p.active = 0;
    }
    if (p.corrode > 0) --p.corrode;
    if (p.marked > 0) --p.marked;  // world 10: an Auditor's mark
    // world 10: low gravity (the Atrium; the Boardroom once the tower fails): slow to get going and to stop, a longer dash
    const i32 lowG = lowGravityQ8(p.x, p.y);
    // the ground (hazards.cpp): mud slows, ice and oil take longer to get going and to stop
    const HazardDef* ground = groundHazard(p.x, p.y);
    if (ground && ground->kind == u8(Hz::SlowGround)) speed = i32(i64(speed) * ground->valueQ8 / 256);
    i32 mx = p.in.moveX, my = p.in.moveY;
    const i32 ml = length(mx, my);
    if (ml > 1024) mx = mx * 1024 / ml, my = my * 1024 / ml;
    const i32 wantX = i32(i64(mx) * speed / 1024), wantY = i32(i64(my) * speed / 1024);
    i32 k = ml > 0 ? t.accelTicks : t.stopTicks;
    if (ground && ground->kind == u8(Hz::Slick) && ground->valueQ8 > 0) k = k * 256 / ground->valueQ8;
    if (lowG > 0) k = k * 256 / lowG;
    for (int zi = 0; zi < kMaxZones; ++zi)  // an Inker's slick pool
        if (z_[zi].kind == ZoneKind::Pool && z_[zi].width > 0 && within(p.x, p.y, z_[zi].x, z_[zi].y, z_[zi].radius)) {
            k = k * 256 / z_[zi].width;
            break;
        }
    for (int zi = 0; zi < kMaxZones; ++zi) {  // world 3: a lane Permafrost froze, past its red line: a slide (the hero keeps its speed)
        const Zone& z = z_[zi];
        if (z.kind != ZoneKind::Lane || z.total - z.ticks < z.health) continue;
        const i32 dx = p.x - z.x, dy = p.y - z.y;
        const i32 along = i32((i64(dx) * cosA(z.angle) + i64(dy) * sinA(z.angle)) >> 14);
        const i32 side = i32((-i64(dx) * sinA(z.angle) + i64(dy) * cosA(z.angle)) >> 14);
        if (along < 0 || along > z.length || (side < 0 ? -side : side) > z.width / 2) continue;
        k = k * 24;
        break;
    }
    p.vx += (wantX - p.vx) / maxv(1, k);
    p.vy += (wantY - p.vy) / maxv(1, k);
    if (ml > 0 && (wantX == p.vx && wantY == p.vy) == false && length(wantX - p.vx, wantY - p.vy) < 4) p.vx = wantX, p.vy = wantY;
    if (ml == 0 && length(p.vx, p.vy) < 8) p.vx = p.vy = 0;

    // the dash: 7 m in 0.16 s, no damage for 0.22 s, two charges
    if (p.dashCharges < t.dashCharges && ++p.dashRecharge >= t.dashRecharge) {
        ++p.dashCharges;
        p.dashRecharge = 0;
    }
    if (edge(p, kDash) && p.carrying && p.held > 0 && !p.gripped && p.dashCharges > 0)  // SALVAGE: held by a vine, a carrier drops
        p.carrying = 0, dropPickup(PickKind::Salvage, p.x, p.y, 0, -1, CrateKind::None, 255);  // the crate to tear out
    if (edge(p, kDash) && p.dashCharges > 0 && p.dashTicks == 0 && p.frozen == 0 && p.stagger == 0 && !p.gripped && !p.carrying) {
        --p.dashCharges;
        p.held = 0, p.heldBy = -1;  // a dash tears out of a Creeper's vine (not out of a mech's claw)
        const u16 a = ml > 64 ? atan2A(my, mx) : p.aim;
        p.dashTicks = t.dashTicks;
        p.safeTicks = maxv(p.safeTicks, t.dashSafeTicks);
        const i32 dist = lowG > 0 ? t.dashDist * 3 / 2 : t.dashDist;  // low gravity: half again as far
        p.dashVx = dirX(a, dist / maxv(1, t.dashTicks));
        p.dashVy = dirY(a, dist / maxv(1, t.dashTicks));
        emit({Ev::Dash, u8(s), 0, 0, p.x, p.y, 0, 0, 0, a});
        const HeroDef& h = c_->heroes[p.hero];
        if (h.dashFlameTicks > 0) {  // Ember's dash leaves flame
            const int zi = addZone(ZoneKind::Fire);
            if (zi >= 0) {
                Zone& z = z_[zi];
                z.owner = u8(s);
                z.x = p.x, z.y = p.y, z.radius = kOne * 3 / 2, z.ticks = z.total = h.dashFlameTicks, z.dps = t.burnDps * 3;
            }
        }
    }
    if (p.safeTicks > 0) --p.safeTicks;
    i32 vx = p.vx, vy = p.vy;
    if (p.dashTicks > 0) {
        --p.dashTicks;
        vx = p.dashVx, vy = p.dashVy;
        if (c_->heroes[p.hero].dashKnocksSmall)  // Brick: the dash knocks small enemies down
            for (int i = 0; i < kMaxEnemies; ++i) {
                Enemy& e = e_[i];
                if (e.state == EState::Dead || e.state == EState::Arriving || c_->enemies[e.kind].large) continue;
                if (within(e.x, e.y, p.x, p.y, e.radius + t.heroRadius + kOne / 2)) {
                    e.state = EState::Stunned;
                    e.timer = 30;
                    e.shoveX += dirX(atan2A(e.y - p.y, e.x - p.x), kOne / 8);
                    e.shoveY += dirY(atan2A(e.y - p.y, e.x - p.x), kOne / 8);
                }
            }
    }
    p.x += vx;
    p.y += vy;
    pushOut(p.x, p.y, t.heroRadius, p.inLava != 0);
    if (ml > 64) p.body = atan2A(my, mx);

    // the aim: the stick's direction, turned at up to 900 a second
    if (p.in.buttons & kAiming) p.aim = turnToward(p.aim, p.in.aim, t.aimTurn);
    else if (ml > 64 && !(p.in.buttons & kFire)) p.aim = turnToward(p.aim, p.body, t.aimTurn);

    // shield: back at 25 a second after 4 s without a hit
    if (p.shieldWait > 0) --p.shieldWait;
    else if (p.shield < p.maxShield) {
        p.shield = minv(p.maxShield, p.shield + t.shieldRegen);
        if (p.shield == p.maxShield) emit({Ev::ShieldBack, u8(s), 0, 0, p.x, p.y});
    }
    for (i32& pt : p.powerTicks)
        if (pt > 0) --pt;
    if (p.powerTicks[1] == 0) p.bubble = 0;

    // SWAP; the heavy empty goes back by itself
    if (edge(p, kSwap) && !p.carrying) {
        const int other = p.active ^ 1;
        if (p.slots[other].def >= 0 && (other == 0 || p.slots[other].ammo > 0)) {
            p.slots[p.active].firing = false;
            p.active = other;
            emit({Ev::Swap, u8(s), 0, u8(other)});
        }
    }
    if (p.active == 1 && p.slots[1].ammo <= 0) p.active = 0;
    // the gadget, Overtime
    if (p.gadgetCd > 0) --p.gadgetCd;
    if (edge(p, kGadget) && p.carrying) throwCrate(s);  // SALVAGE: GADGET throws the crate instead
    else if (edge(p, kGadget) && p.gadgetCd == 0) throwGadget(s);
    if (edge(p, kOvertime) && p.overtime >= t.otMax && p.otTicks == 0) startOvertime(s);
    if (p.otTicks > 0) tickOvertime(s);
    fire(s, 1);
}

// Frost (world 3's Rimelings; tuning statuses.frost): each stack slows the hero, the stacks melt together stackSeconds
// after the last; a full stack freezes the hero in place for freezeSeconds and clears; fire thaws (tickPlayer).
void World::frostPlayer(int s, i32 stacks) {
    Player& p = p_[s];
    const Tuning& t = c_->t;
    if (p.state != PState::Standing || p.safeTicks > 0 || p.frozen > 0 || stacks <= 0 || t.frostMax <= 0) return;
    p.frost = minv(t.frostMax, p.frost + stacks);
    p.frostTicks = t.frostTicks;
    if (p.frost >= t.frostMax) {
        p.frozen = t.freezeTicks;
        p.frost = 0;
        p.vx = p.vy = 0;
    }
    emit({Ev::Frost, u8(s), u8(p.frozen > 0 ? 1 : 0), 0, p.x, p.y, 0, 0, p.frost});
}

void World::staggerPlayer(int s, i32 ticks) {
    Player& p = p_[s];
    if (p.state != PState::Standing || p.safeTicks > 0 || ticks <= 0) return;
    p.stagger = maxv(p.stagger, ticks);
    p.vx = p.vy = 0;
}

void World::hurtPlayer(int s, i32 dmg, i32 fromX, i32 fromY) {
    Player& p = p_[s];
    if (p.state != PState::Standing || p.safeTicks > 0 || dmg <= 0) return;
    if (p.otTicks > 0 && c_->heroes[p.hero].overtime == OvertimeKind::DeadAir) return;
    if (p.corrode > 0) dmg = i32(i64(dmg) * c_->t.acidQ8 / 256);  // corroded (world 9's acid): every hit bites deeper
    if (p.marked > 0) dmg = i32(i64(dmg) * c_->t.markQ8 / 256);   // marked (world 10's Auditor)
    for (const Enemy& e : e_) {  // a Lantern's aura: heroes near it take more (the strongest one counts)
        const EnemyDef& d = c_->enemies[e.kind];
        if (d.auraRadius > 0 && e.state != EState::Dead && e.state != EState::Arriving && within(e.x, e.y, p.x, p.y, d.auraRadius)) {
            dmg = i32(i64(dmg) * d.auraTimesQ8 / 256);
            break;
        }
    }
    if (p.bubble > 0) {
        const i32 take = minv(p.bubble, dmg);
        p.bubble -= take;
        dmg -= take;
        if (dmg <= 0) return;
    }
    const bool hadShield = p.shield > 0;
    const i32 toShield = minv(p.shield, dmg);
    p.shield -= toShield;
    p.health -= dmg - toShield;
    p.shieldWait = c_->t.shieldDelay;
    p.hurtFlash = 12;
    if (hadShield && p.shield == 0) emit({Ev::ShieldBreak, u8(s), 0, 0, p.x, p.y});
    emit({Ev::HeroHurt, u8(s), u8(p.shield > 0 ? 1 : 0), 0, p.x, p.y, fromX, fromY, dmg});
    if (p.health > 0) return;
    // Patch's Triage: a hero who would die inside the field stands at 1 health instead, once each
    for (int o = 0; o < cfg_.players; ++o) {
        const Player& q = p_[o];
        if (q.otTicks > 0 && c_->heroes[q.hero].overtime == OvertimeKind::Triage && within(q.otX, q.otY, p.x, p.y, c_->heroes[q.hero].otRadius) &&
            !(p.powerTicks[3] & 1)) {
            p.health = kHp;
            p.powerTicks[3] |= 1;
            return;
        }
    }
    p.health = 0;
    p.state = PState::Down;
    p.bleed = c_->t.bleedTicks;
    p.reviveProgress = 0;
    p.vx = p.vy = 0;
    p.held = p.stagger = 0, p.heldBy = -1, p.gripped = 0, p.marked = 0;
    if (p.carrying) p.carrying = 0, dropPickup(PickKind::Salvage, p.x, p.y, 0, -1, CrateKind::None, 255);  // SALVAGE: it drops the crate
    p.slots[0].firing = p.slots[1].firing = false;
    p.otTicks = 0;
    if (p.claims > 0) {
        --p.claims;
        p.claimTimer = c_->t.insuranceTicks;
    }
    emit({Ev::HeroDown, u8(s), 0, 0, p.x, p.y});
}

// ---------------------------------------------------------------------------------------------------------------- pickups

void World::dropPickup(PickKind k, i32 x, i32 y, i32 value, int powerup, CrateKind crate, int seat) {
    for (Pickup& p : pk_) {
        if (p.kind != PickKind::None) continue;
        p.kind = k;
        p.x = x;
        p.y = y;
        p.value = value;
        p.powerup = powerup;
        p.crate = crate;
        p.seat = u8(seat);
        p.ticks = k == PickKind::Scrap ? 30 * kTicksPerSecond : k == PickKind::Salvage ? 0x3FFFFFFF : 45 * kTicksPerSecond;  // (a crate stays)
        ++p.gen;
        pushOut(p.x, p.y, kOne / 2);
        if (k == PickKind::Crate) emit({Ev::Crate, 255, 0, u8(crate), p.x, p.y});
        return;
    }
}

void World::giveScrap(int seat, i32 amount, i32 x, i32 y) {
    // each player's own copy (GAME_DESIGN 8): one pickup a seat
    for (int s = 0; s < cfg_.players; ++s) {
        if (seat >= 0 && s != seat) continue;
        dropPickup(PickKind::Scrap, x + dropRng_.range(-kOne / 2, kOne / 2), y + dropRng_.range(-kOne / 2, kOne / 2), amount, -1,
                   CrateKind::None, s);
    }
}

void World::applyPowerup(int pu, int seat) {
    const PowerupDef& d = c_->powerups[pu];
    emit({Ev::Powerup, u8(seat), 0, u8(pu), p_[seat].x, p_[seat].y});
    for (int s = 0; s < cfg_.players; ++s) {
        Player& p = p_[s];
        if (p.state != PState::Standing) continue;
        i32 ticks = d.ticks;
        if (d.fireRateQ8 != 256) p.powerTicks[0] = maxv(p.powerTicks[0], ticks);
        if (d.absorb > 0) p.powerTicks[1] = maxv(p.powerTicks[1], ticks), p.bubble = d.absorb;
    }
    if (d.nuke) {
        emit({Ev::Nuke, u8(seat), 0, 0, p_[seat].x, p_[seat].y});
        for (int i = 0; i < kMaxEnemies; ++i) {
            Enemy& e = e_[i];
            if (e.state == EState::Dead || e.state == EState::Arriving) continue;
            if (!within(e.x, e.y, p_[seat].x, p_[seat].y, kOne * 16)) continue;  // "on screen": 16 m round the one who took it
            if (e.elite || c_->enemies[e.kind].healthBar) damageEnemy(i, e.maxHealth * d.nukeEliteShareQ8 / 256, seat, Status::None, e.x, e.y, 0, false, true);
            else killEnemy(i, seat, 0, 0, true);
        }
    }
}

void World::tickPickups() {
    const Tuning& t = c_->t;
    for (Pickup& p : pk_) {
        if (p.kind == PickKind::None) continue;
        if (--p.ticks <= 0) {
            p.kind = PickKind::None;
            continue;
        }
        for (int s = 0; s < cfg_.players; ++s) {
            Player& h = p_[s];
            if (h.state != PState::Standing) continue;
            if (p.kind == PickKind::Scrap && p.seat != s) continue;
            // scrap flies to its owner inside the magnet radius
            if (p.kind == PickKind::Scrap && within(h.x, h.y, p.x, p.y, t.magnetRadius)) {
                const u16 a = atan2A(h.y - p.y, h.x - p.x);
                p.x += dirX(a, kOne * 14 / kTicksPerSecond);
                p.y += dirY(a, kOne * 14 / kTicksPerSecond);
            }
            if (!within(h.x, h.y, p.x, p.y, t.pickupRadius)) continue;
            if (p.kind == PickKind::Salvage && (h.carrying || h.gripped)) continue;  // (one crate at a time)
            switch (p.kind) {
                case PickKind::Salvage:  // SALVAGE: into its arms
                    h.carrying = 1;
                    emit({Ev::Pickup, u8(s), 0, u8(PickKind::Salvage), p.x, p.y});
                    break;
                case PickKind::Scrap: {
                    const i32 v = p.value * t.multSteps[mult_];
                    h.scrap += v;
                    emit({Ev::Pickup, u8(s), 0, u8(PickKind::Scrap), p.x, p.y, 0, 0, v});
                    break;
                }
                case PickKind::Health:
                    h.health = minv(h.maxHealth, h.health + t.healthPack);
                    emit({Ev::Pickup, u8(s), 0, u8(PickKind::Health), p.x, p.y});
                    break;
                case PickKind::Ammo:
                    if (h.slots[1].def >= 0) {
                        const i32 full = c_->weapons[h.slots[1].def].ammo;
                        h.slots[1].ammo = minv(full, h.slots[1].ammo + maxv(1, full * t.heavyAmmoQ8 / 256));
                    }
                    emit({Ev::Pickup, u8(s), 0, u8(PickKind::Ammo), p.x, p.y});
                    break;
                case PickKind::Powerup:
                    applyPowerup(p.powerup, s);
                    break;
                case PickKind::Crate: {
                    // the squad's: opened by one, a pack or a magazine for each hero
                    emit({Ev::Pickup, u8(s), 0, u8(PickKind::Crate), p.x, p.y, 0, 0, i32(p.crate)});
                    const i32 cx = p.x, cy = p.y;
                    const CrateKind ck = p.crate;
                    p.kind = PickKind::None;
                    if (ck == CrateKind::Scrap) {
                        giveScrap(-1, 20 + 4 * k_->index, cx, cy);
                    } else if (ck == CrateKind::Powerup && c_->powerupCount > 0) {
                        dropPickup(PickKind::Powerup, cx, cy, 0, dropRng_.range(0, c_->powerupCount - 1), CrateKind::None, 255);
                    } else {
                        for (int o = 0; o < cfg_.players; ++o)
                            dropPickup(ck == CrateKind::HeavyAmmo ? PickKind::Ammo : PickKind::Health, cx + (o - 1) * kOne / 2,
                                       cy + kOne / 2, 0, -1, CrateKind::None, 255);
                    }
                    break;
                }
                default: break;
            }
            p.kind = PickKind::None;
            break;
        }
    }
}

// ---------------------------------------------------------------------------------------------------------------- the Sweep

void World::lightQuadrant(i32 x, i32 y, int seat) {
    const i32 dx = x - ax_, dy = y - ay_;
    int q;
    if ((dy < 0 ? -dy : dy) >= (dx < 0 ? -dx : dx)) q = dy >= 0 ? 0 : 2;
    else q = dx >= 0 ? 1 : 3;
    const bool was = quad_[q] > 0;
    quad_[q] = c_->t.sweepWindow;
    quadSeat_[q] = seat;
    if (!was) emit({Ev::Lit, u8(seat < 0 ? 255 : seat), 0, u8(q), x, y});
    if (quad_[0] > 0 && quad_[1] > 0 && quad_[2] > 0 && quad_[3] > 0) doSweep();
}

void World::doSweep() {
    const Tuning& t = c_->t;
    // Squared: lit by as many different seats as there are players (two or more)
    u8 seats = 0;
    for (int q = 0; q < 4; ++q)
        if (quadSeat_[q] >= 0) seats |= u8(1 << quadSeat_[q]);
    int distinct = 0;
    for (int s = 0; s < 4; ++s) distinct += (seats >> s) & 1;
    const bool squared = cfg_.players >= 2 && distinct >= cfg_.players;
    ++sweeps_;
    for (int q = 0; q < 4; ++q) quad_[q] = 0, quadSeat_[q] = -1;
    mult_ = minv(6, mult_ + (squared ? 2 : 1));
    multDecay_ = 0;
    emit({Ev::Sweep, 255, u8(squared ? 1 : 0), u8(mult_), ax_, ay_});
    const i32 r = squared ? t.sqShockR : t.swShockR, dmg = squared ? t.sqShockDmg : t.swShockDmg;
    for (int s = 0; s < cfg_.players; ++s) {
        Player& p = p_[s];
        if (p.state != PState::Standing) continue;
        blast(p.x, p.y, r, i32(i64(dmg) * damageScaleQ8() / 256), 0, t.swKnock, s, false, 0);
        p.overtime = minv(t.otMax, p.overtime + (squared ? t.sqOvertime : t.swOvertime));
        p.dashCharges = t.dashCharges;
        p.shield = squared ? p.maxShield : minv(p.maxShield, p.shield + t.swShieldGain);
    }
    // world 10: every Sweep strikes the Board's pods for a share of their health, lit or not ("the Sweep kills the Board")
    for (int i = 0; i < kMaxEnemies; ++i) {
        Enemy& e = e_[i];
        if (e.state == EState::Dead || e.state == EState::Arriving || c_->enemies[e.kind].sweepShareQ8 <= 0) continue;
        emit({Ev::Bolt, 255, 0, 0, ax_, ay_, e.x, e.y});
        e.guarded = 0;
        damageEnemy(i, maxv(1, i32(i64(e.maxHealth) * c_->enemies[e.kind].sweepShareQ8 / 256)), -1, Status::None, e.x, e.y, 0, false, true);
    }
}

void World::tickSweep() {
    for (int q = 0; q < 4; ++q)
        if (quad_[q] > 0 && --quad_[q] == 0) quadSeat_[q] = -1;
    // the multiplier loses a step a 15 s without a Sweep, all of it when the squad is down
    if (mult_ > 0 && ++multDecay_ >= c_->t.multDecay) {
        --mult_;
        multDecay_ = 0;
    }
}

// ---------------------------------------------------------------------------------------------------------------- the contract

void World::tickContract() {
    tickDirector();
    if (phase_ == Phase::Breather && --breather_ <= 0) phase_ = Phase::Fight;
    tickMission();
    if (phase_ == Phase::Done) return;
    // SWEEP: the last enemy of the last wave dies (NEST's nests do not hold the waves back: they stand till the end)
    // (and RUSH's horde behind does not stop: its next wave comes whoever is still about)
    const int standing = k_->type == Mission::Nest ? alive_ - maxv(0, marksSpawned_ - marksKilled_) : (k_->type == Mission::Rush ? 0 : alive_);
    if (waveDone_ && standing <= 0 && pendCount_ == 0) {
        const WaveDef& w = k_->waves[wave_];
        if (w.crate != CrateKind::None) dropPickup(PickKind::Crate, ax_ + kOne * 3, ay_ + kOne * 2, 0, -1, w.crate, 255);
        if (wave_ + 1 >= k_->waveCount && !cfg_.endless && k_->type == Mission::Sweep) {
            phase_ = Phase::Done;
            emit({Ev::End, 255, 1, 0});
            return;
        }
        wave_ = (wave_ + 1) % k_->waveCount;
        beat_ = 0;
        waveDone_ = false;
        phase_ = Phase::Breather;
        breather_ = c_->t.breatherTicks;
        emit({Ev::Wave, 255, 0, u8(wave_)});
        startBeat();
    }
}

i32 World::bossHealthShare() const {
    i32 best = -1, bestMax = 0;
    for (const Enemy& e : e_) {
        if (e.state == EState::Dead || e.state == EState::Arriving) continue;
        if (!(e.elite || c_->enemies[e.kind].healthBar)) continue;
        if (e.maxHealth > bestMax) bestMax = e.maxHealth, best = i32(i64(e.health) * 256 / maxv(1, e.maxHealth));
    }
    return best;
}

int World::bossKind() const {
    int best = -1;
    i32 bestMax = 0;
    for (const Enemy& e : e_) {
        if (e.state == EState::Dead || e.state == EState::Arriving) continue;
        if (!(e.elite || c_->enemies[e.kind].healthBar)) continue;
        if (e.maxHealth > bestMax) bestMax = e.maxHealth, best = e.kind;
    }
    return best;
}

u64 World::hash() const {
    u64 h = 1469598103934665603ULL;
    auto mix = [&](i64 v) {
        h ^= u64(v);
        h *= 1099511628211ULL;
    };
    mix(tick_);
    mix(alive_);
    mix(sweeps_);
    mix(mult_);
    for (int s = 0; s < cfg_.players; ++s) {
        const Player& p = p_[s];
        mix(p.x), mix(p.y), mix(p.health), mix(p.shield), mix(p.aim), mix(p.scrap), mix(p.overtime), mix(i32(p.state));
    }
    for (const Enemy& e : e_)
        if (e.state != EState::Dead) mix(e.x), mix(e.y), mix(e.health), mix(i32(e.state));
    for (const Projectile& p : pr_)
        if (p.alive) mix(p.x), mix(p.y);
    mix(hzMask_);
    for (int i = 0; i < a_->hazardCount; ++i) mix(hz_[i].t), mix(hz_[i].steps);
    return h;
}

}  // namespace sq::sim
