# BT2: upstream's base build (no options) with a build tag

Status: **built and flashed 2026-12-23; boot + suite R PASSED; USB loop x 10 with the Floor's card
alone: no stall, 78/80** (two short clicks not explained yet). With both cards, where BT1 stalls: not run yet.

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

## Results (2026-12-23)

- **Before the flash:** `preflash.py apply --preset 0 0`: no blocks, every setting at its stock value (checks/bt2-pre).
- **Flash:** 11:18-11:36 from the Pi, 5768 steps, 17.8 min. Suite R PASSED: tag BT2, mirror, 01A, scratch, settings
  (120 = 0x50000000, upstream's pack word at its defaults).
- **USB loop** (checks/bt2-usbonly1, 11:37-11:49): 77/80 PASS, 160 opens, **0 stalls, 0 dropped sessions**, no USB line in
  the kernel log.

| FAIL | What the check saw | Reading |
|---|---|---|
| loop-aux, round 8 | Return 2's tone on USB out 3/4, -49 dBFS | the check's mistake: it took one bin of the Aux pink noise for a tone (fixed 9433e9e on floor-unit-checks-usb); a PASS |
| loop-c, round 6 | 6..12 kHz band at -76 to -81 dBFS on all four outputs (limit -95) | probably a short click (the pink noise itself reads about -36); the tones were right |
| loop-b, round 7 | the same, -73 to -80 dBFS on all four outputs | the same |

The clicks can come from the Floor's USB audio or from the Pi (an xrun): `audio_check.py` keeps neither the recording
nor what aplay / arecord print unless they fail. BT1, stock and CE1 showed none in their loops: 0 in 120 cases that could
show one, BT2 2 in 60. That can be chance (about 1 in 9).

**What it says about the stalls: nothing yet.** The same evening BT1 ran this same loop (the Floor's card alone) without a
stall too, 0 in 160, and then stalled 4 times in about 162 opens with both cards open (AUDIO_ONE_CARD.md). So the loop
with both cards is the one that tells; BT2 hasn't run it. Next (the owner's call): BT2 with both cards, 10 rounds.

Risk: low to medium. The tag is text only; the base is a part of BT1, which passed on the unit, but this mix is new there.

Recovery: CE1, `Helix_Floor_CE_CE1.hxf`, `a53d3756`; footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode.

Before installing other firmware: settings to stock values and a preset without custom blocks (`preflash.py apply`);
Headphones Monitor back to 1..3 (`pi_run.sh flash` does it itself).
