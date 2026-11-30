# SQUADRANT — the release pipeline (GitHub) and the updater

The same pipeline and updater as LIGHTWELL's and RAVEFORM's (`..\Lightwell\docs\RELEASE_PIPELINE.md`), renamed. Written
before the repository exists: **the repository, the first push and the release key all wait for the owner's yes**
(`PLAN.md` 2, P9). Until then nothing below has run on GitHub; the APK is built on this PC
(`scripts\build-android.ps1 -Config release`, debug-signed).

## Where

- The repository: `rockenrooster/squadrant` on GitHub, **public**, to be the remote `origin` of this checkout. Nothing
  secret or personal goes in a commit.
- The workflow: `.github/workflows/release.yml` ("Release APK").

## What runs, and when

- Every push to `main`, unless everything it changes is documentation (`docs/**`, any `*.md`) or the browser build's own
  files (`web/**`, `scripts/*-web.ps1`, `tools/serve_web.py`, `tools/web_check.mjs`).
- By hand: `gh workflow run release.yml -R rockenrooster/squadrant`. From another branch the APK stays with the run for
  7 days and no release is made.
- One build at a time: a newer push cancels a build still running.

The job (`ubuntu-24.04`) does what `scripts\build-android.ps1 -Config release` does on Windows:

1. JDK 17; the NDK `29.0.14206865`, CMake `3.22.1`, platform 36.
2. `scripts/fetch-deps.sh`: SDL and ENet at the commits `scripts/fetch-deps.ps1` pins.
3. `tools/content.py --out build/content/squadrant.sqpack`: the content pack, which Gradle packs as an asset.
4. `gradlew :app:assembleRelease`: native Release, stripped, not debuggable, no app arguments, `SQ_BUILD_NUMBER` set.
5. The release `build-<N>` (N = commits on `main`), marked latest, with `squadrant.apk`, `squadrant.apk.sha256` and
   `squadrant-symbols.zip` (unstripped libraries for `ndk-stack`). The job checks 16 KB page alignment
   (`zipalign -c -P 16`) and prints the signing certificate.

## Downloading

- Newest build: `https://github.com/rockenrooster/squadrant/releases/latest/download/squadrant.apk` (no account needed).
- On this PC: `gh release download -R rockenrooster/squadrant -p squadrant.apk`, then
  `adb -s <serial> install -r squadrant.apk` (the shared-phone rules of `CLAUDE.md` apply).

## Signing

The workflow signs with the key in four repository secrets when they are set (`android/app/build.gradle` reads
`SQ_KEYSTORE`, `SQ_KEYSTORE_PASSWORD`, `SQ_KEY_ALIAS`, `SQ_KEY_PASSWORD`):

| Secret | Holds |
|---|---|
| `SQ_KEYSTORE_BASE64` | the keystore file, in base64 |
| `SQ_KEYSTORE_PASSWORD` | the keystore's password |
| `SQ_KEY_ALIAS` | the key's alias |
| `SQ_KEY_PASSWORD` | the key's password |

**The key exists** (2026-11-28, at the owner's word "do it yourself": `scripts\release-key.ps1 -Generate`, LIGHTWELL's
way): a random password, never printed, in `keys\squadrant-release.password.txt` beside `keys\squadrant-release.keystore`
(both ignored by git: never commit or print them; a copy in `D:\Stuff\DevFolder\_backups\Squadrant\keys\`). Its
certificate's SHA-256: `5bc68ca16ea1c2944ab8fca9bc24c5dfcfdaa7f3e55bbc58991d26a292e955b0`. The four secrets are set; every GitHub build since is signed with it. The owner backs both
files up off this PC: a build signed with another key cannot update an installed copy. Without `-Generate` keytool asks
for a password; `-SecretsOnly` uploads the keystore again (reading the password file when it is there), `-NoBuild` starts
no build.

**Without the secrets** the APK is signed with a debug key made by the run, different every run: it installs only where
SQUADRANT is not installed. This PC's builds are signed with this PC's debug key (`build\squadrant-0.1.0.apk` is one):
the first GitHub build needs that copy uninstalled first. To test beside a GitHub build, build the dev APK with
`$env:SQ_APP_ID_SUFFIX = '.dev'` (package `dev.squadrant.game.dev`).

## The updater

RAVEFORM's in-app updater (`ApkUpdater.java`, `ApkFileProvider.java`).

- The workflow sets `SQ_BUILD_NUMBER` (the commit count); `build.gradle` passes it to CMake; `build_stamp.h` carries it.
  A local build has 0 and never asks.
- A numbered build asks GitHub once a launch, when the title first shows (`Game::drawTitle`,
  `platform::checkForUpdate`, `SquadrantActivity.checkForUpdate`): it reads
  `https://api.github.com/repos/rockenrooster/squadrant/releases/latest` on its own thread and hands the tag's number to
  native code. Nothing else is sent; no answer means no pill.
- While that number is higher, the title shows a gold `UPDATE: BUILD <n>` pill, top right. Tapping it: Android's
  "Install unknown apps" the first time; then the APK downloads into the cache (`DOWNLOADING 42%`), is checked (size, the
  SHA-256 file, same package, higher `versionCode`, same signing key) and opens in Android's installer (an `ApkFileProvider` link: "update this app?", then "App installed" with Done and Open). A failed check is a
  Toast and nothing installed.
- **Open, not a restart by itself** (owner, 2026-11-30: "the android updater doesn't seem to successfully re-launch the
  app after an update"; KITTEN SNACKS' fix ada69ac). Android closes the app to replace it and does not let it open
  itself afterwards: the old `PackageInstaller` session's success broadcast, `MY_PACKAGE_REPLACED` and an activity link
  were all refused as background activity starts (API 35). The installer's own screen outlives the app and ends on
  "App installed", whose Open brings the updated game back. A cancel there leaves the UPDATE button free again.
- **The turn first.** SQUADRANT is landscape and a phone's home screen is not: when Android closed the game the screen
  turned, the installer's "Installing" page restarted and said "App not installed" (the update in fact installed, no
  Open). So the game takes the home screen's orientation (`SCREEN_ORIENTATION_BEHIND`) a second before the installer
  opens, and `SquadrantActivity.onResume` turns it back to landscape after a cancel. Tested on the emulator
  (2026-11-30): a build 65 with the release key updated itself to GitHub's build-66, "App installed", Open, build 66 in
  landscape; a cancel brought the game back in landscape.
- `REQUEST_INSTALL_PACKAGES` and the provider live in `android/app/src/github/AndroidManifest.xml`, merged only into a
  release built with a build number.
- `--picture screen_title_update` shows the pill as if GitHub had build 999.
- Tested end to end on the emulator (`Squadrant_API35`, 2026-11-28): a build 59 signed with the release key (built here with `SQ_BUILD_NUMBER=59` and the key's environment, as the workflow does) showed `UPDATE: BUILD 60`; the tap opened "Install unknown apps" once, then `DOWNLOADING 100%`, the checks passed and Android's installer updated it to versionCode 60; GitHub's build-60 then updated itself to build-61 the same way. Builds up to 59 were signed with a key of their own run: the same-key check refuses them an update to 60 or later, so such a copy is uninstalled once.

## Version

`versionName` is `android/app/build.gradle`'s, kept equal to `CMakeLists.txt`'s project VERSION (0.1.0). `versionCode` is
the build number on GitHub builds, 1 on local builds.
