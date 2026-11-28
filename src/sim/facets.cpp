// World 7, Glasswind Canyon (CONTENT 3.7, 3.11): beams and what bends them, mirror pillars, Facet, broken cover, and
// the enemies' own shots that several kinds share. Integer only, as the rest of the simulation.
#include <utility>

#include "sim/world.h"

namespace sq::sim {

namespace {
constexpr i32 kBeamEps = kOne / 8;  // a bend starts this far past the mirror it left

// Where a ray from (px, py) along the unit vector (dx, dy) (x kTrig) first meets a circle of radius r at (cx, cy):
// the distance along it, or -1. A ray that starts inside the circle does not meet it.
i64 rayCircle(i32 px, i32 py, i32 dx, i32 dy, i32 cx, i32 cy, i32 r) {
    const i64 fx = i64(px) - cx, fy = i64(py) - cy;
    const i64 c = fx * fx + fy * fy - i64(r) * r;
    if (c <= 0) return -1;
    const i64 b = (fx * dx + fy * dy) / kTrig;  // units
    if (b >= 0) return -1;                      // going away from it
    const i64 disc = b * b - c;
    if (disc < 0) return -1;
    const i64 t = -b - i64(isqrt64(u64(disc)));
    return t > kBeamEps ? t : -1;
}

// The same for a box blocker (h half-widths along its yaw); 0 when the ray starts inside it.
i64 rayBox(i32 px, i32 py, i32 dx, i32 dy, const ArenaDef::Blocker& b) {
    const i64 ux = cosA(b.yaw), uy = sinA(b.yaw);
    const i64 rx = i64(px) - b.x, ry = i64(py) - b.y;
    const i64 lx = (rx * ux + ry * uy) / kTrig, ly = (-rx * uy + ry * ux) / kTrig;
    const i64 ldx = (i64(dx) * ux + i64(dy) * uy) / kTrig, ldy = (-i64(dx) * uy + i64(dy) * ux) / kTrig;  // x kTrig
    const i64 hx = b.a / 2, hy = b.b / 2;
    i64 tIn = -(i64(1) << 40), tOut = i64(1) << 40;
    auto slab = [&](i64 l, i64 ld, i64 h) {
        if (ld == 0) {
            if (l < -h || l > h) tIn = i64(1) << 41;  // parallel and outside: a miss
            return;
        }
        i64 t1 = (-h - l) * kTrig / ld, t2 = (h - l) * kTrig / ld;
        if (t1 > t2) std::swap(t1, t2);
        tIn = maxv(tIn, t1), tOut = minv(tOut, t2);
    };
    slab(lx, ldx, hx);
    slab(ly, ldy, hy);
    if (tIn > tOut || tOut <= 0) return -1;
    return tIn <= 0 ? 0 : tIn;
}
}  // namespace

int World::traceBeam(i32 x, i32 y, u16 ang, i32 range, int bounces, int self, bool crystals, BeamSeg* out, int cap,
                     bool* selfHit) const {
    if (selfHit) *selfHit = false;
    int n = 0, bent = 0;
    i32 left = range;
    while (n < cap && left > 0) {
        const i32 dx = cosA(ang), dy = sinA(ang);
        i64 best = left;
        int what = 0;  // 0 nothing, 1 a wall, 2 a pillar (flat mirror), 3 a crystal (round), 4 itself
        u16 normal = 0;
        i32 cx = 0, cy = 0;
        for (int b = 0; b < a_->blockerCount; ++b) {
            const ArenaDef::Blocker& bl = a_->blockers[b];
            if (bl.low || ((blockerOff_ >> b) & 1)) continue;
            const i64 t = bl.box ? rayBox(x, y, dx, dy, bl) : rayCircle(x, y, dx, dy, bl.x, bl.y, bl.a);
            if (t >= 0 && t < best) best = t, what = 1;
        }
        for (int i = 0; i < kMaxEnemies; ++i) {
            const Enemy& e = e_[i];
            if (e.state == EState::Dead || e.state == EState::Arriving) continue;
            const bool pillar = c_->enemies[e.kind].turnPerDamage > 0;
            if (!pillar && !(i == self && bent > 0)) continue;
            const i64 t = rayCircle(x, y, dx, dy, e.x, e.y, pillar ? e.radius : e.hitRadius);
            if (t >= 0 && t < best) best = t, what = pillar ? 2 : 4, normal = e.yaw;
        }
        for (int h = 0; crystals && h < a_->hazardCount; ++h) {
            const HazardDef& hz = a_->hazards[h];
            if (hz.kind != u8(Hz::Reflector) || ((hzMask_ >> h) & 1)) continue;  // a broken crystal sends nothing back
            const i64 t = rayCircle(x, y, dx, dy, hz.x, hz.y, hz.a);
            if (t >= 0 && t < best) best = t, what = 3, cx = hz.x, cy = hz.y;
        }
        const i32 ex = x + i32(i64(dx) * best / kTrig), ey = y + i32(i64(dy) * best / kTrig);
        out[n++] = {x, y, ex, ey};
        left -= i32(best);
        if (what == 4) {
            if (selfHit) *selfHit = true;
            break;
        }
        if (what == 0 || what == 1 || bent >= bounces) break;
        if (what == 3) normal = atan2A(ey - cy, ex - cx);
        ang = u16(2 * i32(normal) - i32(ang) + 32768);  // the mirror angle
        x = ex + dirX(ang, kBeamEps / 2), y = ey + dirY(ang, kBeamEps / 2);
        ++bent;
    }
    return n;
}

void World::enemyShot(int src, i32 x, i32 y, u16 ang, i32 dist, i32 speed, i32 dmg, i32 radius) {
    for (Projectile& p : pr_) {
        if (p.alive) continue;
        const u16 g = p.gen;
        p = Projectile{};
        p.gen = u16(g + 1);
        p.alive = true;
        p.fromEnemy = 1;
        p.owner = 255;
        p.src = src;
        p.x = p.px = x, p.y = p.py = y;
        p.ticks = maxv(4, dist / maxv(1, speed > 0 ? speed : kOne / 2));
        p.vx = dirX(ang, dist) / p.ticks;
        p.vy = dirY(ang, dist) / p.ticks;
        p.damage = dmg;
        p.radius = radius;
        return;
    }
}

void World::turnPillars(u16 by, bool random) {
    for (Enemy& e : e_) {
        if (e.state == EState::Dead || c_->enemies[e.kind].turnPerDamage <= 0) continue;
        const u16 step = c_->enemies[e.kind].turnStep;
        e.yaw = random ? u16(e.yaw - step * hzRng_.range(1, 7)) : u16(e.yaw - by);
        emit({Ev::Attack, 255, u8(Atk::Reflect), u8(e.kind), e.x, e.y, 0, 0, 0, e.yaw, u16(&e - e_)});
    }
}

void World::facetBeam(int i, u16 toTarget) {
    Enemy& e = e_[i];
    const EnemyDef& d = c_->enemies[e.kind];
    if (e.state == EState::Stunned || e.state == EState::Arriving || e.open > 0) return;  // struck: off while it is open
    const AttackDef* bm = nullptr;
    for (int k = 0; k < d.attackCount; ++k)
        if (d.attacks[k].verb == Atk::Beam && d.attacks[k].endless) bm = &d.attacks[k];
    if (!bm) return;
    int ph = 0;
    for (int k = 0; k < d.phaseCount; ++k)
        if (i64(e.health) * 256 <= i64(e.maxHealth) * d.phaseBelowQ8[k]) ph = k;
    e.yaw = turnToward(e.yaw, toTarget, d.phaseSweep[ph] > 0 ? d.phaseSweep[ph] : bm->sweep);
    if (d.pillarTurnEvery[ph] > 0 && fightTicks_ % d.pillarTurnEvery[ph] == 0) turnPillars(degToA(45), false);
    const int beams = maxv(1, int(d.phaseBeams[ph]));
    const i32 step = degToA(60);  // the beams 60 degrees apart (bosses.json: "splits in two, 60 degrees apart")
    const bool hurt = tick_ % 6 == 0;
    for (int b = 0; b < beams; ++b) {
        const u16 ang = u16(i32(e.yaw) + (b * 2 - (beams - 1)) * step / 2);
        BeamSeg seg[8];
        bool self = false;
        const int n = traceBeam(e.x, e.y, ang, bm->range, bm->bounces, i, true, seg, 8, &self);
        if (hurt)
            for (int s = 0; s < cfg_.players; ++s) {
                const Player& p = p_[s];
                if (p.state != PState::Standing) continue;
                for (int k = 0; k < n; ++k)
                    if (segDist2(seg[k].x0, seg[k].y0, seg[k].x1, seg[k].y1, p.x, p.y) <= sq64(bm->width / 2 + c_->t.heroRadius)) {
                        hurtPlayer(s, i32(i64(bm->dps / 10) * e.damageQ8 / 256), seg[k].x0, seg[k].y0);
                        break;
                    }
            }
        if (self) {
            // its own beam found its eye: selfDamageShare of its health, the beam off, open stunTicks; then every pillar
            // turns to a new facing (when `open` runs out: enemies.cpp)
            damageEnemy(i, maxv(kHp, i32(i64(e.maxHealth) * d.selfShareQ8 / 256)), -1, Status::None, e.x, e.y, 0, false, true);
            if (e.state == EState::Dead) return;
            e.state = EState::Stunned;
            e.timer = maxv(1, d.stunTicks);
            e.open = e.timer;
            emit({Ev::Attack, 255, u8(Atk::Slam), u8(e.kind), e.x, e.y, 0, 0, e.radius * 2, e.yaw, u16(i)});
            return;
        }
    }
}

void World::breakBlockerAt(i32 x, i32 y, i32 r) {
    for (int b = 0; b < a_->blockerCount && b < 64; ++b) {
        const ArenaDef::Blocker& bl = a_->blockers[b];
        if (((blockerOff_ >> b) & 1) || !within(bl.x, bl.y, x, y, r)) continue;
        setBlocker(b, true);
    }
}

void World::setBlocker(int b, bool off) {
    if (b < 0 || b >= a_->blockerCount || b >= 64 || (((blockerOff_ >> b) & 1) != 0) == off) return;
    if (off) blockerOff_ |= u64(1) << b;
    else blockerOff_ &= ~(u64(1) << b);
    // the flow fields' cells under it, open or solid again
    const ArenaDef::Blocker& bl = a_->blockers[b];
    const i32 reach = maxv(bl.a, bl.b) + kOne;
    for (i32 cy = (bl.y - reach - flowY0_) / kCell; cy <= (bl.y + reach - flowY0_) / kCell; ++cy)
        for (i32 cx = (bl.x - reach - flowX0_) / kCell; cx <= (bl.x + reach - flowX0_) / kCell; ++cx) {
            if (cx < 0 || cy < 0 || cx >= kFlowW || cy >= kFlowH) continue;
            const i32 px = flowX0_ + cx * kCell + kCell / 2, py = flowY0_ + cy * kCell + kCell / 2;
            const bool out = px > a_->sizeX / 2 - kOne || py > a_->sizeY / 2 - kOne || px < -a_->sizeX / 2 + kOne || py < -a_->sizeY / 2 + kOne;
            solid_[cy * kFlowW + cx] = out || blocked(px, py, kOne / 4) ? 1 : 0;
        }
}

bool World::inBlocker(int b, i32 x, i32 y, i32 r) const {
    const ArenaDef::Blocker& bl = a_->blockers[b];
    if (!bl.box) return within(x, y, bl.x, bl.y, bl.a + r);
    const i32 dx = x - bl.x, dy = y - bl.y;
    const i32 lx = i32((i64(dx) * cosA(bl.yaw) + i64(dy) * sinA(bl.yaw)) >> 14);
    const i32 ly = i32((-i64(dx) * sinA(bl.yaw) + i64(dy) * cosA(bl.yaw)) >> 14);
    return lx > -bl.a / 2 - r && lx < bl.a / 2 + r && ly > -bl.b / 2 - r && ly < bl.b / 2 + r;
}

int World::freeZones() const {
    int n = 0;
    for (const Zone& z : z_) n += z.kind == ZoneKind::None;
    return n;
}

}  // namespace sq::sim
