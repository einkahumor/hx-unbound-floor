# DM1: SPMNH1 without Focus View and the gear pictures (DSP meter kept)

Status: **built 2026-12-13; flashed 2026-12-13 22:08–22:27 from the Pi (Claude, at the owner's request): all 5740 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261213-220822-flash.log` on the Pi. Unit checks: all PASSED (owner, 2026-12-13): boots, meter as in SPMNH1, no Focus View, the rest as before.** Tag: `DM1` (code DM = DSP meter without Focus View; naming: [BUILD_TAG.md](BUILD_TAG.md)).

The owner keeps the DSP meter but doesn't use Focus View or the gear pictures. The firmware already has separate
options for them: `NAM_DSP_METER` (the meter), `NAM_FOCUS_VIEW` (Home enters Focus View) and `NAM_EMMC_ART`
(Focus View's pictures and the small pictures inside the path blocks; it implies Focus View). Only the builder
page's M toggle switches all three on together.

## Build

SPMNH1's command with `NAM_FOCUS_VIEW` and `NAM_EMMC_ART` left off (see [SPMNH_TEST1.md](SPMNH_TEST1.md)), built
from branches `floor-phones-monitor` (cddaf54) + `floor-build-tag` (3a41505) merged; that tree's code is identical
to 35b2169, which built SPMNH1 (only docs differ).

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_SPMNH-noFV_DM1.hxf` | `15f1b398f0e3214f6824bef5ce495a32` | `build_dm1.log` |
| **Recovery** | SPMNH1 `Helix_Floor_SPMNH_SPMNH1.hxf` (passed 2026-12-13) | `68f5e6fb4aa905947d672109d9ceca76` | `build_spmnh1.log` |

Files and logs in `~/Code/floor-builds`, copies in helix-floor-nam-lite's `build/` (for the Pi).

Checks that passed:
- Log: `phones-menu: PASS`; build tag `'Firmware' -> 'DM1'`; DSP meter 1988 B at `0x1001f484` (as SPMNH1);
  `l6ia_verify` ALL OK; `test_arm_guards.py` and `test_ir_title.py` PASS; DSP_OPT applied; splash image 372;
  `Done` and `MD5` lines. No "Focus View from the eMMC store" line (SPMNH1 has it).
- `ediff.py` against SPMNH1: only Entry 0 differs (Entries 1..15 identical), 2,660 bytes shorter: the Focus View
  module (2,652 B) is gone, the modules after it moved down, the tag and the editor info table changed
  (no `focus` / `art`).
- Hook sites: the UI event post `0x2808b668` is stock in DM1 (SPMNH1 hooks it to enter Focus View); the home view
  paint literal `0x2809372c` points to the meter in both.
- `model_blob.py`: no rule breaks; blob 2 round trip differs and blobs 863..866 skipped, 861 of 862: as SPMNH1.

## What changed (vs. SPMNH1)

One feature removed: **Focus View and the gear pictures.** The meter, NAM, names, Headphones Monitor 4..7 and the
boot screen are as in SPMNH1.

On record: the meter without Focus View ran on a Floor on 2026-11-13 (before Focus View existed, older code).
This exact mix hasn't run on a Floor.

## On the unit (the owner installs)

Headphones Monitor can stay on 4..7: both builds have it.

1. **Boot:** grey **DM1** on the boot screen; "DM1 Firmware 3.80.0-7d01f5e" in Global Settings. Phones, 1/4", XLR play.
2. **DSP meter:** the bars on the home view move with the blocks as in SPMNH1; Preferences page 2 still has
   "DSP Meter Blocks" and "DSP Meter Paths", and they keep their values over a restart.
3. **No Focus View:** the key that used to switch Home into Focus View does what it does on stock (block selection);
   the screen never goes to the big black view.
4. **Regression:** NAM blocks load and play; real-gear names; Headphones Monitor 4..7; boot time as before.

| Result | Means | Next |
|---|---|---|
| All as above | the meter works without Focus View | DM1 becomes the everyday build |
| Meter missing or wrong | the meter depended on something in the Focus View part | flash SPMNH1 back, report |
| Focus View still opens | the post hook is still active | flash SPMNH1 back, report |
| Freeze or garbled screen | unexpected | footswitches 6 + 12 at power-on, install SPMNH1 |

Risk: **low.** It only leaves out code: one module and its two hooks. The meter module and its hooks are byte for
byte as in SPMNH1, at the same address.

Recovery: SPMNH1 (above), footswitches 6 + 12 at power-on if needed.

Before installing other firmware, stock included: Headphones Monitor back to 1..3.
