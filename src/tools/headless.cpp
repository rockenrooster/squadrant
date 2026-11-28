// squadrant_headless: the simulation with no window (TECH_SPEC 2, 3.5, 10.3).
//   squadrant_headless [--pack x.sqpack] --sim bake [--contract 1.1] [--policy careful|novice|reckless] [--seeds 10]
//                      [--players 1] [--rank 0] [--trace-hurt]   (--trace-hurt: what the heroes' damage came from, a run each)
//   squadrant_headless --sim determinism      two runs of the same seed must hash the same every 600 ticks
//   squadrant_headless --sim soak [--minutes 10]   contracts back to back: no allocation, the cap never exceeded
//   squadrant_headless --sim stress           four reckless bots, the cap raised to 192: the tick's time
//   squadrant_headless --sim hash [--ticks 3600] [--seed 7]   prints the world's hash (sim_hash)
//   squadrant_headless --sim overtime [--players 4] [--level auto]   OVERTIME on 1.1: beats reached, the cap never exceeded
//   squadrant_headless --sim daily [--days 30] [--from 20261127]      the DAILY of each date, baked by the bot
//   squadrant_headless --render-music S,L [--seconds 20] --out x.wav   the band alone: song S (0 the theme) in layer L (0 Idle,
//                      1 Work, 2 Rush, 3 Boss), at the mixer's make-up (TECH_SPEC 7.5); tools\wav_metrics.py for its numbers
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>

#include "audio/band.h"
#include "audio/mixer.h"
#include "content/pack.h"
#include "core/log.h"
#include "core/tuning.h"
#include "game/content_load.h"
#include "game/coop.h"
#include "net/wire.h"
#include "sim/bot.h"
#include "sim/world.h"

using namespace sq;
using namespace sq::sim;

namespace {

const char* arg(int argc, char** argv, const char* name, const char* fallback) {
    for (int i = 1; i + 1 < argc; ++i)
        if (!std::strcmp(argv[i], name)) return argv[i + 1];
    return fallback;
}

// --render-music: the band alone into a 16-bit stereo WAV at 48 kHz
int renderMusic(const char* songLayer, double seconds, const char* out) {
    int song = 0, layer = 0;
    if (std::sscanf(songLayer, "%d,%d", &song, &layer) != 2 || song < 0 || song >= audio::Band::songCount() || layer < 0 || layer > 3) {
        std::fprintf(stderr, "headless: --render-music S,L: S 0..%d, L 0..3\n", audio::Band::songCount() - 1);
        return 2;
    }
    FILE* f = std::fopen(out, "wb");
    if (!f) return 1;
    static audio::Band band;
    band.init(48000);
    band.setSong(song);
    band.setLayer(layer);
    static float buf[2 * 1024], send[2 * 1024];
    static i16 pcm[2 * 1024];
    const float makeup = std::pow(10.0f, audio::kMakeupDb / 20.0f);  // the mixer's
    const u32 frames = u32(seconds * 48000.0);
    std::fseek(f, 44, SEEK_SET);
    for (u32 done = 0; done < frames;) {
        const int n = int(std::min<u32>(1024, frames - done));
        std::memset(buf, 0, sizeof buf);
        std::memset(send, 0, sizeof send);
        band.render(buf, send, n);
        for (int i = 0; i < 2 * n; ++i) {
            const float v = buf[i] * makeup * 32767.0f;
            pcm[i] = i16(v > 32767.0f ? 32767 : (v < -32768.0f ? -32768 : v));
        }
        std::fwrite(pcm, sizeof(i16), size_t(2 * n), f);
        done += u32(n);
    }
    const u32 data = frames * 4, riff = 36 + data, fmtLen = 16, rate = 48000, byteRate = 48000 * 4;
    const u16 fmt = 1, ch = 2, align = 4, bits = 16;
    std::fseek(f, 0, SEEK_SET);
    std::fwrite("RIFF", 1, 4, f), std::fwrite(&riff, 4, 1, f), std::fwrite("WAVEfmt ", 1, 8, f), std::fwrite(&fmtLen, 4, 1, f);
    std::fwrite(&fmt, 2, 1, f), std::fwrite(&ch, 2, 1, f), std::fwrite(&rate, 4, 1, f), std::fwrite(&byteRate, 4, 1, f);
    std::fwrite(&align, 2, 1, f), std::fwrite(&bits, 2, 1, f), std::fwrite("data", 1, 4, f), std::fwrite(&data, 4, 1, f);
    std::fclose(f);
    std::printf("render-music: %s, layer %d, %.0f s to %s\n", audio::Band::songName(song), layer, seconds, out);
    return 0;
}

int g_level = 1;  // --level N, or 0 for auto
bool g_overtime = false;

struct Run {
    bool finished = false;
    int ticks = 0, downs = 0, bledOut = 0, sweeps = 0, peakAlive = 0, kills = 0, beats = 0;
    int hazards = 0;  // the arena's hazards that went off (Ev::Hazard)
    int shots = 0, hits = 0;  // the heroes' shots (a shotgun's pellets count once) and their hits on enemies
    i32 damageTaken = 0;
    u64 hash = 0;
};

bool g_traceHurt = false;

// --trace-hurt: a hero's hurt put down to the enemy within 3 m of where it came from (the nearest), else a pool or trail on
// the ground there, else the arena's hazards and the rest
void traceHurt(const World& w, const Event& e, i64* by, int kinds) {
    int best = -1;
    i64 bd = sq64(kOne * 3);
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& o = w.enemy(i);
        if (o.state == EState::Dead) continue;
        const i64 d2 = dist2(o.x, o.y, e.x2, e.y2);
        if (d2 <= bd) bd = d2, best = o.kind;
    }
    if (best < 0)
        for (int zi = 0; zi < kMaxZones; ++zi) {
            const Zone& z = w.zone(zi);
            if (z.kind == ZoneKind::Pool && within(z.x, z.y, e.x2, e.y2, z.radius + kOne / 2)) best = kinds + (z.length == 2 ? 1 : 0);
        }
    if (best < 0) best = kinds + 2;
    by[best] += e.value;
}

Run play(const Content& c, int contract, int players, BotPolicy policy, u64 seed, int rank, int maxTicks, int tier, u64* hashes,
         int hashEvery) {
    static World w;
    i64 hurtBy[kMaxEnemyKinds + 3] = {};
    int arrived[kMaxEnemyKinds] = {};
    int inAcid = 0;  // ticks seat 0 stood on acid ground (world 9)
    int bossTicks = 0, guardedTicks = 0, nearBoss = 0;  // a boss up: ticks it was guarded, ticks seat 0 was within 12 m of it
    WorldConfig cfg;
    cfg.content = &c;
    cfg.contract = contract;
    cfg.players = players;
    cfg.seed = seed;
    cfg.rank = rank;
    cfg.tier = tier;
    cfg.endless = cfg.overtime = g_overtime;
    for (int s = 0; s < 4; ++s) cfg.hero[s] = s % c.heroCount;
    // --level: the two guns' level (auto: what spending the pay on them buys by this contract, GAME_DESIGN 9)
    if (g_level != 1) {
        const int idx = c.contracts[contract].index;
        const int L = g_level > 0 ? g_level : clampv(1 + (idx - 1) * 9 / 100, 1, 10);
        double q = 256;
        for (int k = 1; k < L; ++k) q *= 1.12;
        for (int s = 0; s < 4; ++s) cfg.weaponDamageQ8[s][0] = cfg.weaponDamageQ8[s][1] = i32(q);
    }
    w.init(cfg);
    Bot bots[4];
    for (int s = 0; s < players; ++s) bots[s].init(s, policy, seed);
    Run r;
    Input in[4];
    i32 lastHealth[4] = {};
    for (int s = 0; s < players; ++s) lastHealth[s] = w.player(s).health + w.player(s).shield;
    int h = 0;
    while (w.phase() != Phase::Done && w.phase() != Phase::Failed && r.ticks < maxTicks) {
        for (int s = 0; s < players; ++s) in[s] = bots[s].think(w);
        w.tick(in);
        ++r.ticks;
        r.peakAlive = maxv(r.peakAlive, w.aliveCount());
        if (g_traceHurt && w.player(0).state == PState::Standing) {
            const HazardDef* g = w.groundHazard(w.player(0).x, w.player(0).y);
            inAcid += g && g->kind == u8(Hz::Acid);
        }
        if (g_traceHurt)
            for (int i = 0; i < kMaxEnemies; ++i) {
                const Enemy& o = w.enemy(i);
                if (o.state == EState::Dead || o.mark != 2) continue;
                ++bossTicks;
                guardedTicks += o.guarded != 0;
                nearBoss += within(o.x, o.y, w.player(0).x, w.player(0).y, kOne * 12);
                break;
            }
        for (int k = 0; k < w.eventCount(); ++k) {
            const Event& e = w.event(k);
            if (e.type == Ev::HeroDown) ++r.downs;
            if (e.type == Ev::HeroHurt) r.damageTaken += e.value;
            if (e.type == Ev::HeroHurt && g_traceHurt) traceHurt(w, e, hurtBy, c.enemyCount);
            if (e.type == Ev::Arrive && e.kind < kMaxEnemyKinds) ++arrived[e.kind];
            if (e.type == Ev::Kill) ++r.kills;
            if (e.type == Ev::Shot) ++r.shots;
            if (e.type == Ev::Hazard) ++r.hazards;
            if (e.type == Ev::Hit && e.seat < 4) ++r.hits;
        }
        if (hashes && hashEvery > 0 && r.ticks % hashEvery == 0) hashes[h++] = w.hash();
    }
    for (int s = 0; s < players; ++s) r.bledOut += w.player(s).state == PState::BledOut;
    (void)lastHealth;
    if (g_traceHurt) {
        std::printf("  hurt %s seed %llu (%d s):", c.contracts[contract].id, (unsigned long long)seed, r.ticks / 60);
        for (int k = 0; k < c.enemyCount + 3; ++k)
            if (hurtBy[k] > 0)
                std::printf(" %s %lld", k < c.enemyCount ? c.enemies[k].id : (k == c.enemyCount ? "pool" : k == c.enemyCount + 1 ? "acid-pool" : "other"),
                            (long long)(hurtBy[k] / kHp));
        std::printf("  | came (peak %d):", r.peakAlive);
        for (int k = 0; k < c.enemyCount; ++k)
            if (arrived[k] > 0) std::printf(" %s %d", c.enemies[k].id, arrived[k]);
        if (w.bossHealthShare() >= 0) std::printf("  | boss left %d%%", w.bossHealthShare() * 100 / 256);
        if (inAcid > 0) std::printf("  | in acid %d%%", inAcid * 100 / maxv(1, r.ticks));
        if (bossTicks > 0) std::printf("  | boss guarded %d%%, hero near it %d%%", guardedTicks * 100 / bossTicks, nearBoss * 100 / bossTicks);
        if (w.phase() != Phase::Done) {  // a run that did not finish: who was still about at the end, and where
            std::printf("  | left:");
            for (int i = 0, n = 0; i < kMaxEnemies && n < 6; ++i)
                if (w.enemy(i).state != EState::Dead)
                    std::printf(" %s (%.1f, %.1f)%s", c.enemies[w.enemy(i).kind].id, double(w.enemy(i).x) / kOne, double(w.enemy(i).y) / kOne,
                                w.enemy(i).dome > 0 ? " dome" : ""),
                        ++n;
            std::printf("  hero (%.1f, %.1f)", double(w.player(0).x) / kOne, double(w.player(0).y) / kOne);
        }
        std::printf("\n");
    }
    r.finished = w.phase() == Phase::Done;
    r.beats = w.beatsPlayed();
    r.sweeps = w.sweeps();
    r.hash = w.hash();
    return r;
}

}  // namespace

int main(int argc, char** argv) {
    if (const char* rm = arg(argc, argv, "--render-music", nullptr))
        return renderMusic(rm, std::atof(arg(argc, argv, "--seconds", "20")), arg(argc, argv, "--out", "music.wav"));
    const char* packPath = arg(argc, argv, "--pack", "build/desktop-dev/squadrant.sqpack");
    FILE* f = std::fopen(packPath, "rb");
    if (!f) {
        std::fprintf(stderr, "headless: cannot read %s\n", packPath);
        return 1;
    }
    std::fseek(f, 0, SEEK_END);
    const long n = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    u8* data = static_cast<u8*>(std::malloc(size_t(n)));
    if (std::fread(data, 1, size_t(n), f) != size_t(n)) return 1;
    std::fclose(f);
    Pack pack;
    if (!pack.open(data, u64(n))) return 1;
    const PackEntry t = pack.find("tuning"), tx = pack.find("text");
    if (!tuningLoad(t.data, t.size) || !textLoad(tx.data, tx.size)) return 1;
    for (int i = 1; i + 1 < argc; ++i)  // --set name=value, as the game's (a tuning experiment without a rebuild)
        if (!std::strcmp(argv[i], "--set") && !setTuningPair(argv[i + 1])) {
            std::fprintf(stderr, "headless: --set %s: unknown name or bad value\n", argv[i + 1]);
            return 2;
        }
    static Content c;
    if (!loadContent(pack, c)) return 1;
    const char* mode = arg(argc, argv, "--sim", "bake");
    const char* pol = arg(argc, argv, "--policy", "careful");
    const BotPolicy policy = !std::strcmp(pol, "novice") ? BotPolicy::Novice : (!std::strcmp(pol, "reckless") ? BotPolicy::Reckless : BotPolicy::Careful);
    const int contract = maxv(0, contractIndex(c, arg(argc, argv, "--contract", "1.1")));
    const int players = clampv(std::atoi(arg(argc, argv, "--players", "1")), 1, 4);
    const int rank = std::atoi(arg(argc, argv, "--rank", "0"));
    const int maxTicks = 60 * 60 * 15;
    const char* lv = arg(argc, argv, "--level", "1");
    for (int k = 1; k < argc; ++k) g_traceHurt |= !std::strcmp(argv[k], "--trace-hurt");
    g_level = !std::strcmp(lv, "auto") ? 0 : std::atoi(lv);

    if (!std::strcmp(arg(argc, argv, "--net", ""), "soak")) {
        // P3: a host and three bot clients on the in-process loopback network, simulated time (TECH_SPEC 8.5)
        const double minutes = std::atof(arg(argc, argv, "--minutes", "3"));
        net::NetSim ns;
        if (!net::parseNetSim(arg(argc, argv, "--netsim", ""), ns) && arg(argc, argv, "--netsim", "")[0]) return 2;
        net::wireUseSimClock(true);
        i64 now = 1000000;
        net::wireSetSimTimeUs(now);
        static CoopSession host, cl[3];
        static World hw, cw[3];
        CoopKit kit;
        const u64 hash = pack.contentHash();
        if (!host.host("HOST", kit, hash, net::WireKind::Loopback, ns)) return 1;
        for (int k = 0; k < 3; ++k)
            if (!cl[k].join((127u << 24) | 1u, net::kGamePort, "BOT", kit, hash, net::WireKind::Loopback, ns)) return 1;
        Bot bots[4];
        for (int s = 0; s < 4; ++s) bots[s].init(s, BotPolicy::Careful, 99 + u64(s));
        const int total = int(minutes * 3600);
        int ticks = 0, started = 0;
        u64 sent0 = 0, worstSecond = 0, secondBytes = 0;
        double errSum = 0, errWorst = 0;
        int errN = 0;
        WorldConfig cfg;
        for (int guard = 0; guard < total + 3600; ++guard) {
            now += 1000000 / 60;
            net::wireSetSimTimeUs(now);
            host.poll(hw, c);
            for (int k = 0; k < 3; ++k) {
                cl[k].poll(cw[k], c);
                if (cl[k].started()) cw[k].init(cl[k].startConfig());
            }
            if (host.phase() == CoopSession::Phase::Lobby && host.seated() == 4 && !started) {
                host.start(cfg, 4242, c, true);
                hw.init(cfg);
                started = 1;
                sent0 = host.bytesSent();
            }
            if (!started) continue;
            Input in[4];
            in[0] = bots[0].think(hw);
            for (int k = 0; k < 3; ++k)
                if (cw[k].players() > 0) cl[k].clientSend(bots[k + 1].think(cw[k]));
            host.hostInputs(in, 4);
            hw.tick(in);
            host.hostAfterTick(hw);
            host.hostSend(hw);
            ++ticks;
            // the bytes of each second; the enemies' error on client 1 against the host, in metres
            secondBytes = host.bytesSent() - sent0;
            if (ticks % 60 == 0) {
                worstSecond = maxv<u64>(worstSecond, secondBytes);
                sent0 = host.bytesSent();
                double e = 0;
                int n = 0;
                for (int i = 0; i < kMaxEnemies; ++i) {
                    const Enemy& a = hw.enemy(i), &b = cw[0].enemy(i);
                    if (a.state == EState::Dead || b.state == EState::Dead) continue;
                    e += double(length(a.x - b.x, a.y - b.y)) / kOne;
                    ++n;
                }
                if (n) {
                    errSum += e / n, ++errN;
                    errWorst = e / n > errWorst ? e / n : errWorst;
                }
            }
            if (ticks >= total) break;
        }
        // the fuzz: random datagrams as snapshots must all be refused, without a crash
        u32 accepted = 0;
        static u8 junk[2048];
        SimRng fr;
        fr.seed(7, 9);
        for (int k = 0; k < 20000; ++k) {
            const u32 n = 1 + fr.next() % sizeof junk;
            for (u32 b = 0; b < n; ++b) junk[b] = u8(fr.next());
            junk[0] = 'W';
            accepted += cl[0].applySnapshot(junk, n, cw[0]);
        }
        const double perClientKbit = double(worstSecond) * 8.0 / 1000.0 / 3.0;
        std::printf("SQNET {\"mode\":\"soak\",\"ticks\":%d,\"started\":%d,\"snapshots\":[%u,%u,%u],\"malformed\":[%u,%u,%u,%u],"
                    "\"worstSecondKbitPerClient\":%.0f,\"enemyErrorMeanM\":%.2f,\"enemyErrorWorstM\":%.2f,\"fuzzAccepted\":%u,\"alive\":%d}\n",
                    ticks, started, cl[0].snapshotsIn(), cl[1].snapshotsIn(), cl[2].snapshotsIn(), host.malformed(), cl[0].malformed(),
                    cl[1].malformed(), cl[2].malformed(), perClientKbit, errN ? errSum / errN : 0.0, errWorst, accepted, hw.aliveCount());
        return started && accepted == 0 && cl[0].snapshotsIn() > u32(ticks / 6) ? 0 : 1;
    }
    if (!std::strcmp(mode, "overtime")) {
        // P8: OVERTIME until the squad falls or an hour passes; the alive cap must hold however big the budget grows
        g_overtime = true;
        const int seeds = maxv(1, std::atoi(arg(argc, argv, "--seeds", "3")));
        const int cap = c.t.aliveCap[2];
        int worstBeats = 1 << 30, bestBeats = 0, peak = 0;
        for (int s = 0; s < seeds; ++s) {
            const Run r = play(c, contract, players, policy, u64(3000 + s), 0, 60 * 60 * 60, 2, nullptr, 0);
            worstBeats = minv(worstBeats, r.beats), bestBeats = maxv(bestBeats, r.beats), peak = maxv(peak, r.peakAlive);
            std::printf("  seed %d: %d beats in %.0f s, %d kills, peak %d alive\n", 3000 + s, r.beats, r.ticks / 60.0, r.kills, r.peakAlive);
        }
        std::printf("SQSIM {\"mode\":\"overtime\",\"players\":%d,\"seeds\":%d,\"beatsMin\":%d,\"beatsMax\":%d,\"peakAlive\":%d,\"cap\":%d}\n",
                    players, seeds, worstBeats, bestBeats, peak, cap);
        return peak <= cap ? 0 : 1;
    }
    if (!std::strcmp(mode, "daily")) {
        // P8: the DAILY of each of N dates from --from, baked by the bot at the guns' expected level
        const int days = maxv(1, std::atoi(arg(argc, argv, "--days", "30")));
        int date = std::atoi(arg(argc, argv, "--from", "20261127"));
        int done = 0;
        for (int d = 0; d < days; ++d) {
            const int k = dailyContractIndex(c, date);
            const Run r = play(c, k, players, policy, dailySeed(date), 0, maxTicks, 2, nullptr, 0);
            done += r.finished;
            std::printf("  %d: %s %s in %.0f s (par %d)\n", date, c.contracts[k].id, r.finished ? "finished" : "FAILED", r.ticks / 60.0,
                        c.contracts[k].parTicks / 60);
            // the next date (days of the month by the Gregorian rule)
            int y = date / 10000, m = date / 100 % 100, dd = date % 100;
            static const int kDays[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
            const int len = kDays[m - 1] + (m == 2 && ((y % 4 == 0 && y % 100 != 0) || y % 400 == 0));
            if (++dd > len) dd = 1, ++m;
            if (m > 12) m = 1, ++y;
            date = y * 10000 + m * 100 + dd;
        }
        std::printf("SQSIM {\"mode\":\"daily\",\"days\":%d,\"finished\":%d}\n", days, done);
        return 0;
    }
    if (!std::strcmp(mode, "bake")) {
        const int seeds = maxv(1, std::atoi(arg(argc, argv, "--seeds", "10")));
        int done = 0, sweeps = 0, downs = 0, bled = 0, peak = 0;
        long long shots = 0, hits = 0;
        double secs = 0;
        for (int s = 0; s < seeds; ++s) {
            const Run r = play(c, contract, players, policy, u64(1000 + s), rank, maxTicks, 2, nullptr, 0);
            shots += r.shots, hits += r.hits;
            done += r.finished;
            sweeps += r.sweeps;
            downs += r.downs;
            bled += r.bledOut;
            peak = maxv(peak, r.peakAlive);
            secs += r.ticks / 60.0;
            std::printf("  seed %d: %s in %.0f s, %d kills, %d Sweeps, %d downs, damage taken %d, peak %d alive, %d hazard events\n", 1000 + s,
                        r.finished ? "finished" : "FAILED", r.ticks / 60.0, r.kills, r.sweeps, r.downs, r.damageTaken / kHp, r.peakAlive,
                        r.hazards);
        }
        const double par = c.contracts[contract].parTicks / 60.0;
        std::printf("SQSIM {\"mode\":\"bake\",\"contract\":\"%s\",\"policy\":\"%s\",\"players\":%d,\"seeds\":%d,\"finished\":%d,"
                    "\"meanSeconds\":%.1f,\"par\":%.0f,\"timeVsPar\":%.2f,\"sweeps\":%.1f,\"downs\":%.1f,\"bledOut\":%d,\"peakAlive\":%d,"
                    "\"hitsPerShot\":%.2f}\n",
                    c.contracts[contract].id, pol, players, seeds, done, secs / seeds, par, secs / seeds / par, double(sweeps) / seeds,
                    double(downs) / seeds, bled, peak, shots ? double(hits) / double(shots) : 0.0);
        return 0;
    }
    if (!std::strcmp(mode, "campaign")) {
        // every contract with the policy over a few seeds: one line each, then the totals (P7, P8's bake table)
        const int seeds = maxv(1, std::atoi(arg(argc, argv, "--seeds", "2")));
        const char* only = arg(argc, argv, "--world", "");
        int done = 0, runs = 0, outside = 0;
        static const char* kTypes[] = {"SW", "HO", "HA", "HU", "NE", "SA", "BL", "RU", "LC", "BO", "PD"};
        for (int k = 0; k < c.contractCount; ++k) {
            const ContractDef& cd = c.contracts[k];
            if (only[0] && cd.world != std::atoi(only)) continue;
            int fin = 0;
            double secs = 0;
            int downs = 0;
            for (int s = 0; s < seeds; ++s) {
                const Run r = play(c, k, players, policy, u64(2000 + s), rank, maxTicks, 2, nullptr, 0);
                fin += r.finished;
                secs += r.ticks / 60.0;
                downs += r.downs;
            }
            const double ratio = secs / seeds / (cd.parTicks / 60.0);
            const bool in = fin == seeds && ratio >= 0.8 && ratio <= 1.3;
            outside += !in;
            done += fin;
            runs += seeds;
            std::printf("  %-5s %s %d/%d  %.0f s (par %.0f, x%.2f)  downs %.1f%s\n", cd.id, kTypes[int(cd.type)], fin, seeds, secs / seeds,
                        cd.parTicks / 60.0, ratio, double(downs) / seeds, in ? "" : "  OUTSIDE");
        }
        std::printf("SQSIM {\"mode\":\"campaign\",\"policy\":\"%s\",\"runs\":%d,\"finished\":%d,\"outsideWindow\":%d}\n", pol, runs, done, outside);
        return 0;
    }
    if (!std::strcmp(mode, "determinism") || !std::strcmp(mode, "hash")) {
        const int ticksN = std::atoi(arg(argc, argv, "--ticks", "3600"));
        const u64 seed = u64(std::atoll(arg(argc, argv, "--seed", "7")));
        static u64 a[2000], b[2000];
        const Run r1 = play(c, contract, 4, BotPolicy::Careful, seed, 0, ticksN, 2, a, 60);
        if (!std::strcmp(mode, "hash")) {
            std::printf("SQSIM sim_hash %016llx after %d ticks\n", (unsigned long long)r1.hash, r1.ticks);
            return 0;
        }
        const Run r2 = play(c, contract, 4, BotPolicy::Careful, seed, 0, ticksN, 2, b, 60);
        int bad = 0;
        for (int k = 0; k < r1.ticks / 60; ++k) bad += a[k] != b[k];
        bad += r1.hash != r2.hash;
        std::printf("SQSIM {\"mode\":\"determinism\",\"ticks\":%d,\"mismatches\":%d,\"hash\":\"%016llx\"}\n", r1.ticks, bad,
                    (unsigned long long)r1.hash);
        return bad ? 1 : 0;
    }
    if (!std::strcmp(mode, "soak") || !std::strcmp(mode, "stress")) {
        const bool stress = !std::strcmp(mode, "stress");
        const double minutes = std::atof(arg(argc, argv, "--minutes", stress ? "2" : "10"));
        const int total = int(minutes * 3600);
        const u64 allocs0 = allocationCount();
        int ran = 0, contracts = 0, worstAlive = 0;
        double worstMs = 0, sumMs = 0;
        static double times[200000];
        int nt = 0;
        static World w;
        while (ran < total) {
            WorldConfig cfg;
            cfg.content = &c;
            cfg.contract = contract;
            cfg.players = 4;
            cfg.seed = u64(77 + contracts);
            cfg.tier = 2;
            cfg.endless = stress;
            for (int s = 0; s < 4; ++s) cfg.hero[s] = s % c.heroCount;
            w.init(cfg);
            Bot bots[4];
            for (int s = 0; s < 4; ++s) bots[s].init(s, stress ? BotPolicy::Reckless : BotPolicy::Careful, cfg.seed);
            Input in[4];
            while (w.phase() != Phase::Done && w.phase() != Phase::Failed && ran < total) {
                for (int s = 0; s < 4; ++s) in[s] = bots[s].think(w);
                const auto t0 = std::chrono::steady_clock::now();
                w.tick(in);
                const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
                worstMs = ms > worstMs ? ms : worstMs;
                sumMs += ms;
                if (nt < 200000) times[nt++] = ms;
                worstAlive = maxv(worstAlive, w.aliveCount());
                ++ran;
            }
            ++contracts;
        }
        std::sort(times, times + nt);
        const double p95 = nt ? times[nt * 95 / 100] : 0;
        const u64 allocs = allocationCount() - allocs0;
        std::printf("SQSIM {\"mode\":\"%s\",\"ticks\":%d,\"contracts\":%d,\"allocations\":%llu,\"peakAlive\":%d,\"cap\":%d,"
                    "\"tickMsMean\":%.3f,\"tickMsP95\":%.3f,\"tickMsWorst\":%.3f}\n",
                    mode, ran, contracts, (unsigned long long)allocs, worstAlive, c.t.aliveCap[2], sumMs / maxv(1, ran), p95, worstMs);
        return allocs == 0 && worstAlive <= c.t.aliveCap[2] ? 0 : 1;
    }
    std::fprintf(stderr, "headless: unknown --sim %s\n", mode);
    return 2;
}
