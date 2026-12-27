# Sidechain blocks: the whole job, 2026-12-24 to 2026-12-27

Branch `claude/pensive-wright-en0ye8`, not merged into main. Covers 2026-12-24 evening to 2026-12-27.
"Offline" = checked on the computer with the stock firmware file. "On the Floor" = checked on the unit by the other session.
Older sheets and the inside of the code say "Key" for what the screen calls "Sidechain" / "SC" since NUM3.

## In short

- **19 effects have a sidechain input, each mono and stereo: 38 blocks.** Before this only Hard Gate had one. All 19 passed on the Floor.
- **They no longer cost Legacy effects.** They have block numbers of their own, 834 to 865, which stock doesn't know. 30 of the 32 Legacy effects are back;
  Voice Box and V Tron stay gone. **Passed on the Floor in NUM3**, the build that is on it now.
- **User defaults work for them too** (NUM2C). NUM2 had a fault that gave 21 stock blocks an empty default; found at the first save, cleaned up, fixed.
- **The screen says Sidechain / SC** instead of Key, as on the Helix Stadium.
- **Three faults of Line 6's are fixed:** stereo 3-Band Comp, stereo Horizon Drive, and the hidden stereo Transient Shaper. All passed on the Floor.
- Saved values, snapshots, copy, favorites, user defaults and a power cycle work. **Not tested: listening by ear, and HX Edit.**
- **The web page has none of the last four switches yet.** That is the next job, see "For the next session" at the end.

## The blocks and their numbers

The number is what a preset uses to name the block. 9,000 DSP units = one path.

| Block (real gear) | **NUM3:** mono, stereo | SDK1 and before | Legacy effects on the old numbers | DSP units mono (stock) | DSP units stereo (stock) | Status |
|---|---|---|---|---|---|---|
| Hard Gate | **382, 383** | 382, 383 | none, were free | 250 (115) | 353 (218) | **passed** |
| Noise Gate | **381, 605** | 381, 605 | none, were free | 285 (150) | 325 (190) | **passed** |
| Deluxe Comp | **836, 837** | 435, 436 | Vetta Comp, Vetta Juice | 320 (175) | 497 (297) | **passed** |
| Autoswell | **844, 845** | 415, 416 | Blue Comp, Blue Comp Treb | 325 (180) | 415 (215) | **passed** |
| Horizon Gate | **846, 847** | 430, 433 | Red Comp, Tube Comp | 445 (300) | 700 (500) | **passed** |
| Mutant Filter (Mu-Tron III) | **838, 839** | 449, 450 | Tron Down, Tron Up | 324 (179) | 463 (263) | **passed** |
| Mystery Filter (Korg A3) | **840, 841** | 442, 443 | Q Filter, Seeker | 326 (181) | 461 (261) | **passed** |
| Autofilter | **842, 843** | 451, 452 | Voice Box, V Tron | 425 (280) | 625 (425) | **passed** |
| Rochester Comp (Ashly CLX-52) | **848, 849** | 420, 421 | Colordrive, Facial Fuzz | 595 (450) | 1100 (900) | **passed** |
| Kinky Comp (Xotic SP Comp) | **850, 851** | 418, 419 | Buzz Saw, Classic Dist | 680 (535) | 1210 (1010) | **passed** |
| LA Studio Comp (LA-2A) | **834, 835** | 422, 423 | Fuzz Pi, Heavy Dist | 723 (578) | 1280 (1080) | **passed** |
| Red Squeeze (Dyna Comp) | **852, 853** | 424, 425 | Jet Fuzz, Jumbo Fuzz | 1042 (897) | 1423 (1223) | **passed** |
| 3-Band Comp | **854, 855** | 426, 427 | L6 Distortion, L6 Drive | 765 (400) | 1440 (800) | **passed** |
| Ampeg Opto Comp | **856, 857** | 428, 429 | Octave Fuzz, Overdrive | 755 (600) | 1170 (950) | **passed** |
| Ducked Delay (TC 2290) | **858, 859** | 431, 434 | Screamer, Tube Drive | 431 (286) | 648 (448) | **passed** |
| Transient Shaper (hidden in stock) | **586, 587** | 586, 587 | none: its own stock numbers | 2295 (2150) | 4150 (3950) | **passed**, the stereo one in DFK2 |
| Dynamix Flanger | **860, 861** | 453, 454 | 80A Flanger, AC Flanger | 535 (390) | 730 (530) | **passed** |
| Adriatic Swell | **862, 863** | 455, 456 | Analog Chorus, Analog Flanger | 785 (640) | 1320 (1120) | **passed** |
| Vintage Swell | **864, 865** | 457, 458 | Barberpole, Bias Tremolo | 550 (405) | 930 (730) | **passed** |

- The filters are in Filter > Sidechain, Ducked Delay and the two swell delays in Delay > Sidechain, Dynamix Flanger in Modulation > Sidechain, all others in Dynamics > Sidechain.
- In the other session's builds Hard Gate Stereo is 518, because main's NAM blocks take 383 there.
- **A preset, favorite or user default saved with a sidechain block under its old number opens the Legacy effect in NUM3.** None of yours does (26 presets,
  6 favorites and 3 defaults looked through on 2026-12-27).
- 866, 867 and 868 are free. `python helix-floor/scripts/sidechain_blocks.py STOCK.hxf BUILD.hxf` prints this table for any build.
- If Line 6 adds blocks above 832 in a later firmware, they use the same numbers. Then ours have to move.

## How the key works in all of them

- **Knobs:** the stock ones, then Sidechain, Low Cut, High Cut, SC Listen (until NUM2C: Key, Low Cut, High Cut, Key Listen).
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
| 3-Band Comp | Left works left, right works right. With Detector on Link, its default, the louder side works both | The key is split in three bands, and each works only its own band of the sound. The two crossover knobs move the key's split too. The stereo one takes 16% of a path |
| Ampeg Opto Comp | A separate detector per side, no link, as stock | Compression works on the sound and the key |
| Ducked Delay | Left ducks left, right ducks right | The key turns the repeats down, not the dry sound. It has its own Low Cut and High Cut, so the key's are called Key Low Cut and Key High Cut. No meter |
| Transient Shaper | Left shapes left. Right shapes right from DFK2 on: Line 6 never connected Attack and Sustain there | Turning Attack up works much more than turning it down. Attack and Sustain follow the key's hits, and can turn the sound up too. No meter. By far the heaviest: the stereo one takes 46% of a path |
| Dynamix Flanger | The louder side moves the sweep of both channels | The key works only with Ctl Select on Envelope (the mono block starts on LFO). Env In, Env Lag, CV Decay and CV Dyn work on the key |
| Adriatic Swell, Vintage Swell | Both sides mixed, one swell for both channels | An Autoswell in front of a delay. The key opens the block's input, so with a silent key there is no dry sound either; repeats already in the delay play on. No meter. Wants a louder key than Autoswell: a steady tone at -20 dBFS on one USB channel didn't open it, at -10 it did; the same with stock. A lower Threshold should help (not tried) |

"Skips the first tone filters": with Self the detector hears your sound after those filters, as stock. Another key goes in after them, so
shape it with Low Cut and High Cut.

## Builds

| Build | What it has | My build | On the Floor (the other session's build) |
|---|---|---|---|
| NGK1 | Hard Gate, Noise Gate | `52a2d2b5` | **passed**, before the wah fix (`0da8e75d`) |
| SKP1 | + Deluxe Comp, stereo keys, new Key list | `19081b43` | **passed**, SKP2 `8a1f0209` |
| ASK1 | SKP1 + Autoswell | `11482e59` | **passed**, ASK2 `62792291` |
| HZK1 | SKP1 + Horizon Gate | `0852d4d3` | **passed**, HZK2 `9c53e86f` |
| EFK1 | SKP1 + the three filters | `fc1c5a87` | keys work, cuts not off at Off, EFK2 `d95fe0b1` |
| KCO1 | EFK1 + the cut fix | `9e34477d` | **passed**, `eaa5b452` |
| KCA1 | every block but 3-Band Comp, + the cut fix | `dfdd760d` | **passed**, `a6fa1c3e` |
| TBA1 | KCA1 + 3-Band Comp + the fix of the stock one | `4295687a` | **passed**, `12b8b4d3` |
| ODT1 | TBA1 + Ampeg Opto Comp, Transient Shaper, Ducked Delay | `03349ad3` | **passed in part**, `92932b31`: not Transient Shaper Stereo |
| DFK1 | ODT1 + Dynamix Flanger | `5f724eae` | skipped, DFK2 takes its place |
| DFK2 | DFK1 + the fix of Transient Shaper Stereo | `80f301c6` | **passed**, `ec0f10e4` |
| HDF1 | DFK2 + the fix of the stock stereo Horizon Drive | `5a842ad3` | **passed** (`6a481565`) |
| SLN1 | HDF1 + short names in the lists | `e54f8e81` | skipped, SDK1 takes its place |
| SDK1 | SLN1 + Adriatic Swell, Vintage Swell + the packed list of blocks | `445ef1ef` | **passed**, wide check too (`18141c3d`) |
| NUM1 | SDK1 with LA Studio Comp on new numbers, 834 and 835 | `c8d77d80` | **passed** 2026-12-26, `d99bfab7` |
| NUM2 | NUM1 + user defaults for the new numbers | `9db2c17f` | **failed** 2026-12-27, `6456c581`: 21 stock blocks got an empty default ([NUM_TEST2.md](NUM_TEST2.md)). Cleaned up over USB; the rest passed |
| NUM2C | NUM2 with that fixed | `05738316` | **passed** 2026-12-27, `e8ee8ef6` |
| NUM3 | NUM2C + all 32 blocks on numbers of their own + "Sidechain" on the screen | `6fc8fda4` | **passed** 2026-12-27, `42990cfe`. On the Floor now |

`TBC1` (`26084ac8`) is a smaller build with 3-Band Comp and SKP1's blocks. It wasn't needed. KCA1 was `24817ef1` before; only four
folder names changed.

The real-gear name "Ampeg Octo Comp" was a typo and is now "Ampeg Opto Comp". It changes every build with real-gear names: TBA1 is now
`6af197a0`, with nothing else different.

## Results on the Floor: KCO1, KCA1, TBA1, ODT1

Measured by the other session with test sounds, 2026-12-25. Its numbers, from its log.

**KCO1: the cuts at Off**

| Check | Result |
|---|---|
| Mutant Filter and Autofilter with Self against stock, noise from 5 Hz up | equal, 0.0 dB (before: up to 1.6 and 0.5 dB off) |
| The same on noise from Aux, mono and stereo | passed: 1.4 dB apart at most, where single takes vary by 1.1 dB (before: up to 8.6 and 2.2 dB) |
| Hard Gate: a cut set to 1 kHz, then back to Off | the gate closes, then opens fully again (69 dB), 6 of 6 |

**KCA1: Rochester, Kinky, LA Studio, Red Squeeze**

| Check | Result |
|---|---|
| The block answers its key (Guitar, USB 3, USB 4) | 22 of 24, then explained, see below |
| Self against stock, all eight blocks | equal within 1 dB |
| Clicks when Rochester is added, bypassed or removed | none beyond stock's |
| Blocks left in the shortened Legacy folders | 7 of 7 play |

The two misses were mono LA Studio with one side of USB 3-4 alone. A mono block hears one side 6 dB lower, and that was too quiet for the
check. With the key 6 dB up, mono matched stereo within 0.4 dB.

**TBA1: 3-Band Comp and the stock fix**

| Check | Result |
|---|---|
| Answers its key, and Self against stock (within 1 dB) | 8 of 8 |
| 60 Hz key, Lo X at 200 Hz | low band -15.8 dB, the others 0.1 dB or less |
| 1 kHz key | mid band -15.7 dB |
| 8 kHz key | high band -17.6 dB |
| 250 Hz key, Lo X at 100 Hz, then at 500 Hz | moves from the mid band (-15.8 dB) to the low band (-18.1 dB) |
| Stereo, key on one side, Detector on Separate | only that side goes down (-9.8 dB) |
| Same, Detector on Link | both go down (-9.5 to -9.7 dB) |
| Stock stereo block after the fix, low band, Lo X at 200 and 400 Hz | left and right equal, 0.0 dB; so is the new one |

- The split check first failed twice at Lo X 100 Hz. The check measured the low band too high up; corrected, it passed.
- Line 6's fault itself was read from the firmware. It wasn't measured on a build without the fix.
- Mystery Filter answers its key, but was not part of the noise comparison with stock.
- Hard Gate's noise comparison couldn't run. The unit has a saved default for the stock mono Hard Gate from an old build, and refuses to
  add that block over USB. Presets that have it still load.

**ODT1: Ampeg Opto Comp, Ducked Delay, Transient Shaper**

| Check | Result |
|---|---|
| Titles and stereo icons of all 32 blocks | right |
| Opto Comp and Ducked Delay, Self against stock, mono and stereo | equal within 1 dB |
| Opto Comp with a key | turns down 8 to 18 dB; in stereo only the key's own side |
| Ducked Delay with a key | the repeats go down 30 dB; in stereo only the key's own side |
| Ducked Delay, tempo set and tapped | echo on the beat, as stock |
| Transient Shaper mono, Self | Attack up: hits 4.4 dB louder. Attack down: 0.3 dB. Sustain: +15.5 and -5.2 dB, 100 ms after the hit |
| Transient Shaper mono, outside key | Attack up: 5.7 to 6.1 dB at each hit. Attack down: about 2 dB |
| Transient Shaper stereo, left side | works, 10 dB at each hit with an outside key |
| **Transient Shaper stereo, right side** | **nothing, with any key and with Self** |
| Key values saved, reloaded, and after a power cycle | all kept, in 4 of 4 blocks tried |
| Key Listen on Opto Comp and Ducked Delay | works, and Off after the power cycle |
| Sub Oct Fuzz, Bronze Master, Killer Z, Boost Comp | play |

- The checks first marked four stereo results of Opto Comp and Ducked Delay as failed. They expected both sides to go down together, but
  these blocks work each side by itself, as stock.
- Not tried: Ducked Delay's trails, snapshots, and picking from the new Delay folder by hand.

**DFK2: Dynamix Flanger, the fixed Transient Shaper Stereo** (from the other session's log, 20:51 to 21:49 UTC)

| Check | Result |
|---|---|
| Standard checks of the unit | 41 of 41 pass |
| Flanger, Key = Self against stock, on LFO, Envelope and Manual, mono and stereo | same as stock |
| Flanger on Envelope, outside key | the delay goes from 0.31 to 9.67 ms with the key (stereo 5.1 ms), and stays put without one |
| Flanger, a key on one side only | moves both sides, as planned |
| Flanger on LFO or Manual, loud key | no effect, as planned |
| Flanger, tempo sync at 1/4, 60 and 40 BPM | as stock |
| Transient Shaper stereo | the right side works; in stereo each side follows its own key |
| Transient Shaper, Attack down, outside key | about 2 to 3 dB, mono and stereo alike. Weak, as in ODT1 |
| Opto Comp, Ducked Delay | 8 of 8 each, delay tempo 12 of 12 |
| Key values saved and reloaded | all kept, in 3 of 3 blocks |
| Hard Gate against stock, Self | 8 of 8. It couldn't run before; the old saved default is deleted now |

- **How solid the flanger's 20 of 20 is:** 17 passed the test's own limits. The other three matched stock too, but the reading was less
  clear than the limit asked for. The other session measured what plain noise scores, lowered the limits to just above that, and then they pass.
- The first run misread the LFO speed, on the stock block too. That was the measurement.
- Not run: power cycle, delay trails, snapshots.

**HDF1: the stock stereo Horizon Drive** (from the other session's log, 22:28 to 23:05 UTC)

| Check | Result |
|---|---|
| Standard checks, all key blocks | 41 of 41 pass |
| Stereo (583), Extended, noise at -55 dBFS | -68.5 left, -68.5 right (before the fix -59.1 left, -68.5 right) |
| Stereo (583), Authentic | same as before the fix |
| Mono (582) | same as before the fix |
| Gate Range turned with the knob | both sides change |
| Saved on Extended, loaded again | both sides alike, -68.6 |
| Key values saved and loaded again | all kept |

- Not run: power cycle.
- **Seen on the way, not from this fix:** with path 2's output set to None (over USB), a saved preset came back without path 1's block, a stock Gain
  too. Not known yet whether stock 3.80.0 does the same. Until then, don't save presets with path 2's output on None.

**SDK1: Adriatic Swell, Vintage Swell, short names, and the wide check** (from the other session's log, 23:31 to 03:00 UTC)

| Swell delays | Result |
|---|---|
| Self | same as stock, all four |
| Outside key, noise bursts | swells up and closes, all four |
| Outside key, steady tone at -20 dBFS on one side | silent, as stock is. At -10 dBFS both open |
| Tempo, set and tapped | 24 of 24 |
| Names in the Sidechain lists | whole, none cut |

| Wide check, 2026-12-26 01:18 to 03:00 UTC | Result |
|---|---|
| Ins and outs, levels | 52 of 52, no dropouts, no USB errors |
| Wahs; delays; key cuts; Dynamix Flanger; Horizon Drive | 13 of 13; 7 of 7; 6 of 6; 20 of 20; pass |
| Swell speed against stock's own times | 10 of 10 |
| All key blocks | 97 of 104, and 5 of the 7 passed when repeated (0.1 to 0.3 dB over the limit the first time) |
| Transient Shaper | 10 of 16. The six are Attack turned down: about 2 to 3 dB on short hits, as on ODT1 and DFK2 |

- The two misses that stay are LA Studio Comp mono with a key on one side only. One side counts 6 dB less, too quiet for that test. As on KCA1.
- The test script lost its connection to the Floor once. A new one worked 2 seconds later, and it didn't come back.

**NUM1 to NUM3: numbers of our own, user defaults, the new names** (2026-12-26 21:50 to 2026-12-27; details in `NUM_TEST1.md` to `NUM_TEST3.md`)

| Check | Result |
|---|---|
| All 38 blocks, and the 30 Legacy effects that are back | right numbers and factory values |
| Preset saved, reloaded, power cycle | same blocks and values |
| User defaults saved, used, cleared on 8 blocks (NUM2C, NUM3) | nothing else changed. NUM2 had failed here |
| Copy, move, change, favorite, two snapshots | good |
| Names on the screen | fit and read well |
| Standard checks | 43 pass, 0 fail, 2 skipped, on each of NUM1, NUM2C and NUM3 |
| Sound against stock and with a key, NUM3 | 115 of 120: two known (LA Studio Comp mono, one key side), three passed when repeated |

## What we fixed

**Faults of mine, now fixed**

| Fault | How it was found | On the Floor? |
|---|---|---|
| Ten stock wahs broke in every build with Key Listen | Offline | Fixed: 13 of 13 wahs filter |
| One damaged instruction in 16 delays, in every build with stereo keys | Offline | Fixed: 7 of 7 delays have the right time |
| Low Cut and High Cut at Off were still filters, at 19.9 Hz for the Low Cut. Mutant Filter was up to 8.6 dB off stock with Self | Measured on the Floor | Fixed: equal to stock in KCO1 |
| Deluxe Comp Stereo with Self heard both sides added instead of the louder one | Offline | Fixed: in the SKP1 that passed |
| LA Studio Comp and Red Squeeze had "Key" in their folder names, unlike the others | Offline | Fixed: in the KCA1 that passed |

**A fault of Line 6's in the hidden Transient Shaper, fixed in DFK2, passed on the Floor**

- In the hidden stereo Transient Shaper, Attack and Sustain are connected on the left side only. The mono block has both connections. I
  checked this in the stock file.
- My offline tests missed it, because they compare our block with the stock one, and both have the fault.
- The fix is those two connections. Everything else on the right side was already there and matches the mono block.
- A new test compares every stereo block with its mono version. It finds this fault and the 3-Band one, and no other.

**A fault of Line 6's, fixed in the stock block and the new one**

- In the stock stereo 3-Band Comp, one of the left low band's two filters never got Lo X Freq and stayed at 1000 Hz.
- Its setting went to the right side's filter twice instead. The mono block is right.
- So the left low band reached further into the mids than the right one, at every setting below 1000 Hz.
- The fix is one byte, and passed on the Floor. **Presets with the stereo 3-Band Comp will sound a little different on the left.**

**A fault of Line 6's in the stock stereo Horizon Drive, fixed in HDF1, passed on the Floor**

- Gate Range reaches the right side's gate only. The left one stays on Authentic. Found in the stock file, then measured on
  the Floor with DFK2: on Extended a quiet noise dropped 9.4 dB on the right (−59.1 to −68.5 dBFS) and not at all on the left.
- The fix is one added link (`HDF_TEST1.md`). **Presets with this block on Extended will gate harder on the left.** On Authentic nothing changes.

## Offline tests

- **Whole test suite with all 38 blocks (NUM3): 418 passed, none failed, 8 skipped.** The skipped ones need Stomp files or tools that aren't on
  this computer.
- Builds without the new flags are byte for byte as before.
- Every block's finished wiring was followed from input to output: the key reaches the detector and nothing else, and with Self and the
  cuts Off it is the stock block.
- Every stock knob still reaches the same parts as in the stock block.
- The key code gave the same samples as Line 6's own input code, for every source, in a DSP simulator.
- Not simulated: the new blocks' sound as a whole. Only the Floor shows that.

## What's left

**On the Floor**
1. **The Floor has NUM3 now, which lacks some options that ALL5 had** (Look A among them). Both come together in the unified build.
2. By ear, for all blocks: Low Cut, High Cut and the feel of the key. Only you can do that.
3. Ducked Delay's trails, SC Listen on the two swell delays, more than two snapshots, and the setting "SC Listen Output" under its new name.
4. Not tried since the wah and delay fix: wahs on path 2, stereo delays, a delay next to a block with a stereo key.
5. HX Edit with one of the new numbers: not agreed to. Its own list ends at 832, and it has dropped blocks it doesn't know before.

**Not explained**
- **Path 2's output on None:** a preset saved that way over USB came back without path 1's block, a stock Gain too. Whether stock 3.80.0 does
  the same isn't known. Until it is, don't save presets that way.
- **The Floor hung once** (2026-12-25, about 08:20 UTC) with the filter build on it and needed a power cycle. 50 loads with the stock Mutant Filter and
  50 with the new one afterwards went fine. Two hangs in November looked the same, with other builds. The cause is unknown.
- **Return 1-2:** the right side turned Deluxe Comp down 3 dB more than the left. Probably the test setup's levels; swapping the two
  cables would show it.
- **Pitch Echo stereo (334), stock:** a hidden note value reads 6 on the unit, the stock file says 9. Not ours; seen while checking NUM3.
- **Stock's user defaults file:** saving the default of the very last block in it makes it one record longer, with junk in the new one. Harmless with 833
  records or more; NUM2C keeps it so.

**Not started, only if you want them**
- Feedbacker: not practical. It is the only Dynamics block without a key.
- Horizon Drive needs no key: its gate already sits after the drive and listens to the block's input. Horizon Gate with the key on Guitar does the
  same for any drive or amp.
- Gear pictures for the new numbers: the pictures' list ends at 832.
- Hard Gate, Noise Gate and Transient Shaper could move to numbers above 832 as well. That would free 381, 382, 383 / 518 and 605 for NAM blocks. 866 to 868
  are enough for three; more needs larger tables, a small change.

## What we learned

- **Numbers:** Line 6's code knows blocks only up to 832, and all are in use. I had called more numbers too risky without reading the code closely. It
  takes 22 changed checks, two moved tables and 252 bytes of code (`more_ids.py`).
- **A file on the Floor can be older than its firmware.** Your user defaults file ended at block 811, because an older firmware made it (since NUM2 it
  has its full length). My test card only ever had a new one. Tests with data from the unit need the old forms too.
- **Compare everything after the first write, not only what you wrote.** That is how the other session found NUM2's fault after one save.
- **Most detectors need no new DSP code,** only new wiring. That goes for a key split in bands too: it is made of copies of stock filters.
- **The list of blocks was nearly full too,** 3 KB left. Most of what we had added was Line 6's own old copy of the names, left unused at the
  front. Packed, it would hold about 48 more blocks.
- **The tight spot is the DSP program file:** 3.6 KB left. No block after the stereo keys has used any of it.
- **"Unused" stock code must be checked in two places.** A block's own data can swap parts in that the wiring never names. That is how the
  wahs broke. The build now stops if that happens.
- **Off should mean gone.** A filter at 20 Hz still changes what an envelope filter does.
- **Tempo sync goes by name.** The Floor finds a delay's hidden sync values by their names, so they can move when the key's knobs come in.
- **Line 6's own data has faults too.** Comparing left with right in a stereo block, or stereo with mono, shows them. I should have done
  that before ODT1.
- **Comparing with the stock block on the Floor finds what offline checks miss.** The cut fault passed all of mine.

## Decided by you

- All numbers in the table above.
- Digital and Variax are gone from the Key list. Presets from before SKP1 that use a Key after Return 4 need it set again.
- Legacy effects may be sacrificed, the delays last.
- KCO1, KCA1 and TBA1 could be flashed one after the other, each once the one before had passed. Done.
- 3-Band Comp's key is cut first and then split. Line 6's fault is fixed in both blocks.
- After a stop at 3-Band Comp: go on with the three blocks of medium difficulty. Done.
- Dynamix Flanger, and the fix of Transient Shaper Stereo, in one build.
- Line 6's fault in the stereo Horizon Drive is fixed in the stock block, in the build after DFK2. HDF1 may be flashed.
- The long list names are shortened in the build after HDF1. Your other session had made the same change; mine is the one that stays.
- The two swell delays get a key, in one flash with the short names. Their numbers are 455 to 458, and SDK1 may be flashed
  now that HDF1 has passed.
- **"Sidechain" instead of "Key", on every block, gates too** (2026-12-26). Not in NUM2, for a build after it. That is the word Line 6 uses
  on the Helix Stadium. The block's title ends in "SC" (the lists have the plain name), the knob is Sidechain, then SC Listen, and SC Low Cut / SC High
  Cut on Ducked Delay. Low Cut, High Cut and Self stay. Only what the screen shows changes: the names stored in presets stay (`KeyLowCut` ...).
- **NUM1 to NUM3** (2026-12-26 and 27): NUM1 may be flashed; NUM2 once NUM1 has passed; then "do the rest of the blocks the same way or do another test build for
  the current one", with permission to build it and pass it on. 834 and 835 are LA Studio Comp's.
- Normal stock blocks stay as they are: a key inside them would make old presets need more DSP. That idea is dropped, the setting in Global Settings too (below).

## Worth keeping from our talks

**The hidden stock blocks.** Complete blocks that no menu shows (`sidechain_blocks.py` lists them):

| Block | Number | Marked deprecated | What removing it would free in the DSP program file |
|---|---|---|---|
| Transient Shaper, mono and stereo | 586, 587 | no | used now, with a key |
| Infinite Sustain (holds a note or chord; Interval, Attack, Decay, Freeze) | 579 | **yes** | nothing, it shares the Poly blocks' code |
| 12-string (old), Poly Bass Wham | 578, 577 | no | nothing, same |
| Shuffling Delay, mono and stereo | 568, 569 | **yes** | nothing, shares Glitch Delay's |
| Shuffling Looper (old), mono and stereo | 570, 571 | no | nothing |
| Vintage Digital (old), mono and stereo | 325, 326 | **yes** | nothing. Keep: old presets may use it |
| Line 6 2204 Mod preamp (old) | 327 | no | nothing. Keep, same reason |
| HX Room (reverb) | 606 | no | 0.3 to 0.9 KB |

- Nobody has run them except Transient Shaper, which works. If one ever has to go: Infinite Sustain first (your word).

**Room in the DSP program file.** 3.6 KB are free, and no block since the stereo keys has used any. If it ever gets tight, estimates from the stock file, nothing tried:
stock code that nothing seems to use 1.8 KB (in pieces under 300 bytes); HX Room up to 0.9 KB; all Legacy effects except delays 5 KB. "Unused" code needs
great care: that is how the wahs broke.

**A switch in Global Settings** (none / gates / + compressors / all) would work, medium difficulty: the number tables are filled at start-up and the menus read their
lists live. Dropped, because the new numbers cost nothing. The same levels in the web page would be easy: every block has its own build switch.

**If you want other Legacy effects back or gone in a build without the new numbers:** each block borrows its number in one line (`stage_sidechain.py`, MODELS and RECLAIM).

**What others call it.** Gates: "Key" (Drawmer DS201). Compressors: "Sidechain" (Pro Tools: "Key Input"). Envelope filters: "Sidechain" (Ableton, Quad Cortex) or
"Trigger" (Pigtronix). Auto swells: "sidechain". Helix Stadium: a "Sidechain" knob on all Dynamics but Feedbacker, Off by default, sources such as
Instrument, Mic, Return, USB, S/PDIF. Stadium Native has it on Mutant, Mystery and Autofilter too. The exact list on the Stadium's screen: not found.

**Short knob names** (8 characters, "SideChn"): the Floor's main program never asks for them. "Sidechain" is what the screen shows.

## For the next session

**Start page:** `STATUS.md` on the branch `hx-unbound-for-all`, and the other session's report `REPORT_2026-12-27.md` on `build-log`. Both cover the whole project; this
report is the part about sidechain blocks. **This copy of the
report, on `claude/pensive-wright-en0ye8`, is the newest;** the one on `-ngk` is from before NUM3's test.

| Branch (all pushed 2026-12-27) | Commit | What |
|---|---|---|
| `hx-unbound-for-all` | `c2b738b` or newer | the web builder, with upstream main up to `a3dd4c2` (#118); work goes on here |
| `hx-unbound-for-all-ngk` | `e7a6ad8` | this branch up to `4573ad1`, merged with upstream main **only up to #113** (66 commits behind `a3dd4c2`); NUM3 was built from it |
| `build-log` | `3bcd29d` or newer | the project's report, the build log, drafts |
| `claude/pensive-wright-en0ye8` | newest | the sidechain blocks. **Commits after `4573ad1` aren't in `-ngk` yet:** docs only |

**To bring those last commits in** (tried 2026-12-27: map check OK, 35 map tests pass, three docs files change, no code). On `hx-unbound-for-all-ngk`, before it goes into `hx-unbound-for-all`:
```
git merge --no-commit --no-ff -X ours origin/claude/pensive-wright-en0ye8
git checkout origin/hx-unbound-for-all-ngk -- helix-floor/docs/NUM_TEST3.md
python helix-floor/scripts/firmware_map.py doc && python helix-floor/scripts/firmware_map.py check
git commit
```
Without `-X ours` it conflicts in `FIRMWARE_MAP.md`, `firmware_map.json` and `NUM_TEST3.md`. Both sides wrote down the same results there.

**On the Mac or in the cloud:** code, docs and most tests work in both. The stock file, the finished builds and the way to the Pi and the Floor are only on the Mac. A cloud session needs
the stock file from the owner, and the Mac for anything on the Floor.

**How to build**
- `helix-floor/scripts/build_many.sh STOCK.hxf OUTDIR NUM3` makes my NUM3 (`6fc8fda4`) from this branch; NUM1, NUM2C and SDK1 by name too. `PYTHON` = a Python with
  the packages the tests need. The stock file is Line 6's `Helix_Floor_v3.80.0_0x7d01f5efb.hxf`; it and any `.hxf` stay out of the repo.
- The other session's builds have other MD5s, because it builds from its own merged tree with more options.

**The switches of this branch** (all "1" = on, default off; full list with where each is read: `FIRMWARE_MAP.md`)

| Switch | What |
|---|---|
| `NAM_SIDECHAIN`, `NAM_KEY_FILTERS`, `NAM_KEY_LISTEN`, `NAM_KEY_LISTEN_OUT`, `NAM_KEY_STEREO`, `NAM_KEY_TITLE` | from before this job: Hard Gate with a key, the cuts, Listen and its output setting, stereo, titles |
| `NAM_KEY_PAIRS` | stereo keys and the 14-item list |
| `NAM_KEY_NOISE`, `_COMP`, `_SWELL`, `_HORIZON`, `_ENVF`, `_ROCHESTER`, `_KINKY`, `_STUDIO`, `_SQUEEZE`, `_3BAND`, `_OPTO`, `_DELAY`, `_TRANSIENT`, `_FLANGER`, `_SWELL_DELAY` | one for each block (`_ENVF` = the three filters, `_SWELL_DELAY` = both swell delays) |
| `NAM_KEY_CUT_OFF` | the cuts really off at Off. Always with the filters |
| `NAM_3BAND_FIX`, `NAM_HDRIVE_FIX` | Line 6's two faults in stock blocks |
| `NAM_DB_PACK`, `NAM_TABLES_SDRAM` | room for all this: the packed list of blocks, tables in the large memory |
| **`NAM_KEY_NEW_IDS`, `NAM_KEY_NEW_DEFAULTS`, `NAM_KEY_NEW_IDS_ALL`** | numbers above 832; user defaults for them; all blocks on them. Always all three together |
| **`NAM_KEY_SC_NAMES`** | Sidechain / SC on the screen |

**What the unified web page still needs from here**
1. The four bold switches, on whenever sidechain blocks are in the build. `more_ids.py` and `key_words.py` are in the page's file list already (`floor-web/floor-worker.js`).
2. The page's texts: "Sidechain" / "SC" for "Key"; no more warning about lost Legacy effects, except Voice Box and V Tron (with Listen).
3. A line for people who made presets with an older build: sidechain blocks saved under old numbers open as Legacy effects.
4. Merging: this branch started from main of 2026-12-09, and main has 459 commits since (`a3dd4c2`). A direct merge conflicts in 7 files: `build_floor2.py`, `stage_main.py`,
   `test_look_panel.py`, `firmware_map.py` (the script), `firmware_map.json`, `FIRMWARE_MAP.md`, `test_floor_tables_sdram.py`. The other session's
   `hx-unbound-for-all-ngk` has that merge done, with main up to #113; `hx-unbound-for-all` has #114 to #118 too. The base for the page is `hx-unbound-for-all`; first step: merge `-ngk` into it. Tried
   2026-12-27, conflicts in 9 files: `floor-worker.js`, `build_floor2.py`, `stage_main.py`, `stage_sidechain.py`, `SIDECHAIN.md`, `FIRMWARE_MAP.md`,
   `FIRMWARE_MAP_UNKNOWNS.md`, `firmware_map.json`, `line_refs.json`. It has this
   branch up to `4573ad1`; for the rest see the lines above. FIRMWARE_MAP.md's tables are made from the JSON (`firmware_map.py doc`).
5. After any merge: `tests/test_floor_*.py` and `tests/test_firmware_map.py` with `HX_FLOOR_HXF` set. The whole suite takes about 6 minutes in four parallel parts.

**Where things are**

| What | Where |
|---|---|
| The blocks: MODELS, their wiring, names, numbers | `floor/stage_sidechain.py`, `floor/key_words.py` |
| Numbers above 832, user defaults | `floor/more_ids.py`, `NUM_TEST1.md` to `NUM_TEST3.md` |
| How a key gets into a block | `SIDECHAIN.md`; `scripts/wiring.py FILE.hxf CompressorKinkyComp` prints any block's parts and links |
| Tests | `tests/test_floor_sidechain.py`, `_more_ids.py`, `_key_defaults.py`, `_key_names.py`, `_tables_sdram.py` |
| Everything we change in the firmware, by address | `firmware_map.json`, `FIRMWARE_MAP.md` |

Details per build: `NGK_TEST1.md`, `SKP_TEST1.md`, `AHK_TEST1.md`, `EFK_TEST1.md`, `RKK_TEST1.md`, `LRS_TEST1.md`, `KCO_TEST1.md`,
`TBC_TEST1.md`, `ODT_TEST1.md`, `DFK_TEST1.md`, `HDF_TEST1.md`, `SLN_TEST1.md`, `SDK_TEST1.md`, `NUM_TEST1.md` to `NUM_TEST3.md`. The wah and delay faults: `LISTEN_FIX_2026-12-25.md`.
