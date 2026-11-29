// The screens around the fight (GAME_DESIGN 1, 9, 10; ART_DIRECTION 8; P5): the save, the economy and rank, the title,
// the contract board, the briefing, the locker, the crew, settings, pause, the pay stub and the requisition. Words come
// from the tables, GAME_DESIGN and CONTENT 11; none are the coder's.
#include <SDL3/SDL.h>

#include <cmath>
#include <ctime>
#include <cstdio>
#include <cstring>

#include "build_stamp.h"
#include "core/log.h"
#include "core/tuning.h"
#include "game/content_load.h"
#include "game/game.h"
#include "platform/platform.h"

namespace sq {

extern sim::Content g_content;
extern sim::World g_world;

namespace {
using namespace sim;

const char* kMissionWord[] = {"SWEEP", "HOLD", "HAUL", "HUNT", "NEST", "SALVAGE", "BLACKOUT", "RUSH", "LAST CALL", "BOSS", "PAYDAY"};
const char* kRankWord[3] = {"STANDARD", "HAZARD", "HELLPAY"};
const char* kRarityWord[5] = {"ISSUE", "SHOP", "CUSTOM", "PROTOTYPE", "ILLEGAL"};
const u32 kRarityHex[5] = {0xA0A6B0, 0x5BE36A, 0x4AA8FF, 0xB45CFF, 0xFFC83A};  // GAME_DESIGN 5: grey, green, blue, purple, gold
// CONTENT 11's words
const char* kClauses[] = {"Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.",
                          "Clause 9: the client is not liable for the client.", "Clause 12: ammunition is billed at cost. Our cost.",
                          "Clause 14: 'cleared' means cleared.", "Clause 19: remains found on site become site property.",
                          "Clause 21: do not read clause 22.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
                          "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."};
const char* kDeductions[] = {"Ammunition, billed to employee", "Pod fuel surcharge", "Uniform cleaning (biological)", "Noise complaint",
                             "Unscheduled demolition", "Team-building levy", "Late fee (you were on time)", "Wellness programme",
                             "Breakage: one planet, minor", "Insurance excess", "Stapler, missing", "Administrative sorrow"};
const char* kNotices[] = {"Lift with your legs. Shoot with your arms.", "A quadrant left dark is a quadrant left alive.",
                          "Four corners, four colours. Pick one and hold it.", "If it glows, it explodes or it pays. Shoot it either way.",
                          "The red shape on the floor is not a suggestion.", "Dash through them, not away from them.",
                          "Your heavy is not a retirement plan. Spend it.", "Revive first. Gloat second.",
                          "The pod does not wait. Neither does the invoice.", "Report all injuries to someone who cares."};

void upper(const char* in, char* out, int n) {
    int i = 0;
    for (; in && in[i] && i < n - 1; ++i) out[i] = char(in[i] >= 'a' && in[i] <= 'z' ? in[i] - 32 : in[i]);
    out[i] = 0;
}
void outline(UiBatch& b, const Rect& r, float w, u32 col) {
    b.rect(r.cx(), r.y + w * 0.5f, r.w, w, 0, rgba(col));
    b.rect(r.cx(), r.y + r.h - w * 0.5f, r.w, w, 0, rgba(col));
    b.rect(r.x + w * 0.5f, r.cy(), w, r.h, 0, rgba(col));
    b.rect(r.x + r.w - w * 0.5f, r.cy(), w, r.h, 0, rgba(col));
}
const char* contractWord(const ContractDef& k) {
    if (k.number == 11 && k.type == Mission::Boss) return "SUPERVISOR";
    return kMissionWord[int(k.shown)];
}
// pack A3's mission icon of a contract (icons.json mis_*)
const char* missionIcon(const ContractDef& k) {
    static const char* kIcon[] = {"mis_sweep", "mis_hold", "mis_haul", "mis_hunt", "mis_nest", "mis_salvage", "mis_blackout",
                                  "mis_rush", "mis_last_call", "mis_boss", "mis_payday"};
    if (k.number == 11 && k.type == Mission::Boss) return "mis_supervisor";
    return kIcon[int(k.shown)];
}
}  // namespace

// ---------------------------------------------------------------------------------------------------------------- progress

void Game::loadProgress() {
    saveEnabled_ = !args_.fresh && args_.frames <= 0 && !args_.flowTest;
    if (char* pref = SDL_GetPrefPath("squadrant", "squadrant")) {
        std::snprintf(savePath_, sizeof savePath_, "%ssave.txt", pref);
        SDL_free(pref);
    }
    if (saveEnabled_ && savePath_[0]) {
        platform::restoreFile(savePath_);
        if (!loadSave(savePath_, save_)) SQ_LOG("save: none or damaged at %s; defaults", savePath_);
    }
    // the starting armoury: every weapon at level 1 (the six of P2)
    for (int w = 0; w < g_content.weaponCount; ++w) saveWeapon(save_, g_content.weapons[w].id, true);
    boardWorld_ = save_.boardWorld;
    boardNumber_ = save_.boardContract;
    boardRank_ = save_.boardRank;
    applySettings();
}

void Game::persist() {
    save_.boardWorld = boardWorld_;
    save_.boardContract = boardNumber_;
    save_.boardRank = boardRank_;
    if (!saveEnabled_ || !savePath_[0]) return;
    if (!writeSave(savePath_, save_)) SQ_WARN("save: could not write %s", savePath_);
    else platform::persistFile(savePath_);
}

void Game::applySettings() {
    if (args_.volumes[0] >= 0)  // --volumes M,U,E (the measures: the music or the effects alone)
        mixer_.setVolumes(float(args_.volumes[0]) / 100.0f, float(args_.volumes[2]) / 100.0f, float(args_.volumes[1]) / 100.0f);
    else mixer_.setVolumes(float(save_.masterPct) / 100.0f, float(save_.effectsPct) / 100.0f, float(save_.musicPct) / 100.0f);
    args_.reduceFlashing = reduceFlashingArg_ || save_.reduceFlashing;  // (turning the setting off works too)
}

// PLACEHOLDER (docs/PROGRESS.md): GAME_DESIGN 9 gives no curve for rank; this one reaches 50 near the campaign's end.
long long Game::rankThreshold(int r) const { return r <= 1 ? 0 : (long long)(2000.0 * std::pow(double(r - 1), 1.7)); }
int Game::rank() const {
    int r = 1;
    while (r < 50 && save_.earned >= rankThreshold(r + 1)) ++r;
    return r;
}

int Game::contractAt(int world, int number) const {
    char id[8];
    std::snprintf(id, sizeof id, "%d.%d", world, number);
    return maxv(0, contractIndex(g_content, id));
}

int Game::worldStars(int world) const {
    int n = 0;
    for (int c = 0; c < 12; ++c) {
        const int idx = (world - 1) * 12 + c;
        for (int b = 0; b < 3; ++b) n += (save_.stars[0][idx] >> b) & 1;
    }
    return n;
}

bool Game::contractOpen(int world, int number, int rnk) const {
    if (args_.flowTest) return true;
    // a world opens with 14 of the last one's Standard stars; a contract when the one before it is finished
    if (world > 1 && worldStars(world - 1) < int(tun("economy.starsToOpenNextWorld"))) return false;
    if (rnk > 0) {  // Hazard opens when the world's boss falls on Standard; Hellpay when on Hazard (CONTENT 10)
        if (!(save_.stars[rnk - 1][(world - 1) * 12 + 11] & 1)) return false;
    }
    if (number == 1) return true;
    return (save_.stars[rnk][(world - 1) * 12 + number - 2] & 1) != 0;
}

void Game::finishContract() {
    const ContractDef& k = g_world.contract();
    const Player& me = g_world.player(localSeat_);
    PayStub s;
    s.won = g_world.phase() == Phase::Done;
    s.rankBefore = rank();
    const bool keepAll = hostLeft_;  // GAME_DESIGN 8: the host leaves, the contract ends with the pay earned so far
    const float rankPay = playedRank_ == 1 ? tun("economy.hazardPay") : (playedRank_ == 2 ? tun("economy.hellpayPay") : 1.0f);
    s.base = s.won ? (long long)(tun("economy.basePay") * (1.0f + tun("economy.payPerContract") * float(k.index)) * rankPay) : 0;
    s.scrap = me.scrap;
    long long gross = s.base + s.scrap;
    // OVERTIME only ends in a wipe: its scrap is kept whole, there is no base pay
    if (!s.won && !keepAll && run_ != Run::Overtime) gross = (long long)(float(gross) * tun("economy.failedPayShare"));
    // one deduction, never more than 3% (CONTENT 11)
    const float share = tun("economy.deductionMaxShare") * rng_.range(0.3f, 1.0f);
    s.deduction = (long long)(float(gross) * share);
    s.deductionText = kDeductions[rng_.rangei(0, countOf(kDeductions) - 1)];
    s.total = gross - s.deduction;
    // stars: finished; nobody bled out; the Sweeps asked for
    bool bled = false;
    for (int i = 0; i < players_; ++i) bled |= g_world.player(i).state == PState::BledOut;
    s.stars = (s.won ? 1 : 0) | (s.won && !bled ? 2 : 0) | (s.won && g_world.sweeps() >= k.sweepsForStar ? 4 : 0);
    const int idx = clampv(k.index - 1, 0, kSaveContracts - 1);
    if (mode_ == Mode::Play && run_ != Run::Contract && coop_.role() == CoopSession::Role::None) {
        // OVERTIME keeps its best beat, the DAILY its best pay; neither marks the board's stars
        if (run_ == Run::Overtime) s.best = save_.overtimeBest = maxv<long long>(save_.overtimeBest, g_world.beatsPlayed());
        if (run_ == Run::Daily) {
            if (save_.dailyDate != todayUtc()) save_.dailyDate = todayUtc(), save_.dailyBest = 0;
            s.best = save_.dailyBest = maxv<long long>(save_.dailyBest, s.total);
        }
        save_.earned += s.total;
        save_.scrap += s.total;
        persist();
    } else if (mode_ == Mode::Play && !g_world.config().endless) {
        const u8 before = save_.stars[playedRank_][idx];
        save_.stars[playedRank_][idx] = u8(before | s.stars);
        for (int b = 0; b < 3; ++b) s.newStars += ((s.stars >> b) & 1) && !((before >> b) & 1);
        s.parts = s.newStars;  // PLACEHOLDER: a Part a new star (GAME_DESIGN 9 says stars pay Parts, not how many)
        save_.parts += s.parts;
        save_.earned += s.total;
        save_.scrap += s.total;
        if (s.won && boardNumber_ < 12) ++boardNumber_;
        else if (s.won && boardWorld_ < 10 && contractOpen(boardWorld_ + 1, 1, 0)) ++boardWorld_, boardNumber_ = 1;
        persist();
    }
    s.rankAfter = rank();
    stub_ = s;
    if (s.won) rollRequisition();
}

int Game::overtimeContract(int world) const {
    for (int n = 1; n <= 12; ++n) {
        const int ci = contractAt(world, n);
        if (g_content.contracts[ci].type == Mission::Sweep) return ci;
    }
    return -1;
}

int Game::todayUtc() {
    const std::time_t t = std::time(nullptr);
    std::tm u{};
#if defined(_WIN32)
    gmtime_s(&u, &t);
#else
    gmtime_r(&t, &u);
#endif
    return (u.tm_year + 1900) * 10000 + (u.tm_mon + 1) * 100 + u.tm_mday;
}

int Game::dailyContract(int date) const { return dailyContractIndex(g_content, date); }

void Game::rollRequisition() {
    // PLACEHOLDER (GAME_DESIGN 1.6 names a crate of three items; the planner's mods and shop weapons are not in the tables):
    // a weapon's rarity up, a bundle of scrap, or Parts
    const int world = g_world.contract().world;
    int w = rng_.rangei(0, maxv(0, g_content.weaponCount - 1));
    for (int tries = 0; tries < 8; ++tries) {
        const int slot = saveWeapon(save_, g_content.weapons[w].id, false);
        if (slot >= 0 && save_.weaponRarity[slot] < 4) break;
        w = rng_.rangei(0, g_content.weaponCount - 1);
    }
    offers_[0] = {0, w, 0};
    offers_[1] = {1, -1, (long long)(200 * world + 50 * g_world.contract().number)};
    offers_[2] = {2, -1, 1 + world / 4};
}

// ---------------------------------------------------------------------------------------------------------------- common

void Game::screenHeader(const char* title, bool back) {
    const Layout& L = layout_;
    // the hazard stripe and the dimmed fight behind
    uiBatch_.rect(float(L.w) * 0.5f, float(L.h) * 0.5f, float(L.w), float(L.h), 0, rgba(kInk, 120));
    const float sh = L.px(10);
    uiBatch_.rect(float(L.w) * 0.5f, sh * 0.5f, float(L.w), sh, 0, rgba(kInk, 255));
    for (float x = -sh; x < float(L.w) + sh; x += sh * 2.2f) uiBatch_.rectRotated(x, sh * 0.5f, sh * 1.1f, sh * 1.8f, 0, 0.6f, rgba(kAccent));
    TextStyle st;
    st.cap = L.px(26);
    st.top = hexLinear(kAccent) * 1.3f;
    st.bottom = hexLinear(kAccent);
    renderer_.font().draw(hudLines_, L.safe.left + L.px(20), L.top() + L.px(48), st, title);
    if (back && ui_.button("BACK", {float(L.w) - L.safe.right - L.px(130), L.top() + L.px(16), L.px(116), L.px(48)})) goBack();
}

void Game::goBack() {
    mixer_.post(mixer_.eventIndex("ui_back"));
    switch (screen_) {
        case Screen::Board:
            if (boardForCoop_) boardForCoop_ = false, toScreen(Screen::Lobby);
            else toScreen(Screen::Title);
            break;
        case Screen::Locker:
        case Screen::Crew: toScreen(Screen::Title); break;
        case Screen::Coop: browser_.stop(), toScreen(Screen::Title); break;
        case Screen::Lobby: coopLeave(nullptr); break;
        case Screen::Briefing: toScreen(Screen::Board); break;
        case Screen::Settings: toScreen(settingsFrom_); break;
        case Screen::Pause: toScreen(Screen::Fight); break;
        case Screen::Fight: toScreen(Screen::Pause); break;
        case Screen::Title:
            if (!platform::isWeb()) quit_ = true;
            break;
        default: toScreen(Screen::Board); break;
    }
}

// ---------------------------------------------------------------------------------------------------------------- screens

void Game::drawNotice() {
    const Layout& L = layout_;
    screenHeader("SQUADRANT", false);
    const float cx = float(L.w) * 0.5f, w = L.px(560), h = L.px(230), y = float(L.h) * 0.5f;
    ui_.panel({cx - w * 0.5f, y - h * 0.5f, w, h}, 12);
    // GAME_DESIGN 10's notice: the network use and the flashing warning
    ui_.text("This game checks for updates and finds co-op rooms on your Wi-Fi", cx, y - L.px(60), 14, kWhite);
    ui_.text("and, in a browser, through a matchmaker. Nothing else leaves the device.", cx, y - L.px(38), 14, kWhite);
    ui_.text("Flashing lights: REDUCE FLASHING is in settings.", cx, y - L.px(4), 14, kAccent);
    if (ui_.button("OK", {cx - L.px(90), y + h * 0.5f - L.px(70), L.px(180), L.px(52)}, Ui::kPrimary)) {
        save_.noticeSeen = true;
        persist();
        toScreen(Screen::Title);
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
    const float ty = L.top() + float(L.h) * 0.27f;
    const float logoW = minv(L.px(620), float(L.w) * 0.6f);
    const bool logo = uiImgW_[0] > 0 && uiImage(0, 0, 0, 1, 1, cx, ty - L.px(14), logoW, logoW * float(uiImgH_[0]) / float(uiImgW_[0]),
                                                 0xFFFFFF, true);
    if (!logo) font.draw(hudLines_, cx, ty, st, "SQUADRANT", TextAlign::Center);
    // the quadrant mark (ART_DIRECTION 8.4)
    const V2 c{cx, ty + L.px(46)};
    for (int q = 0; q < 4 && !logo; ++q) {
        const float mid = kPi * 0.5f - float(q) * kPi * 0.5f;
        const int seg = 10;
        for (int k = 0; k < seg; ++k) {
            const float a0 = mid - kPi * 0.25f + 0.1f + (kPi * 0.5f - 0.2f) * float(k) / seg, a1 = a0 + (kPi * 0.5f - 0.2f) / seg;
            hudLines_.line({c.x + std::cos(a0) * L.px(22), c.y - std::sin(a0) * L.px(22)}, {c.x + std::cos(a1) * L.px(22), c.y - std::sin(a1) * L.px(22)},
                           L.px(3.5f), seat_[q] * 1.6f);
        }
    }
    // PLAY, the row under it, and the bottom line (the notice, the version) under that: a phone held sideways is about
    // 400 dp tall, so the stack rises from the bottom line when 60% of the height leaves it no room (it overlapped there)
    const float bw = L.px(220), bh = L.px(60), gap = L.px(12), sh = L.px(52);
    const float by = minv(float(L.h) * 0.60f, L.bottom() - (bh + gap + sh + L.px(36)));
    if (ui_.button("PLAY", {cx - bw * 0.5f, by, bw, bh}, Ui::kPrimary)) {
        mixer_.post(mixer_.eventIndex("ui_confirm"));
        toScreen(Screen::Board);
    }
    // the row: QUIT first where there is one (not in a browser), then the four; narrower buttons where the width is short
    const char* row[4] = {"CO-OP", "CREW", "LOCKER", "SETTINGS"};
    const bool quitButton = !platform::isWeb();
    const float qw = quitButton ? L.px(110) + gap : 0.0f;
    const float room = float(L.w) - L.safe.left - L.safe.right - L.px(32);
    const float sw = minv(L.px(150), (room - qw - 3 * gap) / 4.0f);
    float rx = cx - (qw + 4 * sw + 3 * gap) * 0.5f;
    const float ry = by + bh + gap;
    if (quitButton) {
        if (ui_.button("QUIT", {rx, ry, qw - gap, sh})) quit_ = true;
        rx += qw;
    }
    for (int i = 0; i < 4; ++i) {
        if (!ui_.button(row[i], {rx + float(i) * (sw + gap), ry, sw, sh})) continue;
        mixer_.post(mixer_.eventIndex("ui_press"));
        if (i == 0) openCoop();
        if (i == 1) crewSel_ = 0, toScreen(Screen::Crew);
        if (i == 2) toScreen(Screen::Locker);
        if (i == 3) settingsFrom_ = Screen::Title, toScreen(Screen::Settings);
    }
    // rank and scrap, top left; the version, bottom right; a safety notice
    char line[64], money[24], scrap[40];
    formatThousands(save_.scrap, money, sizeof money);
    std::snprintf(scrap, sizeof scrap, "SCRAP %s", money);  // (it read as a bare number)
    std::snprintf(line, sizeof line, "RANK %d", rank());
    st.cap = L.px(16);
    st.top = st.bottom = hexLinear(kWhite);
    font.draw(hudLines_, L.safe.left + L.px(20), L.top() + L.px(36), st, line);
    st.top = st.bottom = hexLinear(kGoldHex);
    font.draw(hudLines_, L.safe.left + L.px(20), L.top() + L.px(62), st, scrap);
    ui_.text(kNotices[(frame_ / 600) % countOf(kNotices)], cx, L.bottom() - L.px(20), 13, kMuted);
    // The updater (RAVEFORM's and LIGHTWELL's, docs/RELEASE_PIPELINE.md): a GitHub build asks once a launch; while the latest
    // release is newer, a gold pill downloads it in the game, checks it and opens Android's installer.
    if (!updateAsked_ && SQ_BUILD_NUMBER > 0) {
        updateAsked_ = true;
        platform::checkForUpdate();
    }
    const int latest = updateOverride_ > 0 ? updateOverride_ : platform::latestBuild();
    if (latest > SQ_BUILD_NUMBER && (SQ_BUILD_NUMBER > 0 || updateOverride_ > 0)) {
        char buf[48];
        const float progress = platform::updateProgress();
        if (progress >= 0) std::snprintf(buf, sizeof buf, "DOWNLOADING %d%%", int(progress * 100.0f + 0.5f));
        else std::snprintf(buf, sizeof buf, "UPDATE: BUILD %d", latest);
        const float w = UiBatch::textWidth(buf, L.px(17)) + L.px(48);
        const Rect r{float(L.w) - L.safe.right - L.px(20) - w, L.top() + L.px(16), w, L.px(48)};  // top right, clear of the mark
        uiBatch_.rect(r.cx(), r.cy(), r.w + L.px(6), r.h + L.px(6), L.px(27), rgba(kGoldHex, 90));
        if (ui_.button(buf, r, Ui::kPrimary, 0.75f) && progress < 0) {
            mixer_.post(mixer_.eventIndex("ui_press"));
            platform::startUpdate();
        }
    }
    char ver[64];
    if (SQ_BUILD_NUMBER > 0) std::snprintf(ver, sizeof ver, "V%s  BUILD %d", SQ_VERSION, SQ_BUILD_NUMBER);
    else std::snprintf(ver, sizeof ver, "V%s  %s", SQ_VERSION, SQ_COMMIT);
    for (char* c = ver; *c; ++c) *c = char(*c >= 'a' && *c <= 'z' ? *c - 32 : *c);
    ui_.text(ver, float(L.w) - L.safe.right - L.px(12), L.bottom() - L.px(20), 12, kMuted, Align::Right);
}

void Game::drawBoard() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("CONTRACT BOARD", true);
    TextStyle st;
    if (!boardForCoop_) {
        const float bx = float(L.w) - L.safe.right - L.px(130), by = L.top() + L.px(16);
        const int ot = overtimeContract(boardWorld_);
        const bool otOpen = rank() >= 5 && ot >= 0 && (save_.stars[0][(boardWorld_ - 1) * 12 + 11] & 1);
        ui_.opacity = otOpen ? 1.0f : 0.35f;
        if (ui_.button("OVERTIME", {bx - L.px(8) - L.px(150), by, L.px(150), L.px(48)}) && otOpen) {
            mixer_.post(mixer_.eventIndex("ui_stamp"));
            persist();
            startContract(ot, Run::Overtime);
        }
        const bool dailyOpen = rank() >= 8;
        ui_.opacity = dailyOpen ? 1.0f : 0.35f;
        if (ui_.button("DAILY", {bx - 2 * L.px(8) - L.px(150) - L.px(120), by, L.px(120), L.px(48)}) && dailyOpen) {
            mixer_.post(mixer_.eventIndex("ui_stamp"));
            persist();
            startContract(dailyContract(todayUtc()), Run::Daily);
        }
        ui_.opacity = 1;
    }
    // world tabs (10 dp under the header's DAILY and OVERTIME)
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(74);
    // the work order's panel gives up to 40 dp on a narrow screen so ten tabs stay 48 dp wide and 8 dp apart
    const float panelW = clampv(float(L.w) - L.safe.right - L.px(36) - x0 - (10 * L.px(48) + 9 * L.px(8)), L.px(260), L.px(300));
    const float areaW = float(L.w) - L.safe.right - L.px(20) - panelW - L.px(16) - x0;
    const float tw = (areaW - 9 * L.px(8)) / 10.0f;
    for (int w = 1; w <= 10; ++w) {
        char lab[8];
        std::snprintf(lab, sizeof lab, "%d", w);
        const bool open = contractOpen(w, 1, 0);
        ui_.opacity = open ? 1.0f : 0.4f;
        if (ui_.button(lab, {x0 + float(w - 1) * (tw + L.px(8)), y0, tw, L.px(48)}, w == boardWorld_ ? Ui::kPrimary : Ui::kSecondary) && open) {
            boardWorld_ = w;
            boardNumber_ = 1;
            mixer_.post(mixer_.eventIndex("ui_press"));
        }
        ui_.opacity = 1;
    }
    // twelve work orders, two rows of six
    const float gy = y0 + L.px(60);
    const float cw = (areaW - 5 * L.px(8)) / 6.0f, ch = (L.bottom() - L.px(16) - gy - L.px(8)) / 2.0f;
    for (int n = 1; n <= 12; ++n) {
        const int col = (n - 1) % 6, row = (n - 1) / 6;
        const Rect r{x0 + float(col) * (cw + L.px(8)), gy + float(row) * (ch + L.px(8)), cw, ch};
        const int ci = contractAt(boardWorld_, n);
        const ContractDef& k = g_content.contracts[ci];
        const bool open = contractOpen(boardWorld_, n, boardRank_);
        char lab[8];
        std::snprintf(lab, sizeof lab, "#%d.%d", boardWorld_, n);
        ui_.opacity = open ? 1.0f : 0.35f;
        if (ui_.button(lab, r, Ui::kSecondary) && open) {
            boardNumber_ = n;
            mixer_.post(mixer_.eventIndex("ui_press"));
        }
        ui_.opacity = 1;
        const bool sel = n == boardNumber_;
        if (sel) outline(uiBatch_, r, L.px(3), kAccent);
        st.cap = L.px(18);
        st.top = st.bottom = hexLinear(sel ? kAccent : kWhite) * (open ? 1.0f : 0.4f);
        font.draw(hudLines_, r.x + L.px(10), r.y + L.px(28), st, k.id);
        st.cap = minv(L.px(10), (r.w - L.px(16)) / maxv(1.0f, VectorFont::width(contractWord(k), 1.0f)));
        font.draw(hudLines_, r.x + L.px(10), r.y + L.px(48), st, contractWord(k));
        // the three rating dots bottom left, the mission's icon bottom right in the room they leave (on a narrow tile
        // the icon sat on the third dot: the owner's UI pass, 2026-11-27)
        const u8 got = save_.stars[boardRank_][k.index - 1];
        const float dotR = L.px(5), dotStep = L.px(16), dotX = r.x + L.px(14);
        for (int b = 0; b < 3; ++b) {
            const V2 p{dotX + float(b) * dotStep, r.y + r.h - L.px(20)};
            hudLines_.disc(p, dotR, ((got >> b) & 1) ? hexLinear(kAccent) * 1.4f : V3{0.12f, 0.12f, 0.14f});
        }
        const float iconRight = r.x + r.w - L.px(8), iconLeft = dotX + 2 * dotStep + dotR + L.px(6);
        const float isz = clampv(iconRight - iconLeft, L.px(18), L.px(34));
        uiIcon(missionIcon(k), iconRight - isz * 0.5f, r.y + r.h - L.px(9) - isz * 0.5f, isz, open ? (sel ? kAccent : kWhite) : 0x5A5E68);
    }
    // the work order
    const int ci = contractAt(boardWorld_, boardNumber_);
    const ContractDef& k = g_content.contracts[ci];
    const Rect P{float(L.w) - L.safe.right - L.px(20) - panelW, y0, panelW, L.bottom() - L.px(16) - y0};
    uiBatch_.rect(P.cx(), P.cy(), P.w, P.h, L.px(12), rgba(kInk, 230), rgba(kAccent, 255), L.px(2));
    char line[96];
    std::snprintf(line, sizeof line, "%s  %s", k.id, contractWord(k));
    st.cap = L.px(20);
    st.top = st.bottom = hexLinear(kAccent);
    font.draw(hudLines_, P.x + L.px(16), P.y + L.px(34), st, line);
    const char* wn = textf("look.worlds.%d.name", boardWorld_ - 1);
    char wu[40];
    upper(wn ? wn : "", wu, sizeof wu);
    ui_.text(wu, P.x + L.px(16), P.y + L.px(58), 14, kWhite, Align::Left);
    const float pay = tun("economy.basePay") * (1.0f + tun("economy.payPerContract") * float(k.index)) *
                      (boardRank_ == 1 ? tun("economy.hazardPay") : (boardRank_ == 2 ? tun("economy.hellpayPay") : 1.0f));
    const int par = k.parTicks / kTicksPerSecond;
    // (no MUTATORS row: the game has none; it ran under the rank buttons on a phone)
    const char* labels[3] = {"PAY", "PAR", "FAUNA"};
    char vals[3][32];
    std::snprintf(vals[0], 32, "%d", int(pay));
    std::snprintf(vals[1], 32, "%d:%02d", par / 60, par % 60);
    const char* fauna = textf("look.worlds.%d.fauna.name", boardWorld_ - 1);  // the world's fauna (CONTENT 1)
    upper(fauna ? fauna : "", vals[2], sizeof vals[2]);
    for (int i = 0; i < 3; ++i) {
        const float ly = P.y + L.px(84) + float(i) * L.px(22);
        ui_.text(labels[i], P.x + L.px(16), ly, 13, kMuted, Align::Left);
        st.cap = L.px(13);
        st.top = st.bottom = hexLinear(kWhite);
        font.draw(hudLines_, P.x + P.w - L.px(16), ly + L.px(6), st, vals[i], TextAlign::Right);
    }
    // the rank
    const float rbw = (P.w - L.px(32) - 2 * L.px(8)) / 3.0f;
    for (int r = 0; r < 3; ++r) {
        const bool open = contractOpen(boardWorld_, boardNumber_, r);
        ui_.opacity = open ? 1.0f : 0.35f;
        if (ui_.button(kRankWord[r], {P.x + L.px(16) + float(r) * (rbw + L.px(8)), P.y + P.h - L.px(124), rbw, L.px(48)},
                       r == boardRank_ ? Ui::kPrimary : Ui::kSecondary, rbw < L.px(84) ? 0.47f : 0.55f) &&  // (a narrow panel)
            open)
            boardRank_ = r;
        ui_.opacity = 1;
    }
    const bool open = contractOpen(boardWorld_, boardNumber_, boardRank_);
    ui_.opacity = open ? 1.0f : 0.35f;
    if (ui_.button(boardForCoop_ ? "CHOOSE" : "BRIEFING", {P.x + L.px(16), P.y + P.h - L.px(68), P.w - L.px(32), L.px(56)}, Ui::kPrimary) &&
        open) {
        mixer_.post(mixer_.eventIndex("ui_confirm"));
        if (boardForCoop_) {
            coop_.setChoice(contractAt(boardWorld_, boardNumber_), boardRank_);
            boardForCoop_ = false;
            toScreen(Screen::Lobby);
        } else {
            toScreen(Screen::Briefing);
        }
    }
    ui_.opacity = 1;
}

void Game::drawBriefing() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("BRIEFING", true);
    const int ci = contractAt(boardWorld_, boardNumber_);
    const ContractDef& k = g_content.contracts[ci];
    // the work order, on paper
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(72);
    const Rect W{x0, y0, L.px(360), L.bottom() - L.px(16) - y0};
    uiBatch_.rect(W.cx(), W.cy(), W.w, W.h, L.px(8), rgba(kPaper, 250), rgba(kInk, 255), L.px(1));
    uiBatch_.rect(W.x + L.px(24), W.y + L.px(24), L.px(16), L.px(16), L.px(8), rgba(kInk, 200));  // the punch hole
    char line[96];
    std::snprintf(line, sizeof line, "WORK ORDER %s", k.id);
    uiBatch_.text(line, W.x + L.px(48), W.y + L.px(26), L.px(22), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    std::snprintf(line, sizeof line, "%s  -  %s", contractWord(k), kRankWord[boardRank_]);
    uiBatch_.text(line, W.x + L.px(24), W.y + L.px(64), L.px(18), rgba(0xB0141E), rgba(kInk, 0), 0, Align::Left);
    const char* tname = textf("contracts.%d.name", ci);
    if (tname) uiBatch_.text(tname, W.x + L.px(24), W.y + L.px(92), L.px(16), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    const char* clause = k.generated ? kClauses[k.index % countOf(kClauses)] : textf("contracts.%d.clause", ci);
    if (clause) uiBatch_.text(clause, W.x + L.px(24), W.y + L.px(124), L.px(13), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    const int par = k.parTicks / kTicksPerSecond;
    std::snprintf(line, sizeof line, "PAR %d:%02d   SWEEPS FOR A STAR %d", par / 60, par % 60, k.sweepsForStar);
    uiBatch_.text(line, W.x + L.px(24), W.y + L.px(156), L.px(14), rgba(kInk), rgba(kInk, 0), 0, Align::Left);
    if (k.generated) uiBatch_.text("(placeholder contract)", W.x + L.px(24), W.y + W.h - L.px(24), L.px(12), rgba(0x6A6460), rgba(kInk, 0), 0, Align::Left);
    // the kit
    const float kx = W.x + W.w + L.px(20), kw = float(L.w) - L.safe.right - L.px(20) - kx;
    const int hi = maxv(0, [&] {
        for (int h = 0; h < g_content.heroCount; ++h)
            if (!std::strcmp(g_content.heroes[h].id, save_.hero)) return h;
        return 0;
    }());
    const char* hn = textf("heroes.%d.name", hi);
    char hu[24], pu[32], vu[32];
    upper(hn, hu, sizeof hu);
    const int pw = weaponIndex(g_content, save_.primary), vw = weaponIndex(g_content, save_.heavy);
    upper(pw >= 0 ? textf("weapons.%d.name", pw) : "", pu, sizeof pu);
    upper(vw >= 0 ? textf("weapons.%d.name", vw) : "", vu, sizeof vu);
    const char* rowsL[3] = {"HERO", "PRIMARY", "HEAVY"};
    const char* rowsV[3] = {hu, pu, vu};
    TextStyle st;
    for (int i = 0; i < 3; ++i) {
        const float ry = y0 + float(i) * L.px(64);
        const Rect r{kx, ry, kw - L.px(130), L.px(56)};
        ui_.panel(r, 10);
        ui_.text(rowsL[i], r.x + L.px(14), r.y + L.px(16), 12, kMuted, Align::Left);
        st.cap = L.px(15);
        st.top = st.bottom = i == 0 ? seat_[localSeat_] * 1.4f : hexLinear(kWhite);
        font.draw(hudLines_, r.x + L.px(14), r.y + L.px(44), st, rowsV[i]);
        const char* bl = i == 0 ? "CREW" : (i == 1 ? "LOCKER" : "#locker2");
        if (ui_.button(bl[0] == '#' ? "CHANGE" : bl, {r.x + r.w + L.px(10), r.y, L.px(120), L.px(56)})) {
            if (i == 0) toScreen(Screen::Crew);
            else lockerSlot_ = i - 1, toScreen(Screen::Locker);
        }
    }
    if (ui_.button("GO", {kx, L.bottom() - L.px(16) - L.px(64), kw, L.px(64)}, Ui::kPrimary)) {
        mixer_.post(mixer_.eventIndex("ui_stamp"));
        playedRank_ = boardRank_;
        persist();
        startContract(ci);
    }
}

void Game::drawLocker() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("LOCKER", true);
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(66);
    if (ui_.button("PRIMARY", {x0, y0, L.px(150), L.px(48)}, lockerSlot_ == 0 ? Ui::kPrimary : Ui::kSecondary)) lockerSlot_ = 0;
    if (ui_.button("HEAVY", {x0 + L.px(160), y0, L.px(150), L.px(48)}, lockerSlot_ == 1 ? Ui::kPrimary : Ui::kSecondary)) lockerSlot_ = 1;
    // the slot's weapons
    int list[sim::kMaxWeapons], n = 0;
    for (int w = 0; w < g_content.weaponCount; ++w)
        if (int(g_content.weapons[w].heavy) == lockerSlot_) list[n++] = w;
    const char* held = lockerSlot_ == 0 ? save_.primary : save_.heavy;
    bool found = false;
    for (int i = 0; i < n; ++i) found |= list[i] == lockerSel_;
    if (!found && n) lockerSel_ = maxv(0, weaponIndex(g_content, held));
    found = false;
    for (int i = 0; i < n; ++i) found |= list[i] == lockerSel_;
    if (!found && n) lockerSel_ = list[0];
    TextStyle st;
    // the list's rows share the height under the tabs, 8 dp apart (44 to 52 dp: the fourth ran off a phone held sideways)
    const float listTop = y0 + L.px(56);
    const float rowH = n > 0 ? clampv((L.bottom() - listTop - L.px(4) - float(n - 1) * L.px(8)) / float(n), L.px(44), L.px(52)) : L.px(52);
    for (int i = 0; i < n; ++i) {
        const int w = list[i];
        const int slot = saveWeapon(save_, g_content.weapons[w].id, true);
        const Rect r{x0, listTop + float(i) * (rowH + L.px(8)), L.px(330), rowH};
        char lab[32];
        std::snprintf(lab, sizeof lab, "#w%d", w);
        if (ui_.button(lab, r)) lockerSel_ = w, mixer_.post(mixer_.eventIndex("ui_press"));
        if (w == lockerSel_) outline(uiBatch_, r, L.px(3), kAccent);
        char nu[32], fam[40];
        upper(textf("weapons.%d.name", w), nu, sizeof nu);
        std::snprintf(fam, sizeof fam, "fam_%ss", textf("weapons.%d.family", w) ? textf("weapons.%d.family", w) : "");
        const bool icon = uiIcon(fam, r.x + L.px(26), r.cy(), L.px(30), kRarityHex[save_.weaponRarity[slot]]);
        // LV at the right, the held gun's dot just before it, the name shrunk to the room left of them (a long name ran
        // into LV and under the dot: the owner's UI pass, 2026-11-27)
        char lv[16];
        std::snprintf(lv, sizeof lv, "LV %d", save_.weaponLevel[slot]);
        const float lvW = VectorFont::width(lv, L.px(14)), nameX = r.x + L.px(icon ? 50 : 14);
        const float dotX = r.x + r.w - L.px(14) - lvW - L.px(16);
        st.cap = minv(L.px(14), (dotX - L.px(12) - nameX) / maxv(1.0f, VectorFont::width(nu, 1.0f)));
        st.top = st.bottom = hexLinear(kRarityHex[save_.weaponRarity[slot]]);
        font.draw(hudLines_, nameX, r.y + L.px(26) + st.cap * 0.5f, st, nu);
        st.cap = L.px(14);
        st.top = st.bottom = hexLinear(kWhite);
        font.draw(hudLines_, r.x + r.w - L.px(14), r.y + L.px(33), st, lv, TextAlign::Right);
        if (!std::strcmp(held, g_content.weapons[w].id)) hudLines_.disc({dotX, r.cy()}, L.px(5), seat_[localSeat_] * 2.0f);
    }
    // the selected one: its numbers against the held one's, level up, equip
    const int w = lockerSel_;
    const int slot = saveWeapon(save_, g_content.weapons[w].id, true);
    const Rect P{x0 + L.px(350), y0 + L.px(60), float(L.w) - L.safe.right - L.px(20) - (x0 + L.px(350)), L.bottom() - L.px(16) - (y0 + L.px(60))};
    uiBatch_.rect(P.cx(), P.cy(), P.w, P.h, L.px(12), rgba(kInk, 230), rgba(kAccent, 255), L.px(2));
    char nu[32];
    upper(textf("weapons.%d.name", w), nu, sizeof nu);
    st.cap = L.px(20);
    st.top = st.bottom = hexLinear(kAccent);
    font.draw(hudLines_, P.x + L.px(16), P.y + L.px(36), st, nu);
    char fam[24];
    upper(textf("weapons.%d.family", w), fam, sizeof fam);
    char line[96];
    std::snprintf(line, sizeof line, "%s  -  %s", fam, kRarityWord[save_.weaponRarity[slot]]);
    ui_.text(line, P.x + L.px(16), P.y + L.px(62), 13, kRarityHex[save_.weaponRarity[slot]], Align::Left);
    auto dps = [&](int wi, int lv, int ra) {
        const WeaponDef& d = g_content.weapons[wi];
        static const char* rk[5] = {"issue", "shop", "custom", "prototype", "illegal"};
        const float mult = std::pow(tun("economy.damagePerLevel"), float(lv - 1)) * tunf(1, "economy.rarityDamage.%s", rk[ra]);
        const float perShot = float(d.damage) / kHp * float(maxv(1, d.pattern == Pattern::Fan ? d.count : 1));
        const float rate = 60.0f * 256.0f / float(maxv(1, d.periodQ8));
        return (d.dps > 0 ? float(d.dps) / kHp : perShot * rate) * mult;
    };
    const int hw = weaponIndex(g_content, held);
    const int hs = hw >= 0 ? saveWeapon(save_, held, true) : -1;
    // (the stats from the top, the two buttons from the bottom: a phone held sideways leaves the panel about 250 dp tall,
    // where they met at the old spacing)
    std::snprintf(line, sizeof line, "DAMAGE A SECOND  %.0f", double(dps(w, save_.weaponLevel[slot], save_.weaponRarity[slot])));
    ui_.text(line, P.x + L.px(16), P.y + L.px(86), 15, kWhite, Align::Left);
    if (hw >= 0 && hw != w) {
        std::snprintf(line, sizeof line, "HELD  %.0f", double(dps(hw, save_.weaponLevel[hs], save_.weaponRarity[hs])));
        ui_.text(line, P.x + L.px(16), P.y + L.px(108), 13, kMuted, Align::Left);
    }
    const int lv = save_.weaponLevel[slot];
    if (lv < 10) {
        const long long cost = (long long)(tun("economy.levelCostBase") * std::pow(tun("economy.levelCostGrowth"), float(lv - 1)));
        const int partCost = lv + 1 >= int(tun("economy.partFromLevel")) ? 1 : 0;
        char money[24];
        formatThousands(cost, money, sizeof money);
        std::snprintf(line, sizeof line, partCost ? "LEVEL %d: %s + 1 PART" : "LEVEL %d: %s", lv + 1, money);
        const bool can = save_.scrap >= cost && save_.parts >= partCost;
        ui_.opacity = can ? 1.0f : 0.4f;
        float prog = 0;
        if (ui_.holdButton(line, {P.x + L.px(16), P.y + P.h - L.px(120), P.w - L.px(32), L.px(48)}, partCost ? 0.8f : 0.35f, 1.0f / 60.0f, prog) && can) {  // (a Part: a longer hold, P9)
            save_.scrap -= cost;
            save_.parts -= partCost;
            ++save_.weaponLevel[slot];
            mixer_.post(mixer_.eventIndex("ui_cash"));
            persist();
        }
        ui_.opacity = 1;
    }
    const bool equipped = !std::strcmp(held, g_content.weapons[w].id);
    if (ui_.button(equipped ? "EQUIPPED" : "EQUIP", {P.x + L.px(16), P.y + P.h - L.px(64), P.w - L.px(32), L.px(52)},
                   equipped ? Ui::kSecondary : Ui::kPrimary) &&
        !equipped) {
        std::snprintf(lockerSlot_ == 0 ? save_.primary : save_.heavy, 24, "%s", g_content.weapons[w].id);
        mixer_.post(mixer_.eventIndex("ui_confirm"));
        persist();
    }
    char money[24];
    formatThousands(save_.scrap, money, sizeof money);
    std::snprintf(line, sizeof line, "SCRAP %s   PARTS %d", money, save_.parts);
    st.cap = L.px(14);
    st.top = st.bottom = hexLinear(kGoldHex);
    font.draw(hudLines_, float(L.w) - L.safe.right - L.px(150), L.top() + L.px(40), st, line, TextAlign::Right);
}

void Game::drawCrew() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("CREW", true);
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(72);
    const float cw = L.px(140), ch = L.px(118);
    TextStyle st;
    for (int h = 0; h < g_content.heroCount; ++h) {
        const Rect r{x0 + float(h % 4) * (cw + L.px(10)), y0 + float(h / 4) * (ch + L.px(10)), cw, ch};
        const bool open = rank() >= g_content.heroes[h].rank || args_.flowTest;
        char lab[16];
        std::snprintf(lab, sizeof lab, "#h%d", h);
        ui_.opacity = open ? 1.0f : 0.4f;
        if (ui_.button(lab, r)) crewSel_ = h, mixer_.post(mixer_.eventIndex("ui_press"));
        ui_.opacity = 1;
        if (h == crewSel_) outline(uiBatch_, r, L.px(3), kAccent);
        char nu[24], tu[32];
        upper(textf("heroes.%d.name", h), nu, sizeof nu);
        upper(textf("heroes.%d.trade", h), tu, sizeof tu);
        st.cap = L.px(16);
        st.top = st.bottom = (!std::strcmp(save_.hero, g_content.heroes[h].id) ? seat_[localSeat_] * 1.6f : hexLinear(kWhite)) * (open ? 1.0f : 0.5f);
        font.draw(hudLines_, r.x + L.px(12), r.y + L.px(34), st, nu);
        ui_.text(tu, r.x + L.px(12), r.y + L.px(58), 12, kMuted, Align::Left);
        if (!open) {
            char rk[16];
            std::snprintf(rk, sizeof rk, "RANK %d", g_content.heroes[h].rank);
            ui_.text(rk, r.x + L.px(12), r.y + r.h - L.px(22), 13, kDangerHex, Align::Left);
        }
    }
    const int h = crewSel_;
    const Rect P{x0 + 4 * (cw + L.px(10)), y0, float(L.w) - L.safe.right - L.px(20) - (x0 + 4 * (cw + L.px(10))), L.bottom() - L.px(16) - y0};
    uiBatch_.rect(P.cx(), P.cy(), P.w, P.h, L.px(12), rgba(kInk, 230), rgba(kAccent, 255), L.px(2));
    char nu[24], ou[32];
    upper(textf("heroes.%d.name", h), nu, sizeof nu);
    upper(textf("heroes.%d.overtime.name", h), ou, sizeof ou);
    st.cap = L.px(22);
    st.top = st.bottom = hexLinear(kAccent);
    font.draw(hudLines_, P.x + L.px(16), P.y + L.px(40), st, nu);
    ui_.text(textf("heroes.%d.trade", h), P.x + L.px(16), P.y + L.px(66), 14, kWhite, Align::Left);
    ui_.text("OVERTIME", P.x + L.px(16), P.y + L.px(100), 12, kMuted, Align::Left);
    st.cap = L.px(15);
    st.top = st.bottom = hexLinear(kWhite);
    font.draw(hudLines_, P.x + L.px(16), P.y + L.px(130), st, ou);
    const bool open = rank() >= g_content.heroes[h].rank || args_.flowTest;
    const bool chosen = !std::strcmp(save_.hero, g_content.heroes[h].id);
    ui_.opacity = open ? 1.0f : 0.4f;
    if (ui_.button(chosen ? "HIRED" : "HIRE", {P.x + L.px(16), P.y + P.h - L.px(68), P.w - L.px(32), L.px(56)}, chosen ? Ui::kSecondary : Ui::kPrimary) &&
        open && !chosen) {
        std::snprintf(save_.hero, sizeof save_.hero, "%s", g_content.heroes[h].id);
        mixer_.post(mixer_.eventIndex("ui_confirm"));
        persist();
    }
    ui_.opacity = 1;
}

void Game::drawSettings() {
    const Layout& L = layout_;
    screenHeader("SETTINGS", true);
    // five rows a column in the height there is, 8 dp apart and under BACK (48 to 50 dp: the last ran off a short phone)
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(72), gap = L.px(8);
    const float cw = (float(L.w) - L.safe.right - L.px(20) - x0 - L.px(16)) * 0.5f;
    const float rh = clampv((L.bottom() - y0 - L.px(4) - 4 * gap) / 5.0f, L.px(44), L.px(50));
    char t[48];
    bool changed = false;
    auto slider = [&](const char* label, int col, int row, int& pct, int lo, int hi) {
        float v = float(pct - lo) / float(hi - lo);
        std::snprintf(t, sizeof t, "%s  %d%%", label, pct);
        if (ui_.slider(label, t, {x0 + float(col) * (cw + L.px(16)), y0 + float(row) * (rh + gap), cw, rh}, v, 0.1f)) {
            pct = lo + int(std::lround(v * float(hi - lo)));
            changed = true;
        }
    };
    auto toggle = [&](const char* label, int col, int row, bool& v) {
        if (ui_.toggle(label, {x0 + float(col) * (cw + L.px(16)), y0 + float(row) * (rh + gap), cw, rh}, v)) changed = true;
    };
    // GAME_DESIGN 10: controls, look, sound, text size
    slider("MASTER", 0, 0, save_.masterPct, 0, 100);
    slider("MUSIC", 0, 1, save_.musicPct, 0, 100);
    slider("EFFECTS", 0, 2, save_.effectsPct, 0, 100);
    slider("SHAKE", 0, 3, save_.shakePct, 0, 100);
    slider("STICK SIZE", 0, 4, save_.stickPct, 70, 150);
    toggle("LEFT-HANDED", 1, 0, save_.leftHanded);
    toggle("AUTO-FIRE", 1, 1, save_.autoFire);
    toggle("AIM HELP", 1, 2, save_.aimHelp);
    toggle("REDUCE FLASHING", 1, 3, save_.reduceFlashing);
    toggle("HAPTICS", 1, 4, save_.haptics);
    // the look's tier (TECH_SPEC 5.9; the first launch's probe chose it on a phone), in the header beside BACK
    static const char* kTiers[3] = {"LOW", "MEDIUM", "HIGH"};
    const float tw = L.px(120), tx = float(L.w) - L.safe.right - L.px(130) - L.px(8) - 3 * tw - 2 * L.px(10), ty = L.top() + L.px(16);
    ui_.text("LOOK", tx - L.px(18), ty + L.px(24), 13, kMuted, Align::Right);
    for (int k = 0; k < 3; ++k)
        if (ui_.button(kTiers[k], {tx + float(k) * (tw + L.px(10)), ty, tw, L.px(48)}, k == tier_ ? Ui::kPrimary : Ui::kSecondary, 0.6f) &&
            k != tier_) {
            setTier(k);
            changed = true;
        }
    if (changed) {
        applySettings();
        persist();
    }
}

void Game::drawPause() {
    const Layout& L = layout_;
    screenHeader("PAUSED", false);
    const float cx = float(L.w) * 0.5f, bw = L.px(260), bh = L.px(56);
    float y = float(L.h) * 0.36f;
    if (ui_.button("RESUME", {cx - bw * 0.5f, y, bw, bh}, Ui::kPrimary)) toScreen(Screen::Fight);
    y += bh + L.px(14);
    if (ui_.button("SETTINGS", {cx - bw * 0.5f, y, bw, bh})) settingsFrom_ = Screen::Pause, toScreen(Screen::Settings);
    y += bh + L.px(14);
    float prog = 0;
    if (ui_.holdButton("QUIT CONTRACT", {cx - bw * 0.5f, y, bw, bh}, 0.8f, 1.0f / 60.0f, prog)) {
        for (int s = 0; s < 4; ++s) mixer_.stop(streamHandle_[s][0]), mixer_.stop(streamHandle_[s][1]);
        toScreen(Screen::Board);
    }
}

void Game::drawPayStub() {
    const Layout& L = layout_;
    char head0[40];
    std::snprintf(head0, sizeof head0, "DAILY - BEST %lld", stub_.best);
    screenHeader(run_ == Run::Overtime ? "OVERTIME"
                                       : (run_ == Run::Daily ? head0 : (stub_.won ? "PAY STUB" : (hostLeft_ ? "THE HOST LEFT" : "CONTRACT FAILED"))),
                 false);
    stub_.t += 1.0f / 60.0f;
    if (stub_.typed < 0) mixer_.post(mixer_.eventIndex("ui_paper")), stub_.typed = 0;
    for (const int due = minv(4, int(stub_.t / 0.35f)); stub_.typed < due; ++stub_.typed)
        mixer_.post(mixer_.eventIndex(stub_.typed == 2 && stub_.won && stub_.deduction > 0 ? "ui_deduction" : "ui_type"));
    const float cx = float(L.w) * 0.5f, pw = L.px(440), ph = L.bottom() - L.top() - L.px(90), py = L.top() + L.px(72);
    uiBatch_.rect(cx, py + ph * 0.5f, pw, ph, L.px(8), rgba(kPaper, 250), rgba(kInk, 255), L.px(1));
    const float lx = cx - pw * 0.5f + L.px(28), rx = cx + pw * 0.5f - L.px(28);
    auto row = [&](int i, const char* label, long long v, u32 col) {
        if (stub_.t < 0.35f * float(i + 1)) return;  // typed out one by one
        const float y = py + L.px(40) + float(i) * L.px(34);
        uiBatch_.text(label, lx, y, L.px(17), rgba(col), rgba(kInk, 0), 0, Align::Left);
        char m[24];
        formatThousands(v, m, sizeof m);
        uiBatch_.text(m, rx, y, L.px(19), rgba(col), rgba(kInk, 0), 0, Align::Right);
    };
    const ContractDef& k = g_world.contract();
    char head[48];
    std::snprintf(head, sizeof head, "CONTRACT %s  %s", k.id, kRankWord[playedRank_]);
    uiBatch_.text(head, lx, py + L.px(14), L.px(13), rgba(0x6A6460), rgba(kInk, 0), 0, Align::Left);
    row(0, "BASE PAY", stub_.base, kInk);
    row(1, "SCRAP", stub_.scrap, kInk);
    char bestLine[40];
    std::snprintf(bestLine, sizeof bestLine, "BEATS (BEST %lld)", stub_.best);
    if (run_ == Run::Overtime) row(2, bestLine, g_world.beatsPlayed(), kInk);
    else if (!stub_.won) row(2, hostLeft_ ? "" : "FAILED: 25%", 0, 0xB0141E);  // the host left: the pay earned so far, whole
    else row(2, stub_.deductionText ? stub_.deductionText : "", -stub_.deduction, 0xB0141E);
    row(3, "TOTAL", stub_.total, kInk);
    if (stub_.t > 1.45f) {
        const char* stamp = run_ == Run::Overtime ? "overtime" : (stub_.won ? "paid" : (hostLeft_ ? "void" : "failed"));
        uiStamp(stamp, rx - L.px(84), py + L.px(12), L.px(40), 0xD8342A, -0.14f);  // the top corner, clear of the figures
    }
    if (stub_.t > 1.6f) {
        for (int b = 0; b < 3; ++b)
            uiBatch_.star(lx + L.px(16) + float(b) * L.px(40), py + L.px(190), L.px(15), rgba(((stub_.stars >> b) & 1) ? kGoldHex : 0xC8C2B0, 255),
                          rgba(kInk, 255), L.px(1.5f));
        char line[64];
        std::snprintf(line, sizeof line, "RANK %d%s   PARTS +%d", stub_.rankAfter, stub_.rankAfter > stub_.rankBefore ? " (UP)" : "", stub_.parts);
        uiBatch_.text(line, rx, py + L.px(190), L.px(15), rgba(kInk), rgba(kInk, 0), 0, Align::Right);
        // the rank bar
        const int r = rank();
        const long long a = rankThreshold(r), b2 = rankThreshold(r + 1);
        const float f = r >= 50 ? 1.0f : float(double(save_.earned - a) / double(maxv<long long>(1, b2 - a)));
        uiBatch_.rect(cx, py + L.px(226), pw - L.px(56), L.px(10), L.px(5), rgba(0xC8C2B0));
        uiBatch_.rect(lx + (pw - L.px(56)) * f * 0.5f, py + L.px(226), (pw - L.px(56)) * f, L.px(10), L.px(5), rgba(kInk));
    }
    // under the card; beside it where the card's figures fill a short screen (a phone held sideways: it sat on the stars)
    const float side = cx + pw * 0.5f + L.px(20);
    const Rect go = ph < L.px(320) ? Rect{side, py + ph - L.px(56), minv(L.px(220), float(L.w) - L.safe.right - L.px(20) - side), L.px(56)}
                                   : Rect{cx - L.px(130), py + ph - L.px(70), L.px(260), L.px(56)};
    if (stub_.t > 1.8f && ui_.button(stub_.won ? "REQUISITION" : "CONTINUE", go, Ui::kPrimary)) {
        mixer_.post(mixer_.eventIndex("ui_stamp"));
        toScreen(stub_.won ? Screen::Requisition : (coop_.role() != CoopSession::Role::None ? Screen::Lobby : Screen::Board));
    }
}

void Game::drawRequisition() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("REQUISITION", false);
    const float cw = L.px(220), ch = L.px(230), gap = L.px(20);
    const float x0 = float(L.w) * 0.5f - (3 * cw + 2 * gap) * 0.5f, y0 = L.top() + L.px(90);
    TextStyle st;
    for (int i = 0; i < 3; ++i) {
        const Offer& o = offers_[i];
        const Rect r{x0 + float(i) * (cw + gap), y0, cw, ch};
        char lab[16];
        std::snprintf(lab, sizeof lab, "#crate%d", i);
        const bool take = ui_.button(lab, r);
        char a[40] = {}, b[40] = {};
        u32 col = kWhite;
        if (o.kind == 0) {
            const int slot = saveWeapon(save_, g_content.weapons[o.weapon].id, true);
            upper(textf("weapons.%d.name", o.weapon), a, sizeof a);
            const int nr = minv(4, save_.weaponRarity[slot] + 1);
            std::snprintf(b, sizeof b, "TO %s", kRarityWord[nr]);
            col = kRarityHex[nr];
        } else if (o.kind == 1) {
            formatThousands(o.amount, a, sizeof a);
            std::snprintf(b, sizeof b, "SCRAP");
            col = kGoldHex;
        } else {
            std::snprintf(a, sizeof a, "%lld", o.amount);
            std::snprintf(b, sizeof b, "PARTS");
            col = 0xB45CFF;
        }
        st.cap = L.px(15);
        st.top = st.bottom = hexLinear(col);
        font.draw(hudLines_, r.cx(), r.y + L.px(100), st, a, TextAlign::Center);
        ui_.text(b, r.cx(), r.y + L.px(136), 14, col);
        if (!take) continue;
        if (o.kind == 0) {
            const int slot = saveWeapon(save_, g_content.weapons[o.weapon].id, true);
            save_.weaponRarity[slot] = u8(minv(4, save_.weaponRarity[slot] + 1));
        } else if (o.kind == 1) {
            save_.scrap += o.amount;
        } else {
            save_.parts += int(o.amount);
        }
        mixer_.post(mixer_.eventIndex("ui_cash"));
        persist();
        coop_.backToLobby();
        toScreen(coop_.role() != CoopSession::Role::None ? Screen::Lobby : Screen::Board);
    }
}

// The flow test (TECH_SPEC 10.2; P5): walks a fresh save through the screens by the labels of their controls, as a thumb
// would, with the bot playing the contracts. FLOW lines; exit 0 when it ends, 6 when a step waits too long.
void Game::flowStep(float dt) {
    struct Step {
        Screen at;
        const char* press;  // a label, or a prefix ending in '*'; nullptr: wait for the screen
        float hold;
    };
    static const Step kSteps[] = {
        {Screen::Title, "SETTINGS", 0},  {Screen::Settings, "HAPTICS", 0}, {Screen::Settings, "HAPTICS", 0},
        {Screen::Settings, "BACK", 0},   {Screen::Title, "CREW", 0},       {Screen::Crew, "BACK", 0},
        {Screen::Title, "PLAY", 0},      {Screen::Board, "#1.1", 0},       {Screen::Board, "BRIEFING", 0},
        {Screen::Briefing, "GO", 0},     {Screen::PayStub, "REQUISITION", 0}, {Screen::Requisition, "#crate1", 0},
        {Screen::Board, "BACK", 0},      {Screen::Title, "LOCKER", 0},     {Screen::Locker, "LEVEL*", 0.6f},
        {Screen::Locker, "BACK", 0},     {Screen::Title, "PLAY", 0},       {Screen::Board, "#1.2", 0},
        {Screen::Board, "BRIEFING", 0},  {Screen::Briefing, "GO", 0},      {Screen::Fight, nullptr, 0},
    };
    if (screen_ == Screen::Notice) {
        save_.noticeSeen = true;
        toScreen(Screen::Title);
    }
    flowWait_ += dt;
    if (flowStep_ >= countOf(kSteps)) {
        SQ_TAG("FLOW", "done: %d steps, scrap %lld, timecard level %d", flowStep_, save_.scrap, save_.weaponLevel[0]);
        quit_ = true;
        return;
    }
    const Step& st = kSteps[flowStep_];
    if (flowWait_ > (st.at == Screen::PayStub ? 900.0f : 20.0f)) {
        SQ_TAG("FLOW", "FAIL at step %d: waited for screen %d (on %d)", flowStep_, int(st.at), int(screen_));
        exitCode_ = 6;
        quit_ = true;
        return;
    }
    if (screen_ != st.at || screenTime_ < 0.3f) return;
    if (!st.press) {
        SQ_TAG("FLOW", "step %d: on screen %d", flowStep_, int(screen_));
        ++flowStep_, flowWait_ = 0;
        return;
    }
    const UiControl* c = nullptr;
    const size_t n = std::strlen(st.press);
    for (int i = 0; i < ui_.controlCount() && !c; ++i) {
        const UiControl& u = ui_.control(i);
        if (!u.interactive) continue;
        if (st.press[n - 1] == '*' ? !std::strncmp(u.label, st.press, n - 1) : !std::strcmp(u.label, st.press)) c = &u;
    }
    if (!c) return;
    if (!flowHeld_) {
        ui_.pointerDown(424242, c->r.cx(), c->r.cy());
        flowHeld_ = true;
        flowHoldT_ = 0;
        return;
    }
    flowHoldT_ += dt;
    if (flowHoldT_ < st.hold + 0.05f) return;
    ui_.pointerUp(424242, c->r.cx(), c->r.cy());
    flowHeld_ = false;
    SQ_TAG("FLOW", "step %d: %s", flowStep_, st.press);
    ++flowStep_;
    flowWait_ = 0;
}

CoopKit Game::myKit() const {
    CoopKit k;
    for (int h = 0; h < g_content.heroCount; ++h)
        if (!std::strcmp(g_content.heroes[h].id, save_.hero)) k.hero = u8(h);
    static const char* rk[5] = {"issue", "shop", "custom", "prototype", "illegal"};
    const char* ids[2] = {save_.primary, save_.heavy};
    for (int s = 0; s < 2; ++s) {
        const int w = weaponIndex(g_content, ids[s]);
        if (w < 0) continue;
        (s == 0 ? k.primary : k.heavy) = u8(w);
        int slot = -1;
        for (int i = 0; i < save_.weaponCount; ++i)
            if (!std::strcmp(save_.weaponId[i], ids[s])) slot = i;
        if (slot < 0) continue;
        const float m = std::pow(tun("economy.damagePerLevel"), float(save_.weaponLevel[slot] - 1)) *
                        tunf(1, "economy.rarityDamage.%s", rk[save_.weaponRarity[slot]]);
        k.damageQ8[s] = u16(std::lround(m * 256));
    }
    k.aimHelp = save_.aimHelp;
    return k;
}

bool Game::coopJoin(u32 ip) {
#if SQ_WEB
    // A room's address on a page is 10.77.x.y with its code in the low 16 bits (net::pageRoomAddress): the page's channel to
    // that host opens first (the site's room server, then WebRTC); coopFrame joins over it once it is open.
    pageJoinCode_ = u16(ip & 0xFFFFu);
    pageJoining_ = true;
    net::pageJoinStart(pageJoinCode_);
    char code[5];
    net::roomCodeEncode(pageJoinCode_, code);
    std::snprintf(coopMsg_, sizeof coopMsg_, "JOINING ROOM %s ...", code);
    SQ_TAG("SQNET", "joining room %s through the room server", code);
    return true;
#else
    if (!ip || !coop_.join(ip, net::kGamePort, "P", myKit(), pack_.contentHash())) return false;
    toScreen(Screen::Lobby);
    return true;
#endif
}

void Game::openCoop() {
    // TECH_SPEC 8.3: the rooms heard on the Wi-Fi (apps) or the site's room list (pages)
    if (!browser_.open() && !browser_.start(net::WireKind::Udp)) SQ_WARN("coop: cannot listen for rooms (error %d)", browser_.lastError());
    codeLen_ = 0;
    codeTyped_[0] = 0;
    toScreen(Screen::Coop);
}

void Game::coopLeave(const char* why) {
    for (auto& h : streamHandle_) mixer_.stop(h[0]), mixer_.stop(h[1]), h[0] = h[1] = 0;
    coop_.leave();
    browser_.stop();
    coopClient_ = false;
    if (why) std::snprintf(coopMsg_, sizeof coopMsg_, "%s", why);
    worldActive_ = false;
    toScreen(why ? Screen::Coop : Screen::Title);
    if (why) openCoop();
}

void Game::coopFrame(float dt) {
    (void)dt;
    // --coop from the command line: host at once, or join the address, the code or the first room heard
    if (args_.coop[0] && screen_ == Screen::Title && coop_.role() == CoopSession::Role::None && graphicsReady_) {
        if (!std::strcmp(args_.coop, "host")) {
            if (coop_.host(textf("heroes.%d.name", myKit().hero), myKit(), pack_.contentHash())) toScreen(Screen::Lobby);
            else SQ_WARN("coop: cannot host: %s", coop_.why());
        } else if (!std::strncmp(args_.coop, "join:", 5)) {
            const char* t = args_.coop + 5;
            u16 low = 0;
            unsigned a = 0, b = 0, c = 0, d = 0;
            if (std::sscanf(t, "%u.%u.%u.%u", &a, &b, &c, &d) == 4) {
                coopJoin((a << 24) | (b << 16) | (c << 8) | d);
            } else if (net::roomCodeDecode(t, low)) {
#if SQ_WEB
                coopJoin(net::pageRoomAddress(low));
#else
                const u32 own = net::preferredLocalIPv4();
                coopJoin(own ? net::roomCodeHost(low, own) : 0);
#endif
            } else {
                openCoop();
            }
        }
        args_.coop[0] = !std::strcmp(args_.coop, "join:list") ? args_.coop[0] : 0;
    }
    if (browser_.open()) browser_.poll(net::wireNowUs());
    if (args_.coop[0] && screen_ == Screen::Coop && browser_.count() > 0 && coop_.role() == CoopSession::Role::None) {
        const net::BeaconInfo& r = browser_.room(0);
        coopJoin(r.address);
        args_.coop[0] = 0;
    }
#if SQ_WEB
    if (pageJoining_) {
        char why[96];
        const int st = net::pageJoinState(why, sizeof why);
        if (st == 1) {
            pageJoining_ = false;
            if (coop_.join(net::pageRoomAddress(pageJoinCode_), net::kGamePort, "P", myKit(), pack_.contentHash())) toScreen(Screen::Lobby);
        } else if (st < 0) {
            pageJoining_ = false;
            net::pageJoinCancel();
            std::snprintf(coopMsg_, sizeof coopMsg_, "%s", st == -1 && why[0] ? why : "COULD NOT JOIN THE ROOM");
        }
    }
#endif
    if (coop_.role() == CoopSession::Role::None) return;
    if (!coop_.poll(g_world, g_content)) {
        // a client: the host left, or the room refused us
        char why[72];
        std::snprintf(why, sizeof why, "%s", coop_.why()[0] ? coop_.why() : "THE ROOM CLOSED");
        if (worldActive_ && (screen_ == Screen::Fight || screen_ == Screen::Pause || screen_ == Screen::Settings)) {
            hostLeft_ = true;
            finishContract();
            coop_.leave();
            coopClient_ = false;
            screen_ = Screen::PayStub;
            std::snprintf(coopMsg_, sizeof coopMsg_, "%s", why);
        } else if (screen_ != Screen::PayStub && screen_ != Screen::Requisition) {
            coopLeave(why);
        } else {
            coop_.leave();
        }
        return;
    }
    if (coop_.role() == CoopSession::Role::Host) coop_.lobbyBeacon(net::wireNowUs());
    if (coop_.started()) startWorld(coop_.startConfig(), coop_.seat(), true);
    if (coopClient_ && worldActive_) {
        if (screen_ == Screen::Fight || screen_ == Screen::Pause || screen_ == Screen::Settings)
            coop_.clientSend(botSeat_[localSeat_] ? bots_[localSeat_].think(g_world) : localInput());
        if (coop_.freshSnapshot()) viewEvents();
    }
    // --coop-start N: the host starts once N are seated
    if (args_.coopStart && coop_.role() == CoopSession::Role::Host && coop_.phase() == CoopSession::Phase::Lobby && screen_ == Screen::Lobby &&
        coop_.seated() >= args_.coopStart) {
        sim::WorldConfig cfg;
        if (coop_.start(cfg, u64(SDL_GetTicksNS() & 0xFFFFFFFF), g_content)) startWorld(cfg, 0, false);
    }
}

void Game::drawCoop() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    screenHeader("CO-OP", true);
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(72);
    TextStyle st;
    if (ui_.button("HOST", {x0, y0, L.px(240), L.px(64)}, Ui::kPrimary)) {
        browser_.stop();
        const CoopKit k = myKit();
        if (coop_.host(textf("heroes.%d.name", k.hero), k, pack_.contentHash())) {
            coopMsg_[0] = 0;
            toScreen(Screen::Lobby);
        } else {
            std::snprintf(coopMsg_, sizeof coopMsg_, "%s", coop_.why());
            openCoop();
        }
    }
    if (coopMsg_[0]) ui_.text(coopMsg_, x0, y0 + L.px(90), 13, kDangerHex, Align::Left);
    // the rooms heard
    ui_.text("ROOMS", x0, y0 + L.px(124), 13, kMuted, Align::Left);
    const int rooms = int(browser_.count());
    for (int i = 0; i < minv(rooms, 3); ++i) {
        const net::BeaconInfo& r = browser_.room(u32(i));
        char code[5], lab[48];
        net::roomCodeEncode(r.code, code);
        std::snprintf(lab, sizeof lab, "%s  %d/4", code, r.players);
        const bool can = r.compatible && r.state == net::kBeaconLobby && r.players < r.seats;
        ui_.opacity = can ? 1.0f : 0.4f;
        if (ui_.button(lab, {x0, y0 + L.px(140) + float(i) * L.px(58), L.px(240), L.px(50)}) && can) {
            if (!coopJoin(r.address)) std::snprintf(coopMsg_, sizeof coopMsg_, "%s", coop_.why());
        }
        ui_.opacity = 1;
    }
    if (rooms == 0) ui_.text("NONE HEARD YET", x0, y0 + L.px(156), 13, kWhite, Align::Left);
    // the code pad (TECH_SPEC 8.3: four symbols)
    const float px0 = x0 + L.px(280), ks = L.px(54), kg = L.px(8);
    char shown[12];
    std::snprintf(shown, sizeof shown, "%s%s", codeTyped_, codeLen_ < 4 ? "_" : "");
    st.cap = L.px(26);
    st.top = st.bottom = hexLinear(kAccent);
    font.draw(hudLines_, px0, y0 + L.px(30), st, shown);
    for (int i = 0; i < 16; ++i) {
        char key[2] = {net::kRoomAlphabet[i], 0};
        const Rect r{px0 + float(i % 8) * (ks + kg), y0 + L.px(50) + float(i / 8) * (ks + kg), ks, ks};
        if (ui_.button(key, r) && codeLen_ < 4) codeTyped_[codeLen_++] = key[0], codeTyped_[codeLen_] = 0;
    }
    const float by = y0 + L.px(50) + 2 * (ks + kg);
    if (ui_.button("DEL", {px0, by, L.px(120), L.px(52)}) && codeLen_ > 0) codeTyped_[--codeLen_] = 0;
    ui_.opacity = codeLen_ == 4 ? 1.0f : 0.4f;
    if (ui_.button("JOIN", {px0 + L.px(130), by, L.px(200), L.px(52)}, Ui::kPrimary) && codeLen_ == 4) {
        u16 low = 0;
        if (net::roomCodeDecode(codeTyped_, low)) {
#if SQ_WEB
            coopJoin(net::pageRoomAddress(low));
#else
            const net::BeaconInfo* heard = browser_.byCode(low);
            const u32 own = net::preferredLocalIPv4();
            if (!coopJoin(heard ? heard->address : (own ? net::roomCodeHost(low, own) : 0)))
                std::snprintf(coopMsg_, sizeof coopMsg_, "NO ROOM %s ON THIS NETWORK", codeTyped_);
#endif
        }
    }
    ui_.opacity = 1;
}

void Game::drawLobby() {
    const Layout& L = layout_;
    const VectorFont& font = renderer_.font();
    char title[24], code[5];
    net::roomCodeEncode(coop_.roomCode(), code);
    std::snprintf(title, sizeof title, "ROOM %s", coop_.role() == CoopSession::Role::Host || coop_.phase() != CoopSession::Phase::Joining ? code : "...");
    screenHeader(title, false);
    if (ui_.button("LEAVE", {float(L.w) - L.safe.right - L.px(130), L.top() + L.px(16), L.px(116), L.px(48)})) {
        coopLeave(nullptr);
        return;
    }
    const float x0 = L.safe.left + L.px(20), y0 = L.top() + L.px(72);
    const float sw = (float(L.w) - L.safe.right - L.px(20) - x0 - 3 * L.px(12)) / 4.0f, sh = L.px(150);
    TextStyle st;
    for (int s = 0; s < 4; ++s) {
        const CoopSeat& seat = coop_.seatInfo(s);
        const Rect r{x0 + float(s) * (sw + L.px(12)), y0, sw, sh};
        uiBatch_.rect(r.cx(), r.cy(), r.w, r.h, L.px(12), rgba(kInk, 210));
        char pn[4];
        std::snprintf(pn, sizeof pn, "P%d", s + 1);
        st.cap = L.px(20);
        st.top = st.bottom = seat_[s] * (seat.taken ? 1.6f : 0.4f);
        font.draw(hudLines_, r.x + L.px(14), r.y + L.px(34), st, pn);
        if (!seat.taken) {
            ui_.text("OPEN", r.x + L.px(14), r.y + L.px(64), 13, kMuted, Align::Left);
            continue;
        }
        char hn[24];
        upper(textf("heroes.%d.name", seat.kit.hero), hn, sizeof hn);
        st.cap = L.px(14);
        st.top = st.bottom = hexLinear(kWhite);
        font.draw(hudLines_, r.x + L.px(14), r.y + L.px(70), st, hn);
        ui_.text(s == coop_.seat() ? "YOU" : "", r.x + L.px(14), r.y + L.px(92), 12, kAccent, Align::Left);
        ui_.text(seat.ready || s == 0 ? "READY" : "NOT READY", r.x + L.px(14), r.y + sh - L.px(22), 13, seat.ready || s == 0 ? 0x5BE36A : kMuted,
                 Align::Left);
    }
    // the contract the host chose
    const ContractDef& k = g_content.contracts[clampv(coop_.contract(), 0, g_content.contractCount - 1)];
    char line[64];
    std::snprintf(line, sizeof line, "%s  %s  %s", k.id, contractWord(k), kRankWord[coop_.rank()]);
    st.cap = L.px(18);
    st.top = st.bottom = hexLinear(kAccent);
    font.draw(hudLines_, x0, y0 + sh + L.px(48), st, line);
    const float by = L.bottom() - L.px(16) - L.px(60);
    if (coop_.role() == CoopSession::Role::Host) {
        if (ui_.button("CONTRACT", {x0, by, L.px(200), L.px(60)})) {
            boardForCoop_ = true;
            toScreen(Screen::Board);
        }
        bool allReady = coop_.seated() >= 2;
        for (int s = 1; s < 4; ++s) allReady &= !coop_.seatInfo(s).taken || coop_.seatInfo(s).ready;
        ui_.opacity = allReady ? 1.0f : 0.4f;
        if (ui_.button("START", {float(L.w) - L.safe.right - L.px(20) - L.px(260), by, L.px(260), L.px(60)}, Ui::kPrimary) && allReady) {
            sim::WorldConfig cfg;
            if (coop_.start(cfg, u64(SDL_GetTicksNS() & 0xFFFFFFFF), g_content)) {
                mixer_.post(mixer_.eventIndex("ui_stamp"));
                startWorld(cfg, 0, false);
            }
        }
        ui_.opacity = 1;
    } else {
        bool ready = coop_.seatInfo(coop_.seat()).ready;
        if (ui_.toggle("READY", {float(L.w) - L.safe.right - L.px(20) - L.px(260), by, L.px(260), L.px(60)}, ready)) coop_.setReady(ready);
    }
}

}  // namespace sq
