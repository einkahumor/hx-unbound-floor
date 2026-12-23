# BT1: build tags on upstream main (`--tag`, branch `floor-build-tag` d1ff67c)

Status: **scripted checks PASSED on the unit 2026-12-22; power cycle + second boot PASSED 2026-12-23** (no hands:
`cam_check.py boot`, the Shelly 1 off for 10.1 s, filmed in night mode, `~/floor-ce/checks/bt1-boot1`: screen on at
+6.4 s, the splash shows **"BT1 Version 3.80.0"**, home view at +20.9 s; suite R after it 6/6 PASS, screen_ref 0.00 %,
`checks/bt1-boot1-r`). **Audio 2026-12-23** (`audio_check.py`, the 27 cases that fit BT1: inputs, outputs, USB,
digital, phones 1..3, volume knob; `~/floor-ce/checks/bt1-audio5`): **26/27 PASS**; every route arrived where expected.
The one FAIL, in-return4, is the check's own edge: Aux (pink noise, the 6..12 kHz band) read -76..-89 dBFS where none is
expected (limit -95); it passed in run 2; Return 4's tone (1307 Hz) has overtones in that band. Not run on BT1: Hard
Gate Key (16) and phones 4..11 (8), which BT1 lacks. Found on the way (the check, not BT1): the session needs its
heartbeat while tones play; phones L/R arrive swapped on WING USB 10/9 (rig); now and then opening the HELIX card stalls
the Floor's USB side ~5 s (kernel `cannot get freq ... err -110`, 3 times in 5 runs) and the session drops: the check
now reopens it and runs the case again (run 5: once). Built 2026-12-22; flashed
2026-12-22 22:14–22:33 from the Pi (new flasher: 5773 steps answered, 17.8 min, unit back as P21; settings after:
158 = 1, 120 = 0x50000000, BT1's pack word at its defaults; log `captures/flasher-20261222-221434-flash.log`). Suite R
after the flash PASSED (`captures/checks-20261222-223315`). Suite RE (`~/floor-ce/checks/bt1-1`): 18 PASS, 8 SKIP,
0 FAIL; again with the new refs `checks/ref-bt1` (`bt1-2`): **19 PASS, 7 SKIP, 0 FAIL** (screen_ref 1.58 %, picker
0.00 %). The SKIPs are what BT1 lacks: Hard Gate Key and its 5 Key Listen checks, the pedal through 0x51. Tag `BT1`
(code BT = build tags, rebased for the upstream PR). Owner, 2026-12-22: "start BT1" (build, flash and test in one
go). Recovery: CE1 (`a53d3756`).

Why: the #76 comment (2026-12-19) promises a unit test of the rebased tag stage before the build tags PR. This is it.
This doc lives on `build-log`, not on `floor-build-tag`, so the PR branch stays as pushed.

## Build

Upstream's builder mix SPMN (boot screen, NAM Pedal + Lite blocks, DSP meter + Focus View, real-gear names; on the
builder's REFERENCE list) plus `--tag BT1`, in worktree `hx-unbound-floor-bt` at `floor-build-tag` d1ff67c
(upstream main d2aa6b1 + the one build tags commit). Python: a venv from `requirements-dev.txt` (nam-lite's venv has
no Pillow).

```bash
NAM_STAGE_DIR=<scratch> python helix-floor/floor/build_floor2.py <stock .hxf> --mix SPMN \
  -o ~/Code/floor-builds/Helix_Floor_BT_BT1.hxf --tag BT1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_BT_BT1.hxf` | `3b468e6d953edfea8627812ddba4d46f` | `build_bt1.log` |
| Reference (same command without `--tag`; PC only, not kept) | `Helix_Floor_UNBOUND_SPMN.hxf` | `3f02d6c01cdf02b54669bd0e33e9373f` (= the builder's REFERENCE for SPMN) | - |
| Recovery | `Helix_Floor_CE_CE1.hxf` | `a53d3756e9da021fb7d8acf3f969628e` | `build_ce1.log` |

Checks passed: build log without errors; the same PASS / `ALL OK` lines as the reference (`l6ia_verify` ALL OK,
`test_arm_guards.py`, `test_ir_title.py`); the two logs differ only in the tag stage and the file names;
`tests/test_floor_build_tag.py` + `tests/test_firmware_map.py` with `HX_FLOOR_HXF`: 48 passed. On d1ff67c
(2026-12-21): fast suite 1360 passed / 24 skipped.

## What changed from the reference

Entry 0 only (Entries 1..15 identical, ediff). In the unpacked image 55 bytes differ:
- the boot screen label `Firmware` -> `BT1` (at 0x13d654 in the file);
- the Global Settings format `Firmware Version %01d.%02d.%01d%c` -> `BT1 Firmware %01d.%02d.%01d%c` (at 0xec920);
- the header checksums (0x2c, 0x44, 0x244).

In this rebase the tag stage runs last, right before packing.

**From CE1 to BT1** (until the unit goes back): BT1 is upstream's tree, so it has no Hard Gate Key / Sidechain, Key
Listen, Key Listen Output, Headphones Monitor 4..11 or pedal through 0x51. Setting 120 is CE1's Key Listen Output and
one of upstream's pack words: `pi_run.sh flash` sets it to Phones (1) first, and BT1 reads a word without the pack
magic as all defaults (SETTINGS.md). New on the unit: upstream's metronome and browsing settings (off / default until
changed).

## On the unit

1. **Boot** (scripted: suite R after the flash, `--expect-tag BT1`; by eye too): boot screen grey `BT1`, Global
   Settings `BT1 Firmware 3.80.0-7d01f5e`.
2. **Suite R** (scripted, read-only; `pi_run.sh flash` runs it after a good flash).
3. **Suite RE** (scripted, Pi `~/floor-ce`): `unit_check.py run --suite RE --expect-tag BT1 --expect meter --out
   checks/bt1-1`. Hard Gate Key and EXP SKIP (not in BT1). Make `checks/ref-bt1` from it after checking the
   pictures by eye.
4. **By hand** (owner): a power cycle and a second boot (tag again); play through a preset (sound normal).

| Result | Means | Next |
|---|---|---|
| 1–4 pass | the rebased tag stage works on upstream main's tree | build tags PR on the owner's word; flash CE1 back if wanted |
| tag missing or wrong, the rest fine | the stage wrote a string the unit doesn't show | compare with PHM2 (passed) and the two string addresses |
| E fails, R passes | more likely a check or the setup than the tag (Entry 0 strings only) | look at the failing check first |
| boot fails / hang | upstream's SPMN at d2aa6b1 has never run on a Floor that we know of | recovery CE1 |

Risk: **low** for the tag (two strings and the checksums, as on PHM2, which passed). The base is the bigger
unknown: the builder's TESTED list is empty, so no build of upstream main's tree is known to have run on a Floor.

Recovery: CE1 (`Helix_Floor_CE_CE1.hxf`, `a53d3756`), from the Pi; Update Mode by footswitches 6 + 12 at power-on.
Back on CE1, setting 120 holds what BT1 left there: `pi_run.sh flash` writes Phones before the flash; if that write
doesn't take, set Key Listen Output by hand.

Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).
