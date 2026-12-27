# ALL7: ALL6 with the IR/NAM filter's fix

Status: **built 2026-12-27, not flashed**

## Build

```
build_floor2.py <stock 3.80.0> --mix SPMNLCIVUKBOH5 --tag ALL7 -o Helix_Floor_ALL_ALL7.hxf
```
Branch hx-unbound-for-all, 4ceecd5 (merge of `fix/ir-filter-first-knob`, 4c81b56).

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_ALL7.hxf | c18a009850b5d0a8942ef6aad70f101a | build_all7.log |
| Recovery | Helix_Floor_ALL_ALL6.hxf | fc98a2b5030ea224850ca29d68dc018d | build_all6.log |

Log: ALL6's 28 check lines, no error.

## What changed

Against ALL6 only Entry 0: 261 bytes, all in the filter module at `0x1f0a0`, the tag's digit in two places, and the header's checksum. Same length.
A step of 0 on a knob puts the old value back, so a new block keeps its first knob's exact default (ALL_TEST6.md, "All 844 blocks").

## On the unit

1. Scripted: starts, the tag; presets, favorites, IRs and saved defaults as before the flash.
2. Scripted, **the fix**: `db_look.py` on every block: the 70 blocks ALL6 rounded read the file's value; IR blocks still start on the first slot with an IR (7).
3. Scripted: `unit_check.py` R and E with `--look`; Clear Listen; V Tron and Voice Box by sound.
4. Scripted: an IR block's knob turned both ways, and past the ends: only slots with an IR (the turn's direction is worked out in another way now).
5. **Does an install reset Headphones Monitor?** 158 set to 2 (1/4") after `preflash.py apply`, read on the first start before anything writes it. 1 = an install resets
   it; 2 = it survives. Put back to 1 (Multi) afterwards.

| Result | Means | Next |
|---|---|---|
| All pass | the fix holds | its PR, on the owner's word; the page's tested mark back |
| New blocks still rounded | the settle takes another way | read the step's caller again |
| An IR knob stuck or one-way | the direction change | ALL6 back |

Risk: low. One small module, same size, same place.
Recovery: ALL6 (fc98a2b5), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).
