# NUM1: block numbers above 832 (`NAM_KEY_NEW_IDS=1`)

Status: **built and checked offline 2026-12-26. The owner has said yes to the flash (not to the HX Edit check, item 10); handed to the other session.**
The Floor has ALL5 on it, the other session's mix of everything, so that is the build to go back to. Needs `NAM_KEY_STUDIO=1` and `NAM_TABLES_SDRAM=1`.

| Tag | What it has | MD5 |
|---|---|---|
| **NUM1** | SDK1, with LA Studio Comp on numbers of its own | `c8d77d80` |

**The build for the unit** (2026-12-26, branch `hx-unbound-for-all-ngk`, SDK1's mix, `--tag NUM1`): `d99bfab7`. Without the flag the same tree gives
the SDK1 that ran on the unit, byte for byte (`18141c3d`). `NAM_KEY_NEW_IDS=1 build_floor2.py <stock> --mix SPMNUKGXYABERJTQ367891Z420H --tag NUM1`. The 188
bytes are behind Key Listen's code (0x28070DC4) there, not in the cave. Only Entry 0 differs: the listed places, the tables and their pointers, the title's two
numbers and the tag. `test_floor_more_ids.py` on the pair: 7 of 8; the eighth stops at the tag's six letters and one more pointer to the end of
Table 1 (0x280E027C), both looked at by hand. Without a pair the test can't build in this tree (it needs the mix's environment).

## What it is for

So far each key block took the number of a Legacy effect, which was lost for it. NUM1 tries numbers that Line 6 doesn't use.

| Block | Number in SDK1 | Number in NUM1 | Back in Distortion -> Legacy |
|---|---|---|---|
| LA Studio Comp Key | 422 | **834** | Fuzz Pi (422) |
| LA Studio Comp Key Stereo | 423 | **835** | Heavy Dist (423) |

Everything else is as in SDK1. Stock blocks and old presets don't change, their DSP use neither. If it passes, the other 30 blocks can follow (up to 865).
Voice Box and V Tron stay lost: Key Listen's code sits in theirs.

## How (`floor/more_ids.py`)

- The code checks a number against 832 in 32 places. **22 now check against 868.** One only ever sees small numbers, six belong to amps and cabs: as they were.
- 833 means "no block". Three places need a few instructions of ours so that it stays that.
- The two tables by number (which model, which menu item) move to spare memory and get 36 more places.
- **Saved defaults** ("save as user default") are in a file with one record a number, 0 to 832. **Its three functions check nothing.** With 834 they would read
  what lies behind the file as the block's settings, and write there. The first NUM1 (`1a9b47fd`, never given out) had that fault; the offline test
  found it. Now a number above 832 never gets to the file.

## What doesn't work

- **No saved default for the two blocks.** Saving one does nothing, though the screen will probably say that it was saved. Such a block always starts
  with its factory settings.
- Presets saved with these blocks in SDK1 or ALL5 (422, 423) open with Fuzz Pi or Heavy Dist.
- A preset with 834 or 835 on an older build or on stock: that code answers "no block" for the number. What the Floor shows then isn't tested.
- HX Edit's own list ends at 832. What it does with these blocks isn't known. It has dropped blocks that it doesn't know before.

## Offline checks (2026-12-26)

- Without the flag the build is SDK1 byte for byte (`445ef1ef`). With it only the main program (Entry 0) changes, and there only the listed places.
- Line 6's own code was run from both builds in an emulator, for every number from 0 to 868 and for some far too large ones:
  start-up, all look-ups, saved defaults. Old numbers and 833 get the same answers as before, 834 and 835 those that 422 and 423 had in SDK1.
- Each of the 22 checks was followed step by step: 834 and 835 go the way of the stock LA Studio Comp, 833 ends where it did.
- The tests notice when any one of the 40 changes is taken back.
- Searched for more tables or files that go by the number: none.
- Whole test suite: 401 passed, 8 skipped (they need Stomp files or tools that aren't on this computer). Its first run had one failure: the new source
  file was missing from the web builder's list, so the page couldn't have built. Fixed.
- Not covered: whole screens, saving to the memory, USB with an editor. Only the Floor shows those.

## Checks on the unit

**Before:** back up all presets and setlists, and look for presets that use 422 or 423 (they would open with the Legacy effects). Use an empty setlist for the tests.

1. Starts up, the owner's presets load, standard checks.
2. **Menus:** Dynamics -> Sidechain shows LA Studio Comp (or its real-gear name) and its St. Distortion -> Legacy has Fuzz Pi and Heavy Dist again, and both sound.
3. **Add both blocks** with the knobs and over USB, on paths 1 and 2. The numbers read back as 834 and 835, the title and the stereo picture are right.
4. **Save, load another preset, load it again:** same block, same values (Key, cuts, two stock knobs). Then a **power cycle**: still the same.
5. Copy and paste the block, move it, bypass it, change it to another block and back. Three snapshots with different values.
6. Favorites: save the block as one, add it from there, delete it again.
7. **Saved defaults:** read the saved default of three stock blocks first. Then "save as user default" on 834, add a new 834: factory settings. The three
   stock blocks' defaults are unchanged. Save and clear one for a stock block: works as always.
8. Sound: the LA Studio Comp checks as on KCA1 (Key = Self against stock, Key = USB 3-4 mono and stereo). DSP use 723 and 1280, as before.
9. The other key blocks: the short check.
10. Last, only with a backup and the owner's yes: HX Edit with a throwaway preset that has 834 in it.

Stop and go back to ALL5 if a preset changes by itself, a stock block loses its default, or the Floor hangs.
