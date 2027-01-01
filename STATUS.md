# Status of the web builder for Helix Floor, LT and Rack (2027-01-01, 20:00 UTC)

The owner's own work on branch `hx-unbound-for-all`. Leave this file, and `README.md`'s link to our page, out of anything that goes upstream.
Goal: one page that builds for Floor, LT and Rack, with the owner's additions and every current upstream option.

| Read (branch `build-log`, worktree `~/Code/hx-unbound-floor-log`, `helix-floor/docs/`) | For |
|---|---|
| `STATUS_2026-12-30_LONG.md` | the history and every detail this page leaves out |
| `BUILD_TAG.md` | every build, its MD5 and result; which ones never to flash |
| `REPORT_2026-12-27.md` | options, faults, owner's decisions |

## Done and verified

| What | How it was checked |
|---|---|
| **The Floor has NUM4** (`cd01f7bc`, `docs/NUM_TEST4.md`): this branch plus Digital Input; the sidechain blocks' new numbers 866 to 870 passed there. A preset with one of the old ones (381, 605, 518, 586, 587) comes up with no blocks: the page warns | on the Floor by script |
| **Before it NFU8** (`a7b9bf94`, `docs/NFU_TEST8.md`): everything, NAM Full too, with upstream's #130 | on the Floor by script: presets as before, sounds, pictures, Listen, a preset's own beats saved and loaded. Recovery: NFU7 (`d614976c`) |
| **The Rack's hang: cause found and fixed** (`da763fa0`): Heap 6 lay on the Rack's own DSP code, and the start clears it | `scripts/dsp_overlap.py`, tests; **it runs on a Rack** (samuellloydshelby, STEP2B and step 3, 2026-12-30) |
| **The LT runs HX Unbound**, steps 1 to 3, then the IR/NAM filter; builds with the Pedal and Lite blocks and with Look A start, but those blocks are untried and Look A isn't seen there (Jester27, 2026-12-30) | on their LT; MD5s the same as ours |
| **The page is live** from `4b54712b` (texts only since `65fbffbf`), with SC Listen Output's fix: https://einkahumor.github.io/hx-unbound-floor/floor-web/ | built in the live page 2027-01-01, each the same as its reference: Floor `19ab8785` (everything) and `0db5dfc9` (as it opens), LT `68696d90`, Rack `10dac017` (as they open). None of them has run on a unit |
| #64 (Rack) and #65 (LT) answered 2026-12-30 | posted; drafts on `build-log` |

Failed on the way: the first check of metronome mode on NFU8. That was the check: the mode opens only for a press of the real switch, not for one over USB.

## Waiting for others

- **samuellloydshelby (#64):** steps 2B and 3 run on the Rack (30 December); asked what to check next. **Jester27 (#65):** Look A shows no change on their LT; asked for photos of the screens (30 December), none yet.
- Upstream: #122 (main up to #139 merged in, 2027-01-01) and #131 are open; #123, #124, #125 and #129 are merged. After one is merged, or main moves, the others need `scripts/refresh_pr.py` (promised there).

## Open with the owner

- **Metronome mode with a foot:** on the Pi, `cd ~/floor-ce && .venv/bin/python -u metronome_check.py foot checks/nfu8-foot` (stop nothing else; it stops
  and starts fretwire-serve itself). The owner holds FS11 twice when it says so and listens for the click. No `TESTED` mark from it any more: SC Listen Output's fix
  (2026-12-31) changed that build, `fe466869` -> `19ab8785`.
- **SC Listen Output's fix** (no freeze when it is changed over USB, proven on the Floor as DGI2) is in this branch and on the live page since 2027-01-01. New MD5s for every
  build with that setting, Floor, LT and Rack. The testers' LT and Rack have builds from before it: told on #64 and #65, 2027-01-01.
- Push: this branch's commits after `65fbffbf` (this page only); `build-log` and `floor-unit-checks-usb` (that one was never pushed).

## Next, in this order

1. The testers' results: update `RAN` in `floor-web/index.html`, `docs/MODELS_PORT.md` and `BUILD_TAG.md`.
2. **The boot screen on the LT and Rack:** `stage_splash.py` replaces the Floor's picture (372) only; they have their own (370, 371). Promised on #64 and #65.
3. A read-only look at how the LT and Rack use their memory card, before the NAM store there; then NAM Full, the metronome, the Rack's new screens.
4. **Digital Input** (`docs/DIGITAL_INPUT_PLAN.md`), which the Headphones Monitor PR waits for. The builder's PR waits for the testers.
5. Later: Send, Return and FX Loop over USB and Digital; a rare jump in the USB input; presets that lose blocks when a path's output is None (stock does it too).

## Rules here

- Republishing changes MD5s when a build input changed: then tell testers who are on a step. LT / Rack builds only when the owner asks or testers need one.
- `Helix_Rack_HANGS_STEP2.hxf` is never handed out. Fixes go upstream apart from features, a branch and a PR each.

## How to (only on the owner's Mac)

- Python: `~/Code/hx-unbound-floor-ngk/.venv/bin/python` (3.12; the 3.9 in `helix-floor-nam-lite` fails). Stock: `~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf`; LT and Rack in iCloud Drive, Downloads.
- Floor: `helix-floor/floor/build_floor2.py STOCK --mix SMNLFIVUKBOH5 --tag TAG -o OUT.hxf`. LT / Rack: `helix-floor/models/build_model.py MODEL.hxf --mix MIX -o OUT.hxf`.
- After changing what a build reads: for the LT / Rack tables `build_model.py --table FLOOR.hxf MODEL.hxf`; `scripts/builder_references.py --model LT.hxf --model RACK.hxf`, then
  `scripts/builder_references.py STOCK`; `scripts/shift_refs.py HEAD`, `firmware_map.py refs --update`, `firmware_map.py check`; `pytest tests/test_floor_web_build.py tests/test_firmware_map.py tests/test_models_relink.py` (20 minutes).
- Publish what is pushed: `gh workflow run pages.yml -R einkahumor/hx-unbound-floor --ref hx-unbound-for-all`, then build in it: `node helix-floor/scripts/page_live.mjs URL STOCK [opt=0|1 ...] [tag=TEXT]`.
- Build, flash and test: skill `helix-floor-build`. Checks for the Pi: branch `floor-unit-checks-usb`, worktree `-ucg`.
