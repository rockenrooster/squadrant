# SQUADRANT — the planner's (Fable's) work: what is done, what the coder is asked for, what comes later

State on 2026-11-27, after pack A7 (world 4, The Underglow). Packs A3 to A6 are wired in and committed; A7 is in the
tree, not committed. Worlds 5 to 10 still stand on world 1's art.

## Done

| Thing | Where | Checked how |
|---|---|---|
| The plan | `PLAN.md`, `GAME_DESIGN.md`, `CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md`, `TECH_SPEC.md`, `subplans/P0..P9`, `../CLAUDE.md` | Read through; cross-references fixed as assets were made |
| The look target, world studies, screen concepts | `concept/` | The owner picked look B; the rest looked at |
| Packs A1, A2 | `../assets/` (`assets/README.md`) | `sq_check.py`; `captures/a1_*.png` looked at |
| SQ Stencil; pack S1 (146 sounds) | `../design/vector_font.txt`; `../assets/audio/`, `../design/audio.json` | `captures/font.png`; the sound generator's checks. **Unheard** |
| Pack A3: the interface | `../assets/ui/`, the installed app icon, eight stances in `hero.sqa` | `captures/fable/a3_*.png` looked at |
| Pack A4: world 1 complete | five arenas, eleven props, Mauler Prime, Goremaw, rows, contracts 1.1 to 1.12 | `captures/fable/a4_*.png`, `eng_*.png` looked at; the bake below |
| Pack A5: world 2 complete | ground set, six arenas, 18 props, the Scrapshells, The Repo Man, The Hoarder, rows, contracts 2.1 to 2.12 | `captures/fable/a5_*.png`, `eng2_*.png` looked at; the bake below |
| **Pack A6: world 3 complete** | `../assets/tex/w03_*` (ground set, 2.0 MB; a plain white gobo), `../assets/arena/w03_*` (six arenas), 18 props `mesh/w03_*`, the five Rimefolk, `nanny_frost`, `permafrost` (`mesh/` and `anim/`), `design/enemies.json` (+7 rows), `design/bosses.json` (+2), `design/contracts.json` (3.1 to 3.12). 3.39 MB in all | `sq_check.py` on all 120 mesh and clip files: no bad file. `content.py --check` passes (196 entries, 19.78 MB). Every PNG and JSON of the pack was opened again after the PC's crashes. Looked at: `captures/fable/a6_ground.png`, `a6_arenas_sheet.png`, `a6_fauna.png`, `a6_boss.png`, `a6_props.png` (Blender, from the exported files) and `eng3_*.png` (the game on a pack of these files: all six arenas, Nanny Frost, Permafrost). The bake below |
| **Pack A7: world 4 complete** | `../assets/tex/w04_*` (ground set, a plain white gobo), `../assets/arena/w04_*` (six arenas), 15 props `mesh/w04_*`, the five Mycelids, `old_shambles`, `cap_node`, `mother_cap` (`mesh/` and `anim/`), `design/enemies.json` (+8 rows), `design/bosses.json` (+2), `design/contracts.json` (4.1 to 4.12). 52 files, 3.07 MB | `sq_check.py` on the 31 mesh and clip files: no bad file. `content.py --check` passes. Looked at: `captures/fable/a7_arenas_sheet.png`, `a7_fauna.png`, `a7_boss.png`, `a7_props.png` (Blender, from the exported files) and nine `eng4_*.png` (the game on a pack of these files: all six arenas, 4.9's light, Old Shambles, The Mother Cap). The bake below |

World 3's and world 4's concept pictures are `concept/world_03_coldharbor.png` and `world_04_underglow.png`, made
with the plan.

Generators: `tools/art/make_actors.py`, `make_arenas.py` (also the library: `fbm`, `save_material`, `Arena`),
`make_ui.py`, `make_w02.py`, `make_actors_w02.py`, `make_w03.py`, `make_actors_w03.py`, `make_w04.py`,
`make_actors_w04.py`, `preview.py --sheet …`. The planner's working files are in `captures/fable/`: `bake_w.py <world>`
(packs and bakes), `w02_rows.py`, `w03_rows.py` and `w04_rows.py` (how those worlds' rows were written and scaled).

**Changed outside world 4 in the A7 run:**

- **The Giant affix's slam** (`design/affixes.json`): damage 20 to 16, windup 0.7 to 1.0 s, cooldown 3.0 to 3.5 s. It
  is on Mauler Prime (1.11), Nanny Frost (3.11) and Old Shambles (4.11). Baked again with it, 10 seeds: 1.11 still
  finishes 7 (time 0.80 of par), 3.11 finishes 9 (1.03).
- `make_arenas.py`: world 4's pocket filler (`w04_rock`); the map drawing skips an empty site list. `preview.py`: the
  three `a7_*` sheets.

**Changed outside world 3 in the A6 run:**

- **Every generated arena of worlds 1 and 2 was rebuilt** (not The Clearing). `make_arenas.py` now fills **pockets**:
  ground a body can stand on that has no way to the pod (a corner the rim's blockers close off, the strip behind a
  wall). What is shoved or slides into one cannot be reached, and a contract that needs it dead or off the beacon
  never ends. This was the bake's 900 s stall: the Pipeline's first version had a strip behind the pipe, and 3.1
  stalled on 2 seeds of 10 until it was closed. Nine pockets were found in seven arenas (the Root Maze, Overhang, Salt Pan,
  Tanker Graveyard, Pump Station, Pipeline, Whiteout Ridge) and filled with a blocker and a rim prop. The Overhang's
  cliff and the Whiteout Ridge's wall now reach back to the arena's edge.
- **1.10's light** (the coordinator's measure: dark share 0.854, mean luminance 0.042): the row is now `sunTimes` 0.6,
  `ambientTimes` 1.6, `fixedLightTimes` 2.2, and the Crash Site's seven wreck panels each carry a fire light (18 fixed
  lights, 11 before). Measured the same way (`look_stats.py`, 1600 x 720, frame 600, careful bot): dark share 0.315,
  mean luminance 0.112 (`captures/fable/eng3_night_fires.png`).
- Pars: 1.2 140, 1.12 110, 2.11 80.

## The contracts

| # | Type | Arena | Name |
|---|---|---|---|
| 3.1 | HAUL | The Pipeline | Cold Chain |
| 3.2 | SWEEP | Pump Station | Pressure Test |
| 3.3 | HOLD | Tank Farm | Stock Take |
| 3.4 | RUSH | The Pipeline | Burst Main |
| 3.5 | NEST (spike) | Loading Dock | Pest Control, Phase Three |
| 3.6 | PAYDAY | Pump Station | Frozen Assets |
| 3.7 | SALVAGE | Loading Dock | Recoverable Losses |
| 3.8 | HUNT | Whiteout Ridge | Cold Call |
| 3.9 | HOLD (spike) | Frozen Lake | Thin Ice |
| 3.10 | LAST CALL | Tank Farm | Winter Hours |
| 3.11 | Supervisor | Whiteout Ridge | Childcare Provision (Nanny Frost: Giant, Shielded) |
| 3.12 | Boss | Frozen Lake | Cold Storage (Permafrost) |

| # | Type | Arena | Name |
|---|---|---|---|
| 4.1 | BLACKOUT | Glow Garden | Lights Out |
| 4.2 | SWEEP | Dripstone | Growth Targets |
| 4.3 | NEST | Deep Roots | Pest Control, Phase Four |
| 4.4 | BLACKOUT | The Vein | Tunnel Vision |
| 4.5 | HOLD (spike) | Mirror Pool | Period of Reflection |
| 4.6 | PAYDAY | Glow Garden | Low-Hanging Fruit |
| 4.7 | HUNT | Spore Cathedral | Organic Growth |
| 4.8 | SALVAGE | The Vein | Buried Assets |
| 4.9 | BLACKOUT (spike) | Dripstone | Dark Pattern |
| 4.10 | LAST CALL | Deep Roots | Root and Branch |
| 4.11 | Supervisor | Mirror Pool | Legacy Systems (Old Shambles: Giant, Regenerating) |
| 4.12 | Boss | Spore Cathedral | Growth Mindset (The Mother Cap) |

Worlds 1 and 2's tables are in `design/contracts.json` (and in this file's history). Each arena is used twice, never
for the same type; the second use has a `light`. World 3 brings its kinds in over 3.1 to 3.4 (Rimeling and Sledder,
Shardback, Ventworm, Frostmother) and mixes in Skitters, Bursters, Dustdevils, a Scrapback and a Maul.

### The bake (the planner's, 2026-11-27)

`python -I -B captures/fable/bake_w.py <world> --seeds 10`: `squadrant_headless --sim bake --level auto` of the build
in `build/desktop-dev` on a pack of these files, one player, the careful bot. Lines in `captures/fable/bake_w01.txt`,
`bake_w02.txt`, `bake_w03.txt`. No run had a bleed-out. All three were run after the pockets were filled.

| Contract | Finished | Time / par | Contract | Finished | Time / par | Contract | Finished | Time / par |
|---|---|---|---|---|---|---|---|---|
| 1.1 SW | 10 | 1.06 | 2.1 SW | 10 | 1.05 | 3.1 HA (as HOLD) | 10 | 0.81 |
| 1.2 HO | 10 | 0.85 | 2.2 RU (as LAST CALL) | 10 | 1.00 | 3.2 SW | 10 | 0.97 |
| 1.3 SW | 10 | 1.10 | 2.3 HO | 10 | 0.97 | 3.3 HO | 10 | 1.00 |
| 1.4 NE (as HUNT) | 10 | 0.46 | 2.4 HU | 10 | 0.90 | 3.4 RU (as LAST CALL) | 9 | 0.97 |
| 1.5 SA (as HOLD) | 10 | 0.85 | 2.5 SA (as HOLD) | 10 | 0.82 | 3.5 NE (as HUNT) | 10 | 0.49 |
| 1.6 PD | 10 | 0.96 | 2.6 PD | 10 | 0.96 | 3.6 PD | 10 | 0.96 |
| 1.7 HA (as HOLD) | 10 | 0.83 | 2.7 NE (as HUNT) | 10 | 0.47 | 3.7 SA (as HOLD) | 10 | 0.81 |
| 1.8 HU | 10 | 0.91 | 2.8 HA (as HOLD) | 10 | 0.91 | 3.8 HU | 10 | 0.90 |
| 1.9 SW | 10 | 1.01 | 2.9 RU (as LAST CALL) | 10 | 0.97 | 3.9 HO | 10 | 0.82 |
| 1.10 LC | 9 | 0.99 | 2.10 LC | 10 | 1.00 | 3.10 LC | 10 | 0.99 |
| 1.11 SV | **7** | 0.80 | 2.11 SV | 10 | 0.81 | 3.11 SV | 9 | 0.85 |
| 1.12 BO | 8 | 0.86 | 2.12 BO | 9 | 1.03 | 3.12 BO | 9 | 1.02 |

World 1 is 114 of 120, world 2 119, world 3 117. 1.2, 1.12 and 2.11's ratios are for their new pars (the runs
themselves were made before the par was changed). The pars of the types that run as another are estimates. 1.11
(Mauler Prime) is the weak one: three seeds die in the first minute.

**World 4** (`bake_w04.txt`, 10 seeds, the careful bot, run after the arenas' last rebuild; no bleed-out):

| Contract | Finished | Time / par | Contract | Finished | Time / par |
|---|---|---|---|---|---|
| 4.1 BL (as SWEEP) | 10 | 0.94 | 4.7 HU | 10 | 0.84 |
| 4.2 SW | 10 | 0.94 | 4.8 SA (as HOLD) | 10 | 0.81 |
| 4.3 NE (as HUNT) | 10 | 0.43 | 4.9 BL (as SWEEP) | 10 | 0.95 |
| 4.4 BL (as SWEEP) | 10 | 0.84 | 4.10 LC | 9 | 0.98 |
| 4.5 HO | 10 | 0.82 | 4.11 SV | 8 | 0.99 |
| 4.6 PD | 10 | 0.96 | 4.12 BO | 10 | 0.81 |

World 4 is 117 of 120. 4.8's ratio is for its new par (165; the run, 133.8 s, was made at par 235). 4.11's two lost
seeds both die at 49 s. Whether 4.12's wins come through her nodes and stun or by shooting through the closed cap I did not check.

World 3's budgets are 0.45 to 0.60 of the same shapes in world 1. A Sledder's row has speed 3.0 and a `charge` of
speed 12 (`CONTENT` 3.3's 12 is the slide); the other rows have `CONTENT`'s numbers.

## For the coder

Nothing here was changed in `src/`, `shaders/`, `scripts/`, `tools/content.py`, `android/` build files or `web/*.js`.

0. **World 4 (pack A7).** The rows load and the twelve contracts play. I did not read the simulation, so I do not
   know which of these already run; the names are all in `content_load.cpp`'s lists. What the rows ask for:
   - **A light on each hero** (every arena's `dark` hazard, `viewMetres` 0; `CONTENT` 1: "heroes carry a cone of
     light, guns light the room"). This is the one that matters for the picture: today unlit rock, stalagmites,
     columns and enemy bodies are black shapes on dark ground, found only by their glow rims (`eng4_dripstone.png`:
     dark share 0.661, mean luminance 0.082; `eng4_the_vein.png` 0.663, 0.074). Asked for: a cone of 14 m and 70
     degrees along the aim, warm white `#FFE8C0`, strength as the muzzle flash's pool, plus a 3 m round pool at the
     feet; give me the names in `look.json` and I will tune them from captures.
   - `sporeling`: `onDeath.cloud` (radius 3, 4 s, `heroViewMetres` 5: a hero inside sees 5 m).
   - `lantern`: `aura` (heroes within 8 m take 1.25 times damage) with its own `light`; `onDeath.flash` (radius 8,
     stuns enemies that shun light for 2 s).
   - `rootling`: `tether` to another Rootling within 10 m (the line between them burns, 30 a second);
     `linked-regeneration` (it comes back unless its partners die within 3 s).
   - `shambler`, `old_shambles`: `spawn` with `fromCorpses` (raises dead Sporelings within 12 m, none if there are
     no bodies or they are burnt). Old Shambles' rule in `bosses.json` raises every body within 12 m.
   - `glowmoth`: `move.target` "fired-last" (it goes for whoever fired last), `pack` 6.
   - `mother_cap` and `bosses.json`: `nodes` (four `cap_node`s at the arena's `sites.boss.nodes`, `regrowSeconds`
     8 then 6; all four dead inside one Sweep window stun her for `stunSeconds` 6, clip `special`, and the gills take
     `weakPoint.damageTimes` 2.5), `arenaRule.sporeRain`, the phases' Lantern adds. Her `front-armour` over 360
     degrees at 0.5 is the closed cap.
   - Hazards (each arena's `hazards`): `chain-explosive` puff caps, `heal-pool` glow pools (enemies only), the
     Mirror Pool's `deep-water` (its blockers are "low": shots pass over). The splat here: red mycelium mat, green
     glow moss, blue black water.
   - BLACKOUT's rule with `sites.lamps` (six lamp posts an arena); weather `spores`.
1. **World 3's verbs with no code**, by row (the rows load and play today as said; the coder has since wired frost,
   the curl, `bounces`, the Ventworm's vents and the brood):
   - `rimeling`: its bite's `status` "frost" (`stacks` 1; `tuning.json` `statuses.frost`: 8% slower a stack, six at
     most; fire melts them). Today it only bites.
   - `shardback`: `defence.verb` "curl" (`whenShot`, `reflectSeconds` 1.5, `openSeconds` 3, `reflects` the bullet
     kinds, clip `special` while curled). Today it only bites.
   - `sledder`: move `slide` (today it chases at 3.0) and its `charge`'s `bounces` 2. The charge itself works; its
     `releaseClip` is `special` (the slide's loop).
   - `ventworm`: `move.between` "sites.vents" (it should come up at a vent near a hero, not under the hero) and
     `upSeconds` 2 (then gone again); its `spit`'s `count` 3.
   - `frostmother`, `nanny_frost`: the second attack, `spawn` (`kind`, `count`, `everySeconds`, and `sacs`: three
     bones, each a fifth of her health, each shot off stops a third of the brood). Today she only slams.
   - `permafrost` and `bosses.json`: `plates` (a door a quadrant: bones `plate_f`, `plate_r`, `plate_b`, `plate_l`,
     `doorHealthShare`, `doorDamageTimes`; a door falls and the core behind it takes `weakPoint.damageTimes`), the
     phases' `trail` (a lane of the lake frozen into a slide, `arenaRule.laneSeconds`, the arena's `sites.boss.lanes`).
     The adds (`everyHealthShare`) are in the form the loader reads.
   - `supervisors`: Nanny Frost's rule (`lampMetres`).
2. **World 3's hazards** (each arena's `hazards`, not packed): ice (`slick`, traction 0.3, where the splat's **red**
   is over 0.5), the Pump Station's six `vent`s (radius 2.2, every 6 s, 1 s of warning, 20, lifts enemies), the
   Frozen Lake's five `thin-ice` patches (radius 2.4, three steps, a hole for 10 s), the Whiteout Ridge's blizzard
   (`dark`, every 30 s for 10 s, view 9 m). **The splat's channels mean other things in each world** (world 3: red
   blue ice, green frosted concrete, blue grating).
3. **Weather** `snow` (every world 3 arena) draws as world 1's motes today.
4. **The map's edge** (your placeholder: a painted line and darker ground where heroes stop). The look I want, the
   same in every world so it is learned once: a **survey tape** line 0.25 m wide exactly where a hero stops, hazard
   yellow `#FFD21E` and ink `#0A0C14` in 1 m dashes (the interface's hazard stripe laid on the ground, no glow, not
   bloomed), and beyond it the ground falls to 0.5 of its brightness and 0.6 of its saturation over 2 m and stays
   there. No fade inside the line: the playable ground keeps its full light to the tape.
5. **The Clearing** (pack A1's arena, `make_ground.py`) is the one arena not built by `make_arenas.py`, so it has
   had neither the reach check nor the pocket fill. I have not rebuilt it because every picture and bake of 1.1
   depends on it; say if you want it moved onto the same builder.
6. **Still open from the earlier lists:** NEST, SALVAGE, HAUL and RUSH rules with the arenas' `sites`; spawner kinds
   `sky` and `nest`; world 2's hazards and The Hoarder's bare mesh and phases; supervisors' rules; the crew
   screen's stances; ground wetness 1.0 drawing black; PAYDAY's scrap-carriers (a kind I have not designed).
7. **Seen in the engine captures of world 3:** the fixed lights had to be 5.5 strong (world 1's bulbs are 0.5) before
   a work lamp's pool showed against the dusk (`eng3_tank_farm.png`); snow and concrete with any blue in their
   albedo went electric under the blue sun and ambient, so both are near neutral now and the world's blue comes from
   `look.json` alone. If the owner finds Coldharbor too blue, the number is `look.worlds.2.grade.saturation` (1.1).

## Known weak points (the owner or a gate will judge)

- Nobody has heard a sound. Worlds 2 and 3's kinds use world 1's events until packs S5 and S6 (which need the
  owner's yes).
- Every clip is procedural and was judged from single frames: seven new clip sets this run.
- Permafrost from the play camera is mostly its head, shoulders and the top of its doors (`a6_boss.png`,
  `eng3_permafrost.png`): the core shows best when it kneels. Its doors are bones but nothing drops them yet.
- World 3's arenas are close to the blocker limit (47 to 60 of 64): each work lamp is a blocker.
- `eng3_pump_station.png`, `eng3_loading_dock.png`, `eng3_tank_farm.png` and `eng3_permafrost.png` show the current ground and
  lamps. `eng3_frozen_lake.png`, `eng3_pipeline.png`, `eng3_whiteout_ridge.png` and `eng3_nanny_frost.png` may be from the
  first, bluer snow and weaker lamps (the PC crashed between captures and I cannot tell), and the Pipeline's and the
  Ridge's predate their last layout change; their maps in `a6_arenas_sheet.png` are current.
- The novice bot was not run on world 3 or world 4.
- World 4 in the engine is dark by design and darker than intended until heroes carry a light (For the coder, 0).
  The Mirror Pool's water draws as flat black with the spore motes over it (`eng4_mirror_pool.png`): no reflection.
- `eng4_mother_cap.png` shows only the edge of her cap (the bot stood off to one side); her whole shape was judged
  from `a7_boss.png`. `eng4_spore_cathedral.png` was captured 12 s before the arenas' last rebuild (by the
  files' times); the other eight after it.
- 4.3 (NEST as HUNT) ends at 0.43 of its par: the par is for the real NEST rule.
- Dripstone is at 58 blockers of 64.

## Not made yet

| When | What |
|---|---|
| With pack A3, later | Per-hero helmets and packs; the twelve affix marks of `affixes.json` |
| Before P4's content | 58 weapons, `traits.json`, `mods.json`, `certs.json`, `mutators.json`, 29 power-ups, 11 gadgets, 9 suits; worlds 1 to 3's shop weapon models |
| Packs S2 to S13 | Every remaining sound; the theme and ten songs in four layers (each needs the owner's yes) |
| Packs A8 to A13 | Worlds 5 to 10, a world at a time, as A7 (worlds 5, 6 and 9 have no sun: their arenas are lit by fixed lights alone); `worlds.json`; the concept pictures of worlds 5 to 10 |
