#include "core/tuning.h"

#include <cstdarg>
#include <cstdio>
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

int tunLowerBound(const char* prefix) {
    int lo = 0, hi = g_count;
    while (lo < hi) {
        const int mid = (lo + hi) / 2;
        if (std::strncmp(g_records[mid].name, prefix, sizeof g_records[mid].name) < 0) lo = mid + 1;
        else hi = mid;
    }
    return lo;
}
const char* tunNameAt(int i) { return i >= 0 && i < g_count ? g_records[i].name : ""; }
float tunValueAt(int i) {
    for (int k = 0; k < g_overCount; ++k)
        if (g_over[k].index == i) return g_over[k].value;
    return i >= 0 && i < g_count ? g_records[i].value : 0.0f;
}

float tunf(float fallback, const char* fmt, ...) {
    char name[96];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(name, sizeof name, fmt, ap);
    va_end(ap);
    const int i = find(name);
    return i < 0 ? fallback : tunValueAt(i);
}

bool tunHasf(const char* fmt, ...) {
    char name[96];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(name, sizeof name, fmt, ap);
    va_end(ap);
    return find(name) >= 0;
}

// ---------------------------------------------------------------------------------------------------------------- text

namespace {
struct TextRecord {
    char name[56];
    u32 offset, length;
};
static_assert(sizeof(TextRecord) == 64, "the pack's text record");
const TextRecord* g_text = nullptr;
const char* g_textBlob = nullptr;
int g_textCount = 0;

int findText(const char* name) {
    int lo = 0, hi = g_textCount - 1;
    while (lo <= hi) {
        const int mid = (lo + hi) / 2;
        const int c = std::strncmp(g_text[mid].name, name, sizeof g_text[mid].name);
        if (c == 0) return mid;
        if (c < 0) lo = mid + 1;
        else hi = mid - 1;
    }
    return -1;
}
}  // namespace

bool textLoad(const void* data, u32 size) {
    g_text = nullptr;
    g_textCount = 0;
    if (!data || size < 4) return false;
    u32 n = 0;
    std::memcpy(&n, data, 4);
    if (u64(n) * sizeof(TextRecord) + 4 > size) return false;
    g_text = reinterpret_cast<const TextRecord*>(static_cast<const u8*>(data) + 4);
    g_textBlob = reinterpret_cast<const char*>(data) + 4 + n * sizeof(TextRecord);
    const u32 blobSize = size - 4 - n * u32(sizeof(TextRecord));
    for (u32 i = 0; i < n; ++i)
        if (u64(g_text[i].offset) + g_text[i].length + 1 > blobSize) return false;
    g_textCount = int(n);
    return true;
}

const char* text(const char* name) {
    const int i = findText(name);
    return i < 0 ? nullptr : g_textBlob + g_text[i].offset;
}

const char* textf(const char* fmt, ...) {
    char name[96];
    va_list ap;
    va_start(ap, fmt);
    std::vsnprintf(name, sizeof name, fmt, ap);
    va_end(ap);
    return text(name);
}

int textLowerBound(const char* prefix) {
    int lo = 0, hi = g_textCount;
    while (lo < hi) {
        const int mid = (lo + hi) / 2;
        if (std::strncmp(g_text[mid].name, prefix, sizeof g_text[mid].name) < 0) lo = mid + 1;
        else hi = mid;
    }
    return lo;
}
int textCount() { return g_textCount; }
const char* textNameAt(int i) { return i >= 0 && i < g_textCount ? g_text[i].name : ""; }
const char* textAt(int i) { return i >= 0 && i < g_textCount ? g_textBlob + g_text[i].offset : ""; }

}  // namespace sq
