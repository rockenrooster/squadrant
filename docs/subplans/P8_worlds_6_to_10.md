# P8 — Worlds 6 to 10, Overtime, the Daily Contract

**Goal:** the other sixty contracts (Slagworks, Glasswind Canyon, Greenfall City, The Brood Deep, Brightacre Tower),
the final boss, and the two endless modes. The campaign can be played from 1.1 to 10.12.

**Read first:** P7's subplan (the same five steps a world); `CONTENT` 1, 3.6 to 3.11, 8, 9; `GAME_DESIGN` 9; packs A9
to A13 and S9 to S13.

## Tasks

1. Worlds 6 to 10 by P7's five steps. Their special hooks: lava, conveyors and crushers (6); reflecting crystals and
   gusts that bend shots (7); exploding cars, falling signs, flood that carries Shock (8); rhythm doors and dropped
   eggs (9); laser grids, turnable turrets, the Atrium's low gravity, shattering glass (10).
2. **The Board** (`CONTENT` 3.11): four pods, each open only while its quadrant is lit, so that only a Sweep can kill
   them; then the Chairman's craft, which uses the tower's hazards. In co-op the pods' health scales; alone the
   quadrants stay lit 8 s in this fight.
3. **OVERTIME** (`GAME_DESIGN` 9): endless beats on any cleared world, the budget up 6% a beat, best wave saved.
4. **DAILY CONTRACT:** a contract generated from the date's seed (world, arena, mission type, two mutators, beats
   from templates), the same on every device, best pay saved. The generator is checked by the bake on 30 dates.
5. The whole curve: the careful bot plays 1.1 to 10.12 in order, spending what it earns by a fixed rule (level the two
   guns in hand first). The table of where it stalls is the planner's tuning list.
6. The credits line and the ending: one screen, the last pay stub (the planner's copy).

## Exit checks

- [ ] 120 contracts × 3 ranks baked and inside their windows; Hellpay world 10 is finished by four careful bots on at
      most 3 seeds of 10 and never by one.
- [ ] The bot campaign run reaches 10.12 on Standard with no contract needing more than three attempts.
- [ ] The Board cannot be damaged except through lit quadrants (a test), and is finished by the careful bot alone and
      by four.
- [ ] OVERTIME runs 60 beats in the soak without a leak or a cap breach; the Daily generator's 30 dates all bake.
- [ ] Each world's worst moment holds `PLAN` 5 on the Moto; APK under 60 MB; a browser world pack under 6 MB.
- [ ] The net soak passes on each world's boss with four seats.
- [ ] `PROGRESS.md`: the campaign table, sizes, memory a world.

## Owner checkpoint: play pass

A build with everything open (a debug flag) and the campaign table. The owner plays what they like; their list feeds
P9's polish.
