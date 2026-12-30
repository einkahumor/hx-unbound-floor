# NFU8: NFU7 with upstream's #130 (the metronome's options)

Status: **PASSED on the unit 2026-12-30 (scripted); open: metronome mode opened with a foot, and the click by ear**

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU8 -o Helix_Floor_ALL_NFU8.hxf
```
Branch hx-unbound-for-all, 4ad38ca8 (upstream's main 7dbaa30b). Python 3.12 (3.9 stops at `zip(strict=True)` in more_ids.py). Without the tag: the page's reference
for this mix, `fe466869`.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU8.hxf | `a7b9bf94ba6e493c5949a9bfccc4b645` | build_nfu8.log |
| Recovery | Helix_Floor_ALL_NFU7.hxf | `d614976cb48d0fbbae15658993551269` | build_nfu7.log |

Log: 36 check lines, as NFU7; `model_sum` 0x5bfb3633 (captures in the store stay valid). On the finished file: `test_metro_preset.py` 84 passed
(`METRO_BUILT_HXF`; all factory presets saved, loaded and sent, with and without values of their own).

## What changed

Against NFU7 Entry 0 only (same length); Entries 1 to 15 are the same, so no DSP code, model or graph changed.

- FS11 is the metronome's default switch (it was FS5). A switch picked by hand stays, but FS5 picked by hand reads as the default.
- Start Click, Per Preset (both Off by default).
- Six hooks in stock's preset load and save, there with the metronome Off too.

## On the unit

1. Scripted (`nfu8_run.sh`): suite R with the tag, presets against the backup, NAM Full and a Lite by sound, the pictures of #128, the metronome
   (`metronome_check.py`: the switch, start and stop, beats, Start Click, Per Preset, nothing saved), SC Listen Output, Listen and Clear Listen.
2. By hand (the owner): FS11 with a foot, and the click by ear.

| Result | Means | Next |
|---|---|---|
| All pass | the page's Floor builds with #130 run on a Floor | the page's "tested" mark for this mix |
| Presets differ from the backup | the hooks in load and save | back to NFU7, the backup restored |
| Only the metronome fails | its module, not the rest | against upstream's own build |

Risk: low to medium. The main program only, but #130's hooks run at every preset load and save; the presets are backed up. Recovery: NFU7 from the Pi; else
footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).

## Result, 2026-12-30

Flashed from the Pi 13:23 to 13:43 UTC (owner: yes). Checks (`nfu8_run.sh`): 9 minutes.

| Check | Result |
|---|---|
| Suite R with the tag | pass |
| Presets, favorites, IRs, setlists; the 7 captures | the same as before, also after the preset test below |
| NAM Full (captures 3 and 4), A2 Lite 1 | play |
| The pictures (`io_pictures_check.py`) | all right |
| SC Listen Output; Listen and Clear Listen, exclusive, path 2 | pass |
| `metronome_check.py preset`: a preset's own beats written, saved with a block, loaded, kept with the metronome off, taken out | 11 of 11; the scratch preset back byte for byte |
| `metronome_check.py foot`: the mode, start and stop, Start Click | **not run yet: needs a foot on FS11** |

The first run of the metronome's check failed ("the mode did not open"). That was the check: the mode opens only for a press from the Floor's own
footswitch scan (`metro_mode.c`, `SCAN_LO`), not for one from MIDI or the mirror's input command; the same in NFU7.
