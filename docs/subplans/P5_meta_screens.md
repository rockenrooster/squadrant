# P5 — Meta and screens

**Goal:** everything around the fight: save, money, rank, the locker, the crew, the contract board, the briefing, the
pay stub, requisitions, settings. Every screen passes the lint and the flow test.

**Read first:** `GAME_DESIGN` 1, 4, 5, 9, 10, 12; `CONTENT` 5, 6, 10, 11; `ART_DIRECTION` 8; `TECH_SPEC` 11, 10.2;
pack A3; `concept/screen_*.png`.

## Tasks

1. **Save** (`TECH_SPEC` 11): the versioned file, the checksum, the browser's key, a migration hook.
2. **Economy and rank** (`GAME_DESIGN` 9, `CONTENT` 10): scrap, parts, pay, costs, the unlock table, stars.
3. **Title**: the logo, PLAY, CO-OP, CREW, LOCKER, settings, the update pill (LIGHTWELL's, in the new skin).
4. **Contract board**: world tabs, twelve work orders a world with stars and rank chips, locked states; grown from
   GLOWTIDE's level selector.
5. **Briefing**: the work order (mission type, fauna, mutators, pay, par, the clause), the squad's kits, GO.
6. **Locker**: weapons by family with level-up and mods, gadgets, suits, certifications; a compare line between the
   held and the selected; nothing needs more than three taps.
7. **Crew**: the eight heroes on a turntable with trade, passive and Overtime; locked ones show their rank.
8. **Pay stub**: lines typed out one by one, deductions, stars stamped, the rank bar; **requisition**: three crates.
9. **Settings**: controls, look, sound, text size, reduce flashing, left-handed; the co-op screens re-skinned.
10. **The skin** (`ART_DIRECTION` 8): panels, hazard stripe, paper, SQ Stencil, the quadrant mark, pressed states.
11. The flow test walks every screen and every way back; the layout lint runs on every screen at every size.
12. Pictures `screen_*` for each screen and state.

Copy comes from `CONTENT` 11 and the tables: the coder writes no words. A missing line is `PLACEHOLDER:` and reported.

## Exit checks

- [ ] `--flow-test` passes (exit 0) on Windows, the Moto and the browser.
- [ ] `--lint` passes on every `screen_*` picture at each frame size of `TECH_SPEC` 10.2 and at text scales 90% and
      130%.
- [ ] The save survives a kill mid-write (a test that truncates it) and 20 background cycles.
- [ ] A fresh save plays: board → briefing → 1.1 → pay stub → requisition → locker (level a gun) → 1.2.
- [ ] Every control ≥ 48 dp with the three-part pressed state; contrast ≥ 4.5 to 1 (the lint measures both).
- [ ] Cold start to an interactive title ≤ 3 s on the Moto.
- [ ] `captures\p5\` holds every screen picture beside its concept.

## Owner checkpoint: interface

The owner walks the screens on a phone. Questions: can they find a gun and level it without help; is anything too
small; does it look like one game with the fight.
