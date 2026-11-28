#pragma once
// The simulation's numbers (TECH_SPEC 3.1): positions in 1/1024 m as i32, angles as u16 (65536 a turn), sine and arctangent
// by table (src/sim/trig_table.inc, from tools/gen_trig.py). No floating point: the same inputs give the same world on every
// platform. Lengths and products of positions go through 64 bits.

#include "core/types.h"

namespace sq::sim {

constexpr i32 kOne = 1024;         // a metre
constexpr i32 kTicksPerSecond = 60;
constexpr i32 kTrig = 16384;       // sine's scale

// Health and damage in 1/256 of a point.
constexpr i32 kHp = 256;

i32 sinA(u16 a);  // * kTrig
i32 cosA(u16 a);
u16 atan2A(i32 y, i32 x);
u32 isqrt64(u64 v);

inline i32 mulShift(i32 a, i32 b, int shift) { return i32((i64(a) * i64(b)) >> shift); }
inline i64 sq64(i32 v) { return i64(v) * i64(v); }
inline i32 length(i32 x, i32 y) { return i32(isqrt64(u64(sq64(x) + sq64(y)))); }
inline i64 dist2(i32 ax, i32 ay, i32 bx, i32 by) { return sq64(ax - bx) + sq64(ay - by); }
inline bool within(i32 ax, i32 ay, i32 bx, i32 by, i32 r) { return dist2(ax, ay, bx, by) <= sq64(r); }
// The unit vector of angle `a` scaled to `len` (any unit).
inline i32 dirX(u16 a, i32 len) { return i32((i64(cosA(a)) * len) >> 14); }
inline i32 dirY(u16 a, i32 len) { return i32((i64(sinA(a)) * len) >> 14); }
// The signed difference b - a in angle units, -32768..32767.
inline i32 angleDiff(u16 a, u16 b) { return i32(i16(u16(b - a))); }
// Turns `from` toward `to` by at most `step`.
inline u16 turnToward(u16 from, u16 to, i32 step) {
    const i32 d = angleDiff(from, to);
    if (d > step) return u16(from + step);
    if (d < -step) return u16(from - step);
    return to;
}
// Degrees (as the tables give them, rounded at load) to angle units.
inline u16 degToA(i32 deg) { return u16((i64(deg) * 65536) / 360); }
// The closest approach of segment a->b to point c, squared (64-bit).
inline i64 segDist2(i32 ax, i32 ay, i32 bx, i32 by, i32 cx, i32 cy) {
    const i64 dx = i64(bx) - ax, dy = i64(by) - ay;
    const i64 l2 = dx * dx + dy * dy;
    i64 t = 0;
    if (l2 > 0) {
        t = ((i64(cx) - ax) * dx + (i64(cy) - ay) * dy) * 1024 / l2;
        t = t < 0 ? 0 : (t > 1024 ? 1024 : t);
    }
    const i64 px = ax + dx * t / 1024, py = ay + dy * t / 1024;
    return (px - cx) * (px - cx) + (py - cy) * (py - cy);
}

// The pools' handles: an index and a generation, so a stale handle is caught.
struct Handle {
    u16 index = 0xFFFF;
    u16 gen = 0;
    bool valid() const { return index != 0xFFFF; }
};

// A deterministic generator a stream (PCG32, integer only).
struct SimRng {
    u64 state = 0x853c49e6748fea9bULL, inc = 0xda3e39cb94b95bdbULL;
    void seed(u64 s, u64 stream) {
        state = 0;
        inc = (stream << 1u) | 1u;
        next();
        state += s;
        next();
    }
    u32 next() {
        const u64 old = state;
        state = old * 6364136223846793005ULL + inc;
        const u32 x = u32(((old >> 18u) ^ old) >> 27u);
        const u32 rot = u32(old >> 59u);
        return (x >> rot) | (x << ((32u - rot) & 31u));
    }
    // [lo, hi] inclusive.
    i32 range(i32 lo, i32 hi) { return hi <= lo ? lo : lo + i32(next() % u32(hi - lo + 1)); }
    // true with chance num/den.
    bool chance(i32 num, i32 den) { return i32(next() % u32(den)) < num; }
};

}  // namespace sq::sim
