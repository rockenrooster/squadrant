#pragma once
// Co-op (P3; GAME_DESIGN 8; TECH_SPEC 8). A deviation from TECH_SPEC 8.1's soft sync (docs/PROGRESS.md, P3): the host runs
// the one simulation; a client sends its inputs (60 a second, with press counters so a tap is never lost) and shows the
// host's world, sent 20 times a second with the events of the ticks between (the view's effects and sounds), through the
// same view. Discovery, room codes, the wire, ENet and the browser's WebRTC channels are RAVEFORM's (src/net). Parsing is
// defensive: every length, count and index is checked; nothing is allocated from a size field.

#include "net/link.h"
#include "net/lobby.h"
#include "sim/world.h"

namespace sq {

struct CoopKit {
    u8 hero = 0, primary = 0, heavy = 0, gadget = 0, suit = 0, aimHelp = 1;
    u16 damageQ8[2] = {256, 256};
};

struct CoopSeat {
    bool taken = false, ready = false;
    char name[16] = {};
    CoopKit kit;
    int peer = -1;  // the link's peer (host); -1 the host itself
};

class CoopSession {
public:
    enum class Role { None, Host, Client };
    enum class Phase { Idle, Joining, Lobby, Running, Ended };
    static constexpr int kMaxEvents = 96;

    // Starts a room: the beacon (apps) or the room server (pages), the game port; this device's seat is 0.
    bool host(const char* name, const CoopKit& kit, u64 contentHash, net::WireKind wire = net::WireKind::Udp, const net::NetSim& sim = {});
    // Joins the host at ip (host byte order) ...
    bool join(u32 ip, u16 port, const char* name, const CoopKit& kit, u64 contentHash, net::WireKind wire = net::WireKind::Udp,
              const net::NetSim& sim = {});
    void leave();
    // Each frame: the link's events, the lobby's messages, a client's snapshots into `world`. Returns false when the session
    // ended this frame (why() says why).
    bool poll(sim::World& world, const sim::Content& content);
    Role role() const { return role_; }
    Phase phase() const { return phase_; }
    const char* why() const { return why_; }
    int seat() const { return seat_; }
    const CoopSeat& seatInfo(int s) const { return seats_[s]; }
    int seated() const;
    u16 roomCode() const { return code_; }
    // The lobby: the host's contract and rank; a client's ready.
    void setChoice(int contract, int rank);
    int contract() const { return contract_; }
    int rank() const { return rank_; }
    void setReady(bool ready);
    void backToLobby() {
        if (role_ == Role::Host) phase_ = Phase::Lobby;
    }
    // The host: starts the contract for every seat; fills `cfg` (seats packed in order). A client gets the same in poll()
    // (started() turns true once).
    bool start(sim::WorldConfig& cfg, u64 seed, const sim::Content& content, bool endless = false);
    // Tests: a datagram as a client's snapshot (false when it is refused).
    bool applySnapshot(const u8* d, u32 n, sim::World& world);
    bool started() {
        const bool s = startedFlag_;
        startedFlag_ = false;
        return s;
    }
    const sim::WorldConfig& startConfig() const { return startCfg_; }
    // The host, each tick after World::tick: the inputs of the clients' seats (before), the events to forward (after).
    void hostInputs(sim::Input* inputs, int players);
    void hostAfterTick(const sim::World& w);
    void hostSend(const sim::World& w);  // every third tick: the snapshot to each client
    // A client, each frame: its input. Its world's snapshot time, for the view's interpolation.
    void clientSend(const sim::Input& in);
    double snapshotAge(double nowSeconds) const { return nowSeconds - lastSnapAt_; }
    bool freshSnapshot() {
        const bool f = fresh_;
        fresh_ = false;
        return f;
    }
    // Numbers for the overlay and the soak.
    u64 bytesSent() const;
    u32 snapshotsIn() const { return snapsIn_; }
    u32 malformed() const { return malformed_; }
    void lobbyBeacon(i64 nowUs);

private:
    void sendLobby();
    void onReceive(const net::Link::Event& e, sim::World& world, const sim::Content& content);
    int encodeSnapshot(const sim::World& w, int clientSeat, u8* out, int cap);
    void clampKit(CoopKit& k, const sim::Content& c) const;

    Role role_ = Role::None;
    Phase phase_ = Phase::Idle;
    net::Link link_;
    net::BeaconSender beacon_;
    bool netHeld_ = false;
    char why_[64] = {};
    char name_[16] = {};
    CoopKit kit_;
    u64 hash_ = 0;
    int seat_ = 0;
    CoopSeat seats_[4];
    int contract_ = 0, rank_ = 0;
    u16 code_ = 0;
    bool startedFlag_ = false;
    sim::WorldConfig startCfg_;
    // the host's view of each client's input
    sim::Input lastIn_[4];
    u8 pressSeen_[4][4] = {};
    u8 pressNew_[4] = {};
    // events since the last snapshot
    sim::Event ev_[kMaxEvents];
    int evCount_ = 0;
    u32 ticks_ = 0;
    // the client's
    u8 presses_[4] = {};
    u8 prevButtons_ = 0;
    u32 inSeq_ = 0;
    double lastSnapAt_ = 0;
    bool fresh_ = false;
    u32 snapsIn_ = 0, malformed_ = 0;

};

}  // namespace sq
