#include "game/save.h"

#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

#include "core/log.h"

namespace sq {

namespace {

u32 fnv(const char* s, size_t n) {
    u32 h = 2166136261u;
    for (size_t i = 0; i < n; ++i) h = (h ^ u8(s[i])) * 16777619u;
    return h;
}

__attribute__((format(printf, 4, 5))) void appendf(char* out, int& n, int cap, const char* fmt, ...) {
    if (n >= cap) return;
    va_list ap;
    va_start(ap, fmt);
    n += std::vsnprintf(out + n, size_t(cap - n), fmt, ap);
    va_end(ap);
}

// The whole file as text; the checksum covers everything before its own line.
int format(const SaveData& s, char* out, int cap) {
    int n = 0;
#define put(...) appendf(out, n, cap, __VA_ARGS__)
    put("version=%d\nearned=%lld\nscrap=%lld\nparts=%d\n", s.version, s.earned, s.scrap, s.parts);
    for (int r = 0; r < 3; ++r) {
        put("stars%d=", r);
        for (int i = 0; i < kSaveContracts; ++i) put("%c", char('0' + (s.stars[r][i] & 7)));
        put("\n");
    }
    for (int w = 0; w < s.weaponCount; ++w) put("w.%s=%d,%d\n", s.weaponId[w], s.weaponLevel[w], s.weaponRarity[w]);
    put("hero=%s\nprimary=%s\nheavy=%s\ngadget=%s\nsuit=%s\n", s.hero, s.primary, s.heavy, s.gadget, s.suit);
    put("board=%d,%d,%d\n", s.boardWorld, s.boardContract, s.boardRank);
    put("volume=%d,%d,%d\nshake=%d\ntext=%d\nstick=%d\n", s.masterPct, s.musicPct, s.effectsPct, s.shakePct, s.textPct, s.stickPct);
    put("flags=%d,%d,%d,%d,%d\ntier=%d\nnotice=%d\n", s.reduceFlashing, s.leftHanded, s.autoFire, s.aimHelp, s.haptics, s.tier, s.noticeSeen);
    put("overtime_best=%lld\ndaily=%d,%lld\n", s.overtimeBest, s.dailyDate, s.dailyBest);
#undef put
    return n;
}

bool parse(const char* text, SaveData& out) {
    SaveData s;
    s.weaponCount = 0;
    const char* sum = std::strstr(text, "sum=");
    if (!sum || (sum != text && sum[-1] != '\n')) return false;
    const u32 want = u32(std::strtoul(sum + 4, nullptr, 16));
    if (fnv(text, size_t(sum - text)) != want) return false;
    const char* p = text;
    while (p < sum) {
        const char* end = std::strchr(p, '\n');
        if (!end || end > sum) break;
        char line[256];
        const size_t len = minv<size_t>(size_t(end - p), sizeof line - 1);
        std::memcpy(line, p, len);
        line[len] = 0;
        p = end + 1;
        char* eq = std::strchr(line, '=');
        if (!eq) continue;
        *eq = 0;
        const char* k = line;
        const char* v = eq + 1;
        auto copy = [&](char* dst, size_t n) { std::snprintf(dst, n, "%s", v); };
        if (!std::strcmp(k, "version")) s.version = std::atoi(v);
        else if (!std::strcmp(k, "earned")) s.earned = std::atoll(v);
        else if (!std::strcmp(k, "scrap")) s.scrap = std::atoll(v);
        else if (!std::strcmp(k, "parts")) s.parts = std::atoi(v);
        else if (!std::strncmp(k, "stars", 5) && k[5] >= '0' && k[5] <= '2') {
            const int r = k[5] - '0';
            for (int i = 0; i < kSaveContracts && v[i]; ++i) s.stars[r][i] = u8(clampv(v[i] - '0', 0, 7));
        } else if (!std::strncmp(k, "w.", 2) && s.weaponCount < kSaveWeapons) {
            int lv = 1, ra = 0;
            if (std::sscanf(v, "%d,%d", &lv, &ra) == 2) {
                std::snprintf(s.weaponId[s.weaponCount], sizeof s.weaponId[0], "%s", k + 2);
                s.weaponLevel[s.weaponCount] = u8(clampv(lv, 0, 10));
                s.weaponRarity[s.weaponCount] = u8(clampv(ra, 0, 4));
                ++s.weaponCount;
            }
        } else if (!std::strcmp(k, "hero")) copy(s.hero, sizeof s.hero);
        else if (!std::strcmp(k, "primary")) copy(s.primary, sizeof s.primary);
        else if (!std::strcmp(k, "heavy")) copy(s.heavy, sizeof s.heavy);
        else if (!std::strcmp(k, "gadget")) copy(s.gadget, sizeof s.gadget);
        else if (!std::strcmp(k, "suit")) copy(s.suit, sizeof s.suit);
        else if (!std::strcmp(k, "board")) std::sscanf(v, "%d,%d,%d", &s.boardWorld, &s.boardContract, &s.boardRank);
        else if (!std::strcmp(k, "volume")) std::sscanf(v, "%d,%d,%d", &s.masterPct, &s.musicPct, &s.effectsPct);
        else if (!std::strcmp(k, "shake")) s.shakePct = std::atoi(v);
        else if (!std::strcmp(k, "text")) s.textPct = std::atoi(v);
        else if (!std::strcmp(k, "stick")) s.stickPct = std::atoi(v);
        else if (!std::strcmp(k, "flags")) {
            int a = 0, b = 0, c = 0, d = 1, e = 1;
            std::sscanf(v, "%d,%d,%d,%d,%d", &a, &b, &c, &d, &e);
            s.reduceFlashing = a, s.leftHanded = b, s.autoFire = c, s.aimHelp = d, s.haptics = e;
        } else if (!std::strcmp(k, "tier")) s.tier = clampv(std::atoi(v), -1, 2);
        else if (!std::strcmp(k, "notice")) s.noticeSeen = std::atoi(v) != 0;
        else if (!std::strcmp(k, "overtime_best")) s.overtimeBest = std::atoll(v);
        else if (!std::strcmp(k, "daily")) std::sscanf(v, "%d,%lld", &s.dailyDate, &s.dailyBest);
    }
    // nonsense in, defaults out: every number held to what play can make
    s.parts = clampv(s.parts, 0, 1000000);
    s.boardWorld = clampv(s.boardWorld, 1, 10);
    s.boardContract = clampv(s.boardContract, 1, 12);
    s.boardRank = clampv(s.boardRank, 0, 2);
    for (int* pct : {&s.masterPct, &s.musicPct, &s.effectsPct, &s.shakePct}) *pct = clampv(*pct, 0, 100);
    s.textPct = clampv(s.textPct, 90, 130);
    s.stickPct = clampv(s.stickPct, 70, 150);
    if (s.scrap < 0) s.scrap = 0;
    out = s;
    return true;
}

bool readFile(const char* path, char* buf, int cap) {
    FILE* f = std::fopen(path, "rb");
    if (!f) return false;
    const size_t n = std::fread(buf, 1, size_t(cap - 1), f);
    std::fclose(f);
    buf[n] = 0;
    return n > 0;
}

}  // namespace

int saveWeapon(SaveData& s, const char* id, bool add) {
    for (int i = 0; i < s.weaponCount; ++i)
        if (!std::strcmp(s.weaponId[i], id)) return i;
    if (!add || s.weaponCount >= kSaveWeapons) return -1;
    std::snprintf(s.weaponId[s.weaponCount], sizeof s.weaponId[0], "%s", id);
    s.weaponLevel[s.weaponCount] = 1;
    s.weaponRarity[s.weaponCount] = 0;
    return s.weaponCount++;
}

bool loadSave(const char* path, SaveData& out) {
    static char buf[32768];
    out = SaveData();
    if (readFile(path, buf, sizeof buf) && parse(buf, out)) return true;
    char bak[600];
    std::snprintf(bak, sizeof bak, "%s.bak", path);
    if (readFile(bak, buf, sizeof buf) && parse(buf, out)) {
        SQ_WARN("save: %s failed its checksum; the previous save was read", path);
        return true;
    }
    out = SaveData();
    return false;
}

bool writeSave(const char* path, const SaveData& s) {
    static char buf[32768];
    int n = format(s, buf, int(sizeof buf) - 32);
    n += std::snprintf(buf + n, sizeof buf - size_t(n), "sum=%08x\n", fnv(buf, size_t(n)));
    char tmp[600], bak[600];
    std::snprintf(tmp, sizeof tmp, "%s.tmp", path);
    std::snprintf(bak, sizeof bak, "%s.bak", path);
    FILE* f = std::fopen(tmp, "wb");
    if (!f) return false;
    const bool ok = std::fwrite(buf, 1, size_t(n), f) == size_t(n) && std::fflush(f) == 0;
    std::fclose(f);
    if (!ok) return false;
    std::remove(bak);
    std::rename(path, bak);
    return std::rename(tmp, path) == 0;
}

}  // namespace sq
