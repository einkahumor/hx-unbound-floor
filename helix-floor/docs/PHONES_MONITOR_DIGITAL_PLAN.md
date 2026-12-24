# PMD: Phones Monitor Digital, digital in for the headphones only (plan)

Status: **plan, 2026-12-24. Nothing built, nothing tested.** For the fork only: it takes the Variax away, so it is not
meant for upstream (owner, 2026-12-24).

Files named with a branch are not on `main`. `DIGITAL_IO.md` is on `floor-unit-checks-usb`, local, not pushed.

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
  switch it to the jack, S/PDIF switches it back.
- **Multi = Guitar + Aux + Variax** (Line 6's 3.80 manuals), and Multi is the usual input. With it on any path, 8..11 and
  Key = Digital L / R should go silent. Stock doesn't let you combine the two; our additions have no such check.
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
| Path input Multi | Guitar + Aux; follows from the row above if Multi uses the same readers (step 2) |
| Return and FX Loop blocks | nothing to do: they offer Return 1..4, singly or in pairs |
| Key 8, 9, 18, 19 (Digital L / R, Variax, Variax Mags) | zeros; the entries stay, since presets store Key as a number |
| Re-amp Src, USB 7 / 8 (settings 160, 161) on Variax or Variax Mags | zeros |
| Tuner, meters, anything else | found by the count below |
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
| Headphone receives (members 199 / 200) | link channels 34 / 35, as now | link channels 30 / 31 |
| Known | the input converts 44.1 to 96 kHz cleanly (measured with the Floor's own output) | nothing measured |

The old value `1` is refused with a pointer to this file, so the version that isn't exclusive can't be built by accident.
Everything else is the same for both. **Step 0 picks the value.**

## What changes in the firmware

How sure: **C** = in our code, **R** = read in the stock firmware by an earlier session (`DIGITAL_IO.md`), **?** = open.

| Part | Change | Sure |
|---|---|---|
| Entry 0 (M4) | `0x28118cea` sends command 4 (through `0x10009388`) to the digital I/O chip: 1 for input types 1, 4, 5 (Multi, Variax, Variax Mags), 0 for 13 (S/PDIF). Make it a constant | R; other senders of command 4: ? |
| Entry 5, DSP0 | the path-input selector `0x600002` reads Variax ch 0 (member 12) and ch 1 (member 25); its S/PDIF readers and the second input composite `0x600011`: to find | R / ? |
| Entry 5, DSP1 | the selector `0x6001c7` receives link channels 30 (member 2) and 31 (member 12); its S/PDIF receives (34 / 35): to find | R / ? |
| InputTap (`input_tap.py`) | indexes 8, 9, 18, 19 go to its existing "16 zeros" exit | C |
| `stage_phones_menu.py` | `DIG_CH` = 34 / 35 or 30 / 31 | C |
| Re-amp Src | which members feed USB 7 / 8, and whether they share the selector's readers | ? |

- **InputTap fits.** Dropping the S/PDIF and Variax ranges and adding a test for 8 and 9 assembles to 31 of 38 and 18 of 21
  instructions (today 38 and 18). Assembled only, not simulated. `simulate()` must expect zeros for the four indexes.
- **Silencing a graph member** (step 2 decides how): the record and its memory keep their size, and the output buffer must
  be written with zeros in every block. A reader that is only switched off would leave old samples in its buffer.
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
| Nothing, or only noise | the chip wants a guitar's answer: `spdif` with the passive adapter |
| Clean from the Floor, not from the mixer | the jack doesn't convert the rate: `spdif` |

**1. Check what we believe about Multi**, on CE1 with the S/PDIF loop. Headphones Monitor 11, both path inputs Guitar: is
Digital In there, left on left, right on right? Then path 1 to Multi: does it go silent? If it doesn't, the receiver works
differently from what was read, and this plan has to change before anything is built.

**2. Read the stock firmware** (needs the stock file, no unit): every reader of S/PDIF and Variax in both graphs; every
sender of command 4, at boot too; whether Multi shares its readers with Variax; Re-amp Src; the tuner; how to write zeros
within the same record and memory sizes. Result: the reader list in this file.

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

**Low to medium.** Small data changes and one changed branch in the main processor's code; no new members. The unknowns are
in step 2. Recovery: the last build that passed; footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.

## Where it lives

- `main` stays a copy of upstream's; pull requests branch from there.
- PMD and other features that won't go upstream go on a long-lived branch of the fork (`bound`, proposed, not made yet),
  each behind its own option.
- Sidechain and Headphones Monitor, if offered upstream, go without digital in.

## Open questions

1. How much delay does digital in add? Not measured. It matters for monitoring.
2. Does S/PDIF audio also turn up on the Variax channels, or the other way round? With every reader but the headphones
   silent it can't leak, but it decides how strict the count has to be.
3. Does the S/PDIF input accept the mixer's AES stream? It is a professional format on a consumer input: probably, not
   tested.
4. Key = Digital L / R in builds **without** PMD: leave as it is, silence it there too, or hide it? By decision 1 it
   shouldn't be used there.
