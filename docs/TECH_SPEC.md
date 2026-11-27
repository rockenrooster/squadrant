# SQUADRANT — Technical specification

How the game is built. Numbers are starting values (`PLAN` 0.8); file names in the sibling projects were read on
2026-11-26 and must be checked when copying. "LW-TS" is `..\Lightwell\docs\TECH_SPEC.md`, "RF-TS" is
`..\Raveform\docs\TECH_SPEC.md`, "RF-WEB" is `..\Raveform\docs\WEB.md`.

## 1. The fork

### 1.1 Rename map

| From | To |
|---|---|
| `lightwell`, `Lightwell`, `LIGHTWELL` | `squadrant`, `Squadrant`, `SQUADRANT` |
| `LW_`, `lw::`, log tags `LIGHTWELL`, `LWBENCH`, `LWSIM`, `LWLIFE` | `SQ_`, `sq::`, `SQUADRANT`, `SQBENCH`, `SQSIM`, `SQLIFE`; new: `SQNET` |
| `dev.lightwell.game`, `LightwellActivity` | `dev.squadrant.game`, `SquadrantActivity` |
| `rf::net`, `rf_rtc_*`, `RF_` in the copied net and web files | `sq::net`, `sq_rtc_*`, `SQ_` |
| Port 8093 (LIGHTWELL's web server), 8080 (RAVEFORM's) | 8095 |
| UDP 47777 and 47778 | 47787 and 47788 |

### 1.2 From LIGHTWELL

| LIGHTWELL | Here |
|---|---|
| `scripts\`, `cmake\`, `CMakeLists.txt`, `android\`, `web\shell.html` and icons, `.github\workflows\release.yml`, `tools\*.py`, `tools\web_check.mjs`, `.gitignore`, `.gitattributes` | **Copy and rename.** Delete what is LIGHTWELL's game (`songs.py`'s data, `design_data.py`'s tables: the content pack replaces it). Landscape in the manifest and the browser shell |
| `src\core\` | **Copy.** Add `fixed.h` (section 3.1) |
| `src\platform\` (the app's entry, haptics, frame timestamps, the updater's native side, the browser glue), the activity, `ApkUpdater.java`, `ApkInstallReceiver.java` | **Copy and rename** |
| `src\gfx\gl*`, `shader*`, `target*`, `text*`, `vfont*`, `lines*`, `debug_draw*`, `post*`, the font atlas, `frame.h` | **Copy.** `post` is the bloom chain and composite this game keeps |
| `shaders\prelude*.glsl`, `fullscreen.vert`, `bloom_*.frag`, `blur.frag`, `composite.frag`, `fxaa.frag`, `text.*`, `debug.*`, `capsule.*`, `glow.*`, `shadow.*` | **Copy**; `composite.frag` gains the grade of section 5.8 |
| `src\gfx\renderer*`, `world*`, `mesh*`, the cell, hall, shaft, debris and envgen shaders | **Replace** (section 5); read `world.cpp` first: its shadow pass and instance buffers are the pattern |
| `src\audio\mixer*`, `synth*`, `band*`, `src\game\audio_out*` | **Copy**; add the sample voices and buses of section 7 |
| `src\game\app*`, `ui*`, `save*`, `bench*`, `feedback*`, `pictures*`, `screens.cpp`, `gesture*` | **Copy and adapt**: the screen skeleton, settings, pause, the flow test, the layout lint, pictures and strips |
| `src\sim\`, `src\game\view*`, `game*`, `hud.h`, `tracks*` | **Replace** |
| `src\tools\headless.cpp`, `tests*.cpp`, `audio_render*` | **Copy and adapt** |

### 1.3 From RAVEFORM

| RAVEFORM | Here |
|---|---|
| `third_party\enet` (the local clone at its pinned commit) | **Clone locally** in `fetch-deps` beside SDL; no download |
| `src\net\wire.*`, `enet_remap.h`, `link.*`, `peer.*`, `sync.*`, `lobby.*`, `bots.*` | **Copy and rename.** These know nothing of RAVEFORM's game |
| `src\net\session.*`, `protocol.*` | **Model.** Keep the structure (channels, reliable events, the priority accumulator, claims, pause-on-leave); the messages are this game's (section 8) |
| `web\net.js`, `web\pre.js`, `web\netlify\coop_core.mjs`, `web\netlify\functions\coop.mjs`, `web\_headers`, `scripts\serve_web.mjs`, `tests\coop_server_check.mjs` | **Copy and rename**: the WebRTC wire, the room server as a Netlify function and inside the PC's server |
| `src\sim\player_controller.h` and the stick handling in `src\game\play.*`, `play_hud.*` | **Model** for section 4: floating sticks, dead zones, the assist |
| `src\game\screens_coop.cpp` | **Model** for the co-op screens (join list, code pad, address, lobby seats, refusals) |
| The activity's local-network permission, multicast lock and `checkForUpdate` / `startUpdate` | **Copy** into `SquadrantActivity` |
| `scripts\coop-phones.ps1`, `coop-device.ps1`, `net-seeds.ps1`, `stress-devices.ps1` | **Copy and rename** in P3 |
| `docs\RELEASE_PIPELINE.md`, `docs\WEB.md` "On Netlify" | **Model** for ours (P9) |

Nothing is copied from RAVEFORM's Vulkan renderer, its song sync or its game.

## 2. Build, scripts, app arguments

As LIGHTWELL's `CLAUDE.md` table, renamed, plus:

| Task | Command |
|---|---|
| The content pack (design tables and assets checked, `build\content\squadrant.sqpack` and `src\content\ids.gen.h` written) | `python -I -B tools\content.py [--check]`; the build runs it |
| An asset read back and described | `python -I -B tools\art\sq_check.py assets\mesh\hero.sqm` (the planner's checker; exit 1 on a bad file) |
| The loopback co-op soak | `build\desktop-dev\squadrant_headless.exe --net soak [--minutes 10] [--players 4] [--netsim loss=0.05,jitter=80,delay=10]` |
| The bake of one contract or all | `squadrant_headless.exe --sim bake [--contract W.N] [--rank standard] [--policy careful\|novice] [--seeds 10]` |
| Two desktop peers | `scripts\run-desktop.ps1 -AppArgs '--host --players 2 --bot'` and `-AppArgs '--join <ip> --bot'`; `--loopback-bots 3` puts the others in the host's process |
| The room server on the PC | `scripts\serve-web.ps1` (port 8095; it serves the build and answers `/coop`) |

App arguments: `--scenario play|bench_idle|bench_horde|bench_play|sim_hash`, `--contract W.N`, `--rank`, `--seed N`,
`--hero`, `--kit primary,heavy,gadget,suit`, `--bot careful|novice|reckless`, `--players N`, `--host`, `--join`,
`--loopback-bots N`, `--netsim spec`, `--picture <name>`, `--tier low|medium|high`, `--screenshot x.png`, `--frames N`,
`--strip K`, `--strip-step S`, `--res WxH`, `--dp-scale`, `--safe l,t,r,b`, `--set name=value`, `--silent`,
`--no-audio`, `--offscreen`, `--flow-test`, `--lint`, `--fresh`, `--reduce-flashing`, `--mute <passes>`, `--no-hud`.
Exit codes as LIGHTWELL's.

## 3. Simulation (`src/sim`)

### 3.1 Rules

No floating point, no allocation after `World::init`, no SDL, GL or audio, no clock but the tick. 60 ticks a second.

- Positions: `i32`, 1 unit = 1/1024 m. Angles: `u16`, 65536 = a turn; sine and cosine from a 4096-entry table.
  `fixed.h` has the few operations (multiply with shift, length by integer square root, `atan2` by table).
- The ground is flat: the simulation is two-dimensional. Height exists only for arcs (lobs, leaps, fliers), as a
  number an entity carries.
- Random numbers: one generator a stream (director, drops, each enemy's own from its spawn seed), never shared with
  the view.
- Everything is in fixed pools with generation handles: 4 players, 192 enemies, 512 projectiles, 256 pickups, 128
  hazards and placed things, 64 zones.

### 3.2 The tick

1. Inputs (each seat's move vector, aim angle, buttons) into intents.
2. The mission's rule and the director (spawns scheduled at least 30 ticks ahead, with their arrival).
3. Flow fields (section 3.3), then enemies: think every fourth tick in four staggered groups, move every tick.
4. Players: move, dash, weapons (fire patterns emit projectiles and beams).
5. Projectiles and zones: move, hit, apply damage and statuses through one `damage()` that knows armour, affixes,
   mods and marks.
6. Deaths: drops (from the death's own seed), the quadrant it lights, the Sweep, splits and bursts.
7. Hazards; pickups; meters; the objective.
8. Events out to the view and to the net layer (one list, the same for both).

Collision: a uniform grid of 2 m cells for enemies and projectiles; circles against circles; arena blockers are circles
and boxes from the arena file. Enemies push each other apart with a soft separation, never a hard solve.

### 3.3 The horde

- **Flow fields.** The arena is a grid of 0.5 m cells (at most 192 × 192). One field a target (each standing hero,
  the objective), rebuilt in rotation, one a tick, by a breadth-first flood with blockers and a cost for hazards. An
  enemy that chases reads its target's field; nobody runs a path search of its own.
- **Verbs.** An enemy kind is a row of the content pack: a movement verb, up to two attack verbs, a defence verb, each
  with its numbers (`CONTENT` 2). The code has one small state machine a verb. A new enemy kind is a row; a new verb is
  code.
- **Budget.** 150 alive at High's cap. Far from every hero (beyond 30 m) an enemy thinks every sixteenth tick.

### 3.4 Weapons

A weapon is a row: a fire pattern, a projectile kind, numbers, a slot, heat or ammunition. Mods and Illegal traits are
rows of modifiers applied when the kit is built into a `WeaponState`, so the firing code reads plain numbers. The
verbs are `CONTENT` 2's: fifteen fire patterns, twenty-four projectile kinds. Hits are resolved on the tick the
projectile overlaps, in the owner's simulation (section 8).

### 3.5 Determinism and the bots

The same inputs and seed give the same world on every platform: `--scenario sim_hash` prints a hash of the world after
N ticks and must match across Windows, Android and the browser (`scripts\simhash-android.ps1`, the web check). The bots
(`careful`, `novice`, `reckless`) are part of `src/sim` and play through the same inputs a person does: they are the
soak, the bake and the co-op test's other seats.

## 4. Input (`src/game/input.*`)

- Touch: a stick is born where a finger lands in its half (`GAME_DESIGN` 2), 56 dp radius, dead zone 12%, the knob
  follows the finger and drags the base when pulled past the rim. The right stick's direction is the aim; past 35% it
  fires. Buttons are hit-tested first, with 8 dp of slop.
- Aim help is in the simulation (it must be the same for the owner's hits): section 3.4's projectiles bend, not the
  stick.
- Gamepad and keyboard with mouse through SDL; the pointer's aim is the direction from the hero's screen position.
- Settings: stick size, left-handed, auto-fire, aim help, haptics.
- The flow test drives the same events.

## 5. Renderer (`src/gfx`)

### 5.1 Rules

LW-TS 5.1 word for word: OpenGL ES 3.0 only, the same shaders on Android, Windows and WebGL 2, forward shading, HDR,
linear light, no heap allocation in a frame, every GPU object rebuildable after a lost context. The HDR format
fallback chain is LIGHTWELL's.

### 5.2 Frame

| # | Pass | Target | Draws |
|---|---|---|---|
| 1 | Shadow | 1024² depth (High 2048²; Low none) | Heroes, enemies, props from the sun: an orthographic box fitted to the camera's ground footprint plus 6 m, snapped to texels |
| 2 | Stamps | The battlefield layer (5.6) | This frame's new stains and settled casings, as instanced quads |
| 3 | Scene, solid | Full resolution HDR + depth | The ground; props; heroes, weapons, enemies, flying parts; then blended onto the ground: rings, telegraphs, the quadrant lines |
| 4 | Scene, light and smoke | The same | Smoke (alpha, lit), then additive: fire, flashes, tracers, bolts, sparks, glow sprites, pillars, sun shafts |
| 5 | Warp (Medium, High) | Reads a ½ resolution copy of 4 | Heat haze and shockwave rings |
| 6 | Bloom | LIGHTWELL's chain | |
| 7 | Composite | 8-bit target (the back buffer on Low) | Scene + bloom → exposure → tone map → the world's grade → vignette → grain → sRGB |
| 8 | Anti-aliasing | The back buffer | FXAA (Medium, High) |
| 9 | HUD | The back buffer | Panels, stroke text, small text, sticks; never bloomed |

About 80 draw calls. Everything that repeats is instanced.

### 5.3 Meshes and animation

- A mesh (`.sqm`, section 9.3) is rigid parts: every vertex belongs to one bone. A vertex carries position, normal,
  colour, baked ambient occlusion, bone and material index. No textures.
- An instance is: position, yaw, scale, tint (the seat's colour or white), flash, glow pulse, and a row of the **bone
  texture**: an `RGBA32F` texture 64 wide (32 bones × 2 texels: position, quaternion) and 512 high, written once a
  frame with the rows in use. The vertex shader reads its bone's two texels with `texelFetch` and places the vertex:
  `pos_b + rotate(quat_b, v − pivot_b)`.
- Clips (`.sqa`) store model-space bone transforms at 30 frames a second. The view samples and blends at most two
  clips an instance (run and idle by speed; an attack over them), on the CPU. A hero's bones flagged **upper** are
  then turned about the pelvis by the difference between aim and run direction. Enemies beyond 20 m animate on
  alternate frames; on Low, beyond 12 m.
- Weapons are meshes of their own, placed at the hero's `grip` attach point; they carry `muzzle` and `eject` points
  for flashes and casings.
- **Death is the same mesh.** A dying enemy's instance stays; the view gives each bone a velocity and a spin from the
  killing hit, lets it fall, bounce once and sink. No separate debris meshes.
- Shading: `albedo × ao × (ambient + sun × shadow × gobo + Σ lights) + specular (roughness, metal, coat) + rim + glow
  + flash`. Two LODs a mesh; the second is drawn beyond 18 m and on Low for enemies always.

### 5.4 The ground

One quad the size of the arena plus an apron, shaded from: a four-layer texture array of the world's materials (512²
albedo; 512² normal with roughness in blue and height in alpha, used to sharpen the blend), the arena's 256² **splat
map** (weights of materials 1 to 3 over material 0; alpha is wetness), the battlefield layer, the shadow map, the gobo
and the binned lights. Wet ground is darker, smooth, and mirrors the lights as a tight highlight: that is the puddles
of the concept, without a reflection pass. Props are meshes with baked occlusion, and a soft dark blob under each
baked into the splat's shading by `tools/art`.

### 5.5 Lights

- **Sun**: direction, colour and strength from the world's row of `design/look.json`. Shadow from pass 1 with 4 taps
  (High 9). The **gobo**, a 512² tiling mask scrolled slowly in the sun's ground projection, multiplies the sun on the
  ground and on everything standing on it.
- **Ambient**: a flat colour; the baked occlusion does the rest.
- **Effect lights**: at most 48 a frame (Low 24): position, range, colour, strength, with a smooth fall-off to zero at
  the range. The view owns their lifetimes (a flash is two frames). Each frame the CPU bins them into 16 × 9 screen
  tiles, at most 8 a tile (Low 4), written to a 32 × 9 `RGBA8UI` texture of light indices; lights are a uniform array.
  The fragment shader loops over its tile's indices. On Low, characters take the lights per vertex.
- Uniform arrays indexed by a variable are fine; **constant** arrays indexed by a variable are not (section 12).

### 5.6 The battlefield layer

A texture that covers the arena (2048², Low 1024²; `RGBA8`: a stain's colour and coverage) plus a 1024² `RG8`
(smoothness added, darkness added). Goo, scorch, frost, acid, drag marks and settled casings are **stamped into it
once** (pass 2) and then cost nothing. The ground shader reads it. Cleared at the start of a contract. While a stain
is fresh and glowing it is also a live decal quad for its first seconds. The layer is rebuilt empty after a lost
context: stains do not survive backgrounding, and that is accepted.

### 5.7 Particles

Pools on the CPU (High 4096, Medium 2048, Low 1024), drawn as instanced billboards from one 2048² atlas of flipbooks
(`assets/fx/fx.json`). Kinds: fire, smoke, flash, spark (a stretched quad along its velocity), splash, glow, ring,
shard, casing (a mesh of 12 triangles while it flies), weather (a world's rain, snow, spores, embers, drawn in a box
that follows the camera). Smoke is lit by ambient and sun through the gobo. A bolt is a strip rebuilt every second
frame from a jittered polyline. No sorting: additive kinds do not need it and smoke is drawn back to front by its pool
order, which is close enough.

### 5.8 Composite

LIGHTWELL's, with the world's grade from `design/look.json`: exposure, bloom strength, contrast, saturation, shadow
tint, highlight tint, vignette, grain, and a fog colour and density applied by depth in pass 3 and 4's shaders. The
numbers for world 1 are those `concept/look_post.py` used to make the target picture. Screen shake moves the camera,
never the HUD. Hit-stop pauses the view's clock and the simulation together for alone play; in co-op it is the view
only (the simulation never stops for a seat).

### 5.9 Tiers

| | Low | Medium | High |
|---|---|---|---|
| Shadow | Blobs (a soft ellipse an instance, offset along the sun) | 1024², 4 taps | 2048², 9 taps; characters shadow themselves |
| Effect lights | 24, 4 a tile, per vertex on characters | 48, 8 a tile | 48, 8 a tile |
| Particles | 1024 | 2048 | 4096 |
| Battlefield layer | 1024² | 2048² | 2048² |
| Enemies alive (the director's cap) | 80 | 110 | 150 |
| Enemy LOD | Always the second | By distance | By distance |
| Bloom scales | 4 | 5 | 6 |
| Warp, grain, aberration | Off | On | On |
| Sun shafts | Off | 6 cards | 12 cards |
| Anti-aliasing | Off | FXAA | FXAA |
| Weather particles | Half | Full | Full |

Choice as LIGHTWELL's: `tier.txt`; on first launch `bench_horde`'s scene runs a second a tier from High down behind
the loading card and the first with a late share under 2% is kept. The browser: Medium on a touch screen, High
otherwise. In co-op the enemy cap is the **host's** tier's; a client on a lower tier draws the far ones as LOD 2
without animation.

### 5.10 The cut order

When the floor phone misses the contract on Low, cut in this order, measure after each, stop when it passes, record
it: shadow blobs off beyond 15 m → lights a tile to 3 → particles to 768 → bloom to 3 scales → the battlefield layer
to 512² → ground normal maps off → **last, with the owner's OK:** the scene at 0.8 of native with the HUD at native.

Starting budget on the floor phone at Medium, in ms: shadow 1.0, stamps 0.1, solid 4.5, light and smoke 1.8, warp 0.3,
bloom 1.6, composite and FXAA 1.2, HUD 0.4.

## 6. The view (`src/game/view.*`)

Turns simulation events into what is seen and heard: instances and clips, the flying parts of the dead, particles,
effect lights, stamps, decals, damage numbers, camera (follow, look-ahead, shake), haptics, sound events. It owns
nothing the rules read. It interpolates between the last two ticks for display. It is split by concern from the start
(`view_actors`, `view_fx`, `view_lights`, `view_hud`, `view_camera`), each a file under 800 lines.

## 7. Audio

### 7.1 Device, mixer, band

LIGHTWELL's (LW-TS 7.1, 7.3), with the band's songs in `design/songs/` in RAVEFORM's format and four intensity layers
a song (`AUDIO_DIRECTION` 5): a layer is a set of the song's parts that the band fades in or out on a bar line.

### 7.2 Sample voices

New. 32 voices (Low 24), each: a sample (16-bit mono, 32 kHz, in memory), position in it, pitch (linear resampling),
gain, pan, bus, an optional loop. An **event** (`design/audio.json`) is one to four layers, each with variations
chosen in rotation, a pitch and level range, a bus, a priority and a minimum gap. The view posts events with a screen
position and an owner seat; the audio thread takes them from a lock-free queue. Loops (burners, tools, the Accountant)
have start, hold and release parts.

### 7.3 Buses and the duck

The seven buses of `AUDIO_DIRECTION` 2, each a gain; **Big** drives a side-chain that turns Music and the gun buses
down; RAVEFORM's reverb is a send with the world's tail colour; LIGHTWELL's limiter is last. Squad guns pass a
one-pole low-pass set by distance.

### 7.4 The quadrant chord

Four held voices of the band, one a quadrant, in the song's key: on while lit, with a level that follows the drain. A
Sweep is the band's `stab` event on the next sixteenth.

### 7.5 Offline

`squadrant_headless --render-audio event|song|fight --out x.wav`, and `tools\wav_metrics.py` (LIGHTWELL's, with LUFS
added) for `AUDIO_DIRECTION` 6's numbers. `fight` renders 60 s of the bots playing `bench_play` through the real mix.

### 7.6 The browser

LIGHTWELL's (LW-TS 7.6): one thread, the mix rendered at the start of each frame; samples decoded once at load.

## 8. Netcode

### 8.1 Model

RAVEFORM's (RF-TS 8.1): a listen server, 2 to 4 peers, a phone, PC or page as host. **Soft sync**: every device
simulates the whole world and the host nudges it with events and corrections. A player decides for themself. Peers are
trusted (friends in one room).

| Thing | Who decides | How it travels |
|---|---|---|
| A hero's pose, aim, firing, weapon in hand | Its own device | Unreliable, 30 Hz, the last two states; shown about 66 ms behind |
| Dash, gadget, Overtime, swap, damage taken, down | Its own device ("what you see is what hits you") | Reliable events |
| A hero's shots | The owner simulates and resolves hits; the others draw replicas from the fire events | Hit claims: reliable, batched a tick (`enemy id, damage, status, shove`) |
| Enemy spawns | The host's director | Reliable batch `{arrival tick, id, kind, affixes, position, seed}` at least 30 ticks early: the arrival effect hides the delay |
| Enemy motion and state (target, wind-up, shield) | Everyone simulates; the host is the reference | Unreliable corrections picked by a priority accumulator (near that client, fast, long unsent), ≤ 1200 bytes a packet, 15 Hz a client |
| Enemy health and death | The host | Claims in, death events out (reliable). The claimant predicts the death; one not confirmed in 300 ms is undone |
| Enemy attacks | The target's own device decides whether it was hit | The damage-taken event |
| Scrap and mods | Each device, for its own player, from the death event's seed | Nothing |
| Power-ups, crates, the objective, quadrants, the Sweep, the multiplier, the mission's state | The host | Reliable events and a 4 Hz heartbeat |
| Hazards | Nobody: the contract's seed and the tick | Nothing |
| Revive | The host, on the reviver's claim | Reliable |
| The contract, rank, mutators, seed | The host (the lobby) | The lobby message and the start message |

Corrections are applied as an error offset an enemy that decays over about 150 ms; a snap past 3 m.

### 8.2 Time

RAVEFORM's clock sync (RF-TS 8.2, first bullet): an NTP-style exchange at 4 Hz, the minimum-delay sample of the last
16, the client steering its tick by ±1%, never a jump. There is **no song sync**: each device plays its own band, and a
Sweep's stab lands on that device's next sixteenth. Pause-on-leave is RAVEFORM's (a device that leaves the screen says
so; the room pauses up to 60 s).

### 8.3 Lobby and discovery

RAVEFORM's (RF-TS 8.3), with this game's ports and magic: a host broadcasts a beacon twice a second on UDP 47787
(magic `SQ01`, protocol version, host name, seats, state, the contract's world and rank); the game runs on UDP 47788
(ENet: channel 0 reliable ordered, 1 unreliable sequenced, 2 lobby). Join from the list, by the four-symbol room code,
or by address. Android holds the multicast lock while browsing and asks for the local network where Android 17 wants
it. The handshake checks the protocol version and the **content hash** (section 9.2): a mismatch says which side is
older.

The lobby message carries each seat's kit (hero, the two weapons with level, rarity, mods and trait, gadget, suit,
certifications) and the host's contract choice. A kit is checked against the content pack and its numbers are clamped
to what a save could hold: trust, but no nonsense.

### 8.4 The browser

RF-WEB "Co-op": ENet's datagrams ride WebRTC data channels (unordered, never resent); pages find each other through
the site's room server (a Netlify function; a Map in the PC's server), which sees rooms, offers and answers and never
the game; public STUN gives addresses; no relay. Pages play with pages only. The join screen's failure line is
RAVEFORM's, re-worded for this game.

### 8.5 Budgets and tests

RAVEFORM's limits (`PLAN` 5). The loopback transport runs a host and three bot clients in one process; the simulator
adds delay, jitter, loss, duplication and reordering. The soak (ten simulated minutes of `bench_play`, four seats)
asserts: enemy position error against the host P95 ≤ 1.0 m and never above 4 m for more than 0.5 s; the same enemies
alive on every peer within 300 ms; the mission's state identical at every heartbeat; bandwidth inside the limits; no
malformed packet accepted (a fuzz of every message). Parse defensively: every length, count and id checked, never an
allocation from a size field.

## 9. Content and assets

### 9.1 Design tables (the planner's)

`design/heroes.json`, `weapons.json`, `traits.json`, `mods.json`, `gadgets.json`, `suits.json`, `certs.json`,
`powerups.json`, `mutators.json`, `enemies.json`, `affixes.json`, `bosses.json`, `worlds.json`, `contracts.json`,
`audio.json`, `look.json`, `tuning.json` (every loose number of `GAME_DESIGN`), `vector_font.txt`, `songs/`. Each file
starts with a `"_schema"` line naming its fields; `design/README.md` explains every field once.

### 9.2 The pack

`tools/content.py` reads the tables and `assets/`, checks them (every reference resolves, every verb is in the
vocabulary, every asset named exists and passes its own check, numbers in range), and writes one file,
`squadrant.sqpack` (a table of contents, then the tables as flat little-endian records, then the assets as they are),
and `src/content/ids.gen.h`. The **content hash** is a 64-bit hash of the tables' bytes. The game maps the pack and
reads records in place: no parsing at start beyond the header. `--set name=value` overrides `tuning.json` for a run.

### 9.3 Asset formats (little-endian; the planner's exporters write them, `tools/art/sq_check.py` reads them back)

**`.sqm`, a mesh**

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | `"SQM1"` |
| 4 | 2 | `u16` version = 1 |
| 6 | 2 | `u16` bone count (1 to 32) |
| 8 | 2 | `u16` attach count |
| 10 | 2 | `u16` material count (1 to 8) |
| 12 | 2 | `u16` LOD count (1 or 2) |
| 14 | 2 | `u16` 0 |
| 16 | 4 | `u32` vertex count (at most 65535) |
| 20 | 4 | `u32` index count, all LODs |
| 24 | 24 | `f32` bounds: min x, y, z, max x, y, z (rest pose, metres) |
| 48 | 32 × bones | `char name[16]`; `i16` parent (−1 for none); `u16` flags (bit 0: upper body); `f32 pivot[3]` |
| | 44 × attach | `char name[16]`; `u16` bone; `u16` 0; `f32 pos[3]`; `f32 dir[3]` |
| | 8 × materials | `u8` roughness; `u8` metal; `u8` glow (strength = value / 16); `u8` flags (1 seat tint, 2 seat glow, 4 faction glow, 8 two-sided); `u8` coat; 3 × `u8` 0 |
| | 8 × LODs | `u32` first index; `u32` index count |
| | 24 × vertices | `f32 pos[3]`; `i8 normal[3]`; `u8` bone; `u8 rgb[3]` (sRGB); `u8` occlusion; `u8` material; 3 × `u8` 0 |
| | 2 × indices | `u16` |

Axes: x right, y forward (the direction a character faces is +x at yaw 0; the file's y is the simulation's y), z up.
Metres.

**`.sqa`, a set of clips for one skeleton**

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | `"SQA1"` |
| 4 | 2 | `u16` version = 1 |
| 6 | 2 | `u16` bone count (the mesh's) |
| 8 | 2 | `u16` clip count |
| 10 | 2 | `u16` 0 |
| 12 | 28 × clips | `char name[16]`; `u16` frames; `u16` frames a second; `u16` flags (bit 0: loops); `u16` 0; `u32` first frame |
| | 20 × frames × bones | `f32 pos[3]` (where the bone's pivot is, model space); `i16 quat[4]` (x, y, z, w × 32767) |

A vertex `v` of bone `b` is drawn at `pos_b + rotate(quat_b, v − pivot_b)`. In the rest pose `pos_b` is the pivot and
the quaternion is identity. Clip names the code may ask for: `idle`, `run`, `attack`, `windup`, `hit`, `special`; a
mesh without one falls back to `idle`.

**Ground set**, a world: `assets/tex/wNN_albedo_K.png` (512², sRGB, tiling over 4 m), `wNN_nrh_K.png` (512²: red and
green the normal's x and y, blue roughness, alpha height), K = 0 to 3; `wNN_gobo.png` (512², one channel, tiling).

**Arena**, `assets/arena/wNN_name.json`: size in metres; `splat` (a 256² PNG beside it); `props` (mesh, position, yaw,
scale, an optional blocker); `blockers` (circles and boxes); `spawners` (kind: burrow, edge, nest, pod, door, sky;
position); `pod`; `sites` (objective places by mission type); `lights` (fixed effect lights); `hazards`; `weather`.

**Effects**, `assets/fx/fx_atlas.png` (2048², straight alpha) and `fx.json`: for each flipbook its rectangle, columns,
rows, frame count, frames a second, blend (add or alpha) and pivot.

**Sounds**: `AUDIO_DIRECTION` 7.

### 9.4 Packs and size

The APK carries everything. The browser build carries the code, the shared assets and world 1; each other world's
ground set, arenas, fauna meshes and sounds are one file fetched when its board tab is first opened and kept by the
browser's cache. Budget: a world at most 6 MB, shared at most 14 MB.

## 10. Verification and performance

### 10.1 Scenarios and pictures

| Name | Is |
|---|---|
| `play` | The game |
| `bench_idle` | The Clearing, four heroes standing, sun and weather: the floor of the frame cost |
| `bench_horde` | `PLAN` 5's graded scene. In P1 it is scripted (no rules: actors on rails, effects on timers); from P2 it is the bots in a contract held at its peak |
| `bench_play` | A contract played by the bots from the drop |
| `sim_hash` | Section 3.5 |
| Picture `concept` | The moment of `concept/look_B_clean.png`, placed by a script: the same actors, poses, effects and camera |
| Pictures `world_N`, `fx_<name>`, `screen_<name>`, `hud_<state>` | A fixed moment each, for review and for the lint |

A strip is K frames S ticks apart tiled into one picture (`tools\contact.py`).

### 10.2 Tests and lints

Unit tests (fixed-point maths, pools, the damage function, every fire pattern and projectile kind, every enemy verb
against a dummy, the Sweep, the director's rules, save round trip, message round trips and the packet fuzz); the
determinism test; a 10-minute bot soak with no allocation and no invalid handle; the layout lint on every screen at
2400×1080, 1280×720, 2340×1080, 1600×720, 2000×1200, 1920×1200, 2780×1264 and three browser windows; the flash audit
(LIGHTWELL's, 150 frames of each flashing moment: the Sweep, an explosion, a boss's death, lightning in world 5); the
content check; glslangValidator on every shader; ASan and UBSan on the tests and the headless tool.

### 10.3 The bake

`--sim bake` plays a contract with a bot policy over N seeds and prints one JSON line: finished share, time against
par, downs, bleed-outs, Sweeps, the peak alive, damage taken by source. `GAME_DESIGN` 9 has the windows. P4 builds it;
P7 and P8 run it on every contract and the planner retunes what falls outside. Baked numbers (par times, star
thresholds) go back into `design/contracts.json` by the planner.

### 10.4 Benchmarks

LIGHTWELL's device scripts and the contract of `PLAN` 5; per-pass GPU times by timer queries where the driver has
them; the net soak's figures; every result a JSON file in `captures\bench\` and a line in `PROGRESS.md`.

## 11. Game layer

Screens are LIGHTWELL's skeleton (one function a screen, immediate-mode UI in dp units, the safe area, the back
gesture, the flow test walking every way in and out). The save is one versioned file (the browser: one localStorage
key): rank, pay, scrap, parts, owned weapons with level, rarity, mods and trait, unlocked things, stars a contract and
rank, settings. It is written to a temporary name and renamed; a save that fails its checksum is kept aside and the
previous one loaded. Nothing in the save is trusted by another peer (section 8.3).

## 12. Traps

LW-TS 10 holds in full. In addition:

- **Shaders.** No constant arrays indexed by a variable (the OnePlus 12R draws nothing and reports nothing). `mediump`
  is 16 bits on the floor phone: world positions, the bone maths, light positions and anything multiplied by time are
  `highp`. `texelFetch` on an integer texture needs a `highp usampler2D`.
- **WebGL 2.** `RGBA32F` textures can be fetched but not filtered and need no extension to **sample**; rendering to
  float needs `EXT_color_buffer_float`. No base instance. One thread: the bake of nothing may run on a frame; a
  world's pack is decoded in slices.
- **The bone texture** is written with one `glTexSubImage2D` a frame, rows packed from zero; an instance's row is its
  index in that frame's list, not a stable id.
- **Net.** A page's data channel has no UDP port: RAVEFORM's `wire.cpp` already hides that; do not add address logic
  above it. The loopback soak finds most protocol mistakes in a minute: run it before any device.
- **Co-op and tiers.** The cap on enemies is the host's; nothing a client does may change who is alive.
- **Fixed point.** A product of two positions overflows 32 bits beyond 1.4 km²: lengths go through the 64-bit helper
  in `fixed.h`, always.
- **The splat map's alpha is wetness, not coverage.** Load it without premultiplying; an image library that
  resizes it as RGBA (Pillow does) multiplies the material weights by it and the moss disappears.
- **The stroke font** is RAVEFORM's format with base-36 points on a 16 by 24 grid (`design/vector_font.txt`'s
  header): LIGHTWELL's `vfont` loader reads one decimal digit a coordinate and must be widened. Flat caps.
- **The PC is not the phone.** A picture that is right on the PC must be captured on the Moto before it is believed.
