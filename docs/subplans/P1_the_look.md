# P1 — The look (owner gate)

**Goal:** the renderer, proven two ways: the picture `concept` matches the owner's chosen target, and the scripted
`bench_horde` holds the contract on the floor phone. No rules: actors are placed and moved by scripts.

**Read first:** `ART_DIRECTION` all; `TECH_SPEC` 5, 6, 9.3, 10.1, 12; `assets/README.md` (pack A1);
`concept/look_B_clean.png` and `concept/look_scene.py` (where everything in the target stands: the hero and horde
positions near its end are the script for the picture).

## Tasks

1. **Meshes** (`TECH_SPEC` 5.3): the `.sqm` and `.sqa` loaders, the bone texture, the instanced mesh pass with vertex
   colour, occlusion, the material table and its flags (seat tint, seat glow, faction glow), two LODs, weapons at the
   `grip` point. Clip sampling and the two-clip blend; the upper-body turn.
2. **Ground** (5.4): the texture array, splat map, wetness, props from the arena file.
3. **Light** (5.5): sun, shadow map with the fitted box, gobo, ambient, rim; effect lights binned into tiles.
4. **Particles and effects** (5.7, `ART_DIRECTION` 6): the pools, the atlas, flash, tracer, fire stream, smoke,
   sparks, bolt, explosion, glow sprites, pillars, sun shafts, weather (spores).
5. **The battlefield layer** (5.6): stamps for goo, scorch and casings; casings as flying meshes that settle.
6. **Death** (5.3): the flying-parts treatment of a dying instance.
7. **Post** (5.8): the grade from `design/look.json`, warp, shake.
8. **Tiers** (5.9) and the first-launch probe.
9. **Pictures:** `concept` (the target's moment), `fx_*` strips (a flash, a flame, an explosion, a Skitter's death, a
   Sweep ring: 8 frames each), `world_1` at rest.
10. **`bench_horde`, scripted:** four heroes turning and firing on timers, 150 enemies walking in from the edges on
    rails and dying on a timer at the same rate they arrive, an explosion a second, a Sweep ring every 8 s.

A feature the target shows that costs too much is cut by the tier table, never silently: record it.

## Exit checks

- [ ] `concept` on Windows at 2400×1080, High: `tools\look_stats.py --compare docs\concept\look_B_clean.png` inside
      `ART_DIRECTION` 3's numbers (dark share ±0.05, mean luminance ±0.04); `tools\picture_compare.py` side by side
      saved to `captures\p1\`.
- [ ] The same picture captured **on the Moto** at its probed tier and on the tablet; both in `captures\p1\`.
- [ ] The four seat rings and tracers are told apart in a greyscale copy (`tools\greyscale.py`) of the picture.
- [ ] `bench_horde` on the Moto after the 3-minute soak: late share ≤ 5%, worst frame ≤ 50 ms, GPU ≤ 11 ms P95,
      main thread ≤ 6 ms P95, 0 allocations a frame. The same on the tablet. Per-pass times recorded.
- [ ] `tools\web_check.mjs play` with `?scenario=bench_horde`: at least 55 frames a second at the phone size.
- [ ] A lost context (20 background and foreground cycles on the Moto) rebuilds everything.
- [ ] Every shader passes glslangValidator; the flash audit passes on the explosion and Sweep strips.
- [ ] `PROGRESS.md`: the numbers, each cut taken, each placeholder, "Waiting on the planner".

## Owner checkpoint: the look

The owner holds the Moto with `bench_horde` running, then looks at `concept` beside the target. The question is only:
is this the game's look. Asset complaints go to the planner; frame-rate and pass complaints stay here. **P2 does not
start until the owner has said yes.**
