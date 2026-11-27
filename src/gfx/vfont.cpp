#include "gfx/vfont.h"

#include <cstring>

#include "core/log.h"

namespace sq {

namespace {

int digit36(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'z') return c - 'a' + 10;
    return -1;
}

constexpr float kCap = 24.0f, kAdvance = 24.0f, kGlyphW = 16.0f;

}  // namespace

bool VectorFont::init(const char* text, u32 size) {
    segCount_ = 0;
    for (Glyph& g : glyphs_) g = Glyph{};
    const char* p = text;
    const char* const fileEnd = text + size;
    while (p < fileEnd) {
        const char* line = p;
        const char* end = static_cast<const char*>(std::memchr(p, '\n', size_t(fileEnd - p)));
        if (!end) end = fileEnd;
        p = end < fileEnd ? end + 1 : end;
        size_t len = size_t(end - line);
        if (len && line[len - 1] == '\r') --len;
        if (len < 2 || (line[0] == '/' && line[1] == '/') || line[1] != ' ') continue;
        const unsigned char ch = static_cast<unsigned char>(line[0]);
        if (ch >= 128) continue;
        Glyph& g = glyphs_[ch];
        g.first = u16(segCount_);
        g.defined = true;
        int px = 0, py = 0, points = 0, strokeFirst = segCount_;
        for (size_t i = 2; i <= len;) {
            const char c = i < len ? line[i] : '|';
            if (c == ' ') {
                ++i;
            } else if (c == '|') {
                if (segCount_ > strokeFirst) {  // a stroke's outer ends are flat
                    segs_[strokeFirst].ends |= kCapFlatStart;
                    segs_[segCount_ - 1].ends |= kCapFlatEnd;
                }
                points = 0;
                strokeFirst = segCount_;
                ++i;
            } else if (i + 1 < len && digit36(c) >= 0 && digit36(line[i + 1]) >= 0) {
                const int x = digit36(c), y = digit36(line[i + 1]);
                if (x > 16 || y > 24) {
                    SQ_ERR("vector font: '%c' has a point outside the grid", ch);
                    return false;
                }
                if (points > 0 && segCount_ < 1024) segs_[segCount_++] = {i8(px), i8(py), i8(x), i8(y), 0};
                px = x;
                py = y;
                ++points;
                i += 2;
            } else {
                SQ_ERR("vector font: unexpected '%c' in '%c'", c, ch);
                return false;
            }
        }
        g.count = u16(segCount_ - g.first);
    }
    glyphs_[' '].defined = true;
    SQ_LOG("vector font: %d segments", segCount_);
    return segCount_ > 0;
}

const VectorFont::Glyph* VectorFont::lookup(char c) const {
    unsigned char u = static_cast<unsigned char>(c);
    if (u >= 'a' && u <= 'z') u = u - 32;
    if (u < 128 && glyphs_[u].defined) return &glyphs_[u];
    return glyphs_['?'].defined ? &glyphs_['?'] : nullptr;
}

float VectorFont::width(const char* text, float cap) {
    const int n = int(std::strlen(text));
    return n > 0 ? (float(n - 1) * kAdvance + kGlyphW) * cap / kCap : 0.0f;
}

float VectorFont::draw(CapsuleList& out, float x, float y, const TextStyle& s, const char* text, TextAlign align) const {
    const float unit = s.cap / kCap;
    const float w = width(text, s.cap);
    if (align == TextAlign::Center) x -= w * 0.5f;
    else if (align == TextAlign::Right) x -= w;
    const float hw = maxv(0.6f, s.weight * 0.5f * unit);
    for (const char* c = text; *c; ++c, x += kAdvance * unit) {
        const Glyph* g = lookup(*c);
        if (!g) continue;
        for (int k = 0; k < g->count; ++k) {
            const Seg& sg = segs_[g->first + k];
            const V3 c0 = lerp(s.bottom, s.top, float(sg.y0) / kCap);
            const V3 c1 = lerp(s.bottom, s.top, float(sg.y1) / kCap);
            out.line({x + float(sg.x0) * unit, y - float(sg.y0) * unit}, {x + float(sg.x1) * unit, y - float(sg.y1) * unit}, hw, c0, c1,
                     sg.ends, s.skirt);
        }
    }
    return w;
}

}  // namespace sq
