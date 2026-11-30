// The HUD (ART_DIRECTION 8.5) and, until P5's screens, the title and the results.
#include <cmath>
#include <cstdio>
#include <cstring>

#include "build_stamp.h"
#include "core/tuning.h"
#include "game/game.h"
#include "platform/platform.h"

namespace sq {

extern sim::Content g_content;
extern sim::World g_world;

namespace {
using namespace sim;
const char* kButtons[4] = {"DASH", "GADGET", "SWAP", "OVERTIME"};  // GAME_DESIGN 2's names
const u8 kButtonBits[4] = {kDash, kGadget, kSwap, kOvertime};

void arc(CapsuleList& out, V2 c, float r, float a0, float a1, float halfW, V3 col) {
    const int seg = maxv(2, int(std::fabs(a1 - a0) * 12));
    for (int k = 0; k < seg; ++k) {
        const float t0 = a0 + (a1 - a0) * float(k) / seg, t1 = a0 + (a1 - a0) * float(k + 1) / seg;
        out.line({c.x + std::cos(t0) * r, c.y - std::sin(t0) * r}, {c.x + std::cos(t1) * r, c.y - std::sin(t1) * r}, halfW, col);
    }
}
}  // namespace

void formatThousands(long long v, char* buf, int n) {
    char raw[32];
    std::snprintf(raw, sizeof raw, "%lld", v < 0 ? -v : v);
    const int len = int(std::strlen(raw));
    int o = 0;
    if (v < 0 && o < n - 1) buf[o++] = '-';
    for (int i = 0; i < len && o < n - 1; ++i) {
        buf[o++] = raw[i];
        if ((len - 1 - i) % 3 == 0 && i < len - 1 && o < n - 1) buf[o++] = ',';
    }
    buf[o] = 0;
}

Rect Game::buttonRect(int i) const {
    // four buttons in an arc over the right thumb (GAME_DESIGN 2), 64 dp each
    // centred on the aim stick and clear of its ring at any STICK SIZE (they overlapped above 100%)
    const Layout& L = layout_;
    const float s = L.px(64);
    const V2 c = stickBase(&aim_);  // (on the left when left-handed)
    const float r = maxv(L.px(150), L.px(stickRadiusDp_ * float(save_.stickPct) / 100.0f) + s * 0.5f + L.px(12));
    const float a = (100.0f + 32.0f * float(i)) * kPi / 180.0f;
    Rect out{c.x + std::cos(a) * r - s * 0.5f, c.y - std::sin(a) * r - s * 0.5f, s, s};
    if (save_.leftHanded) out.x = 2 * c.x - out.x - s;  // the left-handed layout mirrors it round its stick
    return out;
}

// Fixed sticks (the owner, 2026-11-27; they were born where a finger landed): the aim stick at the centre of the
// buttons' arc (buttonRect), the move stick mirrored on the other side; both swap sides when left-handed.
V2 Game::stickBase(const Stick* s) const {
    const Layout& L = layout_;
    const float r = L.px(stickRadiusDp_ * float(save_.stickPct) / 100.0f);
    const float off = maxv(L.px(70), r + L.px(14));
    const bool right = (s == &aim_) != save_.leftHanded;
    return {right ? float(L.w) - L.safe.right - off : L.safe.left + off, L.bottom() - off};
}

void Game::drawSticks() {
    const float radius = layout_.px(stickRadiusDp_ * float(save_.stickPct) / 100.0f);
    const Stick* sticks[2] = {&move_, &aim_};
    for (int i = 0; i < 2; ++i) {
        const Stick& s = *sticks[i];
        if (!s.on && platform::hasKeyboard()) continue;  // a computer: drawn only while a finger holds one
        const V3 col = i == 0 ? V3{0.8f, 0.8f, 0.85f} : seat_[localSeat_];
        const V2 b = stickBase(&s);
        V2 k = s.on ? s.knob : b;
        const V2 d = k - b;
        const float len = std::sqrt(d.x * d.x + d.y * d.y);
        if (len > radius) k = b + d * (radius / len);
        const float lit = s.on ? 1.0f : 0.55f;
        arc(hudLines_, b, radius, 0, 2 * kPi, layout_.px(1.5f), col * (0.7f * lit));
        hudLines_.disc(k, radius * 0.42f, col * (0.75f * lit));
    }
}

void Game::drawHud() {
    const Layout& L = layout_;
    const Player& me = g_world.player(localSeat_);
    const VectorFont& font = renderer_.font();
    TextStyle st;
    // ---- top left: the squad's plates, yours first and larger, the others stacked under it (in a row, the third and
    // fourth ran under the Sweep ring and the boss bar: the owner's UI pass, 2026-11-27)
    const float px = L.safe.left + L.px(12);
    float py = L.top() + L.px(8);
    for (int k = 0; k < players_; ++k) {
        const int s = k == 0 ? localSeat_ : (k <= localSeat_ ? k - 1 : k);
        const Player& p = g_world.player(s);
        const bool mine = s == localSeat_;
        const float w = L.px(mine ? 190 : 140), h = L.px(mine ? 48 : 38), y = py;
        const V3 sc = seat_[s];
        const u32 seatHex = (u32(clampv(std::pow(sc.x, 1 / 2.2f), 0.0f, 1.0f) * 255) << 16) |
                            (u32(clampv(std::pow(sc.y, 1 / 2.2f), 0.0f, 1.0f) * 255) << 8) | u32(clampv(std::pow(sc.z, 1 / 2.2f), 0.0f, 1.0f) * 255);
        uiBatch_.rect(px + w * 0.5f, y + h * 0.5f, w, h, L.px(8), rgba(kInk, 200), rgba(seatHex, 255), L.px(2));
        const float chip = h - L.px(10);
        uiBatch_.rect(px + L.px(5) + chip * 0.5f, y + h * 0.5f, chip, chip, L.px(5), rgba(seatHex, 255));
        char pn[4];
        std::snprintf(pn, sizeof pn, "P%d", s + 1);
        uiBatch_.text(pn, px + L.px(5) + chip * 0.5f, y + h * 0.5f, L.px(mine ? 17 : 13), rgba(kInk), rgba(kInk, 0), 0, Align::Center);
        const char* name = textf("heroes.%d.name", p.hero);
        char upper[24] = {};
        for (int c = 0; name && name[c] && c < 23; ++c) upper[c] = char(name[c] >= 'a' && name[c] <= 'z' ? name[c] - 32 : name[c]);
        st.cap = L.px(mine ? 13 : 10);
        st.top = st.bottom = hexLinear(kWhite);
        const float tx = px + L.px(10) + chip;
        font.draw(hudLines_, tx, y + L.px(mine ? 19 : 15), st, upper);
        // health over shield
        const float bw = w - (tx - px) - L.px(8), bh = L.px(mine ? 7 : 5);
        const float hy = y + h - L.px(mine ? 18 : 14);
        const float hf = clampv(float(p.health) / float(maxv(1, p.maxHealth)), 0.0f, 1.0f);
        const float sf = clampv(float(p.shield) / float(maxv(1, p.maxShield)), 0.0f, 1.0f);
        uiBatch_.rect(tx + bw * 0.5f, hy, bw, bh, bh * 0.5f, rgba(0x2A2D36, 255));
        // the health a hit took stays white, then drains (view.cpp pops_.shown); a heal rings the bar green; the shield's bar
        // flashes blue when it breaks, white when it is full again
        const float shown = clampv(maxv(hf, pops_.shown[s]), 0.0f, 1.0f);
        if (shown > hf + 0.003f) uiBatch_.rect(tx + bw * shown * 0.5f, hy, bw * shown, bh, bh * 0.5f, rgba(kWhite, 230));
        const u32 hc = p.state == PState::Down ? kDangerHex : (hf < 0.3f ? kDangerHex : 0x5BE36A);
        if (hf > 0) uiBatch_.rect(tx + bw * hf * 0.5f, hy, bw * hf, bh, bh * 0.5f, rgba(hc, 255));
        if (pops_.heal[s] > 0)
            uiBatch_.rect(tx + bw * 0.5f, hy, bw + L.px(5), bh + L.px(5), bh * 0.5f + L.px(2.5f), rgba(0x5BE36A, 0),
                          rgba(0x5BE36A, u8(255 * minv(1.0f, pops_.heal[s]))), L.px(1.5f));
        const float sy = hy + bh + L.px(3);
        const bool broke = pops_.shield[s] > 0;
        uiBatch_.rect(tx + bw * 0.5f, sy, bw, bh * 0.7f, bh * 0.35f, rgba(broke ? 0x78D2FF : 0x2A2D36, u8(broke ? 90.0f + 165.0f * pops_.shield[s] : 255.0f)));
        if (sf > 0) uiBatch_.rect(tx + bw * sf * 0.5f, sy, bw * sf, bh * 0.7f, bh * 0.35f, rgba(0x78D2FF, 255));
        if (pops_.shieldBack[s] > 0) uiBatch_.rect(tx + bw * 0.5f, sy, bw, bh * 0.7f, bh * 0.35f, rgba(kWhite, u8(200 * minv(1.0f, pops_.shieldBack[s]))));
        ui_.note({px, y, w, h}, mine ? "#plate" : "#plate2");
        py += h + L.px(6);
        // your own: the squad's power-ups on you and the time they have left, under the plate (DOUBLE TIME orange, the Bubble blue)
        if (mine) {
            for (int k = 0; k < 2; ++k) {
                if (p.powerTicks[k] <= 0) continue;
                i32 full = 1;
                for (int u = 0; u < g_content.powerupCount; ++u) {
                    const PowerupDef& d = g_content.powerups[u];
                    if ((k == 0 && d.fireRateQ8 != 256) || (k == 1 && d.absorb > 0)) full = maxv(full, d.ticks);
                }
                const float f = clampv(float(p.powerTicks[k]) / float(full), 0.0f, 1.0f), pw = w - L.px(8);
                uiBatch_.rect(px + L.px(4) + pw * 0.5f, py - L.px(2), pw, L.px(4), L.px(2), rgba(kInk, 200));
                uiBatch_.rect(px + L.px(4) + pw * f * 0.5f, py - L.px(2), pw * f, L.px(4), L.px(2), rgba(k == 0 ? 0xFF8A1F : 0x78D2FF, 255));
                py += L.px(7);
            }
        }
    }
    // ---- top centre: the Sweep ring round the wave count; the boss bar under it
    const V2 rc{float(L.w) * 0.5f, L.top() + L.px(44)};
    const float rr = L.px(30);
    for (int q = 0; q < 4; ++q) {
        // up, right, down, left: arcs centred on 90, 0, 270, 180 degrees, cut by the diagonals
        const float mid = q == 0 ? kPi * 0.5f : (q == 1 ? 0.0f : (q == 2 ? kPi * 1.5f : kPi));
        const float a0 = mid - kPi * 0.25f + 0.08f, a1 = mid + kPi * 0.25f - 0.08f;
        arc(hudLines_, rc, rr, a0, a1, L.px(2.5f), V3{0.12f, 0.12f, 0.14f});
        const i32 t = g_world.quadrantTicks(q);
        if (t > 0) {
            const int seat = g_world.quadrantSeat(q);
            const float f = float(t) / float(maxv(1, g_content.t.sweepWindow));
            const float lit = pops_.lit[q];  // (just lit: thicker and brighter a moment)
            arc(hudLines_, rc, rr, a0, a0 + (a1 - a0) * f, L.px(4 + 3 * lit), (seat >= 0 ? seat_[seat] : V3{1, 1, 1}) * (2.0f + 2.5f * lit));
        }
    }
    char line[64];
    std::snprintf(line, sizeof line, "%d/%d", g_world.wave() + 1, g_world.waveCount());
    if (g_world.contract().type == Mission::Blackout) {  // BLACKOUT: the lamps lit of the arena's lamps
        int lit = 0;
        for (int l = 0; l < g_world.arena().lampCount; ++l) lit += g_world.lampLit(l);
        std::snprintf(line, sizeof line, "%d/%d", lit, g_world.arena().lampCount);
    }
    st.cap = L.px(14);
    st.top = st.bottom = hexLinear(kWhite);
    font.draw(hudLines_, rc.x, rc.y + st.cap * 0.5f, st, line, TextAlign::Center);
    ui_.note({rc.x - rr - L.px(6), rc.y - rr - L.px(6), 2 * rr + L.px(12), 2 * rr + L.px(12)}, "#sweep");
    const i32 boss = g_world.bossHealthShare();
    if (boss >= 0) {
        const float bw = L.px(300), bh = L.px(10), by = rc.y + rr + L.px(18);
        uiBatch_.rect(rc.x, by, bw + L.px(4), bh + L.px(4), L.px(4), rgba(kInk, 200));
        const float f = float(boss) / 256.0f;
        uiBatch_.rect(rc.x - bw * 0.5f + bw * f * 0.5f, by, bw * f, bh, L.px(3), rgba(0xFF2E8A, 255));
        const char* bn = textf("enemies.%d.name", g_world.bossKind());
        if (bn) {
            char up[32] = {};
            for (int c = 0; bn[c] && c < 31; ++c) up[c] = char(bn[c] >= 'a' && bn[c] <= 'z' ? bn[c] - 32 : bn[c]);
            st.cap = L.px(11);
            font.draw(hudLines_, rc.x, by + bh + L.px(16), st, up, TextAlign::Center);
        }
    }
    // ---- the mission's progress (GAME_DESIGN 7) under the ring, or under the boss bar: HOLD's upload, LAST CALL's clock and
    // pod, HUNT's marks, PAYDAY's clock
    {
        char obj[40] = {};
        const ContractDef& kc = g_world.contract();
        const i32 q = g_world.objectiveQ8();
        const int left = maxv(0, int((i64(256 - q) * kc.objectiveTicks / 256 + kTicksPerSecond - 1) / kTicksPerSecond));
        i32 sx, sy;
        switch (kc.type) {
            case Mission::Hold: std::snprintf(obj, sizeof obj, "UPLOAD %d%%", int(q * 100 / 256)); break;
            case Mission::LastCall:
                if (g_world.podDown()) std::snprintf(obj, sizeof obj, "GET TO THE POD");
                else if (g_world.podSite(sx, sy)) std::snprintf(obj, sizeof obj, "THE POD IS COMING");
                else std::snprintf(obj, sizeof obj, "POD IN %d:%02d", left / 60, left % 60);
                break;
            case Mission::Hunt: std::snprintf(obj, sizeof obj, "MARKS LEFT %d", g_world.marksLeft()); break;
            case Mission::Nest: std::snprintf(obj, sizeof obj, "NESTS LEFT %d", g_world.marksLeft()); break;
            case Mission::Rush: {
                i32 gx, gy, need;
                int gi;
                int kills = 0;
                for (int s = 0; s < g_world.players(); ++s) kills += g_world.player(s).kills;
                if (g_world.rushGate(gx, gy, gi, need)) {
                    if (kills < need) std::snprintf(obj, sizeof obj, "GATE %d/%d: %d KILLS", gi + 1, kc.gateCount, int(need - kills));
                    else std::snprintf(obj, sizeof obj, "GATE %d/%d IS OPEN", gi + 1, kc.gateCount);
                } else {
                    std::snprintf(obj, sizeof obj, g_world.podDown() ? "GET TO THE POD" : "THE POD IS COMING");
                }
                break;
            }
            case Mission::Haul: std::snprintf(obj, sizeof obj, "HAULER %d%%", int(q * 100 / 256)); break;
            case Mission::Salvage: std::snprintf(obj, sizeof obj, "SALVAGE %d/%d", int((q * kc.quota + 128) / 256), kc.quota); break;
            case Mission::Payday: std::snprintf(obj, sizeof obj, "PAYDAY %d:%02d", left / 60, left % 60); break;
            default: break;
        }
        if (obj[0]) {
            const float oy = boss >= 0 ? rc.y + rr + L.px(18) + L.px(10) + L.px(36) : rc.y + rr + L.px(22);
            st.cap = L.px(12);
            st.top = st.bottom = hexLinear(0xFFD21E);
            font.draw(hudLines_, rc.x, oy, st, obj, TextAlign::Center);
            st.top = st.bottom = hexLinear(kWhite);
        }
    }
    // ---- top right: scrap, the pay multiplier and its 15 s bar; pause
    const float rx = float(L.w) - L.safe.right - L.px(70);
    char scrap[24];
    formatThousands(me.scrap, scrap, sizeof scrap);
    st.cap = L.px(20) * (1.0f + 0.2f * pops_.scrap);  // (scrap in: it pops)
    st.top = st.bottom = hexLinear(kGoldHex) * (1.0f + 0.8f * pops_.scrap);
    font.draw(hudLines_, rx, L.top() + L.px(30), st, scrap, TextAlign::Right);
    const int step = g_world.multiplierStep();
    std::snprintf(line, sizeof line, "X%d", g_content.t.multSteps[step]);
    st.cap = L.px(16) * (1.0f + 0.35f * pops_.mult);
    st.top = st.bottom = lerp(hexLinear(step > 0 ? kAccent : kMuted) * (1.0f + pops_.mult), hexLinear(kDangerHex), minv(1.0f, pops_.multDrop));
    font.draw(hudLines_, rx, L.top() + L.px(58), st, line, TextAlign::Right);
    if (step > 0) {  // its bar (ART_DIRECTION 8.5): the time to the next step down without a Sweep
        const float decay = maxv(0.1f, float(g_content.t.multDecay) / float(kTicksPerSecond));
        const float f = clampv(1.0f - pops_.multSince / decay, 0.0f, 1.0f), mw = L.px(56), my = L.top() + L.px(66);
        uiBatch_.rect(rx - mw * 0.5f, my, mw, L.px(4), L.px(2), rgba(0x2A2D36, 255));
        if (f > 0) uiBatch_.rect(rx - mw + mw * f * 0.5f, my, mw * f, L.px(4), L.px(2), rgba(f < 0.25f ? kDangerHex : kAccent, 255));
    }
    ui_.note({rx - L.px(130), L.top() + L.px(8), L.px(130), L.px(56)}, "#pay");
    if (ui_.button("II", hudPauseRect(L), Ui::kRound)) toScreen(Screen::Pause);
    // ---- bottom centre: the weapon, its level, heat or ammunition
    const WeaponState& ws = me.slots[me.active];
    if (ws.def >= 0) {
        const float bw = L.px(250), bh = L.px(46), bx = float(L.w) * 0.5f, by = L.bottom() - L.px(10) - bh * 0.5f;
        const float sw = pops_.swap;  // (the other gun out: the panel pops, its outline white a moment)
        uiBatch_.rect(bx, by, bw * (1.0f + 0.05f * sw), bh * (1.0f + 0.05f * sw), L.px(8), rgba(kInk, 190), rgba(sw > 0.3f ? kWhite : kAccent, 255),
                      L.px(1.5f + 1.5f * sw));
        const char* wn = textf("weapons.%d.name", ws.def);
        char up[32] = {};
        for (int c = 0; wn && wn[c] && c < 31; ++c) up[c] = char(wn[c] >= 'a' && wn[c] <= 'z' ? wn[c] - 32 : wn[c]);
        const WeaponDef& wd = g_content.weapons[ws.def];
        // the name shrinks to the room the ammunition or the heat bar leaves it
        std::snprintf(line, sizeof line, "%d", ws.ammo);
        const float right = wd.heavy ? VectorFont::width(line, L.px(20)) : (wd.heatPerTick > 0 ? L.px(70) : 0.0f);
        const float room = bw - L.px(24) - (right > 0 ? right + L.px(10) : 0.0f);
        st.cap = minv(L.px(13), room / maxv(1.0f, VectorFont::width(up, 1.0f)));
        st.top = st.bottom = hexLinear(kAccent);
        font.draw(hudLines_, bx - bw * 0.5f + L.px(12), by + L.px(2), st, up);
        if (wd.heavy) {  // its rounds: orange a moment when ammunition comes in; red at a fifth left
            const bool low = ws.ammo * 5 <= maxv(1, wd.ammo);
            st.cap = L.px(20);
            st.top = st.bottom = low ? hexLinear(kDangerHex) : lerp(hexLinear(kWhite), hexLinear(0xFF8A1F), minv(1.0f, pops_.ammo * 1.5f));
            font.draw(hudLines_, bx + bw * 0.5f - L.px(12), by + st.cap * 0.5f, st, line, TextAlign::Right);
        } else if (wd.heatPerTick > 0) {
            const float f = float(ws.heat) / 65536.0f, hw = L.px(70);
            uiBatch_.rect(bx + bw * 0.5f - L.px(12) - hw * 0.5f, by, hw, L.px(8), L.px(4), rgba(0x2A2D36, 255));
            uiBatch_.rect(bx + bw * 0.5f - L.px(12) - hw + hw * f * 0.5f, by, hw * f, L.px(8), L.px(4),
                          rgba(me.vent > 0 ? kDangerHex : (f > 0.75f ? 0xFF8A1F : kWhite), 255));
        }
        ui_.note({bx - bw * 0.5f, by - bh * 0.5f, bw, bh}, "#weapon");
        if (pops_.empty > 0) {  // the heavy ran dry and went back by itself
            st.cap = L.px(13);
            st.top = st.bottom = hexLinear(kDangerHex) * minv(1.0f, pops_.empty * 2.5f);
            font.draw(hudLines_, bx, by - bh * 0.5f - L.px(9), st, "HEAVY EMPTY", TextAlign::Center);
        }
    }
    // ---- bottom right: DASH, GADGET, SWAP, OVERTIME (pressed on touch-down, the bits the simulation reads)
    buttonsHeld_ = 0;
    for (int i = 0; i < 4; ++i) {
        const Rect r = buttonRect(i);
        bool ready = true;
        float fill = 1;
        if (i == 0) ready = me.dashCharges > 0;
        if (i == 1) {
            const i32 cd = g_content.gadgets[me.gadget].cooldownTicks;
            fill = 1.0f - float(me.gadgetCd) / float(maxv(1, cd));
            ready = me.gadgetCd == 0;
        }
        if (i == 2) ready = me.slots[1].def >= 0 && me.slots[1].ammo > 0;
        if (i == 3) {
            fill = float(me.overtime) / float(maxv(1, g_content.t.otMax));
            ready = fill >= 1.0f;
        }
        ui_.opacity = ready ? 1.0f : 0.55f;
        ui_.button(kButtons[i], r, Ui::kRound, i == 3 ? 0.62f : 0.72f);
        ui_.opacity = 1;
        if (ui_.held(kButtons[i])) buttonsHeld_ |= kButtonBits[i];
        const V2 c{r.cx(), r.cy()};
        const float rad = r.w * 0.5f + L.px(4);
        if (i == 0)  // (a charge back: its pip swells a moment)
            for (int k = 0; k < g_content.t.dashCharges; ++k)
                hudLines_.disc({c.x - L.px(8) + L.px(16) * float(k), r.y + r.h + L.px(7)}, L.px(3.5f) * (1.0f + 0.8f * (k < 4 ? pops_.dash[k] : 0.0f)),
                               k < me.dashCharges ? seat_[localSeat_] * (2.0f + 2.0f * (k < 4 ? pops_.dash[k] : 0.0f)) : V3{0.15f, 0.15f, 0.15f});
        if (i == 1 && fill < 1) arc(hudLines_, c, rad, kPi * 0.5f, kPi * 0.5f - fill * 2 * kPi, L.px(2.5f), seat_[localSeat_] * 1.5f);
        if (i == 1 && pops_.gadget > 0)  // the gadget ready again: a ring goes out from its button
            arc(hudLines_, c, rad + L.px(14) * (1.0f - pops_.gadget), 0, 2 * kPi, L.px(2.5f), seat_[localSeat_] * (2.5f * pops_.gadget));
        if (i == 3) {
            const float pulse = ready ? 0.6f + 0.4f * std::sin(time_ * 8) : 1.0f;
            arc(hudLines_, c, rad, kPi * 0.5f, kPi * 0.5f - minv(fill, 1.0f) * 2 * kPi, L.px(3), hexLinear(kAccent) * (1.5f * pulse));
        }
    }
    drawSticks();
    // ---- in the world: damage numbers (your own), the wave's banner, the first contract's hints
    for (int i = 0; i < numberCount_; ++i) {
        const Number& n = numbers_[i];
        V2 sp;
        if (!worldToScreen(n.pos, sp)) continue;
        char b[16];
        std::snprintf(b, sizeof b, "%d", n.value);
        st.cap = L.px(n.crit ? 18 : 12) * (1.0f + 0.3f * maxv(0.0f, 0.15f - n.age) / 0.15f);
        st.top = st.bottom = (n.crit ? hexLinear(kAccent) : hexLinear(kWhite)) * (1.0f - maxv(0.0f, n.age - 0.5f) / 0.3f);
        font.draw(hudLines_, sp.x, sp.y, st, b, TextAlign::Center);
    }
    if (waveBanner_ > 0) {
        std::snprintf(line, sizeof line, "WAVE %d", bannerWave_ + 1);
        st.cap = L.px(34);
        const float a = minv(1.0f, waveBanner_ * 2.0f);
        st.top = st.bottom = hexLinear(kAccent) * a;
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.32f, st, line, TextAlign::Center);
    }
    if (noteTime_ > 0 && note_[0]) {  // WAVE CLEAR, GATE OPEN, a boss's name (under the wave's banner when both show)
        st.cap = L.px(26);
        st.top = st.bottom = hexLinear(noteHex_) * minv(1.0f, noteTime_ * 2.0f);
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * (waveBanner_ > 0 ? 0.41f : 0.32f), st, note_, TextAlign::Center);
    }
    drawFeedback();
    if (g_world.contract().guideLines && g_world.phase() != Phase::Done) {
        const int hint = clampv(int(g_world.contractTicks() / (60 * 8)), 0, 2);
        const char* h = textf("contracts.%d.firstTime.hints.%d", contract_, hint);
        // under the Sweep ring and any boss bar (it ran over the ring)
        const Mission mt = g_world.contract().type;  // (under the mission's line, when it has one)
        const bool objLine = mt == Mission::Hold || mt == Mission::LastCall || mt == Mission::Hunt || mt == Mission::Payday || mt == Mission::Nest ||
                             mt == Mission::Haul || mt == Mission::Salvage || mt == Mission::Rush;
        const float hy = L.top() + L.px(44) + L.px(30) + L.px(g_world.bossHealthShare() >= 0 ? 66 : 26) + (objLine ? L.px(22) : 0.0f);
        if (h && g_world.contractTicks() < 60 * 24) ui_.text(h, float(L.w) * 0.5f, hy, 16, kWhite);
    }
    if (g_world.phase() == Phase::Drop) {
        st.cap = L.px(26);
        st.top = st.bottom = hexLinear(kAccent);
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.3f, st, g_world.contract().id, TextAlign::Center);
    }
    // an Inker's ink: its share of the screen from the side it came, fading in its last half second (PLACEHOLDER look)
    if (inkTime_ > 0) {
        const float w = float(L.w) * inkShare_;
        uiBatch_.rect(inkLeft_ ? w * 0.5f : float(L.w) - w * 0.5f, float(L.h) * 0.5f, w, float(L.h), 0,
                      rgba(kInk, u8(235.0f * minv(1.0f, inkTime_ * 2.0f))));
    }
    // a hit: the screen's edge in red; the Sweep: a white flash at most 10% a frame with reduce-flashing
    if (hurtEdge_ > 0) {
        const u8 a = u8(110 * hurtEdge_);
        const float e = L.px(24);
        uiBatch_.rect(float(L.w) * 0.5f, e * 0.5f, float(L.w), e, 0, rgba(kDangerHex, a));
        uiBatch_.rect(float(L.w) * 0.5f, float(L.h) - e * 0.5f, float(L.w), e, 0, rgba(kDangerHex, a));
        uiBatch_.rect(e * 0.5f, float(L.h) * 0.5f, e, float(L.h), 0, rgba(kDangerHex, a));
        uiBatch_.rect(float(L.w) - e * 0.5f, float(L.h) * 0.5f, e, float(L.h), 0, rgba(kDangerHex, a));
    }
    if (sweepFlash_ > 0) uiBatch_.rect(float(L.w) * 0.5f, float(L.h) * 0.5f, float(L.w), float(L.h), 0,
                                       rgba(kWhite, u8(255 * sweepFlash_ * (args_.reduceFlashing ? 0.0f : 0.04f))));  // (the flash audit: view.cpp kSweepRing)
    if (me.state == PState::Down) {
        st.cap = L.px(22);
        st.top = st.bottom = hexLinear(kDangerHex);
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.62f, st, me.claimTimer > 0 ? "CLAIM" : "DOWN", TextAlign::Center);
    }
    // low health (a quarter left): the screen's edge beats red with the heartbeat (view.cpp viewChanges; steady with REDUCE
    // FLASHING)
    if (me.state == PState::Standing && me.health * 4 < me.maxHealth && hurtEdge_ <= 0) {
        const float k = args_.reduceFlashing ? 0.6f : 0.35f + 0.65f * std::exp(-maxv(0.0f, time_ - heartAt_) * 5.0f);
        const u8 a = u8(55.0f * k);
        const float e = L.px(14);
        uiBatch_.rect(float(L.w) * 0.5f, e * 0.5f, float(L.w), e, 0, rgba(kDangerHex, a));
        uiBatch_.rect(float(L.w) * 0.5f, float(L.h) - e * 0.5f, float(L.w), e, 0, rgba(kDangerHex, a));
        uiBatch_.rect(e * 0.5f, float(L.h) * 0.5f, e, float(L.h), 0, rgba(kDangerHex, a));
        uiBatch_.rect(float(L.w) - e * 0.5f, float(L.h) * 0.5f, e, float(L.h), 0, rgba(kDangerHex, a));
    }
    if (debugReadout_) {
        static const char* tiers[3] = {"LOW", "MEDIUM", "HIGH"};
        std::snprintf(line, sizeof line, "%s %.1f MS %d DRAWS %s %d ALIVE %d FX", SQ_VERSION, double(frameMs_), renderer_.lastDrawCalls(),
                      tiers[tier_], g_world.aliveCount(), fx_.alive());
        st.cap = L.px(9);
        st.top = st.bottom = hexLinear(kPaper);
        font.draw(hudLines_, L.safe.left + L.px(12), L.top() + L.px(78), st, line);
    }
}

// In the world over the fight (ART_DIRECTION 8.5): a pickup's word over whoever took it; the elites' bars; arrows at the
// screen's edge to the squad's heroes out of sight (a downed one red and beating) and to the mission's place
void Game::drawFeedback() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    TextStyle st;
    for (int i = 0; i < labelCount_; ++i) {
        const Label& l = labels_[i];
        V2 sp;
        if (!worldToScreen(l.pos, sp)) continue;
        const float k = 1.0f - maxv(0.0f, l.age - 0.65f) / 0.35f;
        st.cap = L.px(l.kind == 1 ? 11 : 13) * (1.0f + 0.3f * maxv(0.0f, 0.12f - l.age) / 0.12f);
        st.top = st.bottom = l.color * k;
        font.draw(hudLines_, sp.x, sp.y, st, l.text, TextAlign::Center);
    }
    for (int i = 0; i < kMaxEnemies; ++i) {
        const Enemy& e = g_world.enemy(i);
        if (e.state == EState::Dead || e.state == EState::Arriving || !e.elite || e.mark != 0 || e.hidden || e.maxHealth <= 0 ||
            g_content.enemies[e.kind].healthBar)
            continue;
        const float h = clampv(float(e.radius) / kOne * 1.7f, 0.7f, 5.0f);
        const V3 a = simPos(e.px, e.py, h + 0.9f), b = simPos(e.x, e.y, h + 0.9f);
        V2 sp;
        if (!worldToScreen(a + (b - a) * alpha_, sp)) continue;
        const float w = L.px(46), bh = L.px(5), f = clampv(float(e.health) / float(e.maxHealth), 0.0f, 1.0f);
        uiBatch_.rect(sp.x, sp.y, w + L.px(4), bh + L.px(4), L.px(3), rgba(kInk, 200));
        if (f > 0) uiBatch_.rect(sp.x - w * 0.5f + w * f * 0.5f, sp.y, w * f, bh, L.px(2), rgba(kGoldHex, 255));
    }
    if (g_world.phase() == Phase::Done || g_world.phase() == Phase::Failed) return;
    // (inside the HUD's rows: under the plates and the pay, over the weapon's panel)
    const float x0 = L.safe.left + L.px(30), x1 = float(L.w) - L.safe.right - L.px(30), y0 = L.top() + L.px(96), y1 = L.bottom() - L.px(80);
    auto arrow = [&](V3 world, V3 col) {
        V2 sp;
        const bool front = worldToScreen(world, sp);
        if (front && sp.x >= x0 && sp.x <= x1 && sp.y >= y0 && sp.y <= y1) return;  // in sight
        const V2 c{float(L.w) * 0.5f, float(L.h) * 0.5f};
        V2 d = front ? sp - c : c - sp;
        const float len = std::sqrt(d.x * d.x + d.y * d.y);
        if (len < 1) return;
        d = d * (1.0f / len);
        const float tx = d.x > 1e-4f ? (x1 - c.x) / d.x : d.x < -1e-4f ? (x0 - c.x) / d.x : 1e9f;
        const float ty = d.y > 1e-4f ? (y1 - c.y) / d.y : d.y < -1e-4f ? (y0 - c.y) / d.y : 1e9f;
        const V2 tip = c + d * minv(tx, ty), side{-d.y, d.x}, back = tip - d * L.px(14);
        hudLines_.line(tip, back + side * L.px(10), L.px(2.5f), col);
        hudLines_.line(tip, back - side * L.px(10), L.px(2.5f), col);
    };
    for (int s = 0; s < players_; ++s) {
        const Player& p = g_world.player(s);
        if (s == localSeat_ || (p.state != PState::Standing && p.state != PState::Down)) continue;
        const bool down = p.state == PState::Down;
        arrow(simPos(p.x, p.y, 1.0f), down ? hexLinear(kDangerHex) * (1.2f + std::sin(time_ * 8.0f)) : seat_[s] * 1.8f);
    }
    // the mission's place: HOLD's beacon (HAUL's hauler), the pod coming or down, RUSH's gate, SALVAGE's pod (with a crate in
    // your arms) or the nearest crate, the nearest mark or nest, BLACKOUT's nearest unlit lamp
    const V3 gold = hexLinear(kAccent) * 1.6f;
    const Player& me = g_world.player(localSeat_);
    i32 x, y, need;
    int gi;
    if (g_world.hasBeacon()) arrow(simPos(g_world.beaconX(), g_world.beaconY(), 1.0f), gold);
    if (g_world.podSite(x, y)) arrow(simPos(x, y, 1.0f), gold);
    else if (g_world.rushGate(x, y, gi, need)) arrow(simPos(x, y, 1.0f), gold);
    const ContractDef& kc = g_world.contract();
    i64 best = -1;
    V3 near{};
    auto consider = [&](i32 tx, i32 ty) {
        const i64 d2 = dist2(tx, ty, me.x, me.y);
        if (best < 0 || d2 < best) best = d2, near = simPos(tx, ty, 1.0f);
    };
    if (kc.type == Mission::Salvage) {
        if (me.carrying) consider(g_world.arena().podX, g_world.arena().podY);
        else
            for (int i = 0; i < kMaxPickups; ++i)
                if (g_world.pickup(i).kind == PickKind::Salvage) consider(g_world.pickup(i).x, g_world.pickup(i).y);
    }
    if (kc.type == Mission::Hunt || kc.type == Mission::Nest)
        for (int i = 0; i < kMaxEnemies; ++i)
            if (g_world.enemy(i).state != EState::Dead && g_world.enemy(i).mark == 1) consider(g_world.enemy(i).x, g_world.enemy(i).y);
    if (kc.type == Mission::Blackout)
        for (int l = 0; l < g_world.arena().lampCount; ++l)
            if (!g_world.lampLit(l)) consider(g_world.arena().lampX[l], g_world.arena().lampY[l]);
    if (best >= 0) arrow(near, gold);
}

}  // namespace sq
