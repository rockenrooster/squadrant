#pragma once
// The mixer (TECH_SPEC 7.2, 7.3; AUDIO_DIRECTION 2): sample voices playing design/audio.json's events, seven buses with
// their levels, the Big bus's duck on the guns and music, and a limiter last. The main thread posts events into a
// lock-free queue; the audio thread mixes. No allocation, lock or log on the audio thread.

#include <atomic>

#include "audio/band.h"
#include "core/types.h"

namespace sq::audio {

enum Bus : u8 { kOwnGun, kSquadGuns, kImpact, kFauna, kBig, kMusic, kInterface, kBusCount };

// The make-up gain before the limiter: AUDIO_DIRECTION 2 asks about -14 LUFS integrated over a fight; the bus levels of
// design/audio.json are relative (the Big bus at 0 dB) and the samples peak at -3 dBFS. Measured, not chosen
// (docs/PROGRESS.md, P6 and the music: --render-audio on worlds 1, 3 and 9). The band's levels include it
// (squadrant_headless --render-music, tools/audio/music_levels.py).
inline constexpr float kMakeupDb = 1.0f;

class Mixer {
public:
    static constexpr int kMaxVoices = 32, kQueue = 256, kMaxEvents = 256;
    void init(int sampleRate) {
        rate_ = sampleRate;
        reverbInit();
        band_.init(sampleRate);
    }
    // The band (band.h): its songs and layers, set from the main thread.
    Band& band() { return band_; }
    // The local seat down (AUDIO_DIRECTION 5): the master low-passed for that player.
    void setDown(bool down) { down_.store(down); }
    // The pack's "audio" and "snd" entries (tools/content.py); they must outlive the mixer.
    bool load(const void* audio, u32 audioSize, const void* snd, u32 sndSize);
    int rate() const { return rate_; }
    int eventIndex(const char* name) const;  // -1 if none
    bool isLoop(int ev) const;
    // Posts an event: pan -1..1, gain linear, the bus override for guns (own or squad), a one-pole low-pass (Hz, 0 none: the
    // squad's guns by distance, TECH_SPEC 7.3). Returns a handle for loops (0 none).
    u32 post(int ev, float pan = 0, float gain = 1, int busOverride = -1, float pitch = 1, float lowpassHz = 0);
    // The room (TECH_SPEC 7.3): the world's reverb from look.json (tail seconds, its colour as a low-pass, the send).
    void setRoom(float seconds, float lowpassHz, float send) {
        roomSeconds_.store(seconds), roomLowpass_.store(lowpassHz), roomSend_.store(send);
    }
    void stop(u32 handle);           // a loop's release
    void setVoiceLimit(int n) { voiceLimit_.store(n < 8 ? 8 : (n > kMaxVoices ? kMaxVoices : n)); }
    void setVolumes(float master, float effects, float music) {
        master_.store(master), effects_.store(effects), music_.store(music);
    }
    // Audio thread: never allocates, locks or logs.
    void mix(float* stereo, int frames);
    int activeVoices() const { return active_.load(); }
    // The share of mixed frames the limiter held more than 0.2 dB down (read after the mixing stopped: --render-audio).
    double limiterShare() const { return mixed_ ? double(limited_) / double(mixed_) : 0.0; }

private:
    struct Sample {
        char name[40];
        u32 first, length;
    };
    struct Layer {
        u16 firstFile, fileCount;
        float gainDb, delayMs, pitchLo, pitchHi, levelLo, levelHi;
    };
    struct Event {
        char name[32];
        u8 bus, priority, flags, layers;
        u16 minGapMs, maxPerFrame;
        Layer layer[3];
    };
    static_assert(sizeof(Layer) == 28, "the pack's layer");
    static_assert(sizeof(Event) == 124, "the pack's event");
    struct Cmd {
        u16 ev;
        u8 bus;
        u8 stop;
        float pan, gain, pitch;
        u32 handle;
        float lowpassHz;
    };
    struct Voice {
        bool on = false;
        const i16* data = nullptr;
        u32 length = 0;
        u64 pos = 0;      // 32.32 fixed
        u64 step = 0;
        float gl = 0, gr = 0;
        u8 bus = 0, priority = 0;
        bool loop = false, releasing = false;
        float fade = 1;
        u32 delay = 0;
        u32 handle = 0;
        float lpA = 1, lpZ = 0;  // the one-pole low-pass (1: open)
    };
    void start(const Cmd& c);
    int rate_ = 48000, srcRate_ = 32000;
    const Sample* samples_ = nullptr;
    int sampleCount_ = 0;
    const Event* events_ = nullptr;
    int eventCount_ = 0;
    const u16* files_ = nullptr;
    const i16* pcm_ = nullptr;
    u32 pcmCount_ = 0;
    float busGain_[kBusCount] = {};
    u64 mixed_ = 0, limited_ = 0;
    // the queue (one producer, one consumer)
    Cmd queue_[kQueue];
    std::atomic<u32> head_{0}, tail_{0};
    std::atomic<u32> nextHandle_{1};
    std::atomic<int> voiceLimit_{kMaxVoices};
    std::atomic<int> active_{0};
    std::atomic<float> master_{1.0f}, effects_{1.0f}, music_{1.0f};
    // the main thread's per-event rate limit
    double lastPost_[kMaxEvents] = {};
    // audio thread state
    Voice voices_[kMaxVoices];
    u16 rotation_[kMaxEvents][3] = {};
    u32 rng_ = 12345;
    float duck_ = 0, limGain_ = 1;
    float bus_[kBusCount][2 * 1024];
    // the band: its music and its reverb send, a chunk at a time; the down's low-pass (two one-poles, its corner gliding)
    Band band_;
    float bandOut_[2 * 1024] = {}, bandSend_[2 * 1024] = {};
    std::atomic<bool> down_{false};
    float downHz_ = 20000.0f, downZ_[2][2] = {};
    // The room: RAVEFORM's and LIGHTWELL's feedback delay network (8 lines, a Hadamard mix, a damping low-pass each).
    static constexpr int kLines = 8, kLineMem = 26000;  // (the lines' lengths at up to 96 kHz)
    float lineMem_[kLineMem] = {};
    float* line_[kLines] = {};
    int lineLen_[kLines] = {}, linePos_[kLines] = {};
    float lineLp_[kLines] = {};
    std::atomic<float> roomSeconds_{0.7f}, roomLowpass_{5000.0f}, roomSend_{0.0f};
    void reverbInit();
};

}  // namespace sq::audio
