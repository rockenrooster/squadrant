#pragma once
// The design tables (TECH_SPEC 9.1) into the simulation's integer records (src/sim/defs.h), once at start. Every unknown
// verb or reference is logged with its table, row and field and fails the load.

#include "content/pack.h"
#include "sim/defs.h"

namespace sq {

bool loadContent(const Pack& pack, sim::Content& out);
int weaponIndex(const sim::Content& c, const char* id);
int enemyIndex(const sim::Content& c, const char* id);
int contractIndex(const sim::Content& c, const char* id);
// The DAILY CONTRACT of a date (yyyymmdd) and its fight's seed: the same on every device. PLACEHOLDER (GAME_DESIGN 9,
// CONTENT 3.11): the planner's generator (world, arena, mission type, two mutators from the date) needs mutators.json and
// more arenas; until then the date picks one of worlds 1 to 3's contracts.
int dailyContractIndex(const sim::Content& c, int date);
inline u64 dailySeed(int date) { return u64(date) * 2654435761ULL; }

}  // namespace sq
