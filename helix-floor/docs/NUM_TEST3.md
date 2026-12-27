# NUM3: every sidechain block on a number of its own, and "Sidechain" on the screen

Status: **passed on the Floor on 2026-12-27, and stays on it.** The other session's merged build is `42990cfe`, flashed 01:43 to 02:03 UTC. In it Hard Gate Stereo is 518
(383 is upstream's), and Key Listen Output is an option of its own that isn't in this mix.

| Check | Result (other session) |
|---|---|
| Start; presets, favorites, IRs, setlists, defaults | as in the backup, after the flash and after all tests |
| All 38 blocks and the 30 Legacy effects added over USB | right numbers, right factory values |
| Legacy lists in Dynamics, Distortion, Filter, Modulation | right; 415, 428, 449 and 455 change the sound |
| Preset with 837, 858, 838, 382: saved, reloaded, **power cycle** | same blocks and values, SC Listen off again |
| User defaults on 836, 845, 859, 865: saved, used, cleared | no other default changed. Those of 834 and 835 survived the power cycle |
| Favorite of 859; bypass, move, change to stock and back, two snapshots on 834 and 835 | good |
| Names | "Sidechain" fits with room to spare. "SC Low Cut" and "SC High Cut" on Ducked Delay nearly touch, but read well. Titles say SC. **The lists don't**, see 2. |
| SC Listen | "SC Listen On" shows, off after leaving the preset, Clear Listen works. "SC Listen Output" can't be seen in this mix |
| Suites R+E | 43 pass, 0 fail, 2 skipped |
| Sound, 15 effects, mono and stereo | 115 of 120. Two are LA Studio Comp mono with one key side (known); three passed when repeated |
| Dynamix Flanger; Transient Shaper | 20 of 20; 10 of 16, the usual six (Attack turned down is weak on short hits) |

- Not done: HX Edit, listening by ear, three snapshots, reading the DSP use on the unit, Noise Gate and Deluxe Comp in the sound check (suite E covers them).
- One oddity that isn't ours: stock 334 (Pitch Echo stereo) reads 6 for a hidden note value where the stock file says 9. The file's data is the same in NUM3.

| Tag | What it has | MD5 |
|---|---|---|
| **NUM3** | NUM2C + `NAM_KEY_NEW_IDS_ALL=1` + `NAM_KEY_SC_NAMES=1` | `6fc8fda4` |
| NUM3I | the same without the new names, only for comparing | `c0bd894b` |

## 1. The numbers (`NAM_KEY_NEW_IDS_ALL=1`)

| Block | Until now | NUM3 | Back in the Legacy lists |
|---|---|---|---|
| LA Studio Comp | 834, 835 (NUM1) | 834, 835 | Fuzz Pi, Heavy Dist (since NUM1) |
| Deluxe Comp | 435, 436 | 836, 837 | Vetta Comp, Vetta Juice |
| Mutant Filter | 449, 450 | 838, 839 | Tron Down, Tron Up |
| Mystery Filter | 442, 443 | 840, 841 | Q Filter, Seeker |
| Autofilter | 451, 452 | 842, 843 | **none: Voice Box and V Tron stay lost**, Key Listen's code sits in theirs |
| Autoswell | 415, 416 | 844, 845 | Blue Comp, Blue Comp Treb |
| Horizon Gate | 430, 433 | 846, 847 | Red Comp, Tube Comp |
| Rochester Comp | 420, 421 | 848, 849 | Colordrive, Facial Fuzz |
| Kinky Comp | 418, 419 | 850, 851 | Buzz Saw, Classic Dist |
| Red Squeeze | 424, 425 | 852, 853 | Jet Fuzz, Jumbo Fuzz |
| 3-Band Comp | 426, 427 | 854, 855 | L6 Distortion, L6 Drive |
| Ampeg Opto Comp | 428, 429 | 856, 857 | Octave Fuzz, Overdrive |
| Ducked Delay | 431, 434 | 858, 859 | Screamer, Tube Drive |
| Dynamix Flanger | 453, 454 | 860, 861 | 80A Flanger, AC Flanger |
| Adriatic Swell | 455, 456 | 862, 863 | Analog Chorus, Analog Flanger |
| Vintage Swell | 457, 458 | 864, 865 | Barberpole Phaser, Bias Tremolo |
| Hard Gate, Noise Gate | 382, 383; 381, 605 | the same | (were free) |
| Transient Shaper | 586, 587 | the same | (hidden stock blocks) |

- 30 of 32 Legacy effects are back. 866 to 868 are free. More would need larger tables, that is a small change.
- User defaults work for all of them, as in NUM2C.
- **A preset, favorite or user default saved with a key block under an old number opens the Legacy effect.** On the owner's Floor there is none
  (the other session looked through all presets, favorites and defaults on 2026-12-27).
- If Line 6 ever adds blocks above 832 in a later firmware, they would use the same numbers. Then ours have to move.

## 2. The names (`NAM_KEY_SC_NAMES=1`, `floor/key_words.py`)

- Decided by the owner on 2026-12-26: "Sidechain for all". Line 6 uses that word on the Helix Stadium.
- The block's title and the name under it end in **SC** instead of Key ("Hard Gate SC", "Noise Gate SC St"). The lists in the Sidechain folders never had
  "Key" and have no "SC" either: "Hard Gate", "Hard Gate Stereo", "Trans Shaper St".
- The knob **Key** is now **Sidechain**. **Key Listen** is **SC Listen**, also in its messages and in the global setting (SC Listen Output).
- On Ducked Delay, which has its own Low Cut and High Cut: SC Low Cut, SC High Cut. Everywhere else Low Cut and High Cut stay, "Self" too.
- Only what the screen shows changes. The names inside (`HD2_...KeyMono`, `Key`, `KeyLowCut`, `KeyListen`) stay, so presets and tools go on working.
- The short form "SideChn" (8 characters) is in the data too, as stock has one for long names. The Floor's main program never asks for a short form:
  no place in its code uses that entry. Where Line 6 shows them isn't known.

## Offline checks (2026-12-27)

- Without the new switches the build is the one before, byte for byte (NUM2 `9db2c17f`, before its fix).
- Line 6's own code run for every number from 0 to 868: old numbers and 833 answer as in stock or before, each new number as its old one did in SDK1.
- The four Legacy folders have their items back, in stock's order; Voice Box and V Tron are missing.
- User defaults: all tests of NUM2C on NUM3 too, with files of 700, 812, 832 and 833 records.
- Names: every text is within its field; no "Key" of ours is left on the screen; numbers, DSP use, ranges, defaults and the order of the knobs are the same
  with and without the new names.
- Whole test suite: 418 passed, none failed, 8 skipped (they need Stomp files or tools that aren't on this computer).
- Not covered: the look of the screens, the real memory card, sound.

## Checks on the unit

**Before:** full backup (presets, favorites, user defaults).

1. Starts up, the owner's presets load, standard checks. Presets, favorites and defaults are as in the backup.
2. **Numbers:** add all 38 blocks. Each reads back with the number of the table above, has the right name, the right stereo picture and the DSP use of before.
3. **Legacy:** the 30 effects are back in Dynamics, Distortion, Filter and Modulation/Delay -> Legacy. Add each once; three of them by sound against stock.
4. **Save, other preset, load** with a preset of new blocks (several), then a **power cycle**: same blocks, same values. Copy/paste and three snapshots with two of them.
5. **User defaults** for four blocks (836, 845, 859, 865): save, add new, clear. After each: read all defaults, only that one may have changed.
6. A favorite of one new block: save, add, delete.
7. **Names on the screen**, with pictures: the lists in Dynamics, Filter, Modulation and Delay -> Sidechain (mono and stereo), the knob page of Hard Gate SC, of a stereo block
   and of Ducked Delay SC (SC Low Cut, SC High Cut). "Sidechain" must fit above the knob.
8. **SC Listen:** On shows "SC Listen On", leaving the preset turns it off ("SC Listen Off"), Global Settings -> Ins/Outs shows "SC Listen Output".
9. **Sound, short check for each of the 19 effects, mono and stereo:** Sidechain = Self like the stock block; Sidechain = USB 3-4 reacts to the key only.

Stop and go back if a preset changes by itself, a stock block gets or loses a default, or the Floor hangs. **Recovery:** NUM2C.
