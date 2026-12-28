# NFU5: NFU4 with a Full table that stored captures fit

Status: **PARTLY PASSED on the unit 2026-12-28 (scripted): NAM Full plays both captures exactly, with everything else working beside it, but goes silent for
0.5 s now and then.** Whether upstream's build does it too: UPF1 (branch upstream-tagged). By hand: open

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU5 -o Helix_Floor_ALL_NFU5.hxf
```
Branch full-with-sidechain, b5a61b6c.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU5.hxf | fac3a1f3e66252815c8dfc48dee9fe09 | build_nfu5.log |
| Recovery | Helix_Floor_ALL_ALL7.hxf | c18a009850b5d0a8942ef6aad70f101a | build_all7.log |

Log: the same check lines as NFU4; `full_classes check` now ends "its sum fits the stored captures PASS". `model_sum` is 0x5bfb3633, the released builds'
(NFU4: 0x5bfa3f16). `tests/test_full_with_sidechain.py` with both of the owner's captures: pass.

## What changed

Against NFU4 six words, Entries 0 and 5 only: NAM Full's built-in table has a spare word that makes its sum the released builds' (that word, the sum), the loader's
own checksum of the table, the tag twice, the image's checksum. Why: NFU_TEST4.md, Result.

## On the unit

Before the flash: `preflash.py apply`, a backup. All scripted, `nfu5_run.sh` on the Pi:

1. `first`: starts, the tag; presets, favorites, IRs as before; the captures in the store; both Full captures and the small NAM blocks by sound (against the
   calculated ones, on the Mac); R and E with Look A; V Tron, Voice Box; SC Listen Output.
2. `long` (`nam_long.py`): NAM A2 Full 10 minutes each: a) alone; b) with Headphones Monitor on Return 3/4 too; c) with a Hard Gate SC and SC Listen on;
   d) the same with SC Listen Output on 1/4", then on XLR; e) with a NAM A2 Lite beside it.
3. `rest`: the knob over all numbers, every block, audio, the outside keys, 3-Band Comp and Horizon Drive, the backup again.
4. By hand (the owner): the sound of NAM Full; Clear Listen by ear.

The headphone volume knob is almost all the way down (owner, 2026-12-28): the audio and SC Listen Output checks will find Phones about 28 dB too quiet, as on NFU4.

| Result | Means | Next |
|---|---|---|
| All pass | one build can hold everything | Sidechain (and Headphones Monitor) into the standard build |
| Loader has the capture (HAVE 3), Full silent or wrong | the DSP program's moved addresses | SMNLFIVUK5 and SMNLFIVUH5, each alone, with the capture |
| Loader refuses it | its reason (AFB_REASON, nam_afb.REASONS) says why | |
| Full drops out only with b, c or d | DSP 1's time | ListenOut shorter, or refuse the combination |

Risk: medium. NAM Full's DSP program runs with moved addresses and a capture for the first time. A fault could stop the sound, or the start.
Recovery: ALL7 (c18a0098), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).

## Result, 2026-12-28

Flash: a first try (01:50 UTC) stopped at setup `aa000002` with nothing written; power off and on, second try good (02:34). Tag, suite R: pass.

| Check | Result |
|---|---|
| Presets, favorites, IRs, setlists, before / after the flash / after all tests | the same |
| NAM Full by sound, JCM800 (3) and Boss SD-1 (4), also with Headphones Monitor on 4 | 0.000 % off the calculated sound |
| Lite 1 / 2, Lite 16, Lite 14, Pedal | as on ALL7 |
| R + E | 44 PASS, 1 SKIP (no reference picture) |
| SC Listen Output | 6 of 6 |
| V Tron, Voice Box; slots 30 of 30; 3-Band Comp, Horizon Drive | pass |
| Blocks' values | 779 of 799, as NFU4 |
| Audio | 52 of 52 (the 15 Phones cases with the volume knob up again) |
| Key blocks | 103 of 112, then 849 to 853 again 24 of 24, 838 to 843 longer 8 of 8; 834 with a key on one side only is the known one (it hears the mean) |

**NAM Full's dropouts** (`nam_long.py`, `nam_margin.sh`): every round of a looped signal against the one before. Between the dropouts it is exact. Each is 0.49 to
0.50 s of silence, then right again after 0.55 to 0.60 s: the length of NAM Full's own protections (DSP 1's missed deadline, fn1_layout.py HOLD_BLOCKS; DSP 0's
frame flood, fn2_layout.py FLOOD_HOLD). The release build has no reader for the counters that say which.

| Set-up | Minutes | Dropouts |
|---|---|---|
| Path 1 on USB 3/4, alone (10 of them with Headphones Monitor on 4) | 45 | 0 |
| with a NAM A2 Lite behind it | 10 | 0 |
| with a Hard Gate SC, SC Listen on Phones / 1/4" / XLR | 30 / 30 / 30 | 4 / 7 / 4 |
| Both paths on Multi, alone | 30 | 4 |
| the same, a stock Hard Gate behind it | 15 | 6 |
| the same, Global EQ on | 15 | 0 |

They come in bunches (0 to 6 a run), so a clean run proves little.

**Path 2's output on None** is no fault of NAM Full's (`nam_path2_none.py`): it plays with it. But a preset with path 1's or path 2's output on None loses its
blocks when it is written back over USB or saved and loaded, a stock Gain too (`save_path2_none.py`; HDF1 already did, 2026-12-25). **Stock 3.80.0
does the same** (path 2, 2026-12-28 09:34 UTC). The Floor's own output list
has no None, HX Edit's files have it as value 0.
