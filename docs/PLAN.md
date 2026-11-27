# SQUADRANT — Master Plan

Status: written 2026-11-26 by the planning session (Claude Fable 5.2) for a different executor (Claude Opus 5.5, coding).
No code exists: this `docs/` folder, `tools/art/`, `assets/` and a stub `CLAUDE.md` are all there is. Section 2 lists
what the owner has confirmed and what is still the planner's proposal.

| Doc | Purpose | When to read |
|---|---|---|
| `PLAN.md` (this) | Briefing, decisions, environment, what comes from where, performance contract, phases, gates | Start of every session |
| `GAME_DESIGN.md` | What the game is: the fight, the Sweep, heroes, loadout, missions, co-op rules, screens | Sections named by the phase |
| `CONTENT.md` | The content matrix: every world, enemy, boss, weapon, mod, gadget, suit, power-up, mutator, with what makes each different | P4 and after; whenever a table is built |
| `ART_DIRECTION.md` | The look, palette, lighting, asset formats and the asset packs the planner delivers | P1, and whenever a screenshot is judged |
| `AUDIO_DIRECTION.md` | Sound identity, the mix, music per world, the sound list and formats | P2 (first sounds), P6 |
| `TECH_SPEC.md` | How it is built: the fork, simulation, renderer, tiers, netcode, audio, content pack, tooling | Sections named by the phase |
| `subplans/P0..P9` | One work order per phase: tasks, files, exit checks with numbers, the owner checkpoint | The phase you are executing |
| `concept/` | The look targets: `look_B_animated.png` (the owner's pick), world and screen pictures | P1, and whenever a screenshot is judged |
| `PROGRESS.md` | Created in P0. Phase status, measured numbers per device, deviations, choices made for the owner, open questions | Start of every session; update at the end |

---

## 0. Executor briefing

1. **Two roles, fixed by the owner.** "ALL planning and any creative or asset work will be done by Fable 5.2. ONLY
   coding will be done by Opus 5.5." You, the coder, write everything compiled into the game or run by the build:
   engine, game, netcode, shaders, build scripts, test tools, the release workflow. You make **no creative decision**:
   no look, sound, name, number of a design table, layout or wording. Where a subplan leaves one open, use a clearly
   marked placeholder (`PLACEHOLDER:` in the code and in `PROGRESS.md`) and report it; the planner decides. Assets
   arrive as packs in `assets/` made by the planner's scripts in `tools/art` and `tools/audio`: load them, never edit
   them, and report what an asset needs changed.
2. **No subagents** unless the owner says otherwise in the session ("no subagents", 2026-11-26).
3. **You cannot see motion or hear audio.** Verify with numbers, screenshots, frame strips and audio metrics. The owner
   is the eyes, ears and thumbs. Never report that something "looks", "sounds" or "feels" good unless the owner said
   so; report what you measured and what still needs their judgment.
4. **Fork, do not rebuild.** LIGHTWELL (`..\Lightwell\`) has the newest engine shell: one OpenGL ES 3.0 code base for
   Windows, Android and the browser, with HDR, a shadow map, bloom, composite, tiers, UI, text, save, mixer, band, the
   device scripts, the layout lint, the flash audit, the release pipeline. RAVEFORM (`..\Raveform\`) has the co-op this
   game needs: the datagram layer, ENet session, clock sync, lobby and discovery, the WebRTC wire and the room server,
   twin-stick control, and the updater. Section 4 says what to copy from each. Copy first, rename, delete what this
   game does not use, and only then write new code. Never edit, build or commit inside a sibling project (the shared
   device lock folder is the one exception, section 3).
5. **De-risk first.** Three things can sink this, and nothing else is built until each has the owner's word:
   the **look** at 60 FPS on the floor phone (P1), the **fun** of the core fight alone (P2), and **four players** over
   LAN and the web (P3).
6. **Content is data.** The owner asked for "an insane level of variety and content". Every weapon, enemy, power-up,
   mission and arena is a row in the content pack (`TECH_SPEC` 9) built from a fixed vocabulary of behaviours. Adding
   the hundredth weapon must cost no new code. If a row in `CONTENT.md` cannot be expressed, add a verb to the
   vocabulary once, not a special case.
7. **Keep it small.** Before writing anything: does it need to exist; is it already in this repo or a sibling; does
   the standard library or the platform do it; can it be one line. No interface with one implementation, no
   configuration for a value that never changes, no scaffolding for later. A deliberate shortcut with a known ceiling
   gets a `// ceiling:` comment naming the limit and the upgrade path.
8. **Specs are starting points, the contract is not.** Numbers in the design docs are initial values; measurement and
   the owner's play override them. Log each deviation in `PROGRESS.md` with the reason. Section 2 (decisions) and
   section 5 (performance contract) change only with the owner's explicit OK.
9. **Originality.** SQUADRANT is an original game in the twin-stick co-op arena shooter genre. The owner's reference
   (Gun Bros, Glu, about 2010) is a reference for the kind of play only. Use no existing game's name, characters,
   enemies, weapons, terms, music, sounds, interface or trademarks, and write no rule from memory of one. Every name
   and rule in `GAME_DESIGN.md` and `CONTENT.md` is ours.
10. **Best judgment over questions.** Outside the gates of section 7, decide, record the choice in `PROGRESS.md`
    ("Choices made for the owner") and move on. Collect what only the owner can judge in the checkpoint lists.
11. **Permissions.** These need the owner's explicit yes each time: any download (name, source, version, licence, size
    first; the plan needs none), creating the GitHub repository, the first push, creating the Netlify project, every
    Netlify production deploy, a firewall rule. Keystores and passwords are the owner's: the owner runs
    `scripts\release-key.ps1`, never you. No system settings or system environment variables. Nothing secret or
    personal in a commit.
12. **The owner's standing rules.** Short chat replies. Prefer `rg`. Small focused changes. No destructive git or
    shell commands unless asked. Do not revert changes that are not yours. A manual backup before major or breaking
    changes (`D:\Stuff\DevFolder\_backups\Squadrant\`). Builds and tests only when needed to verify. Measure before
    optimising. UI readable, space-efficient, with clear high-contrast pressed states. A local web address given to
    the owner is the PC's LAN address, never `127.0.0.1`.
13. **PC rules.** Everything run on this PC is **silent** (`--silent`), **off screen** (`--offscreen`) and uses **at
    most 4 CPU cores** (`scripts\env.ps1` confines the process tree, as LIGHTWELL's does). The owner is at the machine.
14. **The test devices are shared** with other agent sessions running at the same time. Section 3 is to the letter.

---

## 1. What we are building

**SQUADRANT**: a top-down twin-stick co-op arena shooter for Android and the browser. One thumb moves, the other aims
and fires. One to four mercenaries of *Squadrant Clearance Co.* drop onto ten alien worlds on contract to the developer
Brightacre, clear them of everything that bites, and get paid, usually. Big ridiculous guns named like office
paperwork, hordes that fill the screen, loot and upgrades between contracts, loud and funny.

Its own rule is **the Sweep** (`GAME_DESIGN` 3): the ground around the squad is cut into four quadrants; a kill lights
its quadrant; all four lit inside the window is a Sweep, which pays out a shockwave, pay multiplier and Overtime charge.
Alone it rewards turning to face every side; together it rewards four players each holding a corner. It is where the
name comes from and what the HUD, the logo and the four player colours are built around.

The bar, in the owner's words: graphics at "crysis level" like the sibling games, "visually impressive, excellent
satisfying audio, UI, UX, and an insane level of variety and content", "co-op for up to 4 players over LAN or whoever
is on the webapp's site", "similar updater to Raveform, and my other games".

| Pillar | Means |
|---|---|
| Spectacle | Real light on everything: a sun with shadows, every muzzle flash and explosion a light, fire, smoke, sparks, debris. The battlefield keeps its scars: casings, goo and scorch stay where they fell |
| Satisfying | Every shot has a flash, a kick, a sound with weight and a visible result. Hit-stop and shake on the big ones. The Sweep's payoff is the loudest thing in the game |
| Variety | Ten worlds that look and play nothing alike, 50 enemy kinds, 64 weapons, ten mission types, mutators; no two contracts the same |
| Together | Four players, one room, found in two taps. Nothing to fight over: pay and drops are each player's own, power-ups are the squad's |
| Readable | Four players told apart at a glance (ring, armour, tracers and HUD plate in one colour each), enemies by silhouette, danger by one telegraph language |

---

## 2. Decisions

Confirmed by the owner (2026-11-26):

| # | Decision | The owner's words |
|---|---|---|
| D1 | The look is direction **B, "animated feature"**: `concept/look_B_animated.png` | "B" |
| D2 | The name is **SQUADRANT** | "Squadrant" |
| D3 | Setting and tone: a loud, sarcastic crew of mercs for hire clearing worlds for a shady developer | "mercs for hire" |
| D4 | Co-op reach, relay and every other co-op question: as RAVEFORM. Apps play with apps on one Wi-Fi (UDP); web players play with web players anywhere (WebRTC, the site's room server); an app and a page cannot share a room; no relay; joining happens in the lobby; the host leaving ends the run | "copy raveform for other questions" |
| D5 | Roles: Fable 5.2 plans and makes every asset; Opus 5.5 only codes | section 0.1 |
| D6 | Updater and releases as RAVEFORM's and the other games' | the kickoff prompt |
| D7 | Android APK, browser build on Netlify when the game is complete, Windows build for development | the kickoff prompt |

The planner's proposals (the owner has not said no; P0 asks once, in one message, and goes on):

| # | Proposal |
|---|---|
| Q1 | No monetisation of any kind: no ads, purchases, energy timers or premium currency |
| Q2 | Landscape only, like RAVEFORM |
| Q3 | The client is called Brightacre; the crew's ten worlds, the heroes' and the weapons' names are in `CONTENT.md` |
| Q4 | The Sweep as the game's own rule (`GAME_DESIGN` 3) |
| Q5 | 120 contracts in ten worlds, plus Overtime (endless) and the Daily Contract |
| Q6 | Real-time 3D for everything that moves, baked ground and props (`TECH_SPEC` 5): chosen for 360 degree aiming, four player colours, 64 weapons in hand and enemies that come apart, at a few kilobytes a model. P1 measures it; the fallback is in section 9 |
| Q7 | Package `dev.squadrant.game`; GitHub `rockenrooster/squadrant`, public; web port 8095; LAN ports UDP 47787 (beacon) and 47788 (game) |
| Q8 | The owner gave no reference screenshots; the design follows the genre, not any one game's screens |

---

## 3. Environment

`..\Lightwell\docs\PLAN.md` section 3 and `..\Glowtide\docs\PLAN.md` section 3 are the verified description of this PC,
its toolchain traps and the test devices. They hold for this project. Read them in P0 and re-check the versions they
name (`scripts\env.ps1` does most of it). What differs:

| Item | Fact |
|---|---|
| Ports on this PC | 8080 RAVEFORM, 8091 GLOWTIDE, 8092 PAPERMARCH, 8093 LIGHTWELL, 8094 CRUMBKINS. SQUADRANT uses **8095**, and its room server runs in the same Node process as RAVEFORM's does (`..\Raveform\scripts\serve_web.mjs`). Opening it to phones needs a firewall rule: the owner's yes |
| LAN co-op ports | UDP **47787** (beacon) and **47788** (game), so a RAVEFORM room on the same Wi-Fi is never mistaken for ours |
| Blender | 5.2.2 LTS at `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`; Cycles renders on the Radeon RX 9070 XT through HIP. Only the planner's `tools/art` uses it |
| Test devices | Floor phone: Motorola One 5G Ace `ZY22BXMJG3` (Adreno 619; the contract is graded here). Tablet: Galaxy Tab A11+ `R5GL362BEHX`. Four-seat runs: the phones of `..\Raveform\CLAUDE.md` (`$RF_DEVICES`). **Ask the owner before using the OnePlus 12R or the Galaxy S25 Ultra.** Pairing codes are the owner's to type |
| Fork points | LIGHTWELL and RAVEFORM working trees as of 2026-11-26. Record the commits you really copied from in `PROGRESS.md` |
| Git | `C:\Program Files\Git\cmd\git.exe` (the `git` on PATH is a broken MSYS one). Local commits from P0; no remote until the owner's yes (P9, or earlier if the owner asks) |

**Shared test devices**: LIGHTWELL PLAN 3's eight rules apply word for word with this project's names
(`dev.squadrant.game` and its `.dev` twin; lock text `squadrant-<phase> <date and time>` in
`D:\Stuff\DevFolder\Android_Games\Raveform\captures\locks\`). In short: nothing device-wide, every adb command with
`-s <serial>`, check the foreground app first, take the lock, never stop a device script mid-step, keep the screen
awake yourself, phones keep their sound.

---

## 4. Architecture, and what comes from where

```
            ┌───────────────────────── main thread ──────────────────────────┐     ┌─ audio thread ──────────────┐
 touch ───▶ │ events → input → net receive → sim ticks (60 Hz, fixed point)   │cmds │ band (music, intensity)     │──▶ device
 pad, keys  │   → sim events → view (animation, particles, lights, decals,    │────▶│ + sample voices → reverb    │
            │     camera, shake) → renderer (shadow, scene, lights, post)     │     │ → duck → limiter            │
            │   → net send                                                    │     └─────────────────────────────┘
            └─────────────────────────────────────────────────────────────────┘
```

| Layer | Choice |
|---|---|
| Language | C++20, clang on every platform, no exceptions, no RTTI, warnings are errors in our code |
| Platform | SDL 3.4.20 (LIGHTWELL's pin); Android through `SDLActivity`; the browser through Emscripten 7.0.1, one thread |
| Simulation | `src/sim`: no SDL, no GL, no audio, no floating point, no allocation after start. Players, enemies, projectiles, the director, missions, the Sweep, bots. 60 ticks a second |
| Content | `src/content`: the content pack (`TECH_SPEC` 9), built by `tools/content.py` from `design/*.json`, checked at build time |
| Renderer | OpenGL ES 3.0 / WebGL 2, forward, HDR, linear light. Instanced rigid-part meshes, a splat-mapped ground with a persistent battlefield layer, a sun with a shadow map and a cloud gobo, binned point lights, instanced particles, LIGHTWELL's bloom and composite. Three tiers (`TECH_SPEC` 5.9) |
| Net | RAVEFORM's layers: wire (UDP, loopback, WebRTC in the browser) → ENet → link → sync → session. Soft sync: each device runs the whole world, a player decides for themself, the host decides for the enemies (`TECH_SPEC` 8) |
| Audio | LIGHTWELL's device, mixer and band; new: sample voices with layers and variations, the duck, positional pan (`TECH_SPEC` 7) |
| UI | LIGHTWELL's layer (rounded rectangles, signed-distance text, dp units, safe area, the layout lint) with SQUADRANT's skin (`ART_DIRECTION` 8) |
| Tooling | LIGHTWELL's: scenarios, scripted pictures, frame strips, the flow test, the layout lint, the flash audit, the headless tool, the offline audio renderer, the device scripts, the browser check; RAVEFORM's: the loopback soak, the network simulator, `coop-phones.ps1` |

`TECH_SPEC` 1 has the file-level lists and the rename map (`lightwell` → `squadrant`, `LW_` → `SQ_`, `lw::` → `sq::`,
`rf::net` → `sq::net`, port 8093 → 8095).

Repository layout:

```
Squadrant/
  CLAUDE.md            real commands and conventions (rewritten in P0)
  docs/                the plan, subplans/, concept/, PROGRESS.md, LICENSES.md, RELEASE_PIPELINE.md
  design/              the content tables (*.json) and look.json: the planner's; the coder reads them
  assets/              mesh/ anim/ tex/ fx/ ui/ audio/ arena/: generated by tools/art and tools/audio; the planner's
  tools/art/           Blender and numpy generators (the planner's); tools/audio/ sound generators (the planner's)
  tools/               content.py and the copied checkers (the coder's)
  src/core/ sim/ content/ gfx/ audio/ net/ game/ platform/ tools/
  shaders/  android/  web/  scripts/  cmake/
  third_party/         SDL and ENet, cloned from the siblings' local checkouts (git-ignored; no download)
  captures/            screenshots, strips, benchmark results (git-ignored)
```

---

## 5. Performance contract

The definition is GLOWTIDE's (its PLAN 5): over a 60-second run after a 3-minute warm soak, frames timed on the panel
side from the display's present timestamps, a frame is **late** when it was shown two or more refresh periods after the
one before it. The contract is two numbers: the **late share**, at most 5%, and the **worst frame**, at most 50 ms.

The graded scene is `bench_horde` (`TECH_SPEC` 10.1): Verdigris Basin arena 1, four players (three bots in process), 150
enemies alive, every seat firing, an explosion every second, the Sweep every eight seconds, particles and lights at
their tier budgets.

| Device | Refresh target | Required |
|---|---|---|
| Motorola One 5G Ace | 60 Hz | Late share ≤ 5%, worst frame ≤ 50 ms, on the tier the probe picks: **the gate** |
| Galaxy Tab A11+ | 90 Hz when it holds, else 60 Hz | The same at 90 Hz, or at 60 Hz with the reason recorded |
| The browser (headless Chrome at 852 × 393 CSS px, 3×) | — | At least 55 frames a second in `tools\web_check.mjs play`; reported, not a gate |

| Budget on the floor phone | Value |
|---|---|
| Main thread CPU | ≤ 6 ms P95 (sim ≤ 2.0, view and animation ≤ 2.0, render submission ≤ 1.5, net ≤ 0.5) |
| GPU | ≤ 11 ms P95 |
| Audio callback | ≤ 25% of its period P99, no late callback in a run |
| Heap allocations per frame | 0 in steady state |
| Entering a contract | ≤ 4 s from the briefing's GO to the first frame of the drop |
| Memory | < 350 MB RSS on the floor phone |
| APK / first web download | < 60 MB / < 25 MB before the first contract, a world's pack streamed after (`TECH_SPEC` 9.4) |
| Network, per client, worst second | ≤ 500 kbit/s down, ≤ 120 kbit/s up, no IP fragmentation (RAVEFORM's limits) |
| Start-up | Cold start to an interactive title ≤ 3 s (the first-launch probe adds 3 s once) |

Every phase ends with the benchmark on the floor phone and the tablet and the browser check; numbers go in
`PROGRESS.md`. A regression blocks the phase: the late share up by more than two points, or main-thread CPU P95 up by
more than 10%, against the previous phase's run. What gives way when the budget is missed is an ordered list
(`TECH_SPEC` 5.10); resolution is its last line and needs the owner's OK.

---

## 6. Assets

Everything is made here by the planner's scripts: models built from primitives in Blender (`tools/art`), textures and
effect flipbooks by numpy and Cycles, sounds and music by `tools/audio`. Nothing is downloaded or drawn by hand.
`ART_DIRECTION` 9 and `AUDIO_DIRECTION` 7 list the packs and which phase needs each; the formats are `TECH_SPEC` 9.
The one outside asset is Roboto Black (Apache 2.0, already in LIGHTWELL as a baked atlas) until the planner delivers
the game's own display face (`ART_DIRECTION` 8.2). `docs/LICENSES.md` is started in P0 from LIGHTWELL's.

A coder who needs an asset that is not there builds against a placeholder of the same format (a grey box mesh, a 1 kHz
blip) and lists it in `PROGRESS.md` under "Waiting on the planner".

---

## 7. Phases

| Phase | Builds | Exit, in one line | Owner gate |
|---|---|---|---|
| P0 Fork and bootstrap | The shell from LIGHTWELL, the net layers and updater from RAVEFORM, three builds green, `PROGRESS.md` | An empty arena with a debug hero runs on Windows, the Moto and in the browser; `scripts\test.ps1` passes | Confirm Q1 to Q8 in one message |
| P1 The look | Meshes, animation, ground, sun and shadow, binned lights, particles, the battlefield layer, post, tiers; the picture `concept` | The picture matches `concept/look_B_animated.png` by the look numbers; `bench_horde` (scripted, no rules) meets the contract on the Moto | **The look**, on the Moto in the owner's hand |
| P2 The fight | The sim: movement, twin sticks, six weapons, five enemies, the director, the Sweep, dash, gadget, Overtime, pickups, one SWEEP contract, the bot, feel, first sounds | A contract played start to finish by a person and by the bot; determinism and soak pass | **The fun**, alone |
| P3 Four players | Session, lobby, discovery, room server, WebRTC, co-op HUD, downs and revives, scaling | The loopback soak with three bots passes RAVEFORM's limits; four phones finish a contract; two pages finish one on a draft deploy | **Co-op**, on real devices |
| P4 The content engine | The whole vocabulary: projectiles, fire patterns, enemy verbs, affixes, hazards, the ten mission types, mutators; the pack tool and its validator; the bake | Every row of `CONTENT.md` that exists as data loads and runs in the headless sim; a generated contract of each mission type is finished by the bot | — |
| P5 Meta and screens | Save, economy, ranks, the locker, crew, the contract board, briefing, pay stub, requisitions, settings, the flow test, the layout lint | The flow test walks every screen; the lint passes at every frame size | UI and UX pass |
| P6 Audio | Sample voices, the mix, music with intensity, every sound of the list wired | Offline renders meet `AUDIO_DIRECTION`'s numbers; no clipping in a 10-minute soak | Ears |
| P7 Worlds 1 to 5 | Their packs, arenas, enemies, bosses, contracts; bake and balance | 60 contracts baked, each finished by the bot inside its window; the contract holds in each world's worst moment | Play pass |
| P8 Worlds 6 to 10 | The same for the rest, the final boss, Overtime, the Daily Contract | 120 contracts baked; the campaign's difficulty curve as `GAME_DESIGN` 9 | Play pass |
| P9 Polish and release | Accessibility, the flash audit, sanitizers, the repository and pipeline, the release key, the updater checked, Netlify | A signed build updates itself from GitHub; the browser build passes on a draft deploy | Repository, key, the production deploy |

P1 to P3 each stop for the owner. From P4 on, phases follow each other without waiting (RAVEFORM's rule: "continue with
next milestones automatically as they finish"), collecting the owner's checks in `PROGRESS.md`.

The planner's asset packs lead the code by one phase (`ART_DIRECTION` 9): pack A1 is in the repository before P1
starts.

---

## 8. Working agreements

- One coding agent at a time per set of files. The Agent tool's worktree isolation fails on this PC: make a worktree by
  hand (`git worktree add`) if two coders ever run.
- Commit at working checkpoints with what was measured in the message. Never commit `captures/`, `third_party/`,
  `keys/`.
- A phase is done when its subplan's exit checks pass **and** `PROGRESS.md` has the numbers. A check that cannot run
  (no phone attached) is recorded as not run, never as passed.
- Design tables are the planner's. A coder who finds a number that cannot work (a wave no bot survives, a weapon whose
  rate breaks a budget) reports it with the measurement and uses `--set name=value` for the run; the planner changes
  the table.
- Python that edits files is written with the Write tool, never a bash heredoc (backslashes get mangled). Scripts run
  as `python -I -B`.

---

## 9. Risks and fallbacks

| Risk | Sign | Fallback |
|---|---|---|
| The look costs more than 11 ms GPU on the Moto | P1's bench | `TECH_SPEC` 5.10's cut order; then characters lit per vertex; last, with the owner's OK, the scene at 0.8 of native |
| Real-time 3D characters do not reach the concept | P1's picture against the target | Bake more into the vertex colours (bent normals, bounce), add the rim term; the last resort is rendered sprites with normal maps for enemies only, heroes staying 3D |
| 150 enemies cost more than 2 ms of sim | P2's `--sim stress` | Flow fields shared by target, steering on alternate ticks for the far ones, a hard cap by tier with tougher enemies in place of more |
| Enemy corrections exceed the downlink | P3's soak | RAVEFORM's priority accumulator and its lesson (`..\Raveform\docs\PROGRESS_m4_net.md`): spend the bytes on what a client can see |
| Web players cannot reach each other without a relay | P3 on mobile data | As RAVEFORM: the join says so plainly. A relay is the owner's call and an account |
| Asset packs fall behind the code | "Waiting on the planner" grows | Placeholders of the right format; content phases reorder to what exists |
| A world's pack is too big for an iPhone's browser | P7's web check | One world loaded at a time, the previous freed; half-size ground textures in the browser |
| The Sweep is not fun or not read | P2's gate | It is one rule in one file: tune the window and payoff, or make it the squad buff only. The game stands without it |

---

## 10. Assumed defaults (the owner can change any of these)

Landscape; sticks appear where the thumbs land; firing is holding the right stick past its dead zone; an AUTO-FIRE
setting fires at the nearest enemy when the right stick is idle; a gamepad and keyboard with mouse work wherever SDL
gives them; haptics on, with a setting; a reduce-flashing setting; English only; saves are local (the browser's in
localStorage); no accounts, no analytics, no network use but the update check, LAN co-op and the site's room server.

## 11. Sources used while planning

The sibling projects' docs and code (`..\Lightwell\docs\`, `..\Raveform\docs\TECH_SPEC.md` 8, `WEB.md`,
`RELEASE_PIPELINE.md`, `..\Papermarch\docs\ART_DIRECTION.md`, `..\Glowtide\docs\PLAN.md`), the owner's messages of
2026-11-26, and the kickoff brief `..\COOP_SHOOTER_KICKOFF_PROMPT.md`. The five candidate names were searched on the
web that day; none was a game.
