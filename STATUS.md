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
- Last web builder build on the Floor: **ALL5** (every option but NAM Full), passed. `2ea1ac70`.
- On the Floor now: **NUM3** (`42990cfe`), passed 2026-12-27: the newest key blocks, no Look A, no NAM store. Recovery: NUM2C (`e8ee8ef6`) or ALL5.
  Finished builds are in `~/Code/floor-builds`. **Never flash** NUM2, CE1 and the others listed in the report, section 3.
- LT and Rack: they build and pass the emulator tests, and never ran on a unit (`helix-floor/docs/MODELS_PORT.md`).
- The page is not published, and the two drafts for upstream's issues (`drafts/` on `build-log`) are not posted: the owner's decision.

## Next, in this order

1. `git fetch` upstream and the fork; read what is new (open on 2026-12-27: #119 and #121 Powercab volume, #120 page text).
2. First bring the last commits of `claude/pensive-wright-en0ye8` (docs only, after 4573ad1) into `hx-unbound-for-all-ngk`: the way is in its report,
   "For the next session". Then **merge `hx-unbound-for-all-ngk` into this branch.** It has NUM3: all blocks from 834 up, their saved defaults, "Sidechain" / "SC" on the screen instead of
   "Key". A trial merge had conflicts in 9 files (report, section 9). Then: the four switches `NAM_KEY_NEW_IDS`, `NAM_KEY_NEW_DEFAULTS`, `NAM_KEY_NEW_IDS_ALL`,
   `NAM_KEY_SC_NAMES` go to letters K and B, the page's texts say Sidechain, new references, tests.
   The new numbers were never built together with Look A, the store, Key Listen Output or the pedal option.
3. **NAM Full in one build with the key blocks and Headphones Monitor.** The largest piece: NAM Full's DSP program has the class table's address and DSP 1's
   graph written into it, and ours move both (`fn1_layout`, `fn2_checks`).
4. Build with a tag, flash (the owner's word for each build), test, record.
5. LT / Rack: first testers, memory card look, store. Look A on the Rack and the metronome need zig.

## How to

- Works only on the owner's Mac: the stock file, the finished builds and the way to the Pi are there and in no repo.
- Python: `~/Code/hx-unbound-floor-ngk/.venv/bin/python`. Stock file: `~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf` (`HX_FLOOR_HXF`).
- PC build: `helix-floor/floor/build_floor2.py STOCK --mix SPMNLCIVUKBOH5 --tag TAG -o OUT.hxf` (`NAM_STAGE_DIR` = a folder of its own for each parallel build).
- NUM3's build: on `-ngk`, the four switches = 1, `--mix SPMNUKGXYABERJTQ367891Z420H --tag NUM3`.
- LT / Rack: `helix-floor/models/build_model.py MODEL.hxf --mix SPMNU -o OUT.hxf`.
- Page: `python3 -m http.server 8765 --bind 127.0.0.1` here, then http://localhost:8765/floor-web/
- After changing anything a build reads: `helix-floor/scripts/builder_references.py STOCK`, `helix-floor/scripts/firmware_map.py check`, and
  `pytest tests/test_floor_web_build.py tests/test_firmware_map.py`.
- Build, flash and test routine: skill `helix-floor-build`. Checks on the Pi: `~/floor-ce` (source: worktree `~/Code/hx-unbound-floor-ucg`,
  branch `floor-unit-checks-usb`). For NUM3's numbers: `HX_NEW_IDS=2 HX_KEYS=pairs`.
