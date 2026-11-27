# SQUADRANT — the planner's (Fable's) work: what is done, what the coder is asked for, what comes later

State on 2026-11-27, after the run that made pack A2's last models, pack A3 and pack A4 (world 1 complete). Opus 5.5
has coded P0 to P9's code side; worlds 2 to 10 still stand on world 1's art (`PROGRESS.md`, "Waiting on the planner").

## Done

| Thing | Where | Checked how |
|---|---|---|
| The plan | `PLAN.md`, `GAME_DESIGN.md`, `CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md`, `TECH_SPEC.md`, `subplans/P0..P9`, `../CLAUDE.md` | Read through; cross-references fixed as assets were made |
| The look target | `concept/look_B_animated.png` (placeholder HUD), `look_B_clean.png`, `look_numbers.txt`; `look_A_*`, `look_C_*` | The owner picked B |
| World studies | `concept/world_02_rustwater.png`, `world_03_coldharbor.png`, `world_04_underglow.png` | Looked at; the fauna in them are stand-ins |
| Screen concepts | `concept/screen_title.png`, `screen_board.png`, `screen_briefing.png`, `screen_paystub.png`, `screen_locker.png` | Looked at |
| Pack A1: meshes, clips, ground, The Clearing, effects | `../assets/` (`assets/README.md`) | `sq_check.py`; `captures/a1_actors.png`, `a1_ground.png`, `a1_fx.png` looked at |
| Pack A2: the fight | the same; its pickups (`health_pack`, `heavy_ammo`, `powerup` + `powerup.sqa`) | `sq_check.py`; `captures/fable/a3_poses.png` (right side) rendered from the files and looked at |
| SQ Stencil | `../design/vector_font.txt` | `captures/font.png` |
| Design tables for P0 to P2 | `../design/` (`design/README.md`) | Every JSON file loads; `content.py --check` |
| Pack S1: sounds | `../assets/audio/` (146 files), `../design/audio.json` | The generator's checks pass. **Unheard** |
| **Pack A3: the interface** | `../assets/ui/`: `icons.png` + `icons.json` (115 icons), `logo.png`, `logo_mono.png`, `mark.png`, `paper_tile.png`, `stamps.png` + `stamps.json` (19), `app_icon/` (masters). The app icon is also **installed**: `android/app/src/main/res/mipmap-*/ic_launcher*.png` (15 files) and `web/icon-180/192/512.png`, the same names, sizes and colour modes as LIGHTWELL's that they replace. Eight crew-screen stances in `assets/anim/hero.sqa` (`pose_brick` … `pose_lucky`) | `captures/fable/a3_icons.png` (every icon at 96 and 32 px), `a3_brand.png` (logo on ink and paper, the icon's layers, a round and a squircle mask, the five legacy sizes, the browser sizes), `a3_paper.png` (a pay stub built from the set), `a3_poses.png`: all looked at. `hero.sqa`'s first five clips are byte-identical to before; `hero.sqm` is unchanged |
| **Pack A4: world 1 complete** | Arenas `../assets/arena/w01_root_maze`, `w01_twin_pools`, `w01_crash_site`, `w01_overhang`, `w01_nursery` (`.json` + `_splat.png`); props `w01_root_a/b`, `w01_stump`, `w01_wreck_hull`, `w01_wreck_panel`, `w01_cliff_a/b`, `w01_egg_mound`, `w01_egg`, `w01_reed`, `w01_lily`; `mauler_prime.sqm/.sqa`, `goremaw.sqm/.sqa`; `design/enemies.json` (+2 rows), `design/bosses.json` (new), `design/contracts.json` (1.1 to 1.12) | `sq_check.py` on all 54 mesh and clip files: no bad file. `content.py --check` passes (82 entries, 11.52 MB; it was 9.99). Looked at: `captures/fable/a4_boss.png`, `a4_prime.png`, `a4_props.png` (Blender, from the exported files), `a4_arenas_sheet.png` (each arena's ground mix and layout), `eng_*.png` (the game itself, the build of 2026-11-27, playing the new arenas from a pack made of these files). The bake below |

Generators: `tools/art/make_actors.py` (`--only mauler_prime,goremaw,w01_more,hero`), `make_arenas.py`, `make_ui.py
[--install]`, `preview.py --sheet a4_boss|a4_prime|a4_props|a3_poses`. The planner's bake helper is
`captures/fable/bake_pack.py`.

## World 1's contracts

| # | Type | Arena | Name | Second use of the arena |
|---|---|---|---|---|
| 1.1 | SWEEP | The Clearing | Site Survey | |
| 1.2 | HOLD | Twin Pools | Signal Check | |
| 1.3 | SWEEP | Root Maze | Root Cause Analysis | |
| 1.4 | NEST | The Nursery | Pest Control, Phase One | |
| 1.5 | SALVAGE (spike) | Crash Site | Asset Recovery | |
| 1.6 | PAYDAY | The Clearing | Petty Cash Run | golden hour |
| 1.7 | HAUL | Overhang | Chain of Custody | |
| 1.8 | HUNT | Root Maze | Performance Management | dusk |
| 1.9 | SWEEP (spike) | Twin Pools | Deep Clean | rain |
| 1.10 | LAST CALL | Crash Site | Last Bus Home | night fires |
| 1.11 | Supervisor | Overhang | Meet the Supervisor (Mauler Prime: Giant, Commanding) | storm light |
| 1.12 | Boss | The Nursery | Regional Review (Goremaw) | red dusk |

Each arena is used twice, never for the same type. 1.1 is P2's row, unchanged: it shows all five kinds once; 1.2, 1.3
and 1.4 then teach the Burster, the Hopper and the Maul (`CONTENT` 9 says one or two kinds at a time; the first
contract is the exception, kept because the owner has played it).

### The bake (the planner's, 2026-11-27)

`squadrant_headless --sim bake --seeds 10` of the build of that day on a pack of these files, one player, level 1 guns
(`--level auto` gives level 1 for all of world 1). `captures/fable/bake_w01.txt` has the lines.

| Contract | Careful: finished, time / par, downs a run | Novice: finished, time / par | Note |
|---|---|---|---|
| 1.1 SW | 10 of 10, 1.08, 0.2 | 8 of 10, 0.96 | unchanged row |
| 1.2 HO | 10 of 10, 0.85, 0 | 10 of 10, 1.05 | |
| 1.3 SW | **9 of 10**, 1.07, 0.3 | 8 of 10, 1.00 | seed 1002 goes down three times in a row at 108 s (wave 2's peak); three retunes of the later waves did not move it |
| 1.4 NE | (10 of 10 as HUNT, 0.46) | (10 of 10) | **not a bake of NEST**: no rule yet, played as a HUNT of four marks; par 200 is an estimate |
| 1.5 SA | (10 of 10 as HOLD, 0.81) | (10 of 10, 0.91) | **not a bake of SALVAGE**: played as a 100 s HOLD; par 230 is an estimate |
| 1.6 PD | 10 of 10, 0.96 | 10 of 10, 0.96 | |
| 1.7 HA | (10 of 10 as HOLD, 0.80) | (10 of 10, 0.90) | **not a bake of HAUL**: played as a 100 s HOLD; par 215 is an estimate |
| 1.8 HU | 10 of 10, 0.91, 0 | 10 of 10, 0.91 | |
| 1.9 SW | **9 of 10**, 1.08, 0.6 | 8 of 10, 1.00 | seed 1008 fails at 243 s (the fifth wave's start) |
| 1.10 LC | 10 of 10, 1.02, 0 | 10 of 10, 1.03 | |
| 1.11 SV, 1.12 BO | **not baked** | | the loader does not read `boss` (below); Mauler Prime's 800 and Goremaw's 2200 health and both pars are set by arithmetic against the stand-in that baked (about 8,400 and 11,900 health in the fight at one player) |

No run had a bleed-out. `GAME_DESIGN` 9 asks the careful bot to finish every seed: 1.3 and 1.9 are one seed short, and
the two bosses and the three new mission types wait for their code. Their retune is mine after the coder's bake.

## For the coder

Nothing here was changed in `src/`, `shaders/`, `scripts/`, `tools/content.py`, `android/` build files or `web/*.js`.

**First, or the campaign stops at 1.4:**

1. **`loadContract` leaves `bossKind` at -1 and has no fallback for a type without a rule.** With these rows in
   `contracts.json`, 1.11 and 1.12 (`"type": "boss"`) never spawn a boss and never end, and 1.4 (`nest`), 1.5
   (`salvage`) and 1.7 (`haul`) loop their waves for ever. Wanted: read `contracts.N.boss.kind` (an `enemies.json` id)
   and `contracts.N.boss.affixes.K` (affix ids); and until NEST, SALVAGE and HAUL have rules, run a written row of
   those types as `generateContract` already does (NE as HUNT, SA and HA as HOLD).

**Then, in any order:**

2. **NEST, SALVAGE, HAUL** (`GAME_DESIGN` 7). Their numbers are in the rows: `nest` (count, health, spawnEverySeconds,
   spawn mix, armourTimes, glowArcDegrees, glowTurnDegreesPerSecond), `salvage` (quota, crates, carrySpeedTimes,
   throwMetres), `haul` (speed, withinMetres, stops, stopSeconds). Their places are each arena's `sites` (`nests`,
   `crates`, `haul`; also `beacon`, `lamps`, `hunt`, `podReturn`, `boss`), which `tools/content.py`'s `arenas()` does
   not pack yet, nor `hazards` and `weather`. HOLD's beacon and LAST CALL's pod site are computed from the pod today;
   `sites.beacon` and `sites.podReturn` are where they were designed to be.
3. **`design/bosses.json`** is not in `GAME_TABLES`. It holds Mauler Prime's rule and Goremaw's three phases (at 100%,
   70%, 35%), its arena rule and its weak place. They need: the `burrow` move (today Goremaw chases; its `run` clip is
   it ploughing along under the soil, so that still reads), a `spawn` attack, phases by health share, the weak place
   (`weakPoint.damageTimes` while it is stuck), and the clip `special` while stunned after a missed lunge
   (`attacks.0.stunnedClip`).
4. **Arena fields the game does not read:** a blocker's `"low": true` (the Twin Pools' six pond circles: they should
   stop feet, not shots; today `blocked()` stops bullets over the water); spawner kinds `sky` (the Overhang's lip, 7)
   and `nest` (the Nursery's mounds, 6): the simulation uses `burrow` and `edge` only, so every arena also has those
   in every quadrant; hazards `deep-water` and `falling-prop`. Limits kept: at most 38 blockers (64 allowed), 22
   spawners (32), 14 fixed lights (24), 504 props (1024).
5. **`contracts.N.light`**: how an arena's second use differs (`sunColour`, `sunTimes`, `ambientTimes`, `wetnessAdd`,
   `fixedLightTimes` as multipliers on the world's `look.json` row, and `weather`: `spores`, `rain`, `embers`). `rain`
   and `embers` are new weather kinds; they draw as world 1's motes today.
6. **Pack A3 is not in the content pack** (`tools/content.py` reads `assets/tex`, `arena`, `fx` only). To use it:
   `assets/ui/icons.png` (1152 x 960, 8-bit grey coverage, 96 px cells; `icons.json` has each rect) drawn tinted where
   the screens draw boxes today: `fam_<family>` (autos, scatters, launchers, burners, arcs, longs, tools, oddjobs,
   sidearms), `gad_<gadget id>`, `suit_<suit id>`, `cert_<name>`, `pow_<power-up id>`, `mut_<name>`,
   `mis_<type>` (sweep, hold, haul, hunt, nest, salvage, blackout, rush, last_call, payday, supervisor, boss);
   `logo.png` for the title (1466 x 240, straight alpha); `stamps.png` + `stamps.json` and `paper_tile.png` for the
   pay stub and the work order (`a3_paper.png` shows the intent: stars struck in ink red `#D8342A`, turned a few
   degrees).
7. **The crew screen's turntable:** `hero.sqa` has a looping stance a hero, `pose_<hero id>` (30 frames at 30).
8. **The pickups:** `health_pack`, `heavy_ammo` and `powerup` (bone `spin`, clip `idle`; its core is a seat-glow
   material: tint it with the power-up's `pillar` colour) are in the pack; I found no use of them in `src/game`.
9. **Seen in the engine captures, for whoever owns the shader:** (a) bark and rock props draw near black: the Root
   Maze's roots and stump, and also The Clearing's trunk and log of pack A1 (`captures/fable/eng_root_maze.png`,
   `eng_goremaw_800.png`); every material that does it has roughness 0.85 or more, the ones that draw well 0.5 or
   less. (b) Ground with wetness 1.0 draws black, not water: the ponds use 0.8 for now; a deep-water tint in the
   sky's shade colour would let them go back to 1.0. (c) Goremaw under the Accountant is white in every frame I
   captured (`eng_goremaw_500.png`): the two-frame hit flash never ends at 30 hits a second; a boss needs a flash that
   is capped or scaled.
10. `subplans/P9` step 5 names a `tools\make_icon.py`: not needed, `python -I -B tools\art\make_ui.py --install`
    writes the launcher and browser icons.

## Known weak points (the owner or a gate will judge)

- The sounds are built to numbers and nobody has listened to them. Mauler Prime and Goremaw use the Maul's events
  until pack S4.
- Animation clips are procedural and were judged from single frames, never in motion: Goremaw's six clips and the
  eight stances above all.
- Mauler Prime was not caught in an engine capture (it had not walked into view); it was looked at in Blender only.
- The eight stances differ by lean, crouch and head: the arms hold the gun in all of them (the gun hangs from the
  torso), so they are quieter than a turntable could be.
- The icons are flat pictograms judged at 96 and 32 px on ink; nobody has seen them in a screen.
- PAYDAY's "fragile, fast, harmless scrap-carriers" (`GAME_DESIGN` 7) are not a kind yet: 1.6 trickles Skitters.
- The gobo repeats every 24 m. `concept/look_B_animated.png`'s HUD still uses a placeholder font.

## Not made yet

| When | What |
|---|---|
| With pack A3, later | Per-hero helmets and packs (every hero is `hero.sqm`); the twelve affix marks of `affixes.json` (`mark`) |
| Before P4's content | The rest of the tables: 58 weapons, `traits.json`, `mods.json`, `certs.json`, `mutators.json`, 29 power-ups, 11 gadgets, 9 suits; world 1's shop weapon models |
| Packs S2 to S13 | Every remaining sound; the theme and ten songs in four layers (`design/songs/`) |
| Packs A5 to A13 | Worlds 2 to 10, a world at a time: ground set, gobo, six arenas, props, five kinds, supervisor, boss, `worlds.json`, twelve contracts each; the concept pictures of worlds 5 to 10 |
