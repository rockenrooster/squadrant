# P9 — Polish and release (owner gates)

**Goal:** a signed build that updates itself from GitHub, and the browser build on Netlify. Every step that leaves
this PC waits for the owner's yes.

**Read first:** `PLAN` 0.11, 3, 5; `..\Raveform\docs\RELEASE_PIPELINE.md`, `WEB.md` "On Netlify";
`..\Lightwell\docs\RELEASE_PIPELINE.md`, `RELEASE_CHECKLIST.md`; the owner's lists from P7 and P8.

## Tasks

1. **The owner's lists** from the play passes, in their order.
2. **Accessibility:** reduce flashing everywhere (the audit on every flashing moment of all ten worlds), text scale,
   left-handed, auto-fire, the seat notches readable in greyscale, hold-to-confirm for anything that spends parts.
3. **Robustness:** ASan and UBSan on tests and the headless tool; 20 background cycles in every screen and mid-fight;
   a call interrupting co-op (pause-on-leave); a full save device; a lost context in every world.
4. **Performance sweep:** `bench_horde` and each world's worst moment on the Moto, the tablet and the browser, against
   every earlier phase's numbers. The start-up time. The APK's size by part.
5. **The icon** and the browser's icons from pack A3 (`tools\make_icon.py`).
6. **Docs:** `README.md`, `RELEASE_PIPELINE.md`, `RELEASE_CHECKLIST.md`, `WEB.md`, `LICENSES.md` complete.
7. **Owner's yes, then:** the public repository `rockenrooster/squadrant`; the first push; the release workflow's
   first run (unsigned until the key). The push command is GLOWTIDE's (`..\Glowtide\CLAUDE.md`, Conventions).
8. **The owner runs** `scripts\release-key.ps1`. A signed build `build-<N>` appears.
9. **The updater**, checked for real: install build N on the Moto, push build N+1, the title's pill appears, a tap
   updates in the app, the save survives.
10. **Netlify:** a draft deploy (free), checked with `tools\web_check.mjs` at phone size and with two pages in co-op.
    **Owner's yes, then:** the project and the one production deploy (15 credits).

## Exit checks

- [ ] Every exit check of P1 to P8 re-run on the final build; a table in `PROGRESS.md`.
- [ ] The flash audit passes on every listed moment with and without reduce-flashing.
- [ ] Sanitizers clean; the lifecycle runs clean; nothing device-wide was touched (the shared-device rules).
- [ ] The update from build N to N+1 works on the Moto and a tablet with the save kept.
- [ ] The draft deploy passes the browser check and two-page co-op; the production deploy is made only after the
      owner's yes, and then checked once.
- [ ] `RELEASE_CHECKLIST.md` filled in and signed off line by line, with what was not checked said plainly (iPhones,
      the OnePlus 12R and the S25 Ultra if the owner did not free them).

## Owner checkpoints

The repository and first push; the release key (theirs to make); the Netlify project and the production deploy; and
the last one: play it, and say it is done.
