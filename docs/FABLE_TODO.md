# SQUADRANT — the planner's (Fable's) work: what is done, what the coder is asked for, what comes later

State on 2026-11-27, after pack A5 (world 2, Rustwater Flats). Packs A3 and A4 are wired in and committed (`4f49a78`);
A5 is in the tree, not committed. Worlds 3 to 10 still stand on world 1's art.

## Done

| Thing | Where | Checked how |
|---|---|---|
| The plan | `PLAN.md`, `GAME_DESIGN.md`, `CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md`, `TECH_SPEC.md`, `subplans/P0..P9`, `../CLAUDE.md` | Read through; cross-references fixed as assets were made |
| The look target, world studies, screen concepts | `concept/` | The owner picked look B; the rest looked at |
| Packs A1, A2 | `../assets/` (`assets/README.md`) | `sq_check.py`; `captures/a1_*.png`, `captures/fable/a3_poses.png` (the pickups) looked at |
| SQ Stencil; pack S1 (146 sounds) | `../design/vector_font.txt`; `../assets/audio/`, `../design/audio.json` | `captures/font.png`; the sound generator's checks. **Unheard** |
| Pack A3: the interface | `../assets/ui/`, the installed app icon, eight stances in `hero.sqa` | `captures/fable/a3_*.png` looked at |
| Pack A4: world 1 complete | five arenas, eleven props, Mauler Prime, Goremaw, their rows, contracts 1.1 to 1.12 | `captures/fable/a4_*.png`, `eng_*.png` looked at; the bake below |
| **Pack A5: world 2 complete** | `../assets/tex/w02_*` (ground set and gobo, 2.4 MB), `../assets/arena/w02_*` (six arenas), 18 props `mesh/w02_*`, the five Scrapshells, `repo_man`, `hoarder` and `hoarder_bare` (`mesh/` and `anim/`), `design/enemies.json` (+7 rows), `design/bosses.json` (+2), `design/contracts.json` (2.1 to 2.12). 4.14 MB in all | `sq_check.py` on all 88 mesh and clip files: no bad file. `content.py --check` passes (143 entries, 16.38 MB). Looked at: `captures/fable/a5_ground.png`, `a5_arenas_sheet.png`, `a5_fauna.png`, `a5_boss.png`, `a5_props.png` (Blender, from the exported files) and `eng2_*.png` (the game, the build of 2026-11-27, on a pack of these files: all six arenas, The Hoarder; The Repo Man is only a shadow in its picture). The bake below |

World 2's concept picture is `concept/world_02_rustwater.png`, made with the plan (`ART_DIRECTION` 7).

Generators: `tools/art/make_actors.py`, `make_arenas.py` (also the library: `fbm`, `save_material`, `Arena`),
`make_ui.py`, `make_w02.py`, `make_actors_w02.py`, `preview.py --sheet …`. The planner's working files are in
`captures/fable/`: `bake_w.py <world>` (packs and bakes), `w02_rows.py` (how world 2's rows were written and scaled).

**Changed in world 1 this run** (all five arenas of pack A4 were rebuilt; The Clearing is as it was):

- Trunks stand on the far side only (the coordinator's note: a trunk on the camera's side hid the fight).
- The way in from every `edge` spawner is kept 8 m wide, and `make_arenas.py` now proves on the simulation's 0.5 m
  grid that every `burrow` spawner (a body of r 0.5) and every `edge` spawner (a Maul's r 1.8; the boss's radius in
  a boss arena) can reach the pod. It found two real faults: in **The Nursery** a wall stone stood in front of the
  left and the right edge, where Goremaw arrives, and a mound in front of the top and bottom ones (the two stones
  are gone and the arena has left and right edges only); the Dune Bowl had the same and was fixed before delivery.
- Mauler Prime and Goremaw hit less hard and with longer warnings (a 4 m disc now takes 1.0 to 1.1 s); Goremaw's
  burrow has a cooldown of 8 s (it had none: the default is 3); `adds.everyHealthShare` is in `bosses.json` as asked;
  1.11's and 1.12's waves are 0.8 and 0.85 of what they were; pars 1.2 165, 1.11 100, 1.12 125.

## The contracts

| # | Type | Arena | Name | # | Type | Arena | Name |
|---|---|---|---|---|---|---|---|
| 1.1 | SWEEP | The Clearing | Site Survey | 2.1 | SWEEP | Salt Pan | Salvage Rights |
| 1.2 | HOLD | Twin Pools | Signal Check | 2.2 | RUSH | Tanker Graveyard | Critical Path |
| 1.3 | SWEEP | Root Maze | Root Cause Analysis | 2.3 | HOLD | Crusher Yard | Hold Music |
| 1.4 | NEST | The Nursery | Pest Control, Phase One | 2.4 | HUNT | Dune Bowl | Headcount |
| 1.5 | SALVAGE (spike) | Crash Site | Asset Recovery | 2.5 | SALVAGE (spike) | Wreck Row | Write-Off |
| 1.6 | PAYDAY | The Clearing | Petty Cash Run | 2.6 | PAYDAY | Salt Pan | Loose Change |
| 1.7 | HAUL | Overhang | Chain of Custody | 2.7 | NEST | Dune Bowl | Pest Control, Phase Two |
| 1.8 | HUNT | Root Maze | Performance Management | 2.8 | HAUL | Wreck Row | Goods in Transit |
| 1.9 | SWEEP (spike) | Twin Pools | Deep Clean | 2.9 | RUSH (spike) | Magnet Field | Fast Track |
| 1.10 | LAST CALL | Crash Site | Last Bus Home | 2.10 | LAST CALL | Tanker Graveyard | Close of Business |
| 1.11 | Supervisor | Overhang | Meet the Supervisor (Mauler Prime) | 2.11 | Supervisor | Magnet Field | Repossession (The Repo Man: Giant, Swift) |
| 1.12 | Boss | The Nursery | Regional Review (Goremaw) | 2.12 | Boss | Crusher Yard | Asset Management (The Hoarder) |

Each arena is used twice, never for the same type; the second use has a `light` (a time of day or weather). World 2
brings its kinds in over 2.1 to 2.4 (Scrapback and Dustdevil, then Magnetick, then Sandjaw and Junkhurler) and mixes
in world 1's Skitters, Spitters, Bursters and a Maul.

### The bake (the planner's, 2026-11-27)

`python -I -B captures/fable/bake_w.py <world> --seeds 10`: `squadrant_headless --sim bake --level auto` of the build
of that day on a pack of these files, one player, the careful bot. Lines in `captures/fable/bake_w01.txt` and
`bake_w02.txt`. No run of either world had a bleed-out.

| Contract | Finished | Time / par | Note | Contract | Finished | Time / par | Note |
|---|---|---|---|---|---|---|---|
| 1.1 SW | 10 of 10 | 1.08 | | 2.1 SW | 10 of 10 | 1.08 | |
| 1.2 HO | 10 of 10 | 0.81 | | 2.2 RU | 10 of 10 | 1.01 | runs as LAST CALL |
| 1.3 SW | **8 of 10** | 1.33 | one seed dies at 50 s; **one stalls to the 900 s limit with 84 kills** (see For the coder 2); the eight that finished average 1.11 | 2.3 HO | 10 of 10 | 1.03 | |
| 1.4 NE | 10 of 10 | 0.46 | runs as HUNT: par 200 is NEST's estimate | 2.4 HU | 10 of 10 | 0.87 | |
| 1.5 SA | 10 of 10 | 0.93 | runs as HOLD | 2.5 SA | 10 of 10 | 0.82 | runs as HOLD |
| 1.6 PD | 10 of 10 | 0.96 | | 2.6 PD | 10 of 10 | 0.96 | |
| 1.7 HA | 10 of 10 | 0.88 | runs as HOLD | 2.7 NE | 10 of 10 | 0.47 | runs as HUNT: par 205 is NEST's estimate |
| 1.8 HU | 9 of 10 | 0.90 | | 2.8 HA | 10 of 10 | 1.02 | runs as HOLD |
| 1.9 SW | 9 of 10 | 1.06 | | 2.9 RU | 10 of 10 | 0.96 | runs as LAST CALL |
| 1.10 LC | 10 of 10 | 0.98 | | 2.10 LC | 9 of 10 | 0.97 | |
| 1.11 SV | 8 of 10 | 0.86 | was 4 of 10 before the retune | 2.11 SV | 9 of 10 | 0.88 | was 0 of 6 with Sandjaws in its first wave |
| 1.12 BO | 8 of 10 | 0.86 | was 5 of 10 | 2.12 BO | 10 of 10 | 1.10 | |

World 2 is 118 of 120; world 1 is 112 of 120. `GAME_DESIGN` 9 asks for every seed: 1.3, 1.8, 1.9, 1.11, 1.12, 2.10
and 2.11 are short of it, and what stands between most of them and it is in For the coder 1. The novice bot on world
2 (6 seeds, **with** `--level auto`, so not `GAME_DESIGN` 9's "without upgrades"): 54 of 72 finished.

World 2's budgets are 0.42 to 0.80 of the same shapes in world 1. Two kinds are tamer in `enemies.json` than
`CONTENT` 3.2 says, and say so in their rows: the Scrapback's door lets 0.4 of a bullet through (at 0.2 the bake
stalled: the bot never goes round it), and the Dustdevil is 6.4 m/s and bites for 7 while it can only chase.

## For the coder

Nothing here was changed in `src/`, `shaders/`, `scripts/`, `tools/content.py`, `android/` build files or `web/*.js`.

1. **The bots do not step off a burrow's ring.** Every early death in 2.11, 2.4 and 1.12 that I traced went away
   when burrowers were taken out or their landing made lighter, not when anything else changed. With a bot that
   leaves the ring (a 1.0 to 1.5 s warning, a 1.6 to 4 m ring) the Sandjaw's numbers can go back toward `CONTENT`'s.
   The same for a boss's red disc: Mauler Prime, Goremaw and The Hoarder now give 1.0 to 1.1 s for a 4 to 4.5 m disc.
2. **1.3 stalls on one seed in ten** (`bake_w.py 1 --only 3 --seeds 10`: "FAILED in 900 s, 84 kills"): something is
   alive that the bot cannot reach or does not look for. The arena passes the reach check for r 0.5 and r 1.8.
3. **World 2's verbs with no code**, by row:
   - `dustdevil`: move `orbit` (range, band, `dartEverySeconds`, `dartSpeed`). Today it chases.
   - `magnetick`: attack `pull` (`seconds`, `dragSpeed`, `bendsBulletsMetres`, `ignoredBy`, `holdClip`). Today its
     wind-up shows and nothing follows: it is a bullet sponge that keeps its range.
   - `junkhurler`: move `rooted` (speed 0 works) and `spawnBeyondMetres` 18: it should arrive at the spawner
     furthest from the squad.
   - `scrapback`: `defence.ignoredBy` (blast, pierce, flame, arc go through the door).
   - `sandjaw`, `repo_man`: `move.stuckSeconds` and `stuckClip` (stuck above for 2 s after it surfaces, clip `special`).
   - `hoarder`: `bareMesh` (`hoarder_bare`, the same skeleton and clips) and `bosses.json`'s phases: `onEnter` (the
     container bursts), `flee` to a junk pile, `shield` (a new shell from the pile, `healShare`), the piles
     themselves (`arenaRule.pileHealth`, the arena's `sites.boss.piles`), `weakPoint.when` "bare".
   - `repo_man`'s rule (`towMetres`) and Mauler Prime's (`wallStunTimes`) in `bosses.json`'s `supervisors`.
4. **World 2's hazards** are in each arena's `hazards` (not packed): the storm (`dark`, every 40 s, view 10 m), oil
   (`slick` where the splat's green is over 0.5; Burn lights it), the Crusher Yard's `crusher` (its box, every 8 s,
   1.5 s of warning, 60) and the Magnet Field's two `magnet`s (radius 9, 5 s on and 7 off, taking turns; the plate
   steel on the ground is their reach). **The splat's channels mean other things in world 2** (red rust sand, green
   oil, blue plate steel): nothing of world 1's "mud slows" may be read from green there.
5. **RUSH** (`GAME_DESIGN` 7): `contracts.N.rush` (gates, `killsToOpen`, `hordeEverySeconds`) and the arena's
   `sites.rush` (start, end, gates). The Tanker Graveyard is 80 m long, the flow field's limit (160 cells of 0.5 m).
6. **Weather** `dust` (every world 2 arena) draws as world 1's motes today.
7. **Still open from pack A4's list:** NEST, SALVAGE and HAUL rules with the arenas' `sites`; spawner kinds `sky` and
   `nest`; `contracts.N.light` (and `rain`, `embers`); the crew screen's stances; ground wetness 1.0 drawing black
   (the ponds and the Flats' rustwater use 0.8).
8. **Seen in the engine captures of world 2:** the pod reads orange there (`eng2_salt_pan.png`: its hull mirrors
   the warm ambient); The Hoarder under fire is white in its picture (`eng2_hoarder.png`; the build I ran may be
   older than the hit-flash fix); the sand met the salt in hard-edged blotches (the height blend), which suits
   cracked salt but is the shader's to judge. My first salt and sand were too bright and too orange under world 2's
   1.4 sun and 0.42 exposure (rust fauna vanished on the sand): both are darker and calmer now
   (`eng2_dune_bowl.png`, `eng2_crusher_yard.png` are the second version; the other `eng2_` pictures the first).

## Known weak points (the owner or a gate will judge)

- Nobody has heard a sound. World 2's kinds use world 1's events (Skitter, Spitter and Maul voices) until pack S5.
- Every clip is procedural and was judged from single frames: fourteen new clip sets this run.
- The Repo Man is a Sandjaw with four things bolted on; at Giant size they read in Blender (`a5_fauna.png`, bottom
  row, partly out of frame), and it was not seen in the engine.
- World 2's arenas are sparse by design (129 to 142 props against world 1's 435 to 504): "bleached, hard, hot". The
  owner may find them empty.
- `eng2_dune_bowl.png` predates the last change to the Dune Bowl's rim (ten dunes, not eleven); its map
  (`a5_arenas_sheet.png`) is current.
- The icons have not been seen in a screen by me. PAYDAY's scrap-carriers are not a kind yet (1.6 and 2.6 trickle
  Skitters and Dustdevils).

## Not made yet

| When | What |
|---|---|
| With pack A3, later | Per-hero helmets and packs; the twelve affix marks of `affixes.json` |
| Before P4's content | 58 weapons, `traits.json`, `mods.json`, `certs.json`, `mutators.json`, 29 power-ups, 11 gadgets, 9 suits; worlds 1 and 2's shop weapon models |
| Packs S2 to S13 | Every remaining sound; the theme and ten songs in four layers |
| Packs A6 to A13 | Worlds 3 to 10, a world at a time, as A5; `worlds.json`; the concept pictures of worlds 5 to 10 |
