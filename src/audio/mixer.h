#pragma once
// The mixer (TECH_SPEC 7). P0 has no sound: the device runs (so its timing is measured from the first build) and this fills
// it with silence. P2 brings the sample voices, buses and duck of TECH_SPEC 7.2 and 7.3 here.

#include <cstring>

#include "core/types.h"

namespace sq::audio {

class Mixer {
public:
    void init(int sampleRate) { rate_ = sampleRate; }
    int rate() const { return rate_; }
    // Audio thread: never allocates, locks or logs.
    void mix(float* stereo, int frames) { std::memset(stereo, 0, sizeof(float) * 2 * size_t(frames)); }

private:
    int rate_ = 48000;
};

}  // namespace sq::audio
