#pragma once
// The band (AUDIO_DIRECTION 5, TECH_SPEC 7.1 and 7.4): LIGHTWELL's copy of RAVEFORM's step sequencer and synth voices (the
// PolyBLEP saws and squares, the state-variable filters, the tuned kick, clap, snare, six-square hats, shaker, the
// saw-and-square bass with its sub, the detuned pluck lead with a ping-pong delay, saw stabs, the four-note pad, the
// impact), with SQUADRANT's own: a free clock at each song's tempo, four intensity layers that change on a bar line (Idle,
// Work, Rush, Boss), each world's instruments (a song names its voices: a wah, a twang, a reed, glass, mallets, a siren, a
// tremolo, a muted piano, a throat; slap, sub, distorted and synth basses; bell, breathing, storm and drone pads; wood,
// anvil, scrap, toms, clicks, hammers, hand drums, a broken radio and rattles), the quadrant chord's four held notes, a
// Sweep's hit on the next sixteenth, and a Down's drums and bass alone. The songs are data: design/songs.json, made into
// src/audio/songs.inc by tools/audio/make_songs.py.
//
// The main thread sets the wanted state through atomics; render() runs on the audio thread (or the browser's frame):
// no allocation, lock or log there.

#include <atomic>

#include "core/types.h"

namespace sq::audio {

struct Song;

enum Layer : u8 { kIdle, kWork, kRush, kBoss };

class Band {
public:
    static int songCount();
    static const char* songName(int i);
    void init(int rate);
    // Main thread: the song (0 the theme, 1..10 a world's), its layer (on the next bar line), the local seat down, the
    // quadrants' held notes (each 0..1: off, or the drain left), a Sweep (the chord on the next sixteenth).
    void setSong(int song) { songWant_.store(song, std::memory_order_relaxed); }
    void setLayer(int layer) { layerWant_.store(layer, std::memory_order_relaxed); }
    void setDown(bool down) { down_.store(down, std::memory_order_relaxed); }
    void setQuadrant(int q, float level) { quadWant_[q & 3].store(level, std::memory_order_relaxed); }
    void sweep() { sweepWant_.fetch_add(1, std::memory_order_relaxed); }
    // The wanted song's key root (MIDI, octave 3) and the pitch ratio from E (pack S1's musical one-shots are in E minor)
    // to it, within half an octave.
    int keyRoot() const;
    float keyRatioFromE() const;
    // Audio thread: adds `frames` of stereo music and its reverb send.
    void render(float* music, float* send, int frames);
    int songNow() const { return songNow_.load(std::memory_order_relaxed); }
    int layerNow() const { return layerNow_.load(std::memory_order_relaxed); }

    enum Drum : u8 {
        kKick, kClap, kSnare, kHat, kOhat, kShaker, kImpact, kWood, kAnvil, kScrap, kTom, kClick, kHammer, kHand, kRadio,
        kRattle, kHeart, kTick, kDrums
    };

private:
    struct Biq {
        float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
        float tick(float x) {
            const float y = b0 * x + z1;
            z1 = b1 * x - a1 * y + z2;
            z2 = b2 * x - a2 * y;
            return y;
        }
    };
    struct Svf {  // the state-variable filter: low-pass out of tick(), band-pass (unity at its centre) in `bp`
        float ic1 = 0, ic2 = 0, a1 = 1, a2 = 0, a3 = 0, k = 1, bp = 0;
        void set(float fc, float q, float rate);
        float tick(float x) {
            const float v3 = x - ic2, v1 = a1 * ic1 + a2 * v3, v2 = ic2 + a2 * ic1 + a3 * v3;
            ic1 = 2 * v1 - ic1;
            ic2 = 2 * v2 - ic2;
            bp = v1 * k;
            return v2;
        }
    };
    struct Lead {
        bool on = false;
        u8 mode = 0;
        u32 age = 0, len = 0, rel = 240;
        float hz = 0, fromHz = 0, f = 0, vel = 0, gl = 1, gr = 1, amp = 0, sus = 0, decay = 0.16f;
        float ph[4] = {}, pe[4] = {};
        u32 noise = 1;
        Svf svf, svf2;
    };
    struct Bass {
        bool on = false;
        u8 mode = 0;
        u32 age = 0, len = 0;
        float hz = 0, vel = 0, amp = 0;
        float ph[3] = {};
        Svf svf;
    };
    struct Stab {
        bool on = false;
        u8 mode = 0;
        u32 age = 0, len = 0;
        int n = 0;
        float hz[4] = {}, vel = 0, gl = 1, gr = 1, amp = 0;
        float ph[8] = {};
        Svf svf;
    };
    struct Pad {
        bool on = false;
        u8 mode = 0;
        u32 age = 0, hold = 0;
        float hz[4] = {}, level = 0, amp = 0;
        float ph[2][8] = {};
        Svf svf[2], nf[2][4];  // nf: the storm's pitched noise
        Biq hp[2];
        u32 noise = 1;
    };
    struct Hit {
        u8 kind = kDrums;  // kDrums: free
        u32 age = 0;
        float vel = 0, ph[6] = {}, freq = 0, pan = 0;
        u32 noise = 1;
        Biq f1, f2;
        Svf s1;
    };
    struct Quad {
        float level = 0, target = 0, hz = 0, ph[2] = {};
    };
    void start(int song);
    void step(int st);
    void playLead(u8 mode, float midi, float vel, float steps);
    void playBass(u8 mode, float midi, float vel, float steps);
    void playStab(u8 mode, const u8* notes, int n, float vel);
    void playPad(u8 mode, const u8* notes, float level);
    Hit* hit(Drum kind, float vel);
    float stepSamples() const { return stepLen_; }
    float tone(Hit& h, float t, float dt, float& sendAmt, float& end);

    int rate_ = 48000;
    const Song* song_ = nullptr;
    std::atomic<int> songWant_{0}, layerWant_{kIdle}, sweepWant_{0};
    std::atomic<bool> down_{false};
    std::atomic<float> quadWant_[4] = {};
    std::atomic<int> songNow_{0}, layerNow_{kIdle};
    int songIdx_ = -1, layer_ = kIdle, sweepSeen_ = 0;
    bool sweepNext_ = false, downNow_ = false;
    float fade_ = 1;                // the song change's fade (out, then the new song in)
    double stepPos_ = 0;            // samples into the current sixteenth
    float stepLen_ = 6000;          // samples a sixteenth
    int stepIdx_ = -1, bar_ = 0;    // the sixteenth in the bar, the bars since the song began
    float swingDelay_ = 0;
    int swingPending_ = -1;
    float songT_ = 0;
    float lift_ = 1, liftTarget_ = 1;  // the music's level: higher in Idle (AUDIO_DIRECTION 2: -16 against -24)
    float trim_ = 1, idleGain_ = 1;    // the song's (design/songs.json `level`)

    Lead lead_[10];
    Bass bass_[3];
    Stab stab_[5];
    Pad pad_[3];
    Hit hits_[20];
    Quad quad_[4];
    u32 rng_ = 0x2468ACEu;
    float duck_ = 0, lastLeadHz_ = 0;
    u32 lastLeadAge_ = 0;
    // the lead's ping-pong delay (dotted eighths; longer feedback for the songs that ask)
    static constexpr int kDelayLen = 1 << 15;
    float delayL_[kDelayLen] = {}, delayR_[kDelayLen] = {};
    int delayPos_ = 0;
    Biq masterHp_[2];
    float sendHp_[2] = {}, sendLp_[2] = {}, sendX_[2] = {};
};

}  // namespace sq::audio
