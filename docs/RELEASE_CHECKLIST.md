# SQUADRANT — release checklist

What the release build is, what was checked, what was not, and the steps only the owner can take. Built with
`scripts\build-android.ps1 -Config release -Offline` on 2026-11-27; the APK is copied to `build\squadrant-0.1.0.apk`.

## The build

| Item | Value | Checked how |
|---|---|---|
| Package | `dev.squadrant.game`, version 0.1.0 (code 1; GitHub builds number themselves `build-<n>`) | `aapt2 dump badging` |
| Android | minSdk 29 (Android 10), targetSdk 36 | `aapt2 dump badging` |
| ABI | arm64-v8a only | `aapt2 dump badging` (`native-code`) |
| Native code | CMake `Release`, stripped; `libmain.so` 1.25 MB, `libSDL3.so` 1.78 MB | `tar -tvf` on the APK |
| Content | `assets/squadrant.sqpack` 9.99 MB (meshes, clips, textures, the arena, effects, 146 sounds, the tables) | `tar -tvf` |
| Size | 11.99 MB | file size |
| 16 KB pages | Verification successful | `zipalign -c -P 16 -v 4` |
| Debuggable | No | `aapt2 dump badging` (no `application-debuggable`) |
| Signing | GitHub builds: the release key (made 2026-11-28, SHA-256 `5bc68ca16ea1c2944ab8fca9bc24c5dfcfdaa7f3e55bbc58991d26a292e955b0`); this PC's builds: its debug key | `apksigner verify --print-certs` |
| Permissions | `VIBRATE` (haptics), `INTERNET` (the update check, co-op), `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, `CHANGE_WIFI_MULTICAST_STATE`, `ACCESS_LOCAL_NETWORK` (co-op rooms on the Wi-Fi); GitHub builds also `REQUEST_INSTALL_PACKAGES` (the updater) | `aapt2 dump badging` |
| Network | The update check (GitHub builds, once a launch), co-op on the Wi-Fi (UDP 47787 beacon, 47788 game) only while the CO-OP screens are open. No analytics, ads or accounts | `docs/RELEASE_PIPELINE.md`, `src/net/` |
| Data collected | None. The only file is the save (progress, the armoury, settings) in the app's private storage | `src/game/save.cpp` |
| Orientation | Landscape | `aapt2 dump badging` |
| Name and icon | "SQUADRANT"; **the icon is still LIGHTWELL's** (pack A3, the planner's) | `aapt2 dump badging` |
| First launch | The notice (network use, the flashing warning) before the title; on a phone the tier probe first (muted, behind a loading card) | `--picture screen_notice`; `--tier-probe` on the PC |

## Checked on this PC (2026-11-27)

| Check | Result |
|---|---|
| `scripts\test.ps1` | Pass: the content check, the audio wiring (69 of 69 events, 146 of 146 samples), 1,182 unit checks, the co-op soak at 5% loss, the room server |
| Sanitizers (ASan, UBSan) | Nothing reported (`docs/PROGRESS.md`, P9) |
| The flow test (desktop and headless Chrome) | Pass: a fresh save through 1.1, the pay stub, a requisition, a level-up, 1.2 |
| The flash audit (`scripts\flash-audit.ps1`) | Pass, with and without REDUCE FLASHING: at most 3 swings of 10% in a second |
| Co-op | Two desktop peers over UDP; two headless Chromes over WebRTC through the local room server |
| Lost context mid-fight | Pass in worlds 2, 6, 10 |
| The layout lint | Pass on the screens pictured at 2400x1080, 1600x720 and 2532x1170 |
| The mix (`--render-audio`) | True peak at most -1.2 dBTP, the limiter under 5%, 0 clipped; loudness 4 to 9 dB short of the target (no music yet) |

## Not checked (say so plainly)

- **Nothing has run on a phone**: no Moto, tablet or iPhone was reachable. Frame rates, the tier probe, haptics, the
  sound on a speaker, touch play, co-op between phones, the browser's full screen and Add to Home Screen, the updater.
- Nobody has played it, looked at it in motion or listened to it (the owner's look, fun and ears checkpoints).
- The OnePlus 12R and the S25 Ultra are not used (the owner's rule).

## Content notes for a store listing

- **Content rating:** cartoon creatures splattered by cartoon guns, no blood of people, no text chat, no user content, no
  purchases, no ads, no data sharing. The questionnaire is the owner's.
- **Photosensitivity:** a notice on first launch; REDUCE FLASHING; the flash audit above.
- **Accessibility:** four seat colours with rings and plates; REDUCE FLASHING; shake, stick size, left-handed, auto-fire
  and aim help settings; holds before anything that spends Parts or quits a contract.
- **Credits:** SDL 3 (zlib), ENet (MIT), Roboto (Apache 2.0); everything else is made by the project's scripts
  (`docs/LICENSES.md`).

## The owner's own steps

1. **The repository and the first push**: say yes and a session creates `rockenrooster/squadrant` and pushes.
2. **The release key** (`scripts\release-key.ps1`, once): back up `keys\squadrant-release.keystore` and its password off
   this PC. A copy installed from `build\squadrant-0.1.0.apk` must be uninstalled before the first GitHub build.
3. **The browser on Netlify** (when wanted): the project and its production deploy (15 credits of the shared account).
4. **The phones**: connect the Moto (and the tablet) for the device checks of every phase (`docs/PROGRESS.md`).
5. **The planner's packs**: worlds 2 to 10, the icon, the music (`docs/FABLE_TODO.md`, `docs/PROGRESS.md`).
