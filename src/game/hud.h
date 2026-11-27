#pragma once
// Screen layout in dp inside the safe area, rectangles, the UI's colours (GAME_DESIGN 8.5, 10), and the HUD.

#include <cmath>

#include "core/mathx.h"
#include "game/input.h"
#include "gfx/text.h"

namespace sq {

struct Layout {
    int w = 1, h = 1;
    float dp = 1;
    SafeArea safe;
    float px(float dpv) const { return dpv * dp; }
    float top() const { return safe.top; }
    float bottom() const { return float(h) - safe.bottom; }
};

struct Rect {
    float x, y, w, h;  // pixels, top-left
    bool contains(float px, float py) const { return px >= x && px <= x + w && py >= y && py <= y + h; }
    float cx() const { return x + w * 0.5f; }
    float cy() const { return y + h * 0.5f; }
};

// The UI's skin (ART_DIRECTION 2, 8): ink panels, hazard yellow for what the company says, the seat colours for what a seat owns.
constexpr u32 kInk = 0x0A0C14;
constexpr u32 kWhite = 0xFFFFFF;
constexpr u32 kAccent = 0xFFD21E;   // hazard yellow
constexpr u32 kAccentDeep = 0x6A5200;
constexpr u32 kGoldHex = 0xFFC83A;  // scrap; the update pill
constexpr u32 kDangerHex = 0xFF4650;
constexpr u32 kMuted = 0x969CA8;
constexpr u32 kPaper = 0xF2EDE0;
inline V3 hexColor(u32 rgb) {
    return {float((rgb >> 16) & 0xFF) / 255.0f, float((rgb >> 8) & 0xFF) / 255.0f, float(rgb & 0xFF) / 255.0f};
}
// The same colour in linear light: what the HUD's capsules take (their shader encodes to sRGB).
inline V3 hexLinear(u32 rgb) {
    auto lin = [](float v) { return v <= 0.04045f ? v / 12.92f : std::pow((v + 0.055f) / 1.055f, 2.4f); };
    const V3 c = hexColor(rgb);
    return {lin(c.x), lin(c.y), lin(c.z)};
}
inline float relLuminance(V3 c) {
    auto lin = [](float v) { return v <= 0.04045f ? v / 12.92f : std::pow((v + 0.055f) / 1.055f, 2.4f); };
    return 0.2126f * lin(c.x) + 0.7152f * lin(c.y) + 0.0722f * lin(c.z);
}
inline float contrast(V3 a, V3 b) {
    const float la = relLuminance(a), lb = relLuminance(b);
    return (maxv(la, lb) + 0.05f) / (minv(la, lb) + 0.05f);
}

// The pause ring's touch rectangle (48 dp), top right inside the safe area.
inline Rect hudPauseRect(const Layout& L) {
    const float s = L.px(48);
    return {float(L.w) - L.safe.right - L.px(8) - s, L.top() + L.px(6), s, s};
}

void formatThousands(long long v, char* buf, int n);

}  // namespace sq
