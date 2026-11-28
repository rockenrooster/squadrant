// An arena's hazards (CONTENT 2; the rows are each arena's `hazards`, packed by tools/content.py as hazard/<arena>).
// Ground hazards (slow, slick) live in the ground grid and are read by the heroes' and enemies' moves; the clocked ones
// (crushers, vents, magnets, falling rocks) run on the contract's clock, so a co-op client's view follows contractTicks();
// the ones with a state of their own (thin ice, puff caps) show in hazardMask(). Deep water is the arena's low blockers;
// the dark and the storms are the view's; spore pods (`cloud`, named by mesh) wait for shootable props.
#include "sim/world.h"

namespace sq::sim {

namespace {
// PLACEHOLDER: numbers the rows leave out (the planner's to set): thin ice cracks for 1 s and stays open 10 s (the note's
// "a hole for 10 s"); a lit puff cap pops after 0.25 s, the next in the chain 0.25 s later; a falling rock every 6 s on a
// 1.5 s red disc of 1.6 m, 25 damage, aimed at a hero in the region half the time
constexpr i32 kCrackTicks = 60, kHoleTicks = 600, kFuseTicks = 15, kCapRadius = kOne * 3 / 4;
constexpr i32 kRockEvery = 360, kRockWarn = 90, kRockRadius = kOne * 8 / 5, kRockDamage = 25 * kHp;
}  // namespace

const HazardDef* World::groundHazard(i32 x, i32 y) const {
    if (!a_->ground) return nullptr;
    const i32 ux = x + a_->sizeX / 2, uy = y + a_->sizeY / 2;
    if (ux < 0 || uy < 0) return nullptr;
    const i32 cx = ux / kCell, cy = uy / kCell;
    if (cx >= a_->groundW || cy >= a_->groundH) return nullptr;
    const int v = a_->ground[cy * a_->groundW + cx];
    return v > 0 && v <= a_->hazardCount ? &a_->hazards[v - 1] : nullptr;
}

namespace {
// a hazard's shape: a box h.a along x by h.b (when h.b is set), else a disc of h.a
bool insideShape(const HazardDef& h, i32 x, i32 y, i32 pad) {
    if (h.b <= 0) return within(x, y, h.x, h.y, h.a + pad);
    const i32 dx = x - h.x, dy = y - h.y;
    return (dx < 0 ? -dx : dx) <= h.a / 2 + pad && (dy < 0 ? -dy : dy) <= h.b / 2 + pad;
}
}  // namespace

bool World::inFire(i32 x, i32 y) const {
    for (int i = 0; i < a_->hazardCount; ++i) {
        const HazardDef& h = a_->hazards[i];
        if (h.kind == u8(Hz::Lava) && insideShape(h, x, y, 0)) return true;
        if (h.kind == u8(Hz::FlameStack) && ((hzMask_ >> i) & 1) && within(x, y, h.x, h.y, h.a)) return true;
    }
    return false;
}

i32 World::groundSpeedQ8(i32 x, i32 y) const {
    const HazardDef* g = groundHazard(x, y);
    if (g && g->kind == u8(Hz::SlowGround)) return g->valueQ8;
    // a patch with a place (world 7's razor grass: x, y, radius) rather than a splat `where`
    for (int i = 0; i < a_->hazardCount; ++i) {
        const HazardDef& h = a_->hazards[i];
        if (h.kind == u8(Hz::SlowGround) && h.a > 0 && h.valueQ8 > 0 && within(x, y, h.x, h.y, h.a)) return h.valueQ8;
    }
    return 256;
}

int World::bossStage() const {
    for (const Enemy& e : e_) {
        if (e.state == EState::Dead) continue;
        const EnemyDef& d = c_->enemies[e.kind];
        if (!d.isThen) continue;
        int ph = 0;
        for (int k = 0; k < d.phaseCount; ++k)
            if (i64(e.health) * 256 <= i64(e.maxHealth) * d.phaseBelowQ8[k]) ph = k;
        return 1 + ph;
    }
    return 0;
}

i32 World::lowGravityQ8(i32 x, i32 y) const {
    // a `low-gravity` row: its splat `where` (the ground grid) or its place (x, y, radius), once its stage has come
    const HazardDef* g = groundHazard(x, y);
    if (g && g->kind == u8(Hz::LowGravity) && g->stage <= stage_) return maxv(1, g->valueQ8);
    for (int i = 0; i < a_->hazardCount; ++i) {
        const HazardDef& h = a_->hazards[i];
        if (h.kind == u8(Hz::LowGravity) && h.a > 0 && h.stage <= stage_ && insideShape(h, x, y, 0)) return maxv(1, h.valueQ8);
    }
    return 0;
}

void World::turretHit(int h, i32 dmg, int seat) {
    // world 10: shots on a turret's post (its panel) add up; at its `health` (times the health scale) it turns to the squad
    // for `lasts`; shots meanwhile do nothing more
    const HazardDef& hz = a_->hazards[h];
    HzState& st = hz_[h];
    if (((hzMask_ >> h) & 1) || hz.stage > stage_) return;
    st.x += dmg;
    if (i64(st.x) * 256 < i64(maxv(kHp, hz.valueQ8 * kHp / 256)) * healthScaleQ8()) return;
    hzMask_ |= 1u << h;
    st.t = maxv(1, hz.lasts);
    st.seat = i8(seat >= 0 && seat < cfg_.players ? seat : -1);
    emit({Ev::Hazard, u8(st.seat < 0 ? 255 : st.seat), 1, hz.kind, hz.x, hz.y, 0, 0, hz.a, 0, u16(h)});
}

void World::initHazards() {
    hzRng_.seed(cfg_.seed, 4);
    hzMask_ = 0;
    int seen[32] = {}, total[32] = {};
    for (int i = 0; i < a_->hazardCount; ++i) ++total[a_->hazards[i].kind & 31];
    for (HzState& st : hz_) st = HzState{0, 0, 0, 0, 0, 0, -1};
    for (int i = 0; i < a_->hazardCount; ++i) {
        const HazardDef& h = a_->hazards[i];
        const int k = h.kind & 31;
        // several of a kind on one clock take turns (magnets half a cycle apart, the planner's; crushers and rocks ours),
        // vents all together; a row's phaseSeconds puts it at that time in its cycle
        const i32 cycle = h.kind == u8(Hz::Magnet) ? h.lasts + h.off : h.kind == u8(Hz::FallingProp) ? kRockEvery : h.every;
        hz_[i].offset = h.kind == u8(Hz::Vent) ? 0 : cycle * seen[k] / maxv(1, total[k]);
        ++seen[k];
        if (h.phase >= 0 && cycle > 0) hz_[i].offset = ((cycle - h.phase) % cycle + cycle) % cycle;  // phaseSeconds: off at that time
        if (h.kind == u8(Hz::BreakableWall) || h.kind == u8(Hz::ExplodingProp)) hz_[i].t = maxv(kHp, h.valueQ8 * kHp / 256);  // its health (hp)
        hz_[i].blocker = -1;
        if (h.kind == u8(Hz::BreakableWall) || h.kind == u8(Hz::Turret)) {  // a pane's or a post's blocker: the one at its middle
            for (int b = 0; b < a_->blockerCount && b < 64; ++b)
                if (within(a_->blockers[b].x, a_->blockers[b].y, h.x, h.y, kOne / 4)) hz_[i].blocker = i8(b);
            if (h.kind == u8(Hz::Turret)) hz_[i].y = 16384;  // its aim: up the screen
        }
        if (h.kind == u8(Hz::RhythmDoor)) {  // a sphincter (world 9): its blocker is the one whose middle is the door's, shut or not
            for (int b = 0; b < a_->blockerCount && b < 64; ++b)  // by the clock at the fight's first tick
                if (within(a_->blockers[b].x, a_->blockers[b].y, h.x, h.y, kOne / 4)) hz_[i].blocker = i8(b);
            const bool shut = h.every > 0 && hz_[i].offset % h.every < h.lasts;
            if (shut) hzMask_ |= 1u << i;
            setBlocker(hz_[i].blocker, !shut);
        }
    }
}

void World::hitProp(int h, i32 dmg, int seat) {
    // shard cover (world 7) or a live car (world 8) takes damage; at none it breaks: its prop and blocker go, and it
    // shatters or goes up (the next tick: tickEnemies' shatters, which hit the props round it in turn)
    const HazardDef& hz = a_->hazards[h];
    if ((hzMask_ >> h) & 1) return;
    hz_[h].t -= dmg;
    if (hz_[h].t > 0) return;
    hzMask_ |= 1u << h;
    if (hz.flags & 128) {  // world 10: a window: its pane goes, and the room vents through the hole for `lasts` (tickHazards)
        setBlocker(hz_[h].blocker, true);
        hz_[h].x = maxv(1, hz.lasts);
        hz_[h].seat = i8(seat >= 0 && seat < cfg_.players ? seat : -1);
    } else {
        breakBlockerAt(hz.x, hz.y, hz.a + kOne / 4);
    }
    emit({Ev::Hazard, u8(seat < 0 || seat > 3 ? 255 : seat), 0, hz.kind, hz.x, hz.y, 0, 0, hz.chain, 0, u16(h)});
    if (hz.chain > 0 && shatterCount_ < 32) shatter_[shatterCount_++] = {hz.x, hz.y, hz.chain, hz.damage, seat < 0 || seat > 3 ? -1 : seat};
    // a cocoon (world 9): split open, it held teeth (`count` of the world's Skitters, in `share` of them) or scrap (`amount`)
    if (hz.count > 0 && c_->toothKind >= 0 && hzRng_.range(0, 255) < hz.shareQ8) {
        for (int k = 0; k < hz.count; ++k) {
            const u16 a = u16(k * 65536 / hz.count + hzRng_.range(0, 9000));
            const int j = spawnEnemy(c_->toothKind, hz.x + dirX(a, hz.a), hz.y + dirY(a, hz.a), 0, false, 1);
            if (j >= 0) e_[j].timer = 1;
        }
    } else if (hz.amount > 0) {
        giveScrap(-1, hz.amount, hz.x, hz.y);
    }
}

void World::lightPuffCap(int i, int seat, i32 fuse) {
    HzState& st = hz_[i];
    if ((hzMask_ >> i) & 1 || st.t > 0) return;
    st.t = fuse;
    st.seat = i8(seat);
}

void World::tickHazards() {
    const Tuning& t = c_->t;
    auto telegraph = [&](Telegraph tele, i32 x, i32 y, i32 r, i32 ticks) -> Zone* {
        const int zi = addZone(ZoneKind::Telegraph);
        if (zi < 0) return nullptr;
        Zone& z = z_[zi];
        z.owner = 255, z.source = -3, z.tele = tele;
        z.x = x, z.y = y, z.radius = r;
        z.ticks = z.total = maxv(1, ticks);
        return &z;
    };
    for (int s = 0; s < cfg_.players; ++s) p_[s].inLava = 0;  // (the lava rows set it again)
    stage_ = bossStage();
    for (int i = 0; i < a_->hazardCount; ++i) {
        const HazardDef& h = a_->hazards[i];
        HzState& st = hz_[i];
        const u32 bit = 1u << i;
        switch (Hz(h.kind)) {
            case Hz::LaserGrid: {
                // world 10: a laser grid across a way (a box w by d): on `lasts` of every `every` (several take turns), a flicker
                // `warn` before; on, a hero in it (not dashing) takes `damage`, and again each half second; the tower's own
                // security walks through it. Off until its stage comes
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                const bool staged = h.stage <= stage_;
                if (staged && h.warn > 0 && at == every - h.warn) emit({Ev::Hazard, 255, 5, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                const bool on = staged && at < h.lasts;
                if (on != ((hzMask_ & bit) != 0)) {
                    hzMask_ ^= bit;
                    emit({Ev::Hazard, 255, u8(on ? 1 : 2), h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                }
                u8 in = 0;
                for (int s = 0; on && s < cfg_.players; ++s) {
                    const Player& p = p_[s];
                    if (p.state != PState::Standing || p.dashTicks > 0 || !insideShape(h, p.x, p.y, t.heroRadius)) continue;
                    in = u8(in | (1 << s));
                    if (!((st.inside >> s) & 1) || fightTicks_ % 30 == 0) {
                        hurtPlayer(s, h.damage, p.x, p.y);
                        emit({Ev::Hazard, u8(s), 0, h.kind, p.x, p.y, 0, 0, h.a, 0, u16(i)});
                    }
                }
                st.inside = in;
                break;
            }
            case Hz::Turret: {
                // world 10: a turret on a post (radius: its reach): it turns toward the nearest hero in reach with a clear line
                // (90 a second) and once on line fires a shot of `damage` every `every`; turned by shots on its post
                // (turretHit) it fires at the nearest enemy instead, for `lasts`, then turns back. Still until its stage comes
                if (h.stage > stage_) break;
                const bool turned = (hzMask_ & bit) != 0;
                if (turned && --st.t <= 0) {
                    hzMask_ &= ~bit;
                    st.x = 0;
                    emit({Ev::Hazard, 255, 2, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                    break;
                }
                i32 tx = 0, ty = 0;
                int tgt = -1;
                i64 best = sq64(h.a) + 1;
                auto clear = [&](i32 x, i32 y) {
                    BeamSeg seg[1];
                    const u16 a = atan2A(y - h.y, x - h.x);
                    const i32 d = length(x - h.x, y - h.y);
                    return traceBeam(h.x + dirX(a, h.b + kOne / 4), h.y + dirY(a, h.b + kOne / 4), a, d, 0, -1, false, seg, 1, nullptr) > 0 &&
                           within(seg[0].x1, seg[0].y1, x, y, kOne);
                };
                if (!turned) {
                    for (int s = 0; s < cfg_.players; ++s) {
                        const Player& p = p_[s];
                        const i64 d2 = dist2(p.x, p.y, h.x, h.y);
                        if (p.state != PState::Standing || d2 >= best || !clear(p.x, p.y)) continue;
                        best = d2, tgt = s, tx = p.x, ty = p.y;
                    }
                } else {
                    for (int e = 0; e < kMaxEnemies; ++e) {
                        const Enemy& en = e_[e];
                        if (en.state == EState::Dead || en.state == EState::Arriving || en.z > kOne * 2 || en.guarded) continue;
                        const i64 d2 = dist2(en.x, en.y, h.x, h.y);
                        if (d2 >= best || !clear(en.x, en.y)) continue;
                        best = d2, tgt = e, tx = en.x, ty = en.y;
                    }
                }
                if (tgt < 0) break;
                const u16 want = atan2A(ty - h.y, tx - h.x);
                const u16 aim = turnToward(u16(st.y), want, i32(65536 / 4 / kTicksPerSecond));
                st.y = aim;
                const i32 off = angleDiff(aim, want);
                if ((off < 0 ? -off : off) > 1100 || (fightTicks_ + st.offset) % maxv(1, h.every) != 0) break;
                const i32 mx = h.x + dirX(aim, h.b + kOne / 2), my = h.y + dirY(aim, h.b + kOne / 2);
                if (!turned) {
                    enemyShot(-1, mx, my, aim, h.a, kOne / 3, h.damage, kOne / 4);
                    emit({Ev::Hazard, 255, 0, h.kind, mx, my, tx, ty, h.a, aim, u16(i)});
                } else {
                    emit({Ev::Bolt, u8(st.seat < 0 ? 255 : st.seat), 0, 0, mx, my, tx, ty});
                    damageEnemy(tgt, maxv(1, i32(i64(h.damage) * healthScaleQ8() / 256)), st.seat, Status::None, mx, my, 0, false, false);
                }
                break;
            }
            case Hz::BreakableWall: {
                // world 10: a window (flags 128). Its stage come, it breaks by itself (the craft shoots it out). Broken, the room
                // vents through the hole for `lasts`: heroes within `reach` are drawn to it at up to `pull` (one at the hole holds
                // the frame: `damage`, and is thrown back in each half second), small enemies half again as fast (at the hole they
                // are gone), large ones at half; then the emergency glazing seals it, whole again
                if (!(h.flags & 128)) break;
                if (h.stage > 0 && stage_ >= h.stage && !(st.steps & 1)) {
                    st.steps |= 1;
                    if (!(hzMask_ & bit)) hitProp(i, st.t + kHp, -1);
                }
                if (!(hzMask_ & bit)) break;
                if (st.x > 0 && --st.x == 0) {
                    hzMask_ &= ~bit;
                    setBlocker(st.blocker, false);
                    st.t = maxv(kHp, h.valueQ8 * kHp / 256);
                    // whoever stands in the new pane goes in, toward the middle of the floor (never out past it)
                    const u16 in = atan2A(-h.y, -h.x);
                    for (int s = 0; s < cfg_.players; ++s)
                        if (st.blocker >= 0 && inBlocker(st.blocker, p_[s].x, p_[s].y, t.heroRadius))
                            p_[s].x = h.x + dirX(in, kOne + t.heroRadius), p_[s].y = h.y + dirY(in, kOne + t.heroRadius), pushOut(p_[s].x, p_[s].y, t.heroRadius);
                    for (Enemy& en : e_)
                        if (en.state != EState::Dead && st.blocker >= 0 && inBlocker(st.blocker, en.x, en.y, en.radius))
                            en.x = h.x + dirX(in, kOne + en.radius), en.y = h.y + dirY(in, kOne + en.radius), pushOut(en.x, en.y, en.radius);
                    emit({Ev::Hazard, 255, 2, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                    break;
                }
                const i32 reach = maxv(kOne, h.reach);
                const u16 inward = atan2A(-h.y, -h.x);
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || p.dashTicks > 0) continue;
                    const i32 d = length(h.x - p.x, h.y - p.y);
                    if (d >= reach) continue;
                    if (d < kOne * 3 / 2) {
                        if (fightTicks_ % 30 == 0) {
                            hurtPlayer(s, h.damage, h.x, h.y);
                            p.x += dirX(inward, kOne * 2), p.y += dirY(inward, kOne * 2);
                            pushOut(p.x, p.y, t.heroRadius);
                        }
                        continue;
                    }
                    const i32 v = i32(i64(h.pull) * (reach - d) / reach) + h.pull / 4;
                    p.x += i32(i64(h.x - p.x) * v / d), p.y += i32(i64(h.y - p.y) * v / d);
                    pushOut(p.x, p.y, t.heroRadius);
                }
                for (int e = 0; e < kMaxEnemies; ++e) {
                    Enemy& en = e_[e];
                    if (en.state == EState::Dead || en.state == EState::Arriving || c_->enemies[en.kind].healthBar || en.mark == 2 || c_->enemies[en.kind].speed == 0)
                        continue;  // (nor the rooted: a director's pod stays put)
                    const i32 d = length(h.x - en.x, h.y - en.y);
                    if (d >= reach) continue;
                    const bool large = c_->enemies[en.kind].large;
                    if (!large && d < kOne * 3 / 2) {  // out into the dark (a hazard's kill: it lights nothing)
                        killEnemy(e, st.seat, h.x - en.x, h.y - en.y, false);
                        continue;
                    }
                    const i32 v = (i32(i64(h.pull) * (reach - d) / reach) + h.pull / 4) * (large ? 1 : 3) / 2 / (large ? 2 : 1);
                    en.x += i32(i64(h.x - en.x) * v / maxv(1, d)), en.y += i32(i64(h.y - en.y) * v / maxv(1, d));
                    pushOut(en.x, en.y, en.radius, en.z > 0);
                }
                break;
            }
            case Hz::SlowGround: {
                // a patch with a place and a `damage` (razor grass): that much a second to anything walking in it (its
                // slow is groundSpeedQ8's)
                if (h.a <= 0 || h.damage <= 0 || tick_ % 6 != 0) break;
                for (int s = 0; s < cfg_.players; ++s)
                    if (p_[s].state == PState::Standing && p_[s].dashTicks == 0 && within(p_[s].x, p_[s].y, h.x, h.y, h.a))
                        hurtPlayer(s, h.damage / 10, h.x, h.y);
                for (int e = 0; e < kMaxEnemies; ++e)
                    if (e_[e].state != EState::Dead && e_[e].state != EState::Arriving && e_[e].z == 0 && within(e_[e].x, e_[e].y, h.x, h.y, h.a))
                        damageEnemy(e, h.damage / 10, -1, Status::None, h.x, h.y, 0, false, true);
                break;
            }
            case Hz::FallingSign: {
                // a live sign (world 8): on its clock (phaseSeconds) a red disc warnSeconds ahead, then it comes down:
                // `damage` to heroes under it, the same to enemies. PLACEHOLDER: it comes down again each cycle (no
                // fallen-sign prop yet)
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                if (h.warn > 0 && at == every - h.warn) telegraph(Telegraph::Disc, h.x, h.y, h.a, h.warn);
                if (at != 0 || fightTicks_ < h.warn) break;
                emit({Ev::Hazard, 255, 0, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                for (int s = 0; s < cfg_.players; ++s)
                    if (within(p_[s].x, p_[s].y, h.x, h.y, h.a + t.heroRadius)) hurtPlayer(s, h.damage, h.x, h.y);
                blast(h.x, h.y, h.a, h.damage, 0, kOne, -1, false, 0);
                break;
            }
            case Hz::Gust: {
                // a gust down the canyon: a warning warnSeconds ahead (the view), then for lastsSeconds shots bend toward
                // downwind (bendDegrees over half a second of flight) and the light things slide: small enemies, pickups
                // at pushLight m/s, heroes at the row's pushHeroes. PLACEHOLDER: no lee behind a fin yet
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                if (h.warn > 0 && at == every - h.warn) emit({Ev::Hazard, 255, 5, h.kind, h.x, h.y, 0, 0, 0, 0, u16(i)});
                const bool on = at < h.lasts;
                if (on != ((hzMask_ & bit) != 0)) {
                    hzMask_ ^= bit;
                    emit({Ev::Hazard, 255, u8(on ? 1 : 2), h.kind, h.x, h.y, 0, 0, 0, 0, u16(i)});
                }
                if (!on) break;
                const bool alongY = h.region == 2 || h.region == -2;
                const u16 way = alongY ? u16(h.region > 0 ? 16384 : 49152) : u16(h.region < 0 ? 32768 : 0);
                const i32 bendStep = i32(i64(h.chain) * 65536 / 360 / kOne / 30);  // degrees in `chain`, over 30 ticks
                if (h.flags & 2)
                    for (Projectile& pr : pr_) {
                        if (!pr.alive || pr.speed <= 0) continue;
                        const u16 a = turnToward(atan2A(pr.vy, pr.vx), way, maxv(1, bendStep));
                        pr.vx = dirX(a, pr.speed), pr.vy = dirY(a, pr.speed);
                    }
                const i32 light = i32(i64(h.valueQ8) * kOne / 256 / kTicksPerSecond), heroes = i32(i64(h.damage) * kOne / kHp / kTicksPerSecond);
                for (Enemy& en : e_)
                    if (en.state != EState::Dead && en.state != EState::Arriving && en.z == 0 && !c_->enemies[en.kind].large) {
                        en.x += dirX(way, light), en.y += dirY(way, light);
                        pushOut(en.x, en.y, en.radius);
                    }
                for (Pickup& pk : pk_)
                    if (pk.kind != PickKind::None) pk.x += dirX(way, light), pk.y += dirY(way, light);
                if (heroes > 0)
                    for (int s = 0; s < cfg_.players; ++s) {
                        Player& p = p_[s];
                        if (p.state != PState::Standing || p.dashTicks > 0) continue;
                        p.x += dirX(way, heroes), p.y += dirY(way, heroes);
                        pushOut(p.x, p.y, t.heroRadius);
                    }
                break;
            }
            case Hz::Acid: {
                // acid (world 9): `damage` a second to a hero on it (a dash skims it), corroded while there and for the status's
                // time after; the brood is of the hive and walks it unhurt (heroes only), anything else takes it as a hero would
                if (tick_ % 6 != 0) break;
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || p.dashTicks > 0 || groundHazard(p.x, p.y) != &h) continue;
                    hurtPlayer(s, h.damage / 10, p.x, p.y);
                    if (h.flags & 32) p.corrode = maxv(p.corrode, t.acidTicks);
                }
                if (!(h.flags & 64))
                    for (int e = 0; e < kMaxEnemies; ++e)
                        if (e_[e].state != EState::Dead && e_[e].state != EState::Arriving && e_[e].z == 0 && groundHazard(e_[e].x, e_[e].y) == &h)
                            damageEnemy(e, h.damage / 10, -1, Status::Acid, e_[e].x, e_[e].y, 0, false, true);
                break;
            }
            case Hz::RhythmDoor: {
                // a sphincter door (world 9): shut `lasts` of every `every`, on the heart's beat; it twitches `warn` before it shuts
                // (the view); a hero in it as it shuts is pushed out and takes `damage`; the brood is only pushed
                if (st.blocker < 0) break;
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                if (h.warn > 0 && at == every - h.warn) emit({Ev::Hazard, 255, 5, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                const bool shut = at < h.lasts;
                if (shut == ((hzMask_ & bit) != 0)) break;
                hzMask_ ^= bit;
                setBlocker(st.blocker, !shut);
                emit({Ev::Hazard, 255, u8(shut ? 1 : 2), h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                if (!shut) break;
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if ((p.state != PState::Standing && p.state != PState::Down) || !inBlocker(st.blocker, p.x, p.y, t.heroRadius)) continue;
                    if (p.state == PState::Standing) hurtPlayer(s, h.damage, h.x, h.y);
                    pushOut(p.x, p.y, t.heroRadius);
                }
                for (Enemy& en : e_)
                    if (en.state != EState::Dead && en.z <= 0 && inBlocker(st.blocker, en.x, en.y, en.radius)) pushOut(en.x, en.y, en.radius);
                break;
            }
            case Hz::DropEgg: {
                // the roof lets an egg go (world 9): every `every` a red disc by a standing hero (in the row's region, when it
                // names one) for `warn`; then `damage` under it, and the world's Egg Cluster where it fell, hatching `count`
                // after `lasts` unless it is broken first
                const i32 every = maxv(1, h.every), warn = maxv(1, h.warn), r = h.a > 0 ? h.a : kOne;
                if (st.t > 0) {
                    if (--st.t > 0) break;
                    emit({Ev::Hazard, 255, 0, h.kind, st.x, st.y, 0, 0, r, 0, u16(i)});
                    for (int s = 0; s < cfg_.players; ++s)
                        if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, st.x, st.y, r + t.heroRadius)) hurtPlayer(s, h.damage, st.x, st.y);
                    if (c_->eggKind < 0) break;
                    i32 x = st.x, y = st.y;
                    pushOut(x, y, c_->enemies[c_->eggKind].radius);
                    const int j = spawnEnemy(c_->eggKind, x, y, 0, false, 1);
                    if (j >= 0) {
                        Enemy& eg = e_[j];
                        eg.timer = 1;
                        eg.hatchIn = eg.hatchTotal = h.lasts > 0 ? h.lasts : c_->enemies[c_->eggKind].hatchTicks;
                        eg.hatchCount = h.count > 0 ? h.count : c_->enemies[c_->eggKind].hatchCount;
                    }
                    break;
                }
                if ((fightTicks_ + st.offset) % every != 0) break;
                const bool alongY = h.region == 2 || h.region == -2;
                int pick = -1;
                for (int tries = 0; tries < 4 && pick < 0; ++tries) {
                    const int s = hzRng_.range(0, cfg_.players - 1);
                    if (p_[s].state != PState::Standing) continue;
                    const i32 v = alongY ? p_[s].y : p_[s].x;
                    if (h.region == 0 || (h.region > 0 ? v > h.chain : v < h.chain)) pick = s;
                }
                if (pick < 0) break;
                i32 x = p_[pick].x + hzRng_.range(-kOne * 3 / 2, kOne * 3 / 2), y = p_[pick].y + hzRng_.range(-kOne * 3 / 2, kOne * 3 / 2);
                pushOut(x, y, r);
                st.x = x, st.y = y, st.t = warn;
                telegraph(Telegraph::Disc, x, y, r, warn);
                break;
            }
            case Hz::Lava: {
                // molten metal: `damage` a second to anything in it; its lip is a low blocker, so only a push, a pull or a
                // belt puts a hero in, and the lips do not hold a hero in it till it is out
                const bool hurt = tick_ % 6 == 0;
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || !insideShape(h, p.x, p.y, 0)) continue;
                    p.inLava = 1;
                    if (hurt) hurtPlayer(s, h.damage / 10, p.x, p.y);
                }
                if (hurt)
                    for (int e = 0; e < kMaxEnemies; ++e)
                        if (e_[e].state != EState::Dead && e_[e].state != EState::Arriving && e_[e].z == 0 && insideShape(h, e_[e].x, e_[e].y, 0))
                            damageEnemy(e, h.damage / 10, -1, Status::None, e_[e].x, e_[e].y, 0, false, true);
                break;
            }
            case Hz::Conveyor: {
                // a belt: carries heroes, enemies, pickups and pools along it at `speed` (heroes over a lip into what is
                // at its end; enemies stop at the lip, PLACEHOLDER)
                const bool alongY = h.region == 2 || h.region == -2;
                const i32 v = i32(i64(h.valueQ8) * kOne / 256 / kTicksPerSecond) * (h.region < 0 ? -1 : 1);
                const i32 vx = alongY ? 0 : v, vy = alongY ? v : 0;
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || p.dashTicks > 0 || !insideShape(h, p.x, p.y, 0)) continue;
                    p.x += vx, p.y += vy;
                    pushOut(p.x, p.y, t.heroRadius, true);
                }
                for (Enemy& en : e_)
                    if (en.state != EState::Dead && en.z == 0 && insideShape(h, en.x, en.y, 0)) en.x += vx, en.y += vy, pushOut(en.x, en.y, en.radius);
                for (Pickup& pk : pk_)
                    if (pk.kind != PickKind::None && insideShape(h, pk.x, pk.y, 0)) pk.x += vx, pk.y += vy;
                for (Zone& z : z_)
                    if (z.kind == ZoneKind::Pool && insideShape(h, z.x, z.y, 0)) z.x += vx, z.y += vy;
                break;
            }
            case Hz::FlameStack: {
                // a stack: a red disc warnSeconds ahead, then lit `lasts`: `damage` a second to heroes, burning enemies
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                if (h.warn > 0 && at == every - h.warn) telegraph(Telegraph::Disc, h.x, h.y, h.a, h.warn);
                const bool lit = at < h.lasts;
                if (lit != ((hzMask_ & bit) != 0)) {
                    hzMask_ ^= bit;
                    emit({Ev::Hazard, 255, u8(lit ? 1 : 2), h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                }
                if (!lit || tick_ % 6 != 0) break;
                for (int s = 0; s < cfg_.players; ++s)
                    if (within(p_[s].x, p_[s].y, h.x, h.y, h.a + t.heroRadius)) hurtPlayer(s, h.damage / 10, h.x, h.y);
                for (int e = 0; e < kMaxEnemies; ++e)
                    if (e_[e].state != EState::Dead && e_[e].state != EState::Arriving && within(e_[e].x, e_[e].y, h.x, h.y, h.a + e_[e].radius))
                        damageEnemy(e, h.damage / 10, -1, Status::Burn, h.x, h.y, 0, false, true);
                break;
            }
            case Hz::Crusher:
            case Hz::Vent: {
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                const bool crusher = h.kind == u8(Hz::Crusher);
                if (h.warn > 0 && at == every - h.warn) {
                    if (crusher) {  // its mouth: a box h.a along x by h.b
                        if (Zone* z = telegraph(Telegraph::Line, h.x - h.a / 2, h.y, 0, h.warn)) z->angle = 0, z->length = h.a, z->width = h.b;
                    } else {
                        telegraph(Telegraph::Disc, h.x, h.y, h.a, h.warn);
                    }
                }
                if (at != 0) break;
                emit({Ev::Hazard, 255, 0, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                for (int s = 0; s < cfg_.players; ++s) {
                    const Player& p = p_[s];
                    const i32 dx = p.x - h.x, dy = p.y - h.y;
                    const bool in = crusher ? (dx < 0 ? -dx : dx) <= h.a / 2 + t.heroRadius && (dy < 0 ? -dy : dy) <= h.b / 2 + t.heroRadius
                                            : within(p.x, p.y, h.x, h.y, h.a + t.heroRadius);
                    if (in) hurtPlayer(s, h.damage, h.x, h.y);
                }
                for (int e = 0; e < kMaxEnemies; ++e) {
                    Enemy& en = e_[e];
                    if (en.state == EState::Dead || en.state == EState::Arriving || en.z > kOne) continue;
                    const bool large = c_->enemies[en.kind].large;
                    if (crusher) {
                        // enemies caught in it die; a large one takes the slam's damage (PLACEHOLDER)
                        const i32 dx = en.x - h.x, dy = en.y - h.y;
                        if ((dx < 0 ? -dx : dx) > h.a / 2 || (dy < 0 ? -dy : dy) > h.b / 2) continue;
                        if (large) damageEnemy(e, h.damage, -1, Status::None, h.x, h.y, 0, false, true);
                        else killEnemy(e, -1, 0, 0, false);
                    } else if ((h.flags & 1) && !large && within(en.x, en.y, h.x, h.y, h.a + en.radius)) {
                        en.state = EState::Stunned;  // lifted: off its feet a second (PLACEHOLDER: no height yet)
                        en.timer = kTicksPerSecond;
                    }
                }
                break;
            }
            case Hz::Magnet: {
                const i32 cycle = maxv(1, h.lasts + h.off);
                const bool on = (fightTicks_ + st.offset) % cycle < h.lasts;
                if (on != ((hzMask_ & bit) != 0)) {
                    hzMask_ ^= bit;
                    emit({Ev::Hazard, 255, u8(on ? 1 : 2), h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                }
                if (!on) break;
                // heroes dragged toward it; bullets bent to it (as the Magnetic affix bends them)
                const i32 pull = i32(i64(h.valueQ8) * kOne / 256 / kTicksPerSecond);
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || !within(p.x, p.y, h.x, h.y, h.a)) continue;
                    const i32 d = length(h.x - p.x, h.y - p.y);
                    if (d <= pull) continue;
                    p.x += i32(i64(h.x - p.x) * pull / d);
                    p.y += i32(i64(h.y - p.y) * pull / d);
                    pushOut(p.x, p.y, t.heroRadius);
                }
                if (h.flags & 2)
                    for (Projectile& pr : pr_) {
                        if (!pr.alive || !within(pr.x, pr.y, h.x, h.y, h.a)) continue;
                        const u16 a = turnToward(atan2A(pr.vy, pr.vx), atan2A(h.y - pr.y, h.x - pr.x), 900);
                        pr.vx = dirX(a, pr.speed);
                        pr.vy = dirY(a, pr.speed);
                    }
                break;
            }
            case Hz::ThinIce: {
                if (hzMask_ & bit) {  // open: cold water nobody stands in, until it freezes over
                    for (int s = 0; s < cfg_.players; ++s)
                        if (p_[s].state == PState::Standing) pushOutOf(p_[s].x, p_[s].y, h.x, h.y, h.a + t.heroRadius);
                    for (Enemy& en : e_)
                        if (en.state != EState::Dead && en.z == 0) pushOutOf(en.x, en.y, h.x, h.y, h.a + en.radius);
                    if (--st.t <= 0) {
                        hzMask_ &= ~bit;
                        st.steps = st.inside = 0;
                        emit({Ev::Hazard, 255, 2, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                    }
                    break;
                }
                if (st.t > 0) {  // cracking: then it breaks under whoever is on it
                    if (--st.t > 0) break;
                    hzMask_ |= bit;
                    st.t = kHoleTicks;
                    emit({Ev::Hazard, 255, 0, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                    for (int s = 0; s < cfg_.players; ++s)
                        if (within(p_[s].x, p_[s].y, h.x, h.y, h.a)) hurtPlayer(s, h.damage, h.x, h.y);
                    for (int e = 0; e < kMaxEnemies; ++e) {  // the small ones in it go under (PLACEHOLDER)
                        const Enemy& en = e_[e];
                        if (en.state != EState::Dead && en.state != EState::Arriving && en.z == 0 && !c_->enemies[en.kind].large &&
                            within(en.x, en.y, h.x, h.y, h.a))
                            killEnemy(e, -1, 0, 0, false);
                    }
                    break;
                }
                // a step: a hero walking onto it
                u8 in = 0;
                for (int s = 0; s < cfg_.players; ++s)
                    if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, h.x, h.y, h.a)) in = u8(in | (1 << s));
                for (int s = 0; s < kMaxPlayers; ++s)
                    if ((in >> s) & 1 && !((st.inside >> s) & 1)) ++st.steps;
                st.inside = in;
                if (st.steps >= maxv(1, h.valueQ8 / 256)) {
                    st.t = kCrackTicks;
                    telegraph(Telegraph::Disc, h.x, h.y, h.a, kCrackTicks);
                    emit({Ev::Hazard, 255, 3, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                }
                break;
            }
            case Hz::ChainExplosive: {
                if (hzMask_ & bit) break;  // spent
                if (st.t > 0) {
                    if (--st.t > 0) break;
                    hzMask_ |= bit;
                    const int seat = st.seat;
                    emit({Ev::Explosion, u8(seat < 0 ? 255 : seat), 3, 0, h.x, h.y, 0, 0, h.a});
                    emit({Ev::Hazard, 255, 0, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                    blast(h.x, h.y, h.a, h.damage, 128, kOne, seat, true, h.damage);
                    for (int j = 0; j < a_->hazardCount; ++j)  // the chain
                        if (j != i && a_->hazards[j].kind == h.kind && within(a_->hazards[j].x, a_->hazards[j].y, h.x, h.y, h.chain))
                            lightPuffCap(j, seat, kFuseTicks);
                    break;
                }
                if (!(h.flags & 4)) break;
                // lit by burn: flame over it, a burning shot into it, a burner's stream across it
                int by = -2;
                for (int zi = 0; zi < kMaxZones && by == -2; ++zi) {
                    const Zone& z = z_[zi];
                    if (z.kind == ZoneKind::Fire && within(z.x, z.y, h.x, h.y, z.radius + kCapRadius)) by = z.owner == 255 ? -1 : z.owner;
                }
                for (Projectile& pr : pr_) {
                    if (by != -2) break;
                    if (!pr.alive || pr.fromEnemy || pr.weapon < 0 || c_->weapons[pr.weapon].status != Status::Burn ||
                        !within(pr.x, pr.y, h.x, h.y, kCapRadius))
                        continue;
                    pr.alive = false;
                    by = pr.owner;
                }
                for (int s = 0; s < cfg_.players && by == -2; ++s) {
                    const Player& p = p_[s];
                    const WeaponState& w = p.slots[p.active];
                    if (!w.firing || w.def < 0) continue;
                    const WeaponDef& d = c_->weapons[w.def];
                    if (d.pattern != Pattern::Spray || d.status != Status::Burn || !within(p.x, p.y, h.x, h.y, d.range + kCapRadius)) continue;
                    const i32 da = angleDiff(p.aim, atan2A(h.y - p.y, h.x - p.x));
                    if ((da < 0 ? -da : da) <= d.cone / 2) by = s;
                }
                if (by != -2) lightPuffCap(i, by, 1);
                break;
            }
            case Hz::HealPool: {
                if (!(h.flags & 8) || tick_ % 6 != 0) break;
                const i32 heal = i32(i64(h.valueQ8) * kHp / 256 / 10);
                for (Enemy& en : e_)
                    if (en.state != EState::Dead && en.health < en.maxHealth && within(en.x, en.y, h.x, h.y, h.a + en.radius))
                        en.health = minv(en.maxHealth, en.health + heal);
                break;
            }
            case Hz::Edge: {
                // over the deck's edge (outside the arena's ellipse): `damage`, and back on the deck just inside it
                if (a_->rx <= 0 || a_->ry <= 0) break;
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing) continue;
                    const i64 qx = i64(p.x) * 1024 / a_->rx, qy = i64(p.y) * 1024 / a_->ry;
                    const i64 r2 = qx * qx + qy * qy;
                    if (r2 <= i64(1024) * 1024) continue;
                    const i64 len = i64(isqrt64(u64(r2)));
                    emit({Ev::Hazard, u8(s), 0, h.kind, p.x, p.y, 0, 0, kOne, 0, u16(i)});
                    p.x = i32(i64(p.x) * 960 / len), p.y = i32(i64(p.y) * 960 / len);
                    p.vx = p.vy = p.dashTicks = 0;
                    pushOut(p.x, p.y, t.heroRadius);
                    hurtPlayer(s, h.damage, 0, 0);
                }
                break;
            }
            case Hz::Lightning: {  // a mast: a red disc warnSeconds ahead, then the strike on whoever is in it
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                if (h.warn > 0 && at == every - h.warn) telegraph(Telegraph::Disc, h.x, h.y, h.a, h.warn);
                if (at != 0) break;
                emit({Ev::Hazard, 255, 0, h.kind, h.x, h.y, 0, 0, h.a, 0, u16(i)});
                for (int s = 0; s < cfg_.players; ++s)
                    if (within(p_[s].x, p_[s].y, h.x, h.y, h.a + t.heroRadius)) hurtPlayer(s, h.damage, h.x, h.y);
                blast(h.x, h.y, h.a, h.damage, 0, 0, -1, false, 0);
                break;
            }
            case Hz::WaveLane: {
                // a wave up the lane (a box h.a across, h.b along, centred on x, y): a red lane warnSeconds ahead, then a
                // band 2 m deep runs its length in `lasts`; a hero it meets takes `damage` and is pushed pushMetres up the
                // lane, an enemy is shoved as far (once a wave each)
                const i32 every = maxv(1, h.every);
                const i32 at = (fightTicks_ + st.offset) % every;
                const bool alongY = h.region == 2 || h.region == -2;
                const i32 sign = h.region < 0 ? -1 : 1;
                const u16 way = alongY ? u16(sign > 0 ? 16384 : 49152) : u16(sign > 0 ? 0 : 32768);
                if (h.warn > 0 && at == every - h.warn)
                    if (Zone* z = telegraph(Telegraph::Line, h.x - dirX(way, h.b / 2), h.y - dirY(way, h.b / 2), 0, h.warn))
                        z->angle = way, z->length = h.b, z->width = h.a;
                if (at == 0) {
                    st.inside = 0;
                    emit({Ev::Hazard, 255, 1, h.kind, h.x, h.y, 0, 0, h.a, way, u16(i)});
                }
                if (at >= maxv(1, h.lasts)) break;
                const i32 front = -h.b / 2 + i32(i64(h.b) * at / maxv(1, h.lasts));  // along the lane from its centre
                const i32 push = i32(i64(h.valueQ8) * kOne / 256);
                const u32 stamp = u32(fightTicks_ - at + 1);
                auto inBand = [&](i32 x, i32 y) {
                    const i32 along = sign * (alongY ? y - h.y : x - h.x), across = alongY ? x - h.x : y - h.y;
                    return (across < 0 ? -across : across) <= h.a / 2 && along <= front && along >= front - kOne * 2;
                };
                for (int s = 0; s < cfg_.players; ++s) {
                    Player& p = p_[s];
                    if (p.state != PState::Standing || ((st.inside >> s) & 1) || !inBand(p.x, p.y)) continue;
                    st.inside = u8(st.inside | (1 << s));
                    hurtPlayer(s, h.damage, p.x - dirX(way, kOne), p.y - dirY(way, kOne));
                    p.x += dirX(way, push), p.y += dirY(way, push);
                    pushOut(p.x, p.y, t.heroRadius);
                }
                for (Enemy& en : e_) {
                    if (en.state == EState::Dead || en.state == EState::Arriving || en.z > kOne || en.waveHit == stamp || !inBand(en.x, en.y))
                        continue;
                    en.waveHit = stamp;
                    if (!c_->enemies[en.kind].large) en.shoveX += dirX(way, push / 4), en.shoveY += dirY(way, push / 4);
                }
                break;
            }
            case Hz::FallingProp: {
                const i32 every = h.every > 0 ? h.every : kRockEvery, warn = h.warn > 0 ? h.warn : kRockWarn;
                const i32 r = h.a > 0 ? h.a : kRockRadius, dmg = h.damage > 0 ? h.damage : kRockDamage;
                if (st.t > 0) {
                    if (--st.t > 0) break;
                    emit({Ev::Hazard, 255, 0, h.kind, st.x, st.y, 0, 0, r, 0, u16(i)});
                    for (int s = 0; s < cfg_.players; ++s)
                        if (within(p_[s].x, p_[s].y, st.x, st.y, r + t.heroRadius)) hurtPlayer(s, dmg, st.x, st.y);
                    blast(st.x, st.y, r, dmg, 128, kOne, -1, false, 0);
                    break;
                }
                if ((fightTicks_ + st.offset) % every != 0) break;
                // the region: "x|y >|< bound"; a spot in it, on a hero standing there half the time
                const bool alongY = h.region == 2 || h.region == -2;
                const i32 hx = a_->sizeX / 2 - kOne * 2, hy = a_->sizeY / 2 - kOne * 2;
                auto inRegion = [&](i32 x, i32 y) {
                    const i32 v = alongY ? y : x;
                    return h.region > 0 ? v > h.chain : v < h.chain;
                };
                i32 x, y;
                if (alongY) x = hzRng_.range(-hx, hx), y = h.region > 0 ? hzRng_.range(h.chain, hy) : hzRng_.range(-hy, h.chain);
                else y = hzRng_.range(-hy, hy), x = h.region > 0 ? hzRng_.range(h.chain, hx) : hzRng_.range(-hx, h.chain);
                if (hzRng_.chance(1, 2)) {
                    const int s = hzRng_.range(0, cfg_.players - 1);
                    if (p_[s].state == PState::Standing && inRegion(p_[s].x, p_[s].y))
                        x = p_[s].x + hzRng_.range(-kOne, kOne), y = p_[s].y + hzRng_.range(-kOne, kOne);
                }
                st.x = x, st.y = y, st.t = warn;
                telegraph(Telegraph::Disc, x, y, r, warn);
                break;
            }
            default: break;
        }
    }
}

}  // namespace sq::sim
