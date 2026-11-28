// The mission rules (GAME_DESIGN 7) over the one director, and the elite affixes that act on their own (CONTENT 3.12).
// SWEEP's rule is in World::tickContract. A type with no rule of its own yet runs as its nearest (docs/PROGRESS.md, P4).
#include "sim/world.h"

namespace sq::sim {

void World::startMission() {
    objective_ = 0;
    objectiveTotal_ = maxv(1, k_->objectiveTicks);
    marksTotal_ = k_->type == Mission::Hunt ? maxv(1, k_->marks) : 0;
    marksSpawned_ = marksKilled_ = 0;
    markCd_ = 10 * kTicksPerSecond;
    siteTicks_ = 0;
    siteDown_ = false;
    bossSpawned_ = bossDead_ = false;
    crateCd_ = 3 * kTicksPerSecond;
    for (i32& l : lampTicks_) l = 0;
    // HOLD's beacon: between the pod and the middle
    beaconX_ = a_->podX / 3;
    beaconY_ = a_->podY / 3 + kOne * 2;
    haulLeg_ = 1, haulStop_ = 0, haulStopsLeft_ = k_->haulStops;
    nestSpawnIn_ = maxv(kTicksPerSecond, k_->nestEvery);
    if (k_->type == Mission::Haul && a_->haulCount >= 2) {  // HAUL: the hauler at its rail's start; the objective its length
        beaconX_ = a_->haulX[0], beaconY_ = a_->haulY[0];
        i32 len = 0;
        for (int k = 1; k < a_->haulCount; ++k) len += length(a_->haulX[k] - a_->haulX[k - 1], a_->haulY[k] - a_->haulY[k - 1]);
        objectiveTotal_ = maxv(1, len);
    }
    if (k_->type == Mission::Salvage) objectiveTotal_ = maxv(1, k_->quota);
    if (k_->type == Mission::Rush) {
        // RUSH: the far end (sites.rush.end, else three fifths of the way to the spawner furthest from the drop), its gates
        // (sites.rush.gates, else evenly on the way there); the objective: the gates, then the pod
        rushEndX_ = a_->rushX, rushEndY_ = a_->rushY;
        if (!a_->hasRushEnd) {
            i64 far = -1;
            for (int s = 0; s < a_->spawnerCount; ++s) {
                const i64 d = dist2(a_->spawners[s].x, a_->spawners[s].y, a_->podX, a_->podY);
                if (d > far) far = d, rushEndX_ = a_->spawners[s].x * 3 / 5, rushEndY_ = a_->spawners[s].y * 3 / 5;
            }
        }
        pushOut(rushEndX_, rushEndY_, kOne * 2);
        const int n = minv(k_->gateCount, 4);
        for (int g = 0; g < n; ++g) {
            if (g < a_->gateCount) {
                gateX_[g] = a_->gateX[g], gateY_[g] = a_->gateY[g];
            } else {
                gateX_[g] = a_->podX + i32(i64(rushEndX_ - a_->podX) * (g + 1) / (n + 1));
                gateY_[g] = a_->podY + i32(i64(rushEndY_ - a_->podY) * (g + 1) / (n + 1));
            }
            pushOut(gateX_[g], gateY_[g], kOne * 2);
        }
        objectiveTotal_ = n + 1;
    }
}

bool World::rushGate(i32& x, i32& y, int& index, i32& need) const {
    if (k_->type != Mission::Rush) return false;
    index = int((i64(objectiveQ8()) * objectiveTotal_ + 128) / 256);  // the gates passed (a co-op client has the share)
    if (index >= minv(k_->gateCount, 4)) return false;
    need = 0;
    for (int g = 0; g <= index; ++g) need += k_->gateKills[g];
    x = gateX_[index], y = gateY_[index];
    return true;
}

void World::haulAmbush() {
    // HAUL: a stop's ambush, from the spawners nearest the hauler that are past minSpawnDist of every hero: the beat's mix,
    // six at most or 12 threat (its bosses and supervisors left out)
    const BeatDef& b = k_->waves[wave_].beats[beat_];
    i32 spent2 = 0;
    for (int n = 0; n < 6 && b.mixCount > 0 && spent2 < 24; ++n) {
        const int kind = b.mix[dirRng_.range(0, b.mixCount - 1)].kind;
        if (kind < 0 || c_->enemies[kind].healthBar) continue;
        int best = -1;
        i64 bd = -1;
        for (int sp = 0; sp < a_->spawnerCount; ++sp) {
            const ArenaDef::Spawner& q = a_->spawners[sp];
            if (q.kind > 1) continue;
            bool near = false;
            for (int s = 0; s < cfg_.players; ++s) near |= p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, q.x, q.y, c_->t.minSpawnDist);
            const i64 d = dist2(q.x, q.y, beaconX_, beaconY_);
            if (!near && (best < 0 || d < bd)) bd = d, best = sp;
        }
        if (best < 0) return;
        const ArenaDef::Spawner& q = a_->spawners[best];
        const int group = maxv(1, c_->enemies[kind].groupOf);
        for (int g = 0; g < group; ++g) {
            i32 x = q.x + dirRng_.range(-kOne, kOne), y = q.y + dirRng_.range(-kOne, kOne);
            pushOut(x, y, c_->enemies[kind].radius);
            spawnEnemy(kind, x, y, 0, false, q.kind == 0 ? 0 : 1);
        }
        spent2 += c_->enemies[kind].cost2 * group;
    }
}

void World::throwCrate(int s) {
    // SALVAGE: the carried crate down the aim, throwDist; it lies there for anyone to pick up (a hand-on)
    Player& p = p_[s];
    p.carrying = 0;
    i32 x = p.x + dirX(p.aim, k_->throwDist), y = p.y + dirY(p.aim, k_->throwDist);
    pushOut(x, y, kOne / 2);
    dropPickup(PickKind::Salvage, x, y, 0, -1, CrateKind::None, 255);
    emit({Ev::Gadget, u8(s), 2, 0, p.x, p.y, x, y});
}

i32 World::objectiveQ8() const {
    if (netClient_) return netObjectiveQ8_;
    switch (k_->type) {
        case Mission::Hold:
        case Mission::LastCall:
        case Mission::Blackout:
        case Mission::Haul:
        case Mission::Salvage:
        case Mission::Rush:
        case Mission::Payday: return i32(i64(objective_) * 256 / objectiveTotal_);
        case Mission::Hunt:
        case Mission::Nest: return marksTotal_ ? marksKilled_ * 256 / marksTotal_ : 0;
        case Mission::Boss: {
            const i32 h = bossHealthShare();
            return bossDead_ ? 256 : (h < 0 ? 0 : 256 - h);
        }
        default: return k_->waveCount ? (wave_ * 256) / k_->waveCount : 0;
    }
}

void World::tickMission() {
    switch (k_->type) {
        case Mission::Hold: {
            // the upload runs while no enemy touches the beacon
            bool touched = false;
            for (const Enemy& e : e_)
                if (e.state != EState::Dead && e.state != EState::Arriving && within(e.x, e.y, beaconX_, beaconY_, kOne * 5 / 2 + e.radius)) touched = true;
            if (!touched) ++objective_;
            if (objective_ >= objectiveTotal_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        }
        case Mission::Hunt: {
            // marked elites, far apart, one every 15 s until all are out
            if (marksSpawned_ < marksTotal_ && --markCd_ <= 0 && phase_ == Phase::Fight) {
                markCd_ = 25 * kTicksPerSecond;
                const BeatDef& b = k_->waves[wave_].beats[beat_];
                int kind = b.mixCount ? b.mix[dirRng_.range(0, b.mixCount - 1)].kind : 0;
                if (c_->enemies[kind].healthBar) kind = b.mix[0].kind;
                // the spawner furthest from the squad
                int best = -1;
                i64 bd = -1;
                for (int s = 0; s < a_->spawnerCount; ++s) {
                    const i64 d = dist2(a_->spawners[s].x, a_->spawners[s].y, ax_, ay_);
                    if (d > bd) bd = d, best = s;
                }
                if (best >= 0) {
                    const u16 aff = u16(1 << ((marksSpawned_ + k_->index) % 12));
                    const int i = spawnEnemy(kind, a_->spawners[best].x, a_->spawners[best].y, aff, true, 1);
                    if (i >= 0) {
                        e_[i].mark = 1;
                        ++marksSpawned_;
                        emit({Ev::Mark, 255, 0, u8(kind), e_[i].x, e_[i].y, 0, 0, 0, 0, u16(i)});
                    }
                }
            }
            if (marksTotal_ > 0 && marksKilled_ >= marksTotal_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        }
        case Mission::Rush: {
            // RUSH (GAME_DESIGN 7; on these open floors its gates are checkpoints on the way): each gate in turn opens once the
            // squad's kills reach its count, and is passed when a standing hero reaches it; past the last, the pod comes down at
            // the far end in 5 s, and everyone standing in its ring ends it. The horde behind does not stop (the waves run on)
            if (phase_ == Phase::Drop) break;
            const int n = minv(k_->gateCount, 4);
            if (objective_ < n) {
                int kills = 0;
                for (int s = 0; s < cfg_.players; ++s) kills += p_[s].kills;
                i32 need = 0;
                for (int g = 0; g <= objective_; ++g) need += k_->gateKills[g];
                if (kills < need) break;
                for (int s = 0; s < cfg_.players; ++s)
                    if (p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, gateX_[objective_], gateY_[objective_], kOne * 4)) {
                        emit({Ev::Mark, u8(s), 4, 0, gateX_[objective_], gateY_[objective_]});
                        ++objective_;
                        break;
                    }
                if (objective_ == n) {  // past the last gate: the pod comes
                    siteX_ = rushEndX_, siteY_ = rushEndY_;
                    siteTicks_ = 5 * kTicksPerSecond;
                    emit({Ev::PodWarn, 255, 0, 0, siteX_, siteY_, 0, 0, siteTicks_});
                }
                break;
            }
            if (siteTicks_ > 0 && --siteTicks_ == 0) {
                siteDown_ = true;
                emit({Ev::PodLand, 255, 0, 0, siteX_, siteY_});
                blast(siteX_, siteY_, kOne * 4, kHp * 200, 0, kOne * 3, -1, false, 0);
            }
            if (siteDown_) {
                bool all = true;
                int standing = 0;
                for (int s = 0; s < cfg_.players; ++s) {
                    if (p_[s].state != PState::Standing) continue;
                    ++standing;
                    all &= within(p_[s].x, p_[s].y, siteX_, siteY_, kOne * 4);
                }
                if (all && standing > 0) {
                    objective_ = objectiveTotal_;
                    phase_ = Phase::Done;
                    emit({Ev::End, 255, 1, 0});
                }
            }
            break;
        }
        case Mission::Haul: {
            // HAUL (GAME_DESIGN 7): the hauler (the beacon) goes along its rail (sites.haul) at haulSpeed while a standing hero is
            // within haulNear of it; at each of its stops it waits haulStopTicks and an ambush comes; at the rail's end, done
            if (a_->haulCount < 2 || (phase_ != Phase::Fight && phase_ != Phase::Breather)) break;
            if (haulStop_ > 0) {
                --haulStop_;
                break;
            }
            bool near = false;
            for (int s = 0; s < cfg_.players; ++s) near |= p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, beaconX_, beaconY_, k_->haulNear);
            if (!near) break;
            const i32 tx = a_->haulX[haulLeg_], ty = a_->haulY[haulLeg_];
            const i32 d = length(tx - beaconX_, ty - beaconY_), step = minv(d, maxv(1, k_->haulSpeed));
            if (d > 0) beaconX_ += i32(i64(tx - beaconX_) * step / d), beaconY_ += i32(i64(ty - beaconY_) * step / d);
            objective_ = minv(objectiveTotal_, objective_ + step);
            if (d > step) break;
            beaconX_ = tx, beaconY_ = ty;
            if (++haulLeg_ >= a_->haulCount) {
                objective_ = objectiveTotal_;
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
                break;
            }
            if (haulStopsLeft_ > 0) {  // a stop: it waits, and they come for it
                --haulStopsLeft_;
                haulStop_ = k_->haulStopTicks;
                haulAmbush();
                emit({Ev::Mark, 255, 3, 0, beaconX_, beaconY_, 0, 0, haulStop_});
            }
            break;
        }
        case Mission::Salvage: {
            // SALVAGE (GAME_DESIGN 7): crates at the arena's sites.crates, crateCount on the ground at once; a hero who walks
            // into one carries it (slower, no dash, no heavy: world.cpp; GADGET throws it: throwCrate); a carrier within 4 m of
            // the pod hands it in; the quota in, done
            if (a_->crateCount == 0) break;
            int ground = 0, carried = 0;
            for (const Pickup& pk : pk_) ground += pk.kind == PickKind::Salvage;
            for (int s = 0; s < cfg_.players; ++s) carried += p_[s].carrying;
            // (two on the ground at most, 5 s apart, each at the arena's crate site furthest from the pod with none on it)
            if (ground + carried < minv(2, k_->crateCount) && objective_ + ground + carried < k_->quota && --crateCd_ <= 0) {
                crateCd_ = 5 * kTicksPerSecond;
                int c = -1;
                i64 far = -1;
                for (int s = 0; s < a_->crateCount; ++s) {
                    bool taken = false;
                    for (const Pickup& pk : pk_) taken |= pk.kind == PickKind::Salvage && within(pk.x, pk.y, a_->crateX[s], a_->crateY[s], kOne * 2);
                    const i64 d = dist2(a_->crateX[s], a_->crateY[s], a_->podX, a_->podY);
                    if (!taken && d > far) far = d, c = s;
                }
                if (c >= 0) dropPickup(PickKind::Salvage, a_->crateX[c], a_->crateY[c], 0, -1, CrateKind::None, 255);
            }
            for (int s = 0; s < cfg_.players; ++s) {
                Player& p = p_[s];
                if (p.state != PState::Standing || !p.carrying || !within(p.x, p.y, a_->podX, a_->podY, kOne * 4)) continue;
                p.carrying = 0;
                ++objective_;
                emit({Ev::Pickup, u8(s), 1, u8(PickKind::Salvage), a_->podX, a_->podY, 0, 0, objective_});
            }
            if (objective_ >= k_->quota) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        }
        case Mission::Nest: {
            // NEST (GAME_DESIGN 7): nestCount nests at the arena's sites.nests (marked: HUNT's count and rings), each spawning
            // a draw of the row's nest mix every nestEvery from its glowing side; armoured but on that side, which turns
            // (enemies.cpp, weapons.cpp); the last nest down, done
            if (c_->nestKind < 0 || a_->nestCount == 0 || phase_ == Phase::Drop) break;
            if (marksSpawned_ == 0) {
                const int n = minv(maxv(1, k_->nestCount), a_->nestCount);
                const i32 scale = i32(i64(healthScaleQ8()) * c_->t.bossHealthQ8[clampv(cfg_.players, 1, 4) - 1] / 256);
                for (int k = 0; k < n; ++k) {
                    const int j = spawnEnemy(c_->nestKind, a_->nestX[k], a_->nestY[k], 0, false, 0);
                    if (j < 0) continue;
                    Enemy& e = e_[j];
                    e.maxHealth = e.health = maxv(kHp, i32(i64(k_->nestHealth) * scale / 256));
                    e.mark = 1;
                    e.yaw = u16(k * 16384 + 8192);
                    ++marksSpawned_;
                }
                marksTotal_ = maxv(1, marksSpawned_);
            }
            if (k_->nestMixCount > 0 && --nestSpawnIn_ <= 0) {
                // the nests take turns: one spawns each half of nestEvery (each nest every 2 x nestEvery with four up)
                nestSpawnIn_ = maxv(kTicksPerSecond, k_->nestEvery / 2);
                // (and they hold back while the floor is crowded: 24 about, with the waves' own)
                const int cap = minv(c_->t.aliveCap[clampv(cfg_.tier, 0, 2)], 24 + marksTotal_);
                i32 total = 0;
                for (int m = 0; m < k_->nestMixCount; ++m) total += k_->nestMix[m].weight;
                int living = 0, turn = -1;
                for (const Enemy& n : e_) living += n.state != EState::Dead && n.state != EState::Arriving && n.kind == c_->nestKind;
                const int pick = int(fightTicks_ / maxv(1, k_->nestEvery / 2)) % maxv(1, living);
                for (int i = 0, k = 0; i < kMaxEnemies && turn < 0; ++i)
                    if (e_[i].state != EState::Dead && e_[i].state != EState::Arriving && e_[i].kind == c_->nestKind && k++ == pick) turn = i;
                if (turn >= 0 && alive_ < cap) {
                    const Enemy& nest = e_[turn];
                    i32 r = dirRng_.range(0, maxv(1, total) - 1);
                    int kind = k_->nestMix[0].kind;
                    for (int m = 0; m < k_->nestMixCount; ++m) {
                        if (r < k_->nestMix[m].weight) {
                            kind = k_->nestMix[m].kind;
                            break;
                        }
                        r -= k_->nestMix[m].weight;
                    }
                    if (kind >= 0) {
                        const u16 a = u16(nest.yaw + dirRng_.range(-4000, 4000));  // one at a time out of its vent (a swarm's one too)
                        i32 x = nest.x + dirX(a, nest.radius + kOne), y = nest.y + dirY(a, nest.radius + kOne);
                        pushOut(x, y, c_->enemies[kind].radius);
                        const int j = spawnEnemy(kind, x, y, 0, false, 0);
                        if (j >= 0) e_[j].timer = 6, e_[j].health = e_[j].maxHealth = maxv(kHp, e_[j].maxHealth * 3 / 5);  // fresh out: 60%
                    }
                }
            }
            if (marksSpawned_ > 0 && marksKilled_ >= marksTotal_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        }
        case Mission::Blackout: {
            // relight the arena's lamps: a hero standing at an unlit one for relightSeconds lights it (PLACEHOLDER: within
            // 2 m; stepping off keeps the progress); a lit one is a safe circle no enemy but the boss stays in; the last one
            // lit ends the contract
            int lit = 0;
            for (int l = 0; l < a_->lampCount; ++l) {
                const i32 lx = a_->lampX[l], ly = a_->lampY[l];
                if (lampLit(l)) {
                    ++lit;
                    for (Enemy& e : e_)
                        if (e.state != EState::Dead && e.state != EState::Arriving && e.mark != 2)
                            pushOutOf(e.x, e.y, lx, ly, k_->safeRadius + e.radius);
                    continue;
                }
                bool at = false;
                for (int s = 0; s < cfg_.players; ++s) at |= p_[s].state == PState::Standing && within(p_[s].x, p_[s].y, lx, ly, kOne * 2);
                if (at) ++lampTicks_[l];
                if (lampTicks_[l] >= k_->relightTicks) {
                    hzMask_ |= 1u << (24 + l);
                    ++lit;
                    emit({Ev::Lit, 255, 0, u8(minv(lit - 1, 3)), lx, ly});
                }
            }
            objective_ = lit;
            objectiveTotal_ = maxv(1, a_->lampCount);
            if (lit >= a_->lampCount) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        }
        case Mission::LastCall: {
            ++objective_;
            // the pod's site is marked 20 s before it lands; then everyone standing must reach its ring
            if (!siteTicks_ && !siteDown_ && objective_ >= objectiveTotal_ - 20 * kTicksPerSecond) {
                const ArenaDef::Spawner& sp = a_->spawners[dirRng_.range(0, a_->spawnerCount - 1)];
                siteX_ = sp.x / 2, siteY_ = sp.y / 2;
                if (k_->shown == Mission::Rush) {  // RUSH: the pod at the far end (sites.rush.end, else the spawner furthest from the drop)
                    if (a_->hasRushEnd) {
                        siteX_ = a_->rushX, siteY_ = a_->rushY;
                    } else {
                        i64 far = -1;
                        for (int s = 0; s < a_->spawnerCount; ++s) {
                            const i64 d = dist2(a_->spawners[s].x, a_->spawners[s].y, a_->podX, a_->podY);
                            if (d > far) far = d, siteX_ = a_->spawners[s].x * 3 / 5, siteY_ = a_->spawners[s].y * 3 / 5;
                        }
                    }
                }
                pushOut(siteX_, siteY_, kOne * 2);
                siteTicks_ = 20 * kTicksPerSecond;
                emit({Ev::PodWarn, 255, 0, 0, siteX_, siteY_, 0, 0, siteTicks_});
            }
            if (siteTicks_ > 0 && --siteTicks_ == 0) {
                siteDown_ = true;
                emit({Ev::PodLand, 255, 0, 0, siteX_, siteY_});
                blast(siteX_, siteY_, kOne * 4, kHp * 200, 0, kOne * 3, -1, false, 0);
            }
            if (siteDown_) {
                bool all = true;
                int standing = 0;
                for (int s = 0; s < cfg_.players; ++s) {
                    if (p_[s].state != PState::Standing) continue;
                    ++standing;
                    all &= within(p_[s].x, p_[s].y, siteX_, siteY_, kOne * 4);
                }
                if (all && standing > 0) {
                    phase_ = Phase::Done;
                    emit({Ev::End, 255, 1, 0});
                }
            }
            break;
        }
        case Mission::Payday:
            // a short bonus site: crates of scrap keep dropping; it ends on the clock
            ++objective_;
            if (--crateCd_ <= 0) {
                crateCd_ = 3 * kTicksPerSecond;
                dropPickup(PickKind::Crate, ax_ + dropRng_.range(-kOne * 9, kOne * 9), ay_ + dropRng_.range(-kOne * 6, kOne * 6), 0, -1,
                           CrateKind::Scrap, 255);
            }
            if (objective_ >= objectiveTotal_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        case Mission::Boss:
            if (!bossSpawned_ && fightTicks_ > 6 * kTicksPerSecond && k_->bossKind >= 0) {
                int best = 0;
                i64 bd = -1;
                for (int s = 0; s < a_->spawnerCount; ++s) {
                    const i64 d = dist2(a_->spawners[s].x, a_->spawners[s].y, ax_, ay_);
                    if (a_->spawners[s].kind == 1 && d > bd) bd = d, best = s;
                }
                // a rooted boss comes up at the arena's sites.boss.at (the Mother Cap); the rest walk in from the far edge
                const bool rooted = (c_->enemies[k_->bossKind].move == Move::Rooted || c_->enemies[k_->bossKind].onRail) && a_->hasBossSite;
                const int i = rooted ? spawnEnemy(k_->bossKind, a_->bossX, a_->bossY, k_->bossAffixes, true, 0)
                                     : spawnEnemy(k_->bossKind, a_->spawners[best].x, a_->spawners[best].y, k_->bossAffixes, true, 1);
                if (i >= 0) {
                    e_[i].mark = 2;
                    bossIdx_ = i;
                    bossSpawned_ = true;
                    emit({Ev::Mark, 255, 1, u8(k_->bossKind), e_[i].x, e_[i].y, 0, 0, 0, 0, u16(i)});
                }
            }
            if (bossSpawned_ && !bossDead_ && bossIdx_ >= 0) tickBossNodes();
            if (bossDead_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        default: break;
    }
}

bool World::lampSite(i32 fromX, i32 fromY, i32& x, i32& y) const {
    if (k_->type != Mission::Blackout) return false;
    i64 best = -1;
    for (int l = 0; l < a_->lampCount; ++l) {
        if (lampLit(l)) continue;
        const i64 d = dist2(a_->lampX[l], a_->lampY[l], fromX, fromY);
        if (best < 0 || d < best) best = d, x = a_->lampX[l], y = a_->lampY[l];
    }
    return best >= 0;
}

void World::tickBossNodes() {
    Enemy& b = e_[bossIdx_];
    if (b.state == EState::Dead || b.mark != 2) return;
    const EnemyDef& d = c_->enemies[b.kind];
    int phase = 0;
    for (int k = 0; k < d.phaseCount; ++k)
        if (i64(b.health) * 256 <= i64(b.maxHealth) * d.phaseBelowQ8[k]) phase = k;
    // the nodes (the Mother Cap's) or arms (Undertow's): one at each of the arena's sites, back regrowSeconds after it
    // falls (PLACEHOLDER: an arm dies and comes back, not lies down); all of them down inside one Sweep window (or
    // headUpAfter of them at once) stuns the boss (the weak point open), once for each time they fall
    if (d.nodeKind >= 0 && a_->nodeCount > 0) {
        int down = 0;
        i32 first = 0x7FFFFFFF, last = -0x7FFFFFFF;
        for (int n = 0; n < a_->nodeCount; ++n) {
            const int ni = nodeIdx_[n];
            const bool alive = ni >= 0 && e_[ni].state != EState::Dead && e_[ni].gen == nodeGen_[n];
            if (alive) continue;
            if (ni >= 0) nodeIdx_[n] = -1, nodeDied_[n] = fightTicks_, nodeBack_[n] = fightTicks_ + d.nodeRegrow[phase];
            if (fightTicks_ >= nodeBack_[n]) {
                const int k = spawnEnemy(d.nodeKind, a_->nodeX[n], a_->nodeY[n], 0, false, 0);
                if (k >= 0) nodeIdx_[n] = k, nodeGen_[n] = e_[k].gen, nodesStunned_ = false;
                continue;
            }
            ++down;
            first = minv(first, nodeDied_[n]);
            last = maxv(last, nodeDied_[n]);
        }
        // Undertow's arms: headUpAfter down at once brings the head up, then every arm stands again
        const bool stun = d.nodeNeed > 0 ? down >= d.nodeNeed : down == a_->nodeCount && last - first <= c_->t.sweepWindow;
        if (stun && !nodesStunned_) {
            nodesStunned_ = true;
            b.state = EState::Stunned;
            b.timer = d.stunTicks;
            if (d.nodeNeed > 0)
                for (int n = 0; n < a_->nodeCount; ++n) nodeBack_[n] = minv(nodeBack_[n], fightTicks_ + d.stunTicks);
            emit({Ev::Attack, 255, u8(Atk::Slam), u8(b.kind), b.x, b.y, 0, 0, b.radius * 2, b.yaw, u16(bossIdx_)});
        }
    }
    if (d.guardKind >= 0) tickChambers();
    // world 3, Permafrost: every laneEvery it freezes laneCount (by phase) of the arena's lanes (sites.boss.lanes), in turn
    // from one picked at random: a red line laneWarn long, then a slide laneTicks long (world.cpp)
    if (d.laneCount[0] > 0 && a_->laneCount > 0 && b.state != EState::Arriving && --b.laneIn <= 0) {
        b.laneIn = maxv(kTicksPerSecond, d.laneEvery);
        const int n = minv(d.laneCount[phase], a_->laneCount), first = hzRng_.range(0, a_->laneCount - 1);
        for (int k = 0; k < n; ++k) {
            const int l = (first + k) % a_->laneCount;
            const u16 ang = atan2A(a_->laneY1[l] - a_->laneY0[l], a_->laneX1[l] - a_->laneX0[l]);
            const i32 len = length(a_->laneX1[l] - a_->laneX0[l], a_->laneY1[l] - a_->laneY0[l]);
            if (const int zi = addZone(ZoneKind::Telegraph); zi >= 0) {
                Zone& z = z_[zi];
                z.tele = Telegraph::Line, z.source = bossIdx_, z.x = a_->laneX0[l], z.y = a_->laneY0[l], z.angle = ang, z.length = len, z.width = d.laneWidth;
                z.ticks = z.total = maxv(1, d.laneWarn);
            }
            if (const int zi = addZone(ZoneKind::Lane); zi >= 0) {
                Zone& z = z_[zi];
                z.owner = 255, z.x = a_->laneX0[l], z.y = a_->laneY0[l], z.angle = ang, z.length = len, z.width = d.laneWidth;
                z.ticks = z.total = maxv(1, d.laneWarn + d.laneTicks), z.health = d.laneWarn;
            }
        }
        emit({Ev::Attack, 255, u8(Atk::Trail), u8(b.kind), b.x, b.y, 0, 0, 0, b.yaw, u16(bossIdx_)});
        // from its last phase it slides down its own lane: along the first lane it froze (the way nearer its target), from
        // where it stands; its line on the floor first, then the charge (attack 2: enemies.cpp), stuck a moment after it
        const AttackDef& c = d.laneCharge;
        if (c.verb == Atk::Charge && phase >= d.laneChargePhase && b.state == EState::Moving && b.target < cfg_.players) {
            const int l = first;
            u16 way = atan2A(a_->laneY1[l] - a_->laneY0[l], a_->laneX1[l] - a_->laneX0[l]);
            const Player& tp = p_[b.target];
            const i32 off = angleDiff(way, atan2A(tp.y - b.y, tp.x - b.x));
            if ((off < 0 ? -off : off) > 16384) way = u16(way + 32768);
            b.attack = 2;
            b.state = EState::Windup;
            b.timer = maxv(1, c.windup);
            b.yaw = way;
            b.tx = b.x + dirX(way, c.range), b.ty = b.y + dirY(way, c.range);
            if (const int zi = addZone(ZoneKind::Telegraph); zi >= 0) {
                Zone& z = z_[zi];
                z.tele = Telegraph::Line, z.source = bossIdx_, z.x = b.x, z.y = b.y, z.angle = way, z.length = c.range, z.width = c.width;
                z.ticks = z.total = b.timer;
            }
            emit({Ev::TeleStart, 255, u8(Atk::Charge), u8(b.kind), b.x, b.y, b.tx, b.ty, b.timer, way, u16(bossIdx_)});
        }
    }
    // world 10, the Board: its pods (podKind) at the arena's sites.boss.nodes, once, at the boss's co-op health; its bar is
    // theirs and it is untouchable itself; none left, it is down (killEnemy brings its second stage). (The Mother Cap's node
    // arrays hold the pods' generations and full health: the Board has no nodes.)
    if (d.podKind >= 0 && a_->nodeCount > 0) {
        const int n = minv(8, a_->nodeCount);
        if (!podsUp_) {
            podsUp_ = true;
            for (int k = 0; k < n; ++k) {
                const int j = spawnEnemy(d.podKind, a_->nodeX[k], a_->nodeY[k], 0, false, 0);
                podIdx_[k] = j;
                if (j < 0) continue;
                Enemy& p = e_[j];
                p.maxHealth = p.health = maxv(kHp, i32(i64(p.maxHealth) * c_->t.bossHealthQ8[clampv(cfg_.players, 1, 4) - 1] / 256));
                p.yaw = atan2A(b.y - p.y, b.x - p.x);
                nodeGen_[k] = p.gen, nodeBack_[k] = p.maxHealth;
            }
        }
        i64 hp = 0, full = 0;
        int up = 0;
        for (int k = 0; k < n; ++k) {
            full += nodeBack_[k];
            const int j = podIdx_[k];
            if (j < 0 || e_[j].state == EState::Dead || e_[j].gen != nodeGen_[k]) continue;
            hp += e_[j].health, ++up;
        }
        b.maxHealth = i32(maxv<i64>(1, full)), b.health = i32(maxv<i64>(1, hp));
        b.guarded = 1;
        if (up == 0) {
            killEnemy(bossIdx_, -1, 0, 0, false);
            return;
        }
    }
    // arenaRule.sporeRain: a red disc near a hero every everySeconds, then the spores (as the Volatile affix's blast lands)
    if (d.rainEvery > 0 && fightTicks_ % d.rainEvery == 0) {
        const int s = hzRng_.range(0, cfg_.players - 1);
        if (p_[s].state != PState::Standing) return;
        const int zi = addZone(ZoneKind::Strike);
        if (zi < 0) return;
        Zone& z = z_[zi];
        z.owner = 255;
        z.x = p_[s].x + hzRng_.range(-kOne * 3, kOne * 3), z.y = p_[s].y + hzRng_.range(-kOne * 3, kOne * 3);
        z.radius = d.rainRadius, z.damage = 0, z.tele = Telegraph::Disc;
        z.ticks = z.total = maxv(2, d.rainWarn);
        z.dps = i32(i64(d.rainDamage) * b.damageQ8 / 256);
        z.source = -2;
    }
}

void World::tickChambers() {
    // the Queen-Regent (bosses.json chambers): she keeps to a chamber of the arena's sites.boss.chambers (in the rail arrays)
    // with her guards round her; nothing hurts her while one of them lives near her; after stayMax (by phase), or once she
    // has lost leaveShare of her health there, she goes under the floor to the next chamber round, and her guards come up
    // there with her (as many as the phase wants, less those still walking to her)
    Enemy& b = e_[bossIdx_];
    const EnemyDef& d = c_->enemies[b.kind];
    const int n = a_->railCount;
    if (n < 2) return;
    int phase = 0;
    for (int k = 0; k < d.phaseCount; ++k)
        if (i64(b.health) * 256 <= i64(b.maxHealth) * d.phaseBelowQ8[k]) phase = k;
    int near = 0, alive = 0;
    const i32 reach = c_->enemies[d.guardKind].guardRadius + kOne * 4;
    for (const Enemy& o : e_)
        if (o.state != EState::Dead && o.kind == d.guardKind) ++alive, near += within(o.x, o.y, b.x, b.y, reach);
    b.guarded = u8(near > 0 && !hopping_);
    if (b.state == EState::Arriving) return;
    if (hopping_) {
        if (b.state == EState::Leaping) return;
        hopping_ = false;
        chamberSince_ = -1;
    }
    if (chamberSince_ < 0) {  // up in a chamber: her guards come up round her
        chamberSince_ = fightTicks_, chamberHealth_ = b.health;
        const int want = d.guardsByPhase[phase] - alive;
        for (int k = 0; k < want; ++k) {
            const u16 a = u16(k * 65536 / maxv(1, want) + b.yaw);
            i32 x = b.x + dirX(a, b.radius + kOne * 2), y = b.y + dirY(a, b.radius + kOne * 2);
            pushOut(x, y, c_->enemies[d.guardKind].radius);
            const int j = spawnEnemy(d.guardKind, x, y, 0, false, 0);
            if (j >= 0) e_[j].ward = bossIdx_;
        }
        if (want > 0) b.guarded = 1;
        emit({Ev::Attack, 255, u8(Atk::Spawn), u8(b.kind), b.x, b.y, 0, 0, b.radius * 2, b.yaw, u16(bossIdx_)});
        return;
    }
    const bool tired = fightTicks_ - chamberSince_ >= d.stayByPhase[phase] ||
                       i64(chamberHealth_ - b.health) * 256 >= i64(b.maxHealth) * d.leaveShareQ8;
    if (!tired || b.state != EState::Moving) return;
    chamber_ = (chamber_ + 1) % n;
    hopping_ = true;
    b.state = EState::Leaping;
    b.tunnel = 1;
    b.timer = maxv(1, d.underTicks);
    b.px = b.x, b.py = b.y;
    b.tx = a_->railX[chamber_], b.ty = a_->railY[chamber_];
    b.yaw = atan2A(b.ty - b.y, b.tx - b.x);
    b.guarded = 0;
    if (const int zi = addZone(ZoneKind::Telegraph); zi >= 0) {
        Zone& z = z_[zi];
        z.tele = Telegraph::Disc, z.source = bossIdx_, z.x = b.tx, z.y = b.ty, z.radius = b.radius + kOne, z.ticks = z.total = b.timer;
    }
    emit({Ev::TeleStart, 255, u8(Atk::Slam), u8(b.kind), b.x, b.y, b.tx, b.ty, b.timer, b.yaw, u16(bossIdx_)});
}

void World::tickAffixes(int i) {
    Enemy& e = e_[i];
    const Tuning& t = c_->t;
    if (!e.affixes) return;
    // Regenerating: 3% a second after 3 s unhurt
    if ((e.affixes & kRegenerating) && tick_ - e.hurtTick > u32(t.regenAfterTicks) && e.health < e.maxHealth)
        e.health = minv(e.maxHealth, e.health + i32(i64(e.maxHealth) * t.regenQ16PerTick >> 16) + 1);
    // Shielded: the bubble returns after 6 s
    if ((e.affixes & kShielded) && e.bubble <= 0 && --e.bubbleWait <= 0) e.bubble = e.maxHealth * t.shieldedQ8 / 256;
    // Phasing: a 5 m blink toward its target every 4 s
    if ((e.affixes & kPhasing) && --e.blinkCd <= 0 && e.state == EState::Moving && e.target < cfg_.players) {
        e.blinkCd = t.phaseTicks;
        const u16 a = atan2A(p_[e.target].y - e.y, p_[e.target].x - e.x);
        const i32 ox = e.x, oy = e.y;
        e.x += dirX(a, t.phaseDist);
        e.y += dirY(a, t.phaseDist);
        pushOut(e.x, e.y, e.radius);
        e.px = e.x, e.py = e.y;
        emit({Ev::Blink, 255, 0, u8(e.kind), ox, oy, e.x, e.y, 0, 0, u16(i)});
    }
}

void World::netHeader(u32 tick, u8 phase, int wave, int mult, int sweeps, i32 fight, i32 drop, const i32* quadTicks, const int* quadSeats,
                      i32 ax, i32 ay, i32 objectiveQ8, int marksLeft, bool site, bool siteDown, i32 sx, i32 sy) {
    netClient_ = true;
    tick_ = tick;
    phase_ = Phase(phase <= u8(Phase::Failed) ? phase : u8(Phase::Fight));
    wave_ = clampv(wave, 0, maxv(0, k_->waveCount - 1));
    mult_ = clampv(mult, 0, 6);
    sweeps_ = sweeps;
    fightTicks_ = fight;
    dropTicks_ = drop;
    for (int q = 0; q < 4; ++q) {
        quad_[q] = maxv(0, quadTicks[q]);
        quadSeat_[q] = quadSeats[q] >= -1 && quadSeats[q] < cfg_.players ? quadSeats[q] : -1;
    }
    ax_ = ax, ay_ = ay;
    netObjectiveQ8_ = clampv(objectiveQ8, 0, 256);
    marksTotal_ = maxv(0, marksLeft);
    marksKilled_ = 0;
    siteX_ = sx, siteY_ = sy;
    siteTicks_ = site && !siteDown ? 1 : 0;
    siteDown_ = siteDown;
    alive_ = 0;
    for (const Enemy& e : e_) alive_ += e.state != EState::Dead;
}

void World::forceDown(int seat) {
    if (seat < 0 || seat >= cfg_.players) return;
    Player& p = p_[seat];
    if (p.state != PState::Standing) return;
    p.health = 0;
    p.state = PState::Down;
    p.bleed = c_->t.bleedTicks;
    p.claims = 0;
    p.claimTimer = 0;
    p.in = Input{};
    emit({Ev::HeroDown, u8(seat), 0, 0, p.x, p.y});
}

}  // namespace sq::sim
