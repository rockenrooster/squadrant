#pragma once
// Every loose number of design/tuning.json and design/look.json (TECH_SPEC 9.1, 9.2), read from the content pack's flat
// table: dotted names ("hero.runSpeed", "look.camera.pitchDegrees", "look.seats.0.color.r") to floats. --set name=value
// overrides one for a run. Read the values a system needs once, at its start; tun() is a binary search.

#include "core/types.h"

namespace sq {

// The pack's "tuning" entry (u32 count, then {char name[56], f32 value, u32 0} sorted by name). Keeps a pointer: the pack's
// memory must outlive the table. Overrides set before this are dropped.
bool tuningLoad(const void* data, u32 size);
// The value; an unknown name logs an error once and returns `fallback` (a name in code that the tables do not have is a bug).
float tun(const char* name, float fallback = 0.0f);
bool tunHas(const char* name);
// "name=value" after tuningLoad: false if the name is unknown or the value is not a number.
bool setTuningPair(const char* pair);
int tuningCount();
// Walking a prefix ("contracts.0.waves.1.beats.0.mix."): the first record at or after it, its name and value.
int tunLowerBound(const char* prefix);
const char* tunNameAt(int i);
float tunValueAt(int i);
// printf-style names: tunf("weapons.%d.projectile.damage", i). An unknown name returns `fallback` silently.
float tunf(float fallback, const char* fmt, ...);
bool tunHasf(const char* fmt, ...);

// The pack's "text" entry: the tables' strings (names, ids, verbs, words) by the same dotted names.
bool textLoad(const void* data, u32 size);
const char* text(const char* name);  // nullptr when there is none
const char* textf(const char* fmt, ...);
int textLowerBound(const char* prefix);
int textCount();
const char* textNameAt(int i);
const char* textAt(int i);

}  // namespace sq
