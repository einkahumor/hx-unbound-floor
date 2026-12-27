# PMD: Phones Monitor Digital, digital in for the headphones only (plan)

**Replaced 2026-12-27 by `DIGITAL_INPUT_PLAN.md`** (a setting; the Variax is silent only while it asks for it). Its checks and step 0 still hold.

Status: **plan, 2026-12-24. Nothing built, nothing tested.** For the fork only: it takes the Variax away, so it is not
meant for upstream (owner, 2026-12-24).

Step 2 (reading the stock firmware) is done, 2026-12-24: `DIGITAL_IO_MODELS.md`. Files named with a branch are not on `main`. `DIGITAL_IO.md` is on `floor-unit-checks-usb`, local, not pushed.

## Goal

Stereo AES from a mixer into the Floor over 15 m, heard **only** in the headphones, mixed with the Floor's own sound.
The mixer stays clock master.

## Decisions (owner, 2026-12-24)

1. Digital in is not used for Headphones Monitor or Key as long as the Variax is part of Multi.
2. While digital in is used for monitoring, no path input, Return block, FX Loop block or Key can use it.
3. PMD does this by making digital in phones-only for the whole build. The Variax doesn't work on such a build.
4. AES all the way, if the Floor takes it. No powered converter box.
5. PMD stays in the fork.

## Why the build we have isn't enough

`NAM_PHONES_DIGITAL=1` (branch `floor-phones-monitor`, `PHONES_DIGITAL_PLAN.md`; in HPD1 and every build up to CE1) adds
Headphones Monitor 8..11 and leaves the rest of digital in as in stock:

- **One digital receiver** serves S/PDIF in and the Variax jack. The path input picks: Multi, Variax or Variax Mags
  switch it to the jack, S/PDIF switches it back. Other inputs leave it as it is.
- **It is muted from power-on** until one of those four has been selected. With only Guitar in use, 8..11 are silent.
- **Multi = Guitar + Aux + Variax** (Line 6's 3.80 manuals), and Multi is the usual input. With it on any path, 8..11 and
  Key = Digital L / R should go silent. Our additions have no check for that.
- On the Variax jack instead, Multi would put the monitor feed into the guitar path.

Digital In on 8..11 has **never been checked on the unit** (owner, 2026-12-24). HPD1's "All pass" doesn't cover it.

## Design: silence, not hiding

Every other reader of digital in gives zeros. The entries stay in the menus. Hiding them wouldn't be enough: a saved
preset or an editor can still select them.

| Where digital in is read | PMD |
|---|---|
| The receiver switch (M4) | always the same side; the path input no longer changes it |
| Path input S/PDIF, both paths | zeros |
| Path input Variax, Variax Mags, both paths | zeros |
| Path input Multi | Guitar + Aux; follows from the row above, Multi uses the same reader |
| Return and FX Loop blocks | nothing to do: they offer Return 1..4, singly or in pairs |
| Key 8, 9, 18, 19 (Digital L / R, Variax, Variax Mags) | zeros; the entries stay, since presets store Key as a number |
| Re-amp Src, USB 7 / 8 (settings 160, 161) on Variax or Variax Mags | zeros |
| Tuner, meters, anything else | nothing to do: none reads it |
| **Headphones Monitor 8..11** | **the only reader** |

Digital *out* is not touched. A preset whose only input is S/PDIF or Variax is silent on a PMD build. The feed has no
level control of its own: set it at the mixer.

### The build counts the readers

The stage lists every member of both DSPs' graphs, and every place in our own code, that reads digital in or the Variax
channels. If anything but the two headphone receives is left, the build stops. That is what "only the headphones" rests
on, not the table above.

### One option, two values

| | `NAM_PHONES_DIGITAL=spdif` | `NAM_PHONES_DIGITAL=vdi` |
|---|---|---|
| Jack | S/PDIF in | Variax jack |
| Cable end at the Floor | passive 110 to 75 ohm transformer with a 10 dB pad, XLR to BNC, then BNC to RCA | XLR to RJ-45 |
| Receiver held on (command 4) | 0 | 1 |
| Headphone receives (members 199 / 200) | link channels 34 / 35, as now | the same: both pairs carry the receiver's audio |
| Known | the input converts 44.1 to 96 kHz cleanly (measured with the Floor's own output) | same receiver and converters (read, not tested) |

The old value `1` is refused with a pointer to this file, so the version that isn't exclusive can't be built by accident.
Everything else is the same for both: the values differ in one constant. **Step 0 picks the value.**

## What changes in the firmware

How sure: **C** = in our code, **R** = read in the stock firmware (`DIGITAL_IO_MODELS.md`), not tested.

| Part | Change | Sure |
|---|---|---|
| Entry 0, the switch | in the path input function `0x28118c88`, the branch at `0x28118cf6` becomes unconditional, so every input type unmutes the receiver and sends the same command 4; for `spdif` its value at `0x28118d10` goes from 1 to 0, for `vdi` it stays 1 | R; all 17 input types reach this branch |
| Entry 5, the readers | 14 records get type `0x238e` (stock "Silence"): `0x600002` members 12, 25, 34, 36; `0x600011` 2, 12, 18, 20; `0x6001c7` 2, 12, 18, 20; `0x6001c8` 6, 9 | R |
| Entry 5, must stay | DSP0 members 132, 134 (S/PDIF pair to DSP1): they feed the headphones. 145, 147 (Variax pair) have no listener left | R |
| InputTap (`input_tap.py`) | indexes 8, 9, 18, 19 go to its existing "16 zeros" exit | C |
| `stage_phones_menu.py` | nothing, `DIG_CH` = 34 / 35 for both values | C |

- **InputTap fits.** Dropping the S/PDIF and Variax ranges and adding a test for 8 and 9 assembles to 31 of 38 and 18 of 21
  instructions (today 38 and 18). Assembled only, not simulated. `simulate()` must expect zeros for the four indexes.
- **Silencing a graph member:** word 6 (type) = `0x238e`, words 11 (init count) and 13 (DM size) = 0. It writes 16 zeros
  every block, in the same record size and with less memory.
- **LT and Rack:** the same graph edits; the switch is at `0x2811f83e` / `0x2811f858` and `0x2811cc10` / `0x2811cc56`.
- **Not touched:** the bootloader, the DSP kernels, Entry 1.

## Steps

Each step ends with a result. Builds and flashes only on the owner's word.

**0. Does the Variax jack pass audio with no guitar?** No build, any firmware on the unit.

- Cable: XLR female 2 to RJ-45 pin 5, 3 to pin 4, 1 to pin 1. Pins 2, 3, 6, 7, 8 open.
- **Measure the jack first.** Pin 2 should carry about +7 V; one forum post has the power on pin 4. Nothing gets connected
  if there is a steady voltage on 4 or 5.
- From the Floor's own AES output (Digital Output = AES/EBU) into its Variax jack. One path USB 3/4 to Digital, the other
  Variax to USB 5/6, then Variax Mags. A different tone left and right.
- Then the same from the mixer over the 15 m, which adds the part that matters: a source on its own clock.

| Result | Then |
|---|---|
| Both tones clean, both sources | `vdi` |
| Nothing, or only noise | level or pinout (the firmware needs no answer from a guitar): `spdif` with the passive adapter |
| Clean from the Floor, not from the mixer | not expected, the jack has the same converters as S/PDIF: look at the cable and level first |

**1. Check what was read**, on CE1 with the S/PDIF loop, Headphones Monitor 11:

| Do | Expected |
|---|---|
| Power-cycle, both path inputs Guitar | silent (receiver muted) |
| Path 1 to S/PDIF, then back to Guitar | Digital In is there and stays, left on left, right on right |
| Path 1 to Multi | silent |
| Path 1 to Guitar | still silent |

Anything else: the receiver works differently from what was read, and this plan has to change before anything is built.

**2. Read the stock firmware.** Done: the table above and `DIGITAL_IO_MODELS.md`.

**3. Build PMD1** = the last build that passed + PMD, on its own branch off the fork's build tree. The checks below.

**4. Test PMD1 on the unit**, below.

**5. The mixer over 15 m**, on its own clock, for an hour: clicks, level, delay.

## Checks in the build

- Stock bytes and records checked before every change, as in the other stages.
- The reader count.
- Without `NAM_PHONES_DIGITAL`: byte-identical to today's build.
- With it: only Entries 0, 4 and 5 differ from the same build without it, plus InputTap's code when Sidechain is in.
- Headphones Monitor 1..7 write the same ports as now (already asserted).
- InputTap simulated on both DSPs with all 20 indexes.
- Tests with deliberate mistakes: one reader left in, the receiver switch left as in stock, a receive on the wrong channel.
  Each must stop the build.

## Checks on the unit

The leak test is the point of this build. Tones on digital in, nothing else playing, Headphones Monitor 11.

| Set | Must be silent (below -75 dBFS) |
|---|---|
| Path 1, then path 2: every input type, Multi first | 1/4", XLR, Sends, Digital out, USB 1..8 |
| Re-amp Src on each of its values | USB 7 / 8 |
| Hard Gate Key: all 20 Keys, both paths | the gate stays shut on 8, 9, 18, 19 |
| Headphones Monitor 1..7 | the headphones |

And:

1. The headphones have the feed with **every** path input type, and changing preset or input doesn't interrupt it.
2. Multi: Guitar and Aux as before.
3. A preset saved with S/PDIF or Variax as input loads and is silent.
4. Nothing plugged in: no noise on 8..11.
5. Power-cycle on 11: still there.

`audio_check.py` (branch `floor-unit-checks`) already has the tones, the limits and the S/PDIF loop; the leak table is new
cases in `audio_cases.py`. With `vdi`, the loop goes from the AES output to the jack.

Before installing a build without 8..11: Headphones Monitor back to 1..3.

## Risk

**Low to medium.** Small data changes and one changed branch in the main processor's code; no new members. What is left
unknown is electrical (step 0). Recovery: the last build that passed; footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.

## Where it lives

- `main` stays a copy of upstream's; pull requests branch from there.
- PMD and other features that won't go upstream go on a long-lived branch of the fork (`bound`, proposed, not made yet),
  each behind its own option.
- Sidechain and Headphones Monitor, if offered upstream, go without digital in.

## Open questions

1. How much delay does digital in add? Not measured. It matters for monitoring.
2. Does the S/PDIF input accept the mixer's AES stream? It is a professional format on a consumer input: probably, not
   tested.
3. Key = Digital L / R in builds **without** PMD: leave as it is, silence it there too, or hide it? By decision 1 it
   shouldn't be used there.
