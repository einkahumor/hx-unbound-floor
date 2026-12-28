# NFU5: NFU4 with a Full table that stored captures fit

Status: **flashed 2026-12-28 (second try), checks running; NAM Full plays with both captures**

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
