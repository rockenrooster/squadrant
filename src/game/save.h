#pragma once
// The save (TECH_SPEC 11): one versioned file of key=value lines with a checksum, written to a temporary name and renamed;
// the previous one is kept as .bak and read when the new one fails its checksum. The browser keeps it in localStorage
// (platform::persistFile). A missing or damaged save means defaults and never stops the game.

#include "core/types.h"

namespace sq {

constexpr int kSaveContracts = 120, kSaveWeapons = 80;

struct SaveData {
    int version = 1;
    // progress (GAME_DESIGN 9): pay earned decides the rank; scrap and parts are spent
    long long earned = 0;
    long long scrap = 0;
    int parts = 0;
    u8 stars[3][kSaveContracts] = {};  // by rank (standard, hazard, hellpay): bit 0 finished, 1 nobody bled out, 2 the Sweeps
    // the armoury: a weapon's level (0 not owned) and rarity (0 Issue .. 4 Illegal), by its id
    char weaponId[kSaveWeapons][24] = {};
    u8 weaponLevel[kSaveWeapons] = {}, weaponRarity[kSaveWeapons] = {};
    int weaponCount = 0;
    // the kit
    char hero[16] = "brick", primary[24] = "timecard", heavy[24] = "accountant", gadget[24] = "frag_grenade", suit[24] = "standard_issue";
    int boardWorld = 1, boardContract = 1, boardRank = 0;
    // settings
    int masterPct = 100, musicPct = 100, effectsPct = 100, shakePct = 100, textPct = 100, stickPct = 100;
    bool reduceFlashing = false, leftHanded = false, autoFire = false, aimHelp = true, haptics = true;
    int tier = -1;
    bool noticeSeen = false;
    long long overtimeBest = 0, dailyBest = 0;
    int dailyDate = 0;
};

// The weapon's slot in the save (added at level 1, Issue, when `add`); -1 if not there.
int saveWeapon(SaveData& s, const char* id, bool add);
bool loadSave(const char* path, SaveData& out);  // false (and defaults) if missing or damaged
bool writeSave(const char* path, const SaveData& s);

}  // namespace sq
