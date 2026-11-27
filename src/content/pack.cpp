#include "content/pack.h"

#include <cstring>

#include "core/log.h"

namespace sq {

bool Pack::open(const void* data, u64 size) {
    base_ = nullptr;
    toc_ = nullptr;
    count_ = 0;
    const u8* p = static_cast<const u8*>(data);
    if (!p || size < 32 || std::memcmp(p, "SQPK", 4) != 0) {
        SQ_ERR("pack: not a content pack");
        return false;
    }
    u32 version = 0, count = 0;
    u64 hash = 0, total = 0;
    std::memcpy(&version, p + 4, 4);
    std::memcpy(&count, p + 8, 4);
    std::memcpy(&hash, p + 16, 8);
    std::memcpy(&total, p + 24, 8);
    if (version != 1 || total != size || count > 65536 || 32 + u64(count) * sizeof(Toc) > size) {
        SQ_ERR("pack: version %u, %u entries, %llu bytes of %llu", version, count, (unsigned long long)total,
               (unsigned long long)size);
        return false;
    }
    static_assert(sizeof(Toc) == 64, "the pack's table of contents");
    const Toc* toc = reinterpret_cast<const Toc*>(p + 32);
    for (u32 i = 0; i < count; ++i) {
        const Toc& e = toc[i];
        if (std::memchr(e.name, 0, sizeof e.name) == nullptr || u64(e.offset) + e.size > size || e.offset % 16 != 0) {
            SQ_ERR("pack: entry %u is out of bounds", i);
            return false;
        }
    }
    base_ = p;
    toc_ = toc;
    count_ = int(count);
    hash_ = hash;
    return true;
}

PackEntry Pack::find(const char* name) const {
    for (int i = 0; i < count_; ++i)
        if (std::strncmp(toc_[i].name, name, sizeof toc_[i].name) == 0) return {base_ + toc_[i].offset, toc_[i].size};
    return {};
}

const char* Pack::name(int i) const { return i >= 0 && i < count_ ? toc_[i].name : ""; }

}  // namespace sq
