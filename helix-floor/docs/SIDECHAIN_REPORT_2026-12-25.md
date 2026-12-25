# Sidechain blocks: where we are, 2026-12-25

Branch `claude/pensive-wright-en0ye8`. Covers 2026-12-24 evening to 2026-12-25, about 10:30 UTC.
"Offline" = checked on the computer with the stock firmware file. "On the Floor" = checked on the unit by the other session.

## In short

- **13 effects have a sidechain key, each mono and stereo: 26 blocks.** Before this only Hard Gate had one.
- **Five of them passed on the Floor:** Hard Gate, Noise Gate, Deluxe Comp, Autoswell, Horizon Gate.
- The three filters work on the Floor, but their Low Cut wasn't fully off at Off. The fix is waiting to be flashed.
- Rochester, Kinky, LA Studio, Red Squeeze and 3-Band Comp are offline only so far.
- 22 Legacy effects gave up their numbers.
- **Work on more dynamics blocks has stopped here,** as you asked.

## The blocks and their numbers

The number is what a preset uses to name the block. 9,000 DSP units = one path.

| Block (real gear) | Numbers: mono, stereo | Legacy effects replaced | DSP units mono (stock) | DSP units stereo (stock) | Status |
|---|---|---|---|---|---|
| Hard Gate | 382, 383 | none, were free | 250 (115) | 353 (218) | **passed** |
| Noise Gate | 381, 605 | none, were free | 285 (150) | 325 (190) | **passed** |
| Deluxe Comp | 435, 436 | Vetta Comp, Vetta Juice | 320 (175) | 497 (297) | **passed** |
| Autoswell | 415, 416 | Blue Comp, Blue Comp Treb | 325 (180) | 415 (215) | **passed** |
| Horizon Gate | 430, 433 | Red Comp, Tube Comp | 445 (300) | 700 (500) | **passed** |
| Mutant Filter (Mu-Tron III) | 449, 450 | Tron Down, Tron Up | 324 (179) | 463 (263) | key works; cut fix to test |
| Mystery Filter (Korg A3) | 442, 443 | Q Filter, Seeker | 326 (181) | 461 (261) | key works; cut fix to test |
| Autofilter | 451, 452 | Voice Box, V Tron | 425 (280) | 625 (425) | key works; cut fix to test |
| Rochester Comp (Ashly CLX-52) | 420, 421 | Colordrive, Facial Fuzz | 595 (450) | 1100 (900) | offline |
| Kinky Comp (Xotic SP Comp) | 418, 419 | Buzz Saw, Classic Dist | 680 (535) | 1210 (1010) | offline |
| LA Studio Comp (LA-2A) | 422, 423 | Fuzz Pi, Heavy Dist | 723 (578) | 1280 (1080) | offline |
| Red Squeeze (Dyna Comp) | 424, 425 | Jet Fuzz, Jumbo Fuzz | 1042 (897) | 1423 (1223) | offline |
| 3-Band Comp | 426, 427 | L6 Distortion, L6 Drive | 765 (400) | 1440 (800) | offline |

- The filters are in Filter > Sidechain, all others in Dynamics > Sidechain.
- In the other session's builds Hard Gate Stereo is 518.
- A preset that uses a replaced Legacy effect opens with the new block in its place. None of your 10 named presets uses one of these
  numbers, but 426 and 427 are not scanned yet, and presets called "New Preset" were not opened.

## How the key works in all of them

- **Knobs:** the stock ones, then Key, Low Cut, High Cut, Key Listen.
- **Key list:** Self, Guitar, Aux, Mic, Return 1, 2, 3, 4, Return 1-2, 3-4, USB 1-2, 3-4, 5-6, 7-8.
- **Path:** key > Low Cut > High Cut > the block's detector. The key never gets into the sound.
- **Self** with both cuts Off is the stock block.
- **A single input** feeds both sides. **A pair** goes left to left and right to right.
- **Mono blocks** hear the pair's mix. If only one side plays, that key is 6 dB lower.
- **Key Listen** plays the key in mono, after the cuts. Only one block can listen at a time, and it is never saved as On.

## Each block's handling and quirks

| Block | Stereo version, with a pair as key | Quirks |
|---|---|---|
| Hard Gate, Noise Gate | One detector for both sides, on the pair's mix | One side alone counts 6 dB lower in the stereo block too |
| Deluxe Comp | The louder side works both channels | None known |
| Autoswell | Both sides added, one swell for both channels | No meter. The key first goes through the block's own filter |
| Horizon Gate | A separate detector per side: left works left, right works right | No link between the sides, as stock. Mode's filters and Sensitivity work on the key |
| Mutant Filter | The louder side moves both filters | Reacts strongly to very low lows. Gain and Drive also change how hard the key hits |
| Mystery Filter | The louder side moves both filters | No meter. Sensitivity works on the key |
| Autofilter | The louder side moves both filters | 15 knobs, the most of the filters. Sens works on the key |
| Rochester Comp | A detector per side, the louder works both | An outside key skips the first tone filters. The sound is 2 ms late, as stock, so an outside key acts 2 ms early. Gain works on the sound and the key |
| Kinky Comp | Same | An outside key skips the first tone filters. Sensitivity works on the sound and the key |
| LA Studio Comp | Same | An outside key skips the first tone filters. Peak Reduction and Emphasis work on the key only |
| Red Squeeze | Same | An outside key skips the first tone filters. Sensitivity works on the sound and the key |
| 3-Band Comp | Left works left, right works right. With Detector on Link, its default, the louder side works both | The key is split in three bands, and each works only its own band of the sound. The two crossover knobs move the key's split too. The heaviest block: the stereo one takes 16% of a path |

"Skips the first tone filters": with Self the detector hears your sound after those filters, as stock. Another key goes in after them, so
shape it with Low Cut and High Cut.

## Builds

| Build | What it has | My build | On the Floor (the other session's build) |
|---|---|---|---|
| NGK1 | Hard Gate, Noise Gate | `52a2d2b5` | **passed**, before the wah fix (`0da8e75d`) |
| SKP1 | + Deluxe Comp, stereo keys, new Key list | `19081b43` | **passed**, SKP2 `8a1f0209` |
| ASK1 | SKP1 + Autoswell | `11482e59` | **passed**, ASK2 `62792291` |
| HZK1 | SKP1 + Horizon Gate | `0852d4d3` | **passed**, HZK2 `9c53e86f` |
| EFK1 | SKP1 + the three filters | `fc1c5a87` | keys work, two findings, EFK2 `d95fe0b1` |
| KCO1 | EFK1 + the cut fix | `9e34477d` | next; you approved it |
| KCA1 | every block but 3-Band Comp, + the cut fix | `dfdd760d` | after KCO1; you approved it |
| TBA1 | KCA1 + 3-Band Comp + the fix of the stock one | `4295687a` | after KCA1; you approved it |

`TBC1` (`26084ac8`) is a smaller build with 3-Band Comp and SKP1's blocks, in case TBA1 fails. KCA1 was `24817ef1` before; only four
folder names changed.

## What we fixed

**Faults of mine, now fixed**

| Fault | How it was found | On the Floor? |
|---|---|---|
| Ten stock wahs broke in every build with Key Listen | Offline | Fixed: 13 of 13 wahs filter |
| One damaged instruction in 16 delays, in every build with stereo keys | Offline | Fixed: 7 of 7 delays have the right time |
| Low Cut and High Cut at Off were still filters, at 19.9 Hz for the Low Cut. Mutant Filter was up to 8.6 dB off stock with Self | Measured on the Floor | The fix is in KCO1, not flashed yet |
| Deluxe Comp Stereo with Self heard both sides added instead of the louder one | Offline | Fixed: in the SKP1 that passed |
| LA Studio Comp and Red Squeeze had "Key" in their folder names, unlike the others | Offline | In the new KCA1 |

**A fault of Line 6's, fixed in the stock block and the new one**

- In the stock stereo 3-Band Comp, one of the left low band's two filters never got Lo X Freq and stayed at 1000 Hz.
- Its setting went to the right side's filter twice instead. The mono block is right.
- So the left low band reached further into the mids than the right one, at every setting below 1000 Hz.
- The fix is one byte. **Presets with the stereo 3-Band Comp will sound a little different on the left.**

## Offline tests

- **Whole test suite with all 26 blocks: 350 passed, none failed, 8 skipped.** The skipped ones need Stomp files or tools that aren't on
  this computer.
- Builds without the new flags are byte for byte as before.
- Every block's finished wiring was followed from input to output: the key reaches the detector and nothing else, and with Self and the
  cuts Off it is the stock block.
- Every stock knob still reaches the same parts as in the stock block.
- The key code gave the same samples as Line 6's own input code, for every source, in a DSP simulator.
- Not simulated: the new blocks' sound as a whole. Only the Floor shows that.

## What's left

**On the Floor**
1. KCO1, then KCA1. The other session is on it.
2. TBA1: 3-Band Comp and the stock fix (`TBC_TEST1.md`).
3. By ear, for all blocks: Low Cut, High Cut, saving and reloading, snapshots.
4. Not tried since the wah and delay fix: wahs on path 2, stereo delays, a delay next to a block with a stereo key.
5. Scan your presets for 426 and 427.

**Not explained**
- **The Floor hung once** (about 08:20 UTC) with the filter build on it and needed a power cycle. 50 loads with the stock Mutant Filter and
  50 with the new one afterwards went fine. Two hangs in November looked the same, with other builds. The cause is unknown.
- **Return 1-2:** the right side turned Deluxe Comp down 3 dB more than the left. Probably the test setup's levels; swapping the two
  cables would show it.

**Not started, only if you want them later**
- Ampeg Opto Comp: should follow the same recipe, not studied closely.
- Dynamix Flanger: hard. Feedbacker: not practical.
- Transient Shaper, the hidden block: 2,150 units mono, 3,950 stereo.

None of this is merged into main.

## What we learned

- **Numbers:** presets can name blocks only up to 832, and all are in use. So each new block costs a Legacy effect. About 54 more are safe
  to take, 38 without the delays.
- **Most detectors need no new DSP code,** only new wiring. That goes for a key split in bands too: it is made of copies of stock filters.
- **The tight spot is the DSP program file:** 3.6 KB left. No block after the stereo keys has used any of it.
- **"Unused" stock code must be checked in two places.** A block's own data can swap parts in that the wiring never names. That is how the
  wahs broke. The build now stops if that happens.
- **Off should mean gone.** A filter at 20 Hz still changes what an envelope filter does.
- **Line 6's own data has faults too.** Comparing left with right in a stereo block shows them.
- **Comparing with the stock block on the Floor finds what offline checks miss.** The cut fault passed all of mine.

## Decided by you

- All numbers in the table above.
- Digital and Variax are gone from the Key list. Presets from before SKP1 that use a Key after Return 4 need it set again.
- Legacy effects may be sacrificed, the delays last. Hidden blocks: later.
- KCO1 may be flashed after the hang test (done), KCA1 once KCO1 has passed, TBA1 once KCA1 has passed.
- 3-Band Comp's key is cut first and then split. Line 6's fault is fixed in both blocks.
- After 3-Band Comp is in the queue: no more dynamics blocks for now.

Details per build: `NGK_TEST1.md`, `SKP_TEST1.md`, `AHK_TEST1.md`, `EFK_TEST1.md`, `RKK_TEST1.md`, `LRS_TEST1.md`, `KCO_TEST1.md`,
`TBC_TEST1.md`. The wah and delay faults: `LISTEN_FIX_2026-12-25.md`.
