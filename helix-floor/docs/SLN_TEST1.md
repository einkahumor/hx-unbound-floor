# SLN1: short names in the Sidechain lists

Status: built and checked offline 2026-12-25, **not on the unit**. Not to be flashed alone: SDK1 has it, with two more blocks (`SDK_TEST1.md`; the owner,
2026-12-25: one flash for both). The unit checks below go with SDK1.

| Tag | What it has | MD5 |
|---|---|---|
| **SLN1** | HDF1 + the short list names. The same flags | `e54f8e81` |

No flag of its own: it goes with `NAM_KEY_TITLE=1`, which every Sidechain build has. So a rebuild of an older build from this commit on gets the names
too, and another checksum than its sheet says.

## The fault

- Seen on the unit in DFK2: "Noise Gate Stereo" showed as "Noise Gate Stereo Dynam", "Dynamix Flanger Stereo" as "Dynamix Flanger S Modul". The name is cut
  and runs into the category's. The block's title is right. Looks only.
- **A list has room for 16 characters:** none of stock's 1,065 list names is longer. Of our 17 stereo names 15 were, with real-gear names 12.

## The names

"Stereo" stays where it fits. Else it is "St", and where that is still too long the name gets shorter too. Mono names, titles, the names
under the blocks, preset numbers and presets stay as they are.

| Block | Line 6's name, stereo | Real-gear name, stereo |
|---|---|---|
| Hard Gate, Autoswell | Hard Gate Stereo, Autoswell Stereo (as before) | the same |
| Noise Gate, Deluxe Comp, Horizon Gate | Noise Gate St, Deluxe Comp St, Horizon Gate St | the same |
| 3-Band Comp, Autofilter | 3-Band Comp St, Autofilter St | the same |
| Rochester Comp | Rochester St | Ashly CLX-52 St |
| Kinky Comp | Kinky Comp St | Xotic SP Comp St |
| LA Studio Comp | LA Studio St | LA-2A Stereo (as before) |
| Red Squeeze | Red Squeeze St | Dyna Comp Stereo (as before) |
| Ampeg Opto Comp | Ampeg Opto St | the same |
| Transient Shaper | Trans Shaper St | the same |
| Dynamix Flanger | Dynamix Flngr St | the same |
| Ducked Delay | Ducked Delay St | TC 2290 Duck St |
| Mutant Filter | Mutant Filter St | Mu-Tron III St |
| Mystery Filter | Mystery Filt St | Korg A3 Stereo (as before) |

A name of the user's own that is too long for all of this is cut at 13 characters, with " St" after it.

## Offline checks (2026-12-25)

- SLN1 against HDF1: the 12 names in Entry 0 and its checksum differ, nothing else in the whole image.
- Built with Line 6's names too: no list on the unit, ours or stock's, has a name over 16 characters.
- `test_list_names_fit`; the check of the finished image reads the names back and stops the build if one is too long.
- Full suite: 361 passed, none failed, 8 skipped (missing Stomp files and tools). The firmware map: 27 passed.

## Checks on the unit

1. Boots. Dynamics, Filter, Delay and Modulation -> Sidechain: every name whole, selected or not, no piece of the category's name after it.
2. Pick one stereo block from each: title and stereo icon as before.
3. A preset saved with DFK2 or HDF1 opens with the same blocks.

**Risk: very low.** Text only. **Recovery:** HDF1 if it has passed, else DFK2.
