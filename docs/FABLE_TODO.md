# SQUADRANT — the planner's (Fable's) work: what is done, what comes later

State on 2026-11-27. The plan and everything the first coding phases need from the planner are made. **Nothing has
been handed to Opus**: the owner asked to stop before that.

## Done

| Thing | Where | Checked how |
|---|---|---|
| The plan | `PLAN.md`, `GAME_DESIGN.md`, `CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md`, `TECH_SPEC.md`, `subplans/P0..P9`, `../CLAUDE.md` (a stub P0 rewrites) | Read through; cross-references fixed as assets were made |
| The look target | `concept/look_B_animated.png` (placeholder HUD), `look_B_clean.png`, `look_numbers.txt`; the directions not chosen (`look_A_*`, `look_C_*`) | The owner picked B |
| World studies | `concept/world_02_rustwater.png`, `world_03_coldharbor.png`, `world_04_underglow.png` | Looked at; the fauna in them are stand-ins |
| Screen concepts | `concept/screen_title.png`, `screen_board.png`, `screen_briefing.png`, `screen_paystub.png`, `screen_locker.png` | Looked at |
| Pack A1 and A2: meshes, clips, ground, arena, effects | `../assets/` (`assets/README.md` lists every file) | All 39 mesh and clip files pass `tools/art/sq_check.py`; `captures/a1_actors.png` is rendered from the exported files; `a1_ground.png`, `a1_fx.png` looked at |
| SQ Stencil | `../design/vector_font.txt` | `captures/font.png` is drawn from the file |
| Design tables for P0 to P2 | `../design/` (`design/README.md`) | Every JSON file loads |
| Pack S1: sounds | `../assets/audio/` (146 files), `../design/audio.json` (69 events) | The generator's checks of `AUDIO_DIRECTION` 6 all pass. **Unheard** |

## Known weak points (the owner or the P1 gate will judge)

- The sounds are built to numbers and nobody has listened to them.
- The big glowing sacs of the Burster and Spitter are flat pink in the preview sheet; in the engine their glow is
  `look.json`'s `hdr.glowMaterialGain` to turn down.
- Animation clips are procedural and were judged from single frames, never in motion.
- The gobo repeats every 24 m; if the repeat shows in P1, the fix is a second read at another scale.
- The screen concepts use Roboto for small text and boxes where item pictures will go: icons are pack A3.
- `concept/look_B_animated.png`'s HUD still uses a placeholder font, not SQ Stencil.

## Later, by plan (each is the planner's, one phase ahead of the code)

| When | What |
|---|---|
| Before P4 | The rest of the tables: 58 weapons, `traits.json`, `mods.json`, `certs.json`, `mutators.json`, 29 power-ups, 11 gadgets, 9 suits; world 2's enemies and arenas |
| Before P5 | Pack A3: icons for every weapon family, gadget, suit, certification, power-up, mutator and mission type; the logo and app icon; per-hero helmets and packs |
| Before P6 | Packs S2 and S3: every remaining sound; the theme and ten songs in four layers (`design/songs/`) |
| P7, P8 | Packs A4 to A13 and S4 to S13: a world at a time (arenas, props, 45 more enemy kinds, supervisors, bosses, room tails), `bosses.json`, `worlds.json`, the other 119 contracts |

## Handing over

P0 can start as it stands: it needs `design/look.json` and `design/tuning.json` (there), the hero mesh (there), and
the sibling projects. The first message to the coder is `subplans/P0_fork_bootstrap.md` with `PLAN.md` section 0.
