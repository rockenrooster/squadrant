#include "sim/bot.h"

namespace sq::sim {

void Bot::init(int seat, BotPolicy policy, u64 seed) {
    seat_ = seat;
    policy_ = policy;
    rng_.seed(seed, 700 + u64(seat));
    target_ = -1;
    lastButtons_ = 0;
}

Input Bot::think(const World& w) {
    Input in;
    const Player& me = w.player(seat_);
    if (me.state != PState::Standing && me.state != PState::Down) return in;
    const Content& c = w.content();
    const bool careful = policy_ == BotPolicy::Careful, novice = policy_ == BotPolicy::Novice, reckless = policy_ == BotPolicy::Reckless;
    i64 fx = 0, fy = 0;  // the wanted move, as a force

    // enemies: push away from the close ones (less when reckless), count the crowd, pick a target
    int best = -1, crowd = 0, big = -1;
    i64 bestScore = 0x7FFFFFFFFFFFLL;
    const WeaponState& held = me.slots[me.active];
    const i32 range = held.def >= 0 ? maxv(c.weapons[held.def].range, kOne * 6) : kOne * 10;
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = w.enemy(i);
        if (e.state == EState::Dead || e.state == EState::Arriving || e.hidden) continue;  // (a hidden Stalker it cannot see)
        const i32 dx = e.x - me.x, dy = e.y - me.y;
        const i32 d = maxv(kOne / 4, length(dx, dy));
        if (d < kOne * 9) ++crowd;
        const EnemyDef& ed = c.enemies[e.kind];
        if (ed.healthBar || e.elite) big = i;
        const i32 keep = reckless ? kOne * 2 : (careful ? kOne * 6 : kOne * 5);
        if (d < keep) {
            const i64 k = i64(keep - d) * 1024 / d;
            fx -= i64(dx) * k / 256;
            fy -= i64(dy) * k / 256;
        }
        if (ed.turnPerDamage > 0) continue;  // a mirror pillar is not a target (shots only turn it)
        // world 7: Facet's beams follow you round: keep circling it at 10 to 14 m, away from the beam, and dash across one
        // about to land (careful and novice; the novice late)
        if (ed.phaseBeams[0] > 0 && !reckless && e.state != EState::Stunned) {
            const u16 at = atan2A(me.y - e.y, me.x - e.x);
            const i32 off = angleDiff(e.yaw, at), ao = off < 0 ? -off : off;
            const u16 t = u16(at + (off >= 0 ? 16384 : -16384));
            const i32 push = ao < (novice ? 4096 : 9000) ? kOne * 16 : kOne * 6;
            fx += dirX(t, push), fy += dirY(t, push);
            if (d < kOne * 10) fx += dirX(at, kOne * 6), fy += dirY(at, kOne * 6);
            if (d > kOne * 14) fx -= dirX(at, kOne * 4), fy -= dirY(at, kOne * 4);
            if (careful && ao < 1800 && me.dashCharges > 0) in.buttons |= kDash, in.aim = t;
        }
        // the target: near first; swelling Bursters and charging things first of all
        i64 score = d;
        if (!novice && (e.curl > 0 || ed.reflectCount > 0)) {
            // a curled Shardback, a Prism facing you: shots come back; another target first, and round the Prism
            bool back = e.curl > 0;
            if (ed.reflectCount > 0) {
                const i32 off = angleDiff(e.yaw, atan2A(me.y - e.y, me.x - e.x));
                back = back || (off < 0 ? -off : off) <= ed.reflectArc / 2;
                if (back && d < kOne * 14) {  // round it, close in (it turns 60 degrees a second: near, you outrun it)
                    const u16 t = u16(atan2A(dy, dx) + (off >= 0 ? -16384 : 16384));
                    fx += dirX(t, kOne * 9), fy += dirY(t, kOne * 9);
                    if (d > kOne * 4) fx += dx * 2, fy += dy * 2;
                }
            }
            if (back) score += kOne * 14;
        }
        if (e.state == EState::Swelling || e.state == EState::Windup) score -= kOne * 3;
        if (e.mark) score -= kOne * 4;
        if (!novice && (e.open > 0 || (e.state == EState::Stunned && ed.weakQ8 != 256))) score -= kOne * 10;  // lying open
        if (w.hasBeacon() && within(e.x, e.y, w.beaconX(), w.beaconY(), kOne * 5)) score -= kOne * 5;
        if (ed.move == Move::KeepRange) score -= kOne * 2;
        if (e.guarded) score += kOne * 30;                         // the Queen-Regent while guarded: her guards first
        else if (!novice && ed.guardKind >= 0 && e.mark == 2) score -= kOne * 4;  // ... and once they are down, her
        if (!novice && ed.hatchKind >= 0 && e.hatchIn < e.hatchTotal / 2) score -= kOne * 6;  // an egg about to hatch: break it
        if (!novice && e.parry > 0 && ed.parryOnHit) score += kOne * 8;  // a Bladeguard's blades up: another, for now
        if (!novice && ed.litOpen && !e.guarded) score -= kOne * 12;      // world 10: a director's pod while it is open
        if (!novice && ed.auraOf == -3) score -= kOne * 6;                // ... and a Middle Manager first of all
        if (e.kind == w.content().nestKind && w.contract().type == Mission::Nest) score -= kOne * 6;  // NEST: the nests are the job
        if (score < bestScore && d < range + kOne * 2) bestScore = score, best = i;
    }
    // world 10: the target stands in a Legal's dome and this hero does not: in (shots from outside never get through)
    if (best >= 0 && !novice) {
        const Enemy& t = w.enemy(best);
        for (int i = 0; i < kMaxEnemies; ++i) {
            const Enemy& L = w.enemy(i);
            if (L.state == EState::Dead || L.dome <= 0) continue;
            const i32 r = w.content().enemies[L.kind].domeRadius;
            if (!within(t.x, t.y, L.x, L.y, r) || within(me.x, me.y, L.x, L.y, r - kOne)) continue;
            fx += (L.x - me.x) * 2, fy += (L.y - me.y) * 2;
            break;
        }
    }
    // NEST: a nest is shot from its glowing side: round to it (careful)
    if (best >= 0 && !novice && w.contract().type == Mission::Nest && w.enemy(best).kind == w.content().nestKind) {
        const Enemy& n = w.enemy(best);
        fx += (n.x + dirX(n.yaw, kOne * 11) - me.x), fy += (n.y + dirY(n.yaw, kOne * 11) - me.y);  // (11 m off: its brood come out there)
    }
    // HAUL: the hauler moves only with a hero by it: back to it once past 4 m. SALVAGE: to the nearest crate, or with one in
    // its arms to the pod
    if (w.contract().type == Mission::Haul && !within(me.x, me.y, w.beaconX(), w.beaconY(), kOne * 4))
        fx += (w.beaconX() - me.x) * 2, fy += (w.beaconY() - me.y) * 2;
    {  // RUSH: an open gate: through it
        i32 gx, gy, need;
        int gi, kills = 0;
        for (int s = 0; s < w.players(); ++s) kills += w.player(s).kills;
        if (w.rushGate(gx, gy, gi, need) && kills >= need) fx += (gx - me.x) * 2, fy += (gy - me.y) * 2;
    }
    if (w.contract().type == Mission::Salvage) {
        if (me.carrying) {
            fx += (w.arena().podX - me.x) * 3, fy += (w.arena().podY - me.y) * 3;
        } else {
            i64 bc = -1;
            i32 cx = 0, cy = 0;
            for (int k = 0; k < kMaxPickups; ++k) {
                const Pickup& pk = w.pickup(k);
                if (pk.kind != PickKind::Salvage) continue;
                const i64 d2 = dist2(pk.x, pk.y, me.x, me.y);
                if (bc < 0 || d2 < bc) bc = d2, cx = pk.x, cy = pk.y;
            }
            if (bc >= 0) fx += (cx - me.x) * 2, fy += (cy - me.y) * 2;
        }
    }
    // telegraphs: step out of every red shape (careful and novice; the novice late)
    if (!reckless) {
        for (int zi = 0; zi < kMaxZones; ++zi) {
            const Zone& z = w.zone(zi);
            if (z.kind != ZoneKind::Telegraph) continue;
            if (novice && z.ticks > z.total / 2) continue;
            if (z.tele == Telegraph::Disc || z.tele == Telegraph::Ring) {
                const i32 dx = me.x - z.x, dy = me.y - z.y;
                const i32 d = length(dx, dy);
                if (d > z.radius + kOne) continue;
                const u16 a = d > 8 ? atan2A(dy, dx) : u16(rng_.next());
                fx += dirX(a, kOne * 8);
                fy += dirY(a, kOne * 8);
                if (careful && z.ticks < 14 && d < z.radius) in.buttons |= kDash, in.aim = a;
            } else if (z.tele == Telegraph::Line) {
                // the side of the line it is on, then out sideways
                const i32 dx = me.x - z.x, dy = me.y - z.y;
                const i32 along = i32((i64(dx) * cosA(z.angle) + i64(dy) * sinA(z.angle)) >> 14);
                const i32 side = i32((-i64(dx) * sinA(z.angle) + i64(dy) * cosA(z.angle)) >> 14);
                if (along < -kOne || along > z.length + kOne || (side < 0 ? -side : side) > z.width / 2 + kOne) continue;
                const u16 out = u16(z.angle + (side >= 0 ? 16384 : -16384));
                fx += dirX(out, kOne * 10);
                fy += dirY(out, kOne * 10);
                if (careful && z.ticks < 16) in.buttons |= kDash, in.aim = out;
            }
        }
        // pools on the ground
        for (int zi = 0; zi < kMaxZones; ++zi) {
            const Zone& z = w.zone(zi);
            if (z.kind != ZoneKind::Pool || !within(me.x, me.y, z.x, z.y, z.radius + kOne)) continue;
            const u16 a = atan2A(me.y - z.y, me.x - z.x);
            fx += dirX(a, kOne * 4);
            fy += dirY(a, kOne * 4);
        }
    }
    // pickups: scrap, and health when hurt, ammunition when the heavy is low, power-ups and crates
    int pick = -1;
    i64 pickD = sq64(kOne * (careful ? 9 : 5));
    for (int i = 0; i < kMaxPickups; ++i) {
        const Pickup& p = w.pickup(i);
        if (p.kind == PickKind::None) continue;
        if (p.kind == PickKind::Scrap && p.seat != seat_) continue;
        if (p.kind == PickKind::Health && me.health > me.maxHealth * 3 / 4) continue;
        if (!reckless) {  // not one lying in acid (world 9)
            const HazardDef* g = w.groundHazard(p.x, p.y);
            if (g && g->kind == u8(Hz::Acid)) continue;
        }
        const i64 d2 = dist2(p.x, p.y, me.x, me.y);
        const i64 want = p.kind == PickKind::Scrap ? d2 * 2 : d2;
        if (want < pickD) pickD = want, pick = i;
    }
    if (pick >= 0 && crowd < 12) {
        const Pickup& p = w.pickup(pick);
        const u16 a = atan2A(p.y - me.y, p.x - me.x);
        fx += dirX(a, kOne * 3);
        fy += dirY(a, kOne * 3);
    }
    // the middle: drift back toward the arena's centre (the Sweep is won from the middle), wander a little
    {
        i32 tx = reckless ? w.anchorX() : 0, ty = reckless ? w.anchorY() : 0;
        // the mission's place: HOLD's beacon, LAST CALL's pod once it is marked, HUNT's marks and the boss
        i32 sx, sy;
        if (w.hasBeacon()) tx = w.beaconX(), ty = w.beaconY() - kOne * 2;
        if (w.podSite(sx, sy)) tx = sx, ty = sy;
        if (w.lampSite(me.x, me.y, sx, sy)) {  // BLACKOUT: to the nearest unlit lamp, and stay on it
            tx = sx, ty = sy;
            const bool close = within(me.x, me.y, sx, sy, kOne * 6);
            fx += (tx - me.x) * (close ? 3 : 1);
            fy += (ty - me.y) * (close ? 3 : 1);
        }
        for (int i = 0; i < kMaxEnemies; ++i) {
            const Enemy& e = w.enemy(i);
            if (e.state != EState::Dead && e.mark && !w.podSite(sx, sy)) {
                const i32 d = length(e.x - me.x, e.y - me.y);
                if (d > kOne * 10) tx = e.x, ty = e.y;
                break;
            }
        }
        {  // world 10: the Board's pods: stand between the table and the nearest one still in session
            i64 bp = -1;
            for (int i = 0; i < kMaxEnemies; ++i) {
                const Enemy& e = w.enemy(i);
                if (e.state == EState::Dead || !w.content().enemies[e.kind].litOpen) continue;
                const i64 d2 = dist2(e.x, e.y, me.x, me.y);
                if (bp < 0 || d2 < bp) bp = d2, tx = e.x * 11 / 20, ty = e.y * 11 / 20;
            }
        }
        fx += (tx - me.x) / (novice ? 8 : 6);
        fy += (ty - me.y) / (novice ? 8 : 6);
        // a deck's edge (an arena with an `edge` hazard): back toward the middle once near the ellipse
        const ArenaDef& ar = w.arena();
        bool edge = false;
        for (int h = 0; h < ar.hazardCount; ++h) edge |= ar.hazards[h].kind == u8(Hz::Edge);
        if (edge && ar.rx > 0 && ar.ry > 0) {
            const i64 qx = i64(me.x) * 1024 / ar.rx, qy = i64(me.y) * 1024 / ar.ry;
            if (qx * qx + qy * qy > i64(870) * 870) fx -= me.x, fy -= me.y;
        }
        // a lit flame stack, or molten metal it stands in: out of it
        for (int h = 0; h < ar.hazardCount; ++h) {
            const HazardDef& hz = ar.hazards[h];
            const bool lit = hz.kind == u8(Hz::FlameStack) && ((w.hazardMask() >> h) & 1) && within(me.x, me.y, hz.x, hz.y, hz.a + kOne * 2);
            const bool lava = me.inLava && hz.kind == u8(Hz::Lava) &&
                              (hz.b > 0 ? (me.x - hz.x < 0 ? hz.x - me.x : me.x - hz.x) <= hz.a / 2 && (me.y - hz.y < 0 ? hz.y - me.y : me.y - hz.y) <= hz.b / 2
                                        : within(me.x, me.y, hz.x, hz.y, hz.a));
            // world 10: a laser grid that is on, within a metre of it (careful and novice)
            const i32 lx = me.x - hz.x < 0 ? hz.x - me.x : me.x - hz.x, ly = me.y - hz.y < 0 ? hz.y - me.y : me.y - hz.y;
            const bool laser = !reckless && hz.kind == u8(Hz::LaserGrid) && ((w.hazardMask() >> h) & 1) && lx <= hz.a / 2 + kOne && ly <= hz.b / 2 + kOne;
            // ... and a broken window venting: away from the hole, toward the middle
            if (!reckless && hz.kind == u8(Hz::BreakableWall) && (hz.flags & 128) && ((w.hazardMask() >> h) & 1) &&
                within(me.x, me.y, hz.x, hz.y, hz.reach)) {
                const u16 a = atan2A(-me.y, -me.x);
                fx += dirX(a, kOne * 12), fy += dirY(a, kOne * 12);
            }
            if (!lit && !lava && !laser) continue;
            // out the nearest way: from a disc's middle, across a box's short side
            u16 a = atan2A(me.y - hz.y, me.x - hz.x);
            if ((lava || laser) && hz.b > 0) a = hz.a < hz.b ? u16(me.x >= hz.x ? 0 : 32768) : u16(me.y >= hz.y ? 16384 : 49152);
            fx += dirX(a, kOne * 10), fy += dirY(a, kOne * 10);
        }
        if (--wanderT_ <= 0) {
            wanderT_ = rng_.range(60, 180);
            const u16 a = u16(rng_.next());
            wanderX_ = dirX(a, kOne * 2);
            wanderY_ = dirY(a, kOne * 2);
        }
        fx += wanderX_;
        fy += wanderY_;
    }
    if (reckless && best >= 0) {
        const Enemy& e = w.enemy(best);
        fx += (e.x - me.x) / 2;
        fy += (e.y - me.y) / 2;
    }
    // world 9: acid underfoot (ground that hurts heroes): step round it, out of it the nearest dry way (careful and novice)
    if (!reckless && (fx || fy)) {
        auto acid = [&](i32 x, i32 y) {
            const HazardDef* g = w.groundHazard(x, y);
            return g && g->kind == u8(Hz::Acid);
        };
        const u16 want = atan2A(i32(clampv<i64>(fy, -(1 << 28), 1 << 28)), i32(clampv<i64>(fx, -(1 << 28), 1 << 28)));
        const bool inAcid = acid(me.x, me.y);
        if (inAcid) {
            // in it: the nearest dry ground, looking out to 8 m round; a careful hero dashes there when it is past 2 m (a
            // dash skims acid)
            static const i32 kReach[4] = {kOne * 3 / 2, kOne * 3, kOne * 5, kOne * 8};
            bool found = false;
            for (int r = 0; r < 4 && !found; ++r)
                for (int k = 0; k < 16 && !found; ++k) {
                    const u16 a = u16(want + ((k & 1) ? 1 : -1) * ((k + 1) / 2) * 4096);
                    if (acid(me.x + dirX(a, kReach[r]), me.y + dirY(a, kReach[r]))) continue;
                    fx = dirX(a, kOne * 8), fy = dirY(a, kOne * 8), found = true;
                    if (careful && r >= 2 && me.dashCharges > 0) in.buttons |= kDash, in.aim = a;
                }
        } else if (acid(me.x + dirX(want, kOne * 3 / 2), me.y + dirY(want, kOne * 3 / 2))) {
            bool found = false;
            for (int k = 1; k <= 16 && !found; ++k) {
                const u16 a = u16(want + ((k & 1) ? 1 : -1) * ((k + 1) / 2) * 2048);
                if (!acid(me.x + dirX(a, kOne * 3 / 2), me.y + dirY(a, kOne * 3 / 2))) fx = dirX(a, kOne * 8), fy = dirY(a, kOne * 8), found = true;
            }
            if (!found) fx = fy = 0;
        }
    }
    // world 8: held by a Creeper's vine: tear out with a dash, away from it (careful; the novice waits it out)
    if (me.held > 0 && careful && me.dashCharges > 0 && me.heldBy >= 0) {
        const Enemy& c = w.enemy(me.heldBy);
        const u16 away = atan2A(me.y - c.y, me.x - c.x);
        in.buttons |= kDash, in.aim = away;
        fx = dirX(away, kOne * 8), fy = dirY(away, kOne * 8);
    }
    // world 9: a dash that would land in acid turns to the nearest dry landing, or waits (careful and novice)
    if ((in.buttons & kDash) && !reckless) {
        const i32 reach = w.content().t.dashDist;
        auto wet = [&](u16 a) {
            const HazardDef* g = w.groundHazard(me.x + dirX(a, reach), me.y + dirY(a, reach));
            return g && g->kind == u8(Hz::Acid);
        };
        u16 a = (fx || fy) ? atan2A(i32(clampv<i64>(fy, -(1 << 28), 1 << 28)), i32(clampv<i64>(fx, -(1 << 28), 1 << 28))) : in.aim;
        if (wet(a)) {
            bool found = false;
            for (int k = 1; k <= 12 && !found; ++k) {
                const u16 b = u16(a + ((k & 1) ? 1 : -1) * ((k + 1) / 2) * 2730);
                if (!wet(b)) a = b, found = true;
            }
            if (found) fx = dirX(a, kOne * 8), fy = dirY(a, kOne * 8), in.aim = a;
            else in.buttons &= u8(~kDash);
        }
    }
    const i32 fl = length(i32(clampv<i64>(fx, -(1 << 28), 1 << 28)), i32(clampv<i64>(fy, -(1 << 28), 1 << 28)));
    if (fl > kOne / 2) {
        in.moveX = i16(clampv<i64>(fx * 1024 / fl, -1024, 1024));
        in.moveY = i16(clampv<i64>(fy * 1024 / fl, -1024, 1024));
    }
    // aim and fire; the novice aims late and loose
    if (--react_ <= 0) {
        react_ = novice ? rng_.range(8, 18) : rng_.range(3, 8);
        target_ = best;
        aimErr_ = u16(novice ? rng_.range(-700, 700) : rng_.range(-300, 300));
    }
    if (target_ >= 0 && w.enemy(target_).state != EState::Dead) {
        const Enemy& e = w.enemy(target_);
        if (!(in.buttons & kDash)) in.aim = u16(atan2A(e.y - me.y, e.x - me.x) + aimErr_);
        in.buttons |= kAiming;
        // a curled one sends shots back: wait; a Prism's front face too: hold fire inside it (the novice does neither)
        const EnemyDef& td = c.enemies[e.kind];
        bool facing = false;
        if (td.reflectCount > 0) {
            const i32 off = angleDiff(e.yaw, atan2A(me.y - e.y, me.x - e.x));
            facing = (off < 0 ? -off : off) <= td.reflectArc / 2;
        }
        // a Bladeguard's blades up: bullets glance off and earn the lunge; fire, stop, fire (the novice holds the trigger)
        const bool blades = e.parry > 0 && td.parryOnHit && held.def >= 0 && ((td.parryDeflects >> u32(c.weapons[held.def].proj)) & 1);
        if ((e.curl == 0 && !facing && !blades) || novice) in.buttons |= kFire;
    }
    // the heavy for the big ones and the crowds; the gadget into a crowd; Overtime when it pays
    const bool heavyReady = me.slots[1].def >= 0 && me.slots[1].ammo > 0;
    const bool wantHeavy = heavyReady && (big >= 0 || crowd >= (novice ? 20 : 14));
    if (wantHeavy != (me.active == 1) && !(lastButtons_ & kSwap) && (heavyReady || me.active == 1)) in.buttons |= kSwap;
    if (me.gadgetCd == 0 && crowd >= (novice ? 10 : 6) && target_ >= 0) in.buttons |= kGadget;
    if (me.overtime >= c.t.otMax && (crowd >= 8 || big >= 0)) in.buttons |= kOvertime;
    if (novice) in.buttons &= u8(~kDash);
    // a held button is a press only once
    const u8 pressOnce = kDash | kGadget | kSwap | kOvertime;
    const u8 out = u8((in.buttons & ~pressOnce) | (in.buttons & pressOnce & ~lastButtons_));
    lastButtons_ = in.buttons;
    in.buttons = out;
    return in;
}

}  // namespace sq::sim
