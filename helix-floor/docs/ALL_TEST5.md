# ALL5: the first build on upstream's base a3dd4c2, every option but NAM Full

Status: **PASSED on the unit 2026-12-26** (scripted; flashed 14:18 to 14:37 UTC from the Pi; no look by hand yet). On the unit now.

| Check | Result |
|---|---|
| Start, Look A chosen at the question, tag | OK |
| Suites R and E (`--look`, every feature expected) | all PASS |
| Audio, S/PDIF and USB ways | 52/52; the 4 Digital In values (8 to 11) are left out on purpose; nothing dropped, no xruns |
| Key blocks | 78/88 at first. LA Studio mono with one key side (2): known, half the key's level. 3-Band Comp mono (3): judged without `--split`; with it 17/18, one borderline band as on earlier builds. Mutant Filter (4): the noise moves it; five longer takes PASS. Adriatic (1): one tone in 20 does not open it, stock's neither (`--opens 20`) |
| Key cuts, flanger key | 6/6, 20/20 |
| Transient Shaper key | 10/16, the same six as on DFK2 and SDK1 |
| Wahs, delays, Horizon Drive | 13/13, 7/7, OK |
| Model menus (3-0, 5-2, 6-0, 6-1, 9-3) | pictures right |

## Build

```
build_floor2.py <stock 3.80.0> --mix SPMNLCIVUKBOH5 --tag ALL5 -o Helix_Floor_ALL_ALL5.hxf
```
Branch hx-unbound-for-all, 61bedb6.

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_ALL5.hxf | 2ea1ac70c641c59c335e950f10fc70ed | build_all5.log |
| Recovery | Helix_Floor_ALL_SDK1.hxf | 18141c3d... | build_sdk1.log |

Log: SDK1's PASS lines plus Key Listen Output's own. `primitive_audit.py`: the same DSP types as SDK1 and ALL4, no other.

## What changed

- Against SDK1: Entries 0, 2, 4 and 5. Upstream's #114, #117, #118 (settings Interface, Pictures, Model Names on the Floor), and the
  options SDK1 did not have: the new screens, the NAM store, the IR/NAM filter, live look, Key Listen Output, pedal over USB.
- Against ALL4: upstream's base, the other blocks with a key (letter B), the stereo Horizon Drive fix.

## On the unit

1. First start: the question "Choose your screens" (knob 1 Default, knob 6 Look A). Tag on the boot screen and in Global Settings.
2. Scripted: `unit_check.py` suites R and E (`--look` with Look A).
3. Scripted: Global Settings > Unbound has Interface, Pictures, Model Names; Default / Real changes the names of stock models and
   of key blocks at once; back to Default.
4. Scripted: hard gate with a key, a few of the other key blocks, key cuts, pedal over USB.
5. Scripted: `audio_check.py` (inputs, outputs, phones 1..7, Key Listen Output), wahs, Horizon Drive on both sides, stall and click.
6. By hand, if wanted: a look at the new screens; Clear Listen.

| Result | Means | Next |
|---|---|---|
| All pass | the new base holds with every option | NAM Full + fixes on the new base (SMNLFIVU) |
| No start, or the question comes back at every start | the settings or the boot hooks clash | SDK1 back; bisect without L, then without K B O H |
| Names or key blocks wrong | our merge of the names | fix stage_sidechain.real_names / key_title_arm |
| Sound faults | DSP side of the merge | SDK1 back; compare with ALL4 |

Risk: medium. A new base with many changes at once; every option but B and the new settings ran before in ALL4, B in SDK1.
Recovery: SDK1 (18141c3d), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).
