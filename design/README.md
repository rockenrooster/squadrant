# SQUADRANT — design tables (the planner's)

The game's content as data (`docs/TECH_SPEC.md` 9.1). `tools/content.py` (the coder's, P0) reads these, checks them and
writes the pack. A coder reads these files and never changes a value: a number that cannot work is reported with a
measurement and overridden for the run with `--set`.

Every file starts with `_schema` (what its fields mean) and, where it is not complete yet, `_status` (what is in it
and when the rest comes). Units: metres, seconds, degrees, health points; colours are sRGB hex; damage and health are
for contract index 1, a level 1 Issue weapon, one player.

| File | Holds | State |
|---|---|---|
| `look.json` | Camera, seat and rarity colours, the sun, effect lights, bloom and tone map, feel, and a row for each of the ten worlds (sun, ambient, fog, exposure, grade, fauna colours, reverb) | Complete; world 1's row is the target picture's numbers |
| `tuning.json` | Every loose number of `GAME_DESIGN`: the hero, the Sweep, Overtime, the director, co-op, economy, difficulty, statuses | Complete |
| `vector_font.txt` | SQ Stencil: 53 glyphs in RAVEFORM's stroke format on a 16 × 24 grid with base-36 points | Complete (capitals, digits, punctuation) |
| `heroes.json` | The eight heroes | Complete |
| `affixes.json` | The twelve elite affixes | Complete |
| `weapons.json` | Six of 64 | P2's set; the rest from P4 |
| `enemies.json` | Twenty-one: worlds 1 to 3, each its five kinds, its supervisor and its boss | The rest with their worlds |
| `bosses.json` | Worlds 1 to 3: each supervisor's rule, each boss's three phases, arena rule and weak place | The rest with their worlds |
| `powerups.json`, `gadgets.json`, `suits.json` | Three of 32, one of 12, one of 10 | P2's set; the rest in P4 |
| `contracts.json` | Worlds 1 to 3: 36 contracts | The planner's bake is in `docs/FABLE_TODO.md`; worlds 4 to 10 with their packs |
| `audio.json` | 146 events: pack S1, and packs S4 to S13 (the worlds' fauna voices, the hazards) | Written by `tools/audio/make_sfx.py`: do not edit by hand |
| `songs.json` | The theme and ten songs (pack S3) | Made into `src/audio/songs.inc` by `tools/audio/make_songs.py`; its `level` rows by `tools/audio/music_levels.py` |

Not written yet: `traits.json`, `mods.json`, `certs.json`, `mutators.json`, `worlds.json` (arenas and
hazards a world; `look.json` already has each world's light). `docs/CONTENT.md` is the source for all of them.

Verbs a row may use are `docs/CONTENT.md` 2's vocabulary and nothing else. In these first tables: fire patterns
`auto`, `fan`, `spray`, `beam`, `spin-up`, `single`; projectiles `bullet`, `pellet`, `flame`, `arc`, `rocket`; enemy
verbs `chase`, `keep-range`, `leap`, `bite`, `lob`, `burst`, `slam`, `charge`, `front-armour`; statuses `burn`, `shock`.
