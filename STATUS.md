# Status of the web builder for all Helix models (2026-12-27)

Start here. This file is for the owner's own work on branch `hx-unbound-for-all`; leave it out of anything that goes upstream.

| Read | For |
|---|---|
| `helix-floor/docs/REPORT_2026-12-27.md`, branch `build-log` | the whole job: options (2), builds (3), LT and Rack (4), block numbers (5), faults (6), not tested (7), the way to finish (9), owner's decisions (10), where everything is (11) |
| `helix-floor/docs/SIDECHAIN_REPORT_2026-12-25.md`, branch `claude/pensive-wright-en0ye8` (the copy on `-ngk` is older) | the 38 key blocks: numbers, handling, faults, what the web page still needs ("For the next session") |
| `helix-floor/docs/BUILD_TAG.md`, branch `build-log` | every build, its MD5 and result |

## Goal

One page that builds for every Helix model, with all of the owner's additions **and** every current upstream option.

## State

- Page `floor-web/` works for Floor, LT, Rack, Stomp, Stomp XL, HX Effects. Based on upstream `a3dd4c2` (#118), upstream's newest on 2026-12-27.
- Last build of this branch on the Floor: **ALL7** (`c18a0098`), passed 2026-12-27 (scripted; `helix-floor/docs/ALL_TEST7.md`): every option but NAM Full,
  with the sidechain blocks' own numbers, every Legacy effect, and the IR/NAM filter's fix. 
- **NFU5** (`fac3a1f3`, all of that with NAM Full, branch `full-with-sidechain`), 2026-12-28: everything passes and NAM Full plays both captures exactly, but it
  **drops out for 0.5 s now and then** (on Multi 10 times in 45 minutes; `docs/NFU_TEST5.md` there). The only fault left, and **upstream's own build has it too**:
  **UPF1** (`d5328c85`, upstream's main c1e04519 + the tag, branch `upstream-tagged`, `docs/UPF_TEST1.md` there), tested 2026-12-28. Not reported yet.
- **NFU6** (`ebb7ddee`) = NFU5 merged with upstream's main c1e04519 (2026-12-28), **on the Floor, PASSED** (scripted; by ear: open): `docs/NFU_TEST6.md` on `full-with-sidechain`.
  The Floor's NAM store holds captures since then: 1 JCM800 (A2 Lite, Lite 16, Lite 14), 2 Boss SD-1 (A2 Lite, Pedal), 3 and 4 their A2 Fulls.
  Finished builds are in `~/Code/floor-builds`. **Never flash** NUM2, CE1 and the others listed in the report, section 3.
- LT and Rack: they build and pass the emulator tests, and never ran on a unit (`helix-floor/docs/MODELS_PORT.md`).
- The page is not published, and the two drafts for upstream's issues (`drafts/` on `build-log`) are not posted: the owner's decision.

## Next, in this order

1. **Done and on the Floor (ALL6) 2026-12-27, not pushed:** `hx-unbound-for-all-ngk` is merged here (with the sidechain report's last commits). Letter K shows "Sidechain" / "SC";
   letter B gives every sidechain block a number of its own, 834 to 865, with saved defaults. The page's texts say so.
   **V Tron and Voice Box are back too:** SC Listen's DSP code moved from theirs (`0x449`) to 45 words nothing runs (`0x8cd0d`; `docs/LISTEN_FIX_2026-12-25.md`).
   Passed on the unit: SC Listen and Clear Listen, V Tron, Voice Box, the wahs, the stock sound paths. No Legacy effect is lost any more.
2. Upstream's main is `c1e04519` (2026-12-28: #120, #121, #126, #127). Merged into `full-with-sidechain` (c43b3b6e), not here yet: it comes with that branch.
3. **NAM Full in one build with the key blocks and Headphones Monitor.** The largest piece: NAM Full's DSP program has the class table's address and DSP 1's
   graph written into it, and ours move both (`fn1_layout`, `fn2_checks`).
   After it: the sidechain blocks become part of the standard build, no longer an option on the page (owner, 2026-12-27). Until then Sidechain and
   Headphones Monitor stay options. The letters K and B stay in the builder, for test builds.
4. Build with a tag, flash (the owner's word for each build), test, record.
   **Answered 2026-12-27:** an install resets Headphones Monitor to Multi (one flash, with 1/4" set before). So the "back to Multi, 1/4" or XLR" warning can go,
   and Headphones Monitor can become standard with Sidechain: do both with the NAM Full merge.
   Posted upstream, open 2026-12-28: #122 build tags, #123 the IR/NAM filter's fix, #124 3-Band Comp stereo, #125 Horizon Drive stereo. They share the firmware map
   and the reference builds: after one is merged the others need a refresh (promised in the PRs).
   Fixes go upstream apart from features: a branch and a PR for each (owner, 2026-12-27).
5. LT / Rack: first testers, memory card look, store. Look A on the Rack and the metronome need zig.
6. Later: **Digital Input** (S/PDIF + Variax, S/PDIF only, AES on the Variax jack) and Headphones Monitor's Digital options: `helix-floor/docs/DIGITAL_INPUT_PLAN.md`
   (agreed 2026-12-27, not started). First: can the Variax converter be muted by itself; ~~does the Variax jack take AES~~ (yes, tested on stock with the WING 2026-12-27).

7. Later: **Send, Return and FX Loop over USB and Digital** (owner, 2026-12-27; not started): 6 new blocks beside the stock ones (each mono and stereo), numbers from
   866, one port list for USB and Digital: To, From, both in FX Loop. Mono offers single ports, stereo pairs. USB first; Digital in needs point 6.
8. Some day, "if we're really bored" (owner, 2026-12-28): **a preset loses its blocks when a path's output is None**, on writing it back over USB and on save + load.
   **Stock 3.80.0 does it too** (path 2 tested there; path 1 on NFU5), with a stock Gain. The Floor's own output list has no None, so it takes an editor to get there.
   Check: `save_path2_none.py` (branch `floor-unit-checks-usb`). Path 2's input on None is fine.

## How to

- Works only on the owner's Mac: the stock file, the finished builds and the way to the Pi are there and in no repo.
- Python: `~/Code/hx-unbound-floor-ngk/.venv/bin/python`. Stock file: `~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf` (`HX_FLOOR_HXF`).
- PC build: `helix-floor/floor/build_floor2.py STOCK --mix SPMNLCIVUKBOH5 --tag TAG -o OUT.hxf` (`NAM_STAGE_DIR` = a folder of its own for each parallel build).
- NUM3's build: on `-ngk`, the four switches = 1, `--mix SPMNUKGXYABERJTQ367891Z420H --tag NUM3`.
- LT / Rack: `helix-floor/models/build_model.py MODEL.hxf --mix SPMNU -o OUT.hxf`. Their stock files are in iCloud Drive, Downloads. After a change to a source they read:
  `build_model.py --table FLOOR.hxf MODEL.hxf` for both, then `builder_references.py FLOOR.hxf --model LT.hxf --model RACK.hxf`, then the Floor's references once more.
- Page: `python3 -m http.server 8765 --bind 127.0.0.1` here, then http://localhost:8765/floor-web/
- After changing anything a build reads: `helix-floor/scripts/builder_references.py STOCK`, `helix-floor/scripts/firmware_map.py check`, and
  `pytest tests/test_floor_web_build.py tests/test_firmware_map.py`.
- Build, flash and test routine: skill `helix-floor-build`. Checks on the Pi: `~/floor-ce` (source: worktree `~/Code/hx-unbound-floor-ucg`,
  branch `floor-unit-checks-usb`). For ALL6's numbers: `HX_NEW_IDS=3 HX_KEYS=pairs`;
  all its checks: `all6_run.sh`. After a check that lost the Floor: `scratch_clear.py 1`.
