#include "net/sync.h"

#include <cmath>

namespace sq::net {

// ---------------------------------------------------------------------------------------------- ClockSync

void ClockSync::reset() {
    count_ = head_ = 0;
    best_ = Sample{};
    average_ = 0.0;
    window_ = 0.0;
    estimates_ = 0;
    steered_ = 0.0;
    steeredValid_ = false;
    lastLocal_ = 0;
    dilation_ = 0.0f;
}

void ClockSync::addSample(i64 t0, i64 t1, i64 t2, i64 t3) {
    Sample s;
    s.local = t3;
    s.rtt = (t3 - t0) - (t2 - t1);
    if (s.rtt < 0) s.rtt = 0;
    if (s.rtt > kMaxRttUs) return;  // (a round trip of seconds, a device that stopped: it says nothing of the clocks)
    s.offset = ((t1 - t0) + (t2 - t3)) / 2;
    ring_[head_] = s;
    head_ = (head_ + 1) % kSamples;
    if (count_ < kSamples) ++count_;
    choose();
    ++estimates_;
    const double a = 1.0 / static_cast<double>(estimates_) > 1.0 / kAverageSamples ? 1.0 / static_cast<double>(estimates_) : 1.0 / kAverageSamples;
    average_ += (window_ - average_) * a;
    if (lastLocal_ == 0) lastLocal_ = t3;
    if (!steeredValid_) snap();
}

void ClockSync::choose() {
    // TECH_SPEC 8.2: the minimum-RTT sample of the last 16 leads. A sample's offset is wrong by at most half its
    // round trip, so the window's estimate weighs every sample by 1 / RTT^2 against it: the minimum-RTT one
    // dominates, those nearly as quick steady it.
    u32 best = 0;
    for (u32 k = 1; k < count_; ++k)
        if (ring_[k].rtt < ring_[best].rtt) best = k;
    best_ = ring_[best];
    double sw = 0.0, so = 0.0;
    for (u32 k = 0; k < count_; ++k) {
        const double r = static_cast<double>(ring_[k].rtt) * 1e-3 + 1.0;  // ms, +1 so a zero RTT stays finite
        const double w = 1.0 / (r * r);
        sw += w;
        so += w * static_cast<double>(ring_[k].offset);
    }
    window_ = sw > 0.0 ? so / sw : static_cast<double>(best_.offset);
}

void ClockSync::snap() {
    steered_ = average_;
    steeredValid_ = valid();
}

void ClockSync::forgetSamples() {
    count_ = head_ = 0;
    best_ = Sample{};
    estimates_ = 0;  // (the next sample sets the average outright: addSample's weight is 1 / estimates)
}

i64 ClockSync::hostNowUs(i64 localUs) {
    if (!steeredValid_) {
        lastLocal_ = localUs;
        return localUs + static_cast<i64>(average_);
    }
    const i64 dt = localUs - lastLocal_;
    lastLocal_ = localUs;
    if (dt > 0) {
        // Toward the average, by at most 1% of the time that passed (host time never jumps).
        const double err = average_ - steered_;
        const double maxStep = kMaxDilation * static_cast<double>(dt);
        const double step = err > maxStep ? maxStep : (err < -maxStep ? -maxStep : err);
        steered_ += step;
        dilation_ = static_cast<float>(step / static_cast<double>(dt));
    }
    return localUs + static_cast<i64>(steered_);
}

// ---------------------------------------------------------------------------------------------- SongModel

}  // namespace sq::net
