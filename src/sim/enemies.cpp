// The horde (TECH_SPEC 3.3; GAME_DESIGN 6; CONTENT 2, 3): flow fields, the enemy verbs, deaths and the director.
#include "sim/world.h"

namespace sq::sim {

namespace {
// an enemy's attack k: its row's two, or (k 2) a boss's own (world 3: Permafrost's slide down its lane)
const AttackDef& attackOf(const EnemyDef& d, int k) { return k >= 0 && k < 2 ? d.attacks[k] : d.laneCharge; }
int quadrantOf(i32 dx, i32 dy) {
    if ((dy < 0 ? -dy : dy) >= (dx < 0 ? -dx : dx)) return dy >= 0 ? 0 : 2;
    return dx >= 0 ? 1 : 3;
}
// 1.028^(d-1) and the like as x256, by repeated multiplication of a x65536 factor
i32 growthQ8(i32 factorQ16, int steps) {
    i64 v = 65536;
    for (int k = 0; k < steps; ++k) v = v * factorQ16 >> 16;
    return i32(v >> 8);
}
}  // namespace

i32 World::healthScaleQ8() const {
    const i32 rankQ8 = cfg_.rank == 1 ? 346 : (cfg_.rank == 2 ? 461 : 256);  // Hazard +35%, Hellpay +80%
    return i32(i64(growthQ8(c_->t.healthGrowthQ16, k_->scaleIndex - 1)) * rankQ8 / 256);
}
i32 World::damageScaleQ8() const { return growthQ8(c_->t.damageGrowthQ16, k_->scaleIndex - 1); }
i32 World::seatScaleQ8() const { return c_->t.threatScaleQ8[clampv(cfg_.players, 1, 4) - 1]; }

// ---------------------------------------------------------------------------------------------------------------- flow fields

void World::buildFlow(int field) {
    // breadth-first from the seat's cell over the 0.5 m grid; 0xFFFF where nothing reaches (TECH_SPEC 3.3)
    u16* f = flow_[field];
    for (int i = 0; i < kFlowW * kFlowH; ++i) f[i] = 0xFFFF;
    const Player& p = p_[field < cfg_.players ? field : 0];
    i32 tx = p.x, ty = p.y;
    if (field >= cfg_.players || p.state == PState::Out) tx = ax_, ty = ay_;
    if (field == kMaxPlayers && hasBeacon()) tx = beaconX_, ty = beaconY_;
    const int cx = clampv(int((tx - flowX0_) / kCell), 0, kFlowW - 1), cy = clampv(int((ty - flowY0_) / kCell), 0, kFlowH - 1);
    int head = 0, tail = 0;
    f[cy * kFlowW + cx] = 0;
    queue_[tail++] = u16(cy * kFlowW + cx);
    while (head < tail) {
        const int c = queue_[head++];
        const int x = c % kFlowW, y = c / kFlowW;
        const u16 d = u16(f[c] + 1);
        const int nb[4] = {x > 0 ? c - 1 : -1, x < kFlowW - 1 ? c + 1 : -1, y > 0 ? c - kFlowW : -1, y < kFlowH - 1 ? c + kFlowW : -1};
        for (int k = 0; k < 4; ++k) {
            const int n = nb[k];
            if (n < 0 || solid_[n] || f[n] != 0xFFFF) continue;
            f[n] = d;
            queue_[tail++] = u16(n);
        }
    }
}

u16 World::flowDir(int field, i32 x, i32 y, bool& ok) const {
    const u16* f = flow_[field];
    const int cx = clampv(int((x - flowX0_) / kCell), 0, kFlowW - 1), cy = clampv(int((y - flowY0_) / kCell), 0, kFlowH - 1);
    int best = f[cy * kFlowW + cx], bx = 0, by = 0;
    for (int dy = -1; dy <= 1; ++dy)
        for (int dx = -1; dx <= 1; ++dx) {
            const int nx = cx + dx, ny = cy + dy;
            if ((!dx && !dy) || nx < 0 || ny < 0 || nx >= kFlowW || ny >= kFlowH) continue;
            if (dx && dy && (solid_[cy * kFlowW + nx] || solid_[ny * kFlowW + cx])) continue;  // no corner cutting
            const int v = f[ny * kFlowW + nx];
            if (v < best) best = v, bx = dx, by = dy;
        }
    ok = bx || by;
    return atan2A(by, bx);
}

int World::nearestPlayer(i32 x, i32 y, i32* d2out) const {
    int best = -1;
    i64 bd = 0x7FFFFFFFFFFFLL;
    for (int s = 0; s < cfg_.players; ++s) {
        const Player& p = p_[s];
        if (p.state != PState::Standing) continue;
        if (p.otTicks > 0 && c_->heroes[p.hero].overtime == OvertimeKind::DeadAir) continue;  // unseen
        const i64 d = dist2(p.x, p.y, x, y);
        if (d < bd) bd = d, best = s;
    }
    if (d2out) *d2out = best >= 0 ? i32(minv<i64>(bd >> 10, 0x7FFFFFFF)) : 0;
    return best;
}

void World::buildGrid() {
    for (i16& h : gridHead_) h = -1;
    alive_ = 0;
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = e_[i];
        if (e.state == EState::Dead) continue;
        ++alive_;
        const int gx = clampv(int((e.x - flowX0_) / (kOne * 2)), 0, kGridW - 1), gy = clampv(int((e.y - flowY0_) / (kOne * 2)), 0, kGridH - 1);
        gridNext_[i] = gridHead_[gy * kGridW + gx];
        gridHead_[gy * kGridW + gx] = i16(i);
    }
}

void World::separate() {
    // soft separation: overlapping enemies push apart a quarter of the overlap a tick; heroes push them out
    for (int i = 0; i < kMaxEnemies; ++i) {
        Enemy& e = e_[i];
        if (e.state == EState::Dead || e.state == EState::Arriving || e.z > 0) continue;
        const int gx = clampv(int((e.x - flowX0_) / (kOne * 2)), 0, kGridW - 1), gy = clampv(int((e.y - flowY0_) / (kOne * 2)), 0, kGridH - 1);
        for (int yy = maxv(0, gy - 1); yy <= minv(kGridH - 1, gy + 1); ++yy)
            for (int xx = maxv(0, gx - 1); xx <= minv(kGridW - 1, gx + 1); ++xx)
                for (int j = gridHead_[yy * kGridW + xx]; j >= 0; j = gridNext_[j]) {
                    if (j <= i) continue;
                    Enemy& o = e_[j];
                    if (o.state == EState::Dead || o.state == EState::Arriving || o.z > 0) continue;
                    const i32 r = e.radius + o.radius;
                    const i32 dx = o.x - e.x, dy = o.y - e.y;
                    if (dx > r || dx < -r || dy > r || dy < -r) continue;
                    const i64 d2 = sq64(dx) + sq64(dy);
                    if (d2 >= sq64(r)) continue;
                    const i32 d = maxv(1, i32(isqrt64(u64(d2))));
                    const i32 push = (r - d) / 4;
                    const bool eBig = c_->enemies[e.kind].large, oBig = c_->enemies[o.kind].large;
                    const i32 px = d > 1 ? i32(i64(dx) * push / d) : push, py = d > 1 ? i32(i64(dy) * push / d) : 0;
                    if (!eBig) e.x -= oBig ? px * 2 : px, e.y -= oBig ? py * 2 : py;
                    if (!oBig) o.x += eBig ? px * 2 : px, o.y += eBig ? py * 2 : py;
                }
        const bool stands = c_->enemies[e.kind].large && c_->enemies[e.kind].speed == 0;  // a rooted boss part (world 10's pods)
        for (int s = 0; s < cfg_.players; ++s) {
            Player& p = p_[s];
            if (p.state != PState::Standing && p.state != PState::Down) continue;
            const i32 r = e.radius + c_->t.heroRadius;
            const i64 d2 = dist2(e.x, e.y, p.x, p.y);
            if (d2 >= sq64(r) || p.dashTicks > 0) continue;
            const i32 d = maxv(1, i32(isqrt64(u64(d2))));
            if (stands) {  // it does not give way: the hero does
                p.x = e.x + i32(i64(p.x - e.x) * r / d);
                p.y = e.y + i32(i64(p.y - e.y) * r / d);
                continue;
            }
            e.x = p.x + i32(i64(e.x - p.x) * r / d);
            e.y = p.y + i32(i64(e.y - p.y) * r / d);
        }
    }
}

// ---------------------------------------------------------------------------------------------------------------- enemies

int World::spawnEnemy(int kind, i32 x, i32 y, u16 affixes, bool elite, u8 arrival) {
    for (int i = 0; i < kMaxEnemies; ++i) {
        Enemy& e = e_[i];
        if (e.state != EState::Dead) continue;
        const EnemyDef& d = c_->enemies[kind];
        const u16 g = e.gen;
        e = Enemy{};
        e.gen = u16(g + 1);
        e.kind = kind;
        e.rng.seed(u64(tick_) * 977 + u64(i) * 131 + cfg_.seed, 100 + u64(i));
        e.state = EState::Arriving;
        e.timer = arrival == 0 ? 24 : 12;
        e.arrival = arrival;
        e.x = e.px = x;
        e.y = e.py = y;
        e.affixes = affixes;
        e.elite = elite;
        e.scaleQ8 = d.scaleLoQ8 + (d.scaleHiQ8 > d.scaleLoQ8 ? e.rng.range(0, d.scaleHiQ8 - d.scaleLoQ8) : 0);
        if (affixes & kGiant) e.scaleQ8 = e.scaleQ8 * c_->t.giantScaleQ8 / 256;
        i32 hp = i32(i64(d.health) * healthScaleQ8() / 256);
        if (d.healthBar || elite) hp = i32(i64(hp) * c_->t.bossHealthQ8[clampv(cfg_.players, 1, 4) - 1] / 256);
        if (elite) hp = i32(i64(hp) * c_->t.eliteHealthQ8 / 256);
        if (affixes & kGiant) hp *= 2;
        e.health = e.maxHealth = maxv(kHp, hp);
        e.speed = d.speed;
        if (affixes & kSwift) e.speed = e.speed * c_->t.swiftQ8 / 256;
        e.radius = i32(i64(d.radius) * e.scaleQ8 / 256);
        e.hitRadius = i32(i64(maxv(d.hitRadius, d.radius)) * e.scaleQ8 / 256);
        e.damageQ8 = damageScaleQ8();
        e.bubble = (affixes & kShielded) ? e.maxHealth * c_->t.shieldedQ8 / 256 : 0;
        e.shieldHp = d.shieldHealth;  // a Riotbot's riot shield
        e.dome = d.domeHealth > 0 ? maxv(kHp, i32(i64(d.domeHealth) * healthScaleQ8() / 256)) : 0;  // Legal's dome
        if (d.doorShareQ8 > 0)  // Permafrost's four doors, each a share of its health
            for (i32& dh : e.doorHp) dh = maxv(kHp, i32(i64(e.maxHealth) * d.doorShareQ8 / 256));
        e.laneIn = d.laneEvery;
        e.hurtTick = tick_;
        e.blinkCd = c_->t.phaseTicks;
        e.addsNextQ8 = d.addsKind >= 0 ? d.addsFromQ8 : 0;
        e.lastTenth = 10;
        e.target = nearestPlayer(x, y);
        if (e.target < 0) e.target = 0;
        e.yaw = atan2A(p_[e.target].y - y, p_[e.target].x - x);
        e.cooldown[0] = e.rng.range(0, 30);
        e.cooldown[1] = e.rng.range(30, 90);
        e.moveCd = e.rng.range(30, 120);
        emit({Ev::Arrive, 255, u8(elite ? 1 : 0), u8(kind), x, y, 0, 0, affixes, e.yaw, u16(i)});
        return i;
    }
    return -1;
}

void World::killEnemy(int i, int seat, i32 pushX, i32 pushY, bool lights) {
    Enemy& e = e_[i];
    if (e.state == EState::Dead) return;
    const EnemyDef& d = c_->enemies[e.kind];
    const bool swelled = e.state == EState::Swelling || e.swelled;
    const i32 x = e.x, y = e.y;
    e.state = EState::Dead;
    --alive_;
    emit({Ev::Kill, u8(seat < 0 ? 255 : seat), u8((e.elite ? 1 : 0) | (swelled ? 2 : 0)), u8(e.kind), x, y, pushX, pushY, e.scaleQ8,
          e.yaw, u16(i)});
    if (lights) lightQuadrant(x, y, seat);
    // world 4: the body stays to be raised (unless it burnt, or was raised once already: PLACEHOLDER, a body rises once);
    // the linked come back; a Lantern's flash; a spore cloud
    if (!e.raised) {
        corpse_[corpseNext_] = {e.kind, x, y, u8(e.burnTicks > 0 ? 1 : 0)};
        corpseNext_ = (corpseNext_ + 1) & 31;
    }
    if (d.linkTicks > 0 && regrowCount_ < 16) regrow_[regrowCount_++] = {e.kind, x, y, i32(tick_) + d.linkTicks};
    if (d.tetherKind >= 0) {  // onPartnerDeath (the Arc Eel): its nearest partner is Frenzied and bites, if its row has the bite
        const EnemyDef& pd = c_->enemies[d.tetherKind];
        bool bites = false;
        for (int k = 0; k < pd.attackCount; ++k) bites |= pd.attacks[k].gate == 2;
        int best = -1;
        i64 bestD = sq64(d.tetherRange) + 1;
        for (int j = 0; bites && j < kMaxEnemies; ++j) {
            const Enemy& o = e_[j];
            if (j == i || o.kind != d.tetherKind || o.state == EState::Dead || o.widowed) continue;
            const i64 d2 = dist2(o.x, o.y, x, y);
            if (d2 < bestD) bestD = d2, best = j;
        }
        if (best >= 0) {
            e_[best].widowed = 1;
            e_[best].affixes |= kFrenzied;
            emit({Ev::Attack, 255, u8(Atk::Bite), u8(e_[best].kind), e_[best].x, e_[best].y, 0, 0, 0, e_[best].yaw, u16(best)});
        }
    }
    if (d.flashRadius > 0)
        for (Enemy& o : e_)
            if (o.state != EState::Dead && o.state != EState::Arriving && c_->enemies[o.kind].move == Move::ShunLight &&
                within(o.x, o.y, x, y, d.flashRadius))
                o.state = EState::Stunned, o.timer = d.flashStun;
    if (d.cloudRadius > 0) {
        const int zi = addZone(ZoneKind::Cloud);
        if (zi >= 0) {
            Zone& z = z_[zi];
            z.owner = 255;
            z.x = x, z.y = y, z.radius = d.cloudRadius, z.width = i32(i64(d.cloudViewQ8) * kOne / 256);
            z.ticks = z.total = maxv(1, d.cloudTicks);
        }
    }
    if (e.mark == 1) ++marksKilled_;
    if (e.affixes & kSplitting)  // dies into three ordinary ones
        for (int k = 0; k < 3; ++k) {
            const u16 a = u16(k * 21845 + i32(e.yaw));
            const int j = spawnEnemy(e.kind, x + dirX(a, kOne), y + dirY(a, kOne), 0, false, 1);
            if (j >= 0) e_[j].timer = 1;
        }
    // `split` (the Slagger, the Shift Boss): into splitInto pieces of the next generation's health, scale, speed and
    // damage, splitGens times; Volatile passes down; never past splitCap alive; none from a piece that dies in lava or a
    // lit stack (noSplitIn); a boss's pieces are the boss (PLACEHOLDER: at once, not after the clip's 0.4 s)
    if (d.splitInto > 0 && e.splitGen < d.splitGens && !(d.noSplitIn && inFire(x, y))) {
        int pieces = 0;
        if (d.splitCap > 0)
            for (const Enemy& o : e_) pieces += o.state != EState::Dead && o.kind == e.kind;
        const int g = e.splitGen;
        for (int k = 0; k < d.splitInto && (d.splitCap == 0 || pieces < d.splitCap); ++k, ++pieces) {
            const u16 a = u16(k * 65536 / d.splitInto + i32(e.yaw));
            const int j = spawnEnemy(e.kind, x + dirX(a, kOne), y + dirY(a, kOne), u16(e.affixes & kVolatile), false, 1);
            if (j < 0) break;
            Enemy& c = e_[j];
            c.splitGen = u8(g + 1);
            c.maxHealth = c.health = maxv(1, i32(i64(c.maxHealth) * d.splitHealth[g] / maxv(1, d.health)));
            c.scaleQ8 = c.scaleQ8 * d.splitScaleQ8[g] / 256;
            c.speed = d.splitSpeed[g];
            c.damageQ8 = c.damageQ8 * d.splitDamageQ8[g] / 256;
            c.mark = e.mark == 2 ? 2 : 0;
            c.timer = 1;
        }
    }
    if (e.mark == 2 && d.thenKind >= 0) {  // world 10: the Board is down; its second stage comes up where it stood
        const int j = spawnEnemy(d.thenKind, x, y, 0, true, 0);
        if (j >= 0) {
            e_[j].mark = 2;
            bossIdx_ = j;
            emit({Ev::Mark, 255, 1, u8(d.thenKind), x, y, 0, 0, 0, 0, u16(j)});
        }
    }
    if (e.mark == 2) {  // the boss is down when no piece of it is left
        bool left = false;
        for (const Enemy& o : e_) left |= o.state != EState::Dead && o.mark == 2;
        bossDead_ = !left;
    }
    if (seat >= 0 && seat < cfg_.players) {
        Player& p = p_[seat];
        ++p.kills;
        p.overtime = minv(c_->t.otMax, p.overtime + (e.elite ? c_->t.otPerElite : c_->t.otPerKill));
        if (e.elite) ++p.eliteKills;
        if (e.elite && p.overtime >= c_->t.otMax) emit({Ev::Overtime, u8(seat), 1});
        // Volt: every eighth kill arcs to two more
        const HeroDef& h = c_->heroes[p.hero];
        if (h.voltEvery > 0 && ++p.sinceVolt >= h.voltEvery) {
            p.sinceVolt = 0;
            int arcs = 0;
            for (int j = 0; j < kMaxEnemies && arcs < h.voltArcTargets; ++j) {
                const Enemy& o = e_[j];
                if (o.state == EState::Dead || o.state == EState::Arriving || !within(o.x, o.y, x, y, h.voltArcRange)) continue;
                emit({Ev::Bolt, u8(seat), 0, 0, x, y, o.x, o.y});
                damageEnemy(j, h.voltArcDamage, seat, Status::Shock, x, y, 0, false, true);
                ++arcs;
            }
        }
    }
    // a Shardling's shatter: everything within, next tick (tickEnemies)
    if (d.shatterRadius > 0 && shatterCount_ < 32) shatter_[shatterCount_++] = {x, y, d.shatterRadius, d.shatterDamage, seat};
    // world 8: its vine lets go; an Alpha Hound's pack stops dead
    for (int s = 0; s < cfg_.players; ++s)
        if (p_[s].heldBy == i) p_[s].held = 0, p_[s].heldBy = -1, p_[s].gripped = 0;
    if (d.hesitateOf >= 0)
        for (Enemy& o : e_)
            if (o.state != EState::Dead && o.state != EState::Arriving && o.kind == d.hesitateOf && within(o.x, o.y, x, y, d.hesitateRadius))
                o.state = EState::Stunned, o.timer = maxv(o.timer, d.hesitateTicks);
    // world 9: a Reaver bursts into acid where it dies
    if (d.deathPoolRadius > 0) {
        const int zi = addZone(ZoneKind::Pool);
        if (zi >= 0) {
            Zone& z = z_[zi];
            z.owner = 255, z.source = -1;
            z.x = x, z.y = y, z.radius = d.deathPoolRadius, z.ticks = z.total = maxv(1, d.deathPoolTicks);
            z.dps = i32(i64(d.deathPoolDps) * e.damageQ8 / 256);
            z.length = 2;
        }
    }
    if ((e.affixes & kClone) || e.noReward) return;  // a Mirage's copy leaves nothing; nor does an egg that hatched
    // scrap: each player's own copy; an elite's is x10
    i32 scrap = d.scrap * (e.elite ? c_->t.eliteScrap : 1);
    if (scrap > 0) giveScrap(-1, scrap, x, y);
    // drops: health one time in 40, heavy ammunition one in 30, an elite's power-up one in 3
    const u32 r = dropRng_.next() % 1200;
    if (r < 30) dropPickup(PickKind::Health, x, y, 0, -1, CrateKind::None, 255);
    else if (r < 70) dropPickup(PickKind::Ammo, x, y, 0, -1, CrateKind::None, 255);
    if (e.elite && c_->powerupCount > 0 && dropRng_.chance(1, 3))
        dropPickup(PickKind::Powerup, x, y, 0, dropRng_.range(0, c_->powerupCount - 1), CrateKind::None, 255);
    // a death that bursts: the Burster's pop (unless it swelled), the Volatile affix
    if (d.deathBlastRadius > 0 && !swelled) {
        emit({Ev::Explosion, u8(seat < 0 ? 255 : seat), 3, u8(e.kind), x, y, 0, 0, d.deathBlastRadius});
        blast(x, y, d.deathBlastRadius, d.deathBlastEnemies, 128, kOne, seat, d.deathBlastHeroes > 0, d.deathBlastHeroes);
    }
    if (e.affixes & kVolatile) {
        const int zi = addZone(ZoneKind::Strike);
        if (zi >= 0) {
            Zone& z = z_[zi];
            z.owner = 255;
            z.x = x, z.y = y, z.radius = c_->t.volatileRadius, z.damage = 0, z.tele = Telegraph::Disc;
            z.ticks = z.total = c_->t.volatileTicks;
            z.dps = i32(i64(c_->t.volatileDamage) * e.damageQ8 / 256);  // the heroes' damage (Strike zones hurt enemies; this one is the fauna's)
            z.source = -2;
        }
    }
}

void World::tickTether(int i) {
    // the Rootling's tether: a burning line to the nearest other of its partner kind within reach; each pair once (the
    // lower index holds it); a hero across the line burns
    const Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    if (e.state == EState::Arriving || e.state == EState::Stunned || tick_ % 6 != 0) return;
    int best = -1;
    i64 bestD = sq64(d.tetherRange) + 1;
    for (int j = 0; j < kMaxEnemies; ++j) {
        const Enemy& o = e_[j];
        if (j == i || o.kind != d.tetherKind || o.state == EState::Dead || o.state == EState::Arriving) continue;
        const i64 d2 = dist2(o.x, o.y, e.x, e.y);
        if (d2 < bestD) bestD = d2, best = j;
    }
    if (best < i) return;  // none, or the partner holds this line
    const Enemy& o = e_[best];
    const i32 lx = o.x - e.x, ly = o.y - e.y;
    const i64 len2 = maxv<i64>(1, sq64(lx) + sq64(ly));
    for (int s = 0; s < cfg_.players; ++s) {
        const Player& p = p_[s];
        if (p.state != PState::Standing || p.dashTicks > 0) continue;  // a dash crosses the line unhurt
        const i64 t = clampv<i64>((i64(p.x - e.x) * lx + i64(p.y - e.y) * ly) * 1024 / len2, 0, 1024);
        const i32 cx = e.x + i32(lx * t / 1024), cy = e.y + i32(ly * t / 1024);
        if (within(p.x, p.y, cx, cy, c_->t.heroRadius + kOne / 4)) hurtPlayer(s, d.tetherDps / 10, cx, cy);
    }
}

void World::tickEnemies() {
    buildGrid();
    // last tick's shatters (a Shardling's death, broken shard cover): everything within, heroes and enemies alike; one
    // that kills another queues the next for the tick after, so a chain ripples through a pack
    if (shatterCount_ > 0) {
        Shatter now[32];
        const int n = shatterCount_;
        for (int k = 0; k < n; ++k) now[k] = shatter_[k];
        shatterCount_ = 0;
        for (int k = 0; k < n; ++k) {
            const Shatter& s = now[k];
            emit({Ev::Explosion, u8(s.seat < 0 ? 255 : s.seat), 3, 0, s.x, s.y, 0, 0, s.r});
            blast(s.x, s.y, s.r, s.dmg, 0, kOne / 2, s.seat, true, i32(i64(s.dmg) * damageScaleQ8() / 256));
            for (int h = 0; h < a_->hazardCount; ++h)  // the props round it take it too (a car chain)
                if ((a_->hazards[h].kind == u8(Hz::ExplodingProp) || a_->hazards[h].kind == u8(Hz::BreakableWall)) &&
                    within(a_->hazards[h].x, a_->hazards[h].y, s.x, s.y, s.r + a_->hazards[h].a))
                    hitProp(h, s.dmg, s.seat);
        }
    }
    // arrivals scheduled by the director
    for (int k = 0; k < pendCount_;) {
        Pending& pd = pend_[k];
        if (i32(tick_) < pd.at) {
            ++k;
            continue;
        }
        spawnEnemy(pd.kind, pd.x, pd.y, pd.affixes, pd.elite, pd.arrival);
        pend_[k] = pend_[--pendCount_];
    }
    commanders_ = false;
    for (const Enemy& e : e_) commanders_ |= e.state != EState::Dead && (e.affixes & kCommanding);
    howlerCount_ = 0;  // world 8: the Alpha Hounds (and the Alpha) whose howl speeds their pack
    for (int i = 0; i < kMaxEnemies && howlerCount_ < 8; ++i)  // (and world 10's Middle Managers, whose aura is everyone's: -3)
        if (e_[i].state != EState::Dead && e_[i].state != EState::Arriving && (c_->enemies[e_[i].kind].auraOf >= 0 || c_->enemies[e_[i].kind].auraOf == -3))
            howlers_[howlerCount_++] = i;
    domeCount_ = 0;  // world 10: the Legals whose domes stand
    for (int i = 0; i < kMaxEnemies && domeCount_ < 8; ++i)
        if (e_[i].state != EState::Dead && e_[i].state != EState::Arriving && e_[i].dome > 0) domes_[domeCount_++] = i;
    for (int s = 0; s < cfg_.players; ++s)  // move.target "fired-last" (the Glowmoth)
        if (p_[s].state == PState::Standing && p_[s].slots[p_[s].active].firing) lastFired_ = s;
    // linked regeneration (the Rootling): back where it fell unless no partner within reach lived through the wait
    for (int k = 0; k < regrowCount_;) {
        Regrow& g = regrow_[k];
        if (i32(tick_) < g.at) {
            ++k;
            continue;
        }
        const EnemyDef& d = c_->enemies[g.kind];
        bool partner = false;
        for (const Enemy& o : e_) partner |= o.state != EState::Dead && o.kind == g.kind && within(o.x, o.y, g.x, g.y, d.linkRange);
        if (partner) spawnEnemy(g.kind, g.x, g.y, 0, false, 0);
        regrow_[k] = regrow_[--regrowCount_];
    }
    for (int i = 0; i < kMaxEnemies; ++i) {
        Enemy& e = e_[i];
        if (e.state == EState::Dead) continue;
        // thinking every fourth tick in four groups; beyond 30 m every sixteenth
        i32 d2 = 0;
        nearestPlayer(e.x, e.y, &d2);
        const bool far = i64(d2) * 1024 > sq64(c_->t.farThink);
        const bool think = far ? ((tick_ + u32(i)) & 15) == 0 : ((tick_ + u32(i)) & 3) == 0;
        tickEnemy(i, think);
    }
    buildGrid();
    separate();
    // the fauna's Volatile blasts land on the heroes
    for (Zone& z : z_)
        if (z.kind == ZoneKind::Strike && z.source == -2 && z.ticks == 1) {
            emit({Ev::Explosion, 255, 3, 0, z.x, z.y, 0, 0, z.radius});
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, z.x, z.y, z.radius)) hurtPlayer(s, z.dps, z.x, z.y);
            z.kind = ZoneKind::None;
        }
}

void World::tickEnemy(int i, bool think) {
    Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    if (e.flash > 0) --e.flash;
    if (e.state == EState::Arriving) {
        if (--e.timer <= 0) e.state = EState::Moving;
        return;
    }
    if (d.turnPerDamage > 0) return;  // a mirror pillar stands; only shots turn it (damageEnemy)
    if (e.kind == c_->nestKind && k_->type == Mission::Nest) e.yaw = u16(e.yaw + k_->nestTurn);  // NEST: its glowing side turns
    // world 10: a director's pod is open while the quadrant it stands in is lit, and while its window is open to fire
    if (d.litOpen)
        e.guarded = quad_[quadrantOf(e.x - ax_, e.y - ay_)] == 0 && e.state != EState::Windup && e.state != EState::Attacking;
    if (d.domeHealth > 0 && e.dome <= 0 && e.domeWait > 0 && --e.domeWait == 0) {  // Legal's dome comes back
        e.dome = maxv(kHp, i32(i64(d.domeHealth) * healthScaleQ8() / 256));
        emit({Ev::Attack, 255, u8(Atk::Shield), u8(e.kind), e.x, e.y, 0, 0, d.domeRadius, e.yaw, u16(i)});
    }
    if (d.hatchKind >= 0) {  // an Egg Cluster's clock (a dropped egg's was set where it fell)
        if (e.hatchTotal == 0) e.hatchIn = e.hatchTotal = maxv(1, d.hatchTicks), e.hatchCount = d.hatchCount;
        if (--e.hatchIn <= 0) {
            hatch(i);
            return;
        }
    }
    if (d.growStages > 0) {  // grow (the Barnacle): stages over growTicks, each its scale and share of the full health
        if (e.age == 0) e.growBase = e.maxHealth, e.growScale = e.scaleQ8;
        const int st = minv(d.growStages - 1, int(i64(e.age) * d.growStages / maxv(1, d.growTicks)));
        if (e.age == 0 || st != e.stage) {
            const i32 was = e.age == 0 ? e.growBase : e.maxHealth;
            e.stage = u8(st);
            e.maxHealth = maxv(1, i32(i64(e.growBase) * d.growHealthQ8[st] / 256));
            e.health = e.age == 0 ? minv(e.health, e.maxHealth) : minv(e.maxHealth, e.health + e.maxHealth - was);
            e.scaleQ8 = e.growScale * d.growScaleQ8[st] / 256;
        }
        ++e.age;
    }
    // the Cinder's flame behind it, heroes only; the Reaver's acid (a longer trail, laid less often, never into the zones
    // the telegraphs need)
    if (d.trailTicks > 0 && ((tick_ + u32(i)) % (d.trailAcid ? 30 : 24)) == 0 && e.z == 0 && (!d.trailAcid || freeZones() > 32)) {
        const int zi = addZone(ZoneKind::Pool);
        if (zi >= 0) {
            Zone& z = z_[zi];
            z.owner = 255, z.x = e.x, z.y = e.y, z.radius = maxv(d.trailRadius, kOne / 2), z.ticks = z.total = d.trailTicks;
            z.dps = i32(i64(d.trailDps) * e.damageQ8 / 256);
            z.length = d.trailAcid ? 2 : 1;  // acid, or a flame (the view), not a glob
        }
    }
    if (d.healDps > 0 && e.patient >= 0 && tick_ % 6 == 0) {  // the Fixer: its patient, within reach, mends
        Enemy& o = e_[e.patient];
        if (o.state != EState::Dead && within(o.x, o.y, e.x, e.y, d.healRange + o.radius)) o.health = minv(o.maxHealth, o.health + d.healDps / 10);
    }
    if (e.pushedIn > 0 && --e.pushedIn == 0 && e.state == EState::Moving)  // the Bellows: its pull follows the push
        for (int k = 0; k < d.attackCount; ++k)
            if (d.attacks[k].gate == 4) {
                e.attack = k;
                e.state = EState::Attacking;
                e.timer = maxv(1, d.attacks[k].hold);
                emit({Ev::Attack, 255, u8(Atk::Pull), u8(e.kind), e.x, e.y, 0, 0, d.attacks[k].range, e.yaw, u16(i)});
                return;
            }
    // statuses: burn ticks its damage, shock stuns
    if (e.burnTicks > 0) {
        --e.burnTicks;
        if (e.burnTicks % 6 == 0) {
            damageEnemy(i, maxv(1, e.burnDps / 10), e.burnBy, Status::None, e.x, e.y, 0, false, true);
            if (e.state == EState::Dead) return;
        }
    }
    // shoves decay into motion
    if (e.shoveX || e.shoveY) {
        e.x += e.shoveX;
        e.y += e.shoveY;
        const bool floaty = lowGravityQ8(e.x, e.y) > 0;  // world 10: in low gravity a shove carries it a long way
        e.shoveX = floaty ? e.shoveX * 15 / 16 : e.shoveX * 3 / 4;
        e.shoveY = floaty ? e.shoveY * 15 / 16 : e.shoveY * 3 / 4;
        if (e.shoveX > -8 && e.shoveX < 8) e.shoveX = 0;
        if (e.shoveY > -8 && e.shoveY < 8) e.shoveY = 0;
    }
    if (e.curlWait > 0) --e.curlWait;
    if (e.curl > 0) --e.curl;  // curled (Def::Curl): Stunned meanwhile (still, the `special` clip); shots come back
    if (d.revealDist > 0) {
        // a Stalker: out of sight but within revealDist of a hero, while it burns or is shocked, or just after a hit
        bool seen = e.burnTicks > 0 || e.shockTicks > 0 || tick_ - e.hurtTick <= u32(d.revealTicks);
        for (int s = 0; s < cfg_.players && !seen; ++s) seen = p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, e.x, e.y, d.revealDist);
        e.hidden = !seen;
    }
    // open (a Geode after its rolls; Facet struck by its own beam): when it closes, Facet's pillars all turn anew
    if (e.open > 0 && --e.open == 0 && d.selfShareQ8 > 0) turnPillars(0, true);
    // `clone` (the Mirage): cloneCount copies each cloneEvery that die in one hit and do cloneDamageShare of its damage;
    // they move and fire as it does but without its glint (the view). PLACEHOLDER: at most 8 copies of a kind at once
    if (d.cloneCount > 0 && !(e.affixes & kClone) && e.state == EState::Moving && ++e.cloneIn >= d.cloneEvery) {
        e.cloneIn = 0;
        int have = 0;
        for (const Enemy& o : e_) have += o.state != EState::Dead && o.kind == e.kind && (o.affixes & kClone);
        for (int k = 0; k < d.cloneCount && have < 8; ++k, ++have) {
            const u16 a = u16(e.yaw + (k & 1 ? 16384 : -16384));
            const int j = spawnEnemy(e.kind, e.x + dirX(a, kOne * 3 / 2), e.y + dirY(a, kOne * 3 / 2), u16(kClone), false, 0);
            if (j < 0) break;
            Enemy& c = e_[j];
            c.maxHealth = c.health = maxv(1, d.cloneHealth);
            c.damageQ8 = i32(i64(c.damageQ8) * d.cloneDamageQ8 / 256);
            c.timer = 1;
            c.cloneIn = 0;
            c.yaw = e.yaw;
        }
    }
    if (e.shockTicks > 0) {
        --e.shockTicks;
        pushOut(e.x, e.y, e.radius);
        return;
    }
    tickAffixes(i);
    if (d.addsKind >= 0 && i64(e.health) * 256 <= i64(e.maxHealth) * e.addsNextQ8) {
        // a boss's wounds: each step of health lost below the phase's share drops its adds round it
        for (int n = 0; n < d.addsCount; ++n) {
            const u16 a = u16(n * 65536 / maxv(1, d.addsCount) + e.yaw);
            spawnEnemy(d.addsKind, e.x + dirX(a, e.radius + kOne), e.y + dirY(a, e.radius + kOne), 0, false, 0);
        }
        e.addsNextQ8 -= maxv(1, d.addsStepQ8);
    }
    if (d.broodKind >= 0 && d.broodEvery > 0 && d.broodFromCorpses && ++e.broodIn >= d.broodEvery) {
        // the Shambler: raises up to `count` unburnt bodies of the kind within corpseMetres, newest first; none, none rise
        e.broodIn = 0;
        int n = 0;
        const int cap = c_->t.aliveCap[clampv(cfg_.tier, 0, 2)];  // never past the director's cap
        for (int k = 0; k < 32 && n < d.broodCount && alive_ < cap; ++k) {
            Corpse& b = corpse_[(corpseNext_ + 31 - k) & 31];
            if (b.kind != d.broodKind || b.burnt || !within(b.x, b.y, e.x, e.y, d.corpseRange)) continue;
            const int r = spawnEnemy(b.kind, b.x, b.y, 0, false, 0);
            if (r >= 0) e_[r].raised = 1, ++n;
            b.kind = -1;
        }
        if (n > 0) emit({Ev::Attack, 255, u8(Atk::Spawn), u8(e.kind), e.x, e.y, 0, 0, d.corpseRange, e.yaw, u16(i)});
    } else if (d.broodKind >= 0 && d.broodEvery > 0 && d.broodBehind) {
        // the Carrier: when its brood is due it crosses over the squad to 5 m beyond its middle and lets the brood go there
        // (the pass: Move::Fly; dropBrood)
        if (e.dartTicks == 0 && ++e.broodIn >= d.broodEvery) {
            e.broodIn = 0;
            const u16 over = atan2A(ay_ - e.y, ax_ - e.x);
            i32 tx = ax_ + dirX(over, kOne * 5), ty = ay_ + dirY(over, kOne * 5);
            pushOut(tx, ty, kOne, true);
            e.tx = tx, e.ty = ty;
            e.dartTicks = length(tx - e.x, ty - e.y) / maxv(1, e.speed * 3) + 45;
        }
    } else if (d.broodKind >= 0 && d.broodEvery > 0 && ++e.broodIn >= d.broodEvery) {
        // the Frostmother's brood: `count` each `everySeconds`, a third fewer for each sac gone. PLACEHOLDER: a sac goes
        // with each `sacHealthShare` of her health lost, not by shots at the sac bones (no hit boxes on bones yet)
        e.broodIn = 0;
        const i32 lost = i32((i64(e.maxHealth - e.health) * 256) / maxv(1, e.maxHealth));
        const int sacsLeft = maxv(0, d.sacs - int(lost / maxv(1, d.sacShareQ8)));
        const int n = d.sacs > 0 ? d.broodCount * sacsLeft / d.sacs : d.broodCount;
        for (int k = 0; k < n; ++k) {
            const u16 a = u16(k * 65536 / maxv(1, n) + e.yaw + 32768);
            spawnEnemy(d.broodKind, e.x + dirX(a, e.radius + kOne), e.y + dirY(a, e.radius + kOne), 0, false, 0);
        }
    }
    const bool frenzied = (e.affixes & kFrenzied) && e.health * 256LL < i64(e.maxHealth) * c_->t.frenziedBelowQ8;
    for (i32& cd : e.cooldown)
        if (cd > 0) cd -= frenzied ? 2 : 1;
    if (e.moveCd > 0) --e.moveCd;
    if (think || e.target >= cfg_.players || p_[e.target].state != PState::Standing) {
        const int t = nearestPlayer(e.x, e.y);
        if (t >= 0) e.target = t;
        if (d.targetFiredLast && lastFired_ >= 0 && p_[lastFired_].state == PState::Standing) e.target = lastFired_;
    }
    if (d.tetherKind >= 0) tickTether(i);
    const Player& tp = p_[e.target];
    const bool hasTarget = tp.state == PState::Standing && !(tp.otTicks > 0 && c_->heroes[tp.hero].overtime == OvertimeKind::DeadAir);
    const bool forBeacon = hasBeacon() && (i % 3) == 0;  // HOLD: some go for the beacon, not for you
    const int field = forBeacon ? kMaxPlayers : e.target;
    const i32 dx = tp.x - e.x, dy = tp.y - e.y;
    const i32 dist = length(dx, dy);
    const u16 toTarget = atan2A(dy, dx);
    if (d.phaseBeams[0] > 0) facetBeam(i, toTarget);  // Facet's beams never stop (they turn it)

    switch (e.state) {
        case EState::Stunned:
            if (--e.timer <= 0) e.state = EState::Moving;
            pushOut(e.x, e.y, e.radius);
            return;
        case EState::Windup:
        case EState::Swelling: {
            const AttackDef& a = attackOf(d, e.attack);
            if ((a.verb == Atk::Beam && !a.endless) || a.verb == Atk::Mark) {
                // the Lancer: its white line follows the target until `lock` before it fires, then holds (the Auditor's mark too)
                if (e.timer > a.lock) e.yaw = toTarget;
                for (Zone& z : z_)
                    if (z.kind == ZoneKind::Telegraph && z.source == i) z.angle = e.yaw, z.x = e.x, z.y = e.y;
            } else if (a.verb != Atk::Charge && d.phaseBeams[0] == 0) {
                e.yaw = turnToward(e.yaw, toTarget, d.turn);
            }
            if (--e.timer <= 0) enemyAttack(i);
            return;
        }
        case EState::Charging: {
            const AttackDef& a = attackOf(d, e.attack);
            e.x += dirX(e.yaw, a.speed);
            e.y += dirY(e.yaw, a.speed);
            const i32 ox = e.x, oy = e.y;
            pushOut(e.x, e.y, e.radius);
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, e.x, e.y, a.width / 2 + c_->t.heroRadius) && !(e.chargeHits & (1 << s))) {
                    hurtPlayer(s, i32(i64(a.damage) * e.damageQ8 / 256), e.x, e.y);
                    e.chargeHits |= u8(1 << s);
                    const u16 side = u16(e.yaw + (angleDiff(e.yaw, atan2A(p_[s].y - e.y, p_[s].x - e.x)) > 0 ? 16384 : -16384));
                    p_[s].x += dirX(side, kOne * 2);
                    p_[s].y += dirY(side, kOne * 2);
                }
            if ((ox != e.x || oy != e.y) && e.bounces < a.bounces) {
                // a wall: off it like a puck (the Sledder's `bounces`), a full charge's length again
                const u16 n = atan2A(e.y - oy, e.x - ox);  // the wall's normal, out toward the body
                e.yaw = u16(2 * i32(n) - i32(e.yaw) + 32768);
                e.timer = maxv(1, a.range / maxv(1, a.speed));
                ++e.bounces;
                emit({Ev::Attack, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, 0, 0, kOne, e.yaw, u16(i)});
                return;
            }
            if (--e.timer <= 0 || ox != e.x || oy != e.y) {
                const bool wall = ox != e.x || oy != e.y;
                e.bounces = 0;
                e.state = EState::Stunned;
                e.timer = maxv(1, a.stunAfter);
                e.chargeHits = 0;
                if (e.attack < 2) e.cooldown[e.attack] = a.cooldown;
                if (a.rolls > 0 && (wall || ++e.rolls >= a.rolls)) {
                    // a roller (the Geode): after its rolls, or at once when one ends in a wall or a crystal, it lies
                    // open (its core takes openDamageTimes); The Gem's roll breaks the crystal it ends in
                    e.rolls = 0;
                    e.timer = e.open = maxv(1, wall && a.wallStun > 0 ? a.wallStun : a.openTicks);
                    emit({Ev::Attack, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, 0, 0, e.radius * 2, e.yaw, u16(i)});
                    if (wall && d.breaksCrystals)
                        for (int h = 0; h < a_->hazardCount; ++h) {
                            const HazardDef& hz = a_->hazards[h];
                            if (hz.kind != u8(Hz::Reflector) || ((hzMask_ >> h) & 1) || !within(hz.x, hz.y, e.x, e.y, e.radius + hz.a + kOne))
                                continue;
                            hzMask_ |= 1u << h;
                            breakBlockerAt(hz.x, hz.y, hz.a + kOne / 4);
                            emit({Ev::Hazard, 255, 0, hz.kind, hz.x, hz.y, 0, 0, hz.a, 0, u16(h)});
                        }
                }
            }
            return;
        }
        case EState::Leaping: {
            // the arc to the mark; the slam on landing
            const i32 total = maxv(1, d.leapFlight);
            const i32 t = total - e.timer;
            const bool burrow = d.move == Move::Burrow || e.tunnel;
            if (burrow) {  // a straight line under the ground, the body out of sight
                e.x += (e.tx - e.x) / maxv(1, e.timer);
                e.y += (e.ty - e.y) / maxv(1, e.timer);
                e.z = -kOne * 5;
            } else {
                e.x = e.px + (e.tx - e.px) / maxv(1, e.timer);
                e.y = e.py + (e.ty - e.py) / maxv(1, e.timer);
                e.z = i32(i64(kOne * 3) * t * (total - t) * 4 / (i64(total) * total));
            }
            if (--e.timer <= 0) {
                e.z = 0;
                e.state = EState::Moving;
                e.tunnel = 0;
                if (burrow && d.burrowStuck > 0) e.state = EState::Stunned, e.timer = d.burrowStuck;
                for (int k = 0; k < d.attackCount; ++k)
                    if (d.attacks[k].onLanding || (burrow && d.attacks[k].verb == Atk::Slam)) {
                        const AttackDef& a = d.attacks[k];
                        emit({Ev::Attack, 255, 1, u8(e.kind), e.x, e.y, 0, 0, a.radius, e.yaw, u16(i)});
                        for (int s = 0; s < cfg_.players; ++s)
                            if (within(p_[s].x, p_[s].y, e.x, e.y, a.radius)) hurtPlayer(s, i32(i64(a.damage) * e.damageQ8 / 256), e.x, e.y);
                    }
            }
            return;
        }
        case EState::Attacking: {
            const AttackDef& a = attackOf(d, e.attack);
            if (a.verb == Atk::Pull)
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || !within(p.x, p.y, e.x, e.y, a.range)) continue;
                    const u16 to = atan2A(e.y - p.y, e.x - p.x);
                    p.x += dirX(to, a.dragSpeed);
                    p.y += dirY(to, a.dragSpeed);
                    pushOut(p.x, p.y, c_->t.heroRadius, true);  // a pull, like a push, takes a hero over a lip
                }
            if (--e.timer <= 0) e.state = EState::Moving;
            if (a.verb == Atk::Pull) return;  // it holds still while it pulls
            break;
        }
        default: break;
    }
    // parry (the Deckcrab, The Harbourmaster): aimed at, its claws come up a while (shots from that hero do a share),
    // then it lunges down that aim
    if (d.parryTicks > 0) {
        if (e.parryWait > 0 && --e.parryWait == 0) {  // (world 9) the first hit's blades come up
            e.parry = d.parryTicks, e.parryHit = -1;
            emit({Ev::Attack, 255, u8(Atk::Reflect), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(i)});
        }
        if (e.parry > 0) {
            const Player& by = p_[clampv(e.parrySeat, 0, cfg_.players - 1)];
            e.yaw = turnToward(e.yaw, atan2A(by.y - e.y, by.x - e.x), d.turn);
            if (--e.parry == 0) {
                e.parryCd = 2 * kTicksPerSecond;  // PLACEHOLDER: 2 s before it parries again
                // the lunge: at the hero it parried; the Bladeguard's only at one who hit it while its blades were up
                const int who = d.parryLungeIfHit ? e.parryHit : e.parrySeat;
                int k = -1;
                for (int j = 0; j < d.attackCount; ++j)
                    if (d.attacks[j].verb == Atk::Charge && (k < 0 || d.attacks[j].gate == 1)) k = j;
                if (k >= 0 && who >= 0 && who < cfg_.players && p_[who].state == PState::Standing) {
                    const Player& at = p_[who];
                    e.attack = k;
                    e.yaw = atan2A(at.y - e.y, at.x - e.x);
                    e.tx = at.x, e.ty = at.y;
                    enemyAttack(i);
                }
            }
            pushOut(e.x, e.y, e.radius);
            return;
        }
        if (e.parryCd > 0) --e.parryCd;
        else if (e.state == EState::Moving && !d.parryOnHit)
            for (int s = 0; s < cfg_.players; ++s) {
                const Player& p = p_[s];
                if (p.state != PState::Standing || !within(p.x, p.y, e.x, e.y, kOne * 20)) continue;
                const i32 da = angleDiff(p.aim, atan2A(e.y - p.y, e.x - p.x));
                if ((da < 0 ? -da : da) > d.parryCone / 2) continue;
                e.parry = d.parryTicks, e.parrySeat = s;
                emit({Ev::Attack, 255, u8(Atk::Reflect), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(i)});
                return;
            }
    }
    if (!hasTarget) return;

    // attacks: the first whose trigger holds and whose cooldown is done
    if (e.state == EState::Moving) {
        for (int k = 0; k < d.attackCount; ++k) {
            const AttackDef& a = d.attacks[k];
            if (a.onLanding || e.cooldown[k] > 0 || a.verb == Atk::Aura || a.verb == Atk::Tether || a.verb == Atk::Spawn) continue;
            if (a.verb == Atk::Trail || a.verb == Atk::Split || a.verb == Atk::Heal || a.verb == Atk::Hatch) continue;  // standing rules, not swings
            if (a.verb == Atk::Reflect || a.verb == Atk::Clone || (a.verb == Atk::Beam && a.endless)) continue;  // world 7's
            if (a.gate == 1 || (a.gate == 2 && !e.widowed) || (a.gate == 3 && e.stage + 1 < d.growStages) || a.gate == 4) continue;
            if (d.move == Move::Dive) continue;  // the Gullwing drops its lobs from its dive
            const i32 reach = a.trigger > 0 ? a.trigger : a.range + (a.verb == Atk::Bite ? e.radius + c_->t.heroRadius : 0);
            if (dist > reach) continue;
            if (a.verb == Atk::Charge && dist < kOne * 4) continue;
            e.attack = k;
            e.timer = maxv(1, a.windup);
            e.state = a.verb == Atk::Burst ? EState::Swelling : EState::Windup;
            if (a.verb == Atk::Burst) e.swelled = 1;
            if (a.verb == Atk::Charge) e.yaw = toTarget;
            e.tx = tp.x, e.ty = tp.y;
            if (a.tele != Telegraph::None) {
                const int zi = addZone(ZoneKind::Telegraph);
                if (zi >= 0) {
                    Zone& z = z_[zi];
                    z.tele = a.tele;
                    z.source = i;
                    z.x = a.verb == Atk::Lob ? tp.x : e.x;
                    z.y = a.verb == Atk::Lob ? tp.y : e.y;
                    z.radius = a.teleRadius, z.length = a.teleLength, z.width = a.teleWidth;
                    z.angle = e.yaw;
                    z.ticks = z.total = e.timer;
                }
            }
            emit({Ev::TeleStart, 255, u8(a.verb), u8(e.kind), e.x, e.y, tp.x, tp.y, e.timer, e.yaw, u16(i)});
            return;
        }
    }
    if (d.phaseBeams[0] > 0) {  // Facet stands where it came up; its beam turns it
        pushOut(e.x, e.y, e.radius);
        return;
    }

    // movement verbs (Commanding: ordinary ones within 8 m of a commander are faster)
    i32 speed = e.speed;
    if (e.z == 0) speed = i32(i64(speed) * groundSpeedQ8(e.x, e.y) / 256);  // mud (hazards.cpp)
    if (commanders_ && !(e.affixes & kCommanding))
        for (const Enemy& o : e_)
            if (o.state != EState::Dead && (o.affixes & kCommanding) && within(o.x, o.y, e.x, e.y, c_->t.commandRange)) {
                speed = speed * c_->t.commandQ8 / 256;
                break;
            }
    for (int h = 0; h < howlerCount_; ++h) {  // a howl within reach (world 8: the Alpha Hound's)
        const Enemy& o = e_[howlers_[h]];
        const EnemyDef& od = c_->enemies[o.kind];
        if (howlers_[h] != i && (od.auraOf == e.kind || (od.auraOf == -3 && d.auraOf != -3)) && o.state != EState::Dead &&
            within(o.x, o.y, e.x, e.y, od.auraEnemyRadius)) {
            speed = i32(i64(speed) * od.auraEnemySpeedQ8 / 256);
            break;
        }
    }
    u16 dir = toTarget;
    bool move = true;
    bool guarding = false;
    if (d.move == Move::Guard) {
        // the Royal Guard: its ward the boss (wardBoss), else the nearest of its ward kinds within 24 m, else the costliest
        // other enemy within 12 m; it stands on the line from the ward to the nearest hero, its body in the shots' way, never
        // further than guardRadius from the ward; a hero inside that, it goes for them. No ward: it walks at you (chase)
        if (think || e.ward < 0 || e_[e.ward].state == EState::Dead) {
            e.ward = -1;
            i64 best = -1;
            for (int j = 0; j < kMaxEnemies; ++j) {
                const Enemy& o = e_[j];
                if (j == i || o.state == EState::Dead || c_->enemies[o.kind].move == Move::Guard) continue;
                const i64 d2 = dist2(o.x, o.y, e.x, e.y);
                i64 score = -1;
                if (d.wardBoss) {
                    if (o.mark == 2) score = 1;
                } else {
                    bool kindOk = false;
                    for (int w = 0; w < 3; ++w) kindOk |= d.wardKind[w] >= 0 && d.wardKind[w] == o.kind;
                    if (kindOk && d2 < sq64(kOne * 24)) score = (i64(1) << 50) - d2;
                    else if (!kindOk && d2 < sq64(kOne * 12)) score = i64(c_->enemies[o.kind].cost2) * (i64(1) << 30) - d2;
                }
                if (score > best) best = score, e.ward = j;
            }
        }
        if (e.ward >= 0) {
            guarding = true;
            const Enemy& w = e_[e.ward];
            const i32 wd = length(tp.x - w.x, tp.y - w.y);
            const u16 out = atan2A(tp.y - w.y, tp.x - w.x);
            const i32 off = minv(d.guardRadius / 2, maxv(w.radius + e.radius, wd - kOne * 2));
            i32 gx = w.x + dirX(out, off), gy = w.y + dirY(out, off);
            if (hasTarget && within(tp.x, tp.y, w.x, w.y, d.guardRadius)) gx = tp.x, gy = tp.y;
            const i32 gd = length(gx - e.x, gy - e.y);
            move = gd > e.radius + c_->t.heroRadius;
            dir = move ? atan2A(gy - e.y, gx - e.x) : toTarget;
            speed = minv(speed, maxv(1, gd));
        }
    }
    if (!guarding) switch (d.move) {
        case Move::Fly: {  // straight at its target at the row's height (the Lantern, the Glowmoth)
            e.z = d.flyHeight;
            if (d.broodBehind && e.dartTicks > 0) {  // the Carrier's pass over the squad, fast and straight; its brood falls at the end
                dir = atan2A(e.ty - e.y, e.tx - e.x);
                speed = minv(speed * 3, maxv(1, length(e.tx - e.x, e.ty - e.y)));
                if (--e.dartTicks == 0 || within(e.x, e.y, e.tx, e.ty, kOne)) {
                    e.dartTicks = 0;
                    dropBrood(i);
                }
                break;
            }
            if (d.keepRange > 0) {  // it hangs keepRange off its target, drifting round it
                if (dist > d.keepRange + kOne * 2) dir = toTarget;
                else if (dist < d.keepRange - kOne * 2) dir = u16(toTarget + 32768);
                else dir = u16(toTarget + ((e.gen & 1) ? 16384 : -16384)), speed /= 2;
                break;
            }
            if (d.targetMostHurt) {
                // the Fixer: to the most hurt enemy (its patient), away from any hero within fleeHeroes
                if (think || e.patient < 0 || e_[e.patient].state == EState::Dead) {
                    e.patient = -1;
                    i64 best = 257;
                    for (int j = 0; j < kMaxEnemies; ++j) {
                        const Enemy& o = e_[j];
                        if (j == i || o.state == EState::Dead || o.state == EState::Arriving || o.maxHealth <= 0 || c_->enemies[o.kind].healDps > 0)
                            continue;
                        const i64 share = i64(o.health) * 256 / o.maxHealth;
                        if (share < best) best = share, e.patient = j;
                    }
                }
                const i32 tx = e.patient >= 0 ? e_[e.patient].x : e.x, ty = e.patient >= 0 ? e_[e.patient].y : e.y;
                dir = atan2A(ty - e.y, tx - e.x);
                move = !within(e.x, e.y, tx, ty, d.healRange / 2);
                const int ns = nearestPlayer(e.x, e.y);
                if (ns >= 0 && d.fleeHeroes > 0 && within(p_[ns].x, p_[ns].y, e.x, e.y, d.fleeHeroes))
                    dir = atan2A(e.y - p_[ns].y, e.x - p_[ns].x), move = true;
                break;
            }
            if (d.flyFlow && dist > kOne * 3) {  // world 10's Interns: round the walls by the target's flow field, not straight at it
                bool ok = false;
                const u16 f = flowDir(e.target, e.x, e.y, ok);
                if (ok) dir = f;
            }
            if (dist <= e.radius + c_->t.heroRadius + kOne / 8) move = false;
            break;
        }
        case Move::Phase:  // the Auditor: it stands at its perch; it blinks to another after its beam, when a hero comes within
                           // perchFlee, or when it has stood there perchTicks
            move = false;
            if (e.state == EState::Moving && (e.blinkNext || e.moveCd == 0 || dist < d.perchFlee)) blinkPerch(i);
            break;
        case Move::Flee: {  // the Middle Manager: behind its own (the far side of the crowd within 14 m), away from the heroes
            if (think) {
                i64 sx = 0, sy = 0;
                int n = 0;
                for (int j = 0; j < kMaxEnemies; ++j) {
                    const Enemy& o = e_[j];
                    if (j == i || o.state == EState::Dead || o.state == EState::Arriving || !within(o.x, o.y, e.x, e.y, kOne * 14)) continue;
                    if (c_->enemies[o.kind].auraOf == -3) continue;  // (two managers do not hide behind each other)
                    sx += o.x, sy += o.y, ++n;
                }
                const i32 cx = n ? i32(sx / n) : e.x, cy = n ? i32(sy / n) : e.y;
                const u16 away = atan2A(cy - tp.y, cx - tp.x);
                e.tx = cx + dirX(away, kOne * 4), e.ty = cy + dirY(away, kOne * 4);
                e.alone = u8(n == 0);
                // never out past the playable ground (where the edges come in) to hide
                if (a_->rx > 0 && a_->ry > 0 && sq64(i64(e.tx) * 1024 / a_->rx) + sq64(i64(e.ty) * 1024 / a_->ry) > sq64(820))
                    e.tx = e.tx * 3 / 4, e.ty = e.ty * 3 / 4;
                pushOut(e.tx, e.ty, e.radius);
            }
            if (e.alone) {  // nobody to hide behind: it comes round to its target by the flow field and hangs about at fleeHeroes
                bool ok = false;
                const u16 f = flowDir(e.target, e.x, e.y, ok);
                dir = ok ? f : toTarget;
                move = dist > d.fleeHeroes + kOne;
                break;
            }
            dir = atan2A(e.ty - e.y, e.tx - e.x);
            move = !within(e.x, e.y, e.tx, e.ty, kOne);
            if (dist < d.fleeHeroes) {  // backing off a hero, but not out past the ground's edge
                dir = u16(toTarget + 32768), move = true;
                if (a_->rx > 0 && a_->ry > 0 && sq64(i64(e.x) * 1024 / a_->rx) + sq64(i64(e.y) * 1024 / a_->ry) > sq64(820))
                    dir = u16(toTarget + ((e.gen & 1) ? 16384 : -16384));
            }
            break;
        }
        case Move::Flank:  // comes on sideways, sideDegrees off the line to its target (half of them each way), then closes
        case Move::Pack:   // (a Hound pack: half round one side, half round the other)
            if (dist > kOne * 4) {
                bool ok = false;
                const u16 f = flowDir(e.target, e.x, e.y, ok);
                dir = u16((ok ? f : toTarget) + ((e.gen & 1) ? i32(d.flankAngle) : -i32(d.flankAngle)) * minv(dist - kOne * 4, kOne * 6) / (kOne * 6));
            } else if (dist <= e.radius + c_->t.heroRadius + kOne / 8) {
                move = false;
            }
            break;
        case Move::Dive: {
            // the Gullwing: away off the screen (high: no shot reaches it) for diveAway, then down a line through its
            // target's spot in diveTicks (low enough to shoot), dropping its lobs `gap` apart along the line; then away
            move = false;
            if (e.dartTicks > 0) {
                e.z = minv(d.diveHeight, kOne * 2);
                e.x += e.vx, e.y += e.vy;
                if (--e.dartTicks == 0) e.moveCd = d.diveAway;
                break;
            }
            e.z = kOne * 12;
            if (e.moveCd > 0 || !hasTarget || d.attackCount == 0) break;
            const AttackDef& a = d.attacks[0];
            const u16 way = u16(e.rng.next());
            e.yaw = way;
            e.x = tp.x - dirX(way, d.diveLen / 2), e.y = tp.y - dirY(way, d.diveLen / 2);
            e.px = e.x, e.py = e.y;
            e.dartTicks = maxv(1, d.diveTicks);
            e.vx = dirX(way, d.diveLen) / e.dartTicks, e.vy = dirY(way, d.diveLen) / e.dartTicks;
            if (const int zi = addZone(ZoneKind::Telegraph); zi >= 0) {
                Zone& z = z_[zi];
                z.tele = Telegraph::Line, z.source = i, z.x = e.x, z.y = e.y, z.angle = way, z.length = d.diveLen, z.width = kOne * 2;
                z.ticks = z.total = e.dartTicks;
            }
            // its lobs: `count` along the line round the target's spot, each on a red disc till it lands
            const i32 flight = maxv(1, a.flight) + e.dartTicks / 2;
            for (int k = 0, put = 0; k < kMaxProjectiles && put < a.count; ++k) {
                Projectile& p = pr_[k];
                if (p.alive) continue;
                const i32 along = (put * 2 - (a.count - 1)) * a.gap / 2;
                const i32 tx = tp.x + dirX(way, along), ty = tp.y + dirY(way, along);
                ++put;
                const u16 g = p.gen;
                p = Projectile{};
                p.gen = u16(g + 1), p.alive = true, p.fromEnemy = 1, p.owner = 255;
                p.x = p.px = tx, p.y = p.py = ty, p.ticks = flight;  // it falls where it lands: the disc shows the spot
                p.damage = i32(i64(a.damage) * e.damageQ8 / 256);
                p.radius = a.teleRadius > 0 ? a.teleRadius : kOne;
                if (const int zi = addZone(ZoneKind::Telegraph); zi >= 0) {
                    Zone& z = z_[zi];
                    z.tele = Telegraph::Disc, z.source = i, z.x = tx, z.y = ty, z.radius = p.radius, z.ticks = z.total = flight;
                }
            }
            emit({Ev::TeleStart, 255, u8(Atk::Lob), u8(e.kind), e.x, e.y, tp.x, tp.y, e.dartTicks, way, u16(i)});
            break;
        }
        case Move::KeepRange: {
            if (dist > d.keepRange + d.keepBand) {
                bool ok = false;
                const u16 f = flowDir(field, e.x, e.y, ok);
                if (ok) dir = f;
            } else if (dist < d.keepRange - d.keepBand) {
                dir = u16(toTarget + 32768);
            } else {
                dir = u16(toTarget + ((e.gen & 1) ? 16384 : -16384));  // strafe
                speed /= 3;
            }
            break;
        }
        case Move::Orbit: {
            if (d.onRail && a_->railCount > 1) {
                // the Foreman: along its rail (a loop) the shorter way to the rail point nearest its target, at railSpeed
                // by phase; it stops there to work
                int phase = 0;
                for (int k = 0; k < d.phaseCount; ++k)
                    if (i64(e.health) * 256 <= i64(e.maxHealth) * d.phaseBelowQ8[k]) phase = k;
                const int n = a_->railCount;
                int at = 0, goal = 0;
                i64 bestAt = -1, bestGoal = -1;
                for (int r = 0; r < n; ++r) {
                    const i64 da = dist2(a_->railX[r], a_->railY[r], e.x, e.y), dg = dist2(a_->railX[r], a_->railY[r], tp.x, tp.y);
                    if (bestAt < 0 || da < bestAt) bestAt = da, at = r;
                    if (bestGoal < 0 || dg < bestGoal) bestGoal = dg, goal = r;
                }
                if (at == goal && bestAt < sq64(kOne)) {
                    move = false;
                    break;
                }
                const int next = at == goal ? at : ((goal - at + n) % n <= n / 2 ? (at + 1) % n : (at + n - 1) % n);
                const i32 nx = bestAt < sq64(kOne) ? a_->railX[next] : a_->railX[at], ny = bestAt < sq64(kOne) ? a_->railY[next] : a_->railY[at];
                dir = atan2A(ny - e.y, nx - e.x);
                speed = minv(d.railSpeed[phase], length(nx - e.x, ny - e.y));
                break;
            }
            if (e.dartTicks > 0) {  // the dart: straight in, fast
                --e.dartTicks;
                dir = toTarget;
                speed = d.dartSpeed > 0 ? d.dartSpeed : speed * 2;
                break;
            }
            if (dist > d.keepRange + d.keepBand) {
                bool ok = false;
                const u16 f = flowDir(e.target, e.x, e.y, ok);
                if (ok) dir = f;
            } else {
                // round it, leaning in or out toward the ring
                const i32 lean = dist < d.keepRange - d.keepBand ? -6000 : (dist > d.keepRange ? 6000 : 0);
                dir = u16(toTarget + ((e.gen & 1) ? 16384 : -16384) + ((e.gen & 1) ? -lean : lean));
                if (e.moveCd == 0) e.dartTicks = 24, e.moveCd = d.leapCooldown;
            }
            break;
        }
        case Move::Burrow: {
            // under the ground to the hero furthest from the squad's middle, untouchable; it surfaces with a slam there
            if (e.moveCd == 0 && (dist > kOne * 4 || d.toVents)) {
                int pick = e.target;
                i64 far = -1;
                for (int s = 0; s < cfg_.players; ++s)
                    if (p_[s].state == PState::Standing) {
                        const i64 f = sq64(p_[s].x - ax_) + sq64(p_[s].y - ay_);
                        if (f > far) far = f, pick = s;
                    }
                i32 under = d.leapFlight;
                for (int k = 0; k < d.phaseCount; ++k)
                    if (i64(e.health) * 256 <= i64(e.maxHealth) * d.phaseBelowQ8[k] && d.phaseUnderTicks[k] > 0) under = d.phaseUnderTicks[k];
                e.state = EState::Leaping;
                e.timer = maxv(1, under);
                e.px = e.x, e.py = e.y;
                e.tx = p_[pick].x, e.ty = p_[pick].y;
                if (d.toVents) {  // the vent nearest that hero, not the one it is at
                    i64 best = -1;
                    for (int v = 0; v < a_->spawnerCount; ++v) {
                        const ArenaDef::Spawner& sp = a_->spawners[v];
                        if (sp.kind != 6 || within(sp.x, sp.y, e.x, e.y, kOne * 2)) continue;
                        const i64 f = dist2(sp.x, sp.y, p_[pick].x, p_[pick].y);
                        if (best < 0 || f < best) best = f, e.tx = sp.x, e.ty = sp.y;
                    }
                }
                e.yaw = atan2A(e.ty - e.y, e.tx - e.x);
                e.moveCd = d.upTicks > 0 ? under + d.upTicks : d.leapCooldown;
                const int zi = addZone(ZoneKind::Telegraph);
                if (zi >= 0) {
                    Zone& z = z_[zi];
                    z.tele = d.leapTele != Telegraph::None ? d.leapTele : Telegraph::Disc, z.source = i, z.x = e.tx, z.y = e.ty;
                    z.radius = d.leapTeleRadius > 0 ? d.leapTeleRadius : kOne * 4, z.ticks = z.total = e.timer;
                }
                emit({Ev::TeleStart, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, e.tx, e.ty, e.timer, e.yaw, u16(i)});
                return;
            }
            [[fallthrough]];
        }
        case Move::Leap: {
            if (d.move == Move::Leap && e.moveCd == 0 && dist < d.leapRange && dist > kOne * 2) {
                // onto the hero furthest back or the weakest
                int pick = e.target;
                i32 low = 0x7FFFFFFF;
                for (int s = 0; s < cfg_.players; ++s)
                    if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, e.x, e.y, d.leapRange) && p_[s].health < low)
                        low = p_[s].health, pick = s;
                e.state = EState::Leaping;
                e.timer = maxv(1, d.leapFlight);
                e.px = e.x, e.py = e.y;
                e.tx = p_[pick].x, e.ty = p_[pick].y;
                e.yaw = atan2A(e.ty - e.y, e.tx - e.x);
                e.moveCd = d.leapCooldown;
                if (d.leapTele != Telegraph::None) {
                    const int zi = addZone(ZoneKind::Telegraph);
                    if (zi >= 0) {
                        Zone& z = z_[zi];
                        z.tele = d.leapTele, z.source = i, z.x = e.tx, z.y = e.ty, z.radius = d.leapTeleRadius, z.ticks = z.total = e.timer;
                    }
                }
                emit({Ev::TeleStart, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, e.tx, e.ty, e.timer, e.yaw, u16(i)});
                return;
            }
            [[fallthrough]];
        }
        default: {
            // chase: the target's flow field, straight at it when close; the beacon's for those that go for it
            if (forBeacon) {
                const i32 bd = length(beaconX_ - e.x, beaconY_ - e.y);
                bool ok = false;
                const u16 f = flowDir(field, e.x, e.y, ok);
                dir = bd > kOne * 3 && ok ? f : atan2A(beaconY_ - e.y, beaconX_ - e.x);
                if (bd <= kOne * 2) move = false;
                if (dist < kOne * 4) dir = toTarget, move = dist > e.radius + c_->t.heroRadius + kOne / 8;
                break;
            }
            if (dist > kOne * 3) {
                bool ok = false;
                const u16 f = flowDir(e.target, e.x, e.y, ok);
                if (ok) dir = f;
            }
            if (dist <= e.radius + c_->t.heroRadius + kOne / 8) move = false;
            break;
        }
    }
    e.yaw = turnToward(e.yaw, move ? dir : toTarget, d.turn);
    if (move) {
        // walk mostly where it faces, so turning big things swing wide
        const u16 walk = turnToward(e.yaw, dir, d.turn * 2);
        e.x += dirX(walk, speed);
        e.y += dirY(walk, speed);
    }
    pushOut(e.x, e.y, e.radius, e.z > 0);  // a flier crosses what stops only feet (the deep, water, lava)
}

void World::blinkPerch(int i) {
    // the Auditor's next perch: perchMin..perchMax from its target, round it, clear of walls, well inside the ground and with a
    // line to the target (its mark and beam need one); twelve tries, else it stays where it is
    Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    const Player& tp = p_[clampv(e.target, 0, cfg_.players - 1)];
    e.blinkNext = 0;
    e.moveCd = maxv(1, d.perchTicks);
    for (int k = 0; k < 12; ++k) {
        const u16 a = u16(e.rng.next());
        const i32 r = e.rng.range(d.perchMin, maxv(d.perchMin, d.perchMax));
        const i32 x = tp.x + dirX(a, r), y = tp.y + dirY(a, r);
        if (a_->rx > 0 && a_->ry > 0 && sq64(i64(x) * 1024 / a_->rx) + sq64(i64(y) * 1024 / a_->ry) > sq64(900)) continue;
        if (blocked(x, y, e.radius + kOne / 4)) continue;
        BeamSeg seg[1];
        const u16 back = atan2A(tp.y - y, tp.x - x);
        if (traceBeam(x, y, back, r, 0, -1, false, seg, 1, nullptr) < 1 || !within(seg[0].x1, seg[0].y1, tp.x, tp.y, kOne)) continue;
        emit({Ev::Blink, 255, 0, u8(e.kind), e.x, e.y, x, y, 0, 0, u16(i)});
        e.x = e.px = x, e.y = e.py = y;
        e.yaw = back;
        return;
    }
}

void World::hatch(int i) {
    // an Egg Cluster's clock ran out: it bursts and its hatchlings come out round it (never far past the director's cap)
    Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    const i32 x = e.x, y = e.y;
    const int n = e.hatchCount, kind = d.hatchKind;
    e.noReward = 1;
    emit({Ev::Attack, 255, u8(Atk::Hatch), u8(e.kind), x, y, 0, 0, e.radius, e.yaw, u16(i)});
    killEnemy(i, -1, 0, 0, false);
    const int cap = c_->t.aliveCap[clampv(cfg_.tier, 0, 2)] + 8;
    for (int k = 0; k < n && alive_ + k < cap; ++k) {
        const u16 a = u16(k * 65536 / maxv(1, n));
        i32 sx = x + dirX(a, kOne * 3 / 4), sy = y + dirY(a, kOne * 3 / 4);
        pushOut(sx, sy, c_->enemies[kind].radius);
        const int j = spawnEnemy(kind, sx, sy, 0, false, 1);
        if (j < 0) continue;
        e_[j].timer = 4;
        if (d.hatchHealthQ8 > 0) e_[j].health = e_[j].maxHealth = maxv(1, i32(i64(e_[j].maxHealth) * d.hatchHealthQ8 / 256));  // soft, fresh out
    }
}

void World::dropBrood(int i) {
    // a Carrier at the end of its pass: its brood falls round where it is
    const Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    const int cap = c_->t.aliveCap[clampv(cfg_.tier, 0, 2)];
    for (int k = 0; k < d.broodCount && alive_ + k < cap; ++k) {
        const u16 a = u16(k * 65536 / maxv(1, d.broodCount) + e.yaw);
        i32 x = e.x + dirX(a, kOne), y = e.y + dirY(a, kOne);
        pushOut(x, y, c_->enemies[d.broodKind].radius);
        const int j = spawnEnemy(d.broodKind, x, y, 0, false, 1);
        if (j < 0) continue;
        e_[j].timer = 6;
        if (d.broodHealthQ8 > 0) e_[j].health = e_[j].maxHealth = maxv(1, i32(i64(e_[j].maxHealth) * d.broodHealthQ8 / 256));
    }
    emit({Ev::Attack, 255, u8(Atk::Spawn), u8(e.kind), e.x, e.y, 0, 0, kOne, e.yaw, u16(i)});
}

void World::enemyAttack(int i) {
    Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    const AttackDef& a = attackOf(d, e.attack);
    i32 dmg = i32(i64(a.damage) * e.damageQ8 / 256);
    if (commanders_ && !(e.affixes & kCommanding))
        for (const Enemy& o : e_)
            if (o.state != EState::Dead && (o.affixes & kCommanding) && within(o.x, o.y, e.x, e.y, c_->t.commandRange)) {
                dmg = dmg * c_->t.commandQ8 / 256;
                break;
            }
    for (int h = 0; h < howlerCount_; ++h) {  // world 10: a Middle Manager within reach: every other enemy hits harder
        const Enemy& o = e_[howlers_[h]];
        const EnemyDef& od = c_->enemies[o.kind];
        if (howlers_[h] != i && od.auraOf == -3 && d.auraOf != -3 && od.auraEnemyDamageQ8 > 0 && o.state != EState::Dead &&
            within(o.x, o.y, e.x, e.y, od.auraEnemyRadius)) {
            dmg = i32(i64(dmg) * od.auraEnemyDamageQ8 / 256);
            break;
        }
    }
    if (a.thenBlink) e.blinkNext = 1;  // the Auditor: off to a new perch once this is done
    if (e.affixes & kVampiric) {  // heals by the damage it does, and its neighbours by half
        e.health = minv(e.maxHealth, e.health + dmg);
        for (Enemy& o : e_)
            if (&o != &e && o.state != EState::Dead && within(o.x, o.y, e.x, e.y, c_->t.vampNeighbourRange))
                o.health = minv(o.maxHealth, o.health + dmg / 2);
    }
    if (e.attack < 2) e.cooldown[e.attack] = a.cooldown;
    e.state = EState::Attacking;
    e.timer = a.verb == Atk::Pull && a.hold > 0 ? a.hold : 12;
    emit({Ev::Attack, 255, u8(a.verb), u8(e.kind), e.x, e.y, e.tx, e.ty, a.radius, e.yaw, u16(i)});
    switch (a.verb) {
        case Atk::Bite:
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, e.x, e.y, a.range + e.radius + c_->t.heroRadius + kOne / 3)) {
                    const i32 da = angleDiff(e.yaw, atan2A(p_[s].y - e.y, p_[s].x - e.x));
                    if ((da < 0 ? -da : da) < 12000) {
                        // a backstab (the Stalker): from more than 120 degrees off where the hero aims
                        const i32 back = angleDiff(p_[s].aim, atan2A(e.y - p_[s].y, e.x - p_[s].x));
                        const bool behind = a.backstab > 0 && (back < 0 ? -back : back) > 21845;
                        hurtPlayer(s, behind ? i32(i64(a.backstab) * e.damageQ8 / 256) : dmg, e.x, e.y);
                        if (a.status == Status::Frost) frostPlayer(s, a.stacks);
                        if (a.status == Status::Stagger) staggerPlayer(s, a.stunTicks);
                    }
                }
            break;
        case Atk::Lob:
        case Atk::Spit: {
            if (a.verb == Atk::Spit && (a.spread > 0 || d.phaseSpitCount[0] > 0)) {
                // a fan of shards (the Mirage's five; Facet's by phase): straight out at `speed` to `range`, each into the
                // first hero it meets
                int count = a.count;
                i32 spread = a.spread;
                if (d.phaseSpitCount[0] > 0) {
                    int ph = 0;
                    for (int k = 0; k < d.phaseCount; ++k)
                        if (i64(e.health) * 256 <= i64(e.maxHealth) * d.phaseBelowQ8[k]) ph = k;
                    count = d.phaseSpitCount[ph], spread = d.phaseSpitSpread[ph];
                }
                const u16 aim = atan2A(e.ty - e.y, e.tx - e.x);
                const i32 sp = maxv(1, a.speed > 0 ? a.speed : kOne / 4);
                for (int k = 0, put = 0; k < kMaxProjectiles && put < count; ++k) {
                    Projectile& p = pr_[k];
                    if (p.alive) continue;
                    const u16 dirA = u16(i32(aim) + (count > 1 ? -spread / 2 + spread * put / (count - 1) : 0));
                    ++put;
                    const u16 g = p.gen;
                    p = Projectile{};
                    p.gen = u16(g + 1), p.alive = true, p.fromEnemy = 1, p.owner = 255, p.kind = Proj::Pellet, p.src = i;
                    p.x = p.px = e.x + dirX(dirA, e.radius), p.y = p.py = e.y + dirY(dirA, e.radius);
                    p.vx = dirX(dirA, sp), p.vy = dirY(dirA, sp);
                    p.ticks = maxv(1, a.range / sp);
                    p.damage = dmg;
                    p.radius = kOne / 4;
                }
                break;
            }
            // `count` globs a volley, side by side 1.5 m apart across the line to the mark (the Ventworm's three)
            const u16 across = u16(atan2A(e.ty - e.y, e.tx - e.x) + 16384);
            for (int k = 0, put = 0; k < kMaxProjectiles && put < a.count; ++k) {
                Projectile& p = pr_[k];
                if (p.alive) continue;
                const i32 side = (put * 2 - (a.count - 1)) * (kOne * 3 / 4);
                const i32 tx = e.tx + dirX(across, side), ty = e.ty + dirY(across, side);
                ++put;
                const u16 g = p.gen;
                p = Projectile{};
                p.gen = u16(g + 1);
                p.alive = true;
                p.fromEnemy = 1;
                p.owner = 255;
                p.x = p.px = e.x, p.y = p.py = e.y;
                p.ticks = maxv(1, a.flight);
                p.vx = (tx - e.x) / p.ticks;
                p.vy = (ty - e.y) / p.ticks;
                p.damage = dmg;
                p.radius = a.teleRadius > 0 ? a.teleRadius : kOne;
                p.poolRadius = a.poolRadius, p.poolTicks = a.poolTicks, p.poolDps = i32(i64(a.poolDps) * e.damageQ8 / 256);
                p.poolTractionQ8 = a.poolTractionQ8, p.inkTicks = a.inkTicks, p.inkQ8 = a.inkQ8;  // the Inker's
                p.src = i, p.maxPools = a.maxPools;  // the Ladler's
                p.sprout = a.sprouts, p.shootable = a.shootable;  // the Podmortar's seed
            }
            break;
        }
        case Atk::Mine:
            // the Barnacle: a ring of `count` shards, straight out at `speed` to `range`; each hits the first hero it meets
            for (int k = 0, put = 0; k < kMaxProjectiles && put < a.count; ++k) {
                Projectile& p = pr_[k];
                if (p.alive) continue;
                const u16 dirA = u16(put * 65536 / a.count + e.yaw);
                ++put;
                const u16 g = p.gen;
                p = Projectile{};
                p.gen = u16(g + 1), p.alive = true, p.fromEnemy = 1, p.owner = 255, p.kind = Proj::Pellet;
                p.x = p.px = e.x + dirX(dirA, e.radius), p.y = p.py = e.y + dirY(dirA, e.radius);
                p.vx = dirX(dirA, maxv(1, a.speed)), p.vy = dirY(dirA, maxv(1, a.speed));
                p.ticks = maxv(1, a.range / maxv(1, a.speed));
                p.damage = dmg;
                p.radius = kOne / 4;
            }
            break;
        case Atk::Burst:
            emit({Ev::Explosion, 255, 3, u8(e.kind), e.x, e.y, 0, 0, a.radius});
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, e.x, e.y, a.radius)) hurtPlayer(s, dmg, e.x, e.y);
            if (a.diesAfter) killEnemy(i, -1, 0, 0, false);
            break;
        case Atk::Grab: {
            // the Creeper's vine round a hero within reach: held `hold` (no moving) at its damage a second; a dash out of it
            // or any hit on the Creeper frees them (world.cpp, weapons.cpp)
            int pick = -1;
            i64 best = sq64(a.range + e.radius + c_->t.heroRadius) + 1;
            for (int s = 0; s < cfg_.players; ++s) {
                const Player& p = p_[s];
                if (p.state != PState::Standing || p.held > 0 || p.safeTicks > 0) continue;
                const i64 d2 = dist2(p.x, p.y, e.x, e.y);
                if (d2 < best) best = d2, pick = s;
            }
            if (pick >= 0) {
                Player& p = p_[pick];
                p.held = maxv(1, a.hold), p.heldBy = i, p.heldDps = i32(i64(a.dps) * e.damageQ8 / 256);
                p.vx = p.vy = 0;
                if (a.throwDist > 0) {  // world 10: an HR Mech's claw: carried, then thrown, unless hits on the mech free them
                    p.gripped = 1, p.gripHits = 0, p.gripFree = maxv(kHp, i32(i64(e.maxHealth) * a.freeShareQ8 / 256));
                    p.throwDist = a.throwDist, p.throwDmg = i32(i64(a.throwDamage) * e.damageQ8 / 256);
                }
                hurtPlayer(pick, dmg, e.x, e.y);
            }
            break;
        }
        case Atk::Mark: {
            // world 10, the Auditor: down its locked line (a wall stops it, a dash goes through it), the first hero on it is marked
            BeamSeg seg[1];
            const int n = traceBeam(e.x, e.y, e.yaw, a.range, 0, -1, false, seg, 1, nullptr);
            int best = -1;
            i64 bd = -1;
            for (int s = 0; n > 0 && s < cfg_.players; ++s) {
                const Player& p = p_[s];
                if (p.state != PState::Standing || p.safeTicks > 0) continue;
                if (segDist2(seg[0].x0, seg[0].y0, seg[0].x1, seg[0].y1, p.x, p.y) > sq64(a.width / 2 + c_->t.heroRadius)) continue;
                const i64 d2 = dist2(p.x, p.y, e.x, e.y);
                if (best < 0 || d2 < bd) bd = d2, best = s;
            }
            if (n > 0) emit({Ev::Beam, 255, 1, u8(e.kind), seg[0].x0, seg[0].y0, seg[0].x1, seg[0].y1, a.width});
            if (best >= 0) {
                p_[best].marked = maxv(p_[best].marked, a.markTicks);
                emit({Ev::Mark, u8(best), 2, u8(e.kind), p_[best].x, p_[best].y, 0, 0, a.markTicks, 0, u16(i)});
            }
            break;
        }
        case Atk::Beam: {
            // the Lancer's beam along its locked line: `damage` to every hero within width of it; off a crystal when the
            // row says so (PLACEHOLDER: two bends at most); a wall stops it; a dash (safe ticks) goes through it
            BeamSeg seg[4];
            const int n = traceBeam(e.x, e.y, e.yaw, a.range, a.offCrystal ? 2 : 0, -1, a.offCrystal != 0, seg, 4, nullptr);
            for (int k = 0; k < n; ++k) emit({Ev::Beam, 255, 0, u8(e.kind), seg[k].x0, seg[k].y0, seg[k].x1, seg[k].y1, a.width});
            for (int s = 0; s < cfg_.players; ++s) {
                const Player& p = p_[s];
                if (p.state != PState::Standing) continue;
                for (int k = 0; k < n; ++k)
                    if (segDist2(seg[k].x0, seg[k].y0, seg[k].x1, seg[k].y1, p.x, p.y) <= sq64(a.width / 2 + c_->t.heroRadius)) {
                        hurtPlayer(s, dmg, seg[k].x0, seg[k].y0);
                        break;
                    }
            }
            break;
        }
        case Atk::Slam:
            for (int s = 0; s < cfg_.players; ++s)
                if (within(p_[s].x, p_[s].y, e.x, e.y, a.radius)) hurtPlayer(s, dmg, e.x, e.y);
            break;
        case Atk::Push:
            // the Bellows: heroes in its cone within range are hurt and blown pushDist away (over a lip: into the metal);
            // its pull follows after `after`
            for (int s = 0; s < cfg_.players; ++s) {
                Player& p = p_[s];
                if (p.state != PState::Standing || !within(p.x, p.y, e.x, e.y, a.range + c_->t.heroRadius)) continue;
                const u16 to = atan2A(p.y - e.y, p.x - e.x);
                const i32 da = angleDiff(e.yaw, to);
                if ((da < 0 ? -da : da) > a.cone / 2) continue;
                hurtPlayer(s, dmg, e.x, e.y);
                p.x += dirX(to, a.pushDist), p.y += dirY(to, a.pushDist);
                pushOut(p.x, p.y, c_->t.heroRadius, true);
            }
            for (int k = 0; k < d.attackCount; ++k)
                if (d.attacks[k].gate == 4) e.pushedIn = maxv(1, d.attacks[k].after);
            break;
        case Atk::Charge:
            e.state = EState::Charging;
            e.timer = maxv(1, a.range / maxv(1, a.speed));
            e.chargeHits = 0;  // who it has hit on this charge (bits)
            break;
        default: break;
    }
}

// ---------------------------------------------------------------------------------------------------------------- the director

void World::startBeat() {
    beatTick_ = 0;
    beatSpent2_ = 0;
    // OVERTIME: each beat after the first asks 6% more (capped at x64, far past any squad)
    if (cfg_.overtime && beatsPlayed_ > 0) overtimeQ8_ = minv<i64>(overtimeQ8_ * c_->t.overtimeGrowthQ8 / 256, 256 * 64);
    ++beatsPlayed_;
    const BeatDef& b = k_->waves[wave_].beats[beat_];
    for (int k = 0; k < 2; ++k) {
        exactLeft_[k] = k < b.exactCount ? b.exactly[k].count : 0;
        eliteLeft_[k] = k < b.eliteCount ? b.elites[k].count : 0;
    }
}

bool World::pickSpawn(const BeatDef& b, int kind, i32& x, i32& y, u8& arrival) {
    const EnemyDef& d = c_->enemies[kind];
    // the quadrant: one empty too long in a Build or a Peak first (GAME_DESIGN 6), else any allowed
    int forced = -1;
    if (b.shape == Shape::Build || b.shape == Shape::Peak)
        for (int q = 0; q < 4; ++q)
            if (quadEmpty_[q] >= c_->t.emptyQuadTicks && ((b.fromMask >> q) & 1)) forced = q;
    if (d.risesNearHero)  // the Creeper comes up out of a crack 4 to 7 m from a hero, where the horde is going
        for (int tries = 0; tries < 16; ++tries) {
            const int s = dirRng_.range(0, cfg_.players - 1);
            if (p_[s].state != PState::Standing) continue;
            const u16 a = u16(dirRng_.next());
            const i32 r = dirRng_.range(kOne * 4, kOne * 7);
            const i32 sx = p_[s].x + dirX(a, r), sy = p_[s].y + dirY(a, r);
            if (sx < -a_->sizeX / 2 + kOne * 2 || sx > a_->sizeX / 2 - kOne * 2 || sy < -a_->sizeY / 2 + kOne * 2 || sy > a_->sizeY / 2 - kOne * 2) continue;
            if (blocked(sx, sy, d.radius + kOne / 4)) continue;
            x = sx, y = sy, arrival = 0;
            return true;
        }
    for (int tries = 0; tries < 24; ++tries) {
        const int si = dirRng_.range(0, a_->spawnerCount - 1);
        const ArenaDef::Spawner& sp = a_->spawners[si];
        const bool burrow = sp.kind == 0, edgeKind = sp.kind == 1;
        if ((burrow && !d.arrivalBurrow) || (edgeKind && !d.arrivalEdge) || (!burrow && !edgeKind)) continue;
        i32 sx = sp.x + dirRng_.range(-kOne * 3 / 2, kOne * 3 / 2), sy = sp.y + dirRng_.range(-kOne * 3 / 2, kOne * 3 / 2);
        const int q = quadrantOf(sx - ax_, sy - ay_);
        if (!((b.fromMask >> q) & 1)) continue;
        if (forced >= 0 && q != forced && tries < 16) continue;
        bool near = false;
        for (int s = 0; s < cfg_.players; ++s)
            near |= p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, sx, sy, c_->t.minSpawnDist);
        if (near) continue;
        pushOut(sx, sy, d.radius);
        x = sx, y = sy;
        arrival = burrow ? 0 : 1;
        return true;
    }
    return false;
}

void World::tickDirector() {
    // quadrants empty of enemies, for the rule above
    bool has[4] = {};
    for (const Enemy& e : e_)
        if (e.state != EState::Dead) has[quadrantOf(e.x - ax_, e.y - ay_)] = true;
    for (int q = 0; q < 4; ++q) quadEmpty_[q] = has[q] ? 0 : quadEmpty_[q] + 1;
    if (phase_ == Phase::Breather || waveDone_) return;
    const WaveDef& w = k_->waves[wave_];
    const BeatDef& b = w.beats[beat_];
    ++beatTick_;
    // the budget spent so far by the beat's shape
    const i64 T = maxv(1, b.ticks), t = minv<i64>(beatTick_, T);
    const i64 spike = (k_->index % 8 == 0) ? 294 : 256;
    const i64 rankQ8 = cfg_.rank == 1 ? 346 : (cfg_.rank == 2 ? 461 : 256);
    const i64 budget2 = i64(b.budget2) * seatScaleQ8() / 256 * rankQ8 / 256 * spike / 256 * overtimeQ8_ / 256;
    i64 target = 0;
    switch (b.shape) {
        case Shape::Trickle: case Shape::Siege: target = budget2 * t / T; break;
        case Shape::Build: target = budget2 * t * t / (T * T); break;
        case Shape::Peak: target = budget2 * minv<i64>(t * 2, T) / T; break;
        case Shape::Ambush: target = beatTick_ >= 3 ? budget2 : 0; break;
    }
    const int cap = c_->t.aliveCap[clampv(cfg_.tier, 0, 2)];
    int guard = 0;
    while (beatSpent2_ < target && alive_ + pendCount_ < cap && pendCount_ < 64 && guard++ < 12) {
        // the exact ones first, then the elites, then the mix by weight
        int kind = -1;
        bool elite = false;
        for (int k = 0; k < b.exactCount && kind < 0; ++k)
            if (exactLeft_[k] > 0) kind = b.exactly[k].kind, --exactLeft_[k];
        for (int k = 0; k < b.eliteCount && kind < 0; ++k)
            if (eliteLeft_[k] > 0 && beatTick_ > T / 3) kind = b.elites[k].kind, --eliteLeft_[k], elite = true;
        if (kind < 0) {
            i32 total = 0;
            for (int k = 0; k < b.mixCount; ++k) total += b.mix[k].weight;
            i32 r = dirRng_.range(0, maxv(1, total) - 1);
            for (int k = 0; k < b.mixCount; ++k) {
                if (r < b.mix[k].weight) {
                    kind = b.mix[k].kind;
                    break;
                }
                r -= b.mix[k].weight;
            }
            if (kind < 0) break;
            // an exact-only kind (the Maul) is not drawn from the mix
            bool exactOnly = false;
            for (int k = 0; k < b.exactCount; ++k) exactOnly |= b.exactly[k].kind == kind;
            if (exactOnly) {
                beatSpent2_ += 2;
                continue;
            }
        }
        // world 10: a kind that comes in a group (the Interns' twelves) comes all at once from one spawner, each one paid for
        const int group = maxv(1, c_->enemies[kind].groupOf);
        const i32 cost = c_->enemies[kind].cost2 * (elite ? c_->t.eliteInPlaceOf : 1) * group;
        i32 x, y;
        u8 arrival;
        if (!pickSpawn(b, kind, x, y, arrival)) break;
        for (int g = 0; g < group && pendCount_ < 64; ++g) {
            Pending& pd = pend_[pendCount_++];
            pd.at = i32(tick_) + c_->t.spawnLead + g * 2;  // (a swarm pours out over a moment)
            pd.kind = kind;
            const u16 ga = u16(g * 65536 / group);
            const i32 off = group > 1 ? kOne + (g & 1) * kOne / 2 : 0;
            pd.x = x + dirX(ga, off), pd.y = y + dirY(ga, off);
            if (group > 1) pushOut(pd.x, pd.y, c_->enemies[kind].radius);
            pd.affixes = elite && g == 0 ? b.eliteAffixes : 0;
            pd.elite = elite && g == 0;
            pd.arrival = arrival;
        }
        beatSpent2_ += cost;
        spent2_ += cost;
        emit({Ev::Spawn, 255, u8(elite ? 1 : 0), u8(kind), x, y, 0, 0, c_->t.spawnLead, 0, u16(arrival)});
    }
    if (beatTick_ >= T) {
        const bool peak = b.shape == Shape::Peak;
        if (++beat_ >= w.beatCount) {
            beat_ = w.beatCount - 1;
            waveDone_ = true;
        } else {
            startBeat();
        }
        if (peak && !waveDone_) {
            phase_ = Phase::Breather;
            breather_ = c_->t.breatherTicks;
            if (dropRng_.range(0, 255) < c_->t.breatherCrateQ8)
                dropPickup(PickKind::Crate, ax_ + dirRng_.range(-kOne * 4, kOne * 4), ay_ + dirRng_.range(-kOne * 4, kOne * 4), 0, -1,
                           dropRng_.chance(1, 2) ? CrateKind::Health : CrateKind::HeavyAmmo, 255);
        }
    }
}

}  // namespace sq::sim
