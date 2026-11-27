# P2 — The fight (owner gate)

**Goal:** one contract that is fun alone: Verdigris Basin 1 (SWEEP, The Clearing), played start to finish by a person
and by the bot, with the Sweep, six weapons, five enemies, feel and first sounds.

**Read first:** `GAME_DESIGN` 1 to 7, 11; `CONTENT` 2, 3.1, 4 (the six weapons below); `TECH_SPEC` 3, 4, 6, 7;
`AUDIO_DIRECTION` 1 to 4, 6; `design/README.md`; packs A2 and S1.

## Tasks

1. **Simulation core** (`TECH_SPEC` 3): `fixed.h`, pools, the tick, collision grid, arena blockers, flow fields.
2. **The hero:** run, dash with charges, health and shield, aim, the two weapon slots and SWAP, heat and ammunition,
   the gadget (Frag Grenade), Overtime (Brick, Volt, Ember, Boomer's four moves).
3. **Weapons, as data:** the fire patterns and projectile kinds these six need, built so the rest of `CONTENT` 2's
   vocabulary slots in at P4: Timecard (auto, bullet), Paper Shredder (fan, pellet), Leaf Blower (spray, flame, Burn),
   Jumper Cables (arc, chain), The Accountant (spin-up, bullet; heavy), Final Notice (rocket; heavy). The one
   `damage()`; Burn and Shock; aim help.
4. **Enemies, as data:** the verbs for Skitter, Spitter, Burster, Hopper, Maul; elites with Armoured, Volatile, Swift;
   the telegraph language.
5. **The director** (`GAME_DESIGN` 6): beats, shapes, its five rules, spawners with arrivals (burrow mounds).
6. **The Sweep** (`GAME_DESIGN` 3): quadrants, the window, the payoff, the multiplier, the meter. One file.
7. **The contract:** the drop, waves from `design/contracts.json` (the planner's row for 1.1), crates, pickups (scrap,
   health, heavy ammunition, three power-ups: Double Time, Bubble, Nuke), extraction, a results line (the pay stub
   comes in P5). The two insurance claims.
8. **Input** (`TECH_SPEC` 4): floating sticks, the four buttons, pad, keyboard and mouse.
9. **View and feel** (`GAME_DESIGN` 11): every row of its table; damage numbers; the HUD of `ART_DIRECTION` 8.5 with
   pack A2's atlas and SQ Stencil; haptics.
10. **First sounds** (`TECH_SPEC` 7.2 to 7.4): sample voices, the seven buses and the duck, `design/audio.json`'s
    events for pack S1, the quadrant chord on the placeholder song.
11. **Bots** (`careful`, `novice`, `reckless`), the headless sims (`determinism`, `soak`, `stress`), `sim_hash`.
12. `bench_horde` and `bench_play` become the real game held at its peak.

## Exit checks

- [ ] The careful bot finishes contract 1.1 on 10 seeds of 10; the novice on at least 7.
- [ ] `--sim determinism` passes; `sim_hash` after 3600 ticks is the same on Windows, the Moto and the browser.
- [ ] `--sim soak --minutes 10`: no allocation after start, no invalid handle, the alive cap never exceeded.
- [ ] `--sim stress` (192 enemies, four reckless bots): the simulation's tick ≤ 2.0 ms P95 on the Moto.
- [ ] `bench_horde` (now the real fight) holds `PLAN` 5 on the Moto and the tablet; the browser check passes.
- [ ] Unit tests: every fire pattern and projectile kind built, every enemy verb built, the Sweep's rule table.
- [ ] `--render-audio fight`: `AUDIO_DIRECTION` 6's last two rows.
- [ ] A person can finish the contract with touch alone and with a pad; the flow from title to result and back works.
- [ ] `PROGRESS.md`: numbers, placeholders, every tuning value changed with `--set` and why.

## Owner checkpoint: the fun

The owner plays 1.1 on a phone, three times, with different guns. Questions for them: do the sticks feel right; is a
kill satisfying; did they notice the Sweep and want it; is it too easy or too hard; what did the sound lack. Tuning
goes to the planner's tables. **P3 does not start until the owner has said the fight is fun.**
