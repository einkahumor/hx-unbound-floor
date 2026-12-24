# RGN1: real-gear names (step 1 of 2 towards SPMNH)

Status: **built 2026-12-11; flashed 2026-12-12 00:25–00:43 from the Pi (Claude, at the owner's request): all 5740 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261212-002518-flash.log` on the Pi. Unit checks: all PASSED (owner, 2026-12-12).** Attempt 1 (2026-12-11 22:51) stopped before writing: no reply to setup `aa000002`, USB write timeout (frame log `captures/flasher-20261211-225110-flash.log`). The unit had just re-enumerated at 22:50:03 and audio capture was active. The owner power-cycled it at 22:56, and attempt 2 ran with audio idle.

One feature on top of PHM2 (passed on the unit 2026-12-11): the builder page's **N** option, the real-gear names.
Mix **P M N H** + `NAM_DSP_OPT=1`. Step 2 is [SPMNH_TEST1.md](SPMNH_TEST1.md), which adds only the boot screen.

## Build

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 NAM_FOCUS_VIEW=1 NAM_EMMC_ART=1 \
NAM_NAMES=helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_PMNH_RGN1.hxf --tag RGN1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_PMNH_RGN1.hxf` | `d8c9a38fbdb423a6e75051568db396b4` | `build_rgn1.log` |
| Untagged (check only) | `Helix_Floor_PMNH_REF.hxf` | `6fbf6a0390c20d0874f51a31cf0a8106` | `build_pmnh_ref.log` |
| **Recovery** | PHM2 `Helix_Floor_PM_DSPOPT_PHONES_PHM2.hxf` (passed 2026-12-11) | `dcd4dc2f840771d723f5c263ce2bf6e2` | |

Files and logs in `~/Code/floor-builds`.

Checks that passed:
- The untagged build equals the builder page's `REFERENCE["PMNH"]` (`6fbf6a03…`) byte for byte.
- Logs: real names 533 Table 2 rows / 751 browser items; `phones-menu: PASS`; build tag `'Firmware' -> 'RGN1'`;
  `l6ia_verify` ALL OK; `test_arm_guards.py` and `test_ir_title.py` PASS; DSP_OPT 24 groups. No KernelCheck
  (`NAM_DIAG=1`, as in every builder page build).
- `model_blob.py`: no rule breaks; as in test 1 (blob 2 round trip differs, 861 of 862).
- `ediff.py` against PHM2: **only Entry 0** (the names and the tag). Untagged PMNH vs. untagged SPMNH: only Entry 9,
  so step 2 adds the boot picture and nothing else.

## What changed (vs. PHM2)

Only the real-gear names, in Entry 0: model names in Table 2 and the model browser. Ran on the unit before in an
older builder page build (SPMN `c4cdd52b`, play-tested 2026-11-29). Entries 1..15 are PHM2's.

## On the unit (the owner installs)

Before: back up presets. Headphones Monitor can stay on any of 1..7 (PHM2 has the feature too).

1. **Boot:** grey **RGN1**, then the normal screen. Global Settings: "RGN1 Firmware 3.80.0-7d01f5e".
2. **Names:** the model browser and the block names show the real-gear names; text not cut off or garbled.
3. **Presets:** load and play as before; HX Edit (if used) shows the same blocks.
4. **The rest as PHM2:** NAM / Pedal / Lite blocks, DSP meter, Focus View, Headphones Monitor 1..7.

| Result | Means | Next |
|---|---|---|
| All pass | the names work in this build | step 2: SPMNH1 (boot screen) |
| Names garbled / missing | Entry 0 names | recovery PHM2, report |
| Doesn't boot | unexpected (only Entry 0 differs) | footswitches 6 + 12, recovery PHM2 |

**Risk: low.** Only Entry 0 differs from a passed build, and the names ran on the unit before.

**Recovery:** PHM2 (`dcd4dc2f…`). If the unit doesn't boot: hold footswitches **6 + 12** at power-on, then Line 6
Updater in Offline Mode with PHM2 or stock 3.80.0.

**Before installing other firmware: Headphones Monitor back to 1..3** (any build without the feature, stock included).
