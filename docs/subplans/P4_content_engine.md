# P4 — The content engine

**Goal:** the whole vocabulary of `CONTENT` 2 exists in code, so that from here on content is rows. The pack tool
checks it and the bake proves it.

**Read first:** `CONTENT` 2, then all of it once; `TECH_SPEC` 3.3, 3.4, 9, 10.3; `design/README.md`.

## Tasks

1. **Fire patterns:** all fifteen. **Projectile kinds:** all twenty-four. **Statuses:** all ten, with what removes or
   reacts with each (fire melts Frost, Shock strips Shielded, Acid removes Armoured, fire lights puff caps and oil).
2. **Mods and traits** as modifier rows applied when a `WeaponState` is built; the 24 mods and 16 traits.
3. **Enemy verbs:** every movement, attack and defence verb of `CONTENT` 2; the 12 affixes; supervisors (a kind, two
   affixes, a retinue row); the boss framework (phases at 70% and 35%, weak points, an arena rule hook). Bosses
   themselves arrive with their worlds.
4. **Hazards:** the 27 hazard kinds as arena-file objects with their telegraphs.
5. **Mission rules:** the ten types and PAYDAY, each a small rule object over the same director.
6. **Mutators:** the sixteen, each a row of tuning overrides plus at most one hook.
7. **Gadgets (12), suits (10), certifications (24), power-ups (32)** as rows over hooks the above already made.
8. **The pack tool** complete (`TECH_SPEC` 9.1, 9.2): every table, the vocabulary check, references, ranges, the
   content hash; a clear line for each failure naming the file, row and field.
9. **The bake** (`TECH_SPEC` 10.3) and a generated test contract of each mission type on The Clearing.
10. Net: every new event and state goes through the P3 session (most are the existing reliable event with a new id).
    The soak runs a contract that uses all of them.

The planner supplies the tables for worlds 1 and 2 in full and one row of every other kind during this phase. A verb
with no row yet is tested against a dummy row in the unit tests.

## Exit checks

- [ ] `tools\content.py --check` passes on the planner's tables; a deliberately broken copy of each table fails with
      the right message (a test).
- [ ] A unit test a verb: 15 fire patterns, 24 projectile kinds, 10 statuses, every enemy verb, 12 affixes, 27
      hazards, 16 mutators.
- [ ] The careful bot finishes the generated contract of each of the ten mission types and PAYDAY.
- [ ] Adding a weapon is proven to be data: the planner adds one row during the phase and it works with no code
      change. The same for an enemy kind.
- [ ] `--sim stress` and `bench_horde` hold their P2 numbers; the net soak holds its P3 numbers with the new events.
- [ ] `PROGRESS.md`: any row of `CONTENT.md` that could not be expressed, with the verb it needs.

## Owner checkpoint

None. A two-line note of what now exists, and a build to try if they want.
