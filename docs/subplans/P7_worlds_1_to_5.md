# P7 — Worlds 1 to 5

**Goal:** sixty contracts: Verdigris Basin, Rustwater Flats, Coldharbor, The Underglow, Tidebreak Rig, each with its
six arenas, five enemy kinds, supervisor, boss, hazards, weather and song, baked and inside the contract.

**Read first:** `CONTENT` 1, 3.1 to 3.5, 3.11, 9; `ART_DIRECTION` 3, 7; `GAME_DESIGN` 6, 7, 9; `TECH_SPEC` 9.4, 10.3;
each world's packs (A4 to A8, S4 to S8) as they arrive, with their `README` notes.

## How a world goes in (the same five steps, five times)

1. **Load its pack:** the ground set, gobo, arenas, props, fauna meshes and clips, effects, sounds, its rows of every
   table. `tools\content.py --check` must pass before anything else.
2. **Its special code**, if any: a world may need a hook the vocabulary does not have (the dust wall of world 2, thin
   ice of 3, darkness of 4, waves and edges of 5). These are the hazards of P4; anything new is reported first, built
   once, and added to `CONTENT` 2 by the planner.
3. **Its boss:** the boss's row, its arena rule and its weak-point logic on P4's framework.
4. **Bake:** every contract of the world on Standard with the careful and novice bots over 10 seeds; Hazard and
   Hellpay with the careful bot. Report the table; the planner retunes; repeat until every contract is inside
   `GAME_DESIGN` 9's windows.
5. **Measure:** the world's worst moment (its densest beat, its boss's busiest phase) as a `bench_play` moment on the
   Moto, the tablet and the browser; the pictures `world_N` and its boss for review.

Worlds go in order. World N+1 starts when world N's bake table is inside its windows, not when its tuning is perfect.

## Exit checks (each world, then all five)

- [ ] 12 contracts × 3 ranks baked; the careful bot's Standard results inside 0.8 to 1.3 of par with no bleed-out; the
      novice finishes world 1 and fails by world 5 without upgrades.
- [ ] The world's worst moment holds `PLAN` 5 on the Moto at its probed tier; the tablet too.
- [ ] Memory under 350 MB on the Moto with the world loaded after another (the previous one freed).
- [ ] The browser: the world's pack loads in slices with no frame over 50 ms; the check passes at phone size.
- [ ] The net soak passes on one contract of each world with four seats (new enemy state travels).
- [ ] The flash audit passes on the world's brightest moments (lightning in world 5; puff-cap chains in world 4).
- [ ] No two contracts of a world share arena **and** mission type; the board shows all twelve.
- [ ] `captures\p7\wN\` holds the world's pictures; `PROGRESS.md` its bake table and what the planner was asked for.

## Owner checkpoint: play pass

After world 2 and again after world 5 the owner gets a build and a short list: which contract felt unfair, which
enemy was not understood, which world looks weakest. Work does not stop for it.
