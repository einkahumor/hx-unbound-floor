# Helix Floor Global Settings, read off the pedal's screen (for Fretwire's `FLOOR_SETTINGS`)

Evidence for fretwire PR #41: each setting's label, options or range, and default, **seen on the Floor's own
screen** (screen mirror) with the value **read back over USB** (op 24) beside every screenshot.

- **Build:** HX Unbound **CE1** (custom build of stock 3.80.0, MD5 a53d3756). Global Settings menus and limits are
  stock code; the build adds Key Listen Output, DSP Meter Blocks / Paths and Headphones Monitor options 4..7, which
  are left out below.
- **Date:** 2026-12-18. **Tool:** `helix-floor/floor/auto/gs_grab.py` from the Pi (screen mirror, button / knob
  emulation, op 24 / 25), no HX Edit.
- **How:** one knob count, then op 24 of all ids 0..400: the id that changed is the column's id. Default = what the
  screen and op 24 show after **pressing that knob** (the firmware's own reset). Options: from the bottom, one knob
  count at a time to the end (the value stops changing; no setting wrapped). Numbers: 31-count turns to each end, one
  count from the default for the step. Every value written back (op 25) and checked; all 298 ids matched the backup
  taken before the run.
- **Files** (`helix-floor/captures/gsg/`, local): `labels/` the 11 pages; `step4/` 162 screenshots named
  `<id>_<value>[_default|_step|_min|_max|_orig].png`, `grabs.jsonl` (one line per screenshot: id, value read
  back, png, page, column, build, time), `results.jsonl` (one line per setting), `ops.jsonl` (every op 24 / 25 for the
  stepped ids, keys as strings as in `captures/floor_globals_*.jsonl`).

`=` means the screen shows exactly what Fretwire's table says (casing and spacing included).

## Stepped on the unit (27 settings)

| id | label on screen | page | options (value = screen text) or range | default (knob press) |
|---|---|---|---|---|
| 25 | = LED Ring Brightness | Displays 1/1, knob 1 | false = Off/Bright, true = Dim/Bright (=) | true (Dim/Bright) |
| 26 | = Tap Tempo LED | Displays, knob 2 | false = Off, true = On (=) | true (On) |
| 102 | = Pedal Position Display | Displays, knob 3 | 0 Temporary, 1 Persistent (=) | 0 |
| 126 | = Tempo BPM Display | Displays, knob 4 | 0 Temporary, 1 Persistent (=) | 0 |
| 73 | = Snapshot Edits | Preferences 1/2, knob 1 | 0 Recall, 1 Discard (=) | 0 |
| 65 | = Tap Tempo Pitch | Preferences 1, knob 2 | false = Authentic, true = Transparent (=) | false |
| 27 | = Preset Numbering | Preferences 1, knob 3 | false = 01A-32D, true = 000-127 (=) | false (01A-32D) |
| 103 | = Snapshot Reselect | Preferences 1, knob 4 | 0 Reload, 1 Toggle Prev (=) | 0 |
| 104 | = Joystick Encoder | Preferences 1, knob 5 | 0 Model, 1 Selection (=) | 0 |
| 127 | = Auto Impedance | Preferences 2/2, knob 1 | 0 First Block, 1 First Enabled (=) | **1** (First Enabled) |
| 136 | = Link Dual Cabs | Preferences 2, knob 2 | 0 Off, 1 On (=) | 0 |
| 9 | = MIDI Base Channel | MIDI/Tempo 1/2, knob 1 | 0..15 = "1".."16", 16 = Omni (=) | 0 ("1") |
| 10 | = MIDI Thru | MIDI/Tempo 1, knob 2 | false = Off, true = On (=) | false |
| 13 | = Receive MIDI Clock | MIDI/Tempo 1, knob 3 | 0 Off, 1 MIDI, 2 USB, 3 Auto (=) | 3 (Auto) |
| 76 | = Send MIDI Clock | MIDI/Tempo 1, knob 4 | 0 Off, 1 MIDI, 2 USB, 3 MIDI+USB (=) | 0 |
| 14 | = Tempo Select | MIDI/Tempo 1, knob 5 | 0 Per Snapshot, 1 Per Preset, 2 Global (=) | 1 (Per Preset) |
| **16** | = Global BPM | MIDI/Tempo 1, knob 6 | number, shown `120.0` (one decimal, no unit), step 0.1, **min 20.0, max 240.0** | 120.0 |
| 12 | = MIDI PC Receive | MIDI/Tempo 2/2, knob 2 | 0 Off, 1 MIDI, 2 USB, 3 MIDI+USB (=) | 3 |
| 77 | = MIDI PC Send | MIDI/Tempo 2, knob 3 | 0 Off, 1 MIDI, 2 USB, 3 MIDI+USB (=) | 3 |
| 79 | = Duplicate PC Send | MIDI/Tempo 2, knob 4 | false = Off, true = On (=) | false |
| 135 | = Snapshot CC Send | MIDI/Tempo 2, knob 5 | 0 Off, 1 On (=) | 0 |
| 68 | = EXP 1 Polarity | EXP Pedals 1/1, knob 1 | 0 Normal, 1 Inverted (=) | 0 |
| 69 | = EXP 2 Polarity | EXP Pedals, knob 2 | 0 Normal, 1 Inverted (=) | 0 |
| 70 | = EXP 3 Polarity | EXP Pedals, knob 3 | 0 Normal, 1 Inverted (=) | 0 |
| 66 | = EXP 1 Pedal Position | EXP Pedals, knob 4 | 0 Per Snapshot, 1 Per Preset, 2 Global (=) | 1 |
| 71 | = EXP 2 Pedal Position | EXP Pedals, knob 5 | 0 Per Snapshot, 1 Per Preset, 2 Global (=) | 1 |
| 72 | = EXP 3 Pedal Position | EXP Pedals, knob 6 | 0 Per Snapshot, 1 Per Preset, 2 Global (=) | 1 |

Findings for the table:

1. **Global BPM is id 16 on the Floor, not 15.** Turning its knob changes id 16 (120.0 -> 120.1); id 15 doesn't
   change. Both 15 and 16 **refuse op 25** (status 255, error -3), the only refused writes in the run; Global BPM
   was put back with the knob. Every other id above accepted op 25 and the screen redrew at once.
2. **Preset Spillover (128, Preferences 1, knob 6) not stepped:** turning its knob puts a green **OK** box over the
   value (a confirmation) and no id changes until it is pressed; turning back removes it. Label `=`, current value
   shows `Off`. Needs the owner's word to press OK (then put back with op 25).
3. Auto Impedance's knob-press default is 1 (First Enabled), though this unit had 0.

## Labels only (not stepped: Ins/Outs and Footswitches change what the outputs, USB or footswitches do)

Read off `labels/`; ids by Fretwire's names, **not yet confirmed by a knob step** on this unit.

| page | knob 1 | knob 2 | knob 3 | knob 4 | knob 5 | knob 6 |
|---|---|---|---|---|---|---|
| Ins/Outs 1/4 | Guitar In Pad (31) `Off` | Mic In 48V Phantom (8) `Off` | Mic In Gain (32) `0 dB` | Mic In Low Cut (150) `Off` | USB In 1/2 Destination (159) `Multi` | USB In 1/2 Trim (153) `0.0dB` |
| Ins/Outs 2/4 | 1/4" Outputs (0) `Line` | XLR Outputs (1) `Line` | Send/Return 1 (2) `Instrument` | Send/Return 2 (3) | Send/Return 3 (4) | Send/Return 4 (5) |
| Ins/Outs 3/4 | Re-amp Src (USB 7) (160) `Guitar` | Re-amp Src (USB 8) (161) `Mic` | Volume Knob Controls (156) `Multi` | Headphones Monitor (158) `Multi` | *Key Listen Output (this build)* | Digital Output (6) `S/PDIF` |
| Ins/Outs 4/4 | Digital Out Level (164) `0.0dB` | Sample Rate (7) `48 kHz` | | | | |
| Preferences 2/2 | | | *DSP Meter Blocks (this build)* | *DSP Meter Paths (this build)* | | |
| MIDI/Tempo 2/2 | MIDI Over USB (11) `On` | | | | | |
| Footswitches 1/1 | Stomp Select (17) `Touch` | Preset Mode Switches (18) `8 Presets` | Stomp Mode Switches (19) `10 Switches` | Snapshot Mode Switches (67) `Auto Return` | Up/Down Switches (20) `Banks` | Swap Up/Down (117) `Off` |

Every one of the 54 stock labels matches Fretwire's name exactly (`=`). Fretwire's 54 menu settings plus the build's
three make the 57 on screen.

Still to do (owner's word per setting): Ins/Outs, Footswitches, MIDI Over USB, Preset Spillover's OK.
