#pragma once
// SQ Stencil, the game's display face (ART_DIRECTION 8.2; design/vector_font.txt through the content pack's "font"), drawn as
// capsules. RAVEFORM's stroke-font format on a finer grid: x 0..16, y 0..24 (cap height 24 units, y up from the baseline),
// points as two base-36 digits, monospaced with an advance of 24. A stroke's two outer ends are flat (the stencil bridges stay
// open); joins inside a stroke are round.

#include "gfx/lines.h"

namespace sq {

struct TextStyle {
    float cap = 24.0f;      // pixels for the cap height
    V3 top{1, 1, 1};        // colour at the cap height (linear; times the intensity)
    V3 bottom{1, 1, 1};     // colour at the baseline
    float weight = 3.4f;    // stroke thickness in font units
    float skirt = 0.0f;     // soft halo in pixels
};

enum class TextAlign { Left, Center, Right };

class VectorFont {
public:
    // `text`: the font file's bytes (not zero-terminated).
    bool init(const char* text, u32 size);
    // `y` is the baseline; returns the width drawn.
    float draw(CapsuleList& out, float x, float y, const TextStyle& s, const char* text, TextAlign align = TextAlign::Left) const;
    static float width(const char* text, float cap);
    int segments() const { return segCount_; }
    bool has(char c) const { return lookup(c) != nullptr; }

private:
    struct Seg {
        i8 x0, y0, x1, y1;
        u8 ends;  // kCapFlatStart, kCapFlatEnd
    };
    struct Glyph {
        u16 first = 0, count = 0;
        bool defined = false;
    };
    const Glyph* lookup(char c) const;
    Glyph glyphs_[128];
    Seg segs_[1024];
    int segCount_ = 0;
};

}  // namespace sq
