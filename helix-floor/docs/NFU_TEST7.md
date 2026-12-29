# NFU7: the builder for all models with upstream's #128 (pictures of the inputs and outputs)

Status: **PASSED on the unit 2026-12-29 (scripted; the by-hand steps by script too, the owner's look and ear on screenshots and a recording: open)**

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU7 -o Helix_Floor_ALL_NFU7.hxf
```
Branch hx-unbound-for-all, e477b55f (upstream's main ffe6d0d5). Without the tag: 54bcd944, the page's reference build for this mix.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU7.hxf | `d614976cb48d0fbbae15658993551269` | build_nfu7.log |
| Recovery | Helix_Floor_ALL_NFD2.hxf | `94bd7121f85efc23679723bffad13706` | build_nfd2.log |

Log: 36 check lines, as NFD2 and NFU6; `model_sum` 0x5bfb3633 (captures in the store stay valid).

## What changed

- Against NFU6 (the full checks): Entry 0 is 56 bytes longer (#128); Entry 2 4 bytes and Entry 5 56 bytes: NAM Full's limit of 122,000 cycles (the dropout fix, #129).
- Against NFD2 (on the Floor): the same Entry 0 change; NFD2's test code for the cause of a dropout is gone (Entries 2 and 5, 101 bytes each).
- Models, graphs, Sidechain's DSP code: the same.

## On the unit

1. Scripted: suite R with the tag, presets against the backup, NAM Full and a Lite by sound, Listen and Clear Listen, the pictures (Focus View on for the check only).
2. By hand (the owner): the look of the pictures, Clear Listen by ear.

Not again: the 38 blocks, the outputs, the 45 minutes without a dropout (the limit is NFD2's).

| Result | Means | Next |
|---|---|---|
| All pass | the page's builds with #128 run on a Floor | the page, the testers' drafts |
| A picture is wrong or missing | io_art.py's place or the choice's number | against upstream's own build |

Risk: low. Recovery: NFD2 from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).

## Result, 2026-12-29

Flashed from the Pi 08:12 to 08:36 UTC (owner: yes). Checks (`nfu7_run.sh`): 7 minutes.

| Check | Result |
|---|---|
| Suite R with the tag | pass |
| Presets, favorites, IRs, setlists; the 7 captures | the same as before |
| NAM Full (captures 3 and 4), A2 Lite 1 | 0.0000 % off NFU6's recordings |
| The pictures (`io_pictures_check.py`), Look A | 17 of 17 inputs, 12 of 12 outputs (None left out), and one wheel step: the right drawing each time |
| SC Listen Output | 6 of 6 |
| Listen and Clear Listen, exclusive, path 2 | pass (run a second time: the script's list of checks was incomplete) |

Not tried: row B's own input and output, path 2's, the pictures in Line 6's own screens (Default).

The by-hand steps, done by script on the owner's word (`aes_pink_check.py`: pink noise from the WING over AES into the Variax jack):

| Check | Result |
|---|---|
| Listen On, then Clear Listen from the Action menu, one recording | phones, XLR, 1/4" and USB 1/2 the same before and after: every octave band within 0.01 dB |
| NAM Full (capture 3) for 60 s on Multi | no silent stretch of 10 ms or more; -12.0 dBFS from noise at -24.0 |

NAM Full takes path 2 for itself: the Floor sets path 2's input to None and writes "Used by NAM Full" there.
