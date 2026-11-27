# P3 — Four players (owner gate)

**Goal:** the contract of P2 played by two to four people: apps on one Wi-Fi, pages through the site's room server.

**Read first:** `GAME_DESIGN` 8; `TECH_SPEC` 8, 12; RF-TS 8; RF-WEB "Co-op" and "On Netlify";
`..\Raveform\docs\PROGRESS_m4_net.md` (what went wrong there and why); `PLAN` 3 (shared devices).

## Tasks

1. **Session and protocol** (`TECH_SPEC` 8.1), modelled on RAVEFORM's: the channels, the pose stream, reliable events,
   fire events and replicas, hit claims and death confirmation, spawn batches, the correction accumulator, the host's
   reliable state (power-ups, crates, objective, quadrants, Sweep, multiplier), revive, the heartbeat.
2. **Time** (8.2): clock sync, tick steering, pause-on-leave, a client's drop and return.
3. **Lobby and discovery** (8.3): beacon, join by list, code and address, the handshake with the content hash, the
   seat's kit in the lobby message, the refusals with plain words.
4. **Co-op rules** (`GAME_DESIGN` 8): scaling, own scrap, squad power-ups and crates, down, crawl, revive, bleed-out,
   pod return, all down, the squad's Sweep and Squared, pings.
5. **Co-op view:** other heroes interpolated, their tracers and flashes in their colour, their bus (`AUDIO_DIRECTION`
   2), edge arrows, the squad plates, who paused.
6. **Screens:** CO-OP (host, rooms, code pad, address), the lobby's four seats with kits, ready and GO.
7. **The browser** (8.4): the WebRTC wire, `web\net.js`, the room server in `scripts\serve_web.mjs` and as the
   Netlify function, the room list.
8. **Tests:** the loopback soak with `--netsim`, the message fuzz, `coop-phones.ps1` and `coop-device.ps1` renamed.
9. `bench_horde` with `--host --loopback-bots 3` on the Moto.

## Exit checks

- [ ] `--net soak --minutes 10 --players 4`: clean, and again with `--netsim loss=0.05,jitter=80,delay=40`:
      `TECH_SPEC` 8.5's assertions all hold; bandwidth inside `PLAN` 5; one `SQNET` JSON line each in `PROGRESS.md`.
- [ ] The fuzz accepts no malformed message; ASan clean.
- [ ] Two desktop peers finish 1.1 with the bots (`--host`, `--join`), pictures of one moment from both in
      `captures\p3\`.
- [ ] Phones: a host and three clients on the hotspot finish 1.1 by each way of joining (list, code, address), with a
      client dropped and returned, and with the host quitting (`coop-phones.ps1`; lock files; other sessions' apps
      respected).
- [ ] The Moto hosting three in-process bots holds the contract (`bench_horde --host --loopback-bots 3`).
- [ ] Two pages finish 1.1 through the PC's room server; then on a **draft** Netlify deploy (free; the project itself
      needs the owner's yes first).
- [ ] An app and a page cannot see each other's rooms, and nothing suggests they could.

## Owner checkpoint: co-op

The owner and whoever is in the room play on real devices, apps together and pages together. Questions: can four
people find the room in two taps; can they tell each other apart; does a revive feel fair; does the Sweep make them
spread out; is anything rubber-banding. **P4 starts when the owner has said co-op works.**
