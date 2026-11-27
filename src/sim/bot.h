#pragma once
// The bots (TECH_SPEC 3.5): they play through the same inputs a person does. careful plays well, novice plays as a new
// player (slow to react, never dashes), reckless runs in and shoots. They are the soak, the bake and co-op's other seats.

#include "sim/world.h"

namespace sq::sim {

enum class BotPolicy : u8 { Careful, Novice, Reckless };

class Bot {
public:
    void init(int seat, BotPolicy policy, u64 seed);
    Input think(const World& w);

private:
    int seat_ = 0;
    BotPolicy policy_ = BotPolicy::Careful;
    SimRng rng_;
    u16 aimErr_ = 0;
    i32 react_ = 0;
    int target_ = -1;
    u8 lastButtons_ = 0;
    i32 wanderX_ = 0, wanderY_ = 0, wanderT_ = 0;
};

}  // namespace sq::sim
