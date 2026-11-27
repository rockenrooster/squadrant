// The co-op layers' tests, from RAVEFORM's tests/net_tests.cpp (TECH_SPEC 8.5): the wire and its condition simulator on the
// loopback network, clock sync, the beacon (parsed like every packet, fuzzed) and room codes. P3 adds the session's.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

#include "net/link.h"
#include "net/lobby.h"
#include "net/sync.h"
#include "net/wire.h"
#include "tools/test_check.h"

using namespace sq;
using namespace sq::net;

namespace {

u32 g_rng = 12345;
u32 rnd() {
    g_rng ^= g_rng << 13;
    g_rng ^= g_rng >> 17;
    g_rng ^= g_rng << 5;
    return g_rng;
}

void testWire() {
    test::g_test = "wire";
    // Two loopback hosts, unreliable packets under 5% loss and 80 ms jitter on a simulated clock.
    SQ_CHECK(netInit());
    wireUseSimClock(true);
    i64 t = 5000000000ll;
    wireSetSimTimeUs(t);
    NetSim sim;
    sim.loss = 0.05f;
    sim.jitterMs = 80.0f;
    sim.seed = 3;
    Link host, client;
    SQ_CHECK(host.listen("127.0.0.1", 47900, 4, WireKind::Loopback, sim));
    SQ_CHECK(client.connect("127.0.0.1", 47900, WireKind::Loopback, sim, kProtocolVersion));
    bool hostSaw = false, clientSaw = false;
    u32 got = 0, outOfOrder = 0, last = 0, sent = 0;
    Link::Event ev;
    for (u32 step = 0; step < 60000; ++step) {
        t += 1000;
        wireSetSimTimeUs(t);
        wirePump(host.socket());
        wirePump(client.socket());
        while (host.poll(ev)) {
            if (ev.type == Link::Event::Connect) hostSaw = ev.info == kProtocolVersion;
            if (ev.type == Link::Event::Receive && ev.size == 4) {
                u32 v;
                std::memcpy(&v, ev.data, 4);
                ++got;
                if (v < last) ++outOfOrder;
                last = v;
            }
        }
        while (client.poll(ev))
            if (ev.type == Link::Event::Connect) clientSaw = true;
        if (clientSaw && step % 16 == 0 && sent < 2000) {
            client.send(0, kChControl, &sent, 4, false);
            ++sent;
        }
        client.flush();
        host.flush();
    }
    SQ_CHECK(hostSaw && clientSaw);
    const WireStats cs = client.wire();
    std::printf("  wire: %u of %u unreliable packets arrived (%u out of order), lost %u, largest datagram %u\n", got, sent, outOfOrder,
                cs.lost, cs.maxDatagram);
    SQ_CHECK(cs.lost > 0);
    SQ_CHECK(got > sent * 90 / 100 && got < sent);  // 5% lost on the wire; unsequenced: the rest arrive
    SQ_CHECK(outOfOrder > 0);                       // ... in the order the jitter gives them
    SQ_CHECK(cs.maxDatagram <= 1392);
    host.close();
    client.close();
    wireUseSimClock(false);
    netShutdown();
    NetSim p;
    SQ_CHECK(parseNetSim("loss=0.05,jitter=80,delay=10,dup=0.01,reorder=0.02", p));
    SQ_CHECK(p.loss == 0.05f && p.jitterMs == 80.0f && p.delayMs == 10.0f && p.duplicate == 0.01f && p.reorder == 0.02f);
    SQ_CHECK(!parseNetSim("loss=2", p));
    SQ_CHECK(!parseNetSim("bogus=1", p));
}

void testClock() {
    test::g_test = "clock";
    // Samples with a known offset and random (asymmetric) delays: the minimum-RTT one is close; the steered clock never
    // moves faster than 1%.
    ClockSync c;
    const i64 offset = 1234567;  // host = local + offset
    i64 local = 1000000000;
    for (u32 k = 0; k < 40; ++k) {
        const i64 up = 2000 + i64(rnd() % 80000), down = 2000 + i64(rnd() % 80000);
        const i64 t0 = local, t1 = t0 + up + offset, t2 = t1 + 300, t3 = t2 - offset + down;
        c.addSample(t0, t1, t2, t3);
        local += 250000;
    }
    const i64 err = c.estimateUs() - offset;
    std::printf("  clock: estimate off by %.2f ms with 0-80 ms jitter each way (best RTT %.1f ms)\n", double(err) * 1e-3,
                double(c.rttUs()) * 1e-3);
    SQ_CHECK(std::llabs(err) < 20000);
    c.snap();
    i64 l = 2000000000;
    double h0 = double(c.hostNowUs(l));
    c.addSample(l, l + offset + 50000 + 1000, l + offset + 50000 + 1000, l + 2000);  // a lower-RTT sample, 50 ms later
    bool within = true;
    for (u32 k = 0; k < 600; ++k) {
        l += 16667;
        const double h = double(c.hostNowUs(l));
        const double rate = (h - h0) / 16667.0;
        within = within && rate <= 1.0101 && rate >= 0.9899;
        h0 = h;
    }
    SQ_CHECK(within);
    SQ_CHECK(std::fabs(c.steeredUs() - double(c.estimateUs())) < 1000.0);
}

void testBeacon() {
    // TECH_SPEC 8.3: the beacon is parsed like every packet (exact length, every field checked, nothing allocated).
    test::g_test = "beacon";
    BeaconInfo b;
    b.version = kProtocolVersion;
    b.port = kGamePort;
    b.code = 0xC0DE;
    b.players = 2;
    b.seats = 4;
    b.state = kBeaconLobby;
    b.world = 3;
    b.rank = 1;
    std::snprintf(b.name, sizeof b.name, "MOTO");
    u8 buf[64];
    SQ_CHECK(beaconWrite(b, buf, sizeof buf));
    SQ_CHECK(std::memcmp(buf, "SQ01", 4) == 0);
    BeaconInfo r;
    SQ_CHECK(beaconParse(buf, kBeaconBytes, r));
    SQ_CHECK(r.version == kProtocolVersion && r.port == 47788 && r.code == 0xC0DE && r.players == 2 && r.seats == 4 && r.compatible);
    SQ_CHECK(std::strcmp(r.name, "MOTO") == 0 && r.world == 3 && r.rank == 1);
    SQ_CHECK(!beaconWrite(b, buf, kBeaconBytes - 1));
    u8 bad[64];
    const auto broken = [&](u32 at, u8 v, u32 size) {
        std::memcpy(bad, buf, kBeaconBytes);
        if (at < kBeaconBytes) bad[at] = v;
        BeaconInfo x;
        return beaconParse(bad, size, x);
    };
    SQ_CHECK(!broken(99, 0, kBeaconBytes - 1));
    SQ_CHECK(!broken(99, 0, kBeaconBytes + 1));
    SQ_CHECK(!broken(0, 'X', kBeaconBytes));   // magic
    SQ_CHECK(!broken(12, 5, kBeaconBytes));    // players > seats
    SQ_CHECK(!broken(13, 5, kBeaconBytes));    // five seats
    SQ_CHECK(!broken(14, 2, kBeaconBytes));    // state
    SQ_CHECK(!broken(17, 0x07, kBeaconBytes)); // a control character in the name
    SQ_CHECK(!broken(32, 0, kBeaconBytes));    // world 0
    SQ_CHECK(!broken(32, 11, kBeaconBytes));   // world 11
    SQ_CHECK(!broken(33, 3, kBeaconBytes));    // rank 3
    {
        BeaconInfo other = b;
        other.version = kProtocolVersion + 1;
        SQ_CHECK(beaconWrite(other, buf, sizeof buf));
        SQ_CHECK(beaconParse(buf, kBeaconBytes, r) && !r.compatible);
    }
    u32 accepted = 0;
    for (u32 it = 0; it < 100000; ++it) {
        const u32 n = rnd() % 64;
        for (u32 k = 0; k < n; ++k) buf[k] = u8(rnd());
        if (rnd() % 2) std::memcpy(buf, "SQ01", 4);
        accepted += beaconParse(buf, n, r) ? 1u : 0u;
    }
    std::printf("  beacon: random datagrams accepted %u of 100000\n", accepted);
    SQ_CHECK(accepted < 50);

    test::g_test = "room code";
    bool all = true;
    for (u32 v = 0; v < 65536; ++v) {
        char code[5];
        roomCodeEncode(u16(v), code);
        u16 back = 0;
        all = all && roomCodeDecode(code, back) && back == v && std::strlen(code) == 4;
    }
    SQ_CHECK(all);
    u16 low = 0, upper = 0;
    SQ_CHECK(roomCodeDecode("k7qm", low));
    SQ_CHECK(roomCodeDecode("K7QM", upper) && upper == low);
    for (const char* badCode : {"K7Q", "K7QMM", "K7Q0", "O7QM", "17QM", "I7QM", "L7QM", "Z7QM", "57QM", "S7QM", "87QM", "B7QM", "U7QM", "V7QM", ""})
        SQ_CHECK(!roomCodeDecode(badCode, low));
    const u32 host = (192u << 24) | (168u << 16) | (43u << 8) | 17u;
    const u32 joiner = (192u << 24) | (168u << 16) | (43u << 8) | 200u;
    char code[5];
    roomCodeEncode(u16(host & 0xFFFFu), code);
    SQ_CHECK(roomCodeDecode(code, low) && roomCodeHost(low, joiner) == host);
}

}  // namespace

namespace sq::test {
void runNetTests() {
    testWire();
    testClock();
    testBeacon();
}
}  // namespace sq::test
