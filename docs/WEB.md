# SQUADRANT in the browser

The same game as the APK, built with Emscripten into a page (WebGL 2, the content pack preloaded as `index.data`). Co-op
between pages goes through a small room server and WebRTC (RAVEFORM's design); a page cannot join an app's room or the
other way round (`PLAN.md` 2: "copy raveform").

**Status (2026-11-27):** built and checked in headless Chrome on this PC at a sideways iPhone's size with touch (boot, the
simulation's hash equal to the desktop's, the flow test, two pages in co-op through the local room server). Served on this
PC's Wi-Fi. **Not yet played on a real phone. Not on Netlify** (the owner: local for now).

## Play it on this PC's network

```powershell
scripts\build-web.ps1     # build\web\site\: the page, index.js, index.wasm, index.data (the pack), the icons
scripts\serve-web.ps1     # or double-click run-web.cmd: serves it, with the room server, on port 8095
```

It prints the addresses: a phone on the same Wi-Fi opens the one that starts `http://192.168.` (on 2026-11-27 the PC is
**http://192.168.137.4:8095/**). The server (`scripts/serve_web.mjs`) runs on Node, which this PC's firewall already lets
accept connections; nothing in the firewall changes. It listens on the private networks' addresses and on this PC only,
serves the build folder read only, and sends `no-cache`, so a rebuild reaches a phone at its next load. `-ThisPcOnly`
serves `http://127.0.0.1:8095/` alone.

The page passes the game its command line: `?args=--tier%20low` (any argument of `CLAUDE.md`).

## Full screen and the phone's bars

- **Android's Chrome:** the page goes full screen at the first touch (and again after leaving it), locked sideways where
  the browser allows (`web/shell.html`).
- **iPhone:** Safari has no full screen for a page. A hint at the top says: Share, then Add to Home Screen. Opened from the
  home screen the page runs without Safari's bars (`manifest.webmanifest`, `apple-mobile-web-app-capable`).
- Held upright, the page asks for the phone to be turned sideways.

## Co-op between pages

- **The room server** (`web/netlify/coop_core.mjs`): one POST to `/api/coop` a call, JSON both ways. A host opens a room
  and gets a four-symbol code; its beacon (the same 34 bytes an app broadcasts) is listed while it beats; a joiner posts a
  WebRTC offer under the code, the host answers, and the two pages then talk directly. Nothing of the game passes through
  the server. A room not heard for 30 s is not listed; after 10 minutes its code can be given again.
- On this PC the server keeps its rooms in memory (`scripts/serve_web.mjs`); on Netlify it is a function over Netlify Blobs
  (`web/netlify/functions/coop.mjs`).
- The page side is `web/net.js` (ENet's datagrams on a WebRTC data channel; `src/net/wire.cpp` and `lobby.cpp` call it).
  ICE uses public STUN servers (Google's and Cloudflare's) to find a route between two networks; on one Wi-Fi the pages
  reach each other directly.
- Checked: `node tools\web_check.mjs http://127.0.0.1:8095/ captures\p3\web_host coop-host` and, at once,
  `... captures\p3\web_join coop-join` (two headless Chromes; the joiner takes the first room listed).

## Checks

| Command | What |
|---|---|
| `node tools\web_check.mjs <url> <out> boot` | The page loads, the canvas has the phone's pixels, WebGL 2, no error |
| `... hash` | The simulation's hash after 3,600 ticks equals the desktop's (`squadrant_headless --sim hash`) |
| `... flow` | The game's own flow test (fresh save, contract 1.1, the pay stub, a level-up, 1.2) |
| `... horde` | `bench_horde` at the phone's size |
| `... fullscreen` | The shell's side of full screen (headless Chrome grants none, so a phone shows the rest) |
| `... coop-host` / `coop-join` | Two pages in co-op |

Headless Chrome on this PC runs at 32 frames a second whatever the load, so frame rates need a real phone.

## On GitHub Pages

The owner's word (2026-11-28): "finish the project. Apk, public GitHub, and GitHub pages webapp". `scripts\publish-pages.ps1 [-Build]` puts `build\web\site\` on the `gh-pages` branch of `rockenrooster/squadrant` (one
commit on top, no force push): **https://rockenrooster.github.io/squadrant/**. Pages has no room server, so there `web/net.js`
finds other pages through PeerJS's free broker (`web/peerjs.min.js`, MIT): a host takes the PeerJS name
`squadrant-v1-room-<code>` and, while one is free, a list name `squadrant-v1-list-<0..7>`; the join screen watches every list
name that answers (the host sends its beacon every 2 s) and lists those rooms; a joiner sends its WebRTC offer to the room's
name and the host answers on that link. The game's datagrams then go over the pages' own channel, as with the room server.
Eight rooms can be listed at a time; a ninth is still joined by its code. `?peer=1` uses PeerJS on any host.

## On Netlify (later, the owner's yes first)

The site is `build\web\site\` with `web/netlify/` as its functions. A draft deploy is free; the project and every
production deploy need the owner's yes (15 credits each, the account is shared with GLOWTIDE and RAVEFORM).
