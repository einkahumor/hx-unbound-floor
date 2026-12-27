# NFU4: NFU3 with NAM Full's table address set

Status: **built 2026-12-27, not flashed**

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
