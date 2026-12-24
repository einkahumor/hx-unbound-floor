# SPMNH1: every builder page option except New Screens

Status: **built 2026-12-11; flashed 2026-12-12 15:42–16:00 from the Pi (Claude, at the owner's request), after [RGN1](RGN_TEST1.md) passed: all 5740 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261212-154212-flash.log` on the Pi. Unit checks: all PASSED (owner, 2026-12-13). Step 2 of 2. Flashed again 2026-12-13 20:52–21:11 after the Focus View grid tests (FG1–FG5, parked); boot checks PASSED (owner, 2026-12-13).** Tag: `SPMNH1` (naming: [BUILD_TAG.md](BUILD_TAG.md)).

The builder page's mix **S P M N H** (boot screen, NAM Pedal + Lite blocks, DSP meter + Focus View, real-gear
names, Headphones Monitor 4..7), without L (New Screens), built by hand with `build_floor2.py` plus `--tag`.

## Build

The builder page's `BASE_ENV` + the S, P, M, N, H toggles + `NAM_DSP_OPT=1` (as test 1). Pillow comes from a
scratch `pip --target` folder on `PYTHONPATH` (the boot-screen stage needs it; it isn't in the venv).

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 NAM_FOCUS_VIEW=1 NAM_EMMC_ART=1 \
NAM_NAMES=helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=helix-floor/floor/splash/unbound_boot.png \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_SPMNH_SPMNH1.hxf --tag SPMNH1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_SPMNH_SPMNH1.hxf` | `68f5e6fb4aa905947d672109d9ceca76` | `build_spmnh1.log` |
| Untagged (check only) | `Helix_Floor_SPMNH_REF.hxf` | `f3b58a63d425b7574828cf717168c02f` | `build_spmnh_ref.log` |
| **Recovery** | RGN1 `Helix_Floor_PMNH_RGN1.hxf` (step 1; PHM2 `dcd4dc2f…` if RGN1 hasn't passed) | `d8c9a38fbdb423a6e75051568db396b4` | |

Files and logs in `~/Code/floor-builds`.

Checks that passed:
- The untagged build equals the builder page's `REFERENCE["SPMNH"]` (`f3b58a63…`) byte for byte.
- Logs: `phones-menu: PASS`; build tag `'Firmware' -> 'SPMNH1'`; real names 533 Table 2 rows / 751 browser items;
  `l6ia_verify` ALL OK; `test_arm_guards.py` and `test_ir_title.py` PASS; DSP_OPT 24 groups; splash image 372
  800x350 in place; `Done` and `MD5` lines. No KernelCheck (`NAM_DIAG=1`, as in every builder page build).
- `model_blob.py`: no rule breaks; `blob 2: round trip differs` (phones-menu map nodes) and blobs 863..866 skipped
  (the added NAM / pedal / Lite models), 861 of 862: as in test 1.
- `ediff.py` against the untagged build: only Entry 0. Against test 1 (`c6105927`, passed): only Entry 0 (names,
  tag) and Entry 9 (the boot screen image).

## What changed (vs. RGN1, step 1)

One feature (the build was split in two for the one-feature rule, 2026-12-11):
- **S, boot screen:** Entry 9, image 372 replaced in place. Untagged PMNH vs. untagged SPMNH: only Entry 9 differs;
  against RGN1, Entry 0 differs only by the tag.

The boot screen ran on the unit before in an older builder page build (SPMN `c4cdd52b`, play-tested 2026-11-29).
The rest (P, M, N, H, DSP_OPT) is RGN1's.

## On the unit (the owner installs)

Before: Headphones Monitor to 1..3 on the installed build; back up presets; headphone level at minimum.

1. **Boot:** the HX Unbound boot picture, grey **SPMNH1**, then the normal screen.
2. **Global Settings:** "SPMNH1 Firmware 3.80.0-7d01f5e".
3. **Names:** the model browser and the block names show real-gear names (e.g. amps by maker); presets load and
   play as before.
4. **NAM:** NAM A2 Lite, NAM Pedal and NAM Lite blocks load and play; DSP meter and Focus View work.
5. **Headphones Monitor:** the 7 values with their names; 1..3 stock, 4..6 + Return 3/4, 7 Return 3/4 only.
6. **General:** USB playback, Master Volume, FX loops, DSP load as before.
7. **Before installing anything else:** Headphones Monitor back to 1..3.

| Result | Means | Next |
|---|---|---|
| All steps pass | the full mix without L works | mark `TESTED["SPMNH"]` on the builder page |
| Boot picture wrong, rest fine | Entry 9 / stage_splash | recovery, report |
| Names garbled, rest fine | Entry 0 names | recovery, report |
| Doesn't boot | unexpected (only Entry 9 and the tag differ from RGN1) | footswitches 6 + 12, recovery RGN1 |

**Risk: low.** Against RGN1 only the boot picture (Entry 9) and the tag text differ, and the picture ran on the
unit before.

**Recovery:** RGN1 (`d8c9a38f…`), or PHM2 (`dcd4dc2f…`). If the unit doesn't boot: hold footswitches **6 + 12** at
power-on, then Line 6 Updater in Offline Mode with the recovery build or stock 3.80.0.

**Before installing other firmware: Headphones Monitor back to 1..3.**
