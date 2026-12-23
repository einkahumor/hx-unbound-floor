# BT2: upstream's base build (no options) with a build tag

Status: **built 2026-12-23, not flashed**

The owner asked for this build, its flash and the USB loop on 2026-12-23. Recovery: CE1 (`a53d3756`).

Why: BT1 (upstream's default mix SPMN + tag) stalled the Floor's USB 4 times in about 180 opens of its USB audio; stock
(0 in about 230) and CE1 (0 in 160) didn't (AUDIO_ONE_CARD.md, branch `floor-unit-checks-usb`). BT2 is the same tree
without the four options, so it halves the search: base (+ tag), or S / P / M / N.

## Build

Upstream's builder mix "" (only what every web builder build has: the two-NAM kernel layout, the DSP rewrites, the
editor's screen mirror, the stopped-clock fix, the model tables in SDRAM, tuner trails, metronome, browsing settings) plus
`--tag BT2`, in worktree `hx-unbound-floor-bt` at `floor-build-tag` d1ff67c (upstream main d2aa6b1, still upstream's
newest on 2026-12-23, + the one build tags commit). Python: a venv from `requirements-dev.txt`.

```bash
NAM_STAGE_DIR=<scratch> python helix-floor/floor/build_floor2.py <stock .hxf> --mix "" \
  -o ~/Code/floor-builds/Helix_Floor_BT_BT2.hxf --tag BT2
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_BT_BT2.hxf` | `c4e51b4e862c83f52bf50705ed66a29e` | `build_bt2.log` |
| Reference (same command without `--tag`; PC only, not kept) | `Helix_Floor_UNBOUND_base.hxf` | `359efba80b8fadbfc9c8f522477b0ae1` (= the builder's REFERENCE for "") | - |
| Recovery | `Helix_Floor_CE_CE1.hxf` | `a53d3756e9da021fb7d8acf3f969628e` | `build_ce1.log` |

Checks passed: build log without errors; the same PASS / `ALL OK` / relocation check lines as the reference; the two
logs differ only in the tag stage, the file names, sizes and MD5s; `tests/test_floor_build_tag.py` +
`tests/test_firmware_map.py` with `HX_FLOOR_HXF`: 48 passed.

## What changed from the reference

Entry 0 only (Entries 1..15 identical, ediff). In the unpacked image 55 bytes differ: the boot screen label, the Global
Settings format and the header checksums (0x2c, 0x44, 0x244).

**From BT1 to BT2:** no boot picture, no NAM Pedal / Lite 16 / Lite 14, no DSP meter / Focus View, stock model names.

## On the unit

1. **Suite R** (scripted, read-only; `pi_run.sh flash` runs it after a good flash): tag `BT2`, mirror, current preset.
2. **USB loop x 10** (scripted, Pi `~/floor-ce`): `audio_check.py run usb-loop --only HELIX --repeat 10`: 80 cases, 160
   opens of the Floor's USB audio, the kernel log read after each case.

| Result | Means | Next |
|---|---|---|
| a stall (`cannot get freq`, err -110) | the cause is in upstream's base (or, much less likely, the tag) | bisect the base |
| no stall in 160 opens | most likely one of S / P / M / N, or how it combines with the base (at BT1's rate, about 2 % an open, none in 160 has a chance of about 3 %) | builds with one or two of the four |
| boot fails / hang | upstream's base at d2aa6b1 has never run on a Floor that we know of | recovery CE1 |

Risk: low to medium. The tag is text only; the base is a part of BT1, which passed on the unit, but this mix is new there.

Recovery: CE1, `Helix_Floor_CE_CE1.hxf`, `a53d3756`; footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode.

Before installing other firmware: settings to stock values and a preset without custom blocks (`preflash.py apply`);
Headphones Monitor back to 1..3 (`pi_run.sh flash` does it itself).
