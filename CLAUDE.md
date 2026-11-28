# SQUADRANT — notes for Claude sessions

Read `docs/PLAN.md` first (its section 0 is the briefing), then `docs/PROGRESS.md` (phase status, measured numbers, choices
made for the owner, open questions; its P9 section and `docs/RELEASE_CHECKLIST.md` say where the release stands), then the subplan of the phase at hand (`docs/subplans/P0..P9`). `GAME_DESIGN.md`,
`CONTENT.md`, `ART_DIRECTION.md`, `AUDIO_DIRECTION.md` and `TECH_SPEC.md` by section; `docs/FABLE_TODO.md` for the planner's
side. The look target is `docs/concept/look_B_clean.png` (`look_B_animated.png` with a placeholder HUD).

## Commands (PowerShell 7, repository root; every script dot-sources `scripts\env.ps1`: 4 cores, the tool paths)

| Task | Command |
|---|---|
| Third-party sources (SDL and ENet cloned from RAVEFORM's local checkouts at the pinned commits; Khronos headers from the NDK) | `scripts\fetch-deps.ps1` |
| The content pack (design tables and assets checked, packed; the build runs it) | `python -I -B tools\content.py [--out x.sqpack] [--check]` |
| Build desktop (`dev` = RelWithDebInfo, `debug` = Debug + GL debug context) | `scripts\build-desktop.ps1 [-Config dev\|debug] [-Clean]` |
| Run desktop (silent and off screen unless `-Sound` / `-Watch`) | `scripts\run-desktop.ps1 [-Config dev] [-NoBuild] [-AppArgs '...'] [-Screenshot x.png] [-Frames N] [-Res 2400x1080] [-Small]` |
| Every check without a device: the content check, unit tests (core, the pack, the net layers), the room server | `scripts\test.ps1 [-NoBuild]` |
| Build the APK (the pack first, into `build\content\`, which Gradle packs as an asset; `$env:SQ_APP_ID_SUFFIX = '.dev'` installs beside a GitHub build) | `scripts\build-android.ps1 [-Config dev\|debug\|release] [-Offline]` |
| Install and launch on a device (lock, foreground checks) | `scripts\deploy-android.ps1 -Serial moto\|tablet\|<serial> [-NoBuild] [-AppArgs '...']` |
| The emulator (the owner, 2026-11-28: tests there, not on the owner's 12R): boot it silent and off screen, then deploy to `emulator-5560`; a contract from the arguments needs `--frames` | `& "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd Squadrant_API35 -no-window -no-audio -gpu host -no-boot-anim -no-snapshot -port 5560`; `scripts\deploy-android.ps1 -Serial emulator-5560 -AppArgs '--bot careful --contract 10.4 --frames 4800'`; stop it with `adb -s emulator-5560 emu kill` |
| Benchmark on a device | `scripts\bench-android.ps1 -Serial moto -Scenario bench_idle\|bench_horde\|bench_play [-Seconds 60] [-Warmup 180] [-AppArgs '--tier low']` |
| Screenshot of a device (SQUADRANT in front only) | `scripts\capture-android.ps1 -Serial moto [-Out x.png]` |
| 20 background/foreground cycles | `scripts\lifecycle-android.ps1 -Serial moto` |
| The browser build (Emscripten from `D:\Stuff\DevFolder\emsdk`, shared: only read it) -> `build\web\site\` (with `index.data`, the pack) | `scripts\build-web.ps1 [-Clean]` |
| Serve it on port 8095 with the co-op room server, to this PC and the private networks (RAVEFORM 8080, GLOWTIDE 8091, PAPERMARCH 8092, LIGHTWELL 8093, CRUMBKINS 8094) | `scripts\serve-web.ps1 [-Build] [-ThisPcOnly]` (Node: `scripts\serve_web.mjs`) |
| Co-op: two desktop peers over UDP on this PC (bots, pictures in `captures\p3\`) | `scripts\coop-pc.ps1 [-Frames 1500]` |
| Co-op in two headless Chromes (the server running) | `node tools\web_check.mjs http://127.0.0.1:8095/ captures\p3\web_host coop-host` and, at once, `... captures\p3\web_join coop-join` |
| The headless checks of the modes | `build\desktop-dev\squadrant_headless.exe --sim overtime --players 4`, `--sim daily --days 30`, `--net soak --minutes 3 [--netsim loss=0.05,jitter=80]` |
| Audio: every event posted, every sample used; a run's mix into a file and its numbers | `python -I -B tools\audio_wiring.py`; `squadrant.exe --offscreen --fixed-step --frames 3600 --contract 3.1 --bot careful --render-audio x.wav`, then `python -I -B tools\wav_metrics.py x.wav` |
| The band: a song in a layer into a file (no pack, fast); the songs' levels measured into `design/songs.json` | `build\desktop-dev\squadrant_headless.exe --render-music S,L [--seconds 20] --out x.wav` (S 0 the theme .. 10, L 0 Idle, 1 Work, 2 Rush, 3 Boss); `python -I -B tools\audio\music_levels.py` |
| The flash audit (four bots and `bench_horde`, with and without REDUCE FLASHING; about 5 minutes) | `scripts\flash-audit.ps1 [-NoBuild]` |
| ASan + UBSan (tests and headless only; llvm-mingw's `bin` on PATH) | `scripts\build-desktop.ps1 -Sanitize`, then `build\desktop-asan\squadrant_tests.exe` and `squadrant_headless.exe` |
| The campaign bake (every contract, two seeds) | `build\desktop-dev\squadrant_headless.exe --sim campaign --seeds 2 --level auto [--policy novice --world 5]` |
| The browser build in a headless, muted Chrome at a sideways iPhone's size with touch | `node tools\web_check.mjs http://localhost:8095/ captures\web boot` |
| The release key (made 2026-11-28 with `-Generate`: `keys\` holds it and its password, gitignored; never make another) | `scripts\release-key.ps1 [-Generate] [-SecretsOnly] [-NoBuild]` |

App arguments: `--scenario play|bench_idle|bench_horde|bench_play|sim_hash`, `--contract 4.3` (the contract a `--frames` run plays), `--bot careful|novice|reckless`, `--coop host|join:<ip>|join:<code>|join:list`, `--coop-start N`, `--render-audio x.wav`, `--music S,L` (the band held on a song and layer), `--tier-probe` (the first launch's tier probe anywhere), `--rebuild-gl-at N`, `--pack x.sqpack`, `--seed N`, `--picture
<name>`, `--tier low|medium|high`, `--screenshot x.png`, `--frames N`, `--strip K`, `--strip-step S`, `--res WxH`,
`--dp-scale`, `--set name=value` (any name of the pack's table: `hero.runSpeed`, `look.camera.pitchDegrees`), `--silent`,
`--no-audio`, `--offscreen`, `--fresh`, `--reduce-flashing`, `--no-hud`. On Android they come from the `args` intent extra
(debuggable builds); in a browser `?args=...`. Desktop exit codes: 0 ok, 1 start-up failed (a missing or bad pack is one),
2 bad arguments, 3 GL errors, 4 benchmark invalid, 5 capture failed, 6 flow test failed, 7 a lint failed. Log tags:
`SQUADRANT`, `SQBENCH`, `SQSIM`, `SQLIFE`, `SQNET`, `FLOW`. Keys: WASD or arrows move, Space dash, Q gadget, E swap, F
Overtime, P pause, Esc back, F1 the debug line. Touch: fixed sticks (the aim stick at the centre of the buttons' arc, the move stick mirrored); a finger anywhere in a side takes
that side's stick, the left side moves, the right aims.

## Who does what (the owner's rule, 2026-11-26)

- **Fable 5.2** plans and makes every creative thing: design tables (`design/`), assets (`assets/`), the generators
  (`tools/art`, `tools/audio`), the docs, names, numbers, words, layouts.
- **Opus 5.5** only codes: `src/`, `shaders/`, `scripts/`, `tools/*.py` and `*.mjs` checkers, `android/`, `web/`, the
  workflow. It makes no creative decision: a missing one is a marked `PLACEHOLDER:` and a line in `PROGRESS.md`.
- **No subagents** unless the owner asks in the session.

## Owner's rules (they hold for every run)

- **PC runs are silent and off screen** (`--silent --offscreen`), on **at most 4 CPU cores** (`scripts\env.ps1`).
  Phones keep their sound.
- **Shared devices** (`docs/PLAN.md` 3): every adb command with `-s <serial>`; nothing device-wide; check the
  foreground app first; take the lock file in `D:\Stuff\DevFolder\Android_Games\Raveform\captures\locks\`; force-stop
  only `dev.squadrant.game` (and `.dev`); never stop a device script mid-step.
- Never edit, build or commit inside `..\Lightwell\`, `..\Raveform\`, `..\Glowtide\`, `..\Papermarch\` or `..\Crumbkins\`:
  read and copy.
- Downloads, the public GitHub repository, the first push, the Netlify project, every production deploy and any
  firewall rule need the owner's yes. The release key is the owner's to make. No destructive git or shell commands.
  A manual backup under `D:\Stuff\DevFolder\_backups\Squadrant\` before a major or breaking change.
- Short chat replies. A local web address given to the owner is the PC's LAN address, never `127.0.0.1`.
- An original game (`docs/PLAN.md` 0.9): no other game's names, characters, terms, music or interface.
- You cannot see motion or hear sound: report measurements, never that something looks, sounds or feels good.

## Conventions

- C++20, no exceptions, no RTTI, warnings are errors. `src/sim` (P2) is integers only, deterministic, no allocation
  after `World::init`.
- Content is data: every number comes from the pack's table (`core/tuning.h`, `tun()`), every mesh and clip from the pack
  (`content/`). A weapon, enemy, power-up or contract is a row in `design/`, never a special case in code.
- OpenGL ES 3.0 / WebGL 2; shaders `#version 300 es` with the prelude (`shaders/prelude*.glsl`; `src/gfx/frame.h` mirrors
  its Frame block), validated by glslangValidator at build time and embedded. No constant arrays indexed by a variable.
  No heap allocation in the steady-state frame (benchmarks report `heap_allocs`).
- Python that edits files: written with the Write tool, not a bash heredoc (backslashes get mangled); the sibling
  projects' files have CRLF line ends. Scripts run as `python -I -B`.
- Git: `C:\Program Files\Git\cmd\git.exe` (the PATH git is MSYS2's). Commit at working checkpoints. No remote until
  the owner's yes (P9).

## The planner's tools (Fable's; a coder runs only the checkers)

| Task | Command |
|---|---|
| Check an asset file | `python -I -B tools\art\sq_check.py assets\mesh\hero.sqm` |
| Rebuild pack A1's meshes and clips (Blender 5.2, headless) | `& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup -t 4 -P tools\art\make_actors.py` |
| Rebuild the ground set, gobo, The Clearing and the effect atlas; world 1's other five arenas | `python -I -B tools\art\make_ground.py`, `make_fx.py`; `make_arenas.py [--only w01_nursery]` (maps in `captures\fable\`) |
| Pack A3: the icon atlas, logo, paper and stamps (`assets\ui\`); `--install` also writes the launcher and browser icons | `python -I -B tools\art\make_ui.py [--install]` |
| Pack A4's actors and props; their sheets | `blender ... -P tools\art\make_actors.py -- --only mauler_prime,goremaw,w01_more`; `preview.py -- --out x.png --sheet a4_boss\|a4_prime\|a4_props\|a3_poses` |
| Pack A5, world 2: its ground set, gobo and arenas; its actors and props; their sheets | `python -I -B tools\art\make_w02.py [--no-ground] [--only w02_salt_pan]`; `blender ... -P tools\art\make_actors_w02.py [-- --only scrapback,props]`; `preview.py -- --out x.png --sheet a5_fauna\|a5_boss\|a5_props` |
| Pack A6, world 3, the same | `python -I -B tools\art\make_w03.py [--no-ground] [--only w03_frozen_lake]`; `blender ... -P tools\art\make_actors_w03.py [-- --only rimeling,props]`; `preview.py -- --out x.png --sheet a6_fauna\|a6_boss\|a6_props` |
| Pack A7, world 4, the same | `python -I -B tools\art\make_w04.py [--no-ground] [--only w04_mirror_pool]`; `blender ... -P tools\art\make_actors_w04.py [-- --only sporeling,props]`; `preview.py -- --out x.png --sheet a7_fauna\|a7_boss\|a7_props` |
| Pack A8, world 5, the same | `python -I -B tools\art\make_w05.py [--no-ground] [--only w05_helipad]`; `blender ... -P tools\art\make_actors_w05.py [-- --only deckcrab,props]`; `preview.py -- --out x.png --sheet a8_fauna\|a8_boss\|a8_props` |
| Pack A9, world 6, the same | `python -I -B tools\art\make_w06.py [--no-ground] [--only w06_crucible]`; `blender ... -P tools\art\make_actors_w06.py [-- --only cinder,props]`; `preview.py -- --out x.png --sheet a9_fauna\|a9_boss\|a9_props` |
| Pack A10, world 7, the same | `python -I -B tools\art\make_w07.py [--no-ground] [--only w07_...]`; `blender ... -P tools\art\make_actors_w07.py`; `preview.py -- --out x.png --sheet a10_fauna\|a10_boss\|a10_props` |
| Packs A11 and A12, worlds 8 and 9 (Opus as planner): the rows, then the ground and arenas, then the actors | `python -I -B tools\rows\w08_rows.py` (`w09_rows.py`); `python -I -B tools\art\make_w08.py [--no-ground] [--only w08_...]` (`make_w09.py`); `blender ... -P tools\art\make_actors_w08.py` (`make_actors_w09.py`); `preview.py -- --out x.png --sheet a11_fauna\|a11_props\|a12_fauna\|a12_props` |
| Pack A13, world 10 (Opus as planner), the same | `python -I -B tools\rows\w10_rows.py`; `python -I -B tools\art\make_w10.py [--no-ground] [--only w10_...]`; `blender ... -P tools\art\make_actors_w10.py [-- --only intern,props]` |
| A sheet of every actor read back from its exported files | `blender -b --factory-startup -t 4 -P tools\art\preview.py -- --out captures\a1_actors.png --sheet actors` |
| The stencil font (`design\vector_font.txt`) and the screen concepts | `python -I -B tools\art\make_font.py`, `make_screens.py` |
| Rebuild the sounds (packs S1 and S4 to S13: `assets\audio\`, `design\audio.json`) | `python -I -B tools\audio\make_sfx.py` |
| The songs (pack S3): `design\songs.json` into `src\audio\songs.inc`; then their levels by render (rebuild between) | `python -I -B tools\audio\make_songs.py`; `python -I -B tools\audio\music_levels.py` |
| The concept pictures | `docs\concept\look_scene.py` (Blender) then `look_post.py`; see the header of each |
