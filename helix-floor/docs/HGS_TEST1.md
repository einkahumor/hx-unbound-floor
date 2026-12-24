# HGS1: Hard Gate Key Stereo (`NAM_KEY_STEREO=1`)

Status: **PARTLY PASSED on the unit 2026-12-16.** Built 2026-12-15; flashed 2026-12-15 22:36–22:54 from the Pi
(Claude, owner asked: "Yes, flash HGS1"): all 5743 steps answered, 17.7 min, unit back as P21; log
`captures/flasher-20261215-223616-flash.log` on the Pi. Owner: everything passes except **Clear Listen** (step 6);
the picker label is too long (step 2, follow-up below). See "Result on the unit". Tag:
`HGS1` (code HGS = Hard Gate Key Stereo; plan [HGK_STEREO_PLAN.md](HGK_STEREO_PLAN.md), approved 2026-12-15:
"Approved, one build, names and 383 and HGS OK").

## Build

SCL1's command plus `NAM_KEY_STEREO=1` and `--tag HGS1`, built in the SCL1 tree (worktree `hx-unbound-floor-sc1`)
with `floor-sidechain` 38efb5b + 2962e07 merged in (local merge commits 619ddc5, a2a9adb).

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 NAM_KEY_STEREO=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_HGS_HGS1.hxf --tag HGS1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_HGS_HGS1.hxf` | `34a2beca46bf88893136c3ca7daa2fed` | `build_hgs1.log` |
| **Recovery** | SCL1 `Helix_Floor_SCL_SCL1.hxf` (passed 2026-12-15) | `5919e327439ac92fd28e32e1736d57a9` | `build_scl1.log` |

The first build attempt stopped in `build_floor2` at `test_assign_guard.py`: three guard tests (hook S, Clear
Listen, the warning) used preset id 383 as "a model not in the table", which it now is. Fixed in 2962e07 (they take
the first id in no row and each got a case with both rows); the code was right, only the tests assumed one model.

Checks that passed (log and offline):
- **The refactor:** with the flag off, the per-model stage rebuilds SCL1 byte for byte (MD5 5919e327).
- **Log vs. SCL1:** the stereo model's lines (composite `0x6001ce`, 14 members, key buffer 2, cost 308; blob 868;
  Table 2 row word 20 `0x10500`; folder 2 items); the Listen table 84 B with both rows, so every guard after it 4 B
  later (all still before Look A's header `0x1008cd00`); the seg0 cave 104 B fuller (one more Table 1 row, Table 2
  row and folder item), so the IR-name title code and the DSP meter sit 0x68 later with their hooks pointing there
  (744 B left); the guard tests' larger case counts; the tag. KernelCheck, simulators, `l6ia_verify` ALL OK
  (twice), `stage_sidechain.py --check` PASS with both models.
- **Against SCL1:** Entries 0, 4, 5 differ; **Entry 2 (DSP code) identical**, everything else identical.
  - Entry 4: the new model; in the stock part only the Dynamics Stereo group's model list (count 228 → 229, list
    moved), as the mono model did for its group in SCL1.
  - Entry 5: Blob 0 with both composites (one header-table move; the mono composite's block 7 words later, same
    members, buffers and init lists), blob 868.
- **model_blob:** no stock-rule breaks; 864 of 864 blobs round-trip.
- **Tests:** floor-sidechain 258 passed, 26 skipped. New: the stereo layout; the stock stereo composite as the spec
  says; the stage with the flag (composite buffers: InputTap → [2], filters [2] → [2], cores [1, 2] / [3, 4],
  member 8 copies [2] → [4], ListenWrite reads [2]; each knob writes both cores, Level both Levels, meter reads the
  left core; mono model, blob and composite unchanged; the guards' table in Entry 0); every Key Listen guard test
  with the flag; Listen table +9 cases with rows 382 / 383 (exclusive across both, ZERO on both).

## What changed (vs. SCL1)

One feature: **Hard Gate Key Stereo** in Dynamics → Sidechain/Key, after Hard Gate Key.

| | Hard Gate Key Stereo |
|---|---|
| Based on | stock Hard Gate Stereo (L + R detector, two gate cores) |
| Knobs | Open, Close, Hold Time, Decay, Level, Key, Low Cut, High Cut, Key Listen (as the mono model) |
| Key | one source for both channels; Self = the stock L + R |
| Preset id / cost | 383 / 308 (stock Hard Gate Stereo 218) |
| Short name | "Hard Gate Key St" (16-byte field) |

No DSP code, no system-graph change; Hard Gate Key and everything else as in SCL1.

## Risk

**Medium.** Data only, but a new 14-member graph: a mistake would most likely show when the block is added (no
sound, noise, or a DSP crash), not at boot; presets without it load as on SCL1. Also moved: the DSP meter's and the
IR-name title's code in the cave (built and checked at their new addresses).

**Recovery:** SCL1 (passed 2026-12-15; or HPD1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline Mode.

## Unit checks

Stereo source into the gate (e.g. USB playback or a stereo block before it), guitar in **Guitar In**, headphones on.

1. Boots; boot screen and Global Settings show `HGS1`. DSP meter (Home view) and SCL1's features as before.
2. Dynamics → Sidechain/Key lists **Hard Gate Key**, then **Hard Gate Key Stereo**; the block shows as stereo.
3. Hard Gate Key Stereo, Key = Self: gates like the stock Hard Gate Stereo with the same settings (both channels
   together). Its knobs: Open, Close, Hold Time, Decay, Level, Key, Low Cut, High Cut, Key Listen.
4. Key = Guitar, then Digital L, on path 1 (DSP A) and on path 2 (DSP B): both channels open and close together
   on the key.
5. Low Cut up / High Cut down: the gate reacts less to lows / highs of the key; the audio itself unchanged.
6. Key Listen On on the stereo block: the key in the headphones (and on the Key Listen Output destination).
   Then Key Listen On on a mono Hard Gate Key: the stereo block's turns Off (and the other way round). Clear Listen
   turns it Off. Save and reload: Off. A snapshot or controller can't turn it On.
7. DSP meter: the stereo block costs more than a stock Hard Gate Stereo.
8. An SCL1 preset with Hard Gate Key loads unchanged; a preset with the stereo block keeps Key and the cuts after
   save, reload and a power-cycle.
9. Set **Headphones Monitor back to 1..3** and **Key Listen Output back to Phones**.

| Result | Means | Next |
|---|---|---|
| All pass | Hard Gate Key Stereo works | next item on the owner's list |
| No boot | not expected (data only); the moved cave code | SCL1; report |
| Model missing or in the wrong place | Entry 0 rows / folder | report |
| Silence or a crash when the block is added | the stereo composite | SCL1; bisect: stereo with Key only (no filters, no Listen) |
| One channel gated, the other not | the key doesn't reach member 8's copy | report |
| Key = Self differs from stock | InputTap writes the sum's buffer | report |
| Listen not exclusive across the two models | the guards' table | report |

## Result on the unit (2026-12-16)

Owner: "All pass except" the two points below. Hard Gate Key Stereo itself works: picker, Key = Self, Key sources on
both paths, the cuts, Listen (exclusive with the mono model, saved Off, snapshots / controllers can't turn it On), the
DSP meter, presets.

| Step | Result |
|---|---|
| 1 Boot, tag, SCL1's features | pass |
| 2 Picker | pass; **follow-up**: "Hard Gate Key Stereo" is too long in the picker (block menu) |
| 3 Key = Self | pass |
| 4 Key = Guitar / Digital L, both paths | pass |
| 5 Low Cut / High Cut | pass |
| 6 Key Listen | pass, **except Action → Clear Listen: doesn't work** |
| 7 DSP meter | pass |
| 8 Presets | pass |
| 9 Headphones Monitor / Key Listen Output reset | done |

**Clear Listen.** It passed on the unit in KL1 (step 9) and KLO1 (step 11) and was not checked in HPD1 or SCL1. Its code
in HGS1 is byte for byte the code in KLO1 and SCL1 (492 B; the Listen table before it grew 4 B, so it sits 4 B later;
its two site patches differ only in that address; FIND unchanged at `0x1008c298`). The owner asked to backtrack and check
that it worked before. Owner's details (2026-12-16): fails with only Hard Gate Key and with only Hard Gate Key Stereo, on
both paths; the Action panel closes; Listen stays On (the "Key Listen On" reminder keeps showing); Clear Listen is
always on page 2, slot 3. The reminder and exclusive Listen work for both models on both paths. Every Key Listen hook
and site is byte for byte the same from KL1 (where step 9 passed) to SCL1; HGS1 has them 4 B later. Owner: flash SCL1
to check it there (backtrack: SCL1, then KLO1, then KL1). Nothing built. SCL1 flashed again 2026-12-16 06:46–07:04 from
the Pi (5742 steps, unit back as P21, `captures/flasher-20261216-064612-flash.log`). **SCL1: Clear Listen works, both
paths** (owner, 2026-12-16), so HGS1 broke it. Between SCL1 and HGS1 every Key Listen hook is the same code, 4 B later;
the one other word that differs is hook W's `keyListenOutput` string index (0x10b2 -> 0x10b4, the stereo model's strings).
Clear Listen reaches the public set call (`0x2813abdc` -> `0x28137944`) with the same arguments in both builds, so in
HGS1 that call doesn't take: it refuses when HelixCore's state isn't 2 (-44 / -307), or its setter `0x2813f3f4`
fails. Exclusive Listen calls that setter directly and works. Snapshots, controllers, HX Edit and pedal edit use the same
public call. Diagnostic build HGS1D ([HGS_TEST1D.md](HGS_TEST1D.md)): **Clear Listen works there** (`CL f1 s0 g0 v0`
in every case, 2026-12-16): HGS1D is HGS1 with only Clear Listen's code changed and the hooks after it 256 B later.
HGS1 flashed again, unchanged, 2026-12-16 17:26–17:45 from the Pi as a control (owner: "flash HGS1"; 5743 steps,
unit back as P21, `captures/flasher-20261216-172631-flash.log`). **HGS1 again: "Key Listen works flawlessly now"**
(owner, 2026-12-16): Clear Listen works, so the morning's failure came with the unit's state in that session, not
with HGS1 (HGS_TEST1D.md). HGS1's result stands as partly passed for the picker label; Clear Listen: passed on the
second install.

**Labels (owner's request).** Picker ("block menu") as stock: **Hard Gate** and **Hard Gate Stereo** (the Sidechain/Key
folder says Key); the block title in the parameter section as now (Hard Gate Key / Hard Gate Key Stereo); and the stock
stereo icon right of the title on the stereo model. Found offline: the title's name and the picker's are one field (the
folder item's name, item + 14, read by `0x28126cac` for the title); the title draws the stereo icon (picture 0x200 /
0x201) only when the block's folder is named "Stereo" (`0x280ac1f0`), and Hard Gate Key Stereo is in Sidechain/Key.
Owner approved HGT1 as one build, to start once Clear Listen is sorted: picker **Hard Gate** / **Hard Gate Stereo**; the panel
title **Hard Gate Key** for both models (the stereo icon marks the stereo one); the stock stereo icon on the stereo model.

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.
