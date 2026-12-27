# NUM1: block numbers above 832 (`NAM_KEY_NEW_IDS=1`)

Status: **passed on the Floor on 2026-12-26.** HX Edit (item 10) was not tried, the owner didn't agree to that.

**Result** (other session, its merged build `d99bfab7`, flashed 21:50 to 22:08 UTC): suites R+E 43 pass, 0 fail, 2 skipped. 834 and 835: save, reload, power cycle, menus,
add, move, swap, copy, two snapshots, favorite: all good. LA Studio Comp by sound 6 of 8; the other two are the known one, the mono block hears half the
level when only one key side has a signal. The other key blocks 111 of 112: Autofilter Key stereo (452) missed "other sources move it" by 1.6 dB. That is scatter of the
check, not a fault: in the repeat 452 passed and 451 missed instead (2.1 dB, limit 2).

The Floor has ALL5 on it, the other session's mix of everything, so that is the build to go back to. Needs `NAM_KEY_STUDIO=1` and `NAM_TABLES_SDRAM=1`.

| Tag | What it has | MD5 |
|---|---|---|
| **NUM1** | SDK1, with LA Studio Comp on numbers of its own | `c8d77d80` |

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
- **Saved defaults** ("save as user default") are in a file with one record a number, 0 to 832. **Its three functions check nothing.** In NUM1
  a number above 832 never gets to the file.
  - Corrected 2026-12-26: this sheet said that 834 would read and write what lies behind the file. It wouldn't: the file's area has room for 1,412
    records, and the file code stays inside it. The real fault of the first NUM1 (`1a9b47fd`, never given out) was smaller: with a default saved for
    835 only, 834 would have started with junk values. NUM2 gives these blocks saved defaults: [NUM_TEST2.md](NUM_TEST2.md).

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
