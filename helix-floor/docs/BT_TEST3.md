# BT3: BT1 without the metronome

Status: **flashed 2026-12-23 21:14-21:32 from the Pi; suite R PASSED; USB loop x 10 with both cards: it STALLS (1 in about 162
opens) without the metronome. The metronome is not the cause, or not the only one.**

| Check | Result |
|---|---|
| Flash (new flasher, 17.7 min, 5739 steps) | OK |
| Suite R (tag BT3) | PASSED |
| USB loop x 10, both cards (`checks/bt3-loopdual1`) | 77/80; 1 stall (21:44:21, loop-a round 10, kernel err -110, session dropped) |
| Clicks in the same run | 2 (loop-reamp-aux round 6, loop-e round 10): USB playback slips by one channel for two samples |
| 20 more rounds | not run: only asked for if the first 10 had no stall |

Details: AUDIO_ONE_CARD.md on branch `floor-unit-checks-usb`.

The owner asked for this build, its flash and the loop on 2026-12-23 (10 rounds; 20 more if there is no stall). Recovery:
CE1 (`a53d3756`).

Why: BT1 stalls the Floor's USB when playback to it is opened with both sound cards in use: 7 in about 262 opens; stock 0 in
152 (AUDIO_ONE_CARD.md, branch `floor-unit-checks-usb`). The suspect is the metronome's part in the audio core (M0): its
keep-alive stops and restarts the I2S inside the USB stream start, whether or not the metronome is on. BT3 is BT1 with that
one thing left out.

## Build

In worktree `hx-unbound-floor-bt` at `floor-build-tag` d1ff67c (upstream main d2aa6b1 + the build tags commit), a venv from
`requirements-dev.txt`. `METRONOME=0` is upstream's own switch for a mix without the metronome.

```bash
METRONOME=0 NAM_STAGE_DIR=<scratch> python helix-floor/floor/build_floor2.py <stock .hxf> --mix SPMN \
  -o ~/Code/floor-builds/Helix_Floor_BT_BT3.hxf --tag BT3
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_BT_BT3.hxf` | `ee60eb8bb69d7e223c285437bc9a67cf` | `build_bt3.log` |
| Reference | `Helix_Floor_BT_BT1.hxf` | `3b468e6d953edfea8627812ddba4d46f` | `build_bt1.log` |
| Recovery | `Helix_Floor_CE_CE1.hxf` | `a53d3756e9da021fb7d8acf3f969628e` | `build_ce1.log` |

Checks passed: build log without errors; the same PASS / `ALL OK` / relocation check lines as BT1;
`tests/test_floor_build_tag.py` + `tests/test_firmware_map.py` with `HX_FLOOR_HXF`: 48 passed.

## What changed from BT1

Entry 0 only (Entries 1..15 identical, ediff). By segment (`helix-floor/scripts/seg_diff.py`):
- **audio core (0x20000000): stock again, byte for byte** (BT1: 325 bytes differ);
- the metronome's module and its sound bank (550 KB) are gone;
- the settings module sits at 0x100911e4 instead of 0x1001438c (the metronome's room is gone), with the pointers to it;
- the tag.

## On the unit

1. **Suite R** (scripted, read-only; `pi_run.sh flash` runs it after a good flash): tag `BT3`.
2. **USB loop x 10, both cards** (scripted, Pi `~/floor-ce`): `audio_check.py run usb-loop --repeat 10 --out
   checks/bt3-loopdual1`: about 160 opens.
3. If 2 has no stall: **x 20 more**, `checks/bt3-loopdual2`: about 320 opens more.

| Result | Means | Next |
|---|---|---|
| no stall in 480 opens | the metronome's part does it (at BT1's rate, about 2.7 % an open, the chance of none is about 2 in a million) | the fix: keep-alive only while it is needed; then the same test |
| no stall in the first 160 | most likely the metronome's part (chance of none about 1 to 2 %) | the 20 rounds |
| a stall | not the metronome, or not only | the other differences from stock: upstream's base, S / P / M / N |

Risk: low. BT1 without one of its parts, by upstream's own switch; the audio core is stock's.

Recovery: CE1, `Helix_Floor_CE_CE1.hxf`, `a53d3756`; footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode.

Before installing other firmware: settings to stock values and a preset without custom blocks (`preflash.py apply`);
Headphones Monitor back to 1..3 (`pi_run.sh flash` does it itself).
