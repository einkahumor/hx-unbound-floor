# ALL6: every option but NAM Full, with the sidechain blocks' own numbers and V Tron and Voice Box back

Status: **flashed 2026-12-27 from the Pi (18.0 min), starts, tag ALL6; tests running**

## Build

```
build_floor2.py <stock 3.80.0> --mix SPMNLCIVUKBOH5 --tag ALL6 -o Helix_Floor_ALL_ALL6.hxf
```
Branch hx-unbound-for-all, 94464b1.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_ALL6.hxf | fc98a2b5030ea224850ca29d68dc018d | build_all6.log |
| Recovery | Helix_Floor_ALL_NUM3.hxf | 42990cfe92c19eec69be8edc91dfae9d | build_num3.log |

Log: ALL5's PASS lines, with the new numbers and names. `primitive_audit.py`: ALL5's DSP types without `0x449`, no other.
The whole test suite on the branch: 1,716 passed, 0 failed.

## What changed

- Against ALL5: Entries 0, 2 and 4.
  - **Entry 2, new on a unit:** SC Listen's code is in `0x8cd0d..0x8cd3a` (an unused square root and sine), not in `0x449`'s. No other instruction and only
    the two registry rows' process words differ. The proof that nothing else runs that place is static (`LISTEN_FIX_2026-12-25.md`).
  - Entries 0 and 4: block numbers 834 to 865 with saved defaults, "Sidechain" / "SC" (as NUM3, passed), all 107 Legacy effects in the lists.
- Against NUM3 also: Look A, the NAM store, the IR/NAM filter, live look, SC Listen Output, the pedal over USB (as ALL5, passed). New together with the numbers.
- Every stock model's data is the stock file's (HD2_AppDSP1 has SC Listen Output's parameter, as in ALL5).

## On the unit

Before: a full backup; stock settings, a preset without custom blocks (`preflash.py`).

1. Scripted: starts, the question "Choose your screens", Look A; the tag. Presets, favorites, IRs and saved defaults as in the backup.
2. Scripted: `unit_check.py` R and E with `--look`, `HX_NEW_IDS=3`: every sidechain block, SC Listen on every one, exclusive, Clear Listen, Filter > Legacy.
3. Scripted, **the Listen move**: V Tron (452) and Voice Box (451) by sound, bypassed and on; the wahs; 0x46f's delays; SC Listen on every output
   (`listen_out_check.py`); V Tron, Voice Box while SC Listen is on elsewhere (`listen_out_check.py` runs before and after).
4. Scripted: a round of the stock blocks: all load with the file's defaults (`db_look.py`); the stock sound paths (`audio_check.py`).
5. Scripted: the new numbers with Look A: menus, knob pages, a saved default, a favorite, edits, a saved preset.
6. Scripted: the sidechain blocks by sound, flanger, shaper, key cuts, Horizon Drive.
7. By hand, if wanted: a look at the screens; Clear Listen; HX Edit with a sidechain block.

| Result | Means | Next |
|---|---|---|
| All pass | the web builder's fullest build holds, no Legacy effect lost | NAM Full with the sidechain blocks |
| No start, or no sound | the 45 words are used after all, or the numbers clash with the new screens | NUM3 back; bisect: the Listen move alone on NUM3 |
| SC Listen silent or noisy | the moved code | NUM3 back; the simulator's cases against the unit |
| A stock block silent or odd | something runs the 45 words | NUM3 back; find the caller |

Risk: medium. One new thing on the DSP, proven offline only; the rest ran before in ALL5 or NUM3, but not together.
Recovery: NUM3 (42990cfe), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).

## Results, 2026-12-27 (the USB timeouts below are still being repeated)

| Check | Result |
|---|---|
| Presets, favorites, IRs, saved defaults after the flash | as in the backup |
| Unit checks R + E with Look A | 44 PASS, 1 SKIP (no reference picture) |
| V Tron, Voice Box, other Legacy filters; again after SC Listen | 6/6; 2/2 |
| SC Listen on every output | 6/6 |
| Wahs; delays | 13/13; 7/7 |
| Sound paths (`audio_check.py`) | 52/52, no clicks |
| Menus, knob pages, edits, a saved preset | PASS; pictures right |
| Sidechain blocks by sound | 104/112: Mutant Filter 5, Autofilter 1, LA Studio Comp 2; misses of the same kind on ALL5, NUM1 or NUM3 |
| 3-Band Comp; key cuts; flanger | 18/18; 6/6; 18 of 18 done, then the unit didn't answer |

**All 844 blocks (`db_look.py`):** every block that is not a "WithPan" cab (refused, -21, as before) loads. 88 differ from the file, none by a fault of this build:

- 72 in knob 1 only, by less than one display step (Ring Mod 1280 -> 1300 Hz, MM4 Jet Flanger 0.55 -> 0.60), IR blocks by slot. Upstream's IR/NAM filter (letter I,
  since 99a3439) sends every new block's knob 1 a step of 0. Its comment says other blocks don't change; Line 6's step (`0x28122a48` -> `0x28121614`)
  rounds a decimal value to the display step. NUM3, without I, reads the file's values. Fix, not done: settle only IR and NAM blocks (`if_settle`).
- IR blocks start on slot 7, the first with an IR: the filter's purpose.
- Note values read 1/4: stock remembers the last one (`persistent: note`). 584 is the owner's saved default. Loopers have no values to read.

**USB:** the flanger check's connection ended at a tempo write (5 s without an answer, new connections fine 2 s later); the edit check had to read again after 5 of 24 steps,
NUM3 after 0 of 47. Being repeated (`all6_run.sh again`).
