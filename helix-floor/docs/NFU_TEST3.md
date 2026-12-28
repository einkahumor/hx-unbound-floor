# NFU3: NAM Full, the Sidechain blocks and Headphones Monitor in one build

Status: **PARTLY PASSED on the unit 2026-12-27: everything but NAM Full, which stays silent.** Cause found and fixed on this branch, not yet built (next: NFU4)

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU3 -o Helix_Floor_ALL_NFU3.hxf
```
Branch full-with-sidechain, c89843f. The web builder's fullest mix with NAM Full: everything ALL7 has, with NAM Full (it brings the NAM store and the Pedal / Lite blocks).

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU3.hxf | 8c72c0b1c4ceb014ff32a8a99979a0ca | build_nfu3.log |
| Recovery | Helix_Floor_ALL_ALL7.hxf | c18a009850b5d0a8942ef6aad70f101a | build_all7.log |
| Recovery, older | Helix_Floor_ALL_ALL6.hxf | fc98a2b5030ea224850ca29d68dc018d | build_all6.log |

Log: every check line of NFU2 and ALL7, plus `full_classes check`; no error. Without the tag the file is the reference `0dd7a7d2`; against that only Entry 0 (the tag) differs.

## What changed

Against NFU2 (NAM Full without ours, passed 2026-12-25 with an empty NAM store) Entries 0, 2, 4 and 5; against ALL7 the same four.
NAM Full's DSP program holds two kinds of addresses that ours move:

| What | Moved by | Now |
|---|---|---|
| Two class words in the kernel (Entry 2 and its copy in Entry 5) | Sidechain: the class table goes from 0x7a612 to 0x853a3 | set to this build's class table |
| DSP 1's render entries: 16 block records, the scratch areas stage.1 to 3 and the slots of NAM Lite's image | Headphones Monitor: five members more, 40 words | `fn1_layout.H4_MOVED`; stage.3 (768 words) lies in block 16's entries, which got one object more (114; stock 212) |

DSP 0's addresses are the same. `full_moved_proof.py`: with Headphones Monitor every changed NAM Full word is a moved address, nothing else.

## Checked offline

- Whole suite: 1,725 passed, 101 skipped (tools or files that are not on this Mac), 0 failed.
- NAM Full's own tests in both layouts; `tests/test_full_with_sidechain.py`; block numbers: none twice; DSP 1: 243 members (245 is the most that started).
- Link channels: SC Listen 2 / 3, Headphones Monitor 26 / 27, NAM Full 44 to 47. Buses and added DSP code: nothing shared.
- **Time on DSP 1, estimate only.** NAM Full needs up to 116,000 of 150,000 cycles a block, and left at least 8.7 % idle on upstream's unit; it stops itself below 3.0 %.
  Ours add at most five ListenOut reads (303 instructions each) and Headphones Monitor's five small members, about 2,100 instructions: 1.4 % at one cycle each, 2.8 % at two.
  So about 6 to 7 % should be left. Only a playing capture shows it.

## Result (2026-12-27, scripted)

| Check | Result |
|---|---|
| Install, tag, presets, favorites, IRs, setlists | PASS, unchanged |
| R and E with Look A, every sidechain block | 44 PASS, 0 FAIL, 1 SKIP (no reference picture given) |
| V Tron, Voice Box by sound | PASS |
| SC Listen Output | 5 of 5 (and off) |
| A2 Lite, Lite 16, Lite 14, Pedal by sound | as on ALL7 (0.05 %, 0.02 %; 2.8 %, 3.6 %, 1.8 % left) |
| **NAM A2 Full, both captures** | **FAIL: silent (-180 dBFS)**, on path 1's and path 2's output |

Not run, as NFU4 replaces this build: every block (`db_look.py`), the knob over all slots, audio, the outside keys, 10 minutes of NAM Full.

**Cause.** The engine is on path 2 as it should be, but NAM Full's loader had switched itself off at the start: its state in memory reads
`AFB_STATE=2 AFB_REASON=4`, "template: magic" (`nam_sound_check.py where`). It reads the built-in Full table from the memory card at a fixed place, sector
0x101ad + 0xa4. The sidechain blocks and Headphones Monitor make the parts of Entry 5 before Blob 0 longer, so in this build the table is at 0x101ce + 0x70.
The build's own check of that place runs before those blocks go in, and passed. It is a fault of our merge, not of upstream's NAM Full.

**Fix.** `full_classes.place_table` sets the loader's address on the finished image, and `full_classes.check` now compares it there. On this build's own file the check
fails; after the step three words of Entry 0 differ (sector, byte, checksum). In the emulator the loader goes off with reason 4 with the old address and loads the
table with the new one (`tests/test_full_with_sidechain.py`). What comes after the loader (the DSP program with its moved addresses) is still untried.

## On the unit

1. Scripted: starts, the tag; presets, favorites, IRs and saved defaults as before the flash.
2. Scripted: `unit_check.py` R and E with `--look`; SC Listen Output; Clear Listen; V Tron and Voice Box by sound; `db_look.py` on every block.
3. Scripted: audio: inputs, outputs, Headphones Monitor 1 to 7, sidechain blocks on outside keys.
4. Scripted: NAM A2 Full, A2 Lite, Lite 16, Lite 14 and Pedal load (silent while the store is empty); NAM Full is refused with a block on path 2.
5. **With a full-size A2 capture in the NAM store (needs the owner's OK: it writes to the Floor's memory card, in the store's own area):** NAM A2 Full plays 10 minutes, no dropout:
   a) alone; b) with Headphones Monitor on Return 3/4; c) with a Hard Gate SC before it and SC Listen on; d) SC Listen Output on 1/4" and XLR; e) one NAM A2 Lite beside it.
6. By hand: the sound of 5; Clear Listen by ear.

| Result | Means | Next |
|---|---|---|
| All pass | one build can hold everything | Sidechain (and Headphones Monitor) into the standard build |
| Doesn't start, or DSP error | a moved address or the memory of DSP 1 | recovery; then SMNLFIVUK5 alone and SMNLFIVUH5 alone |
| 1 to 4 pass, NAM Full silent with a capture | class words or moved scratch areas | the same two halves, with the capture |
| NAM Full drops out only with b, c or d | DSP 1's time | ListenOut shorter, or refuse the combination |

Risk: medium. NAM Full's DSP program runs with moved addresses for the first time; offline it is checked word for word, but never ran. A fault could stop the sound or the start.
Recovery: ALL7 (c18a0098), from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).
