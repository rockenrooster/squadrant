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
    const Layout& L = layout_;
    const float s = L.px(64);
    const V2 c{float(L.w) - L.safe.right - L.px(70), L.bottom() - L.px(70)};
    const float r = L.px(150);
    const float a = (100.0f + 32.0f * float(i)) * kPi / 180.0f;
    return {c.x + std::cos(a) * r - s * 0.5f, c.y - std::sin(a) * r - s * 0.5f, s, s};
}

void Game::drawSticks() {
    const float radius = layout_.px(stickRadiusDp_);
    const Stick* sticks[2] = {&move_, &aim_};
    for (int i = 0; i < 2; ++i) {
        const Stick& s = *sticks[i];
        if (!s.on) continue;
        const V3 col = i == 0 ? V3{0.8f, 0.8f, 0.85f} : hexLinear(0xFFFFFF) * 0.0f + seat_[localSeat_];
        arc(hudLines_, s.base, radius, 0, 2 * kPi, layout_.px(1.5f), col * 0.7f);
        hudLines_.disc(s.knob, radius * 0.42f, col * 0.75f);
    }
}

void Game::drawHud() {
    const Layout& L = layout_;
    const Player& me = g_world.player(localSeat_);
    const VectorFont& font = renderer_.font();
    TextStyle st;
    // ---- top left: the squad's plates, yours first and larger
    float px = L.safe.left + L.px(12);
    for (int k = 0; k < players_; ++k) {
        const int s = k == 0 ? localSeat_ : (k <= localSeat_ ? k - 1 : k);
        const Player& p = g_world.player(s);
        const bool mine = s == localSeat_;
        const float w = L.px(mine ? 190 : 140), h = L.px(mine ? 48 : 38), y = L.top() + L.px(8);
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
        const u32 hc = p.state == PState::Down ? kDangerHex : (hf < 0.3f ? kDangerHex : 0x5BE36A);
        if (hf > 0) uiBatch_.rect(tx + bw * hf * 0.5f, hy, bw * hf, bh, bh * 0.5f, rgba(hc, 255));
        uiBatch_.rect(tx + bw * 0.5f, hy + bh + L.px(3), bw, bh * 0.7f, bh * 0.35f, rgba(0x2A2D36, 255));
        if (sf > 0) uiBatch_.rect(tx + bw * sf * 0.5f, hy + bh + L.px(3), bw * sf, bh * 0.7f, bh * 0.35f, rgba(0x78D2FF, 255));
        ui_.note({px, y, w, h}, mine ? "#plate" : "#plate2");
        px += w + L.px(8);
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
            arc(hudLines_, rc, rr, a0, a0 + (a1 - a0) * f, L.px(4), (seat >= 0 ? seat_[seat] : V3{1, 1, 1}) * 2.0f);
        }
    }
    char line[64];
    std::snprintf(line, sizeof line, "%d/%d", g_world.wave() + 1, g_world.waveCount());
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
    // ---- top right: scrap, the pay multiplier and its 15 s bar; pause
    const float rx = float(L.w) - L.safe.right - L.px(70);
    char scrap[24];
    formatThousands(me.scrap, scrap, sizeof scrap);
    st.cap = L.px(20);
    st.top = st.bottom = hexLinear(kGoldHex);
    font.draw(hudLines_, rx, L.top() + L.px(30), st, scrap, TextAlign::Right);
    const int step = g_world.multiplierStep();
    std::snprintf(line, sizeof line, "X%d", g_content.t.multSteps[step]);
    st.cap = L.px(16);
    st.top = st.bottom = hexLinear(step > 0 ? kAccent : kMuted);
    font.draw(hudLines_, rx, L.top() + L.px(58), st, line, TextAlign::Right);
    ui_.note({rx - L.px(130), L.top() + L.px(8), L.px(130), L.px(56)}, "#pay");
    if (ui_.button("II", hudPauseRect(L), Ui::kRound)) toScreen(Screen::Title);
    // ---- bottom centre: the weapon, its level, heat or ammunition
    const WeaponState& ws = me.slots[me.active];
    if (ws.def >= 0) {
        const float bw = L.px(250), bh = L.px(46), bx = float(L.w) * 0.5f, by = L.bottom() - L.px(10) - bh * 0.5f;
        uiBatch_.rect(bx, by, bw, bh, L.px(8), rgba(kInk, 190), rgba(kAccent, 255), L.px(1.5f));
        const char* wn = textf("weapons.%d.name", ws.def);
        char up[32] = {};
        for (int c = 0; wn && wn[c] && c < 31; ++c) up[c] = char(wn[c] >= 'a' && wn[c] <= 'z' ? wn[c] - 32 : wn[c]);
        st.cap = L.px(13);
        st.top = st.bottom = hexLinear(kAccent);
        font.draw(hudLines_, bx - bw * 0.5f + L.px(12), by + L.px(2), st, up);
        const WeaponDef& wd = g_content.weapons[ws.def];
        if (wd.heavy) {
            std::snprintf(line, sizeof line, "%d", ws.ammo);
            st.cap = L.px(20);
            st.top = st.bottom = hexLinear(kWhite);
            font.draw(hudLines_, bx + bw * 0.5f - L.px(12), by + st.cap * 0.5f, st, line, TextAlign::Right);
        } else if (wd.heatPerTick > 0) {
            const float f = float(ws.heat) / 65536.0f, hw = L.px(70);
            uiBatch_.rect(bx + bw * 0.5f - L.px(12) - hw * 0.5f, by, hw, L.px(8), L.px(4), rgba(0x2A2D36, 255));
            uiBatch_.rect(bx + bw * 0.5f - L.px(12) - hw + hw * f * 0.5f, by, hw * f, L.px(8), L.px(4),
                          rgba(me.vent > 0 ? kDangerHex : (f > 0.75f ? 0xFF8A1F : kWhite), 255));
        }
        ui_.note({bx - bw * 0.5f, by - bh * 0.5f, bw, bh}, "#weapon");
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
        if (i == 0)
            for (int k = 0; k < g_content.t.dashCharges; ++k)
                hudLines_.disc({c.x - L.px(8) + L.px(16) * float(k), r.y + r.h + L.px(7)}, L.px(3.5f),
                               k < me.dashCharges ? seat_[localSeat_] * 2.0f : V3{0.15f, 0.15f, 0.15f});
        if (i == 1 && fill < 1) arc(hudLines_, c, rad, kPi * 0.5f, kPi * 0.5f - fill * 2 * kPi, L.px(2.5f), seat_[localSeat_] * 1.5f);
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
    if (g_world.contract().guideLines && g_world.phase() != Phase::Done) {
        const int hint = clampv(int(g_world.contractTicks() / (60 * 8)), 0, 2);
        const char* h = textf("contracts.%d.firstTime.hints.%d", contract_, hint);
        if (h && g_world.contractTicks() < 60 * 24) ui_.text(h, float(L.w) * 0.5f, float(L.h) * 0.24f, 16, kWhite);
    }
    if (g_world.phase() == Phase::Drop) {
        st.cap = L.px(26);
        st.top = st.bottom = hexLinear(kAccent);
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.3f, st, g_world.contract().id, TextAlign::Center);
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
                                       rgba(kWhite, u8(255 * sweepFlash_ * (args_.reduceFlashing ? 0.1f : 0.25f))));
    if (me.state == PState::Down) {
        st.cap = L.px(22);
        st.top = st.bottom = hexLinear(kDangerHex);
        font.draw(hudLines_, float(L.w) * 0.5f, float(L.h) * 0.62f, st, me.claimTimer > 0 ? "CLAIM" : "DOWN", TextAlign::Center);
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

void Game::drawTitle() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    TextStyle st;
    st.cap = L.px(54);
    st.top = hexLinear(kAccent) * 1.4f;
    st.bottom = hexLinear(kAccent);
    const float cx = float(L.w) * 0.5f;
    font.draw(hudLines_, cx, L.top() + float(L.h) * 0.30f, st, "SQUADRANT", TextAlign::Center);
    // the quadrant mark (ART_DIRECTION 8.4): a ring cut in four, a quarter in each seat colour
    const V2 c{cx, L.top() + float(L.h) * 0.30f + L.px(60)};
    for (int q = 0; q < 4; ++q) {
        const float mid = kPi * 0.5f - float(q) * kPi * 0.5f;
        arc(hudLines_, c, L.px(26), mid - kPi * 0.25f + 0.1f, mid + kPi * 0.25f - 0.1f, L.px(4), seat_[q] * 1.6f);
    }
    const float bw = L.px(240), bh = L.px(64);
    const float by = float(L.h) * 0.66f;
    if (ui_.button("PLAY", {cx - bw * 0.5f, by, bw, bh}, Ui::kPrimary)) {
        mixer_.post(mixer_.eventIndex("ui_confirm"));
        startContract(0);
    }
    if (!platform::isWeb() && ui_.button("QUIT", {cx - bw * 0.5f, by + bh + L.px(16), bw, L.px(52)})) quit_ = true;
    ui_.text(SQ_VERSION, float(L.w) - L.safe.right - L.px(12), L.bottom() - L.px(14), 12, kMuted, Align::Right);
}

void Game::drawResults() {
    const Layout& L = layout_;
    const Player& me = g_world.player(localSeat_);
    const bool won = g_world.phase() == Phase::Done;
    const float cx = float(L.w) * 0.5f;
    const float pw = L.px(420), ph = L.px(300), py = float(L.h) * 0.5f;
    uiBatch_.rect(cx, py, pw, ph, L.px(10), rgba(kPaper, 245), rgba(won ? kAccent : kDangerHex, 255), L.px(3));
    uiBatch_.text(g_world.contract().id, cx, py - ph * 0.5f + L.px(40), L.px(34), rgba(won ? kInk : 0xB0141E), rgba(kInk, 0), 0, Align::Center);
    // the pay (GAME_DESIGN 9): the contract's base pay, the scrap picked up; a failed contract pays 25%
    const float basePay = tun("economy.basePay") * (1.0f + tun("economy.payPerContract") * float(g_world.contract().index));
    const long long pay = (long long)((won ? basePay : 0) + float(me.scrap)) * (won ? 1 : 1);
    const long long paid = won ? pay : (long long)(float(pay) * tun("economy.failedPayShare"));
    int stars = 0;
    bool bled = false;
    for (int s = 0; s < players_; ++s) bled |= g_world.player(s).state == PState::BledOut;
    stars += won;
    stars += won && !bled;
    stars += won && g_world.sweeps() >= g_world.contract().sweepsForStar;
    char line[64];
    const float lx = cx - pw * 0.5f + L.px(30);
    std::snprintf(line, sizeof line, "SWEEPS %d", g_world.sweeps());
    uiBatch_.text(line, lx, py - L.px(48), L.px(20), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    std::snprintf(line, sizeof line, "KILLS %d", me.kills);
    uiBatch_.text(line, lx, py - L.px(16), L.px(20), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    char money[24];
    formatThousands(paid, money, sizeof money);
    std::snprintf(line, sizeof line, "PAY %s", money);
    uiBatch_.text(line, lx, py + L.px(26), L.px(28), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    for (int k = 0; k < 3; ++k)
        uiBatch_.star(cx + pw * 0.5f - L.px(110) + L.px(36) * float(k), py - L.px(30), L.px(14), rgba(k < stars ? kGoldHex : 0xC8C2B0, 255),
                      rgba(kInk, 255), L.px(1.5f));
    const float bw = L.px(200), bh = L.px(56);
    if (ui_.button("AGAIN", {cx - bw - L.px(8), py + ph * 0.5f - bh - L.px(18), bw, bh}, Ui::kPrimary)) startContract(contract_);
    if (ui_.button("TITLE", {cx + L.px(8), py + ph * 0.5f - bh - L.px(18), bw, bh})) toScreen(Screen::Title);
}

}  // namespace sq
