#include "audio/mixer.h"

#include <chrono>
#include <cmath>
#include <cstring>

namespace sq::audio {

namespace {
// The make-up gain before the limiter: AUDIO_DIRECTION 2 asks about -14 LUFS integrated over a fight; the bus levels of
// design/audio.json are relative (the Big bus at 0 dB) and the samples peak at -3 dBFS, which left a scripted fight at
// -27 to -21 LUFS. Measured, not chosen (docs/PROGRESS.md, P6: --render-audio on three worlds).
constexpr float kMakeupDb = 1.5f;
}  // namespace

namespace {
float dbToGain(float db) { return std::pow(10.0f, db / 20.0f); }
}  // namespace

bool Mixer::load(const void* audio, u32 audioSize, const void* snd, u32 sndSize) {
    const u8* p = static_cast<const u8*>(audio);
    if (!p || audioSize < 44 || std::memcmp(p, "SQAU", 4) != 0) return false;
    u32 ns = 0, ne = 0, nf = 0;
    std::memcpy(&ns, p + 4, 4);
    std::memcpy(&ne, p + 8, 4);
    std::memcpy(&nf, p + 12, 4);
    float db[7];
    std::memcpy(db, p + 16, sizeof db);
    const u64 need = 44 + u64(ns) * sizeof(Sample) + u64(ne) * sizeof(Event) + u64(nf) * 2;
    if (need > audioSize || ne > u32(kMaxEvents)) return false;
    samples_ = reinterpret_cast<const Sample*>(p + 44);
    events_ = reinterpret_cast<const Event*>(p + 44 + ns * sizeof(Sample));
    files_ = reinterpret_cast<const u16*>(p + 44 + ns * sizeof(Sample) + ne * sizeof(Event));
    sampleCount_ = int(ns);
    eventCount_ = int(ne);
    pcm_ = static_cast<const i16*>(snd);
    pcmCount_ = sndSize / 2;
    for (u32 i = 0; i < ns; ++i)
        if (u64(samples_[i].first) + samples_[i].length > pcmCount_) return false;
    for (u32 i = 0; i < nf; ++i)
        if (files_[i] >= ns) return false;
    // AUDIO_DIRECTION 2's bus levels are loudness targets; the samples are normalised near full scale, so the gain is the
    // level relative to the loudest bus (Big).
    for (int b = 0; b < kBusCount; ++b) busGain_[b] = dbToGain(db[b] - db[kBig]) * 0.9f;
    srcRate_ = 32000;
    return true;
}

int Mixer::eventIndex(const char* name) const {
    int lo = 0, hi = eventCount_ - 1;
    while (lo <= hi) {
        const int mid = (lo + hi) / 2;
        const int c = std::strncmp(events_[mid].name, name, sizeof events_[mid].name);
        if (c == 0) return mid;
        if (c < 0) lo = mid + 1;
        else hi = mid - 1;
    }
    return -1;
}

bool Mixer::isLoop(int ev) const { return ev >= 0 && ev < eventCount_ && (events_[ev].flags & 1); }

u32 Mixer::post(int ev, float pan, float gain, int busOverride, float pitch) {
    if (ev < 0 || ev >= eventCount_) return 0;
    const Event& e = events_[ev];
    const double now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    if (e.minGapMs > 0 && now - lastPost_[ev] < e.minGapMs * 0.001) return 0;
    lastPost_[ev] = now;
    const u32 h = head_.load(std::memory_order_relaxed);
    if (h - tail_.load(std::memory_order_acquire) >= kQueue) return 0;
    const u32 handle = (e.flags & 1) ? nextHandle_.fetch_add(1) : 0;
    queue_[h % kQueue] = {u16(ev), u8(busOverride >= 0 ? busOverride : 255), 0, pan, gain, pitch, handle};
    head_.store(h + 1, std::memory_order_release);
    return handle;
}

void Mixer::stop(u32 handle) {
    if (!handle) return;
    const u32 h = head_.load(std::memory_order_relaxed);
    if (h - tail_.load(std::memory_order_acquire) >= kQueue) return;
    queue_[h % kQueue] = {0, 0, 1, 0, 0, 0, handle};
    head_.store(h + 1, std::memory_order_release);
}

void Mixer::start(const Cmd& c) {
    const Event& e = events_[c.ev];
    int bus = e.bus;
    if (bus == kOwnGun && c.bus != 255) bus = c.bus;  // a gun event is the own gun or the squad's
    const float pan = c.pan < -1 ? -1 : (c.pan > 1 ? 1 : c.pan);
    for (int li = 0; li < e.layers; ++li) {
        const Layer& L = e.layer[li];
        if (L.fileCount == 0) continue;
        u16& rot = rotation_[c.ev][li];
        const int file = files_[L.firstFile + rot % L.fileCount];
        rot = u16(rot + 1);
        const Sample& s = samples_[file];
        rng_ = rng_ * 1664525u + 1013904223u;
        const float r1 = float(rng_ >> 8) / 16777216.0f;
        rng_ = rng_ * 1664525u + 1013904223u;
        const float r2 = float(rng_ >> 8) / 16777216.0f;
        const float pitch = (L.pitchLo + (L.pitchHi - L.pitchLo) * r1) * c.pitch;
        const float level = dbToGain(L.gainDb + L.levelLo + (L.levelHi - L.levelLo) * r2) * c.gain;
        // a free voice, else the lowest priority one (never a telegraph's or the own gun's)
        const int limit = voiceLimit_.load(std::memory_order_relaxed);
        int slot = -1, low = 256;
        for (int v = 0; v < limit; ++v) {
            if (!voices_[v].on) {
                slot = v;
                break;
            }
            const int pr = voices_[v].priority + (voices_[v].bus == kOwnGun ? 20 : 0);
            if (pr < low) low = pr, slot = v;
        }
        if (slot < 0 || (voices_[slot].on && low > e.priority)) continue;
        Voice& v = voices_[slot];
        v.on = true;
        v.data = pcm_ + s.first;
        v.length = s.length;
        v.pos = 0;
        v.step = u64(double(pitch) * srcRate_ / rate_ * 4294967296.0);
        // equal-power pan
        const float a = (pan + 1) * 0.25f * 3.14159265f;
        v.gl = std::cos(a) * level;
        v.gr = std::sin(a) * level;
        v.bus = u8(bus);
        v.priority = (e.flags & 2) ? 255 : e.priority;
        v.loop = (e.flags & 1) != 0;
        v.releasing = false;
        v.fade = 1;
        v.delay = u32(L.delayMs * 0.001f * rate_);
        v.handle = c.handle;
    }
}

void Mixer::mix(float* stereo, int frames) {
    // commands
    u32 t = tail_.load(std::memory_order_relaxed);
    const u32 h = head_.load(std::memory_order_acquire);
    while (t != h) {
        const Cmd& c = queue_[t % kQueue];
        if (c.stop) {
            for (Voice& v : voices_)
                if (v.on && v.handle == c.handle) v.releasing = true;
        } else if (events_) {
            start(c);
        }
        ++t;
    }
    tail_.store(t, std::memory_order_release);
    std::memset(stereo, 0, sizeof(float) * 2 * size_t(frames));
    if (!events_) return;
    static const float makeup = std::pow(10.0f, kMakeupDb / 20.0f);
    const float master = master_.load(std::memory_order_relaxed), fxVol = effects_.load(std::memory_order_relaxed),
                musicVol = music_.load(std::memory_order_relaxed);
    for (int done = 0; done < frames;) {
        const int n = frames - done < 1024 ? frames - done : 1024;
        for (auto& b : bus_) std::memset(b, 0, sizeof(float) * 2 * size_t(n));
        int active = 0;
        for (Voice& v : voices_) {
            if (!v.on) continue;
            ++active;
            float* out = bus_[v.bus];
            for (int i = 0; i < n; ++i) {
                if (v.delay) {
                    --v.delay;
                    continue;
                }
                u32 idx = u32(v.pos >> 32);
                if (idx + 1 >= v.length) {
                    if (v.loop && !v.releasing) {
                        v.pos -= u64(v.length - 1) << 32;
                        idx = u32(v.pos >> 32);
                    } else {
                        v.on = false;
                        break;
                    }
                }
                const float f = float(v.pos & 0xFFFFFFFFu) * (1.0f / 4294967296.0f);
                const float s = (float(v.data[idx]) + (float(v.data[idx + 1]) - float(v.data[idx])) * f) * (1.0f / 32768.0f) * v.fade;
                out[2 * i] += s * v.gl;
                out[2 * i + 1] += s * v.gr;
                v.pos += v.step;
                if (v.releasing) {
                    v.fade -= 1.0f / (0.08f * float(rate_));  // a loop's release: 80 ms
                    if (v.fade <= 0) {
                        v.on = false;
                        break;
                    }
                }
            }
        }
        active_.store(active, std::memory_order_relaxed);
        mixed_ += u64(n);
        // the duck: the Big bus's level turns the guns and music down (AUDIO_DIRECTION 2: 6 dB, 250 ms release)
        float* o = stereo + 2 * done;
        const float release = std::exp(-1.0f / (0.25f * float(rate_)));
        for (int i = 0; i < n; ++i) {
            const float big = std::fabs(bus_[kBig][2 * i]) + std::fabs(bus_[kBig][2 * i + 1]);
            duck_ = big > duck_ ? big : duck_ * release;
            const float d = 1.0f / (1.0f + duck_ * 1.0f);
            float l = 0, r = 0;
            for (int b = 0; b < kBusCount; ++b) {
                float g = busGain_[b] * (b == kMusic ? musicVol : fxVol);
                if (b == kOwnGun || b == kSquadGuns || b == kMusic) g *= d;
                l += bus_[b][2 * i] * g;
                r += bus_[b][2 * i + 1] * g;
            }
            l *= master * makeup;
            r *= master * makeup;
            // the limiter: -1.5 dBFS on the samples so the true peak (between them) stays under -1 dBTP (AUDIO_DIRECTION 2);
            // instant attack, 100 ms release
            const float peak = std::fabs(l) > std::fabs(r) ? std::fabs(l) : std::fabs(r);
            const float ceiling = 0.84f;
            if (peak * limGain_ > ceiling) limGain_ = ceiling / peak;
            else limGain_ = limGain_ + (1.0f - limGain_) * (1.0f / (0.1f * float(rate_)));
            limited_ += limGain_ < 0.98f;
            o[2 * i] = l * limGain_;
            o[2 * i + 1] = r * limGain_;
        }
        done += n;
    }
}

}  // namespace sq::audio
