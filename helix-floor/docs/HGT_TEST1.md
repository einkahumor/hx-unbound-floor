# HGT1: Hard Gate Key names, title and stereo icon (`NAM_KEY_TITLE=1`)

Status: **built 2026-12-16 (rebuilt the same day with the folder named Sidechain); flashed 2026-12-16 22:21–22:39
from the Pi** (owner: "Connected to the Pi, HX Edit closed, flash HGT1"; probe P21 OK first): all 5743 steps answered,
17.7 min, unit back as P21; log `captures/flasher-20261216-222055-flash.log` on the Pi. **PASSED on the unit
2026-12-16** (owner: "All HGT1 checks pass"): steps 1–9 all pass. Tag `HGT1` (code HGT = Hard Gate Key Title). Owner's request with HGS1's
result ([HGS_TEST1.md](HGS_TEST1.md), 2026-12-16): picker names as stock, "Hard Gate" and "Hard Gate Stereo"; the
parameter-section title "Hard Gate Key" for both models; the stock stereo icon on the stereo one. Approved as one
build 2026-12-16 ("When Clear Listen is sorted, build HGT1 as one build yes"); Clear Listen sorted the same day
(HGS1 installed again: "Key Listen works flawlessly now", [HGS_TEST1D.md](HGS_TEST1D.md)). Before flashing, the owner
asked about a fifth Dynamics folder (Sidechain Mono / Sidechain Stereo): the stock folder tables are 4 wide per
category and Dynamics' 4 are taken, so instead (owner, 2026-12-16): "Yes, rename it to Sidechain and rebuild HGT1".

## Build

HGS1's command plus `NAM_KEY_TITLE=1` and `--tag HGT1`, in the SCL1 / HGS1 tree (worktree `hx-unbound-floor-sc1`)
with `floor-sidechain` 27951b5 + 43a9166 merged in (local merges 5e33380, cc4cd89).

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 NAM_KEY_STEREO=1 NAM_KEY_TITLE=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_HGT_HGT1.hxf --tag HGT1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_HGT_HGT1.hxf` | `ecabe763f12d8178338a7d2e6066f660` | `build_hgt1.log` |
| **Recovery** | HGS1 `Helix_Floor_HGS_HGS1.hxf` (on the unit; everything but the names passed, Clear Listen on its second install) | `34a2beca46bf88893136c3ca7daa2fed` | `build_hgs1.log` |

The first HGT1 (MD5 `e2825cdf`, folder still "Sidechain/Key") was never flashed; the rebuild differs from it only in
the folder's name (26 bytes at `0x28134652`, Dynamics' 4th folder), in Entry 0 and the log.

Checks that passed:
- **Log vs. HGS1:** only the new line `Key title (hooks T + C): 164 B at 0x1001fd18; title 0x280ac1b2 -> 0x1001fd18
  ('Hard Gate Key' for preset ids [382, 383]), stereo icon 0x280ac1f0 -> 0x1001fd40 (preset ids [383] -> 0x280ac54e)`,
  the seg0 cave 164 B fuller (580 B left), the tag, the new test (`Key title: 18 cases PASS`) and the Clear Listen
  test's 33 cases (HGS1D's, its code unchanged with the flag off), and the new folder name 'Sidechain'. Every guard test PASS, both `l6ia_verify` ALL OK,
  `stage_sidechain.py --check` PASS.
- **Against HGS1:** Entries 1–15 identical (so the model DB, Entry 4 names, model blobs and DSP code are HGS1's).
  Entry 0: the two Sidechain/Key folder items' names ("Hard Gate Key" -> "Hard Gate", "Hard Gate Key Stereo" ->
  "Hard Gate Stereo"; model, preset id and flags unchanged); 164 B appended to the seg0 cave; the two 10-byte sites;
  the two tag strings; Dynamics' 4th folder name "Sidechain/Key" -> "Sidechain". Local SRAM after segment 1 (the Key Listen code) byte for byte HGS1's. Nothing else.
- **Tests:** floor-sidechain with the stock image (`HX_FLOOR_HXF`): every test passes (firmware map OK with the new
  flag; the web builder's source list has the new module).

## What changed (vs. HGS1)

- **Picker:** Dynamics' 4th folder is named **Sidechain** (was Sidechain/Key) and lists **Hard Gate** and
  **Hard Gate Stereo**.
- **Title** (`key_title_arm.py`, hook T at `0x280ac1b2`): the parameter section's title reads **Hard Gate Key** for
  both models. Every other block gets the name the stock code read, as before.
- **Stereo icon** (hook C at `0x280ac1f0`): Hard Gate Key Stereo gets the stock stereo icon right of its title
  (picture 0x200 / 0x201, the same call as stock Hard Gate Stereo). Every other block goes through the stock check
  (folder named "Stereo").
- Unchanged: model names in presets (Entry 4), the 16-character short names ("Hard Gate Key" / "Hard Gate Key St"),
  preset ids 382 / 383. Presets from HGS1 load as they are.

The title code also reads the folder item's name in two other places (`0x280b0eae`, `0x280bc13c`, not identified
on the screen yet): wherever they show, the name now reads "Hard Gate" / "Hard Gate Stereo".

## On the unit

1. Boots; boot screen and Global Settings show `HGT1`.
2. **Picker:** add a block: Dynamics shows Mono, Stereo, Legacy, **Sidechain**; Sidechain lists **Hard Gate** and
   **Hard Gate Stereo**, not cut off.
3. **Title, mono:** Hard Gate on path 1, select it: the parameter section's title reads **Hard Gate Key**, no icon.
4. **Title, stereo:** Hard Gate Stereo from Sidechain: title **Hard Gate Key** with the **stereo icon** right of
   it. Compare with stock Hard Gate Stereo (Dynamics -> Stereo -> Hard Gate): same icon, same place.
5. **Other blocks' titles unchanged:** stock Hard Gate (mono: no icon; stereo: its icon), an amp, a NAM block (shows
   its IR name as before), an IR block, a Legacy block (its icon), a dual (Amp+Cab) block.
6. **Anywhere else the name shows:** if any other screen shows the model's name (footswitch labels use the short
   name, "Hard Gate Key" / "Hard Gate Key St"), note what it says.
7. **Presets:** a preset saved on HGS1 with both models loads; both titles and the icon as in 3 and 4.
8. **HGS1's features still there:** Key sources on both paths, Low Cut / High Cut, Key Listen (exclusive, the
   reminder) and **ACTION -> page 2 -> Clear Listen with each model, on both paths** ("Key Listen Off" for a second,
   Listen Off, the reminder stops), the DSP meter.
9. Headphones Monitor back to 1..3 and Key Listen Output back to Phones.

| Result | Means | Next |
|---|---|---|
| All as above | HGT1 passed | owner decides what's next (roadmap: 2 control emulation) |
| Picker names wrong or cut | the folder items | read the items back from the build |
| Title wrong on one of ours | hook T | the title path that model takes (sites 0x280ac676 / 67c / 6b0 / 7a2) |
| No icon on the stereo model | hook C | the icon path (0x280ac54e) for a Sidechain/Key block |
| Another block's title or icon changed | a hook disturbs the stock path | flash HGS1 back; bisect T vs. C |
| Clear Listen fails | as on HGS1's first install | note the setup; try once after a power cycle; HGS1D-style diagnostic if it stays |

**Risk: low to medium.** The title code runs every time a block is selected, for every block; both hooks pass any other
block through the stock instructions (18 interpreter cases), and their sites are 10 stock bytes nothing jumps into. A
mistake would show on the title of every block, not only ours.

**Recovery:** HGS1 (`34a2beca`). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline
Mode, or from the Pi.

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.

## Result on the unit (2026-12-16)

Owner: "All HGT1 checks pass." Steps 1–9 pass: picker (Dynamics -> Sidechain: Hard Gate, Hard Gate Stereo), titles
"Hard Gate Key" for both, the stereo icon on the stereo model, other blocks' titles and icons unchanged, presets, and
HGS1's features including Clear Listen with each model on both paths.
