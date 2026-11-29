#include "game/coop.h"

#include <cstdio>
#include <cstring>

#include "core/log.h"

namespace sq {

namespace sim {
// The world's insides for the session: the host reads them into snapshots, a client writes them back.
struct WorldAccess {
    static Player* players(World& w) { return w.p_; }
    static Enemy* enemies(World& w) { return w.e_; }
    static Projectile* projectiles(World& w) { return w.pr_; }
    static Zone* zones(World& w) { return w.z_; }
    static Pickup* pickups(World& w) { return w.pk_; }
    static void setEvents(World& w, const Event* ev, int n) {
        w.evCount_ = 0;
        for (int i = 0; i < n && i < kMaxEvents; ++i) w.ev_[w.evCount_++] = ev[i];
    }
    static World& mut(const World& w) { return const_cast<World&>(w); }
};
}  // namespace sim

namespace {

using namespace sim;

enum Msg : u8 { kHello = 'H', kRefuse = 'R', kLobby = 'L', kReady = 'Y', kStart = 'S', kInput = 'I', kWorld = 'W', kChoice = 'C' };

struct Writer {
    u8* p;
    int n = 0, cap;
    bool ok = true;
    void bytes(const void* d, int k) {
        if (n + k > cap) {
            ok = false;
            return;
        }
        std::memcpy(p + n, d, size_t(k));
        n += k;
    }
    void u8v(u32 v) { const u8 b = u8(v); bytes(&b, 1); }
    void u16v(u32 v) { const u16 b = u16(v); bytes(&b, 2); }
    void i16v(i32 v) { const i16 b = i16(clampv(v, -32768, 32767)); bytes(&b, 2); }
    void u32v(u32 v) { bytes(&v, 4); }
    void i32v(i32 v) { bytes(&v, 4); }
    void u64v(u64 v) { bytes(&v, 8); }
};

struct Reader {
    const u8* p;
    u32 n, at = 0;
    bool ok = true;
    void bytes(void* d, u32 k) {
        if (at + k > n) {
            ok = false;
            std::memset(d, 0, k);
            return;
        }
        std::memcpy(d, p + at, k);
        at += k;
    }
    u32 u8v() { u8 b = 0; bytes(&b, 1); return b; }
    u32 u16v() { u16 b = 0; bytes(&b, 2); return b; }
    i32 i16v() { i16 b = 0; bytes(&b, 2); return b; }
    u32 u32v() { u32 b = 0; bytes(&b, 4); return b; }
    i32 i32v() { i32 b = 0; bytes(&b, 4); return b; }
    u64 u64v() { u64 b = 0; bytes(&b, 8); return b; }
};

void writeKit(Writer& w, const CoopKit& k) {
    w.u8v(k.hero), w.u8v(k.primary), w.u8v(k.heavy), w.u8v(k.gadget), w.u8v(k.suit), w.u8v(k.aimHelp);
    w.u16v(k.damageQ8[0]), w.u16v(k.damageQ8[1]);
}
CoopKit readKit(Reader& r) {
    CoopKit k;
    k.hero = u8(r.u8v()), k.primary = u8(r.u8v()), k.heavy = u8(r.u8v()), k.gadget = u8(r.u8v()), k.suit = u8(r.u8v()), k.aimHelp = u8(r.u8v());
    k.damageQ8[0] = u16(r.u16v()), k.damageQ8[1] = u16(r.u16v());
    return k;
}
// positions travel in 4 mm steps
i32 pos(i32 v) { return v / 4; }
i32 unpos(i32 v) { return v * 4; }

}  // namespace

bool CoopSession::host(const char* name, const CoopKit& kit, u64 contentHash, net::WireKind wire, const net::NetSim& sim) {
    leave();
    if (!net::netInit()) return false;
    netHeld_ = true;
    if (!link_.listen("", net::kGamePort, 3, wire, sim)) {
        std::snprintf(why_, sizeof why_, "CANNOT HOST: THE GAME PORT IS IN USE, OR THERE IS NO NETWORK");
        leave();
        return false;
    }
    if (!beacon_.start(wire, sim)) SQ_WARN("coop: no beacon (the room is still joinable by code or address)");
    role_ = Role::Host;
    phase_ = Phase::Lobby;
    hash_ = contentHash;
    kit_ = kit;
    std::snprintf(name_, sizeof name_, "%s", name);
    for (CoopSeat& s : seats_) s = CoopSeat{};
    seats_[0].taken = true;
    seats_[0].ready = true;
    seats_[0].kit = kit;
    std::snprintf(seats_[0].name, sizeof seats_[0].name, "%s", name);
    seat_ = 0;
    const u32 ip = net::preferredLocalIPv4();
    code_ = u16(ip & 0xFFFFu);
    why_[0] = 0;
    SQ_TAG("SQNET", "hosting on port %u", unsigned(net::kGamePort));
    return true;
}

bool CoopSession::join(u32 ip, u16 port, const char* name, const CoopKit& kit, u64 contentHash, net::WireKind wire, const net::NetSim& sim) {
    leave();
    if (!net::netInit()) return false;
    netHeld_ = true;
    char addr[24];
    std::snprintf(addr, sizeof addr, "%u.%u.%u.%u", ip >> 24, (ip >> 16) & 255u, (ip >> 8) & 255u, ip & 255u);
    if (!link_.connect(addr, port ? port : net::kGamePort, wire, sim, net::kProtocolVersion)) {
        std::snprintf(why_, sizeof why_, "CANNOT REACH %s", addr);
        leave();
        return false;
    }
    role_ = Role::Client;
    phase_ = Phase::Joining;
    hash_ = contentHash;
    kit_ = kit;
    std::snprintf(name_, sizeof name_, "%s", name);
    for (CoopSeat& s : seats_) s = CoopSeat{};
    why_[0] = 0;
    SQ_TAG("SQNET", "joining %s", addr);
    return true;
}

void CoopSession::leave() {
    if (link_.open()) {
        for (u32 p = 0; p < net::kMaxLinkPeers; ++p)
            if (link_.connected(p)) link_.disconnect(p, 0);
        link_.flush();
        link_.close();
    }
    beacon_.stop();
#if SQ_WEB
    if (role_ != Role::None) net::pageLeave();
#endif
    if (netHeld_) net::netShutdown();
    netHeld_ = false;
    role_ = Role::None;
    phase_ = Phase::Idle;
    evCount_ = 0;
    for (auto& p : pressSeen_) p[0] = p[1] = p[2] = p[3] = 0;
    for (u8& p : presses_) p = 0;
}

int CoopSession::seated() const {
    int n = 0;
    for (const CoopSeat& s : seats_) n += s.taken;
    return n;
}

void CoopSession::clampKit(CoopKit& k, const Content& c) const {
    // trust, but no nonsense (TECH_SPEC 8.3): every index inside its table, the damage what a save can hold
    k.hero = u8(minv<int>(k.hero, c.heroCount - 1));
    k.primary = u8(minv<int>(k.primary, c.weaponCount - 1));
    k.heavy = u8(minv<int>(k.heavy, c.weaponCount - 1));
    k.gadget = u8(minv<int>(k.gadget, c.gadgetCount - 1));
    k.suit = u8(minv<int>(k.suit, c.suitCount - 1));
    k.aimHelp = k.aimHelp ? 1 : 0;
    for (u16& d : k.damageQ8) d = u16(clampv<int>(d, 256, 1024));
}

void CoopSession::sendLobby() {
    // each client its own copy (its seat number in it)
    for (int s = 1; s < 4; ++s) {
        if (!seats_[s].taken || seats_[s].peer < 0) continue;
        u8 buf[256];
        Writer w{buf, 0, int(sizeof buf)};
        w.u8v(kLobby);
        w.u8v(u8(s));
        w.u16v(u16(contract_));
        w.u8v(u8(rank_));
        for (const CoopSeat& t : seats_) {
            w.u8v(u8((t.taken ? 1 : 0) | (t.ready ? 2 : 0)));
            w.bytes(t.name, 16);
            writeKit(w, t.kit);
        }
        if (w.ok) link_.send(u32(seats_[s].peer), net::kChControl, buf, u32(w.n), true);
    }
}

void CoopSession::setChoice(int contract, int rank) {
    if (role_ != Role::Host) return;
    if (contract == contract_ && rank == rank_) return;
    contract_ = contract;
    rank_ = rank;
    sendLobby();
}

void CoopSession::setReady(bool ready) {
    if (role_ != Role::Client) return;
    const u8 msg[2] = {kReady, u8(ready ? 1 : 0)};
    link_.send(0, net::kChControl, msg, 2, true);
}

bool CoopSession::start(WorldConfig& cfg, u64 seed, const Content& content, bool endless) {
    if (role_ != Role::Host || phase_ != Phase::Lobby) return false;
    // the seats are packed from 0 (the lobby keeps them so)
    int players = 0;
    for (int s = 0; s < 4; ++s)
        if (seats_[s].taken) players = s + 1;
    cfg = WorldConfig{};
    cfg.content = &content;
    cfg.contract = contract_;
    cfg.players = players;
    cfg.seed = seed;
    cfg.rank = rank_;
    cfg.endless = endless;
    for (int s = 0; s < players; ++s) {
        CoopKit k = seats_[s].kit;
        clampKit(k, content);
        cfg.hero[s] = k.hero, cfg.primary[s] = k.primary, cfg.heavy[s] = k.heavy, cfg.gadget[s] = k.gadget, cfg.suit[s] = k.suit;
        cfg.weaponDamageQ8[s][0] = k.damageQ8[0], cfg.weaponDamageQ8[s][1] = k.damageQ8[1];
        cfg.aimHelp[s] = k.aimHelp;
    }
    u8 buf[128];
    Writer w{buf, 0, int(sizeof buf)};
    w.u8v(kStart);
    w.u64v(seed);
    w.u16v(u16(contract_));
    w.u8v(u8(rank_));
    w.u8v(u8(players));
    w.u8v(u8(cfg.tier));
    for (int s = 0; s < players; ++s) {
        CoopKit k = seats_[s].kit;
        clampKit(k, content);
        writeKit(w, k);
    }
    for (int s = 1; s < 4; ++s)
        if (seats_[s].taken && seats_[s].peer >= 0) link_.send(u32(seats_[s].peer), net::kChControl, buf, u32(w.n), true);
    link_.flush();
    startCfg_ = cfg;
    phase_ = Phase::Running;
    evCount_ = 0;
    ticks_ = 0;
    for (auto& p : pressSeen_) p[0] = p[1] = p[2] = p[3] = 0;
    for (auto& in : lastIn_) in = Input{};
    return true;
}

void CoopSession::hostInputs(Input* inputs, int players) {
    for (int s = 1; s < players && s < 4; ++s) {
        if (!seats_[s].taken) continue;
        inputs[s] = lastIn_[s];
        inputs[s].buttons = u8(inputs[s].buttons | pressNew_[s]);
        pressNew_[s] = 0;
    }
}

void CoopSession::hostAfterTick(const World& w) {
    // the tick's events for the clients' views: all but the hits first; hits while there is room
    for (int i = 0; i < w.eventCount(); ++i) {
        const Event& e = w.event(i);
        const bool minor = e.type == Ev::Hit || e.type == Ev::Bolt || e.type == Ev::Arrive;
        if (evCount_ >= kMaxEvents || (minor && evCount_ >= kMaxEvents / 3)) continue;
        ev_[evCount_++] = e;
    }
    ++ticks_;
}

int CoopSession::encodeSnapshot(const World& wc, int clientSeat, u8* out, int cap) {
    World& w = WorldAccess::mut(wc);
    Writer o{out, 0, cap};
    o.u8v(kWorld);
    o.u32v(w.tickCount());
    o.u8v(u8(w.phase()));
    o.u8v(u8(w.wave() | (w.beatIndex() << 4)));  // (kMaxWaves 8, kMaxBeats 6: a nibble each)
    o.u8v(u8(w.multiplierStep()));
    o.u16v(u16(w.sweeps()));
    o.i32v(w.contractTicks());
    o.i32v(w.dropTicks());
    for (int q = 0; q < 4; ++q) o.u16v(u16(w.quadrantTicks(q))), o.u8v(u8(w.quadrantSeat(q) + 1));
    o.i16v(pos(w.anchorX())), o.i16v(pos(w.anchorY()));
    o.u16v(u16(w.objectiveQ8()));
    o.u8v(u8(w.marksLeft()));
    i32 sx = 0, sy = 0;
    const bool site = w.podSite(sx, sy);
    o.u8v(u8((site ? 1 : 0) | (w.podDown() ? 2 : 0)));
    o.i16v(pos(sx)), o.i16v(pos(sy));
    o.u32v(w.hazardMask());
    o.i16v(pos(w.beaconX())), o.i16v(pos(w.beaconY()));  // (HAUL's hauler moves)
    // the heroes
    const Player* ps = WorldAccess::players(w);
    o.u8v(u8(w.players()));
    for (int s = 0; s < w.players(); ++s) {
        const Player& p = ps[s];
        o.u8v(u8(p.state)), o.u8v(u8(p.hero)), o.u8v(u8(p.gadget)), o.u8v(u8(p.active));
        o.i16v(pos(p.x)), o.i16v(pos(p.y)), o.i16v(p.vx), o.i16v(p.vy), o.u16v(p.aim), o.u16v(p.body);
        o.i32v(p.health), o.i32v(p.maxHealth), o.i32v(p.shield), o.i32v(p.maxShield);
        o.u8v(u8(p.dashCharges)), o.u8v(u8(p.dashTicks)), o.u8v(u8(minv(p.vent, 255))), o.u8v(u8(minv(p.hurtFlash, 255)));
        o.u8v(u8(minv(p.frost, 255))), o.u8v(u8(minv(p.frozen, 255)));
        o.u8v(u8(minv(p.held, 255))), o.u8v(u8(p.heldBy + 1)), o.u8v(u8(minv(p.stagger, 255)));  // world 8's vine and baton
        o.u8v(u8(minv(p.marked / 4, 255))), o.u8v(p.gripped), o.u8v(p.carrying);  // world 10: a mark, a claw; SALVAGE's crate
        o.u8v(u8(minv(p.corrode / 4, 255)));                                        // world 9: acid on it (the view's drops)
        for (const WeaponState& ws : p.slots) o.u8v(u8(ws.def + 1)), o.u16v(u16(ws.ammo)), o.u16v(u16(ws.heat >> 1)), o.u8v(u8(ws.firing)), o.u16v(u16(ws.spin));
        o.u16v(u16(p.gadgetCd)), o.i32v(p.overtime), o.u16v(u16(p.otTicks)), o.u16v(p.otAim), o.i16v(pos(p.otX)), o.i16v(pos(p.otY));
        o.i32v(p.bubble), o.i32v(p.scrap), o.u16v(u16(p.kills)), o.u8v(u8(p.claims)), o.u16v(u16(p.claimTimer)), o.u16v(u16(p.reviveProgress));
        o.u16v(u16(p.bleed)), o.u16v(u16(p.powerTicks[0])), o.u16v(u16(p.powerTicks[1]));
    }
    // the enemies
    const Enemy* es = WorldAccess::enemies(w);
    int count = 0;
    for (int i = 0; i < kMaxEnemies; ++i) count += es[i].state != EState::Dead;
    o.u16v(u16(count));
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = es[i];
        if (e.state == EState::Dead) continue;
        const bool info = e.elite || e.mark || w.content().enemies[e.kind].healthBar;
        const bool high = e.z != 0;
        const bool arriving = e.state == EState::Arriving;
        const bool egg = e.hatchTotal > 0;  // world 9: an Egg Cluster's clock; a parry's guard up
        u8 flags = u8((info ? 1 : 0) | (high ? 2 : 0) | (arriving ? 4 : 0) | (e.arrival ? 8 : 0) | (e.flash > 0 ? 16 : 0) | (e.swelled ? 32 : 0) |
                      (e.parry > 0 ? 64 : 0) | (egg ? 128 : 0));
        // (the state's byte carries what the view shows on it: burning 16, shocked 32, a Shielded bubble 64)
        const u8 looks = u8((e.burnTicks > 0 ? 16 : 0) | (e.shockTicks > 0 ? 32 : 0) | (e.bubble > 0 ? 64 : 0));
        o.u8v(u8(i)), o.u8v(u8(e.kind)), o.u8v(u8(u8(e.state) | looks)), o.u8v(flags);
        o.i16v(pos(e.x)), o.i16v(pos(e.y)), o.u8v(u8(e.yaw >> 8)), o.u8v(u8(minv(e.scaleQ8 / 2, 255)));
        if (arriving) o.u8v(u8(minv(e.timer, 255)));
        if (high) o.i16v(pos(e.z));
        if (info) o.i32v(e.health), o.i32v(e.maxHealth), o.u16v(e.affixes), o.u8v(u8(e.elite | (e.mark << 1)));
        if (egg) o.u8v(u8(clampv(i32(i64(e.hatchIn) * 255 / maxv(1, e.hatchTotal)), 0, 255)));
        // world 10, by kind (the client knows it): Legal's dome (its health against the enemy's, 0 none); a pod open or shut
        if (w.content().enemies[e.kind].domeRadius > 0) o.u8v(u8(e.dome > 0 ? clampv(i32(i64(e.dome) * 64 / maxv(1, e.maxHealth)), 1, 255) : 0));
        if (w.content().enemies[e.kind].litOpen) o.u8v(e.guarded);
        if (w.content().enemies[e.kind].doorShareQ8 > 0) o.u8v(e.doorsDown);  // world 3: Permafrost's doors down
    }
    // rockets, grenades and globs in flight
    const Projectile* pr = WorldAccess::projectiles(w);
    int pc = 0;
    for (int i = 0; i < kMaxProjectiles; ++i) pc += pr[i].alive && (pr[i].fromEnemy || pr[i].blast > 0);
    o.u16v(u16(minv(pc, 64)));
    for (int i = 0, k = 0; i < kMaxProjectiles && k < 64; ++i) {
        const Projectile& p = pr[i];
        if (!p.alive || !(p.fromEnemy || p.blast > 0)) continue;
        o.u8v(u8(p.kind)), o.u8v(p.fromEnemy), o.i16v(pos(p.x)), o.i16v(pos(p.y)), o.u16v(u16(p.ticks));
        ++k;
    }
    // zones
    const Zone* zs = WorldAccess::zones(w);
    int zc = 0;
    for (int i = 0; i < kMaxZones; ++i) zc += zs[i].kind != ZoneKind::None;
    o.u8v(u8(minv(zc, 48)));
    for (int i = 0, k = 0; i < kMaxZones && k < 48; ++i) {
        const Zone& z = zs[i];
        if (z.kind == ZoneKind::None) continue;
        o.u8v(u8(z.kind)), o.u8v(u8(z.tele)), o.u8v(z.owner), o.i16v(pos(z.x)), o.i16v(pos(z.y)), o.i16v(pos(z.z));
        o.u8v(u8(z.vz != 0)), o.u16v(u16(pos(z.radius))), o.u16v(u16(pos(z.length))), o.u16v(u16(pos(z.width))), o.u16v(z.angle);
        o.u16v(u16(z.ticks)), o.u16v(u16(z.total)), o.i32v(z.health);
        ++k;
    }
    // pickups: the squad's, then this client's own scrap within 14 m of its hero, 80 at most
    const Pickup* pk = WorldAccess::pickups(w);
    const Player& me = ps[clientSeat < w.players() ? clientSeat : 0];
    auto sendIt = [&](const Pickup& p) {
        if (p.kind == PickKind::None) return false;
        if (p.kind != PickKind::Scrap) return true;
        return p.seat == clientSeat && within(p.x, p.y, me.x, me.y, kOne * 14);
    };
    int kc = 0;
    for (int i = 0; i < kMaxPickups; ++i) kc += sendIt(pk[i]);
    kc = minv(kc, 80);
    o.u16v(u16(kc));
    for (int pass = 0, k = 0; pass < 2; ++pass)
        for (int i = 0; i < kMaxPickups && k < kc; ++i) {
            const Pickup& p = pk[i];
            if (!sendIt(p) || (pass == 0) == (p.kind == PickKind::Scrap)) continue;
            // (the kind's byte carries the time it has left for the view's blink: under 4 s 128, 1.5 s 64, 0.5 s 32; a
            // power-up's byte is which one, a crate's its kind)
            const u8 left = u8((p.ticks < 4 * kTicksPerSecond ? 128 : 0) | (p.ticks < 3 * kTicksPerSecond / 2 ? 64 : 0) | (p.ticks < kTicksPerSecond / 2 ? 32 : 0));
            o.u8v(u8(i)), o.u8v(u8(p.gen)), o.u8v(u8(u8(p.kind) | left)), o.u8v(u8(p.kind == PickKind::Powerup ? p.powerup + 1 : int(p.crate)));
            o.i16v(pos(p.x)), o.i16v(pos(p.y)), o.u8v(p.seat);
            ++k;
        }
    // the events since the last snapshot
    o.u8v(u8(evCount_));
    for (int i = 0; i < evCount_; ++i) {
        const Event& e = ev_[i];
        o.u8v(u8(e.type)), o.u8v(e.seat), o.u8v(e.flags), o.u8v(e.kind);
        o.i16v(pos(e.x)), o.i16v(pos(e.y)), o.i16v(pos(e.x2)), o.i16v(pos(e.y2));
        o.i32v(e.value), o.u16v(e.angle), o.u16v(e.id);
    }
    return o.ok ? o.n : -1;
}

void CoopSession::hostSend(const World& w) {
    if (role_ != Role::Host || phase_ != Phase::Running) return;
    if (ticks_ % 3 != 0) return;
    static u8 buf[net::kMaxPacket];
    for (int s = 1; s < 4; ++s) {
        if (!seats_[s].taken || seats_[s].peer < 0) continue;
        const int n = encodeSnapshot(w, s, buf, int(sizeof buf));
        if (n > 0) link_.send(u32(seats_[s].peer), net::kChUnreliable, buf, u32(n), false);
        else SQ_WARN("coop: a snapshot did not fit");
    }
    evCount_ = 0;
    link_.flush();
}

bool CoopSession::applySnapshot(const u8* d, u32 n, World& w) {
    Reader r{d, n};
    r.u8v();
    // the header into the world's fields the view reads
    struct Head {
        u32 tick;
        u8 phase, wave, mult;
        u16 sweeps;
        i32 fight, drop;
    } h{};
    h.tick = r.u32v();
    h.phase = u8(r.u8v()), h.wave = u8(r.u8v()), h.mult = u8(r.u8v());
    const int beat = h.wave >> 4;
    h.wave &= 15;
    h.sweeps = u16(r.u16v());
    h.fight = r.i32v(), h.drop = r.i32v();
    i32 qt[4];
    int qs[4];
    for (int q = 0; q < 4; ++q) qt[q] = i32(r.u16v()), qs[q] = int(r.u8v()) - 1;
    const i32 ax = unpos(r.i16v()), ay = unpos(r.i16v());
    const i32 obj = i32(r.u16v());
    const int marks = int(r.u8v());
    const u32 siteFlags = r.u8v();
    const i32 sx = unpos(r.i16v()), sy = unpos(r.i16v());
    const u32 hazards = r.u32v();
    const i32 bx = unpos(r.i16v()), by = unpos(r.i16v());
    if (!r.ok || h.phase > u8(sim::Phase::Failed)) return false;
    w.netHeader(h.tick, h.phase, h.wave, h.mult, h.sweeps, h.fight, h.drop, qt, qs, ax, ay, obj, marks, (siteFlags & 1) != 0,
                (siteFlags & 2) != 0, sx, sy);
    w.netHazards(hazards);
    w.netBeacon(bx, by);
    w.netBeat(beat);
    // the heroes
    Player* ps = WorldAccess::players(w);
    const u32 np = r.u8v();
    if (np > u32(w.players())) return false;
    for (u32 s = 0; s < np; ++s) {
        Player& p = ps[s];
        const u32 state = r.u8v();
        if (state > u32(PState::Extracted)) return false;
        p.state = PState(state);
        p.hero = int(minv<u32>(r.u8v(), u32(w.content().heroCount - 1)));
        p.gadget = int(minv<u32>(r.u8v(), u32(w.content().gadgetCount - 1)));
        p.active = int(r.u8v() & 1);
        p.px = p.x, p.py = p.y;
        p.x = unpos(r.i16v()), p.y = unpos(r.i16v());
        p.vx = r.i16v(), p.vy = r.i16v();
        p.aim = u16(r.u16v()), p.body = u16(r.u16v());
        p.health = r.i32v(), p.maxHealth = r.i32v(), p.shield = r.i32v(), p.maxShield = r.i32v();
        p.dashCharges = i32(r.u8v()), p.dashTicks = i32(r.u8v()), p.vent = i32(r.u8v()), p.hurtFlash = i32(r.u8v());
        p.frost = i32(r.u8v()), p.frozen = i32(r.u8v());
        p.held = i32(r.u8v()), p.heldBy = int(r.u8v()) - 1, p.stagger = i32(r.u8v());
        p.marked = i32(r.u8v()) * 4, p.gripped = r.u8v() ? 1 : 0, p.carrying = r.u8v() ? 1 : 0;
        p.corrode = i32(r.u8v()) * 4;
        for (WeaponState& ws : p.slots) {
            const int def = int(r.u8v()) - 1;
            ws.def = def < w.content().weaponCount ? def : -1;
            ws.ammo = i32(r.u16v()), ws.heat = i32(r.u16v()) << 1, ws.firing = r.u8v() != 0, ws.spin = i32(r.u16v());
        }
        p.gadgetCd = i32(r.u16v()), p.overtime = r.i32v(), p.otTicks = i32(r.u16v()), p.otAim = u16(r.u16v());
        p.otX = unpos(r.i16v()), p.otY = unpos(r.i16v());
        p.bubble = r.i32v(), p.scrap = r.i32v(), p.kills = i32(r.u16v()), p.claims = i32(r.u8v()), p.claimTimer = i32(r.u16v());
        p.reviveProgress = i32(r.u16v()), p.bleed = i32(r.u16v()), p.powerTicks[0] = i32(r.u16v()), p.powerTicks[1] = i32(r.u16v());
    }
    // the enemies: the ones listed live, the rest are gone
    Enemy* es = WorldAccess::enemies(w);
    bool listed[kMaxEnemies] = {};
    const u32 ne = r.u16v();
    if (ne > u32(kMaxEnemies)) return false;
    for (u32 k = 0; k < ne; ++k) {
        const u32 i = r.u8v(), kind = r.u8v(), sl = r.u8v(), flags = r.u8v(), state = sl & 15;
        if (i >= u32(kMaxEnemies) || kind >= u32(w.content().enemyCount) || state > u32(EState::Swelling) || state == 0) return false;
        Enemy& e = es[i];
        const bool fresh = e.state == EState::Dead || e.kind != int(kind);
        e.kind = int(kind);
        e.state = EState(state);
        e.burnTicks = (sl & 16) ? 1 : 0, e.shockTicks = (sl & 32) ? 1 : 0, e.bubble = (sl & 64) ? 1 : 0;  // (for the view)
        const i32 x = unpos(r.i16v()), y = unpos(r.i16v());
        e.px = fresh ? x : e.x, e.py = fresh ? y : e.y;
        e.x = x, e.y = y;
        e.yaw = u16(r.u8v() << 8);
        e.scaleQ8 = i32(r.u8v()) * 2;
        e.flash = (flags & 16) ? 2 : 0;
        e.swelled = (flags & 32) ? 1 : 0;
        e.arrival = (flags & 8) ? 1 : 0;
        e.timer = (flags & 4) ? i32(r.u8v()) : 0;
        e.z = (flags & 2) ? unpos(r.i16v()) : 0;
        if (flags & 1) {
            e.health = r.i32v(), e.maxHealth = r.i32v(), e.affixes = u16(r.u16v());
            const u32 em = r.u8v();
            e.elite = u8(em & 1), e.mark = u8(em >> 1);
        } else {
            e.elite = 0, e.mark = 0, e.affixes = 0;
        }
        e.parry = (flags & 64) ? 1 : 0;
        if (flags & 128) e.hatchTotal = 255, e.hatchIn = i32(r.u8v());
        else e.hatchTotal = e.hatchIn = 0;
        if (w.content().enemies[kind].domeRadius > 0) e.dome = i32(r.u8v());  // (a share, not its health: the view draws it up or down)
        if (w.content().enemies[kind].litOpen) e.guarded = r.u8v() ? 1 : 0;
        if (w.content().enemies[kind].doorShareQ8 > 0) e.doorsDown = u8(r.u8v() & 15);
        e.speed = w.content().enemies[kind].speed;
        listed[i] = true;
    }
    for (int i = 0; i < kMaxEnemies; ++i)
        if (!listed[i]) es[i].state = EState::Dead;
    // projectiles
    Projectile* pr = WorldAccess::projectiles(w);
    for (int i = 0; i < kMaxProjectiles; ++i) pr[i].alive = false;
    const u32 npr = r.u16v();
    if (npr > 64) return false;
    for (u32 k = 0; k < npr; ++k) {
        Projectile& p = pr[k];
        p.alive = true;
        p.kind = Proj(minv<u32>(r.u8v(), u32(Proj::Strike)));
        p.fromEnemy = u8(r.u8v());
        p.x = unpos(r.i16v()), p.y = unpos(r.i16v());
        p.ticks = i32(r.u16v());
        p.blast = p.fromEnemy ? 0 : 1;
    }
    // zones
    Zone* zs = WorldAccess::zones(w);
    for (int i = 0; i < kMaxZones; ++i) zs[i].kind = ZoneKind::None;
    const u32 nz = r.u8v();
    if (nz > 48) return false;
    for (u32 k = 0; k < nz; ++k) {
        Zone& z = zs[k];
        z.kind = ZoneKind(minv<u32>(r.u8v(), u32(ZoneKind::Cloud)));
        z.tele = Telegraph(minv<u32>(r.u8v(), u32(Telegraph::Ring)));
        z.owner = u8(r.u8v());
        if (z.owner != 255 && z.owner >= u32(w.players())) z.owner = 0;
        z.x = unpos(r.i16v()), z.y = unpos(r.i16v()), z.z = unpos(r.i16v());
        z.vz = r.u8v() ? 1 : 0;
        z.radius = unpos(i32(r.u16v())), z.length = unpos(i32(r.u16v())), z.width = unpos(i32(r.u16v()));
        z.angle = u16(r.u16v());
        z.ticks = i32(r.u16v()), z.total = i32(r.u16v());
        z.health = r.i32v();
    }
    // pickups
    Pickup* pk = WorldAccess::pickups(w);
    for (int i = 0; i < kMaxPickups; ++i) pk[i].kind = PickKind::None;
    const u32 nk = r.u16v();
    if (nk > 80) return false;
    for (u32 k = 0; k < nk; ++k) {
        const u32 i = r.u8v();
        if (i >= u32(kMaxPickups)) return false;
        Pickup& p = pk[i];
        p.gen = u16(r.u8v());
        const u32 kl = r.u8v(), cb = r.u8v();
        p.kind = PickKind(minv<u32>(kl & 31, u32(PickKind::Salvage)));  // (it stopped at Crate: SALVAGE's crate came over as one)
        p.ticks = (kl & 32) ? kTicksPerSecond / 4 : (kl & 64) ? kTicksPerSecond : (kl & 128) ? 3 * kTicksPerSecond : 0x3FFFFFFF;
        p.powerup = p.kind == PickKind::Powerup && cb > 0 && cb <= u32(w.content().powerupCount) ? int(cb) - 1 : -1;
        p.crate = p.kind == PickKind::Crate ? CrateKind(minv<u32>(cb, u32(CrateKind::Scrap))) : CrateKind::None;
        p.x = unpos(r.i16v()), p.y = unpos(r.i16v());
        p.seat = u8(r.u8v());
    }
    // the events, for the view
    Event evs[kMaxEvents];
    const u32 nev = r.u8v();
    if (nev > u32(kMaxEvents)) return false;
    for (u32 k = 0; k < nev; ++k) {
        Event& e = evs[k];
        const u32 type = r.u8v();
        if (type > u32(Ev::Last)) return false;
        e.type = Ev(type);
        e.seat = u8(r.u8v());
        if (e.seat != 255 && e.seat >= u32(w.players())) e.seat = 255;
        e.flags = u8(r.u8v()), e.kind = u8(r.u8v());
        e.x = unpos(r.i16v()), e.y = unpos(r.i16v()), e.x2 = unpos(r.i16v()), e.y2 = unpos(r.i16v());
        e.value = r.i32v(), e.angle = u16(r.u16v()), e.id = u16(r.u16v());
        // indices the view looks up are checked here
        if ((e.type == Ev::Shot || e.type == Ev::StreamOn || e.type == Ev::StreamOff) && (e.value < 0 || e.value >= w.content().weaponCount || e.seat == 255))
            return false;
        if ((e.type == Ev::Hit || e.type == Ev::Kill || e.type == Ev::TeleStart || e.type == Ev::Attack) && e.kind >= u32(w.content().enemyCount))
            return false;
        if (e.type == Ev::Powerup && e.kind >= u32(w.content().powerupCount)) return false;
        if (e.id >= u32(kMaxEnemies) && (e.type == Ev::Kill || e.type == Ev::Hit)) return false;
    }
    if (!r.ok || r.at != r.n) return false;
    WorldAccess::setEvents(w, evs, int(nev));
    return true;
}

void CoopSession::clientSend(const Input& in) {
    if (role_ != Role::Client || phase_ != Phase::Running) return;
    // a press is counted, so it reaches the host even when the packet that carried it is lost (the next one has the count)
    const u8 bits[4] = {kDash, kGadget, kSwap, kOvertime};
    for (int k = 0; k < 4; ++k)
        if ((in.buttons & bits[k]) && !(prevButtons_ & bits[k])) ++presses_[k];
    prevButtons_ = in.buttons;
    u8 buf[24];
    Writer w{buf, 0, int(sizeof buf)};
    w.u8v(kInput);
    w.u32v(++inSeq_);
    w.i16v(in.moveX), w.i16v(in.moveY), w.u16v(in.aim), w.u8v(u8(in.buttons & (kFire | kAiming)));
    for (u8 p : presses_) w.u8v(p);
    link_.send(0, net::kChUnreliable, buf, u32(w.n), false);
}

void CoopSession::onReceive(const net::Link::Event& e, World& world, const Content& content) {
    if (!e.data || e.size == 0) return;
    Reader r{e.data, e.size};
    const u32 type = r.u8v();
    if (role_ == Role::Host) {
        int seat = -1;
        for (int s = 1; s < 4; ++s)
            if (seats_[s].taken && seats_[s].peer == int(e.peer)) seat = s;
        if (type == kHello) {
            const u32 version = r.u32v();
            const u64 hash = r.u64v();
            char name[16];
            r.bytes(name, 16);
            name[15] = 0;
            CoopKit kit = readKit(r);
            if (!r.ok) return ++malformed_, void();
            u8 refuse = 255;
            if (version != net::kProtocolVersion) refuse = 1;
            else if (hash != hash_) refuse = 2;
            else if (phase_ != Phase::Lobby) refuse = 3;
            int free = -1;
            for (int s = 1; s < 4 && free < 0; ++s)
                if (!seats_[s].taken) free = s;
            if (refuse == 255 && free < 0) refuse = 0;
            if (refuse != 255) {
                const u8 msg[2] = {kRefuse, refuse};
                link_.send(e.peer, net::kChControl, msg, 2, true);
                link_.flush();
                link_.disconnect(e.peer, 1);
                return;
            }
            clampKit(kit, content);
            CoopSeat& s = seats_[free];
            s = CoopSeat{};
            s.taken = true;
            s.peer = int(e.peer);
            s.kit = kit;
            for (char& c : name)
                if (c && (c < 32 || c > 126)) c = '?';
            std::snprintf(s.name, sizeof s.name, "%s", name);
            SQ_TAG("SQNET", "seat %d: %s joined", free + 1, s.name);
            sendLobby();
        } else if (type == kReady && seat > 0) {
            seats_[seat].ready = r.u8v() != 0;
            sendLobby();
        } else if (type == kInput && seat > 0) {
            r.u32v();
            Input in;
            in.moveX = i16(clampv(r.i16v(), -1024, 1024));
            in.moveY = i16(clampv(r.i16v(), -1024, 1024));
            in.aim = u16(r.u16v());
            in.buttons = u8(r.u8v() & (kFire | kAiming));
            u8 counts[4];
            for (u8& c : counts) c = u8(r.u8v());
            if (!r.ok) return ++malformed_, void();
            lastIn_[seat] = in;
            const u8 bits[4] = {kDash, kGadget, kSwap, kOvertime};
            for (int k = 0; k < 4; ++k)
                if (counts[k] != pressSeen_[seat][k]) {
                    pressSeen_[seat][k] = counts[k];
                    pressNew_[seat] = u8(pressNew_[seat] | bits[k]);
                }
        } else {
            ++malformed_;
        }
        return;
    }
    // the client
    if (type == kLobby) {
        const u32 seat = r.u8v();
        const u32 contract = r.u16v(), rank = r.u8v();
        CoopSeat seats[4];
        for (CoopSeat& t : seats) {
            const u32 f = r.u8v();
            t.taken = f & 1, t.ready = (f & 2) != 0;
            r.bytes(t.name, 16);
            t.name[15] = 0;
            t.kit = readKit(r);
        }
        if (!r.ok || seat < 1 || seat > 3 || contract >= u32(content.contractCount) || rank > 2) return ++malformed_, void();
        seat_ = int(seat);
        contract_ = int(contract), rank_ = int(rank);
        for (int s = 0; s < 4; ++s) seats_[s] = seats[s];
        if (phase_ == Phase::Joining) phase_ = Phase::Lobby;
    } else if (type == kRefuse) {
        static const char* kWhy[4] = {"THE ROOM IS FULL", "ANOTHER VERSION OF THE GAME: UPDATE BOTH", "OTHER CONTENT: UPDATE BOTH",
                                      "THE CONTRACT HAS STARTED"};
        const u32 why = r.u8v();
        std::snprintf(why_, sizeof why_, "%s", why < 4 ? kWhy[why] : "REFUSED");
        phase_ = Phase::Ended;
    } else if (type == kStart) {
        const u64 seed = r.u64v();
        const u32 contract = r.u16v(), rank = r.u8v(), players = r.u8v(), tier = r.u8v();
        if (!r.ok || contract >= u32(content.contractCount) || rank > 2 || players < 2 || players > 4 || int(players) <= seat_)
            return ++malformed_, void();
        WorldConfig cfg;
        cfg.content = &content;
        cfg.contract = int(contract);
        cfg.players = int(players);
        cfg.seed = seed;
        cfg.rank = int(rank);
        cfg.tier = int(minv<u32>(tier, 2));
        for (u32 s = 0; s < players; ++s) {
            CoopKit k = readKit(r);
            clampKit(k, content);
            cfg.hero[s] = k.hero, cfg.primary[s] = k.primary, cfg.heavy[s] = k.heavy, cfg.gadget[s] = k.gadget, cfg.suit[s] = k.suit;
            cfg.weaponDamageQ8[s][0] = k.damageQ8[0], cfg.weaponDamageQ8[s][1] = k.damageQ8[1];
        }
        if (!r.ok) return ++malformed_, void();
        startCfg_ = cfg;
        startedFlag_ = true;
        SQ_TAG("SQNET", "started: contract %u, %u players, seat %d", contract, players, seat_ + 1);
        phase_ = Phase::Running;
        prevButtons_ = 0;
        for (u8& p : presses_) p = 0;
        (void)world;
    } else if (type == kWorld) {
        if (phase_ != Phase::Running) return;
        if (applySnapshot(e.data, e.size, world)) {
            ++snapsIn_;
            lastSnapAt_ = double(net::wireNowUs()) * 1e-6;
            fresh_ = true;
        } else {
            ++malformed_;
        }
    } else {
        ++malformed_;
    }
}

bool CoopSession::poll(World& world, const Content& content) {
    if (role_ == Role::None) return true;
    net::Link::Event e;
    while (link_.poll(e)) {
        if (e.type == net::Link::Event::Connect) {
            if (role_ == Role::Client) {
                u8 buf[64];
                Writer w{buf, 0, int(sizeof buf)};
                w.u8v(kHello);
                w.u32v(net::kProtocolVersion);
                w.u64v(hash_);
                w.bytes(name_, 16);
                writeKit(w, kit_);
                link_.send(0, net::kChControl, buf, u32(w.n), true);
            }
        } else if (e.type == net::Link::Event::Disconnect) {
            if (role_ == Role::Client) {
                if (!why_[0]) std::snprintf(why_, sizeof why_, phase_ == Phase::Joining ? "COULD NOT JOIN THE ROOM" : "THE HOST LEFT");
                phase_ = Phase::Ended;
                return false;
            }
            for (int s = 1; s < 4; ++s) {
                if (!seats_[s].taken || seats_[s].peer != int(e.peer)) continue;
                SQ_TAG("SQNET", "seat %d left", s + 1);
                if (phase_ == Phase::Lobby) {
                    // the seats stay packed
                    for (int t = s; t < 3; ++t) seats_[t] = seats_[t + 1];
                    seats_[3] = CoopSeat{};
                } else {
                    seats_[s].peer = -1;  // its hero goes down where it stood (GAME_DESIGN 8)
                    seats_[s].taken = false;
                    lastIn_[s] = Input{};
                    if (s < world.players()) world.forceDown(s);
                }
                sendLobby();
            }
        } else if (e.type == net::Link::Event::Receive) {
            onReceive(e, world, content);
        }
    }
    link_.flush();
    if (role_ == Role::Client && phase_ == Phase::Ended) return false;
    return true;
}

void CoopSession::lobbyBeacon(i64 nowUs) {
    if (role_ != Role::Host) return;
    net::BeaconInfo b;
    b.version = net::kProtocolVersion;
    b.port = net::kGamePort;
    b.code = code_;
    b.players = u8(seated());
    b.seats = 4;
    b.state = phase_ == Phase::Lobby ? net::kBeaconLobby : net::kBeaconRunning;
    std::snprintf(b.name, sizeof b.name, "%s", name_);
    b.world = u8(1 + contract_ / 12);
    b.rank = u8(rank_);
    beacon_.update(nowUs, b);
#if SQ_WEB
    const int st = net::pageHostState();
    if (st > 0) code_ = u16(st);
#endif
}

u64 CoopSession::bytesSent() const { return link_.open() ? link_.wire().sentBytes : 0; }

}  // namespace sq
