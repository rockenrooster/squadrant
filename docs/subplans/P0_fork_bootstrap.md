# P0 — Fork and bootstrap

**Goal:** SQUADRANT builds and runs as an empty arena on Windows, Android and in the browser, with the net layers
compiled in and every sibling tool working under its new name. No game yet.

**Read first:** `PLAN` 0 to 4, `TECH_SPEC` 1, 2, 12; LIGHTWELL's `CLAUDE.md` and `docs\PLAN.md` 3; RAVEFORM's
`CLAUDE.md` (the user rules and the device list).

## Tasks

1. Back up nothing (the folder holds only docs, `design/`, `assets/`, `tools/art`, `tools/audio`). `git init` with
   `C:\Program Files\Git\cmd\git.exe`; first commit: what is there.
2. Copy LIGHTWELL's shell by `TECH_SPEC` 1.2 and apply the rename map (1.1). Delete LIGHTWELL's game: `src/sim`,
   `view`, `game`, `tracks`, its pictures, its shaders for cells, hall, shaft, debris, envgen. Keep `band` and its
   songs' loader with one placeholder song. Landscape: the manifest, the browser shell, `--res` defaults (2400×1080).
3. `scripts\fetch-deps.ps1`: SDL as LIGHTWELL's; add ENet cloned from `..\Raveform\third_party\enet` at its commit.
4. Copy RAVEFORM's net layers that know no game (`TECH_SPEC` 1.3: `wire`, `enet_remap`, `link`, `peer`, `sync`,
   `lobby`, `bots`) into `src/net`, renamed, with the new ports. They compile and their own tests pass (the wire's
   loopback and simulator tests from RAVEFORM's suite). No session yet.
5. Copy the updater's Java and the activity's update, local-network and multicast code from RAVEFORM over
   LIGHTWELL's copies where RAVEFORM's is newer (`cleanup` at start). The update pill's native side stays
   LIGHTWELL's. The release workflow is copied and renamed but not used: there is no remote.
6. `tools\content.py`, first version: reads `design/look.json` and `design/tuning.json`, checks every file in
   `assets/` with `tools\art\sq_check.py`, writes `squadrant.sqpack` and `ids.gen.h`. The game maps the pack at start.
7. A debug scene: a flat grey ground 40 × 40 m with a metre grid, the camera of `GAME_DESIGN` 2, the hero mesh from
   pack A1 drawn unlit in its rest pose (a first reader for `.sqm`: positions, indices, vertex colours), moved by the
   left stick or WASD. LIGHTWELL's HUD text shows the frame time.
8. `CLAUDE.md`: the real commands table (LIGHTWELL's, renamed, plus `TECH_SPEC` 2's rows), the owner's rules, the
   conventions. Replace the stub.
9. `docs\PROGRESS.md` (phase table, measured numbers, "Choices made for the owner", "Waiting on the planner", open
   questions), `docs\LICENSES.md` from LIGHTWELL's plus ENet.
10. Ask the owner once, in one short message, to confirm `PLAN` 2's Q1 to Q8. Do not wait: go on to P1 and apply the
    answers when they come.

## Exit checks

- [ ] `scripts\build-desktop.ps1`, `build-android.ps1 -Config dev`, `build-web.ps1` all succeed from a clean tree.
- [ ] `scripts\test.ps1` passes: LIGHTWELL's surviving unit tests, RAVEFORM's wire tests, the content check.
- [ ] The debug scene runs silent and off screen on Windows (`--frames 120 --screenshot`), on the Moto (deploy,
      capture), and in headless Chrome (`tools\web_check.mjs boot`). Three screenshots in `captures\p0\`.
- [ ] `bench_idle` on the Moto: late share and worst frame recorded (it should be trivially inside the contract).
- [ ] No file still says `lightwell`, `LW_`, `raveform` or `RF_` outside `docs/` and comments that name the source.
- [ ] `PROGRESS.md` records the commits copied from and every deviation.

## Owner checkpoint

Q1 to Q8 of `PLAN` 2. Nothing to look at yet.
