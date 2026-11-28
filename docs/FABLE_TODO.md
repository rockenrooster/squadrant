# SQUADRANT — the planner's (Fable's) work: what is done, what the coder is asked for, what comes later

State on 2026-11-27, after pack A9 (world 6, Slagworks). Packs A3 to A8 are committed; A9 is in the tree, not
committed. Worlds 7 to 10 still stand on world 1's art.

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
| **Pack A8: world 5 complete** | `../assets/tex/w05_*` (ground set, a plain white gobo), `../assets/arena/w05_*` (six arenas), 21 props `mesh/w05_*`, the five Tidefolk, `harbourmaster`, `undertow`, `undertow_arm` (`mesh/` and `anim/`), `design/enemies.json` (+8 rows), `design/bosses.json` (+2), `design/contracts.json` (5.1 to 5.12). 58 files, 3.78 MB | `sq_check.py` on the 37 mesh and clip files: no bad file. `content.py --check` passes (336 entries, 27.49 MB, with the coder's uncommitted `content.py`). Looked at: `captures/fable/a8_ground.png`, `a8_arenas_sheet.png`, `a8_fauna.png`, `a8_boss.png`, `a8_props.png` (Blender, from the exported files; the ground, arena and props sheets were looked at before the last recolour and rebuilt after it) and `eng5_*.png` (the game, build ee93618, on a pack of these files: all six arenas, The Harbourmaster, Undertow; all eight looked at, three of them, the Main Deck, Storm Deck and Gangways, after the recolour). The bake below |
| **Pack A9: world 6 complete** | `../assets/tex/w06_*` (ground set, a plain white gobo), `../assets/arena/w06_*` (six arenas), 17 props `mesh/w06_*`, the five Cinderkin and plant, `shift_boss`, `foreman` (`mesh/` and `anim/`), `design/enemies.json` (+7 rows), `design/bosses.json` (+2), `design/contracts.json` (6.1 to 6.12), `design/look.json` (world 6's ambient). 52 files, 2.5 MB | `sq_check.py` on the 31 mesh and clip files: no bad file. `content.py --check` passes (394 entries, 30.25 MB, with the coder's uncommitted `content.py`). Looked at: `captures/fable/a9_ground.png`, `a9_arenas_sheet.png`, `a9_fauna.png`, `a9_boss.png`, `a9_props.png` (Blender, from the exported files; the ground, arena and props sheets were looked at before the last relighting and recolour and rebuilt after) and `eng6_*.png` (the game, build d5bee63, on a pack of these files: all six arenas, the Shift Boss, The Foreman; all eight looked at, the Casting Floor, Conveyor Hall and Slag Heaps after the last change). The bake below |

| **Pack A10: world 7 (Fable, finished by Opus)** | `../assets/tex/w07_*` (ground set: red sand, glass sand, crystal bed, slate; a gobo), `../assets/arena/w07_*` (six arenas), 13 props `mesh/w07_*`, the five Facets, `the_gem`, `mirror_pillar`, `facet` (`mesh/` and `anim/`), `design/enemies.json` (+8 rows), `design/bosses.json` (+2), `design/contracts.json` (7.1 to 7.12) | Fable made all of it, its sheets (`captures/fable/a10_*.png`) and engine captures (`eng7_*.png`) before the owner paused it; the owner then said to go on without Fable (2026-11-27). Opus checked: `sq_check.py` on the 29 mesh and clip files, no bad file; `content.py --check` passes (450 entries, 33.22 MB); `a10_fauna.png` and `eng7_facet.png` looked at (Facet blooms to white at the play camera: to calibrate) |

| **Pack A12: world 9, The Brood Deep (Opus as planner)** | `../assets/tex/w09_*` (resin, membrane, chitin plate, acid pool; no sun), `../assets/arena/w09_*` (The Throat, Egg Hall, Acid Baths, The Lattice, Royal Antechamber, The Larder), props `mesh/w09_*`, `bladeguard`, `egg_cluster`, `reaver`, `carrier`, `royal_guard`, `queen_regent` (`mesh/` and `anim/`; the Hatchling and the Nurse wear the Skitter's and the Carrier's, the Queen's Guard the Royal Guard's), `design/enemies.json` (+9 rows), `design/bosses.json` (The Nurse, the Queen-Regent), `design/contracts.json` (9.1 to 9.12); generators `tools/art/make_w09.py`, `make_actors_w09.py`, `tools/rows/w09_rows.py` | `content.py --check` passes (575 entries, 40.4 MB). Looked at: `captures/fable/a12_*.png`, `eng9_*.png` (dark share 0.13 to 0.48). Balance: world 9's brood is its own kind (the Hatchling) at the deep's numbers; acid 15 a second; the Queen lighter and her chambers longer. Bake (2 seeds): 18 and 19 of 24 |
| **Pack A13: world 10, Brightacre Tower (Opus as planner)** | `../assets/tex/w10_*` (white marble, carpet, glass floor, server grille; the window-mullion gobo), `../assets/arena/w10_*` (The Lobby, Open Plan, Server Floor, The Atrium, Executive Suite, The Boardroom), props `mesh/w10_*` (27), fauna `mesh/intern`, `auditor`, `middle_manager`, `legal`, `hr_mech`, `director_pod`, `the_board`, `executive_decision` with clips; rows by `tools/rows/w10_rows.py` | Done 2026-11-28. No new sounds: the existing events stand in (the owner's word on sounds first) |
| **Pack A11: world 8, Greenfall City (Opus as planner)** | `../assets/tex/w08_*` (cracked asphalt, moss-eaten paving, tram steel, shallow flood; a plain white gobo: night), `../assets/arena/w08_*` (Crossroads, The Plaza, Parking Structure, Metro Mouth, Rooftop Garden, Arcade Row), 21 props `mesh/w08_*`, `creeper`, `stalker`, `hound`, `hound_alpha` (the collar light: the Alpha Hound and Alpha), `riotbot`, `podmortar`, `vine_arm`, `topiary` (`mesh/` and `anim/`), `design/enemies.json` (+9 rows), `design/bosses.json` (Alpha, Topiary), `design/contracts.json` (8.1 to 8.12); generators `tools/art/make_w08.py`, `make_actors_w08.py`, `tools/rows/w08_rows.py` | `content.py --check` passes (514 entries, 36.3 MB). Looked at: `captures/fable/a11_ground.png`, `a11_arena_*.png`, `a11_fauna.png`, `eng8_*.png`. The first night was too dark to read: `look.json` world 8 now moon 0.8 (was 0.25), ambient #263046 at 1.0 (was #141A28 at 0.5), fog 0.008, exposure 1.5. The tower blocks were 14 m and stood close enough to hide heroes: now 9 m and past the far corners only. Bake (2 seeds): 18 of 24 |

From pack A10 on the planner's work is Opus's (the owner, 2026-11-27: "continue without Fable, just do its work
yourself and try to emulate fable's level of detail and smarts").

World 3's and world 4's concept pictures are `concept/world_03_coldharbor.png` and `world_04_underglow.png`, made
with the plan. World 5 has none: it was built from `CONTENT` 1 and 3.5 and `ART_DIRECTION` 2 and 3.

**Changed outside world 6 in the A9 run:**

- `make_arenas.py` (world 6's pocket filler, `w06_slag_small`), `preview.py` (the three `a9_*` sheets). New:
  `tools/art/make_w06.py`, `make_actors_w06.py`, `tools/rows/w06_rows.py`.
- **World 4, on the coder's questions** (baked on build d5bee63, 10 seeds, careful):
  - BLACKOUT's `relightSeconds`: 3 to 10 (4.1, 4.4) and 4 to 12 (4.9). The runs take 77, 73 and 101 s, all 10 of 10;
    pars are now 90, 88 and 118. The rule stays as coded (progress kept when a hero steps off).
  - Old Shambles' `rule.raiseMax`: 2. At 5 the bot won 3 of 10; at 2, 7 of 10 (time 0.94 of par), three seeds dead
    inside 47 s. Before its verbs ran, 4.11 was 8 of 10. **World 4's budgets were set on a build with no Lantern
    aura, death cloud, tether or raising, and want a pass now that those run** (not done in this run).

**Changed outside world 5 in the A8 run:** `make_arenas.py` (world 5's pocket filler, `w05_crate`), `preview.py` (the
three `a8_*` sheets, their glow and ground colours). New: `tools/art/make_w05.py`, `make_actors_w05.py`,
`tools/rows/w05_rows.py` (it writes the enemy and boss rows too, a line a row).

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

| # | Type | Arena | Name |
|---|---|---|---|
| 5.1 | HOLD | Main Deck | All Hands |
| 5.2 | SWEEP | Pump Hall | Pipeline Review |
| 5.3 | SALVAGE | Crane Deck | Lost at Sea, Found on Site |
| 5.4 | RUSH | The Gangways | Bridging Finance |
| 5.5 | HUNT (spike) | Helipad | Headhunting |
| 5.6 | PAYDAY | Storm Deck | Liquid Assets |
| 5.7 | HAUL | Main Deck | Freight Forward |
| 5.8 | NEST | Pump Hall | Pest Control, Phase Five |
| 5.9 | LAST CALL (spike) | The Gangways | Abandon Ship (Pending Approval) |
| 5.10 | HOLD | Crane Deck | Heavy Lifting |
| 5.11 | Supervisor | Helipad | Harbour Dues (The Harbourmaster: Giant, Armoured) |
| 5.12 | Boss | Storm Deck | Deep Pockets (Undertow) |

| # | Type | Arena | Name |
|---|---|---|---|
| 6.1 | RUSH | Conveyor Hall | Continuous Improvement |
| 6.2 | HOLD | Casting Floor | Mould Breakers |
| 6.3 | SALVAGE | Slag Heaps | Waste Not |
| 6.4 | SWEEP | The Crucible | Melting Pot |
| 6.5 | HAUL (spike) | Rolling Mill | Through the Mill |
| 6.6 | PAYDAY | Casting Floor | Hot Money |
| 6.7 | NEST | Slag Heaps | Pest Control, Phase Six |
| 6.8 | HUNT | Conveyor Hall | Line Managers |
| 6.9 | RUSH (spike) | Rolling Mill | Crunch Time |
| 6.10 | LAST CALL | Stack Row | Burn Rate |
| 6.11 | Supervisor | Stack Row | Performance Review (Shift Boss: Giant, Volatile) |
| 6.12 | Boss | The Crucible | Constructive Dismissal (The Foreman) |

World 6 brings its kinds in over 6.1 to 6.5 (Cinder, Slagger, Bellows, Fixer, Ladler), with Skitters as the small
change. No Ladler is in a contract that ends when every enemy is dead (it walks at 1.6 and stands 12 m off).

World 5 brings its kinds in over 5.1 to 5.5 (Deckcrab, Arc Eel, Inker, Gullwing, Barnacle), with Skitters as the
small change (the Tidefolk cost 2 to 4 each) and a few Sporelings and Bursters. No Barnacle is in a contract that
ends when every enemy is dead (it never comes to the bot).

Worlds 1 and 2's tables are in `design/contracts.json` (and in this file's history). Each arena is used twice, never
for the same type; the second use has a `light`. World 3 brings its kinds in over 3.1 to 3.4 (Rimeling and Sledder,
Shardback, Ventworm, Frostmother) and mixes in Skitters, Bursters, Dustdevils, a Scrapback and a Maul.

### The bake (the planner's, 2026-11-27)

`python -I -B tools/rows/bake_w.py <world> --seeds 10`: `squadrant_headless --sim bake --level auto` of the build
in `build/desktop-dev` on a pack of these files, one player, the careful bot. Lines in `tools/rows/bake_w01.txt`,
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

**World 5** (`bake_w05.txt`, 10 seeds, the careful bot, build ee93618; no bleed-out). The arenas were rebuilt after
it with stronger lights and drier ground only: every prop, blocker, spawner and hazard is where it was.

| Contract | Finished | Time / par | Contract | Finished | Time / par |
|---|---|---|---|---|---|
| 5.1 HO | 10 | 0.83 | 5.7 HA (as HOLD) | 10 | 0.81 |
| 5.2 SW | 10 | 0.93 | 5.8 NE (as HUNT) | 9 | 0.51 |
| 5.3 SA (as HOLD) | 10 | 0.83 | 5.9 LC | 9 | 0.96 |
| 5.4 RU (as LAST CALL) | 10 | 0.96 | 5.10 HO | 10 | 0.83 |
| 5.5 HU | 10 | 0.85 | 5.11 SV | 9 | 0.88 |
| 5.6 PD | 10 | 0.96 | 5.12 BO | 10 | 0.84 |

World 5 is 117 of 120. Budgets are 0.36 of world 1's shapes (5.2 0.31, 5.4 0.28, 5.8 0.32, 5.12 0.28, 5.11 0.18).
5.2 takes 264 s (par 285) on the same beats that take 211 s in 4.2: I did not find out why. **What the bake does not
tell:** it ran on a build that, as far as I know (I did not read the simulation), has no code for this world's verbs: a
Deckcrab that never blocks, an eel's line that never burns, a Gullwing that can always be shot, and no wave,
lightning or edge (every run reported 0 hazard events on 5.11). When they
are wired the numbers above will be too kind and the budgets will want cutting. The Harbourmaster's row is weaker
than `CONTENT` wants for that reason turned round: with a bite as well as its charge and the Giant's slam the bot
lost 6 of 10 on the small pad, so the row has the charge alone (health 420, charge 14).

**World 6** (`bake_w06.txt`, 10 seeds, the careful bot, build d5bee63; no bleed-out). The arenas were rebuilt after
it with other lights and colours only: every prop, blocker, spawner and hazard is where it was.

| Contract | Finished | Time / par | Contract | Finished | Time / par |
|---|---|---|---|---|---|
| 6.1 RU (as LAST CALL) | 10 | 0.92 | 6.7 NE (as HUNT) | 10 | 0.59 |
| 6.2 HO | 10 | 0.85 | 6.8 HU | 10 | 0.92 |
| 6.3 SA (as HOLD) | 10 | 0.83 | 6.9 RU (as LAST CALL) | 10 | 0.91 |
| 6.4 SW | 10 | 0.92 | 6.10 LC | 10 | 0.97 |
| 6.5 HA (as HOLD) | 10 | 0.86 | 6.11 SV | 10 | 0.85 |
| 6.6 PD | 10 | 0.96 | 6.12 BO | 9 | 0.79 |

World 6 is 119 of 120. Budgets are 0.34 of world 1's shapes (6.4 0.24, 6.7 0.26, 6.9 0.28, 6.10 0.30, 6.11 0.18,
6.12 0.16). As with world 5, the build has no code that I know of for a trail, a split, a push or pull, a heal, lava,
conveyors or flame stacks, so these numbers are kind: a Slagger was one enemy of 200, not seven. The crushers of
the Rolling Mill did run. The Foreman's row is softer than first written (health 1350, its ladle 14 and a pool of
12 a second for 5 s): at 1600, 20 and 30 a second the bot lost 2 or 3 of 10 on the ring.

World 3's budgets are 0.45 to 0.60 of the same shapes in world 1. A Sledder's row has speed 3.0 and a `charge` of
speed 12 (`CONTENT` 3.3's 12 is the slide); the other rows have `CONTENT`'s numbers.

## For the coder

Nothing here was changed in `src/`, `shaders/`, `scripts/`, `tools/content.py`, `android/` build files or `web/*.js`.

000. **World 6 (pack A9).** The rows load and the twelve contracts play on build d5bee63. What the rows ask for:
   - **Splat names for world 6:** red `slag`, green `walkway`, blue `lava`. No hazard of world 6 uses a `where` on
     the splat (so the check passes without them): molten metal is given as shapes.
   - **Hazards with no code:** `lava` (a box `x`, `y`, `w`, `d` or a disc `radius`; `damage` 60 a second to anything
     in it, hero or enemy; each is also a "low" blocker, so feet stop at its lip and only a push, a pull or a belt
     puts a body in); `conveyor` (a box, `speed` 3 m/s along `direction`: it carries heroes, enemies, pickups and
     pools, and over the lip of the pit at its end); `flame-stack` (`radius` 3.2 round its `x`, `y`, `everySeconds`
     8, `warnSeconds` 1.2, `lastsSeconds` 2, `damage` 30 a second and `status` burn, to heroes and enemies,
     `phaseSeconds`). The Rolling Mill's `crusher`s are yours already; they name a `mesh` (`w06_hammer`).
   - **The bot** will need to keep off lava, lit stacks and a Ladler's pools once they hurt.
   - `cinder`: second attack `trail` (2 s of flame 1 m wide behind it, 12 a second, burn, heroes only).
   - `slagger`: `split` `on` death (`into` 2, `generations` 2, `healths` [80, 25], `scales`, `speeds`, `damages`;
     clip `special` for `seconds` 0.4 first, and an explosion in that time should hit what comes out).
   - `bellows`: `push` (a cone of `coneDegrees` 50 to `range` 9, `metres` 5, `overLowBlockers`: the one thing that
     puts a hero in a channel) then `pull` (`metres` 4, `afterPushSeconds` 1.2, clip `special`).
   - `fixer`: `fly` with `target` "most-hurt-enemy" and `fleeHeroesMetres` 8; `heal` (`perSecond` 40, `range` 6, a
     `beam` to its patient, clip `attack` held).
   - `ladler`: its `lob`'s `pool` works today; `maxPools` 3 (its fourth puts out its first).
   - `shift_boss` and `bosses.json` `supervisors`: its `rule` (`splitInto` 4, `generations` 3, `pieceCap` 24,
     `noSplitIn`: a piece that dies in a lit flame stack or in lava does not split; every piece Volatile).
   - `foreman` and `bosses.json`: placed at `sites.boss.at` and moved along `sites.boss.rail` (16 points; move
     `orbit` with `along`; `arenaRule.railSpeed` by phase); today it arrives at an edge and walks into the arena.
     `ladle` (bone `ladle`: hits on it while its clip is `windup` or `attack` count toward `healthShare` 0.05 of
     its health; then clip `special` for `stunSeconds` 4, it takes `selfDamageShare` 0.06, and `weakPoint.damageTimes`
     2.5 applies; otherwise its `front-armour` of 0.5 all round). Its second attack `pull` is the magnet (one
     hero dragged `metres` 6 toward the rail). The phases' lob counts and pools, the adds, `pitGrowsMetres`.
   - Contract types as before: 6.1 and 6.9 RUSH (`sites.rush`), 6.3 SALVAGE, 6.5 HAUL, 6.7 NEST.
   - **Hazard looks for world 6:** lava needs none (the ground and its light are the look; a body in it throws
     sparks); a belt is its mesh, the chevrons scrolling at `speed` if you can scroll a material, else nothing; a
     flame stack's warning is the red ring, its burn a ring of fire sprites `radius` wide and 1.5 m high.
00. **World 5 (pack A8).** The rows load and the twelve contracts play on build ee93618. What the rows ask for:
   - **Splat names for world 5:** red `rust` (the rusted grating), green `paint` (new: white paint), blue `water`
     (the sea). No hazard of world 5 uses a `where` on the splat today.
   - **Hazards with no code** (each arena's `hazards`): `edge` (outside the bounds: 30 damage, the hero put back at
     the edge; every arena but the Pump Hall); `lightning` (x, y of a mast, `radius` 3.5, `everySeconds` 24,
     `warnSeconds` 1.2, `damage` 25: a white disc, then a frame lit by `look.json` `worlds.5.sun.lightningStrength`);
     `wave-lane` (x, `w`, `d`, `everySeconds` 15, `warnSeconds` 2, `lastsSeconds` 1.6, `damage` 15, `pushMetres` 6,
     `direction` [0, 1], `phaseSeconds`: everything in the lane, hero or enemy, is pushed up it). `vent` and
     `crusher` are yours already; both now carry `phaseSeconds` (when in its cycle each fires) and the Crane Deck's
     crushers a `mesh` (`w05_load`, to drop from 9 m in the last 0.4 s of the warning and lift again).
   - **The Gangways' two gaps** are "low" blockers (sea): shots and flyers cross, feet do not.
   - `deckcrab`: move `flank` (`sideDegrees` 70); `defence.verb` "parry" (`whenAimedAt`, `aimConeDegrees` 12,
     `holdSeconds` 1, `damageTimes` 0.1 from the hero aiming, clips `windup` then `special`), `then` a `charge` of
     5 m at 11.
   - `arc_eel`: `pack` 2, `flank` with `apartMetres` 8; `tether` `to` "arc_eel" (40 a second across the line, a
     dash crosses unhurt); `onPartnerDeath` (Frenzied, a bite of 10, clip `special`).
   - `inker`: its `lob`'s `flightSeconds` 1.6, `pool` with `traction` 0.4 and no damage (a slick for 5 s),
     `screenInk` (`share` 0.33, `seconds` 3: ink over a third of the hit player's screen, an interface effect).
   - `gullwing`: move `dive` (`awaySeconds` 4 off the screen, a white `line` telegraph 30 m long, `diveSeconds`
     1.5, `shotOnlyInDive`); its `lob` drops `count` 3 along that line, `gapMetres` 6. Spawner kind `sky` would
     suit it; it arrives by `edge`.
   - `barnacle`: `grow` (`stages` 3 over `seconds` 12, `scales`, `healthShares`); `mine` (`armedAtStage` 3,
     `trigger` 5 m, `shards` 10 in a ring, 12 each, `range` 9).
   - `harbourmaster` and `bosses.json` `supervisors`: its `rule` (`parrySeconds`, `parryDamageTimes`,
     `overEdgeSeconds`, `overEdgeDamageTimes`).
   - `undertow`, `undertow_arm` and `bosses.json`: the boss placed at `sites.boss.at` (today it arrives at an edge
     and stays there, as The Mother Cap did); `arms` (six `undertow_arm`s at `sites.boss.arms`; one at no health
     lies down, clip `special`, and stands again after `regrowSeconds`; `headUpAfter` 3 down at once brings the head
     up for `headUpSeconds` 6, clip `special`, and `weakPoint.damageTimes` 2.5 on it; otherwise its `front-armour`
     of 0.5 all round is it being under the deck, clip `idle`); `arenaRule.waves` (the lanes' `everySeconds` by
     phase); the loops' `slam` `by` tentacles and `push` (a wave down a lane out of turn). A tentacle's slam should
     be a line 6 x 2.5 m along its facing; the row has a disc of 3 m until a slam can be a line.
   - Contract types as before: 5.3 SALVAGE, 5.4 RUSH (`sites.rush`: its gates are the bridges), 5.7 HAUL, 5.8 NEST.
   - **Your placeholders, my numbers:** vents fire by `phaseSeconds` when a hazard has one, else all together;
     magnets half a cycle apart (as you have it); thin ice cracks 1 s and holes 10 s (keep); a puff cap's fuse 0.25 s
     (keep); the Overhang's rock: every 6 s, 1.5 s of warning, radius 1.6, 25 (keep; I will put them in the arena's
     hazard row when I next rebuild world 1); a storm thickens fog to 2.5 times, the vignette by 0.15 and the weather's
     density to 2 times over its first 2 s. **Hazard looks** (all flat on the ground, none bloomed above 1.0 but the
     flash): a warning is the red of the telegraphs, a ring for a disc and an outline for a box, filling inward over
     `warnSeconds`; a vent's burst a white column 3 m high for 0.5 s; a crusher is its mesh coming down (or a dark
     box 2 m high where a row names none); a magnet's reach a thin cyan ring while it is on; thin ice's crack white
     lines, its hole the splat's water; a wave a white band 2 m deep moving up the lane; lightning one white frame
     and a scorch decal 3 s.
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

- Nobody has heard a sound or a song. Every world's fauna has its own voices since 2026-11-28 (packs S4 to S13).
- Every clip is procedural and was judged from single frames: seven new clip sets this run.
- Permafrost from the play camera is mostly its head, shoulders and the top of its doors (`a6_boss.png`,
  `eng3_permafrost.png`): the core shows best when it kneels. Its doors are bones but nothing drops them yet.
- World 3's arenas are close to the blocker limit (47 to 60 of 64): each work lamp is a blocker.
- `eng3_pump_station.png`, `eng3_loading_dock.png`, `eng3_tank_farm.png` and `eng3_permafrost.png` show the current ground and
  lamps. `eng3_frozen_lake.png`, `eng3_pipeline.png`, `eng3_whiteout_ridge.png` and `eng3_nanny_frost.png` may be from the
  first, bluer snow and weaker lamps (the PC crashed between captures and I cannot tell), and the Pipeline's and the
  Ridge's predate their last layout change; their maps in `a6_arenas_sheet.png` are current.
- The novice bot was not run on world 3, 4, 5 or 6.
- World 6 in the engine is orange all over even with the cool lamps (dark share 0.15 to 0.45, mean luminance 0.09
  to 0.16): the seat 1 hero's orange is close to the floor's (`eng6_casting_floor.png`). The numbers to turn:
  `make_w06.py`'s `BAY_S` (4.5) and `MOLTEN_S` (5.0), `look.worlds.6.grade.saturation` (1.14).
- The slag heaps are dark masses with little shape (`eng6_slag_heaps.png`); the belts are near black under their
  chevrons (`eng6_conveyor_hall.png`); the steel pillar's flanges are turned wrong (`a9_props.png`).
- `eng6_foreman.png` shows the boss walked into the ring, not on its rail. The white box in
  `eng6_rolling_mill.png` is the coder's crusher, not `w06_hammer`.
- The Crucible was checked for a body of radius 2.4 from its edges; The Foreman's is 2.2 and it should never leave
  the rail.
- World 5's engine pictures are dark (dark share 0.59 to 0.66, mean luminance 0.11 to 0.19, with the hero's lamp):
  wet deck plate gives little light back, and the sea is unlit black. The numbers to turn are `make_w05.py`'s
  `FLOOD_S` (7.0) and the floodlights' range (12 m), or `look.worlds.5.ambient.strength` (0.45).
- The worn paint is blotchy at the play camera's distance (`eng5_helipad.png`); the Storm Deck's middle lane is
  painted across the moon pool's grating.
- `eng5_undertow.png` shows the boss at the arena's edge with only its crest's lamps above the deck: its head up and
  its tentacles were judged from `a8_boss.png` alone. The Gullwing's wings are slabs (`a8_fauna.png`).
- The Storm Deck was checked for a body of radius 2.4 from its edges, not Undertow's 3.0 (it is rooted and should be
  placed, not walked in).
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
| Packs S2 to S13 | Done 2026-11-28 by Opus as planner (the band and eleven songs; every world's fauna voices; the hazards' sounds): `docs/PROGRESS.md`. Unheard |
| Packs A10 to A13 | Worlds 7 to 10, a world at a time, as A9 (world 9 has no sun: their arenas are lit by fixed lights alone); `worlds.json`; the concept pictures of worlds 5 to 10 |
