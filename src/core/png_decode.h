#pragma once
// A small PNG reader for the content pack's textures (TECH_SPEC 9.3): 8-bit grey, RGB or RGBA, not interlaced, which is what
// tools/art writes. Inflate (RFC 1951) and the five filters, nothing else; no dependency. Used at load time only.

#include "core/types.h"

namespace sq {

struct Image8 {
    int w = 0, h = 0, channels = 0;  // 1, 3 or 4
    u8* pixels = nullptr;            // w * h * channels bytes, top row first; free with std::free
};

// False (and logs why) for anything it does not read; `what` names the file in the message.
bool decodePng(const u8* data, u32 size, Image8& out, const char* what);

// zlib's stream (2-byte header, deflate, Adler-32) into `out` of exactly `outSize` bytes. Exposed for the tests.
bool inflateZlib(const u8* in, u32 inSize, u8* out, u32 outSize);

}  // namespace sq
