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
    // HOLD's beacon: between the pod and the middle
    beaconX_ = a_->podX / 3;
    beaconY_ = a_->podY / 3 + kOne * 2;
}

i32 World::objectiveQ8() const {
    if (netClient_) return netObjectiveQ8_;
    switch (k_->type) {
        case Mission::Hold:
        case Mission::LastCall:
        case Mission::Payday: return i32(i64(objective_) * 256 / objectiveTotal_);
        case Mission::Hunt: return marksTotal_ ? marksKilled_ * 256 / marksTotal_ : 0;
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
        case Mission::LastCall: {
            ++objective_;
            // the pod's site is marked 20 s before it lands; then everyone standing must reach its ring
            if (!siteTicks_ && !siteDown_ && objective_ >= objectiveTotal_ - 20 * kTicksPerSecond) {
                const ArenaDef::Spawner& sp = a_->spawners[dirRng_.range(0, a_->spawnerCount - 1)];
                siteX_ = sp.x / 2, siteY_ = sp.y / 2;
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
                const int i = spawnEnemy(k_->bossKind, a_->spawners[best].x, a_->spawners[best].y, k_->bossAffixes, true, 1);
                if (i >= 0) {
                    e_[i].mark = 2;
                    bossSpawned_ = true;
                    emit({Ev::Mark, 255, 1, u8(k_->bossKind), e_[i].x, e_[i].y, 0, 0, 0, 0, u16(i)});
                }
            }
            if (bossDead_) {
                phase_ = Phase::Done;
                emit({Ev::End, 255, 1, 0});
            }
            break;
        default: break;
    }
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
