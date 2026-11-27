# SQUADRANT — progress

Read `PLAN.md` first. This file is the state: phase status, measured numbers, deviations from the plan, choices made for
the owner, what waits on the planner, open questions.

## Phases

| Phase | State | Date | Commit |
|---|---|---|---|
| Planning, look target, packs A1/A2 (part) and S1 (Fable 5.2) | Done | 2026-11-26/27 | `1396111` |
| P0 Fork and bootstrap | **Done on the PC and in the browser; the Moto's steps not run (no phone reachable)** | 2026-11-27 | see `git log` |
| P1 The look | Not started | | |

## P0 — fork and bootstrap (2026-11-27, Opus 5.5)

Copied from: LIGHTWELL's working tree at `254dc1d` (2026-11-26), RAVEFORM's at `6759ff5` (2026-11-25). SDL 3.4.20 and ENet
1.3.18 cloned from RAVEFORM's local checkouts at their pinned commits (`scripts/fetch-deps.ps1`; no download).

What exists:

- LIGHTWELL's shell, renamed (`TECH_SPEC` 1.1): app loop, SDL window and GL context, captures, benchmarks, lifecycle, the
  HDR targets, bloom and composite, the stroke-line and glow renderers, the signed-distance UI batch, the layout lint's UI
  layer, the audio device, platform glue (haptics, refresh rate, present timestamps, the updater's native side, the
  browser glue), every script, the Android project, the browser shell, the release workflow.
- RAVEFORM's net layers that know no game, renamed: `src/net/wire.*` (UDP, the loopback network, the condition simulator,
  the browser's WebRTC wire), `enet_remap.h`, `link.*`, `sync.*` (clock sync only), `lobby.*` (beacon on UDP 47787, game
  port 47788, magic `SQ01`, the beacon's last two bytes are the contract's world and rank, room codes); `web/net.js`,
  `web/netlify/` (the room server), `scripts/serve_web.mjs`, `tests/coop_server_check.mjs`. The activity has RAVEFORM's
  multicast lock and Android 17 local-network request; the manifest its permissions.
- `tools/content.py` and the content pack (`TECH_SPEC` 9.2): the design tables flattened into one sorted table of 698
  values (`tun("hero.runSpeed")`, `--set name=value`), the font, 31 meshes and 8 clip sets, each checked by the planner's
  reader. The build writes it beside the program; the APK carries it as an asset; the browser preloads it (`index.data`).
- `src/content/`: the pack and the `.sqm` / `.sqa` readers. `src/gfx/renderer.*`: the debug ground (a metre grid with
  the axes) and meshes in their rest pose with vertex colour, occlusion, seat tint, seat and faction glow, a sun, ambient,
  rim and fog. `src/game/game.*`: the debug arena (the player's hero in seat 1 and three more, four Skitterkind kinds and
  the Maul, weapons at each hero's `grip`), the camera of `GAME_DESIGN` 2 from `design/look.json`, the hero moved by WASD
  or a floating left stick at `hero.runSpeed`, turned by a floating right stick, the frame time in SQ Stencil.

### Exit checks

| Check | Result |
|---|---|
| `build-desktop.ps1`, `build-android.ps1 -Config dev`, `build-web.ps1` from a clean tree | **Pass**. APK 3.08 MB (`libmain.so` 0.79 MB, the pack 0.97 MB); `index.wasm` 0.9 MB |
| `scripts\test.ps1` | **Pass**: the content check; 1,119 unit checks (args, png, the pack, the tuning table and `--set`, every mesh and clip set, damaged files refused; the wire under 5% loss and 80 ms jitter: 1,902 of 2,000 arrived, 620 out of order, largest datagram 52 bytes; clock sync 2 ms off with 0-80 ms jitter; the beacon fuzz: 0 of 100,000 random datagrams accepted; every room code both ways); the room server check |
| The debug scene on Windows | **Pass**: `captures\p0\desktop.png` (2400x1080, silent, off screen) |
| The debug scene in headless Chrome | **Pass**: `captures\p0\web\boot.png` at 844 x 390 CSS px x3 (a sideways iPhone, touch), canvas 2532x1170, WebGL 2, HDR target R11F_G11F_B10F, no error |
| The debug scene on the Moto, `bench_idle` on the Moto | **Not run**: no phone attached or visible over wireless debugging (`adb devices`, `adb mdns services`, 2026-11-27 morning) |
| No `lightwell`, `LW_`, `raveform`, `RF_` outside comments naming the source | **Pass** (the sweep left only comments that cite a sibling, and the local paths `fetch-deps.ps1` clones from) |
| Desktop `bench_idle` (informational: the hidden window is throttled to 32 Hz) | 0 heap allocations a frame; 25 draw calls; main thread submit 0.11 ms P95 |

### Deviations from the plan

- **LIGHTWELL's mixer, synth and band are not carried.** They are LIGHTWELL's game (its glass bank, its songs, a mixer built
  round the band's beat). P0 has a silent `audio::Mixer` behind the real audio device (so its timing is measured from the
  start); P2 writes the sample voices and buses of `TECH_SPEC` 7.2 and 7.3 and re-copies from LIGHTWELL what it reuses (the
  reverb, the limiter, the band's engine for P6). `TECH_SPEC` 1.2 said to copy them now.
- **`net/peer.*` and `net/bots.*` are not copied yet.** They depend on RAVEFORM's session and simulation (`TECH_SPEC` 1.3
  listed them as game-free; they are not). P3 writes them with the session.
- **`ids.gen.h` is not written.** Nothing needs ids yet; the content hash is in the pack's header, which the game reads.
- **No headless tool yet** (`squadrant_headless`): there is no simulation to run. P2 adds it.
- The composite still uses LIGHTWELL's lens numbers (`src/gfx/post.cpp`, marked PLACEHOLDER); P1 grades to `look.json`.
- `scripts\` keeps LIGHTWELL's device scripts renamed (deploy, bench, capture, lifecycle and the rest); they run against
  `dev.squadrant.game` but have not been run yet.

### Choices made for the owner

- Desktop frames default to 2400x1080 landscape; the dp scale of a frame is its short side over 432 (the Moto: 2.5).
- The browser page asks a phone held upright to turn sideways.
- The app's version is 0.1.0.

### Waiting on the planner

- The app icon and the browser's icons are still LIGHTWELL's (pack A3).

### Open questions for the owner

- `PLAN.md` section 2, Q1 to Q8 (asked 2026-11-27; P1 goes on while they are open).
