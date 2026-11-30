# SQUADRANT — progress

Read `PLAN.md` first. This file is the state: phase status, measured numbers, deviations from the plan, choices made for
the owner, what waits on the planner, open questions.

## Phases

| Phase | State | Date | Commit |
|---|---|---|---|
| Planning, look target, packs A1/A2 (part) and S1 (Fable 5.2) | Done | 2026-11-26/27 | `1396111` |
| P0 Fork and bootstrap | **Done on the PC and in the browser; the Moto's steps not run (no phone reachable)** | 2026-11-27 | see `git log` |
| P1 The look | **Built and measured on the PC and in the browser; the Moto, the tablet and the owner's look check wait** | 2026-11-27 | see `git log` |
| P2 The fight | **Done on the PC and in the browser** (bots; no person has played it on a phone) | 2026-11-27 | `6bc8e7c` |
| P3 Four players | **Two PC peers over UDP and two browser pages over WebRTC pass; phones not run** | 2026-11-27 | `e39fb73`, `c778380` |
| P4 The content engine | **Every mission rule and affix; 119 contracts generated (placeholders for the planner's rows)** | 2026-11-27 | `46b1d18` |
| P5 Meta and screens | **Done on the PC** (flow test, layout lint at 2400x1080) | 2026-11-27 | `46b1d18` |
| P6 Audio | **Wiring complete (146 of 146 events, 315 of 315 samples); the band and eleven songs; every world's fauna voices and the hazards' sounds (2026-11-28); unheard** | 2026-11-28 | see `git log` |
| P7, P8 Worlds | **The code: each world's light and grade, OVERTIME, the DAILY. The worlds' own packs (A4 to A13) are the planner's and not made** | 2026-11-27 | `de01bf2` |
| P9 Polish and release | **Every part without an owner step: sanitizers, the flash audit, the tier setting and probe, the update pill, docs. The repository, the key, Netlify and the phones wait on the owner** | 2026-11-27 | see `git log` |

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

- (Done since: the app icon and the browser's icons are SQUADRANT's own, the Sweep ring in the four seat colours.)

## P1 — the look (2026-11-27, Opus 5.5)

What exists:

- The pack carries the ground set, the splat map, the gobo, the effect atlas (PNG, decoded by `core/png_decode.*`, bit-exact
  against Pillow), the arena (`SQAR`) and the atlas's sprite table (`content/assets.*`).
- `game/anim.*`: clip sampling (looping and held), the two-clip blend, the upper-body aim turn, bones to the world, attach
  points, a weapon's bones under the hand.
- `gfx/renderer.*` and the shaders: the ground (four materials by the splat map and their heights, wetness, the
  battlefield layer), static props instanced a draw per mesh, skinned actors through an RGBA32F bone texture, the sun's
  shadow map fitted to the camera's footprint and snapped to its texels (16/1024/2048 by tier), the gobo, the sky ambient,
  the rim, effect lights binned into 16 x 9 screen tiles (8 a tile, Low 4), the concept's fog (a scattering layer 14 m
  deep, Henyey-Greenstein g 0.55: `shaders/lit.glsl`), instanced effect quads (billboard, streak, standing, flat,
  oriented; additive and premultiplied), stamps into the battlefield layer, bloom of what passes white, the grade of
  `look.json`'s world row, shock rings.
- `game/fx.*`: muzzle flashes, tracers, the fire stream, explosions, sparks, splashes, bolts, smoke, casings that stamp
  where they land, rings, glows, goo and scorch stamps, spores, decals (seat rings), timed effect lights.
- `game/scene.*`: actors posed by their clips, weapons in hand, the Accountant's barrels turning, deaths whose parts fly
  with the last hit's push, bounce and sink.
- `game/game.*`: three ways to run: `play` (the hero on the sticks among a small cast), the picture `concept` (the
  target's moment from `docs/concept/look_scene.py`: its four heroes and guns, its crowd, the Maul, the rocket, the chain,
  the flame, its flora), `bench_horde` (four heroes turning and firing, 150 enemies walking in and dying at the rate they
  arrive, an explosion a second, a Sweep ring every 8 s).

### Exit checks

| Check | Result |
|---|---|
| `concept` at 2400x1080, High: dark share within 0.05 of 0.152, mean luminance within 0.04 of 0.387 | **Pass, at the edges**: dark share 0.108, mean luminance 0.351 (`captures\p1\concept.png`) |
| `concept` on the Moto and the tablet | **Not run**: no phone reachable this session |
| Seat rings and tracers in a greyscale copy | Not run (`tools\greyscale.py` is not written yet) |
| `bench_horde` on the Moto (late share, worst frame, GPU and main-thread P95) | **Not run** (no phone). Desktop, informational (hidden window throttled to 32 Hz): 0 heap allocations a frame, 67 draw calls, 286 instances at most, 390 particles, 25 lights, submit 0.19 ms P95 |
| `web_check.mjs horde` (new mode: `bench_horde` at the phone size) | Renders, no error, Medium and Low tiers; the page's work 4.7 ms a frame on Low. Headless Chrome on this PC runs at 32 frames a second whatever the tier (Low at a tiny size gives 32 too), so the 55 frames a second check cannot be read here |
| Lost context, 20 cycles on the Moto | Not run (no phone) |
| Shaders through glslangValidator | **Pass** (the build validates every one) |
| Builds | **Pass**: desktop, `build-web.ps1` (`index.wasm` 0.9 MB), `build-android.ps1 -Config dev` (APK 8.29 MB: the pack is 6.1 MB with the textures) |
| `scripts\test.ps1` | **Pass**: 1,182 checks (new: the rest pose at the instance, a looping clip wraps, the aim turn leaves the legs) |

### Calibrations (measured, not chosen)

- **Exposure:** the engine's light units against the concept's: `look.json`'s exposure x 2.71 (`kSceneToLook`,
  `src/game/game.cpp`) is what puts `concept` inside both bands (an exposure sweep: x 2.5 gave 0.136 / 0.331, x 3.0
  gave 0.071 / 0.377).
- **Ambient:** `look.json`'s ambient strength is read as the sky's radiance against the sun (world 1's 0.22 is the
  concept's 1.3 sky over its 6.4 sun), so the engine's flat ambient is colour x strength x pi. With the plain value the
  shaded sides were black (dark share 0.30).
- **Bloom:** only what the exposure takes past white blooms (as `look_post.py`), and the weights keep `look.json`'s total
  (1.2) when a tier drops levels. Unthresholded it washed the frame (mean luminance 0.68).
- **Fog:** the concept's fog is a scattering volume lit by the sun, not a flat colour; mixing toward `look.json`'s fog
  colour lifted the frame by 0.38 in mean luminance.

### Differences from the target (for the owner's look check)

- The pod reads blue: its metal mirrors the blue sky ambient (the concept's showed the bright scene round it).
- No pond on the left: the concept's water is its own terrain dip; the arena's splat map has none there.
- Fewer bright bits than the target: its spent casings, hex sparks and extra tracers are not in the picture's script.
- Earth reads more orange than the target's olive brown (the ground set under the warm sun; the planner's).
- The concept's flora is placed by its own rules in the picture only; play uses the arena's 492 props.

### Placeholders

- The spores' colour (`look.json` has none): pale green in `game.cpp`.
- Shake: decays at 3 a second, 0.25 m at most (`look.feel` has no shake row yet); none in pictures.
- `bench_horde`'s enemy mix and speeds (mostly Skitters, at most three Mauls) are the script's, not `design/`.

### Not done in P1 (open)

- ~~The first-launch tier probe~~: done in P9 (see there).
- The `fx_*` strips; `tools\picture_compare.py` and `tools\greyscale.py` (the seat rings in greyscale).
- ~~The flash audit~~: done in P9.
- Every device check (no phone reachable).

### Open questions for the owner

- `PLAN.md` section 2, Q1 to Q8 (asked 2026-11-27; P1 goes on while they are open).
- The look check (P1's owner checkpoint): `captures\p1\concept.png` beside `docs\concept\look_B_clean.png`.

## P2 — the fight (2026-11-27, Opus 5.5)

What exists: `src/sim` (60 Hz, integers only, fixed pools, no allocation after `World::init`): heroes (run, dash, shield,
two slots and SWAP, heat, ammunition, gadget, Overtime), the six weapons' patterns and projectiles, one `damage()`, Burn
and Shock, the five enemies' verbs, elites, telegraphs, the director (beats, shapes, burrow arrivals), the Sweep,
pickups, crates, power-ups, insurance claims, downs and revives; three bot policies. `squadrant_headless` (bake,
determinism, soak, stress, hash). The mixer (sample voices, seven buses, the duck, a limiter). The view (events into
actors, effects, lights, stamps, sounds) and the HUD of `ART_DIRECTION` 8.5.

| Check | Result |
|---|---|
| Bake 1.1 | careful bot 10 of 10 at 1.08 x par; novice 8 of 10 |
| Determinism; soak | 0 mismatches; 0 allocations, peak 112 alive |
| Desktop and browser hash after 3,600 ticks | the same (`sim_hash`) |
| Played by a person | **Not yet** (the owner's P2 checkpoint, "the fun") |

## P3 — four players (2026-11-27, Opus 5.5)

**Deviation from `TECH_SPEC` 8.1 (soft sync):** the host runs the one simulation; a client sends its inputs 60 times a
second (with press counters, so a tap survives a lost packet) and draws the host's world from 20 Hz snapshots that
carry the events between them (`src/game/coop.*`). Simpler than lockstep with rollback, and a slow client cannot stall
the others; the cost is a client's own hero answering one round trip late.

What exists: the CO-OP screen (HOST, the rooms heard, a four-symbol code pad), the LOBBY (four seats, the host's
contract from the board, READY, START), discovery by beacon on the Wi-Fi, room codes, the browser's room server and
WebRTC (RAVEFORM's `web/net.js`, served locally by `scripts\serve_web.mjs`), a client that leaves goes down where it
stood, the host leaving ends the contract with the pay earned so far. `--coop host|join:<ip>|join:<code>|join:list`
and `--coop-start N` drive it from the command line.

| Check | Result |
|---|---|
| Loopback soak, host and three bot clients, 3 min clean | 0 malformed; 3,599 snapshots each; enemy error 0.18 m mean, 0.61 m worst |
| The same, 2 min at 5% loss, 80 ms jitter, 40 ms delay | 0 malformed; 394 kbit/s worst second a client; enemy error 0.25 m mean, 2.43 m worst (in `test.ps1`, 1 min) |
| Fuzz: 20,000 random datagrams as snapshots | 0 accepted, no crash |
| Two desktop peers over real UDP (`scripts\coop-pc.ps1`) | joined, started with two seats, both pictured mid-fight (`captures\p3\`); the host saw the client leave and its hero go down |
| Two headless Chromes through the local room server (`web_check.mjs coop-host` and `coop-join`) | the joiner found room 9PDQ in the list, joined over WebRTC, the contract started; both pictured (`captures\p3\web_*`) |
| Four phones; two pages on a draft deploy | **Not run** (no phone reachable; no Netlify until the owner's yes) |

Not done: OVERTIME and the DAILY in co-op (the lobby starts board contracts only).

## P4, P5 — the content engine, meta and screens (2026-11-27, Opus 5.5)

Mission rules over the one director: HOLD, HUNT, LAST CALL, PAYDAY, BOSS and the supervisor; all twelve affixes. The
save (versioned, checksummed, `.bak`, localStorage on the web), the economy (pay, deductions, stars, Parts, levels,
rank) and every screen of `GAME_DESIGN` 10 (notice, title, board, briefing, locker, crew, settings, pause, pay stub,
requisition). The flow test walks a fresh save through 1.1, the pay stub, a requisition, a level-up and 1.2 (21 steps);
every screen passes the layout lint at 2400x1080. Campaign bake, careful bot at the expected gun levels: 109 of 120.

## P6 — audio (2026-11-27, Opus 5.5)

- Every event of `design/audio.json` is posted and every sample used: `tools\audio_wiring.py` (in `test.ps1`) reports
  69 of 69 and 146 of 146. Wired in this phase: weapon tails, casings, hero steps, a large enemy's steps, idle voices,
  shield and metal hits, the ring telegraph, the pay stub's paper, typing and deduction.
- `--render-audio x.wav` writes the mix of a run to a file (no device, so it is silent) for `tools\wav_metrics.py`.
- The room: RAVEFORM's and LIGHTWELL's feedback delay network on a send from every bus but music and the interface, set
  per world from `look.json`'s `reverb` row (tail, low-pass colour, send). The squad's guns: a one-pole low-pass by
  distance, 12 kHz at 5 m to 3 kHz at 25 m.
- The mix, measured (`--render-audio`, 60 s of contracts 1.1, 3.1 and 9.1, the careful bot, `captures\p6\fight_*.wav`,
  with the room): a make-up of +1.0 dB before the limiter (`kMakeupDb`, swept 0 to 9 dB) and a ceiling of -1.5 dBFS on
  the samples. True peak -2.4, -1.2, -1.2 dBTP (pass, at most -1); the limiter held 0, 3.8 and 4.4% of the time (pass,
  under 5%); 0 clipped samples (pass). Loudness -25.5, -20.9, -19.7 LUFS integrated: **short of -16 to -12**. More
  make-up buys loudness only by limiting (+6 dB: -17 LUFS but 11% limited and -0.7 dBTP): the Big bus's peaks set the
  ceiling. The fix is the planner's: the bus levels in `design/audio.json` (Big against the rest) and the music bus,
  which has no songs yet.

Not done: music (pack S3, the planner's: the theme and ten songs in four layers); the Moto's 10-minute callback soak;
the files for the owner's ears (`captures\p6\` holds the three fight renders).

## P7, P8 — the worlds, OVERTIME, the DAILY CONTRACT (2026-11-27, Opus 5.5; code only)

- Each contract is lit and graded by its world's row of `look.json`. `--contract 4.3` plays a contract in a `--frames`
  run (`captures\p8\world_N.png`).
- OVERTIME: endless beats on the world's first SWEEP contract once the world is cleared and at rank 5; the budget grows
  by `modes.overtimeBudgetGrowth` a beat (capped at x64); the best beat is kept. `squadrant_headless --sim overtime`:
  four careful bots 157 to 165 beats in an hour (peak 150 alive = the cap, never over); one bot 14 beats (about 5 min).
- DAILY CONTRACT at rank 8: the UTC date picks the contract and the fight's seed, the same on every device; the best pay
  is kept. `--sim daily`: 30 dates from 2026-11-27, 30 finished.
- The board has DAILY and OVERTIME beside BACK (dimmed until open).

### The campaign bake (2026-11-27, the generated contracts)

`squadrant_headless --sim campaign --seeds 2 --level auto --policy careful` (one player, Standard, the two guns at the
level the pay buys by then; `captures\bake\campaign_careful.txt`): 216 of 240 runs finished, 37 outside 0.8 to 1.3 x par.

| World | Runs finished | Outside the window | Time vs par (median) | Not always finished |
|---|---|---|---|---|
| 1 | 24 of 24 | 4 | 0.96 | - |
| 2 | 23 of 24 | 4 | 0.95 | 2.12 BO 1/2 |
| 3 | 24 of 24 | 4 | 0.87 | - |
| 4 | 21 of 24 | 4 | 0.95 | 4.2 SW, 4.9 SW, 4.12 BO (1/2 each) |
| 5 | 24 of 24 | 2 | 0.98 | - |
| 6 | 22 of 24 | 1 | 0.96 | 6.11 BO 0/2 |
| 7 | 22 of 24 | 3 | 0.95 | 7.3 SW, 7.5 LC (1/2 each) |
| 8 | 20 of 24 | 5 | 0.96 | 8.1 SW, 8.2 HO, 8.4 SW, 8.9 HU (1/2 each) |
| 9 | 19 of 24 | 4 | 0.96 | 9.2 SW 0/2; 9.4 HU, 9.11 BO, 9.12 BO (1/2 each) |
| 10 | 17 of 24 | 6 | 0.96 | 10.7 SW 0/2; 10.1 SW, 10.4 HO, 10.9 HU, 10.11 BO, 10.12 BO (1/2 each) |

The novice bot at level 1 (no upgrades): world 1, 22 of 24 finished; world 5, 9 of 24 (`GAME_DESIGN` 9 wants world 1
finished and world 5 failed). These are the generated stand-ins on world 1's arena and fauna: the planner's rows and
packs replace them, and their bake is P7's and P8's again.

### Waiting on the planner (Fable) for P7 and P8

Worlds 2 to 10 have only their `look.json` rows. Everything else of `subplans/P7` and `P8` is the planner's to make
first: packs A4 to A13 (ground sets, gobos, arenas with their fixed lights, props, 45 enemy kinds, supervisors, bosses
and The Board), S4 to S13 (their sounds, songs and room tails), `worlds.json`, `bosses.json`, `mutators.json`, the
other 58 weapons, 26 power-ups, gadgets, suits, certifications and the 119 contract rows. Until then:

| Placeholder | Where |
|---|---|
| Worlds 2 to 10 stand on world 1's ground, arena, props and fauna; only light and grade are theirs | `Game::readLook` |
| The sunless worlds (4, 5, 6, 9) get a dim light in their fauna's glow (their arenas' own lights do not exist) | `Game::readLook` |
| Every weather kind draws as world 1's motes in one colour; "none" draws nothing | `view.cpp` |
| 119 of 120 contracts are generated from `CONTENT` 9's mission table, read at 0.3 of their index on the difficulty curve | `generateContract` |
| The DAILY draws from worlds 1 to 3 with no mutators | `dailyContractIndex` |
| The rank curve; a Part a new star; the requisition's three offers | `screens.cpp` |
| OVERTIME: four careful bots outlast an hour because the alive cap bounds the density; the growth needs a health term or a lower cap (a tuning call) | `design/tuning.json` `modes` |

## P9 — polish and release, the parts that need no owner step (2026-11-27, Opus 5.5)

| Item | Result |
|---|---|
| Sanitizers (`scripts\build-desktop.ps1 -Sanitize`: ASan and UBSan) | Nothing reported on the unit tests, determinism, a four-seat bake, the co-op soak at 5% loss, four Dailies, world 10's campaign and the stress run |
| The flash audit (`scripts\flash-audit.ps1`) | A Sweep's white overlay and x6 HDR rings lifted the frame by 0.31: five swings in a second alone, seven with four players. Now the rings at 0.2 (0.12 reduced) and the overlay 4% (none reduced): four bots on 1.1 and `bench_horde`, with and without REDUCE FLASHING, at most 3, 3, 2, 2 swings in a second: **pass** |
| REDUCE FLASHING | Turning it off works again (it was OR'ed into the argument for good) |
| The tier (`TECH_SPEC` 5.9) | A LOW / MEDIUM / HIGH setting (the header of SETTINGS); a change rebuilds every GL object between frames. The first launch's probe on a phone: `bench_horde`'s scene behind a loading card, muted, a second a tier from High down, the first under 2% late frames saved. `--tier-probe` runs it anywhere (desktop: High kept, the notice follows). **Not run on a phone** |
| Lost context mid-fight | `--rebuild-gl-at 400` on 2.1, 6.1 and 10.12: exit 0, no GL error, the frame after draws |
| Spending a Part | A level-up that spends one is a 0.8 s hold (0.35 s otherwise) |
| The update pill | On the title, top right, while GitHub's latest build is newer (`docs/RELEASE_PIPELINE.md`); `--picture screen_title_update` |
| The browser's address bar | Full screen at the first touch on Android's Chrome; an iPhone gets an Add to Home Screen hint (`docs/WEB.md`). Headless Chrome grants no full screen, so **only a phone can confirm it** |
| Lowercase UI text | The UI font was baked with capitals only: the notice, the title's tips, clauses and deductions lost their lowercase letters. Re-baked with lowercase |
| Docs | `README.md`, `docs/RELEASE_PIPELINE.md`, `docs/WEB.md`, `docs/RELEASE_CHECKLIST.md` |
| The owner's play notes (2026-11-27): "Character orientation while shooting is wrong" | The hero was turned to the aim twice (the whole body, then the torso again by aim minus legs), so shooting across the run turned the torso past the gun. Now the legs face the run, never more than 1.8 rad from the aim, and the torso turns the rest of the way: the gun points out of the chest |
| "Camera jumps around too much when aiming different directions" | The lead toward the aim was 2.5 m and followed in 0.12 s (an aim flip slid the view 5 m in about 0.4 s). Now 1 m, eased over 0.8 s (`camera.lookAheadMetres`, new `camera.lookAheadSeconds`); the hero is still followed in 0.12 s |
| "Camera should be moved back farther to see more of map" | Play now reads `tuning.json`'s `camera.groundWidthMetres` (24, unused before; now 31): the camera at 34.4 m instead of the concept's 27.5 m, 31 m of ground across the screen at the hero instead of 24.8. The picture `concept` keeps its camera (its light numbers unchanged: 0.108 / 0.350); the far LOD follows the real distance |
| "I do not see any weapon models when playing and shooting" | The game kept 48 meshes (the renderer and the scene 64); the pack has 95 since world 2, and the guns (`wpn_*`, last by name) fell off. Now 256 each, with a warning when full |
| "One of the guns that has a windup it starts shooting before the windup completes" | The Accountant's shots always waited for full spin, but its wind-up sound only started with the first shot. Now the wind-up sound starts on the press (`StreamOn` flags 1), the loop at full spin; letting go early cuts the wind-up and plays the spin-down. Swapping away mid-stream now ends that gun's loop (it played on before) |
| "It's really hard to determine the edges of the map" | The ground ran on 70 m past the walls the heroes stop at (the arena less 1 m; they already slide along them). Now a painted line where a hero's body stops and the ground beyond it 60% darker over 1.5 m (`ground.frag`). PLACEHOLDER: Fable's look |
| "why is there a 4 point star come out from the character? its pretty distracting" | The Sweep's quadrant guide: four 12 m lines on the ground from the squad's centre, on the first three contracts and whenever three of four sides were lit. Removed; the HUD's Sweep ring and the hint stay. The `quadrant_line` sprite is unused now |
| The campaign bake after these changes (one seed, `careful`) | 116 of 120 finished, 33 outside their par window; the four unfinished are no stall: the bot goes down three times on 5.11, 5.12 and 6.12 (about 55 s in, the bosses) and on 7.2 (278 s). Balance is the planner's |
| World 3 (pack A6, Fable) wired, first verbs | The pack loads as is (18 arenas, 21 kinds, contracts 3.1 to 3.12). Done: the map edge in Fable's look (survey tape, 1 m dashes); frost on heroes (the Rimeling: 8% slower a stack, six freeze 1.5 s, fire thaws); the Shardback's curl (shot, it curls 1.5 s and sends shots back, one each 0.25 s, PLACEHOLDER rate and speed; then open 3 s; aim help, AUTO-FIRE and the careful bot skip a curled one). Bake, two seeds: 21 of 24 (3.1 and 3.9 lose a seed to downs, 3.7 one runs past 570 s). Then: the Sledder's charge glances off walls (`bounces`, a full charge's length each); the Ventworm comes up only at the arena's vents (`sites.vents`, packed as spawners of kind 6), the one nearest its hero, up `upSeconds`, and spits `count` globs side by side; the Frostmother and Nanny Frost drop `count` Rimelings each `everySeconds`, a third fewer for each sac gone (PLACEHOLDER: a sac goes with each fifth of her health lost; no hit boxes on bones yet). Bake, two seeds: 23 of 24 (3.9 loses one); the whole campaign, one seed: 115 of 120 (5.11, 5.12, 6.12, 7.2 as before, and 3.9). Not yet: Permafrost's doors and lanes, world 3's hazards (ice, vents, thin ice, the blizzard), snow |
| World 4 (pack A7, Fable) committed; arena hazards for worlds 1 to 4 | Fable's pack A7 (six arenas, eight actors, 4.1 to 4.12; its bake 117 of 120) is in as made. The arenas' `hazards` now run (`tools/content.py` packs `hazard/<arena>`: the rows and a 0.5 m ground grid read from the splat map with the standard library; `src/sim/hazards.cpp`): mud slows heroes and enemies (`speed`); ice and oil take 1/`traction` as long to start and stop; the crusher shows its box `warnSeconds` ahead (a red line shape) then hurts heroes in it and kills enemies (a large one takes the damage); vents show a red disc then hurt heroes and stun small enemies a second; magnets drag heroes at `dragHeroes` m/s and bend every bullet as the Magnetic affix does while on; thin ice counts heroes stepping on, cracks for 1 s, then is a hole for 10 s (heroes in it hurt, small enemies gone, everyone pushed out); puff caps light from burning shots, flame and a burner's stream, pop 0.25 s later and light the others within `chainMetres`; heal pools heal enemies; the Overhang's lip drops a rock on a red disc every 6 s. Co-op sends one 32-bit mask (magnets on, holes open, caps spent); the clocks follow the contract's time. View: storms and blizzards thicken fog, vignette and weather on their clock; a cave (`dark` with no clock) gives each hero a lamp (a pool and two lights along the aim; `look.worlds.N.heroLamp` overrides FABLE_TODO item 0's numbers); weather now per arena (kind, colour, density from the arena file); snow falls, dust blows, rain pours, embers rise; spent caps leave the props. Checks: unit tests, co-op soak, determinism on 2.3, 3.9 and 4.10 (no mismatch). Bake, two seeds each, against Fable's ten: 1.7 x0.82 (0.83), 2.3 x1.16 (0.97, one seed 2 downs), 2.9 x0.95 (0.97), 3.2 x1.04 (0.97), 3.9 x1.05 (0.82), 4.10 x1.05 (0.98); hazard events per run 12 to 232. The lamp: Deep Roots' dark share 0.285, mean luminance 0.235 (Fable's capture without it: 0.442, 0.149). PLACEHOLDER (the planner's): every hazard's look and sound (existing effects and sounds stand in), the vents' turns (one after another) and the magnets' (half a cycle apart), thin ice's crack and hole times, the cap's fuse, the rock's timing, size and damage, a storm's thickening, the lamp's strength, what a lifted enemy looks like. Not yet: spore pods (`cloud`, need shootable props), oil lit by Burn, Permafrost's doors and lanes, world 4's enemy verbs (FABLE_TODO item 0, 2 to 9) |
| World 4's verbs, the Mother Cap, BLACKOUT; pack A8 (world 5) committed | Wired (FABLE_TODO item 0): `fly` (straight at its target at `move.height`); the Lantern's `aura` (heroes within take `heroDamageTakenTimes`) and its own light, its death `flash` (stuns enemies that shun light); the Sporeling's death `cloud` (a zone; a hero inside sees little: fog x6 and vignette +0.5, PLACEHOLDER); the Glowmoth's `target` "fired-last"; the Rootling's `tether` (a burning line to the nearest partner within range, `damagePerSecond`) and `linked-regeneration` (back after the wait unless no partner near lives); the Shambler's `spawn` `fromCorpses` (unburnt bodies within `corpseMetres`, newest first; PLACEHOLDER: a body rises once, never past the director's cap); Old Shambles' `raisesAll` (PLACEHOLDER: 8 a time, `rule.raiseMax` sets it: all 32 bodies lost every bake, 3 of 4 with it off, 1 of 4 at 8); the Mother Cap at `sites.boss.at` (she spawned at an edge before), four `cap_node`s at `sites.boss.nodes` regrowing `regrowSeconds` by phase, all four down inside one Sweep window stun her `stunSeconds` (the weak point open), `sporeRain`; BLACKOUT's own rule (relight the arena's `sites.lamps`: `relightSeconds` within 2 m, progress kept when you step off (PLACEHOLDER); a lit lamp a safe circle of `safeMetres`; the last one lit ends it; the HUD shows lamps lit; the arena's fixed lights at an unlit lamp dark; the lamp cone `heroConeMetres`), and the bot goes for lamps. Arena sites are now packed (`arenas.<id>.sites.*`), and hazards' `phaseSeconds`; Fable's storm numbers (fog x2.5, vignette +0.15, weather x2, 2 s in and out) replace ours. World 4 bake (careful, 2 seeds): 23 of 24; 4.1, 4.4, 4.9 (BLACKOUT) finish in 30 to 52 s against pars of 185 to 225; 4.11 1 of 2. Whole campaign, one seed: 110 of 120 (lost: 1.12, 5.4, 5.9, 7.11, 8.4, 8.11, 8.12, 10.3, 10.7, 10.12, mostly three downs inside a minute of a boss). Determinism: no mismatch on 4.1, 4.7, 4.12. Not yet: the Mother Cap's phase tethers and lob counts, Old Shambles' lamp rule (no kind shuns light yet), world 5's list (FABLE_TODO item 00) |
| World 5's verbs and hazards; pack A9 (world 6) committed | Wired (FABLE_TODO item 00): hazards `edge` (outside the arena's ellipse: `damage`, back on the deck just inside), `lightning` (a red disc `warnSeconds` ahead, a strike, a light, a bolt and a scorch), `wave-lane` (a red lane ahead, then a white band 2 m deep runs the lane in `lastsSeconds`: a hero it meets takes `damage` and moves `pushMetres` up it, an enemy is shoved as far, once a wave), vents all together unless `phaseSeconds` (the planner's). Enemies: `flank` (`sideDegrees` off its line, half each way, closing within 4 m); `parry` (aimed at within `aimConeDegrees`: claws up `holdSeconds`, that hero's shots do `damageTimes`, then its `then` charge; PLACEHOLDER 2 s before it parries again; The Harbourmaster's rule the same with its own charge); the Arc Eel's tether to its own kind (a dash crosses unhurt) and `onPartnerDeath` (the survivor Frenzied, with the bite); the Inker's glob leaves a slick pool (`traction`) and inks a third of the hit hero's screen from the side it came (PLACEHOLDER look: a flat ink block); `dive` (away 12 m up, unhittable, for `awaySeconds`; then down a 30 m line through its target's spot in `diveSeconds`, hittable, its `count` lobs `gapMetres` apart round the spot on red discs); `grow` (stages, scales and health shares; the view's scale follows) and `mine` (armed at the last stage: a ring of shards that hit the first hero they meet); Undertow at `sites.boss.at` with six arms at `sites.boss.arms`, regrowing by phase; `headUpAfter` 3 down at once stuns it for `headUpSeconds` (weak point 2.5) and every arm stands again after (PLACEHOLDER: an arm dies and comes back rather than lies down). Bot: keeps off the ellipse's edge. Bakes (careful, level auto, 2 seeds): world 5 23 of 24 (5.9 loses one; 5.2 at x1.36 with its vents firing together), world 4 24 of 24 with Fable's new relights and `raiseMax` 2. Determinism: no mismatch on 5.2, 5.9, 5.12. Not yet: Undertow's waves by phase and its `push`, a tentacle's line slam, The Harbourmaster's over-the-edge, `pack`, world 6's list (item 000) |
| "I think the thumb sticks should be fixed" | Fixed sticks: the aim stick at the centre of the buttons' arc, the move stick mirrored, both drawn dim at rest on touch screens; a finger anywhere in a side takes that side's stick |
| World 7 (pack A10) wired, the planner's work now Opus's | The owner: "continue without Fable, just do its work yourself". Fable's pack A10 committed as it left it (`614b7b3`). Code (`src/sim/facets.cpp` and the rest): a beam tracer (bent at mirror pillars and, when allowed, the arena's crystals; stopped by walls); Facet's endless beams (one, two, three by phase, 60 degrees apart; sweep by phase; its own beam back on it: `selfDamageShare` of its health, open `stunSeconds` at x2.5, then every pillar turns anew; pillars turn every 12 s in phase 3; spit fans by phase); mirror pillars (never hurt: 30 damage turns one an eighth clockwise); the Lancer's tracking line that locks 0.3 s before its beam (off crystals); the Shardling's shatter (everything within 2 m, the next tick, so a chain ripples); the Prism's front face sending a fan of three back (one fan each 0.25 s); the Mirage's two copies each 10 s (one hit, no damage, no drops, no glint); the Geode's and The Gem's rolls ending open (3 s, x2; at once into a wall; The Gem's breaks the crystal); hazards `gust` (bends shots, slides light things and heroes downwind), `reflector` (crystals send heroes' shots off at the mirror angle, 0.8 of the damage, able to hit heroes), `breakable-wall` (shard cover: 120, then its prop and blocker go and it shatters), razor grass (a placed slow ground with damage). The planner's numbers after the bake: a Prism's fan at 0.35 of the shot (was 1.0, with 24 shots back a second from an auto rifle), Facet's beam 18 a second (was 30), its sweep 16, 20, 24 degrees a second by phase (was 20, 26, 32). The bot: holds fire at a Prism's face and circles it close, circles Facet away from its beam, leaves mirror pillars alone, shoots what lies open. World 7 bake (2 seeds): 14 of 24; the whole campaign (1 seed): 106 of 120 (the losses: 3.4, 5.9, 6.2, 7.2, 7.5, 7.10, 7.11, 7.12, 8.4, 8.11, 8.12, 10.3, 10.7, 10.12; every boss loss is three downs inside about a minute, as in the other worlds) |
| World 8 (pack A11, Opus as planner and coder) | Code: the Creeper comes up 4 to 7 m from a hero (`rises: near-a-hero`) and its `grab` holds the nearest hero 1.6 s at 6 a second (a dash tears out, any hit on it frees them; a green line shows the vine); the Stalker is out of sight past 4 m (`defence invisible`: a shimmer only; aim help, AUTO-FIRE and the bot do not see it) and bites 30 from behind, 15 to the face; `pack` comes round both sides; the Alpha Hound's howl (`aura` with `of`) speeds Hounds within 14 m by half, and its death stops them 2 s (`onDeath.hesitate`); the Riotbot's shield (front armour that holds until 200 has hit it) and baton (`status stagger`: 0.8 s without moving or firing); the Podmortar's seeds sprout Creepers where they land and burst when a shot crosses them (`sprouts`, `shootable`); Topiary is Undertow's rule with vine arms (three down open the heart bulb 6 s at x3). Hazards: `exploding-prop` (a live car: 60, then it goes up, 4 m and 40, and sets off the cars round it), `falling-sign` (a red disc 1.4 s, then 30), the flood (`conducts`: a shock jumps to everything else in the water within 6 m). Bake (2 seeds): 18 of 24 |
| "legs do not backpedal or strafe. make sure hip angles make sense" | The hero had only a run. New clips in `make_actors.py`: `back` (the run's swing turned round and shorter, the knee lifting as the leg reaches back, the chest upright) and `strafe_l` / `strafe_r` (a side shuffle, both feet reaching out a quarter cycle apart, never crossing, the hips swaying); `captures/fable/hero_moves.png` shows them. The view picks by the run's angle to the aim: within 50 degrees a run with the legs on the run, past 130 a backpedal with the legs on the aim's side, between them the shuffle with the legs square to the aim (8 degrees of hysteresis); the clips fade over 0.15 s at the same point of the cycle; standing, the legs stay until the twist passes 55 degrees, then step round. The hips' twist is held to 75 degrees at most (was 103) |
| "If the right thumbstick is being touched, then it should be shooting period" | Firing needed the knob 35% out (`fireStickThreshold`, now unused): a thumb drifting back stopped fire and the minigun spun up again. Now a finger on the aim stick fires; the knob aims once it is off the middle, else the aim holds. A cancelled touch lets go (`9e2221f`) |
| "we need to do a UI pass because a lot of elements are being drawn over and hidden. no fable" | Every screen and three fights captured at the 12R's 2780x1264, dp scale 2.81 (`--picture screen_*`, `--scenario bench_play` for four plates). Fixed: the fight buttons arc round the aim stick at any STICK SIZE (they lay over it above 100%) and the first-contract hint sits under the Sweep ring and boss bar (`9e2221f`); the squad's plates stack down the left under yours (the third and fourth ran under the Sweep ring); a board tile's mission icon takes the room the rating dots leave (it covered the third); a locker row's name shrinks to the room left of the held dot and LV; LOOK sits further from LOW. Checked and left: the pay stub (one deduction line; the longest wording clears the amount). Not seen on a PC: the sticks themselves (drawn only on touch screens) |

| World 9 (pack A12, Opus as planner and coder) | The other session's work (`3fe9ef9`: art, rows, every verb and hazard: acid ground, the beating doors, falling eggs, cocoons, the Bladeguard's parry, the Royal Guard's guard, the Carrier's pass, the Queen-Regent's chambers) baked 10 of 24: Skitter swarms, the acid floor and the Queen. The rows scale by contract index (x16 health, x3.3 damage at 100), so world 1's Skitter is a 16-times Skitter here, and egg clusters, Carriers and the Queen made dozens free. Now world 9 has its own brood, the Hatchling (the Skitter mesh at 0.8, health 10, bite 4): what clusters hatch, Carriers drop, nests and the waves send, and what the Larder's cocoons hold (`toothKind`). The acid floor is 15 a second (was 40; half of Acid Baths is acid). The Queen: health 450 (was 900), guards 45 (was 90), two in phase 2, 30/26/22 s in a chamber and a quarter of her health before she moves, a cluster every 20 s. The Bladeguard's slash 7, its lunge 10, the Reaver's bite 8; 9.3's budgets K 0.22. Bot: in acid it finds dry ground out to 8 m (and dashes there past 2 m), takes no pickup lying in acid, turns a dash that would land in acid; the Queen once her guards are down is a target (-4 m). Bake (careful, level auto, 2 seeds): 18 of 24 (seeds 2000/2001), 19 of 24 (1000/1001); losses: the last-calls 9.8 and 9.10 (three downs), the Queen (9.12, she ends at 10-30% in 370-550 s). Whole campaign, one seed: 103 of 120. Tests 1786 checks; determinism on 9.2 and 9.12. `--trace-hurt` also prints a boss's health left, how often it was guarded, and the time a hero stood in acid. Engine captures `captures/fable/eng9_*.png`: dark share 0.13 to 0.48 (the Throat 0.84 in 9.5, BLACKOUT with its glow off) |
| World 10 (pack A13, Opus as planner and coder) | Brightacre Tower, the client's orbital head office (`25318cf` and after). Rows `tools/rows/w10_rows.py`: Intern (a drone, twelve a draw, round the walls: `arrivalGroup`, `move.path: flow`), Auditor (`mark` +30% for 5 s, a beam, then a blink to a new perch: `move.verb: phase`), Middle Manager (keeps behind its own; `aura of: all` +40% speed, +25% damage within 7 m), Legal (`defence: bubble`, a 5 m dome nothing from outside gets into; shock breaks it), HR Mech (a grab that carries, then throws 6 m; a tenth of its health in hits frees the hero; a dash does not), the Vice President of People (HR Mech, Giant and Phasing), the Board (four directors' pods at sites.boss.nodes, open while their quadrant is lit or their window opens to fire; every Sweep takes 20% of each; its health is theirs) and its second stage Executive Decision (`bosses.then`), whose phases wake the Boardroom's staged hazards (`stage`). Hazards: `laser-grid`, `turret` (shots on its post turn it to the squad), `low-gravity`, windows (`breakable-wall` with `vents`: the room vents through the hole, then it seals). SQHZ version 3. The arenas are closed all round (thick walls into the dark) with doors inside. Bake (two seeds): careful 24/24, novice 22/24; determinism OK on 10.4 and 10.12; tests 1867 checks, 0 failed. Found on the way: the pack passed 256 meshes and the game left the last by name out (the guns among them): the limit is 384, and `content.py --check` says when it is passed |
| Permafrost (world 3's boss) as its row says | Its four freezer doors run: a door a side of its facing (front, right, back, left), each 20% of its health; a hit on a standing door takes from the door and a quarter reaches the boss; a door down, that side hits the core (x1.25), and it kneels 4 s, the core open all round. Its lanes run: every 8 s it freezes 1, 2, then 3 of the Frozen Lake's sites.boss.lanes (a red line 1.2 s, then a slide 10 s that keeps a hero's speed: a zone of kind Lane). The front armour stand-in is gone; health 1800 to 3300. Bake 3.12: careful 3/4 (181 s, par 215), novice 4/4; world 3 careful 24/24; determinism OK. Still a stand-in: its slide down its own lane in the last phase (the charge) |
| The missions' own rules (GAME_DESIGN 7), and their places on screen | 39 of the 120 contracts ran on stand-ins. Now HAUL (8): the hauler goes along the arena's sites.haul at 1.5 m/s while a hero is within 5 m, waits 14 s at its stops while an ambush comes, and the contract ends when it arrives (enemies go for it, as for HOLD's beacon; co-op snapshots carry it). SALVAGE (10): crates at the arena's crate sites (two on the ground at once, the furthest from the pod first), carried at 80% speed with no dash and no heavy, thrown 5 m with GADGET (a hand-on), handed in at the pod; quota 8. NEST (11): four nests (`nest`, one mesh for every world: tools/art/make_nest.py) at sites.nests, armoured to a quarter but on the side that glows, which turns; they take turns spawning their row's brood one at a time from the vent, at 60%, holding back past 24 about; the waves no longer wait for them; health 150 on the curve. RUSH (10): its gates, on these open floors checkpoints on the way to the far end (sites.rush.gates, else evenly to sites.rush.end or the furthest spawner): each opens once the squad's kills reach its count (20, 25, 30), is passed by reaching it, and past the last the pod lands at the far end; the horde behind does not stop (its next wave comes whoever is still about); the HUD says GATE n/3: k KILLS, then IS OPEN; bake 8 of 10 at 3 of 3, the whole campaign 109 of 120. The view drew no mission's place before: now HOLD's beacon and HAUL's hauler (a ring and a pillar, red while an enemy is on it), LAST CALL's pod site, HUNT's marks and the nests (a ring, a pillar; a nest's glowing side lit), SALVAGE's crates, carriers and the pod's ring; the HUD says the mission's progress (UPLOAD, HAULER, SALVAGE n/8, NESTS LEFT, MARKS LEFT, POD IN, PAYDAY). Pars of the 29 from their measured times. Bake: the 29 mostly finish (NEST and SALVAGE in worlds 6 to 8 are the bot's hardest); RUSH 8 of 10; the whole campaign 107 of 120 (was 104); determinism OK on 1.4, 1.5, 1.7, 2.2; tests 1870 checks, 0 failed |

| The band and its songs (pack S3, Opus as planner) | LIGHTWELL's copy of RAVEFORM's sequencer and voices is now `src/audio/band.*` (read and copied), with a free clock at each song's tempo, AUDIO_DIRECTION 5's four layers on a bar line (Idle: the bass pulse and the pad; Work: the drums and the stab; Rush: the riff and the sixteenth hats; Boss: the boss chords, half-time drums, the lead on top), each world's instruments (leads: a saw or square pluck, a wah, a twang, a reed, glass, mallets, a siren, a tremolo, a muted piano, a throat; basses: slap, sub, distorted, synth, round; pads: saw, FM bells, breathing, storm noise, a drone, an organ; drums: wood, anvil, scrap, toms, clicks, hammers, hand drums, a broken radio, rattles, a tuned kick), the quadrant chord's four held notes in the song's key at the drain's level, a Sweep's chord on the next sixteenth, and a Down's drums and bass alone with the master low-passed to 1.2 kHz. Eleven songs in `design/songs.json` (the theme SQUADRANT, E minor, its riff the quadrant chord; then VERDIGRIS STRUT, RUSTWATER TROT, COLDHARBOR, UNDERGLOW, TIDEBREAK, SLAGWORKS, GLASSWIND, GREENFALL NIGHTS, BROOD DEEP, PLEASE HOLD at AUDIO_DIRECTION 5's tempos and keys); `tools/audio/make_songs.py` voice-leads them into `src/audio/songs.inc` (checked in `test.ps1`). The game picks the layer: Idle on the screens (the theme), in the drop, the breathers and the pause; Work in a Trickle or Build; Rush in a Peak, Siege or Ambush or at x4 pay; Boss while a supervisor or boss stands; up on the next bar, down after 4 s (co-op sends the beat). Pack S1's musical one-shots (the quadrant notes, the Sweep's stab, the stings, the revive) are retuned from E to the song's key. Levels by render (`squadrant_headless --render-music S,L`, `tools/audio/music_levels.py`): every song's Work at -24.5 LUFS and Idle at -16.0 (its trim and Idle lift in `songs.json`); Rush -25.0 to -21.2, Boss -27.2 to -22.3; true peak at most -1.6 dBTP. Fights with the music (`--render-audio`, 60 s, careful bot): 1.1 -20.1 LUFS (was -25.5 without it), 3.1 -20.1 (was -20.9), 9.1 -20.7, 1.4 -17.7; true peak -4.0 to -1.4 dBTP, the limiter 0 to 0.4% of the time, no clipped sample. The band alone renders about 80 times faster than real time on one PC core; not measured on a phone. **Unheard**: the owner's ears judge |
| The worlds' fauna voices and the hazards' sounds (packs S4 to S13, Opus as planner) | `tools/audio/make_sfx.py` now also makes six events a world for worlds 2 to 10 in AUDIO_DIRECTION 4's timbres (the Scrapshells rattle, the Rimefolk creak like ice, the Mycelids breathe, the Tidefolk gurgle, the Cinderkin hiss, the Facets ring, the Overgrowth rustle and its Riot Bots buzz, the hive hums, Security speaks in office tones): `wNN_idle` and `wNN_attack` for the small kinds, `wNN_windup` and `wNN_spit` for the medium, `wNN_big_windup` (a telegraph, never ducked) and `wNN_big_roar` for the large, at pack S1's levels; the rows (`enemies.json` and `tools/rows/w05..w10_rows.py`) point at them. The hazards have their own: a press, a vent, a crash, thin ice cracking and breaking, thunder, a splash, a crystal's glint and shatter, a sign's sparks, a laser grid's warning and its zap, a turret's shot and its two chirps (to the squad, back to security), the tower's pane going (glass and the rush of air) and its seal, a cocoon's tear, a gust, a door's thump, an egg. 315 files, 146 events (S1's 69 and 77), 147 s, 9.4 MB; every check of AUDIO_DIRECTION 6 the generator runs passes; `tools/audio_wiring.py`: 146 of 146 posted, 315 of 315 used. Fixed on the way: world 10's venting glass looked for world 10 by a 1-based number (`world_ == 10`), so it never ran; now 9. **Unheard** |
| The mix at AUDIO_DIRECTION 6's numbers (2026-11-28) | With the music in, effects-only renders (`--volumes 100,0,100`, new) showed the guns, impacts and fauna near -22 LUFS against the plan's -18 for the own gun: the music carried most of a fight. The bus levels of `design/audio.json` are the mixer's gains against the Big bus, so its reference went -8 to -20 (the guns, impacts, fauna and interface 12 dB up, explosions where they were; `tools/audio/make_sfx.py` writes it). A gun's crack peaks about 19 dB over its loudness, so at that level the limiter held 20 to 43% of a fight: the gun buses now pass a soft knee (untouched under 0.35, bending toward 0.55 before the make-up; `mixer.cpp`). Fights with the music (60 s, careful bot): 1.1 -16.6, 3.1 -15.8, 9.1 -15.9 LUFS integrated (were -20.1, -20.1, -20.7); true peak -1.2 dBTP (pass); the limiter 1.2, 2.5 and 1.4% (pass); no clipped sample. 1.1, world 1's first and lightest contract, is 0.6 dB under the window; at -21 it reached -16.2 but 3.1's limiter held 9.6%, so -20 stays. The band's levels are unchanged (it is not on a bus). **Unheard** |
| An Android emulator in place of the owner's 12R (the owner, 2026-11-28: "Instead of using my 12r you can use an Android emulator for testing") | `Squadrant_API35` (made from the SDK's Android 35 Google APIs x86_64 image already here: a Pixel 7 profile, 4 cores, 4 GB; arm64 runs through its translation). The release APK of 3489da1 installs and starts (the notice screen at 2400x1080, the audio device at 48 kHz, the first launch's tier probe settling on Low under emulation); the dev APK (`.dev`, beside it) played 10.4, 3.12, 6.3, 9.6 and 10.12 with the careful bot, 80 s each: no crash, no error in logcat, and the new `music:` log line shows the layers following the fight (PLEASE HOLD Idle, Work, Rush; COLDHARBOR Idle, Work, Boss on Permafrost; SLAGWORKS back to Idle in a breather; PLEASE HOLD Boss on Executive Decision). Android's own "Viewing full screen" hint shows over a new install until it is dismissed once. Frame times under emulation measure nothing about a phone |
| Pause-on-leave (P9 robustness) and the device checks on the emulator | Leaving the app mid-fight (HOME, a call) did not pause it: `Game::background()` was empty, so a fight went on the moment the player came back. Now the app's event watch (any thread) sets a flag and the next update puts a fight on the pause screen (`SQLIFE resumed on PAUSE`). On `Squadrant_API35`: the flow test passes in the Android build (21 steps, every screen and control); 20 background and foreground cycles on the title screen: 20 first frames after resume, no context lost, 0 errors; 20 cycles mid-fight (1.4, the careful bot): 20 first frames, 20 resumed on PAUSE, 0 errors. The release APK's start was checked before |
| The release key (2026-11-28) | The owner: "I have a generator for a release key so you can do it yourself with no interaction from me so do it please" ("Other projects have them"). LIGHTWELL's `-Generate` copied into `scripts\release-key.ps1`: a random 32-character password, never printed, in `keys\squadrant-release.password.txt` beside the keystore (gitignored; a copy in `_backups\Squadrant\keys\`); RSA 4096, 10 000 days, CN=SQUADRANT, SHA-256 `5bc68ca16ea1c2944ab8fca9bc24c5dfcfdaa7f3e55bbc58991d26a292e955b0`; the four secrets set through gh's standard input; a signed release build started. From now on a GitHub build updates over the last one; the earlier, run-signed builds must be uninstalled once |
| The UI/UX pass (2026-11-28) | Every screen drawn at a phone held sideways (2400x1080 at dp 2.625, and 2340x1080 at dp 3, 360 dp tall) found what the desktop's lint at dp 1 never saw: the title's QUIT over CO-OP and the tip line through the row; the board's MUTATORS row (always NONE: there are no mutators) under the rank buttons, and its FAUNA always SKITTERKIND; the locker's damage line inside the upgrade button and its fourth weapon off the bottom; the briefing's HEAVY row over GO; settings' last rows off the bottom; the co-op keypad off the right; the pay stub's button over the stars. Now: the UI's dp shrinks on a screen shorter or narrower than 410 x 880 dp (where every screen was made to fit); the title's PLAY and row rise from the bottom line and QUIT leads the row; the board names each world's fauna (`look.json` `fauna.name`, CONTENT 1) and its ten tabs stay 48 dp and 8 dp apart (the work order narrows); the locker's and settings' rows share the height there is; the pay stub's button stands beside the card on a short screen; SCRAP is labelled on the title and in the locker; a mouse over a button or switch shows a lighter fill and a solid edge (gold on ink, white on gold). The layout lint passes nine screens at eight sizes (2400x1080 dp 2.625 and 1, 1600x720, 1920x1200 dp 2, 2340x1080 dp 3, 2780x1264 dp 2.8125, 1280x720 dp 2, 3120x1440 dp 3.5). In a fight a prop between the camera and the local hero is thinned in an ordered dither near that line (and any prop within 16 m of the eye), in the props' program only (`mesh.frag` SQ_SEE_THROUGH; ValidateShader.cmake checks each such variant). World 1's tall trunks read as black shapes: world 1's sun travels toward the camera (look.json sun.travelsToward), so a trunk shows the camera its unlit side, which had only the blue ambient on a #4A3626 bark (four times the sun changed nothing; four times the ambient showed it). At the owner's yes ("Brighten them"): the bark #806046 with a little light of its own (glow 0.35), moss climbing the trunk (glow 0.3), the log's bark the same (`tools/art/make_actors.py` trunks(), its own random generator: `-- --only trunks` remakes the two alone) |
| "Need to fix the legs again" (2026-11-29) | Since the backpedal and strafe change (2026-11-27, `e0b9c34`) the hero's legs clip was sampled at the phase less its fraction, a whole number of cycles: frame 0 every frame, so the legs held one pose and slid along. Now `phaseSeconds` (`anim.cpp`) takes the fraction. Measured with the legs moving, the clips skated: the run's standing foot slid 0.4 m a step (the sine swing moved it twice the ground's speed mid-step), the side steps' feet moved at 0.4 to 0.75 of the ground's speed. Remade in `tools/art/make_actors.py` hero(): ankle bones (the hero has 14 bones; the other clips leave them at rest) and two-bone IK that keeps a standing foot flat and still while the body covers the stride the view plays the clip at (run 2.2 m, backpedal 1.7 m, side step 1.6 m a cycle; `kStrideRun`/`kStrideBack`/`kStrideStep` in `anim.h`). The run: 36% of the cycle on the ground, landing toes up a little ahead of the hip, the knee giving to 38 degrees, leaving off its toe well behind, the heel kicking up; the backpedal: landing behind on the toes, 40% on the ground; the side steps: low and wide, the trail foot a fifth of the cycle after the lead, the feet 0.28 m apart and never crossing. A test checks the phase reaches into the clip and each clip's standing foot moves at most 3.9 mm a frame (it is 0.0 in the side steps); in the game a planted foot moves 0.008 m/s in the run, 0.017 in the backpedal. Feet still slide during the 0.15 s blend when the legs change clip, and when a standing hero's legs turn round to the aim |
| "We are missing a lot of visual effects for various things like ammo pickups. Make sure everything has an effect or visual feedback" (2026-11-29) | Every event the simulation sends and every state that lasts was gone through (view.cpp `viewEvents`, the per-frame passes, the HUD). Added, in one colour language (health green, shield and the Bubble blue, scrap and the company's places gold, guns orange, a power-up its `pillar`): pickups on the ground stand in a light pillar with a turning ring and (the 6 nearest) look.json's `pickupPillar` light, pop up in their colour, blink in their last 4 s and puff out when they run out; taking one bursts in its colour with a word over the taker (`+40 HP`, `+12 AMMO`, `HP FULL`, a power-up's name, a crate's contents; scrap a gold `+N` that adds up) and pops its place on the HUD. The HUD: a hit's health stays white and drains, a heal rings the bar green, the shield's bar flashes when it breaks or comes back, the power-ups on you show their time under your plate, a just-lit quadrant's arc flares, scrap and the multiplier pop and the multiplier has its decay bar (ART_DIRECTION 8.5), the heavy's rounds flash orange on a refill and go red at a fifth left, HEAVY EMPTY when it runs dry, the weapon panel pops on SWAP, a dash charge's pip and the gadget's button pulse when they come back, the screen's edge beats red under a quarter health, WAVE CLEAR / GATE OPEN / a boss's name across the middle, arrows at the screen's edge to team-mates (a downed one red) and the mission's place. In the world: shield break and return, down, bled out, into the pod, a heal's motes, a dash's trail, a swap and a throw at the hands, Overtime ready, dazed, acid drops, DOUBLE TIME's ring, DEAD AIR's shimmer, the Bubble bursting, ink on any hero; a lit quadrant's ring, a HUNT mark arriving and falling, a boss arriving, a RUSH gate passed or open, a lamp lit, the pod coming and landing (it had no look or sound: the pod's slam now); on enemies: burning (flames), shocked (arcs), a Shielded bubble and its burst, Volatile, Frenzied, Commanding, Magnetic, Swift, Vampiric, healing motes, an elite's gold ring and bar, an affix pip each (PLACEHOLDER until pack A3's affix marks), dazed and a weak point open; a Bellows' gust, a brood or hatch, a mirror turned, a charge's dust, a parried shot's clang; shots into a wall or the rim spark there and their tracers end on it (they ran through walls). Co-op (protocol 3): an enemy's burning, shocked and bubble bits ride its state byte, a hero's acid, a pickup's time left and power-up; SALVAGE's crate no longer comes over as a crate. Measured: 1886 checks, 0 failed; the co-op soak 0 malformed, 380 kbit/s a client; the flow test passes; the flash audit passes (play 14 and 12 swings, the horde 7 and 8, at most 3 in a second); the dev APK played 2.2 on the emulator (`captures/feedback/emu/`). Captures in `captures/feedback/` (the drops, elites, flames and arcs crowding some of them were forced by a local build that was not kept) |
| "Need sounds yes and VFX to ones that make sense" (2026-11-30) | Pack S14 (`tools/audio/make_sfx.py`, AUDIO_DIRECTION 7): 26 sound events for what was silent, each wired in the view (`audio_wiring.py`: 172 of 172 events posted, 350 of 350 samples used; the generator rewrote no earlier file): weapon_swap, gadget_ready, dash_ready, heavy_empty, gun_vent, gadget_throw (the throw borrowed the dash), grenade_clink, ink_splat, bubble_pop (the Bubble spent, a Shielded enemy's broken), health_pack (it borrowed the interface's confirm), pickup_drop, mark_arrive, mark_down, gate_pass, gate_open, lamp_on, wave_clear, pod_warn, boss_arrive, elite_arrive, weak_open, mult_down, hero_out, hero_extract, heartbeat (low health, once a second; the HUD's red edge now beats with it), hit_wall (your own shots into a wall). The pod's fall at a contract's start never played: World::init's Drop event was cleared by the first tick before the view saw it; the view now reads init's events (`startContract`, `startWorld`), and the fall has a streak out of the sky (`Fx::comet`); LAST CALL's and RUSH's pod gets the radio when it is called, then the same fall 1.2 s before it lands. Looks added with the sounds where they fit: the gadget and a dash charge back (a ring at the hero), an elite arriving (gold ring, sparks up), a weak point opening (a gold burst), the grenade at rest (dust, sparks), a vent's steam off the gun, the dust of your steps and of a big enemy's. Measured: 1.1 and 2.2 rendered for 60 s at -16.7 LUFS, true peak -1.2 and -1.3 dBTP, the limiter 1.2% and 0% (1.1 was -16.6 LUFS before); with the music off the pod's fall rises from -43 to -23 dBFS over the first 1.25 s, then the slam |
| "the android updater doesn't seem to successfully re-launch the app after an update" (2026-11-30); "port the fixes over" from KITTEN SNACKS | The updater opens the checked APK in Android's own installer (`ApkFileProvider`, a read-only link to the cache's update, since the app has no androidx) instead of a `PackageInstaller` session: Android lets no app open itself after replacing it, but the installer's last page, "App installed", has Open. `ApkInstallReceiver` is gone. The game turns to the home screen's orientation before the installer opens: in landscape the screen turned when Android closed the game, and the installer restarted and said "App not installed". Emulator: build 65 to GitHub's build-66, then Open, build 66 in landscape (RELEASE_PIPELINE). The fix is in the build that updates, so the first update that ends on Open is from this build to the next |

Waiting on the owner (the repository, the first push and the release key are done): Netlify, every phone check (the Moto, the tablet,
an iPhone), the look, fun and ears checkpoints. Waiting on the planner: nothing of the packs A3 to A13 and S1 to S13 (above); the owner's ears judge every sound and song.
