# Status of the web builder for Helix Floor, LT and Rack (2026-12-30)

Start here. This file is for the owner's own work on branch `hx-unbound-for-all`; leave it out of anything that goes upstream.

| Read | For |
|---|---|
| `helix-floor/docs/REPORT_2026-12-27.md`, branch `build-log` | the whole job: options (2), builds (3), LT and Rack (4), block numbers (5), faults (6), not tested (7), the way to finish (9), owner's decisions (10), where everything is (11) |
| `helix-floor/docs/SIDECHAIN_REPORT_2026-12-25.md`, branch `claude/pensive-wright-en0ye8` (the copy on `-ngk` is older) | the 38 key blocks: numbers, handling, faults, what the web page still needs ("For the next session") |
| `helix-floor/docs/BUILD_TAG.md`, branch `build-log` | every build, its MD5 and result |

## Goal

One page that builds for Helix Floor, LT and Rack, with all of the owner's additions **and** every current upstream option.
HX Stomp, Stomp XL and HX Effects are off the page since 2026-12-29 (owner): HXtra and Stomp DXL do more for them. `models/usb_fix.py` still takes all six.

## State (2026-12-28)

- Page `floor-web/` works for Floor, LT and Rack. Based on upstream's main `ffe6d0d5` (#128, pictures of the inputs and outputs in Focus View), merged 2026-12-29: it builds for the Floor, LT and Rack
  and passes the emulator tests; **NFU7** has it and passed on the owner's Floor (2026-12-29).
- **NAM Full, the sidechain blocks and Headphones Monitor are in one build** (`full-with-sidechain` merged here 2026-12-28). The sidechain blocks, SC Listen Output and
  Headphones Monitor (not on the LT: it has no Return 3/4) are **in every build**; the page's four boxes for them are gone. The letters K, B, O, H stay in the builder.
  Every combination the page allows was built once: Floor 137, LT 53, Rack 32 (`helix-floor/scripts/standard_mixes.py`).
- On the Floor: **NFU8** (`a7b9bf94`, `docs/NFU_TEST8.md`): NFU7 with #130; passed 2026-12-30 by script. Open: `metronome_check.py foot` (somebody holds FS11) and the click by ear;
  then the page's `TESTED` mark for `SMNLFIVUKBOH5` (`fe466869`). Recovery: **NFU7** (`d614976c`, passed 2026-12-29, the owner's part too).
- **NFD2** (`94bd7121`): NFU6 with the dropout fix (and test code that shows a dropout's cause), **passed 2026-12-28**: 45 minutes on Multi without a dropout,
  where NFD1 (`da786415`, the same without the fix) had 3 in 30 (`docs/NFD_TEST1.md`, `NFD_TEST2.md`, branch `full-with-sidechain`). By ear passed too
  (the owner: NAM of all sizes, the sidechain blocks, Clear Listen).
  The full set of checks ran on **NFU6** (`ebb7ddee`, `docs/NFU_TEST6.md`).
- **NAM Full's 0.5 s dropouts: found and fixed**, in upstream's own build too (UPF1, `d5328c85`).
  Cause (2026-12-28): DSP 1's self-check. Layer 8 starts later than its deadline, by 255 cycles at most, and the check mutes the block for 1,500 blocks.
  The fix (a limit of 122,000 cycles instead of 118,000) is merged here. For upstream: branch `fix/nam-full-dropouts` (worktree `~/Code/hx-unbound-floor-nd`),
  posted as **#129** on 2026-12-28.
  A capture in the store carries the sum of the whole model table: a changed table silences every stored one. A spare word evens it out
  (`tests/test_fn_stored_captures.py`).
- The Floor's NAM store holds captures: 1 JCM800 (A2 Lite, Lite 16, Lite 14), 2 Boss SD-1 (A2 Lite, Pedal), 3 and 4 their A2 Fulls.
  Finished builds are in `~/Code/floor-builds`. **Never flash** NUM2, CE1 and the others listed in the report, section 3.
- LT and Rack: they build and pass the emulator tests; **HX Unbound runs on a real LT; on a real Rack it hung at the start: a fault found and fixed 2026-12-30, the new build not installed yet** (below; `helix-floor/docs/MODELS_PORT.md`). 2026-12-28: a real fault found in the LT's
  new screens and fixed (additions the compiler wrote as bit operations; `tests/test_models_bits.py`).
- Posted upstream, open: #122 build tags, #123 the IR/NAM filter's fix, #124 3-Band Comp stereo, #125 Horizon Drive stereo, #129 NAM Full's dropouts, **#131 the Sidechain blocks**; all six with #128 merged in (2026-12-29) and mergeable.
  They share the firmware map and the reference builds: after one is merged, or main moves, the others need a refresh (promised in the PRs):
  `helix-floor/scripts/refresh_pr.py WORKTREE STOCK` does the merge, the map and the reference builds; then the checksums in `test_fn_release.py` / `test_floor_tables_sdram.py` (#123, #129), the tests.
  On the Mac `test_build_needs_only_stock` and `test_fn_run_stage` fail on upstream's main too (macOS paths).
  Run `test_fn_release.py` of this branch in another folder (a worktree): the Python packages are in this one, and three of its tests fail for that; `test_repo_has_no_re_modules` fails here (the key blocks' notes).
- **The page is online since 2026-12-29:** https://einkahumor.github.io/hx-unbound-floor/floor-web/ (GitHub Pages of the fork, workflow `pages`, started by hand:
  `gh workflow run pages.yml -R einkahumor/hx-unbound-floor --ref hx-unbound-for-all`; it publishes what is **pushed**). The first version couldn't build NAM Full
  (a script was missing from the worker's list for the Floor); fixed and published again the same day (`ca1415e0`): the Floor with NAM Full (= NFU7 without its tag),
  LT and Rack with HX Unbound, built in the live page, match their references. After a change to the page, build in it: `node helix-floor/scripts/page_live.mjs URL STOCK [opt=1 ...]`.
- **Testers wanted, posted 2026-12-29** (owner): LT on upstream's issue #65, Rack on #64; the Discord text (`drafts/discord_testers.md` on `build-log`) is the owner's to post.
  **First run on a Rack, 2026-12-30:** samuellloydshelby, step 1 (only the fixes, tag STEP1, `e2ecc516`): starts, shows the tag, connects to stock HX Edit, normal.
  **Step 2 on the Rack FAILED** (HX Unbound with every box off = mix KBOH, tag STEP2, `0a396285`): it hangs at the start with the progress line full, after a power
  cycle too. They went back to Nekoshin00's port and wait for something new to test. Facts and where to look: `helix-floor/docs/MODELS_PORT.md`, "On real units".
  The file is `~/Code/floor-builds/Helix_Rack_HANGS_STEP2.hxf` (never hand it out).
  **LT, step 1 passes** (Jester27, `e05cf675`, no tag); their advice for a Mac: keep the updater in front and the screensaver off, or the update fails.
  **LT, step 2 RUNS** (Jester27, 2026-12-30, HX Unbound with only the fixes ticked = `UKBO`, `14330f27`): starts, NAM IRs play, the sidechain Hard Gate works. It has the same
  parts as the Rack's but Headphones Monitor. **LT, step 3 RUNS** (Jester27, `536da4d8`): meter, Focus View and names work, but the boot screen stays Line 6's: the option replaces picture 372, the Floor's; the LT and Rack have their own (370, 371).
  **The Rack's fault (2026-12-30):** the build put the DSPs' Heap 6 on the last 370 words of the Rack's own DSP code, and the start clears it. Fixed, pushed and published 2026-12-30 (`da763fa0`):
  step 2 again, tag STEP2B, is `8ec2c663` (`~/Code/floor-builds/Helix_Rack_STEP2B.hxf`). The live page hands out this file and the LT's step 3 as before (built in it); **#64 and #65 are answered, the testers' next results are awaited.**
  The page of this branch, on the Mac, hands out the same file. The #130 merge had dropped the page's `MODEL_REFERENCE` (every LT and Rack build would have failed at its end; never published): back, with a test.
  Don't publish another page while they are on a step without telling them: the MD5s change.
- The USB fixes are offered to HXtra (their issue #535) and Stomp DXL (#3), 2026-12-29. The Sidechain blocks' source and notes are offered to HXtra
  too (#536, 2026-12-30).
- **Upstream's main is `7dbaa30b` since 2026-12-28 (#130, metronome options):** merged into all six open PRs (pushed 2026-12-30, all mergeable) and **here (2026-12-30, pushed
  and on the page; on the Floor: NFU8, `docs/NFU_TEST8.md`)**. The LT's and Rack's files stay the same byte for byte (compared: the page's default build of each, and the Rack's step 2); every Floor build changes, so the page's "tested" mark for NFU7's mix is gone.
  Upstream's two mixes and 15 of ours have references now; upstream's tests build their two images through `floor/fn_release_image.py`.
  On the Mac `test_look_boot` fails on upstream's main too (it looks for a font in a Windows folder; with LOOK_FONT set, `test_title_row` fails instead: leave it unset).

## Next, in this order

0. **The Rack and the LT:** pushed, published and answered (2026-12-30). Open: the testers' next results; **the boot screen on the LT and Rack** (`stage_splash.py`: their own
   pictures, 370 and 371); the page says per model what has run (`RAN` in `index.html`): keep it up to date with their results; NFU8 on the Floor. `README.md` links this branch's page (keep that out of anything that goes upstream).

1. **The dropout fix:** done: merged here, #129 upstream.
2. **Publish the page:** done 2026-12-29. Testers asked the same day.
3. **Three PRs upstream, apart** (owner, 2026-12-28), each on a fresh branch from upstream's main (the old fork branches are far behind):
   **Sidechain**: posted as **#131** (branch `sidechain-blocks`, worktree `~/Code/hx-unbound-floor-sk`). Its build before #128 was tested on the Floor as SCP1 (`docs/SCP_TEST1.md`, branch `sidechain-tagged`);
   **the unified builder** after testers for LT and Rack, whom the owner looks for on GitHub and Discord
   (they build from this branch); **Headphones Monitor** waits for point 4.
   LT / Rack builds and test counts only when the owner asks or testers need one (owner, 2026-12-28).
   LT / Rack still open: memory card look, store. Look A on the Rack and the metronome need zig.
4. **Digital Input** (S/PDIF + Variax, S/PDIF only, AES on the Variax jack) and Headphones Monitor's Digital options: `helix-floor/docs/DIGITAL_INPUT_PLAN.md`
   (agreed 2026-12-27, not started). First: can the Variax converter be muted by itself; ~~does the Variax jack take AES~~ (yes, tested on stock with the WING 2026-12-27).
5. Later: **Send, Return and FX Loop over USB and Digital** (owner, 2026-12-27; not started): 6 new blocks beside the stock ones (each mono and stereo), numbers from
   866, one port list for USB and Digital: To, From, both in FX Loop. Mono offers single ports, stereo pairs. USB first; Digital in needs point 4.
   Also later: **a rare jump in what comes in over USB** (58 or 59 samples and a click, about twice in 5 hours of recordings, on upstream's build too): the Pi or the Floor?
   `nam_long.py` names it since 2026-12-28.
6. Some day, "if we're really bored" (owner, 2026-12-28): **a preset loses its blocks when a path's output is None**, on writing it back over USB and on save + load.
   **Stock 3.80.0 does it too** (path 2 tested there; path 1 on NFU5), with a stock Gain. The Floor's own output list has no None, so it takes an editor to get there.
   Check: `save_path2_none.py` (branch `floor-unit-checks-usb`). Path 2's input on None is fine.

Rules from before: fixes go upstream apart from features, a branch and a PR for each (owner, 2026-12-27). An install resets Headphones Monitor to Multi.

## How to

- Works only on the owner's Mac: the stock file, the finished builds and the way to the Pi are there and in no repo.
- Python: `~/Code/hx-unbound-floor-ngk/.venv/bin/python`. Stock file: `~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf` (`HX_FLOOR_HXF`).
- PC build: `helix-floor/floor/build_floor2.py STOCK --mix SPMNLCIVUKBOH5 --tag TAG -o OUT.hxf` (`NAM_STAGE_DIR` = a folder of its own for each parallel build).
- NUM3's build: on `-ngk`, the four switches = 1, `--mix SPMNUKGXYABERJTQ367891Z420H --tag NUM3`.
- LT / Rack: `helix-floor/models/build_model.py MODEL.hxf --mix SPMNU -o OUT.hxf`. Their stock files are in iCloud Drive, Downloads. After a change to a source they read:
  (or a module in `floor/m4`, after a merge too: `test_models_bits.py` says so) `build_model.py --table FLOOR.hxf MODEL.hxf` for both, then `builder_references.py FLOOR.hxf --model LT.hxf --model RACK.hxf`, then the Floor's references once more.
- Page: `python3 -m http.server 8765 --bind 127.0.0.1` here, then http://localhost:8765/floor-web/
- After changing anything a build reads: `helix-floor/scripts/builder_references.py STOCK`, `helix-floor/scripts/firmware_map.py check`, and
  `pytest tests/test_floor_web_build.py tests/test_firmware_map.py`.
- After `refresh_pr.py` on a PR branch: `tests/test_firmware_map.py`, `test_floor_web_build.py`, `test_floor_settings.py`, `test_floor_tables_sdram.py`,
  `test_floor_emulator.py`, then the branch's own (`test_3band_fix.py`, `test_hdrive_fix.py`, `test_fn_stored_captures.py`; on `sidechain-blocks` the
  settings packs, sidechain, key names, key defaults, more ids and full-with-sidechain tests).
- Worktrees: PRs `-bt` #122, `-fk` #123, `-f3` #124, `-fh` #125, `-nd` #129, `-sk` #131. Tagged test builds `-skt`, `-upt`. Checks for the Pi `-ucg`. Build log, reports and
  drafts `-log`. **Only on this Mac, not on the fork:** `build-log`, `floor-unit-checks-usb`, `full-with-sidechain`, `nam-full-dropouts`, `sidechain-tagged`,
  `upstream-tagged`, `floor-usb-stall-fix`, `floor-usb-click-fix`, `ce1-build` (their newest commits), and this branch after its last push.
- Build, flash and test routine: skill `helix-floor-build`. Checks on the Pi: `~/floor-ce` (source: worktree `~/Code/hx-unbound-floor-ucg`,
  branch `floor-unit-checks-usb`). For ALL6's numbers: `HX_NEW_IDS=3 HX_KEYS=pairs`;
  all its checks: `all6_run.sh`. After a check that lost the Floor: `scratch_clear.py 1`.
