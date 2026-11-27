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

}  // namespace sq
