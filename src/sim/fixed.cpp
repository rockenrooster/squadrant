#include "sim/fixed.h"

namespace sq::sim {

namespace {
#include "sim/trig_table.inc"
}  // namespace

i32 sinA(u16 a) { return kSin[a >> 4]; }
i32 cosA(u16 a) { return kSin[u16(a + 16384) >> 4]; }

u16 atan2A(i32 y, i32 x) {
    if (x == 0 && y == 0) return 0;
    const i64 ax = x < 0 ? -i64(x) : i64(x), ay = y < 0 ? -i64(y) : i64(y);
    // the first octant's angle from the table, then folded out
    u16 a;
    if (ay <= ax) a = kAtan[(ay * 1024) / ax];
    else a = u16(16384 - kAtan[(ax * 1024) / ay]);
    if (x < 0) a = u16(32768 - a);
    if (y < 0) a = u16(-i32(a));
    return a;
}

u32 isqrt64(u64 v) {
    if (v == 0) return 0;
    u64 r = 0, bit = u64(1) << 62;
    while (bit > v) bit >>= 2;
    while (bit) {
        if (v >= r + bit) {
            v -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return u32(r);
}

}  // namespace sq::sim
