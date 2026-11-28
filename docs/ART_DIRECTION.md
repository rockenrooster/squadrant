# SQUADRANT — Art direction

The owner's brief: graphics at "crysis level", "visually impressive"; the standing note from RAVEFORM: "much more color
(even multi color), size and glow variety ... Wow me!". The owner picked look direction **B, "animated feature"**
(2026-11-26). The target picture is `concept/look_B_animated.png` (with the placeholder HUD) and
`concept/look_B_clean.png` (without): a Blender render made by `concept/look_scene.py` and graded by
`concept/look_post.py`. Everything in it was built by script from primitives, which is how every asset of the game is
made (`tools/art`).

The planner owns this document, `tools/art`, `tools/audio`, `assets/` and `design/look.json`. The engine's side of
each feature is in `TECH_SPEC` 5.

## 1. The look in one paragraph

**Chunky, saturated heroes and creatures with real light on them, in places with weather.** Shapes are bold and
simple like an animated film's; light is not: one sun with soft shadows broken by cloud or canopy, a cool sky filling
the shade, and every muzzle flash, flame, bolt and explosion a real light that reaches across the ground and up the
enemies. Glowing things glow (bloom), wet things shine, and the battlefield remembers: casings, goo and scorch stay.

Four rules for every asset and every frame:

1. **Silhouette and one colour first.** Each kind reads as one shape and one colour at 40 pixels: a hero is a seat
   colour with a white crest; a Skitter is an indigo teardrop with a magenta dot at the back.
2. **Saturated things on a calm ground.** The ground is mid-value and lower in saturation than anything that moves.
   The brightest, most saturated pixels on screen are heroes, shots, enemies' glow, pickups, in that order.
3. **Light is the spectacle.** A frame with nothing firing must still be handsome (sun, shade, glow plants); a frame
   with four guns firing must show four pools of coloured light and still be readable.
4. **One glow colour a faction.** Each world's fauna has one glow colour that no seat and no pickup uses (section 2).
   Glow marks what bites or bursts.

## 2. Palette

Colours are sRGB hex. Linear values for the engine come from `design/look.json`, never retyped.

| Role | Colour | Notes |
|---|---|---|
| Seat 1 | `#FF8A1F` orange | Armour plates, ring, tracers, HUD plate. Notch pattern on the ring: one |
| Seat 2 | `#2E94FF` blue | Two notches |
| Seat 3 | `#FFD21E` yellow | Three notches |
| Seat 4 | `#9CFF2E` lime | Four notches (the notches make the seats readable without colour) |
| Hero base | `#3F434D` gunmetal, `#8B9099` steel, crest and stripes `#E4E6EA` | The same on every seat |
| Gun metal | `#2A2D33`, brass `#F2C14E` | Brass is casings, belts and the Accountant's drum |
| Scrap (money) | `#FFC83A` gold, lit | Hexagon nuts; nothing else is this gold |
| Health / shield | `#5AF078` / `#78D2FF`; health low `#FF4650` | HUD only |
| Rarity | Issue `#9AA0A8`, Shop `#5AD46A`, Custom `#4AA8FF`, Prototype `#B46BFF`, Illegal `#FFC83A` | Crate seams, light pillars, item cards |
| Telegraph | `#FF3B30` ground shape, `#FFFFFF` line, `#FF3B30` pulsing ring | The same in every world (`GAME_DESIGN` 6) |
| UI ink / paper | `#0A0C14` ink, `#F2EDE0` paper, hazard `#FFD21E` on `#0A0C14` | Section 8 |

Fauna, one row a world: body, second colour, **glow**.

| World | Body | Second | Glow | Ground family |
|---|---|---|---|---|
| 1 Verdigris Basin | `#3A1E78` indigo | `#7A2A88` violet | `#FF2E8A` magenta | Browns and greens |
| 2 Rustwater Flats | `#8A4A2A` rust | `#C8B89A` bone | `#35E0D0` teal | White salt, rust |
| 3 Coldharbor | `#DDE9F2` frost white | `#6E9CC4` ice blue | `#FF7A2E` ember orange | Blue-white, grey |
| 4 The Underglow | `#20263A` slate | `#4C6A5A` lichen | `#C58CFF` ghost violet (the fungus glows green; the fauna must not, beside seat 4's lime) | Near black |
| 5 Tidebreak Rig | `#1F5A5E` sea green | `#D8C9A8` shell | `#FFE14A` lantern yellow | Steel blue-grey |
| 6 Slagworks | `#2A2420` soot | `#6A5A50` iron | `#FF5A14` molten | Dark brick, orange spill |
| 7 Glasswind Canyon | `#F0F4FF` glass | `#B8A0FF` lilac | `#3AF0FF` cyan | Red sand |
| 8 Greenfall City | `#27482A` leaf | `#8A8F99` old steel | `#FF4A3A` signal red | Grey asphalt, neon spill |
| 9 The Brood Deep | `#5A1430` wine | `#C89A6A` resin | `#FFB02E` amber | Red-brown membrane |
| 10 Brightacre Tower | `#F4F4F6` office white | `#C8A04A` gold | `#FF2E5A` alarm red | White marble |

A seat colour never appears on fauna; where a glow comes near a seat colour (worlds 3, 5, 9 against orange and
yellow) the fauna's glow is the pulsing one and sits on a body of a very different value.

## 3. Light

World axes: x right, y away from the camera (up the screen), z up. The camera looks down 57° from the horizon.

- **Sun (key).** Travels toward `normalize(0.62, −0.50, −0.60)`: from the top left of the screen, 37° above the
  ground, so shadows fall down and right, toward the player's eye. Soft edge (2.5° disc).
- **Gobo.** The sun passes through a slow-moving shadow pattern (canopy leaves, cloud, girders: one tiling texture a
  world) so the ground is dappled and things walk through light. This is half of the look and costs one texture read.
- **Sky fill.** A flat ambient in the shade colour of the world, with baked ambient occlusion in the vertex colours.
- **Rim.** A view-space rim term in the sky colour on characters, so a dark enemy on dark ground keeps its edge.
- **Effect lights.** Point lights with a range, no shadows. Strength is measured against the sun: a muzzle flash is
  **twice the sun at 1 m**, an explosion **eight times the sun at 3 m**. They are what the eye follows.
- **Exposure** is fixed a world (no auto-exposure in play: a flash must look like a flash).

| World | Sun colour, strength | Shade colour | Gobo | Fog | Mood in one line |
|---|---|---|---|---|---|
| 1 | `#FFE3B4`, 1.0 | `#3A5A78` | Canopy leaves, drifting | Light, warm | Golden shafts in a green room |
| 2 | `#FFFFFF`, 1.4 | `#8A6A4A` | Thin cloud; the dust wall | Heat haze | Bleached, hard, hot |
| 3 | `#9CC4FF`, 0.5 | `#28406A` | None; aurora bands in the sky colour | Breath and steam | Blue dusk with orange lamps |
| 4 | None | `#101820` | — | Thick, close | Only what glows, and you |
| 5 | Lightning only (flashes of 3.0) | `#1A2836` | Rain streaks, searchlight cones | Rain | Black steel, white flashes |
| 6 | `#FFA858` from below (the channels: fixed lights), four cool white `#DCE6F0` high bay lamps an arena | `#262830` (was `#2A1810`: see pack A9) | Smoke | Smoke, sparks | Lit from the floor |
| 7 | `#FF9A6A`, 1.1, low (20°) | `#5A3A78` | Crystal caustics in colours | Clear | Long shadows, rainbows |
| 8 | Moon `#8AA4D8`, 0.25 | `#141A28` | Rain | Rain, mist | Neon and headlights on wet road |
| 9 | None; a pulsing ambient | `#3A1018` | Membrane veins | Humid | Inside something alive |
| 10 | Earthlight `#BFD8FF`, 0.9 | `#C8CCD8` | Window frames | None | Clean, white, then red when the alarm goes |

Numbers that judge a screenshot of the picture `concept` against `concept/look_B_clean.png` (LIGHTWELL's
`tools/look_stats.py` and `picture_compare.py`): dark share within ±0.05 of the target's, mean luminance within ±0.04,
and the four seat rings each the most saturated pixels within 2 m of their hero. The target's own numbers are in
`concept/look_numbers.txt`.

## 4. Shape

| Class | Height or length | Read at 40 px as | Built from |
|---|---|---|---|
| Hero | 2.4 m tall (1.15 × a 2.1 m build) | Two stacked pauldrons, a helmet with a white crest pointing where it faces, a pack, a gun as long as the body | 14 rigid parts |
| Small enemy | 0.9 to 1.4 m | One body shape, one glow dot | 6 to 10 parts |
| Medium enemy | 1.5 to 2.2 m | A body and one feature (a sac, a shield, a neck) | 8 to 14 parts |
| Large enemy | 3 to 5 m | Plates, limbs that swing, several glow points (its weak places) | 12 to 20 parts |
| Boss | 8 to 20 m | It does not fit on screen whole | 20 to 40 parts |

- Proportions are heroic and blunt: heads 1.16 × natural, guns 1.3 ×, hands and feet big, no thin parts under 4 cm
  (they vanish at phone size).
- Everything is **rigid parts** on a simple skeleton: a body is plates and segments, never a deforming skin. That is a
  style (armour, shells, machines) and it is what lets an enemy come apart into its parts when it dies.
- Every enemy kind has one silhouette nobody else has, drawn in `concept/` before it is modelled. A recolour is never
  a new kind.
- Edges are bevelled (2 to 3 cm) so they catch a highlight; flat faces are avoided on anything that turns.

## 5. Surfaces

No texture maps on things that move. A vertex carries its colour, its baked ambient occlusion and a material index;
the material table (eight entries a mesh) carries roughness, metal, glow and flags:

| Flag | Means |
|---|---|
| Seat tint | The stored colour is a grey value; the engine multiplies it by the seat's colour (hero armour, tracers) |
| Seat glow | Glows in the seat's colour (visor, pack vents, ring) |
| Faction glow | Glows in the world's glow colour and pulses with the enemy's state (calm, winding up, about to burst) |
| Hit flash | The whole mesh adds white for two frames when hit (every enemy) |

Material classes and their roughness: painted armour 0.32 with a clear coat, bare steel 0.40 metal, gun metal 0.30
metal, brass 0.25 metal, chitin 0.22 with a coat, hide 0.45, flesh and sacs 0.20 (they also glow), bone 0.40, leaf
0.42, rock 0.85. The ground is the one textured surface: four tiling materials a world (albedo and normal with
roughness), mixed by a splat map, with wetness from the splat map's fourth channel (dark, smooth, reflecting the
effect lights).

## 6. Effects

One language, so a player learns it once.

| Thing | Looks like | Light |
|---|---|---|
| Muzzle flash | A hard star for 2 frames, in a warm white tinted by the seat | 2 × sun at 1 m, 4 m range, 2 frames |
| Tracer | A streak 1.5 to 3 m long in the seat's colour with a white core | None (bloom does it) |
| Casing | A brass cylinder thrown right and back, bounces once, stays for good | — |
| Bullet hit | A spark fan on metal and rock; a splash in the fauna's glow colour on flesh | A blink |
| Fire | Flipbook flames, yellow-white at the nozzle to red at the tip, with dark smoke after | Orange, along the stream |
| Electricity | A jagged white-blue line redrawn every 2 frames, with forks | Blue, at each end |
| Acid, frost | Green drops and a wet green ground; white fog and a frost film on the enemy | Faint |
| Explosion | A white core, an orange ball, radial sparks, a ground ring, black smoke for 2 s, scorch for good | 8 × sun at 3 m, 0.25 s |
| Enemy death | The parts fly apart with the last hit's push, bounce, sink after 3 s; goo stays for good | — |
| Scrap | Gold hexagon nuts that hop out and then fly to their owner | Faint gold |
| Crate, pickup | A light pillar in the rarity or power-up colour, seen from across the arena | Its colour |
| The Sweep | Four arcs on the ground joining into a ring of white that runs to the arena's edge | A white pulse |
| Status on an enemy | Burn: flames on it. Shock: arcs. Acid: dripping green. Frost: white film, blue tint. Mark: a red reticle | — |

The battlefield layer (`TECH_SPEC` 5.6) keeps casings, goo, scorch, frost and acid stains, tyre and drag marks for the
whole contract. After a hard wave the floor is a record of it. Budgets a tier are in `TECH_SPEC` 5.9; what is cut
first is always count, never kind.

Reduce-flashing (`GAME_DESIGN` 11): flashes become slower swells of the same colour; nothing loses its telegraph.

## 7. Worlds

Each world is its light (section 3), its four ground materials and puddle rule, twelve to twenty props, its gobo, its
fauna and its weather particles. `concept/world_02_rustwater.png`, `world_03_coldharbor.png` and
`world_04_underglow.png` show three beside the jungle (light and ground studies: the fauna in them are world 1's
shapes in that world's colours, stand-ins for kinds not modelled yet); the other six get their concept picture with
their pack. A world
must be told from every other in a 64-pixel thumbnail, in greyscale: bright and hard (2), blue and soft (3), black with
points (4), black with white cracks (5), lit from below (6), long warm shadows (7), wet neon (8), red and close (9),
white (10).

## 8. Interface

### 8.1 The idea

A work order from a company that does not care about you: **ink panels with a hazard stripe, stencil lettering, paper
for anything about money**. Panels are near-black glass (`#0A0C14` at 70%) with a 3 dp outline in the accent; the
accent is the seat's colour for anything a seat owns and hazard yellow for anything the company says. The pay stub and
the work order are paper (`#F2EDE0`) with ink type, a punch hole and a stamp. Nothing is skeuomorphic beyond that.

### 8.2 Type

- **SQ Stencil**, the game's display face: a stroke font in RAVEFORM's `vector_font.txt` format
  (`design/vector_font.txt`) on a finer grid: 16 wide, 24 tall, points as two base-36 digits, monospaced with an
  advance of 24. Drawn by the engine's stroke renderer with **flat** caps and mitred joins, 3.4 units thick (round
  caps close the bridges). Capitals, digits and punctuation only, 53 glyphs. Its motif: every bowl and every join
  to a stem is cut by a stencil bridge 2 units wide, and outer corners are chamfered by 4. Used for titles,
  numbers, buttons, damage numbers. `captures/font.png` shows it; `concept/screen_*.png` use it.
- **Roboto Black** (LIGHTWELL's signed-distance atlas) for anything longer than three words.
- Sizes: 12 dp smallest, HUD numbers 22 dp, titles 40 dp and up. Every text sits on ink or has a 2 dp ink outline.

### 8.3 Controls

Every control is at least 48 dp, and pressed it changes three things at once: fill (to the accent), outline (to white)
and size (96%). A disabled control is 35% opaque with a hatched fill. Focus for pad and keyboard is a white outline
that pulses. The layout lint (`TECH_SPEC` 10.2) checks size, contrast (at least 4.5 to 1 for text) and overlap at
every frame size.

### 8.4 The quadrant

The mark of the game is **a ring cut in four** by a diagonal cross, one quarter a seat colour. It is the logo (the Q of
SQUADRANT), the app icon, the Sweep ring on the HUD, the lobby's four seats, the loading spinner (quarters lighting
round) and the rating (stars are quarters that fill).

### 8.5 The HUD

As `concept/look_B_animated.png`, with these fixed places (landscape, inside the safe area):

| Place | Holds |
|---|---|
| Top left | The squad's plates, yours first and larger: seat chip, hero name, health over shield, a down or reviving state |
| Top centre | The Sweep ring (four arcs, each draining) round the wave count; under it the objective or boss bar with its name |
| Top right | Scrap and the pay multiplier with its 15 s bar; pause |
| Bottom left | The move stick, drawn where the thumb is |
| Bottom right | The aim stick in the seat's colour; in an arc above it DASH (two pips), GADGET (cooldown ring), SWAP, OVERTIME (fills; pulses when full) |
| Bottom centre | The weapon's name and level; heat or ammunition |
| In the world | Damage numbers (white; crit yellow and larger; a seat's own numbers only), enemy bars for elites and bosses only, the rings under heroes, arrows at the screen edge for team-mates and objectives |

The HUD is never bloomed and never covers the middle 60% of the screen. At 4 players the plates shrink to chips with
bars. Text scale is a setting (90% to 130%).

## 9. Asset packs

Formats: `TECH_SPEC` 9. Everything in a pack is generated by a script in `tools/art` (run by the planner; a coder never
needs Blender). A pack is in the repository before the phase that needs it starts.

| Pack | For | Holds | State |
|---|---|---|---|
| **A1 Look gate** | P1 | Four heroes' body (one mesh, four weapons in hand), Skitter, Spitter, Burster, Maul, their clips; Verdigris ground set, gobo, The Clearing arena, twelve props; the effect atlas (flash, fire, smoke, sparks, goo, scorch, ring, glow, bolt); `design/look.json` | Delivered 2026-11-27: `assets/README.md` lists every file |
| **A2 The fight** | P2 | Hopper, the six P2 weapons' meshes and effects, pickups and crates, the pod, telegraph and ring decals, the HUD atlas, SQ Stencil | Delivered: Hopper, the six weapons, crate, scrap, casing, pod, the health pack, heavy ammunition and the power-up token, telegraph and seat-ring decals, SQ Stencil. The HUD needs no atlas (panels and stroke text) |
| **A3 Interface** | P5 | Icons for every weapon family, gadget, suit, certification, power-up, mutator, mission type; the paper and stamp set; the logo and app icon; hero turntable poses | Delivered 2026-11-27 (`assets/ui/`, eight stances in `hero.sqa`; the app icon installed). Per-hero helmets and packs and the affix marks are not in it yet |
| **A4 to A8** | P7 | Worlds 1 to 5 complete: every arena, prop, enemy, supervisor, boss, weapon model of those worlds' shops | A4 (world 1) delivered 2026-11-27 but for its shop's weapon models: five arenas, eleven props, Mauler Prime, Goremaw, their rows and twelve contracts. A5 (world 2) delivered 2026-11-27 the same way: ground set, gobo, six arenas, 18 props, five kinds, The Repo Man, The Hoarder (boxed and bare). A6 (world 3) delivered 2026-11-27: ground set, six arenas with work lamps, 18 props, five kinds, Nanny Frost, Permafrost. A7 (world 4) delivered 2026-11-27: ground set, six arenas lit by fungus and lamps alone, 15 props, five kinds, Old Shambles, The Mother Cap and her root node. In the engine the unlit rock, stalagmites and bodies are black shapes against the ground until heroes carry a light (`FABLE_TODO.md`). A8 (world 5) delivered 2026-11-27: ground set, six arenas lit by floodlights, 21 props, five kinds, The Harbourmaster, Undertow (head and tentacle). Nothing of the rig's is yellow (white paint, cold white lamps, red beacons, blue-grey crates): yellow is the Tidefolk's. A9 (world 6) delivered 2026-11-27: ground set, six arenas lit from the molten metal, 17 props, five kinds, the Shift Boss, The Foreman. Its ambient is now `#262830` at 0.7 (it was `#2A1810` at 0.55) and each arena has four cool white high bay lamps: lit by orange alone the engine's picture was one red and the orange hero was lost in it |
| **A9 to A13** | P8 | Worlds 6 to 10, the final boss | Rolling |

When an asset is wrong on a device (a part too thin, a colour that vanishes on a world's ground), the coder reports the
picture and the device; the planner changes the generator and re-issues the file. Assets are never edited by hand.
