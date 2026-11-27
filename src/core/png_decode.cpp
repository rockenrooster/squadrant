#include "core/png_decode.h"

#include <cstdlib>
#include <cstring>

#include "core/log.h"

namespace sq {

namespace {

struct Bits {
    const u8* p;
    const u8* end;
    u32 buf = 0;
    int count = 0;
    bool overrun = false;
    u32 need(int n) {  // the next n bits, least significant first (n <= 24)
        while (count < n) {
            u32 byte = 0;
            if (p < end) byte = *p++;
            else overrun = true;
            buf |= byte << count;
            count += 8;
        }
        const u32 v = buf & ((1u << n) - 1u);
        buf >>= n;
        count -= n;
        return v;
    }
};

// A canonical Huffman code: a fast table for codes up to kFast bits, then puff's walk for the longer ones.
constexpr int kFast = 10;
struct Huff {
    u16 count[16] = {};
    u16 symbol[320] = {};
    u16 fast[1 << kFast] = {};  // (length << 12) | symbol; 0 = longer than kFast
    bool build(const u8* lengths, int n) {
        std::memset(count, 0, sizeof count);
        for (int i = 0; i < n; ++i) ++count[lengths[i]];
        count[0] = 0;
        int left = 1;
        for (int len = 1; len < 16; ++len) {
            left <<= 1;
            left -= count[len];
            if (left < 0) return false;  // over-subscribed
        }
        u16 offs[16];
        offs[1] = 0;
        for (int len = 1; len < 15; ++len) offs[len + 1] = u16(offs[len] + count[len]);
        for (int i = 0; i < n; ++i)
            if (lengths[i]) symbol[offs[lengths[i]]++] = u16(i);
        // The fast table: walk the codes in canonical order.
        std::memset(fast, 0, sizeof fast);
        int code = 0, index = 0;
        for (int len = 1; len <= kFast; ++len) {
            for (int k = 0; k < count[len]; ++k, ++code, ++index) {
                // The code is read MSB-first from the stream's bits: reverse it to index by the bits as they arrive.
                int rev = 0;
                for (int b = 0; b < len; ++b) rev |= ((code >> b) & 1) << (len - 1 - b);
                for (int fill = rev; fill < (1 << kFast); fill += 1 << len) fast[fill] = u16((len << 12) | symbol[index]);
            }
            code <<= 1;
        }
        return true;
    }
    int decode(Bits& s) const {
        const u32 peek = s.need(kFast);
        const u16 f = fast[peek];
        if (f) {
            const int len = f >> 12;
            // give back the bits not used
            s.buf = (s.buf << (kFast - len)) | (peek >> len);
            s.count += kFast - len;
            return f & 0x0FFF;
        }
        // Longer code: start again from the first bit, puff's way.
        s.buf = (s.buf << kFast) | peek;
        s.count += kFast;
        int code = 0, first = 0, index = 0;
        for (int len = 1; len < 16; ++len) {
            code |= int(s.need(1));
            const int c = count[len];
            if (code - c < first) return symbol[index + (code - first)];
            index += c;
            first += c;
            first <<= 1;
            code <<= 1;
        }
        return -1;
    }
};

constexpr u16 kLenBase[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
constexpr u8 kLenExtra[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
constexpr u16 kDistBase[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073,
                               4097, 6145, 8193, 12289, 16385, 24577};
constexpr u8 kDistExtra[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};

bool codes(Bits& s, const Huff& lit, const Huff& dist, u8* out, u32 cap, u32& at) {
    for (;;) {
        const int sym = lit.decode(s);
        if (sym < 0 || s.overrun) return false;
        if (sym < 256) {
            if (at >= cap) return false;
            out[at++] = u8(sym);
        } else if (sym == 256) {
            return true;
        } else {
            const int li = sym - 257;
            if (li >= 29) return false;
            const u32 len = kLenBase[li] + s.need(kLenExtra[li]);
            const int di = dist.decode(s);
            if (di < 0 || di >= 30) return false;
            const u32 d = kDistBase[di] + s.need(kDistExtra[di]);
            if (d > at || at + len > cap) return false;
            for (u32 k = 0; k < len; ++k, ++at) out[at] = out[at - d];
        }
    }
}

u32 be32(const u8* p) { return (u32(p[0]) << 24) | (u32(p[1]) << 16) | (u32(p[2]) << 8) | u32(p[3]); }

int paeth(int a, int b, int c) {
    const int p = a + b - c, pa = p > a ? p - a : a - p, pb = p > b ? p - b : b - p, pc = p > c ? p - c : c - p;
    return pa <= pb && pa <= pc ? a : (pb <= pc ? b : c);
}

}  // namespace

bool inflateZlib(const u8* in, u32 inSize, u8* out, u32 outSize) {
    if (inSize < 6 || (in[0] & 0x0F) != 8 || ((u32(in[0]) << 8) | in[1]) % 31 != 0 || (in[1] & 0x20)) return false;
    // (the Adler-32 bytes stay readable: the fast table peeks up to kFast bits past a block's last code)
    Bits s{in + 2, in + inSize};
    u32 at = 0;
    static Huff lit, dist;  // (load time only, one thread)
    bool last = false;
    while (!last) {
        last = s.need(1) != 0;
        const u32 type = s.need(2);
        if (type == 0) {
            // to the byte boundary; whole bytes already pulled into the bit buffer are given back
            s.buf >>= s.count & 7;
            s.count -= s.count & 7;
            s.p -= s.count / 8;
            s.buf = 0;
            s.count = 0;
            if (s.end - s.p < 4) return false;
            const u32 len = u32(s.p[0]) | (u32(s.p[1]) << 8), nlen = u32(s.p[2]) | (u32(s.p[3]) << 8);
            s.p += 4;
            if ((len ^ 0xFFFFu) != nlen || u32(s.end - s.p) < len || at + len > outSize) return false;
            std::memcpy(out + at, s.p, len);
            s.p += len;
            at += len;
        } else if (type == 1) {
            u8 l[288 + 30];
            for (int i = 0; i < 144; ++i) l[i] = 8;
            for (int i = 144; i < 256; ++i) l[i] = 9;
            for (int i = 256; i < 280; ++i) l[i] = 7;
            for (int i = 280; i < 288; ++i) l[i] = 8;
            for (int i = 0; i < 30; ++i) l[288 + i] = 5;
            if (!lit.build(l, 288) || !dist.build(l + 288, 30) || !codes(s, lit, dist, out, outSize, at)) return false;
        } else if (type == 2) {
            const int nlen = int(s.need(5)) + 257, ndist = int(s.need(5)) + 1, ncode = int(s.need(4)) + 4;
            if (nlen > 286 || ndist > 30) return false;
            static const u8 order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
            u8 cl[19] = {};
            for (int i = 0; i < ncode; ++i) cl[order[i]] = u8(s.need(3));
            Huff lencode;
            if (!lencode.build(cl, 19)) return false;
            u8 l[316] = {};
            int i = 0;
            while (i < nlen + ndist) {
                const int sym = lencode.decode(s);
                if (sym < 0 || s.overrun) return false;
                if (sym < 16) {
                    l[i++] = u8(sym);
                } else {
                    u8 v = 0;
                    int rep;
                    if (sym == 16) {
                        if (i == 0) return false;
                        v = l[i - 1];
                        rep = 3 + int(s.need(2));
                    } else if (sym == 17) {
                        rep = 3 + int(s.need(3));
                    } else {
                        rep = 11 + int(s.need(7));
                    }
                    if (i + rep > nlen + ndist) return false;
                    while (rep--) l[i++] = v;
                }
            }
            if (l[256] == 0) return false;
            if (!lit.build(l, nlen) || !dist.build(l + nlen, ndist) || !codes(s, lit, dist, out, outSize, at)) return false;
        } else {
            return false;
        }
        if (s.overrun) return false;
    }
    if (at != outSize) return false;
    // Adler-32 over the output.
    u32 a = 1, b = 0;
    for (u32 k = 0; k < outSize;) {
        const u32 n = minv(outSize - k, 5552u);
        for (u32 j = 0; j < n; ++j, ++k) {
            a += out[k];
            b += a;
        }
        a %= 65521u;
        b %= 65521u;
    }
    const u8* t = in + inSize - 4;
    return ((b << 16) | a) == be32(t);
}

bool decodePng(const u8* data, u32 size, Image8& out, const char* what) {
    out = Image8{};
    static const u8 sig[8] = {137, 80, 78, 71, 13, 10, 26, 10};
    if (!data || size < 33 || std::memcmp(data, sig, 8) != 0 || std::memcmp(data + 12, "IHDR", 4) != 0) {
        SQ_ERR("png %s: not a PNG", what);
        return false;
    }
    const u32 w = be32(data + 16), h = be32(data + 20);
    const u8 depth = data[24], type = data[25], interlace = data[28];
    const int ch = type == 0 ? 1 : type == 2 ? 3 : type == 6 ? 4 : 0;
    if (depth != 8 || ch == 0 || interlace != 0 || w == 0 || h == 0 || w > 8192 || h > 8192) {
        SQ_ERR("png %s: %ux%u, depth %u, type %u, interlace %u: not read here", what, w, h, depth, type, interlace);
        return false;
    }
    // The IDAT chunks, joined.
    u32 idat = 0;
    for (u32 o = 8; o + 12 <= size;) {
        const u32 len = be32(data + o);
        if (u64(o) + 12 + len > size) break;
        if (!std::memcmp(data + o + 4, "IDAT", 4)) idat += len;
        o += 12 + len;
    }
    u8* z = static_cast<u8*>(std::malloc(idat ? idat : 1));
    const u32 stride = w * u32(ch);
    const u32 rawSize = (stride + 1) * h;
    u8* raw = static_cast<u8*>(std::malloc(rawSize));
    u8* px = static_cast<u8*>(std::malloc(size_t(stride) * h));
    bool ok = z && raw && px;
    if (ok) {
        u32 at = 0;
        for (u32 o = 8; o + 12 <= size;) {
            const u32 len = be32(data + o);
            if (u64(o) + 12 + len > size) break;
            if (!std::memcmp(data + o + 4, "IDAT", 4)) {
                std::memcpy(z + at, data + o + 8, len);
                at += len;
            }
            o += 12 + len;
        }
        ok = inflateZlib(z, idat, raw, rawSize);
        if (!ok) SQ_ERR("png %s: the image data does not inflate", what);
    }
    for (u32 y = 0; ok && y < h; ++y) {
        const u8 f = raw[y * (stride + 1)];
        const u8* src = raw + y * (stride + 1) + 1;
        u8* row = px + size_t(y) * stride;
        const u8* up = y ? row - stride : nullptr;
        for (u32 x = 0; x < stride; ++x) {
            const int a = x >= u32(ch) ? row[x - ch] : 0, b = up ? up[x] : 0, c = (up && x >= u32(ch)) ? up[x - ch] : 0;
            int v = src[x];
            switch (f) {
                case 0: break;
                case 1: v += a; break;
                case 2: v += b; break;
                case 3: v += (a + b) >> 1; break;
                case 4: v += paeth(a, b, c); break;
                default: ok = false; break;
            }
            row[x] = u8(v);
        }
        if (!ok) SQ_ERR("png %s: filter %u on row %u", what, f, y);
    }
    std::free(z);
    std::free(raw);
    if (!ok) {
        std::free(px);
        return false;
    }
    out = {int(w), int(h), ch, px};
    return true;
}

}  // namespace sq
