# SC1: Hard Gate Key in Dynamics → Sidechain/Key (`NAM_SIDECHAIN=1`)

Status: **built 2026-12-14; flashed 2026-12-14 11:38–11:57 from the Pi (Claude, at the owner's request): all 5741 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261214-113857-flash.log` on the Pi. Unit checks: ALL PASSED 2026-12-14 (owner).** Tag: `SC1` (code SC =
Sidechain/Key blocks; [SIDECHAIN.md](SIDECHAIN.md)).

## Build

DM1's command plus `NAM_SIDECHAIN=1` and `--tag SC1`, built from the DM1 tree:
- `floor-phones-monitor` (cddaf54) + `floor-build-tag` (3a41505), merged as for DM1;
- plus `floor-sidechain` (b3e7d90), as a local merge commit 7e002e5 in worktree `hx-unbound-floor-sc1`.

Pillow came from a scratch `pip --target` folder on `PYTHONPATH`. `NAM_NAMES` and `NAM_SPLASH` were given as
absolute paths.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_SC_SC1.hxf --tag SC1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_SC_SC1.hxf` | `90e58f27e05cb50d78303c21a1e5b3ea` | `build_sc1.log` |
| **Recovery** | DM1 `Helix_Floor_SPMNH-noFV_DM1.hxf` (passed 2026-12-13) | `15f1b398f0e3214f6824bef5ce495a32` | `build_dm1.log` |

Files and logs are in `~/Code/floor-builds`.

Checks that passed (log):
- **Sidechain stage:**
  - InputTap 38 + 18 instructions; registry row `0x2000d8`;
  - Entry 2 has 4,280 bytes to spare;
  - simulator PASS: at most 315 instructions a call, Self 3;
  - composite `0x6001cd`; model 867 on blob 867.
- **stage_main:** Table 1 row (preset id 382, cost 140), Table 2 row, folder 'Sidechain/Key' = subcategory 3 of
  category 3; the read-back passed. The seg0 cave has 848 bytes left (DM1's mix with the NAM Pedal).
- **The rest as in DM1:** `phones-menu: PASS`; build tag `'Firmware' -> 'SC1'`; `l6ia_verify` ALL OK; guard
  tests PASS; DSP_OPT 24 groups.
- **After DSP_OPT and the splash:** `stage_sidechain.py --check` PASS. InputTap's code and row are as built, and
  the simulator ran again on the final Entry 2.
- **Against DM1:** only Entries 0, 2, 4, 5 differ.
  - Entry 0 is 104 bytes longer: one Table 1 row, one Table 2 row and one folder item. The tag also differs.
  - Entry 1 is stock, as in DM1.

## What changed (vs. DM1)

One feature: **Dynamics → Sidechain/Key → Hard Gate Key** (Hard Gate + Key: Self, Guitar, Aux, Mic, Return 1..4,
S/PDIF L/R, USB 1..8, Variax, Variax Mags). The stock Hard Gate and everything else are as in DM1.

## Risk

- **Never run on a unit:** InputTap's code, the new composite and the new model.
- **What nam-lite proved for these pieces:**
  - The model blob recipe ran on the unit in nam-lite (GK3 Key list, GK11 member table).
  - The int input → member pid 1 pattern is stock (Path 2 input's link channel).
- **What is new:**
  - InputTap was only checked in the simulator against the stock readers. That the DSP0 readers can be called
    from inside a block is inferred, not seen.
  - A new model, folder and preset id.
- **If it fails:**
  - Boot or browser trouble would most likely show up as a stop at the splash, or a missing or wrong folder.
  - Audio trouble shows only when the block is used.

**Recovery:** DM1. Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline Mode with
DM1 or the stock file. Before flashing other firmware, set Headphones Monitor back to 1..3.

## Unit checks (all passed 2026-12-14)

1. Boots; boot screen and Global Settings show `SC1`. DSP meter, Headphones Monitor 4..7 and names work as in DM1.
2. Dynamics shows a 4th folder, **Sidechain/Key**, with **Hard Gate Key**. Stock Hard Gate is still in Mono.
3. Add Hard Gate Key. Knobs: Open, Close, Hold, Decay, Level, Key. Key lists Self .. Variax Mags.
4. **Key = Self:** behaves like Hard Gate with the same settings.
5. **Key = Guitar / Aux / Mic / Return n / USB n:** the gate opens and closes on that input, not on the
   block's own input. Check on path 1 (DSP0) and on path 2 (DSP1).
6. Save a preset with Key = Return 2, power-cycle, reload: Key is still Return 2.
7. DSP meter: the block costs about as much as Hard Gate.

Result (owner, 2026-12-14): **checks 1–7 all PASSED.** DSP cost: every slot on DSP0 filled with the stock Hard
Gate and every slot on DSP1 with Hard Gate Key; the meter showed 1 for each block, 8 in total on each DSP, so
Hard Gate Key costs the same as Hard Gate.
