# P6 — Audio

**Goal:** the whole sound of the game wired and mixed by the numbers: every event of the list, music in four layers
that follows the fight, the quadrant chord, the rooms.

**Read first:** `AUDIO_DIRECTION` all; `TECH_SPEC` 7; packs S2 and S3; LW-TS 7.

## Tasks

1. Every event of `design/audio.json` posted from the view at the right moment with the right position and owner:
   weapons (layers, level and mod layers, loops with start and release), hits by surface, deaths with the crowd fold,
   fauna voices, explosions, the hero set, pickups, power-up stings, Overtime, the pod, the interface, the pay stub.
2. The mix (`AUDIO_DIRECTION` 2): bus levels, the duck, the distance filter on squad guns, the voice limit and its
   priorities, the limiter.
3. Music (`AUDIO_DIRECTION` 5): songs in four layers, changes on bar lines driven by the director's beat shape, the
   multiplier and bosses; the down filter; the Sweep stab; the theme on the screens.
4. The room: a reverb send colour a world from `design/worlds.json`.
5. Casings by surface, scrap ticks by multiplier step.
6. The offline renders and `wav_metrics.py` with LUFS; a script that renders every event once and checks
   `AUDIO_DIRECTION` 6's per-sound rows.
7. The browser: samples decoded in slices at load; no gap on a long frame beyond LIGHTWELL's.
8. Sound settings: music, effects, and "squad guns" levels.

## Exit checks

- [ ] Every event in `design/audio.json` is posted somewhere (a test lists the unposted) and every sample in
      `assets/audio` is used by an event.
- [ ] `--render-audio fight` on three worlds: integrated −16 to −12 LUFS, true peak ≤ −1 dBFS, the limiter working
      under 5% of the time, no clipped sample; telegraph cues ≥ 6 dB over the mix at each use.
- [ ] A 10-minute soak on the Moto: no late audio callback, the callback ≤ 25% of its period P99, 0 allocations.
- [ ] 150 deaths in a second does not exceed the voice limit or clip (the crowd fold; a test).
- [ ] `bench_horde` holds `PLAN` 5 with sound on.
- [ ] The files the owner should listen to are rendered to `captures\p6\listen\` (one a weapon family, one a world's
      song stepping through its four layers, one fight) with a list of what to listen for.

## Owner checkpoint: ears

The owner listens on a phone and on headphones. Questions: does the main gun have weight; can they hear the Sweep
coming; is anything annoying after five minutes; is the music too loud or too quiet. Changes to sounds go to the
planner's generators; changes to levels are `design/audio.json`.
