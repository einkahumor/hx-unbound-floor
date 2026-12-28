# NFU4: NFU3 with NAM Full's table address set

Status: **PARTLY PASSED on the unit 2026-12-28 (flashed 2026-12-27): everything but NAM Full, which stays silent.** Cause found and fixed on this branch
(b5a61b6c), not built (next: NFU5)

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU4 -o Helix_Floor_ALL_NFU4.hxf
```
Branch full-with-sidechain, c9744ff3.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU4.hxf | 2a1d17eee65686605524f4d9a5282291 | build_nfu4.log |
| Recovery | Helix_Floor_ALL_ALL7.hxf | c18a009850b5d0a8942ef6aad70f101a | build_all7.log |

Log: the same check lines as NFU3; `full_classes check` now names the table's place too.

## What changed

Against NFU3 only Entry 0, five words: NAM Full's loader reads its built-in table at sector 0x101ce + 0x70 of the memory card (was 0x101ad + 0xa4), the tag
twice, the checksum. Why: NFU_TEST3.md, Result.

## Result (2026-12-27 / 28, scripted; `nfu4_run.sh` on the Pi)

| Check | Result |
|---|---|
| Install (17.8 min, 5821 steps), tag, suite R | PASS |
| Presets, favorites, IRs, setlists, before / after the flash / after the tests | the same. The one saved default (584) too; an empty record has another number in each build (ALL7 803, NFU3 and NFU4 797) |
| R and E with Look A, every sidechain block | 44 PASS, 0 FAIL, 1 SKIP (no reference pictures given) |
| **NAM A2 Full, both captures** | **FAIL: silent (-180 dBFS)**, three runs |
| A2 Lite, Lite 16, Lite 14, Pedal by sound | play |
| The knob over all NAM and IR numbers | 30 of 30 |
| V Tron, Voice Box by sound; Clear Listen | PASS |
| SC Listen Output | the routing is right in every step; Phones too quiet, see below |
| Every block (`db_look.py`) | as ALL7; new are only NAM A2 Full and Pedal, which start on the first number they have a capture in (the filter), and the hidden 517 |
| Audio | PASS: 37 of 52 as run; the other 15 only for the headphone knob, see below. 0 xruns, 0 dropped sessions |
| Sidechain blocks on outside keys | 105 of 112. Mutant Filter 2 and Autofilter 1: Aux's noise (`--twins`: 8 of 8). LA Studio Comp 2: the known mono key side, as on ALL6. Optical Comp stereo 1, 1.3 dB on the left; run again 1.6 dB on the right instead, and the level without a key moves as much: scatter |
| Stock stereo 3-Band Comp | PASS: left - right 0.0 dB in every octave (stock: up to +22 dB) |
| Stock stereo Horizon Drive | PASS: Gate Range the same left and right (stock: up to 9.4 dB apart) |

**Phones.** The headphone volume knob was almost all the way down (owner, 2026-12-28). Against ALL6 every source on Phones, in every step, is down by the same
amount: 28.4 dB left, 27.9 dB right. The same sources are on the same side at the same levels to each other, so routing and Headphones Monitor are right, and the 15
fail only the check's lowest level.

**Cause of the silence.** The loader is on now (`AFB_STATE=1`), but keeps the built-in table: `HAVE=0x100, AFB_REASON=0x202`, the capture's checksum. A stored capture
brings its own values and one sum over the whole 13,495-word table, addresses included. Headphones Monitor moves 226 address words, so the sum of a capture made for the
released table is off by the same amount every time (0xffff08e3 with both of the owner's captures). A fault of our merge, not of upstream's NAM Full.

**Fix (b5a61b6c).** A spare word of the table (the end of an unused range) takes up the difference, so the sum is the released builds' again and stored captures fit
as they are. `full_classes.check_table` refuses an image whose table has another sum; NFU4 fails it. Both captures load in the emulator
(`tests/test_full_with_sidechain.py` with `HX_FULL_CAPTURES`). Not tried on the unit.

## On the unit

1. Scripted: starts, the tag; presets, favorites, IRs as before the flash; the captures in the NAM store.
2. Scripted: `nam_sound_check.py where 383:3`: the loader on (AFB_STATE 1, HAVE 3), and where NAM Full's sound leaves the Floor.
3. Scripted: both Full captures by sound against the calculated ones, and the Lite blocks, Pedal; the knob over all store numbers.
4. Scripted: R and E with Look A, SC Listen Output, V Tron, Voice Box; every block (`db_look.py`); audio; the outside keys.
5. NAM A2 Full 10 minutes, no dropout: a) alone; b) with Headphones Monitor on Return 3/4; c) with a Hard Gate SC before it and SC Listen on;
   d) SC Listen Output on 1/4" and XLR; e) one NAM A2 Lite beside it.
6. By hand: the sound of 5; Clear Listen by ear.

| Result | Means | Next |
|---|---|---|
| All pass | one build can hold everything | Sidechain (and Headphones Monitor) into the standard build |
| Loader on, Full silent | the DSP program's moved addresses | SMNLFIVUK5 and SMNLFIVUH5, each alone, with the capture |
| Loader off | its reason (AFB_REASON, nam_afb.REASONS) says why | |
| Full drops out only with b, c or d | DSP 1's time | ListenOut shorter, or refuse the combination |

Risk: medium. NAM Full's DSP program runs with moved addresses for the first time, now with a capture. A fault could stop the sound, or the start.
Recovery: ALL7 (c18a0098), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).
