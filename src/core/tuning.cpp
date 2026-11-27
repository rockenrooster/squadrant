#include "core/tuning.h"

#include <cstdlib>
#include <cstring>

#include "core/log.h"

namespace sq {

namespace {

struct Record {
    char name[56];
    float value;
    u32 zero;
};
static_assert(sizeof(Record) == 64, "the pack's record");

const Record* g_records = nullptr;
int g_count = 0;
// --set values: a run overrides at most a few, so they sit beside the pack's (read-only) records.
constexpr int kMaxOverrides = 32;
struct Override {
    int index;
    float value;
};
Override g_over[kMaxOverrides];
int g_overCount = 0;

int find(const char* name) {
    int lo = 0, hi = g_count - 1;
    while (lo <= hi) {
        const int mid = (lo + hi) / 2;
        const int c = std::strncmp(g_records[mid].name, name, sizeof g_records[mid].name);
        if (c == 0) return mid;
        if (c < 0) lo = mid + 1;
        else hi = mid - 1;
    }
    return -1;
}

}  // namespace

bool tuningLoad(const void* data, u32 size) {
    g_records = nullptr;
    g_count = 0;
    g_overCount = 0;
    if (!data || size < 4) return false;
    u32 n = 0;
    std::memcpy(&n, data, 4);
    if (u64(n) * sizeof(Record) + 4 != size) {
        SQ_ERR("tuning: %u records do not fill %u bytes", n, size);
        return false;
    }
    g_records = reinterpret_cast<const Record*>(static_cast<const u8*>(data) + 4);  // 16-aligned entry + 4: floats stay aligned
    g_count = int(n);
    for (int i = 1; i < g_count; ++i) {
        if (std::strncmp(g_records[i - 1].name, g_records[i].name, sizeof g_records[i].name) >= 0) {
            SQ_ERR("tuning: records out of order at %d", i);
            g_count = 0;
            return false;
        }
    }
    return true;
}

float tun(const char* name, float fallback) {
    const int i = find(name);
    if (i < 0) {
        SQ_ERR("tuning: no value named %s", name);
        return fallback;
    }
    for (int k = 0; k < g_overCount; ++k)
        if (g_over[k].index == i) return g_over[k].value;
    return g_records[i].value;
}

bool tunHas(const char* name) { return find(name) >= 0; }

bool setTuningPair(const char* pair) {
    const char* eq = std::strchr(pair, '=');
    if (!eq || eq == pair) return false;
    char name[64];
    const size_t n = size_t(eq - pair);
    if (n >= sizeof name) return false;
    std::memcpy(name, pair, n);
    name[n] = 0;
    char* end = nullptr;
    const float v = std::strtof(eq + 1, &end);
    if (end == eq + 1 || *end != '\0') return false;
    const int i = find(name);
    if (i < 0) return false;
    for (int k = 0; k < g_overCount; ++k)
        if (g_over[k].index == i) {
            g_over[k].value = v;
            return true;
        }
    if (g_overCount >= kMaxOverrides) return false;
    g_over[g_overCount++] = {i, v};
    SQ_LOG("tuning: %s = %g (--set)", name, double(v));
    return true;
}

int tuningCount() { return g_count; }

}  // namespace sq
