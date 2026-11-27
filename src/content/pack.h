#pragma once
// The content pack (TECH_SPEC 9.2, tools/content.py): design tables and assets in one file, read in place. The caller owns
// the memory (the game loads the file with SDL; the tests with stdio) and keeps it for the life of the pack.

#include "core/types.h"

namespace sq {

struct PackEntry {
    const u8* data = nullptr;
    u32 size = 0;
};

class Pack {
public:
    // Checks the header, the table of contents and every entry's bounds; false (and logs why) on a bad file.
    bool open(const void* data, u64 size);
    // An entry by name ("tuning", "font", "mesh/hero", "anim/skitter"); data null when there is none.
    PackEntry find(const char* name) const;
    u64 contentHash() const { return hash_; }
    int count() const { return count_; }
    // The name of entry i (for listing).
    const char* name(int i) const;

private:
    struct Toc {
        char name[48];
        u32 offset, size;
        u64 hash;
    };
    const u8* base_ = nullptr;
    const Toc* toc_ = nullptr;
    int count_ = 0;
    u64 hash_ = 0;
};

}  // namespace sq
