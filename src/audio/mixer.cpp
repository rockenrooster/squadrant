#include "audio/mixer.h"

#include <chrono>
#include <cmath>
#include <cstring>

namespace sq::audio {

namespace {
float dbToGain(float db) { return std::pow(10.0f, db / 20.0f); }
// The guns' soft knee: a shot's crack peaks some 19 dB over its loudness (pack S1's guns), so at AUDIO_DIRECTION 2's level
// the limiter held a fifth to two fifths of a fight. Under kKneeAt a gun bus passes untouched; above, it bends toward
// kKneeTop (before the make-up): the crack's first milliseconds rounded, its body and tail as they were. Measured, not
// chosen (docs/PROGRESS.md, the mix).
constexpr float kKneeAt = 0.35f, kKneeTop = 0.55f;
inline float knee(float x) {
    const float a = std::fabs(x);
    if (a <= kKneeAt) return x;
    const float y = kKneeAt + (kKneeTop - kKneeAt) * std::tanh((a - kKneeAt) / (kKneeTop - kKneeAt));
    return x < 0 ? -y : y;
}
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

void Mixer::reverbInit() {
    // prime lengths, about 21 to 44 ms at 48 kHz (LIGHTWELL's)
    static const int kLen[kLines] = {1009, 1201, 1361, 1499, 1657, 1811, 1987, 2129};
    float* p = lineMem_;
    for (int k = 0; k < kLines; ++k) {
        lineLen_[k] = kLen[k] * rate_ / 48000;
        if (p + lineLen_[k] > lineMem_ + kLineMem) lineLen_[k] = int(lineMem_ + kLineMem - p);
        line_[k] = p;
        p += lineLen_[k];
        linePos_[k] = 0;
        lineLp_[k] = 0;
    }
    for (float& f : lineMem_) f = 0;
}

u32 Mixer::post(int ev, float pan, float gain, int busOverride, float pitch, float lowpassHz) {
    if (ev < 0 || ev >= eventCount_) return 0;
    const Event& e = events_[ev];
    const double now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    if (e.minGapMs > 0 && now - lastPost_[ev] < e.minGapMs * 0.001) return 0;
    lastPost_[ev] = now;
    const u32 h = head_.load(std::memory_order_relaxed);
    if (h - tail_.load(std::memory_order_acquire) >= kQueue) return 0;
    u32 handle = nextHandle_.fetch_add(1);  // every voice can be released early (a loop, or a wind-up cut short)
    if (!handle) handle = nextHandle_.fetch_add(1);
    queue_[h % kQueue] = {u16(ev), u8(busOverride >= 0 ? busOverride : 255), 0, pan, gain, pitch, handle, lowpassHz};
    head_.store(h + 1, std::memory_order_release);
    return handle;
}

void Mixer::stop(u32 handle) {
    if (!handle) return;
    const u32 h = head_.load(std::memory_order_relaxed);
    if (h - tail_.load(std::memory_order_acquire) >= kQueue) return;
    queue_[h % kQueue] = {0, 0, 1, 0, 0, 0, handle, 0};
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
        v.lpA = c.lowpassHz > 0 ? 1.0f - std::exp(-6.2831853f * c.lowpassHz / float(rate_)) : 1.0f;
        v.lpZ = 0;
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
    // the room: each line's feedback for the tail's length (-60 dB in `seconds`), its colour a one-pole low-pass
    const float roomT = roomSeconds_.load(std::memory_order_relaxed), roomSend = roomSend_.load(std::memory_order_relaxed);
    const float damp = 1.0f - std::exp(-6.2831853f * roomLowpass_.load(std::memory_order_relaxed) / float(rate_));
    float fb[kLines];
    for (int k = 0; k < kLines; ++k) fb[k] = roomT > 0.01f ? std::pow(10.0f, -3.0f * float(lineLen_[k]) / (float(rate_) * roomT)) : 0.0f;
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
                float s = (float(v.data[idx]) + (float(v.data[idx + 1]) - float(v.data[idx])) * f) * (1.0f / 32768.0f) * v.fade;
                if (v.lpA < 1.0f) s = v.lpZ += (s - v.lpZ) * v.lpA;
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
        // the band (its own level: AUDIO_DIRECTION 2's -24 LUFS in a fight, -16 in Idle) and its reverb send
        std::memset(bandOut_, 0, sizeof(float) * 2 * size_t(n));
        std::memset(bandSend_, 0, sizeof(float) * 2 * size_t(n));
        band_.render(bandOut_, bandSend_, n);
        // a down: the master's corner glides to 1.2 kHz in about a quarter second, and back
        const float downTo = down_.load(std::memory_order_relaxed) ? 1200.0f : 20000.0f;
        downHz_ = std::exp(std::log(downHz_) + (std::log(downTo) - std::log(downHz_)) * minv(1.0f, float(n) / (0.25f * float(rate_))));
        const bool lowpass = downHz_ < 18000.0f;
        const float downA = 1.0f - std::exp(-6.2831853f * downHz_ / float(rate_));
        // the duck: the Big bus's level turns the guns and music down (AUDIO_DIRECTION 2: 6 dB, 250 ms release)
        float* o = stereo + 2 * done;
        const float release = std::exp(-1.0f / (0.25f * float(rate_)));
        for (int i = 0; i < n; ++i) {
            const float big = std::fabs(bus_[kBig][2 * i]) + std::fabs(bus_[kBig][2 * i + 1]);
            duck_ = big > duck_ ? big : duck_ * release;
            const float d = 1.0f / (1.0f + duck_ * 1.0f);
            float l = 0, r = 0, sl = 0, sr = 0;
            for (int b = 0; b < kBusCount; ++b) {
                float g = busGain_[b] * (b == kMusic ? musicVol : fxVol);
                const bool gun = b == kOwnGun || b == kSquadGuns;
                if (gun || b == kMusic) g *= d;
                float xl = bus_[b][2 * i] * g, xr = bus_[b][2 * i + 1] * g;
                if (gun) xl = knee(xl), xr = knee(xr);
                l += xl;
                r += xr;
                if (b != kMusic && b != kInterface) sl += xl, sr += xr;  // the room's send
            }
            l += bandOut_[2 * i] * musicVol * d;
            r += bandOut_[2 * i + 1] * musicVol * d;
            // the room's input: the effects at the world's send, the band at its own
            sl = sl * roomSend + bandSend_[2 * i] * musicVol;
            sr = sr * roomSend + bandSend_[2 * i + 1] * musicVol;
            {
                float y[kLines];
                for (int k = 0; k < kLines; ++k) {
                    lineLp_[k] += (line_[k][linePos_[k]] - lineLp_[k]) * damp;
                    y[k] = lineLp_[k];
                }
                for (int hh = 1; hh < kLines; hh <<= 1)  // a fast Walsh-Hadamard over 8
                    for (int a = 0; a < kLines; a += hh * 2)
                        for (int b = a; b < a + hh; ++b) {
                            const float x0 = y[b], x1 = y[b + hh];
                            y[b] = x0 + x1;
                            y[b + hh] = x0 - x1;
                        }
                float wl = 0, wr = 0;
                for (int k = 0; k < kLines; ++k) {
                    const float yk = y[k] * 0.35355339f;
                    line_[k][linePos_[k]] = yk * fb[k] + ((k & 1) ? sr : sl);
                    if (++linePos_[k] >= lineLen_[k]) linePos_[k] = 0;
                    if (k & 1) wr += yk;
                    else wl += yk;
                }
                l += wl * 0.5f;
                r += wr * 0.5f;
            }
            l *= master * makeup;
            r *= master * makeup;
            if (lowpass) {
                downZ_[0][0] += (l - downZ_[0][0]) * downA, downZ_[0][1] += (downZ_[0][0] - downZ_[0][1]) * downA, l = downZ_[0][1];
                downZ_[1][0] += (r - downZ_[1][0]) * downA, downZ_[1][1] += (downZ_[1][0] - downZ_[1][1]) * downA, r = downZ_[1][1];
            } else {
                downZ_[0][0] = downZ_[0][1] = l, downZ_[1][0] = downZ_[1][1] = r;
            }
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
