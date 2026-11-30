# SQUADRANT — Audio direction

The owner's brief: "excellent satisfying audio". The planner cannot hear: every sound here is designed by numbers,
rendered by a script (`tools/audio`), measured (`tools/wav_metrics.py`), and then judged by the owner's ears at the
gates. The engine's side is `TECH_SPEC` 7.

## 1. Identity

**Heavy tools in a big room, over a band that plays harder as the fight does.** Three things make it SQUADRANT's:

1. **Weight.** Every gun has a low body you feel and a tail that says how big the place is. The player's own gun is
   close and dry; team-mates' guns are the same sounds further away.
2. **The quadrant chord.** Each lit quadrant holds one note of a four-note chord in the music's key (up, right, down,
   left = root, fourth, fifth, the octave's second: a stacked, open sound). One lit, one note; three lit, a chord that
   wants its last note; the **Sweep** lands the whole chord with the band on it. The player hears the state of the
   Sweep without looking.
3. **Brass and scrap.** Casings ring on the ground under every primary (the surface changes the ring: earth, steel,
   ice, water). Scrap is a rising run of metal ticks, one step higher for each step of the pay multiplier.

## 2. The mix

| Bus | Holds | Level in a fight | Ducked by |
|---|---|---|---|
| Own gun | The local seat's weapons | The loudest steady thing: −18 LUFS short-term | Big |
| Squad guns | Other seats' weapons, −6 dB and low-passed by distance (12 kHz at 5 m to 3 kHz at 25 m) | −26 | Big, own gun (2 dB) |
| Impacts | Hits, squelches, casings, scrap | −24 | Big |
| Fauna | Voices, steps of the large, telegraph cues | −22; a telegraph cue is never ducked | — |
| Big | Explosions, the Sweep, boss moves, the pod | Peaks to −8 | — |
| Music | The band | −24 under a fight, −16 in a breather and on screens | Big (6 dB, 250 ms release), own gun (2 dB) |
| Interface | Buttons, the pay stub, stamps | −20 | — |

Master: about −14 LUFS integrated over a contract, true peak at most −1 dBFS, a limiter last. 32 voices (24 on the Low
tier); when they run out the quietest impact goes first, a telegraph cue and the own gun never. Sounds are mono and
placed by the screen position of their source: pan across the width, 1.5 dB quieter for each 4 m beyond 8 m.

A telegraph cue (`GAME_DESIGN` 6) is a sound as well as a shape, the same three for the whole game: a rising whine
for a charge line, a ticking that speeds up for a ground shape, a two-note alarm for a tracking ring.

## 3. Guns

Every weapon sound is built from up to four layers, each with three to five variations chosen in rotation, pitch ±3%,
level ±1 dB:

| Layer | Is | Length | Carries |
|---|---|---|---|
| Crack | Filtered noise burst, 2 to 8 kHz | 10 to 40 ms | The rate; what the ear counts |
| Body | A pitched thump falling an octave, 50 to 140 Hz | 60 to 180 ms | The weight; scaled by the weapon's damage a shot |
| Mech | Clicks and a metallic ring, 1 to 4 kHz | 20 to 80 ms | The machine; unique a family |
| Tail | The room: noise through the world's reverb colour | 150 to 900 ms | The place; one a world, not a weapon |

| Family | Body | Crack | Mech | Feel |
|---|---|---|---|---|
| Autos | 90 Hz, short | Hard, bright | Bolt click | A drum roll; the Accountant is a loop with a spin-up whine and a wind-down |
| Scatters | 60 Hz, long | Wide, a little late (a "ka-chunk") | Pump | The biggest single body among primaries |
| Launchers | 50 Hz thoomp, then the explosion's own sound at the far end | Soft | Tube ring | Two events: a cough here, the world ending there |
| Burners | A roar (band-limited noise that opens with the trigger), a hiss tail | — | Igniter tick, valve | Continuous; never a click when it starts or stops |
| Arcs | A 100 Hz hum under | Crackle: random impulses through a comb filter | Capacitor whine rising between shots | Buzzing and bright; chains add a tick each jump |
| Longs | 70 Hz, very short | The hardest crack in the game, with a pitched ring after | Bolt | Silence, then one enormous note |
| Tools | Motor loops: saw, hammer, sander | Contact: a grind that changes when it bites flesh or shell | — | Dirty, mid-heavy |
| Oddjobs | One idea each (a slide whistle down for the Downsizer, a wet pop for Bubble Wrap, a cash register for Golden Handshake) | | | The jokes |
| Sidearms | 110 Hz, tiny | Snappy | Slide | Honest and small |

Level and mods are heard: a levelled weapon's body is 1 dB louder and 2% lower a level; an elemental mod adds its own
layer (a sizzle, a zap, a hiss, a crystal tick).

## 4. Everything else

| Group | Sounds | Rule |
|---|---|---|
| Hits | Flesh (wet), shell (a knock), metal (a ping), shield (a glassy thud), armour (a dull clank that says "no") | The clank is how a player learns front armour |
| Deaths | A squelch pitched by size (small high, large low), with the parts' landings after | Never the same twice running; forty small ones in a second must sound like a crowd, not a machine gun: at most six a frame, the rest folded into one "crowd squelch" |
| Fauna voices | Three a kind: idle, wind-up, attack. Each world's fauna shares a timbre (the Skitterkind chitter, the Scrapshells rattle, the Rimefolk creak like ice, the Mycelids breathe, the Tidefolk gurgle, the Cinderkin hiss, the Facets ring, the Overgrowth rustle and its bots speak in a buzzer, the hive hums, Security talks in office tones) | A wind-up is always heard before the hit |
| Explosions | Crack, a 40 Hz body, debris rain, the room | Three sizes |
| Hero | Steps a surface (quiet), dash (a whoosh and a servo), hurt, shield break and return, down, revive | Shield return is a rising hum the player waits for |
| Pickups | Scrap ticks (section 1), a crate's lid, a power-up's own two-note sting (thirty-two stings, grouped by the three families), heavy ammunition (a belt) | |
| Overtime | The meter full: a factory whistle. Each hero's move has its own | The whistle is the only whistle in the game |
| The pod | A falling shriek, the slam (the biggest Big), a hatch | The first sound of every contract |
| Interface | A switch for a press, a heavier switch for confirm, paper for the work order, a typewriter for the pay stub's lines, a rubber stamp for stars, a cash drawer for the total | The deductions get a sad kazoo-like dip. One. |

## 5. Music

The band is RAVEFORM's sequencer and synth voices (as LIGHTWELL already carries them): drums, bass, two chord
instruments, a lead. A song is data (`design/songs/`), in **four intensity layers** the director drives:

| Layer | Plays | When |
|---|---|---|
| Idle | Bass pulse and a pad | Screens, the first seconds, breathers |
| Work | Adds drums and a chord stab | A Trickle or Build beat |
| Rush | Adds the riff and doubles the hats | A Peak, a Siege, the multiplier at ×4 or more |
| Boss | Another section in the same key, half-time drums, the lead on top | Supervisors and bosses |

Changes happen on a bar line. Down: the band drops to drums and bass alone and the master is low-passed for that
player. A Sweep: every instrument hits the quadrant chord on the next sixteenth, whatever it was doing.

| World | Tempo, key | Sound | In a word |
|---|---|---|---|
| 1 Verdigris Basin | 120, E minor | Slap bass, wood percussion, a wah guitar-like lead | Swagger |
| 2 Rustwater Flats | 104, A minor | Twang lead, anvil and scrap percussion, a harmonica-like reed | Dusty |
| 3 Coldharbor | 96, D minor | Bell pad, slow heavy kick, glassy arpeggio | Cold |
| 4 The Underglow | 110, F minor | Sub bass, clicks, a breathing pad, almost no drums until Rush | Dread |
| 5 Tidebreak Rig | 132, G minor | Driving toms, a surf-like tremolo lead, storm noise as a pad | Urgent |
| 6 Slagworks | 140, C minor | Industrial: hammer kick, distorted bass, a siren lead | Relentless |
| 7 Glasswind Canyon | 116, B minor | Bright mallets, a delayed lead, hand drums | Wide |
| 8 Greenfall City | 124, C♯ minor | Synth bass, neon chords, a broken-radio sample-like texture | Night |
| 9 The Brood Deep | 100, E♭ minor | Heartbeat kick, throat-like drone, rattles | Alive |
| 10 Brightacre Tower | 128, F♯ minor | Hold music that turns into the battle theme: muted piano-like stabs, then everything | Smug, then furious |

Title and screens: the Squadrant theme, the quadrant chord as a four-note riff over the Idle layer.

## 6. Numbers a sound must meet

| Check | Number |
|---|---|
| Any one-shot | Peak at most −3 dBFS; starts within 2 ms of its file's start; ends at silence (below −60 dB) |
| A primary's shot | Crest factor at least 12 dB; the body layer's energy below 200 Hz at least 25% of the whole |
| Loops (burners, tools, the Accountant) | Seamless: the join is under −50 dB of discontinuity |
| Variations | At least three for anything heard more than twice a second |
| A scripted 60 s fight, rendered offline (`TECH_SPEC` 7.5) | Integrated −16 to −12 LUFS, true peak ≤ −1 dBFS, the limiter working less than 5% of the time, no clipped sample |
| Telegraph cues | Audible at least 6 dB over the mix in that render at each of their uses |

## 7. Sound packs

Format: 16-bit mono WAV at 32 kHz in `assets/audio/`, named by event (`gun_timecard_crack_2.wav`); `design/audio.json`
lists each event's layers, variations, bus, level, pitch range, priority and minimum gap. The generators are
`tools/audio/*.py` (numpy, scipy): the planner runs them, a coder never needs to.

| Pack | For | Holds | State |
|---|---|---|---|
| **S1 First sounds** | P2 | The six P2 weapons, five hit and death groups, the Skitterkind's voices, explosion (three sizes), hero set, scrap, crate, the pod, the Sweep and the quadrant notes, the three telegraph cues, interface switches | Delivered 2026-11-27: 146 files, 69 events (`assets/README.md`). Built to the numbers of section 6; unheard |
| **S2 The list** | P6 | Every weapon, gadget, power-up sting, Overtime, the interface set, the pay stub | Before P6 |
| **S3 Songs** | P6 | The theme and the ten worlds' songs in four layers | Delivered 2026-11-28 (Opus as planner): `design/songs.json`, the band in `src/audio/band.*`; levels by render. Unheard |
| **S4 to S13** | P7, P8 | A world's fauna voices, hazards, boss and room tail | Delivered 2026-11-28 (Opus as planner): six voices a world for worlds 2 to 10, the hazards' own sounds (`tools/audio/make_sfx.py`); the room tails are `look.json`'s. Unheard |
| **S14 Feedback** | After P9 | The sounds the feedback pass found missing (the owner, 2026-11-30: "Need sounds yes"): a swap, the gadget and a dash charge back, the heavy run dry, a burner's vent, a throw and the grenade at rest, ink, a bubble bursting, a health pack's own, a drop, a mark in and down, a gate passed and open, a lamp lit, a wave clear, the pod coming, a boss, an elite, a weak point open, the multiplier losing a step, a hero bled out or into the pod, low health's heartbeat, a shot into a wall | Delivered 2026-11-30 (Opus as planner): 26 events, 35 files (`tools/audio/make_sfx.py`, its last pack). Good news in E minor with the quadrant chord, warnings a tritone or a fourth apart, machines mech and noise. Unheard |
