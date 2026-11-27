# SQUADRANT — notes for Claude sessions

A stub until P0 rewrites it with the real commands. Nothing is built yet.

Read `docs/PLAN.md` first (its section 0 is the briefing), then `docs/PROGRESS.md` once it exists, then the subplan of
the phase at hand (`docs/subplans/P0..P9`). `GAME_DESIGN.md`, `CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md`
and `TECH_SPEC.md` by section. The look target is `docs/concept/look_B_animated.png`.

## Who does what (the owner's rule, 2026-11-26)

- **Fable 5.2** plans and makes every creative thing: design tables (`design/`), assets (`assets/`), the generators
  (`tools/art`, `tools/audio`), the docs, names, numbers, words, layouts.
- **Opus 5.5** only codes: `src/`, `shaders/`, `scripts/`, `tools/*.py` checkers, `android/`, `web/`, the workflow.
  It makes no creative decision: a missing one is a marked `PLACEHOLDER:` and a line in `PROGRESS.md`.
- **No subagents** unless the owner asks in the session.

## Owner's rules (they hold for every run)

- **PC runs are silent and off screen** (`--silent --offscreen`), on **at most 4 CPU cores** (`scripts\env.ps1`).
  Phones keep their sound.
- **Shared devices** (`docs/PLAN.md` 3): every adb command with `-s <serial>`; nothing device-wide; check the
  foreground app first; take the lock file in `D:\Stuff\DevFolder\Android_Games\Raveform\captures\locks\`; force-stop
  only `dev.squadrant.game` (and `.dev`); never stop a device script mid-step.
- Never edit, build or commit inside `..\Lightwell\`, `..\Raveform\`, `..\Glowtide\` or `..\Papermarch\`: read and copy.
- Downloads, the public GitHub repository, the first push, the Netlify project, every production deploy and any
  firewall rule need the owner's yes. The release key is the owner's to make. No destructive git or shell commands.
  A manual backup under `D:\Stuff\DevFolder\_backups\Squadrant\` before a major or breaking change.
- Short chat replies. A local web address given to the owner is the PC's LAN address, never `127.0.0.1`.
- An original game (`docs/PLAN.md` 0.9): no other game's names, characters, terms, music or interface.
- You cannot see motion or hear sound: report measurements, never that something looks, sounds or feels good.

## Conventions

- C++20, no exceptions, no RTTI, warnings are errors. `src/sim` is integers only, deterministic, no allocation after
  `World::init`.
- OpenGL ES 3.0 / WebGL 2; shaders `#version 300 es` with the prelude, validated by glslangValidator at build time. No
  constant arrays indexed by a variable. No heap allocation in the steady-state frame.
- Content is data: a weapon, enemy, power-up or contract is a row in `design/`, never a special case in code.
- Python that edits files: written with the Write tool, not a bash heredoc. Scripts run as `python -I -B`.
- Git: `C:\Program Files\Git\cmd\git.exe` (the PATH git is MSYS2's). Commit at working checkpoints. No remote until
  the owner's yes (P9).

## The planner's tools (Fable's; a coder runs only the checker)

| Task | Command |
|---|---|
| Check an asset file | `python -I -B tools\art\sq_check.py assets\mesh\hero.sqm` |
| Rebuild pack A1's meshes and clips (Blender 5.2, headless) | `& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 4 -P tools\art\make_actors.py` |
| Rebuild the ground set, gobo, arena and effect atlas | `python -I -B tools\art\make_ground.py`, `make_fx.py` |
| A sheet of every actor read back from its exported files | `blender -b --factory-startup -t 4 -P tools\art\preview.py -- --out captures\a1_actors.png --sheet actors` |
| The stencil font (`design\vector_font.txt`) and the screen concepts | `python -I -B tools\art\make_font.py`, `make_screens.py` |
| Rebuild pack S1's sounds | `python -I -B tools\audio\make_sfx.py` |
| The concept pictures | `docs\concept\look_scene.py` (Blender) then `look_post.py`; see the header of each |
