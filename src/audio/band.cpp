#include "audio/band.h"

#include <cmath>
#include <cstring>

namespace sq::audio {

namespace {
// The voices a song names (design/songs.json; band.h's list).
enum LeadMode : u8 { kLSaw, kLSquare, kLWah, kLTwang, kLReed, kLGlass, kLMallet, kLSiren, kLSurf, kLPiano, kLThroat };
enum BassMode : u8 { kBSaw, kBSlap, kBSub, kBDist, kBSynth, kBRound };
enum StabMode : u8 { kSSaw, kSPiano, kSNeon, kSMallet };
enum PadMode : u8 { kPSaw, kPBell, kPBreath, kPStorm, kPDrone, kPOrgan };
}  // namespace

struct BassNote {
    int step, semi;
    float vel, len;  // velocity 0..1, length in sixteenths
};
struct ChordV {
    u8 bass;      // MIDI
    u8 pad[4];    // the pad's voicing
    u8 stab[3];   // the stab's triad
    u8 arp[16];   // the riff's sixteen steps
};
struct Song {
    const char* name;
    float bpm;
    int rootMidi, swingPct;  // the key's root (C3 48 .. B3 59); 50 straight
    float kickHz, kickDecay, kickDrive, kickClick;
    u8 riff, melody, melodyLayers;  // the riff's voice (Rush), the lead on top (Boss; the theme's riff), the layers it plays in
    u8 bass[2], stab[2], pad[2];    // [0] Idle and Work, [1] Rush and Boss
    u8 back, hat, perc[2];          // the backbeat's drum, the off-beat's, two percussion voices
    float delayFb, delayMix;        // the lead's ping-pong delay
    float trimDb, idleDb;           // the song's level, and Idle's lift over it (measured: tools/audio/music_levels.py)
    ChordV chords[4], boss[4];      // Idle, Work and Rush; the Boss section's
    const char *kick, *backPat, *hatOff, *hat16, *ohat, *perc0, *perc1, *stabPat, *riffGate;  // velocity ninths, '.' rest
    const char *rushKick, *rushBack;                                                         // "" for Work's
    const char *bossKick, *bossBack, *bossHat, *bossPerc, *bossStab;
    u8 mel[64];  // the melody: four bars of sixteenths, 0 a rest, 1 held, else a MIDI note
    BassNote pulse[8];
    int pulseN;
    BassNote groove[12];
    int grooveN;
    BassNote bossBass[12];
    int bossBassN;
};

namespace {

#include "audio/songs.inc"

constexpr float kTau = 6.28318530718f;
// The mix (RAVEFORM's patches.json, LIGHTWELL's Club take) and the new voices' levels and reverb sends.
// (the bass and kick below LIGHTWELL's, the pad above: a phone speaker plays little under 300 Hz)
constexpr float kMixLead = 0.38f, kMixBass = 0.52f, kMixStab = 0.75f, kMixPad = 0.62f, kMixQuad = 0.16f;
constexpr float kSendLead = 0.22f, kSendStab = 0.30f, kSendPad = 0.30f, kSendQuad = 0.35f;
constexpr float kDuckBass = 0.80f, kDuckPad = 0.55f, kDuckStab = 0.30f, kDuckLead = 0.22f, kDuckTau = 0.11f;
// The master: into the soft drive at half LIGHTWELL's level (it held every peak at the ceiling), then the band into the
// mixer; each song's trim and Idle lift (design/songs.json `level`) are measured by tools/audio/music_levels.py: a
// fight's layers near -24 LUFS in the mix, Idle (the breathers and the screens) near -16 (AUDIO_DIRECTION 2).
constexpr float kMasterDrive = 1.25f, kPre = 0.5f;
constexpr float kOut = 0.40f;
// a drum's level and reverb send, by Band::Drum
const float kDrumMix[Band::kDrums] = {0.52f, 0.95f, 0.40f, 0.11f, 0.13f, 0.07f, 0.70f, 0.30f, 0.22f,
                                      0.16f, 0.45f, 0.12f, 0.30f, 0.36f, 0.12f, 0.14f, 0.60f, 0.12f};
const float kDrumSend[Band::kDrums] = {0.00f, 0.22f, 0.25f, 0.00f, 0.05f, 0.00f, 0.20f, 0.15f, 0.35f,
                                       0.10f, 0.20f, 0.10f, 0.25f, 0.15f, 0.30f, 0.10f, 0.00f, 0.30f};
// a lead voice's gain against the saw pluck (by render: the same loudness for the same velocity)
const float kLeadGain[11] = {1.0f, 1.0f, 1.5f, 0.9f, 1.1f, 0.6f, 0.65f, 0.75f, 0.9f, 0.7f, 0.75f};

float midiToHz(float m) { return 440.0f * std::exp2((m - 69.0f) / 12.0f); }
float cents(float c) { return std::exp2(c / 1200.0f); }
float vel(const char* p, int st) {
    if (!p || !p[0]) return 0.0f;
    const char c = p[st & 15];
    return c >= '1' && c <= '9' ? float(c - '0') / 9.0f : 0.0f;
}
// sin(2 pi ph), ph in turns: a parabola refined (error under 0.1%)
inline float fsin(float ph) {
    const float x = ph - std::floor(ph + 0.5f);
    const float y = 8.0f * x * (1.0f - 2.0f * std::fabs(x));
    return 0.225f * (y * std::fabs(y) - y) + y;
}
inline void adv(float& ph, float d) {
    ph += d;
    ph -= std::floor(ph);
}
inline float noise(u32& s) {
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return float(i32(s)) / 2147483648.0f;
}
// PolyBLEP (RAVEFORM dsp.h): t the phase in [0, 1), dt its step.
inline float blep(float t, float dt) {
    if (t < dt) {
        const float x = t / dt;
        return x + x - x * x - 1.0f;
    }
    if (t > 1.0f - dt) {
        const float x = (t - 1.0f) / dt;
        return x * x + x + x + 1.0f;
    }
    return 0.0f;
}
inline float saw(float& ph, float dt) {
    const float y = 2.0f * ph - 1.0f - blep(ph, dt);
    ph += dt;
    ph -= std::floor(ph);
    return y;
}
inline float square(float& ph, float dt) {
    float t2 = ph + 0.5f;
    t2 -= std::floor(t2);
    const float y = (ph < 0.5f ? 1.0f : -1.0f) + blep(ph, dt) - blep(t2, dt);
    ph += dt;
    ph -= std::floor(ph);
    return y;
}
void setHp(float& b0, float& b1, float& b2, float& a1, float& a2, float fc, float rate) {
    const double w = 2.0 * 3.14159265358979 * fc / rate, c = std::cos(w), al = std::sin(w) / (2.0 * 0.70710678);
    const double a0 = 1.0 + al;
    b0 = float((1.0 + c) * 0.5 / a0);
    b1 = float(-(1.0 + c) / a0);
    b2 = b0;
    a1 = float(-2.0 * c / a0);
    a2 = float((1.0 - al) / a0);
}
void setLp(float& b0, float& b1, float& b2, float& a1, float& a2, float fc, float rate) {
    const double w = 2.0 * 3.14159265358979 * fc / rate, c = std::cos(w), al = std::sin(w) / (2.0 * 0.70710678);
    const double a0 = 1.0 + al;
    b0 = float((1.0 - c) * 0.5 / a0);
    b1 = float((1.0 - c) / a0);
    b2 = b0;
    a1 = float(-2.0 * c / a0);
    a2 = float((1.0 - al) / a0);
}
void setBp(float& b0, float& b1, float& b2, float& a1, float& a2, float fc, float q, float rate) {
    const double w = 2.0 * 3.14159265358979 * fc / rate, c = std::cos(w), al = std::sin(w) / (2.0 * q);
    const double a0 = 1.0 + al;
    b0 = float(al / a0);
    b1 = 0;
    b2 = float(-al / a0);
    a1 = float(-2.0 * c / a0);
    a2 = float((1.0 - al) / a0);
}
// the quadrant chord (AUDIO_DIRECTION 1): up, right, down, left = the root, the fourth, the fifth, the octave's second
constexpr int kQuadSemis[4] = {12, 17, 19, 26};
constexpr float kQuadPan[4] = {0.0f, 0.45f, 0.0f, -0.45f};

}  // namespace

int Band::songCount() { return kSongCount; }
const char* Band::songName(int i) { return kSongs[i < 0 ? 0 : i >= kSongCount ? kSongCount - 1 : i].name; }

int Band::keyRoot() const {
    const int s = songWant_.load(std::memory_order_relaxed);
    return kSongs[s < 0 ? 0 : s >= kSongCount ? kSongCount - 1 : s].rootMidi;
}

float Band::keyRatioFromE() const {
    int d = (keyRoot() - 52) % 12;  // E3
    if (d < 0) d += 12;
    if (d > 6) d -= 12;
    return std::exp2(float(d) / 12.0f);
}

void Band::Svf::set(float fc, float q, float rate) {
    const float hi = 0.45f * rate;
    fc = fc < 20.0f ? 20.0f : fc > hi ? hi : fc;
    const float g = std::tan(3.14159265f * fc / rate);
    k = 1.0f / q;
    a1 = 1.0f / (1.0f + g * (g + k));
    a2 = g * a1;
    a3 = g * a2;
}

void Band::init(int rate) {
    rate_ = rate;
    song_ = &kSongs[0];
    for (int c = 0; c < 2; ++c) {
        Biq& h = masterHp_[c];
        setHp(h.b0, h.b1, h.b2, h.a1, h.a2, 30.0f, float(rate));
    }
    songIdx_ = -1;
    fade_ = 0;
}

void Band::start(int song) {
    songIdx_ = song < 0 ? 0 : song >= kSongCount ? kSongCount - 1 : song;
    song_ = &kSongs[songIdx_];
    stepLen_ = float(rate_) * 60.0f / (song_->bpm * 4.0f);
    stepPos_ = stepLen_;  // the first sample plays the first sixteenth
    stepIdx_ = -1;
    bar_ = 0;
    swingPending_ = -1;
    songT_ = 0;
    layer_ = layerWant_.load(std::memory_order_relaxed) & 3;
    for (Lead& l : lead_) l.on = false;
    for (Bass& b : bass_) b.on = false;
    for (Stab& s : stab_) s.on = false;
    for (Pad& p : pad_) p.on = false;
    for (Hit& h : hits_) h.kind = kDrums;
    std::memset(delayL_, 0, sizeof delayL_);
    std::memset(delayR_, 0, sizeof delayR_);
    for (int q = 0; q < 4; ++q) quad_[q].hz = midiToHz(float(song_->rootMidi + kQuadSemis[q]));
    trim_ = std::pow(10.0f, song_->trimDb / 20.0f);
    idleGain_ = std::pow(10.0f, song_->idleDb / 20.0f);
    lift_ = layer_ == kIdle ? idleGain_ : 1.0f;
    lastLeadHz_ = 0;
    songNow_.store(songIdx_, std::memory_order_relaxed);
    layerNow_.store(layer_, std::memory_order_relaxed);
}

// ---- Voices ---------------------------------------------------------------------------------------------------------

void Band::playLead(u8 mode, float midi, float v, float steps) {
    // the legato voices (a reed, a siren, a throat) are one at a time: the last lets go as the next comes
    const bool mono = mode == kLReed || mode == kLSiren || mode == kLThroat;
    if (mono)
        for (Lead& l : lead_)
            if (l.on && l.mode == mode && l.len > l.age) l.len = l.age;
    Lead* pick = nullptr;
    for (Lead& l : lead_)
        if (!l.on) {
            pick = &l;
            break;
        }
    if (!pick) {
        pick = &lead_[0];
        for (Lead& l : lead_)
            if (l.age > pick->age) pick = &l;
    }
    Lead& l = *pick;
    l = Lead{};
    l.on = true;
    l.mode = mode;
    l.hz = l.f = midiToHz(midi);
    l.fromHz = mode == kLSiren && lastLeadHz_ > 0 && lastLeadAge_ < u32(rate_) ? lastLeadHz_ : l.hz;
    l.vel = v;
    const bool held = steps > 0;
    // decay and sustain a voice; a held note (a melody's) keeps more of its level
    static const float kDecay[11] = {0.16f, 0.15f, 0.22f, 0.35f, 1.0f, 0.9f, 0.45f, 0.8f, 0.5f, 0.5f, 1.2f};
    static const float kSus[11] = {0.0f, 0.0f, 0.15f, 0.1f, 0.8f, 0.0f, 0.0f, 0.7f, 0.35f, 0.0f, 0.8f};
    l.decay = kDecay[mode % 11];
    l.sus = kSus[mode % 11];
    if (held && (mode == kLSaw || mode == kLSquare || mode == kLWah || mode == kLTwang || mode == kLSurf)) l.sus = 0.5f, l.decay *= 2.0f;
    l.len = held ? u32(steps * stepLen_ * 0.95f) : u32(0.36f * float(rate_));
    l.rel = held || mono ? u32(0.08f * float(rate_)) : 240u;
    // RAVEFORM's slow pan on the lead (0.25 deep)
    const float pan = 0.25f * std::sin(kTau * 0.9f * songT_ * 0.25f);
    l.gl = 1.0f - pan;
    l.gr = 1.0f + pan;
    rng_ = rng_ * 1664525u + 1013904223u;
    l.ph[0] = mode == kLGlass || mode == kLMallet || mode == kLPiano ? 0.0f : float(rng_ >> 8) / 16777216.0f;
    l.ph[1] = mode == kLReed ? l.ph[0] + 0.32f - std::floor(l.ph[0] + 0.32f) : (mode == kLGlass || mode == kLMallet || mode == kLPiano ? 0.0f : 1.0f - l.ph[0]);
    l.noise = rng_ | 1u;
    lastLeadHz_ = l.hz;
    lastLeadAge_ = 0;
}

void Band::playBass(u8 mode, float midi, float v, float steps) {
    Bass* pick = &bass_[0];
    for (Bass& b : bass_)
        if (!b.on || b.age > pick->age) {
            pick = &b;
            if (!b.on) break;
        }
    Bass& b = *pick;
    b = Bass{};
    b.on = true;
    b.mode = mode;
    b.hz = midiToHz(midi);
    b.vel = v;
    b.len = u32(steps * stepLen_);
}

void Band::playStab(u8 mode, const u8* notes, int n, float v) {
    Stab* pick = &stab_[0];
    for (Stab& s : stab_)
        if (!s.on || s.age > pick->age) {
            pick = &s;
            if (!s.on) break;
        }
    Stab& s = *pick;
    s = Stab{};
    s.on = true;
    s.mode = mode;
    s.n = n > 4 ? 4 : n;
    for (int k = 0; k < s.n; ++k) s.hz[k] = midiToHz(float(notes[k]));
    s.vel = v;
    s.len = u32((mode == kSPiano ? 0.5f : mode == kSNeon ? 0.32f : 0.26f) * float(rate_));
    s.gl = 1.0f - 0.3f;
    s.gr = 1.0f + 0.3f;
}

void Band::playPad(u8 mode, const u8* notes, float level) {
    // The previous chord releases; the new one swells in and holds for the bar.
    for (Pad& p : pad_)
        if (p.on && p.hold > p.age) p.hold = p.age;
    Pad* pick = &pad_[0];
    for (Pad& p : pad_)
        if (!p.on || p.age > pick->age) {
            pick = &p;
            if (!p.on) break;
        }
    Pad& p = *pick;
    p = Pad{};
    p.on = true;
    p.mode = mode;
    for (int k = 0; k < 4; ++k) p.hz[k] = midiToHz(float(notes[k]));
    p.level = level;
    p.hold = u32(16.0f * stepLen_);
    rng_ = rng_ * 1664525u + 1013904223u;
    p.noise = rng_ | 1u;
    for (int ch = 0; ch < 2; ++ch) {
        setHp(p.hp[ch].b0, p.hp[ch].b1, p.hp[ch].b2, p.hp[ch].a1, p.hp[ch].a2, mode == kPDrone ? 60.0f : 220.0f, float(rate_));
        for (int k = 0; k < 8; ++k) {
            rng_ = rng_ * 1664525u + 1013904223u;
            p.ph[ch][k] = float(rng_ >> 8) / 16777216.0f;
        }
        for (int k = 0; k < 4; ++k) p.nf[ch][k].set(p.hz[k] * 2.0f * (ch ? 1.004f : 0.996f), 14.0f, float(rate_));
    }
}

Band::Hit* Band::hit(Drum kind, float v) {
    if (v <= 0 || kind >= kDrums) return nullptr;
    Hit* pick = nullptr;
    for (Hit& h : hits_)
        if (h.kind == kDrums) {
            pick = &h;
            break;
        }
    if (!pick) {
        pick = &hits_[0];
        for (Hit& h : hits_)
            if (h.age > pick->age) pick = &h;
    }
    Hit& h = *pick;
    h = Hit{};
    h.kind = kind;
    h.vel = v;
    rng_ = rng_ * 1664525u + 1013904223u;
    h.noise = rng_ | 1u;
    const float r = float(rate_), jitter = 1.0f + 0.04f * (float(rng_ >> 8) / 16777216.0f - 0.5f);
    switch (kind) {
        case kKick:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 1800.0f, r);
            setLp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 6000.0f, r);
            duck_ = 1.0f;
            break;
        case kClap:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 750.0f, r);
            setLp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 3600.0f, r);
            h.pan = 0.08f;
            break;
        case kSnare:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 1800.0f, r);
            setLp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 8500.0f, r);
            break;
        case kHat:
        case kOhat:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 6500.0f, r);
            setHp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 7000.0f, r);
            h.pan = kind == kOhat ? 0.2f : -0.25f;
            break;
        case kShaker:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 5000.0f, r);
            h.pan = 0.45f;
            break;
        case kImpact:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 140.0f, r);
            setLp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 650.0f, r);
            break;
        case kWood:  // a block: two modes and a knock; the louder, the higher block
            h.freq = (v > 0.7f ? 1180.0f : 860.0f) * jitter;
            setBp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, h.freq * 1.6f, 3.0f, r);
            h.pan = v > 0.7f ? 0.3f : -0.2f;
            break;
        case kAnvil:
            h.freq = 520.0f * jitter;
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 2500.0f, r);
            h.pan = -0.15f;
            break;
        case kScrap:
            h.freq = (1500.0f + 2200.0f * (float(rng_ >> 12 & 1023) / 1023.0f));
            setBp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, h.freq, 6.0f, r);
            setBp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, h.freq * 2.37f, 8.0f, r);
            h.pan = 0.35f;
            break;
        case kTom:  // the louder, the higher drum
            h.freq = (95.0f + 16.0f * v * 9.0f) * jitter;
            setLp(h.f2.b0, h.f2.b1, h.f2.b2, h.f2.a1, h.f2.a2, 3000.0f, r);
            h.pan = 0.35f - 0.7f * v;
            break;
        case kClick:
            h.freq = 3200.0f * jitter;
            h.pan = (rng_ >> 9 & 1) ? 0.4f : -0.4f;
            break;
        case kHammer:
            h.freq = 310.0f * jitter;
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 2000.0f, r);
            h.pan = 0.2f;
            break;
        case kHand:
            h.freq = (190.0f + 16.0f * v * 9.0f) * jitter;
            setBp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 1500.0f, 1.5f, r);
            h.pan = v > 0.7f ? -0.3f : 0.3f;
            break;
        case kRadio:
            h.s1.set(900.0f, 4.0f, r);
            h.pan = -0.4f;
            break;
        case kRattle:
            setHp(h.f1.b0, h.f1.b1, h.f1.b2, h.f1.a1, h.f1.a2, 3000.0f, r);
            h.pan = -0.3f;
            break;
        case kTick:
            h.freq = 2600.0f * jitter;
            h.pan = 0.3f;
            break;
        default: break;
    }
    return &h;
}

// ---- The sequencer --------------------------------------------------------------------------------------------------

void Band::step(int st) {
    const Song& s = *song_;
    const int L = layer_;
    const bool boss = L == kBoss, down = downNow_;
    const int hi = L >= kRush ? 1 : 0;
    const ChordV& c = boss ? s.boss[bar_ & 3] : s.chords[bar_ & 3];
    bool swept = false;
    if (sweepNext_) {
        // a Sweep (AUDIO_DIRECTION 5): every instrument on the quadrant chord, whatever it was doing
        sweepNext_ = false;
        swept = true;
        u8 q[4];
        for (int k = 0; k < 4; ++k) q[k] = u8(s.rootMidi + kQuadSemis[k]);
        int b = s.rootMidi - 12;
        if (b < 40) b += 12;
        playBass(s.bass[hi], float(b), 1.0f, 6.0f);
        hit(kKick, 1.0f);
        hit(kImpact, 0.8f);
        hit(kOhat, 0.9f);
        if (!down) {
            playStab(s.stab[hi], q, 4, 1.0f);
            playLead(s.melody, float(q[3] + 12), 1.0f, 6.0f);
            playPad(s.pad[hi], q, 1.0f);
        }
    }
    auto bassLine = [&](const BassNote* notes, int count) {
        for (int k = 0; k < count; ++k)
            if (notes[k].step == st) playBass(s.bass[hi], float(c.bass + notes[k].semi), notes[k].vel, notes[k].len);
    };
    if (!swept) {
        if (L == kIdle) bassLine(s.pulse, s.pulseN);
        else if (boss) bassLine(s.bossBass, s.bossBassN);
        else bassLine(s.groove, s.grooveN);
    }
    // the drums: none in Idle (unless down: drums and bass alone), Work's, Rush's doubled hats, the Boss's half-time
    if (L == kWork || L == kRush || (L == kIdle && down)) {
        const char* kp = L == kRush && s.rushKick[0] ? s.rushKick : s.kick;
        const char* bp = L == kRush && s.rushBack[0] ? s.rushBack : s.backPat;
        if (!swept) hit(kKick, vel(kp, st));
        hit(Drum(s.back), vel(bp, st));
        hit(Drum(s.hat), vel(s.hatOff, st));
        hit(Drum(s.perc[0]), vel(s.perc0, st));
        hit(Drum(s.perc[1]), vel(s.perc1, st));
        if (L == kRush) {
            hit(kHat, vel(s.hat16, st) * 0.8f);
            hit(kOhat, vel(s.ohat, st));
        }
    } else if (boss) {
        if (!swept) hit(kKick, vel(s.bossKick, st));
        hit(Drum(s.back), vel(s.bossBack, st));
        hit(Drum(s.hat), vel(s.bossHat, st));
        hit(Drum(s.perc[0]), vel(s.bossPerc, st));
    }
    if (down || swept) return;
    if (st == 0) playPad(s.pad[hi], c.pad, L == kIdle ? 0.9f : boss ? 0.85f : L == kRush ? 0.7f : 0.75f);
    if (L != kIdle) {
        const float sv = vel(boss ? s.bossStab : s.stabPat, st);
        if (sv > 0) playStab(s.stab[hi], c.stab, 3, sv);
    }
    if (L == kRush) {
        const float g = vel(s.riffGate, st);
        if (g > 0) playLead(s.riff, float(c.arp[st]), g, 0.0f);
    }
    if ((s.melodyLayers >> L) & 1) {
        const int at = (bar_ & 3) * 16 + st;
        const int m = s.mel[at];
        if (m >= 2) {
            int len = 1;
            while (at + len < 64 && s.mel[at + len] == 1) ++len;
            playLead(s.melody, float(m), st % 4 == 0 ? 0.95f : 0.8f, float(len));
        }
    }
}

// ---- Render -----------------------------------------------------------------------------------------------------------

void Band::render(float* music, float* send, int frames) {
    const float rate = float(rate_), dt = 1.0f / rate;
    const float duckMul = std::exp(-1.0f / (kDuckTau * rate));
    const float rA = cents(3.5f), rB = 1.0f / rA;  // the lead's two saws, 7 cents apart
    const float stabR = cents(4.5f), neonR = cents(12.0f), pR = cents(3.0f);
    const float liftK = 1.0f - std::exp(-1.0f / (1.5f * rate)), liftDownK = 1.0f - std::exp(-1.0f / (0.3f * rate));
    const float quadK = 1.0f - std::exp(-1.0f / (0.08f * rate));
    const int wantLayer = layerWant_.load(std::memory_order_relaxed) & 3;
    const float hpSend = std::exp(-kTau * 320.0f / rate), lpSend = 1.0f - std::exp(-kTau * 7000.0f / rate);
    const int want = clampv(songWant_.load(std::memory_order_relaxed), 0, kSongCount - 1);
    float quadT[4];
    for (int q = 0; q < 4; ++q) quadT[q] = quadWant_[q].load(std::memory_order_relaxed);
    for (int i = 0; i < frames; ++i) {
        // a song change: the band fades out, the new song starts on its first bar and fades in
        if (want != songIdx_) {
            fade_ -= dt / 0.35f;
            if (fade_ <= 0 || songIdx_ < 0) fade_ = 0, start(want);
        } else if (fade_ < 1) {
            fade_ = minv(1.0f, fade_ + dt / 0.25f);
        }
        const Song& s = *song_;
        // the clock: sixteenths at the song's tempo; swing delays the second and fourth of a beat
        stepPos_ += 1.0;
        if (stepPos_ >= double(stepLen_)) {
            stepPos_ -= double(stepLen_);
            if (swingPending_ >= 0) {
                const int st = swingPending_;
                swingPending_ = -1;
                step(st);
            }
            if (++stepIdx_ >= 16) stepIdx_ = 0, ++bar_;
            if (stepIdx_ == 0) {
                // a layer changes on a bar line; out of Idle only once its lift has come down (no burst of drums)
                const int want = layerWant_.load(std::memory_order_relaxed) & 3;
                if (want != layer_ && !(layer_ == kIdle && lift_ > 1.0f + 0.25f * (idleGain_ - 1.0f))) layer_ = want;
                layerNow_.store(layer_, std::memory_order_relaxed);
            }
            downNow_ = down_.load(std::memory_order_relaxed);
            const int sw = sweepWant_.load(std::memory_order_relaxed);
            if (sw != sweepSeen_) sweepSeen_ = sw, sweepNext_ = true;
            if ((stepIdx_ & 1) && s.swingPct > 50) {
                swingPending_ = stepIdx_;
                swingDelay_ = stepLen_ * float(s.swingPct - 50) / 50.0f;
            } else {
                step(stepIdx_);
            }
        }
        if (swingPending_ >= 0 && (swingDelay_ -= 1.0f) <= 0) {
            const int st = swingPending_;
            swingPending_ = -1;
            step(st);
        }
        songT_ += dt;
        ++lastLeadAge_;
        const bool ctl = (i & 15) == 0;  // envelopes and filters move every 16 samples
        duck_ *= duckMul;
        const float dBass = 1.0f - kDuckBass * duck_, dPad = 1.0f - kDuckPad * duck_, dStab = 1.0f - kDuckStab * duck_,
                    dLead = 1.0f - kDuckLead * duck_;
        float L = 0, R = 0, sL = 0, sR = 0, leadMono = 0;

        // The lead.
        for (Lead& l : lead_) {
            if (!l.on) continue;
            const float t = float(l.age) * dt;
            if (ctl) {
                float f = l.hz;
                switch (l.mode) {
                    case kLTwang: f *= std::exp2(-0.8f * std::exp(-t / 0.04f) / 12.0f); break;
                    case kLSiren: f = (l.hz + (l.fromHz - l.hz) * std::exp(-t / 0.06f)) * (1.0f + 0.0145f * fsin(6.0f * t) * minv(1.0f, t / 0.15f)); break;
                    case kLReed: f *= 1.0f + 0.008f * fsin(5.2f * t) * minv(1.0f, t / 0.25f); break;
                    case kLThroat: f *= 1.0f + 0.0105f * fsin(4.5f * t) * minv(1.0f, t / 0.3f); break;
                    default: break;
                }
                l.f = f;
                const float kt = std::sqrt(f / 440.0f);
                float att = 0.002f;
                switch (l.mode) {
                    case kLSaw: l.svf.set((750.0f + 3450.0f * std::exp(-t / 0.07f)) * kt, 2.2f, rate); break;
                    case kLSquare: l.svf.set((700.0f + 3100.0f * std::exp(-t / 0.06f)) * kt, 1.8f, rate); break;
                    case kLWah: l.svf.set(450.0f + 2400.0f * (1.0f - std::exp(-t / 0.025f)) * std::exp(-t / 0.18f), 5.0f, rate); break;
                    case kLTwang: l.svf.set(1200.0f + 5200.0f * std::exp(-t / 0.05f), 3.0f, rate); break;
                    case kLReed: l.svf.set(1400.0f, 1.2f, rate), att = 0.025f; break;
                    case kLGlass:
                        l.pe[0] = std::exp(-t / 0.9f), l.pe[1] = std::exp(-t / 0.5f), l.pe[2] = std::exp(-t / 0.35f), l.pe[3] = std::exp(-t / 0.15f);
                        att = 0.001f;
                        break;
                    case kLMallet:
                        l.pe[0] = std::exp(-t / 0.45f), l.pe[1] = std::exp(-t / 0.06f), l.pe[2] = std::exp(-t / 0.015f);
                        att = 0.0005f;
                        break;
                    case kLSiren: l.svf.set(2600.0f, 2.5f, rate), att = 0.01f; break;
                    case kLSurf: l.svf.set(3200.0f, 1.2f, rate); break;
                    case kLPiano:
                        l.svf.set(2400.0f * kt, 0.8f, rate);
                        l.pe[0] = std::exp(-t / 0.5f), l.pe[1] = std::exp(-t / 0.3f), l.pe[2] = std::exp(-t / 0.18f), l.pe[3] = std::exp(-t / 0.1f);
                        att = 0.001f;
                        break;
                    case kLThroat: {
                        const float v = 1.0f - std::exp(-t / 0.25f);
                        l.svf.set(560.0f + 200.0f * v, 6.0f, rate);
                        l.svf2.set(1000.0f + 250.0f * v, 7.0f, rate);
                        att = 0.04f;
                        break;
                    }
                    default: break;
                }
                l.amp = minv(1.0f, t / att) * (l.sus + (1.0f - l.sus) * std::exp(-t / l.decay));
                if (l.age > l.len) l.amp *= maxv(0.0f, 1.0f - float(l.age - l.len) / float(l.rel));
                if (l.mode == kLSurf) l.amp *= 1.0f - 0.55f * (0.5f + 0.5f * fsin(7.5f * t));  // the tremolo
            }
            const float d = l.f * dt;
            float y = 0;
            switch (l.mode) {
                case kLSaw: y = l.svf.tick(0.5f * (saw(l.ph[0], d * rA) + saw(l.ph[1], d * rB)) + 0.18f * square(l.ph[2], d * 0.5f)); break;
                case kLSquare: y = l.svf.tick(0.42f * (square(l.ph[0], d * rA) + square(l.ph[1], d * rB))); break;
                case kLWah: {
                    const float lp = l.svf.tick(0.6f * saw(l.ph[0], d) + 0.4f * square(l.ph[1], d * 1.003f));
                    y = l.svf.bp * 1.6f + 0.25f * lp;
                    break;
                }
                case kLTwang: y = l.svf.tick(0.7f * saw(l.ph[0], d) + 0.15f * square(l.ph[1], d * 2.0f)); break;
                case kLReed: {
                    const float x = 0.5f * (saw(l.ph[0], d) - saw(l.ph[1], d)) + 0.04f * noise(l.noise);
                    const float lp = l.svf.tick(x);
                    y = 0.4f * lp + 1.2f * l.svf.bp;
                    break;
                }
                case kLGlass:
                    y = fsin(l.ph[0]) * l.pe[0] + 0.35f * fsin(l.ph[1]) * l.pe[1] + 0.25f * fsin(l.ph[2]) * l.pe[2] + 0.12f * fsin(l.ph[3]) * l.pe[3];
                    adv(l.ph[0], d), adv(l.ph[1], d * 2.0f), adv(l.ph[2], d * 2.76f), adv(l.ph[3], d * 5.40f);
                    break;
                case kLMallet:
                    y = fsin(l.ph[0]) * l.pe[0] + 0.35f * fsin(l.ph[1]) * l.pe[1] + 0.12f * fsin(l.ph[2]) * l.pe[2];
                    adv(l.ph[0], d), adv(l.ph[1], d * 3.93f), adv(l.ph[2], d * 9.2f);
                    break;
                case kLSiren: y = l.svf.tick(0.7f * saw(l.ph[0], d) + 0.5f * saw(l.ph[1], d * 1.007f)); break;
                case kLSurf: y = l.svf.tick(0.5f * saw(l.ph[0], d) + 0.5f * square(l.ph[1], d)); break;
                case kLPiano: {
                    const float x = fsin(l.ph[0]) * l.pe[0] + 0.5f * fsin(l.ph[1]) * l.pe[1] + 0.25f * fsin(l.ph[2]) * l.pe[2] +
                                    0.12f * fsin(l.ph[3]) * l.pe[3] + 0.3f * noise(l.noise) * std::exp(-t / 0.003f);
                    adv(l.ph[0], d), adv(l.ph[1], d * 2.0f), adv(l.ph[2], d * 3.0f), adv(l.ph[3], d * 4.01f);
                    y = l.svf.tick(x);
                    break;
                }
                case kLThroat: {
                    const float x = saw(l.ph[0], d);
                    const float lp = l.svf.tick(x);
                    const float a = l.svf.bp;
                    l.svf2.tick(x);
                    y = (a + 0.7f * l.svf2.bp) * 1.5f + 0.2f * lp;
                    break;
                }
                default: break;
            }
            y *= l.amp * l.vel * kMixLead * kLeadGain[l.mode % 11] * dLead;
            L += y * l.gl;
            R += y * l.gr;
            leadMono += y;
            sL += y * l.gl * kSendLead;
            sR += y * l.gr * kSendLead;
            if (++l.age > l.len + l.rel) l.on = false;
        }
        // The lead's ping-pong delay, dotted eighths.
        {
            const int delaySamples = minv(kDelayLen - 1, maxv(1, int(3.0f * stepLen_)));
            const int rp = (delayPos_ - delaySamples) & (kDelayLen - 1);
            const float yl = delayL_[rp], yr = delayR_[rp];
            delayL_[delayPos_] = leadMono + yr * s.delayFb;
            delayR_[delayPos_] = yl * s.delayFb;
            delayPos_ = (delayPos_ + 1) & (kDelayLen - 1);
            L += yl * s.delayMix * 2.0f;
            R += yr * s.delayMix * 2.0f;
        }
        // The bass.
        float bassSum = 0;
        for (Bass& b : bass_) {
            if (!b.on) continue;
            const float t = float(b.age) * dt;
            if (ctl) {
                float decay = 0.22f, att = 0.003f;
                switch (b.mode) {
                    case kBSaw: b.svf.set(450.0f + 1950.0f * std::exp(-t / 0.09f), 0.8f, rate); break;
                    case kBSlap: b.svf.set(300.0f + 5000.0f * std::exp(-t / 0.03f), 1.6f, rate), decay = 0.2f, att = 0.001f; break;
                    case kBSub: decay = 0.6f, att = 0.006f; break;
                    case kBDist: b.svf.set(500.0f + 1800.0f * std::exp(-t / 0.07f), 1.4f, rate), decay = 0.3f; break;
                    case kBSynth: b.svf.set(250.0f + 2200.0f * std::exp(-t / 0.12f), 3.2f, rate), decay = 0.25f; break;
                    case kBRound: b.svf.set(900.0f + 500.0f * std::exp(-t / 0.05f), 0.7f, rate), decay = 0.45f; break;
                    default: break;
                }
                b.amp = minv(1.0f, t / att) * std::exp(-t / decay);
                if (b.age > b.len) b.amp *= std::exp(-float(b.age - b.len) * dt / 0.03f);
            }
            const float d = b.hz * dt;
            float y = 0;
            switch (b.mode) {
                case kBSaw: y = std::tanh(1.5f * b.svf.tick(0.5f * saw(b.ph[0], d) + 0.5f * square(b.ph[1], d))) + 0.22f * fsin(b.ph[2]); break;
                case kBSlap: {
                    const float pop = noise(rng_) * std::exp(-t / 0.004f) * 0.3f;
                    y = std::tanh(2.0f * b.svf.tick(0.5f * square(b.ph[0], d) + 0.5f * saw(b.ph[1], d) + pop)) + 0.25f * fsin(b.ph[2]);
                    break;
                }
                case kBSub: {
                    const float x = fsin(b.ph[0]) + 0.25f * fsin(2.0f * b.ph[0]);
                    adv(b.ph[0], d);
                    y = std::tanh(1.4f * x);
                    break;
                }
                case kBDist: y = 0.6f * std::tanh(4.0f * b.svf.tick(saw(b.ph[0], d) + saw(b.ph[1], d * 1.01f))) + 0.2f * fsin(b.ph[2]); break;
                case kBSynth: y = std::tanh(1.6f * b.svf.tick(square(b.ph[0], d))) + 0.2f * fsin(b.ph[2]); break;
                case kBRound: y = b.svf.tick(square(b.ph[0], d)) * 0.9f + 0.3f * fsin(b.ph[2]); break;
                default: break;
            }
            adv(b.ph[2], d * 0.5f);
            bassSum += y * b.amp * b.vel;
            if (++b.age > b.len + u32(0.15f * rate)) b.on = false;
        }
        bassSum *= kMixBass * dBass;
        L += bassSum;
        R += bassSum;
        // The stabs.
        for (Stab& st : stab_) {
            if (!st.on) continue;
            const float t = float(st.age) * dt;
            if (ctl) {
                switch (st.mode) {
                    case kSSaw: st.svf.set(900.0f + 2700.0f * std::exp(-t / 0.055f), 1.5f, rate), st.amp = std::exp(-t / 0.11f); break;
                    case kSPiano: st.svf.set(2000.0f, 0.8f, rate), st.amp = std::exp(-t / 0.35f); break;
                    case kSNeon: st.svf.set(1800.0f + 3200.0f * std::exp(-t / 0.12f), 1.2f, rate), st.amp = std::exp(-t / 0.25f); break;
                    case kSMallet: st.amp = std::exp(-t / 0.4f); break;
                    default: break;
                }
                st.amp *= minv(1.0f, t / 0.002f);
                if (st.age > st.len) {
                    const float r = maxv(0.0f, 1.0f - float(st.age - st.len) / (0.25f * rate));
                    st.amp *= r * r;
                }
            }
            float x = 0;
            switch (st.mode) {
                case kSSaw:
                    for (int k = 0; k < st.n; ++k) x += saw(st.ph[k * 2], st.hz[k] * stabR * dt) + saw(st.ph[k * 2 + 1], st.hz[k] / stabR * dt);
                    x = st.svf.tick(x * (0.5f / float(st.n)));
                    break;
                case kSPiano:
                    for (int k = 0; k < st.n; ++k) {
                        const float p = st.ph[k * 2];
                        x += fsin(p) + 0.45f * fsin(2.0f * p) * std::exp(-t / 0.2f) + 0.2f * fsin(3.0f * p) * std::exp(-t / 0.12f);
                        adv(st.ph[k * 2], st.hz[k] * dt);
                    }
                    x = st.svf.tick(x * (0.6f / float(st.n)) + 0.15f * noise(rng_) * std::exp(-t / 0.003f));
                    break;
                case kSNeon:
                    for (int k = 0; k < st.n; ++k) x += square(st.ph[k * 2], st.hz[k] * neonR * dt) + square(st.ph[k * 2 + 1], st.hz[k] / neonR * dt);
                    x = st.svf.tick(x * (0.4f / float(st.n)));
                    break;
                case kSMallet:
                    for (int k = 0; k < st.n; ++k) {
                        const float p = st.ph[k * 2];
                        x += fsin(p) + 0.3f * fsin(3.93f * p) * std::exp(-t / 0.05f);
                        adv(st.ph[k * 2], st.hz[k] * dt);
                    }
                    x *= 0.6f / float(st.n);
                    break;
                default: break;
            }
            const float y = x * st.amp * st.vel * kMixStab * dStab;
            L += y * st.gl;
            R += y * st.gr;
            sL += y * st.gl * kSendStab;
            sR += y * st.gr * kSendStab;
            if (++st.age > st.len + u32(0.25f * rate)) st.on = false;
        }
        // The pad.
        {
            const float lfo = std::sin(kTau * 0.125f * songT_);
            for (Pad& p : pad_) {
                if (!p.on) continue;
                const float t = float(p.age) * dt;
                if (ctl) {
                    float fc = 950.0f + 650.0f * lfo, q = 0.9f;
                    if (p.mode == kPBreath) fc = 600.0f + 300.0f * lfo;
                    else if (p.mode == kPDrone) fc = 700.0f + 150.0f * lfo, q = 4.0f;
                    else if (p.mode == kPStorm) fc = 400.0f + 300.0f * std::sin(kTau * 0.07f * songT_);
                    for (int ch = 0; ch < 2; ++ch) p.svf[ch].set(fc, q, rate);
                    p.amp = minv(1.0f, t / (p.mode == kPStorm ? 0.8f : p.mode == kPOrgan ? 0.03f : 0.35f));
                    if (p.age > p.hold) p.amp *= std::exp(-float(p.age - p.hold) * dt / 0.25f);
                    if (p.mode == kPBreath) p.amp *= 0.65f + 0.35f * std::sin(kTau * 0.22f * songT_);
                    if (p.mode == kPStorm) p.amp *= 0.7f + 0.3f * std::sin(kTau * 0.11f * songT_ + 1.3f);  // the gusts
                }
                for (int ch = 0; ch < 2; ++ch) {
                    const float up = ch == 0 ? pR : 1.0f / pR;
                    float x = 0;
                    switch (p.mode) {
                        case kPSaw:
                        case kPBreath:
                            for (int k = 0; k < 4; ++k) x += saw(p.ph[ch][k * 2], p.hz[k] * up * dt) + saw(p.ph[ch][k * 2 + 1], p.hz[k] / up * dt);
                            x = p.svf[ch].tick(x * 0.125f);
                            if (p.mode == kPBreath) x += 0.12f * p.svf[ch].bp * noise(p.noise);
                            break;
                        case kPBell: {
                            // FM bells: a carrier and a modulator at 3.5 times, the index falling as the chord holds
                            const float index = 0.4f + 1.6f * std::exp(-t / 1.2f);
                            for (int k = 0; k < 4; ++k) {
                                const float m = fsin(p.ph[ch][k * 2 + 1]) * index;
                                x += fsin(p.ph[ch][k * 2] + m * 0.159f);
                                adv(p.ph[ch][k * 2], p.hz[k] * up * dt);
                                adv(p.ph[ch][k * 2 + 1], p.hz[k] * 3.5f * dt);
                            }
                            x *= 0.22f;
                            break;
                        }
                        case kPStorm: {
                            const float n = noise(p.noise);
                            for (int k = 0; k < 4; ++k) {
                                p.nf[ch][k].tick(n);
                                x += p.nf[ch][k].bp;
                            }
                            x = x * 2.4f + p.svf[ch].tick(n) * 0.6f;
                            break;
                        }
                        case kPDrone: {
                            const float vib = 1.0f + 0.004f * std::sin(kTau * 0.3f * songT_ + float(ch));
                            x = saw(p.ph[ch][0], p.hz[0] * 0.5f * up * vib * dt) + saw(p.ph[ch][1], p.hz[0] * 0.75f / up * dt) +
                                0.6f * saw(p.ph[ch][2], p.hz[1] * vib * dt);
                            const float lp = p.svf[ch].tick(x * 0.3f);
                            x = p.svf[ch].bp * 1.4f + lp * 0.5f;
                            break;
                        }
                        case kPOrgan: {
                            const float vib = 1.0f + 0.0025f * std::sin(kTau * 6.0f * songT_);
                            for (int k = 0; k < 4; ++k) {
                                const float ph = p.ph[ch][k * 2];
                                x += fsin(ph) + 0.5f * fsin(2.0f * ph) + 0.25f * fsin(3.0f * ph);
                                adv(p.ph[ch][k * 2], p.hz[k] * up * vib * dt);
                            }
                            x *= 0.12f;
                            break;
                        }
                        default: break;
                    }
                    const float y = p.hp[ch].tick(x) * p.amp * p.level * kMixPad * dPad;
                    (ch == 0 ? L : R) += y;
                    (ch == 0 ? sL : sR) += y * kSendPad;
                }
                if (++p.age > p.hold + u32(2.0f * rate)) p.on = false;
            }
        }
        // The quadrant chord's held notes: a level that follows the drain (TECH_SPEC 7.4).
        for (int q = 0; q < 4; ++q) {
            Quad& v = quad_[q];
            v.level += ((downNow_ ? 0.0f : quadT[q]) - v.level) * quadK;
            if (v.level < 1e-4f) continue;
            const float y = (fsin(v.ph[0]) + 0.3f * fsin(v.ph[1])) * v.level * kMixQuad;
            adv(v.ph[0], v.hz * dt), adv(v.ph[1], v.hz * 2.0f * dt);
            L += y * (1.0f - kQuadPan[q]);
            R += y * (1.0f + kQuadPan[q]);
            sL += y * kSendQuad;
            sR += y * kSendQuad;
        }
        // Drums and hits.
        for (Hit& h : hits_) {
            if (h.kind == kDrums) continue;
            const float t = float(h.age) * dt;
            float sendAmt = kDrumSend[h.kind], end = 0.5f;
            const float y = tone(h, t, dt, sendAmt, end) * h.vel * kDrumMix[h.kind];
            L += y * (1.0f - h.pan);
            R += y * (1.0f + h.pan);
            sL += y * sendAmt;
            sR += y * sendAmt;
            if (t > end) h.kind = kDrums;
            ++h.age;
        }
        // The master: 30 Hz high-pass, the soft drive, the level (Idle lifted), the song change's fade.
        // Idle's lift: up slowly once Idle plays, down quickly as soon as another layer is asked for (before its bar line)
        liftTarget_ = layer_ == kIdle && wantLayer == kIdle && !downNow_ ? idleGain_ : 1.0f;
        lift_ += (liftTarget_ - lift_) * (liftTarget_ > lift_ ? liftK : liftDownK);
        const float g = kOut * trim_ * lift_ * fade_;
        for (int ch = 0; ch < 2; ++ch) {
            const float x = std::tanh(kMasterDrive * kPre * masterHp_[ch].tick(ch == 0 ? L : R)) * g;
            music[i * 2 + ch] += x;
            // the reverb's send, band-limited 320 Hz to 7 kHz
            const float in = (ch == 0 ? sL : sR) * g;
            sendHp_[ch] = hpSend * (sendHp_[ch] + in - sendX_[ch]);
            sendX_[ch] = in;
            sendLp_[ch] += (sendHp_[ch] - sendLp_[ch]) * lpSend;
            send[i * 2 + ch] += sendLp_[ch];
        }
    }
}

float Band::tone(Hit& h, float t, float dt, float& sendAmt, float& end) {
    const Song& s = *song_;
    float y = 0;
    switch (h.kind) {
        case kKick: {
            const float f = s.kickHz + 240.0f * std::exp(-t / 0.018f) + 30.0f * std::exp(-t / 0.1f);
            const float body = fsin(h.ph[0]) * minv(1.0f, t / 0.0015f) * std::exp(-t / s.kickDecay);
            adv(h.ph[0], f * dt);
            const float click = h.f2.tick(h.f1.tick(noise(h.noise))) * s.kickClick * std::exp(-t / 0.005f);
            y = std::tanh(s.kickDrive * (body + click));
            end = maxv(0.6f, s.kickDecay * 6.0f);
            break;
        }
        case kClap: {
            const float n = h.f2.tick(h.f1.tick(noise(h.noise)));
            float env = 0;
            if (t < 0.026f) env = std::exp(-std::fmod(t, 0.01f) / 0.003f);
            if (t >= 0.02f) env = maxv(env, std::exp(-(t - 0.02f) / 0.085f));
            y = n * env * 1.6f;
            end = 0.45f;
            break;
        }
        case kSnare:
            y = fsin(h.ph[0]) * std::exp(-t / 0.07f) * 0.6f + h.f2.tick(h.f1.tick(noise(h.noise))) * std::exp(-t / 0.09f);
            adv(h.ph[0], (185.0f + 140.0f * std::exp(-t / 0.03f)) * dt);
            end = 0.4f;
            break;
        case kHat:
        case kOhat: {
            static const float kF[6] = {3136.0f, 4410.0f, 5274.0f, 6211.0f, 7102.0f, 8372.0f};
            float sq = 0;
            for (int k = 0; k < 6; ++k) {
                adv(h.ph[k], kF[k] * dt);
                sq += h.ph[k] < 0.5f ? 1.0f : -1.0f;
            }
            const bool open = h.kind == kOhat;
            const float x = 0.6f * h.f1.tick(sq * (1.0f / 6.0f)) + 0.4f * h.f2.tick(noise(h.noise));
            y = x * std::exp(-t / (open ? 0.17f : 0.03f)) * 2.2f;
            end = open ? 0.7f : 0.15f;
            break;
        }
        case kShaker:
            y = h.f1.tick(noise(h.noise)) * minv(1.0f, t / 0.004f) * std::exp(-t / 0.03f) * 2.0f;
            end = 0.15f;
            break;
        case kImpact:
            y = fsin(h.ph[0]) * std::exp(-t / 0.7f) + h.f2.tick(h.f1.tick(noise(h.noise))) * 0.6f * std::exp(-t / 0.35f);
            adv(h.ph[0], (38.0f + 82.0f * std::exp(-t / 0.08f)) * dt);
            end = 2.5f;
            break;
        case kWood:
            y = fsin(h.ph[0]) * std::exp(-t / 0.035f) + 0.5f * fsin(h.ph[1]) * std::exp(-t / 0.02f) +
                h.f1.tick(noise(h.noise)) * std::exp(-t / 0.002f);
            adv(h.ph[0], h.freq * dt), adv(h.ph[1], h.freq * 1.5f * dt);
            end = 0.2f;
            break;
        case kAnvil: {
            static const float kR[4] = {1.0f, 2.76f, 5.40f, 8.93f}, kA[4] = {1.0f, 0.6f, 0.4f, 0.25f}, kD[4] = {0.6f, 0.35f, 0.2f, 0.1f};
            for (int k = 0; k < 4; ++k) {
                y += kA[k] * fsin(h.ph[k]) * std::exp(-t / kD[k]);
                adv(h.ph[k], h.freq * kR[k] * dt);
            }
            y = y * 0.45f + h.f1.tick(noise(h.noise)) * std::exp(-t / 0.004f) * 0.8f;
            end = 2.0f;
            break;
        }
        case kScrap:
            y = (h.f1.tick(noise(h.noise)) + 0.7f * h.f2.tick(noise(h.noise))) * std::exp(-t / 0.06f) * 3.0f;
            end = 0.3f;
            break;
        case kTom:
            y = fsin(h.ph[0]) * std::exp(-t / 0.28f) + h.f2.tick(noise(h.noise)) * 0.4f * std::exp(-t / 0.005f);
            adv(h.ph[0], h.freq * (1.0f + 0.6f * std::exp(-t / 0.03f)) * dt);
            end = 1.2f;
            break;
        case kClick:
            y = fsin(h.ph[0]) * std::exp(-t / 0.004f) + noise(h.noise) * std::exp(-t / 0.001f) * 0.5f;
            adv(h.ph[0], h.freq * dt);
            end = 0.05f;
            break;
        case kHammer: {
            static const float kR[4] = {1.0f, 1.48f, 2.11f, 2.95f}, kD[4] = {0.22f, 0.15f, 0.1f, 0.06f};
            for (int k = 0; k < 4; ++k) {
                y += fsin(h.ph[k]) * std::exp(-t / kD[k]) * (1.0f - 0.18f * float(k));
                adv(h.ph[k], h.freq * kR[k] * dt);
            }
            y = std::tanh(1.6f * (y * 0.5f + h.f1.tick(noise(h.noise)) * std::exp(-t / 0.01f)));
            end = 1.0f;
            break;
        }
        case kHand:
            y = fsin(h.ph[0]) * std::exp(-t / 0.18f) + h.f1.tick(noise(h.noise)) * std::exp(-t / 0.012f) * 1.2f;
            adv(h.ph[0], h.freq * (1.0f + 0.25f * std::exp(-t / 0.015f)) * dt);
            end = 0.8f;
            break;
        case kRadio: {
            // a broken radio: noise through a swept band-pass, sampled and held, fluttering
            if (int(h.age) % 16 == 0) h.s1.set(900.0f + 1700.0f * minv(1.0f, t / 0.12f), 4.0f, 1.0f / dt);
            if (int(h.age) % 6 == 0) h.ph[0] = noise(h.noise);
            h.s1.tick(h.ph[0]);
            const float flutter = fsin(30.0f * t) > -0.2f ? 1.0f : 0.2f;
            y = h.s1.bp * 2.5f * flutter * std::exp(-t / 0.07f);
            end = 0.35f;
            break;
        }
        case kRattle: {
            static const float kAmp[6] = {1.0f, 0.78f, 0.61f, 0.47f, 0.37f, 0.29f};  // six shakes, each 0.78 of the last
            float env = 0;
            for (int k = 0; k < 6; ++k) {
                const float tk = t - 0.015f * float(k);
                if (tk >= 0) env += kAmp[k] * std::exp(-tk / 0.004f);
            }
            y = h.f1.tick(noise(h.noise)) * env * 2.0f;
            end = 0.2f;
            break;
        }
        case kHeart:
            y = fsin(h.ph[0]) * std::exp(-t / 0.12f) * 0.6f;
            adv(h.ph[0], (38.0f + 50.0f * std::exp(-t / 0.03f)) * dt);
            end = 0.4f;
            break;
        case kTick:
            y = fsin(h.ph[0]) * std::exp(-t / 0.05f) + 0.4f * fsin(h.ph[1]) * std::exp(-t / 0.02f);
            adv(h.ph[0], h.freq * dt), adv(h.ph[1], h.freq * 2.01f * dt);
            end = 0.3f;
            break;
        default: break;
    }
    (void)sendAmt;
    return y;
}

}  // namespace sq::audio
