# NUM2: user defaults for the block numbers above 832 (`NAM_KEY_NEW_DEFAULTS=1`)

Status: **NUM2 FAILED on the unit 2026-12-27, one fault, see below. NUM2C, the corrected build, PASSED on the unit 2026-12-27** (scripted; results at the end).
Needs `NAM_KEY_NEW_IDS=1`.

| Tag | What it has | MD5 |
|---|---|---|
| **NUM2** | [NUM1](NUM_TEST1.md) + "save as user default" for the two LA Studio Comp Key blocks | `9db2c17f`: **don't flash it any more** |
| **NUM2C** | NUM2 with the file filled from its real end | `05738316` |

## What went wrong with NUM2 (2026-12-27)

- After the first save, 21 stock blocks had a saved default that nobody had saved, and it was empty: 812 to 832 (newer amps, preamps, cabs, the Teardrop wah).
  834 and 835 worked, and the three defaults saved before were untouched. The other session compared all defaults with the backup and stopped there.
- **Cause, my mistake:** NUM2 filled the file from record 833 on, without looking where it ends. The owner's file ends after record 811: an older
  firmware made it, with fewer blocks. The gap became zeros, and a record that begins with 0 means "a default is saved".
- My test card had a file made by 3.80, with all 833 records. That is why no test saw it.
- **Fix in NUM2C:** the first save or clear of any block fills the file from its real end up to 868. One rule for new and stock numbers.
- **Stock 3.80 has the same fault by itself:** on a file from older firmware, saving a default for block 820 makes 812 to 819 turn up as saved (seen in the
  emulator). NUM2C doesn't.
- **What it did in practice:** little. Every one of these blocks that can be placed alone still loaded with factory values (four "With Pan" cabs can't be placed alone).
- **Cleaning the Floor: done.** The Floor's own USB command "clear user default" for each of 812 to 832 (operation 111, handler `0x280eefa4`, which calls `0x28127180`; body as
  for 109 = read: {64: number, 106: false}; 110 saves). The defaults are exactly as before the flash again. Script in the other session's tree: `default_gap.py`.
- The owner's file is 869 records long now. So the lengthening itself can't be tested again on this Floor. The offline tests do it with files of 700, 812 and
  832 records; the old NUM2 fails them.

## The build that goes on the unit (merged tree, 2026-12-26)

```
NAM_KEY_NEW_IDS=1 NAM_KEY_NEW_DEFAULTS=1 build_floor2.py <stock 3.80.0> --mix SPMNUKGXYABERJTQ367891Z420H --tag NUM2
```

| Build | MD5 | Log |
|---|---|---|
| **NUM2** (`Helix_Floor_ALL_NUM2.hxf`) | `6456c581a56a9885845eed86a3aadd5d` | `build_num2.log` |
| NUM1 again, same tree without the new flag | `d99bfab7`: byte for byte the one that passed | |
| Recovery: NUM1, then ALL5 | `d99bfab7`, `2ea1ac70` | |

- NUM2 against NUM1: only Entry 0, 12 places, all explained (tag, the code at 0x28070DC4, the record count 833 -> 869, the detours moved from the
  start of the three functions to the two seeks).
- `test_floor_key_defaults.py` on the two finished files: 10 passed. `test_floor_more_ids.py` against SDK1: 6 passed, 1 skipped, 1 failed for a known reason
  (the two files have different tags). Page references: all 20 the same.
- Stock's save, clear, seek and new-file code read again in the disassembly by hand: agrees with this sheet.

## What the Floor's storage looks like

- User defaults are in one file: a record of 290 bytes a number, 833 of them if 3.80 made it (236 KB), fewer if an older firmware did.
- Line 6 keeps 800 KB for it on the memory card (sectors 0x1a0d0d to 0x1a134d). It holds **two copies** of the file, each with room for **1,412 records**.
- A save writes the older copy in full and then a header that makes it the current one. A power cut leaves the old file or the new one.
- So no new place is needed. 36 more records (833 to 868) fit, and all 32 key blocks need only 32.

## How (`floor/more_ids.py`)

- **First save or clear of any number** (NUM2: of a new one): blank records are written from the file's end up to 868, in the same save. From then on it is a
  file of 869 records.
- **Reading:** as stock. Behind the end of the file, Line 6's code already answers "none saved".
- **A new or reset file** gets 869 blank records instead of 833.
- 833 ("no block") and numbers above 868 are never saved.
- 252 bytes of code instead of NUM1's 188. The small code area has 100 bytes left.
- Amp + cab pairs have a file of their own. Not touched.

## Offline checks (2026-12-26, `tests/test_floor_key_defaults.py`)

Line 6's whole file code runs in an emulator, on a memory card made in the test.

- Save, read, clear and power cycle for each number from 834 to 868. All 833 old records stay as they are.
- Saving 835 first: 834 still says "none saved".
- Only sectors in the file's own area change.
- Saving and clearing stock numbers gives the same defaults as NUM1 does.
- Files of 700, 812 and 832 records, a new or a stock number saved or cleared first: nothing turns up that wasn't saved.
- Power cut at 12 points of the first save: always the old or the new file, and it goes on working.
- **Back to stock or NUM1 with the longer file:** all stock defaults are there, saving works. Back on NUM2 the new ones are still there.
- NUM1 is unchanged byte for byte (`c8d77d80`) without the flag.
- Whole test suite: 418 passed, none failed, 8 skipped (they need Stomp files or tools that aren't on this computer).
- Not covered: the menu and its messages, and the real card. Only the Floor shows those.

## Checks on the unit

**Before:** the clean-up above is done; back up the user defaults (all of them, stock blocks too). After every save and clear: read all defaults, and only the
one in question may have changed.

1. Starts up; the owner's presets load; three stock blocks' defaults are as in the backup.
2. LA Studio Comp Key (834): change the knobs, save as user default, add a new one: the saved values. The stereo one (835) still starts with factory settings.
3. The same for 835, and Key Listen on while saving: it comes back Off.
4. Power cycle: both are still there. Read all defaults over USB: every stock block's is as in the backup.
5. Factory default on 834, and clear its user default: factory settings again.
   Save and clear one for a stock block, then for 832 (the last one): the same.
6. Go back to the build before: stock blocks' defaults as in the backup.

Stop and go back if a stock block loses its default or the Floor hangs.

## Results (2026-12-27, builds of `hx-unbound-for-all-ngk`)

| Build | MD5 | Flashed (UTC) | Result |
|---|---|---|---|
| NUM2 | `6456c581a56a9885845eed86a3aadd5d` | 2026-12-26 23:52 to 2026-12-27 00:12 | **FAILED** at the first save |
| NUM2C | `e8ee8ef6884aedbe5e06b244806b9023` | 2026-12-27 00:44 to 01:03 | **PASSED** |

| Check | NUM2 | NUM2C |
|---|---|---|
| Starts, suite R | pass | pass |
| Presets, favorites, IRs, setlists, saved defaults after the flash | as in the backup | as in the backup |
| A default saved on 834, then 835 | right values, Key Listen stored as off; **812 to 832 turned up as saved, empty** | right values, no other default changed |
| The same for stock blocks 831 and 120 | pass (after the clean-up) | pass |
| Cleared again (Factory Default) | pass | pass, each alone |
| Power cycle with both saved | pass | not done: with NUM3 |
| Suites R and E, all key blocks | not run | 43 PASS, 0 FAIL, 2 SKIP |
| LA Studio by sound | not run | 6/8, the two known one-sided misses |

- **Clean-up:** the 21 empty records were cleared with the Floor's own command 111 (`{64: model, 106: false}`, handler `0x280eefa4`, which calls `0x28127180`):
  `floor/auto/default_gap.py` on `floor-unit-checks-usb`. 812 alone first, all defaults compared, then the rest. Everything as before the flash.
- With the empty records there, each of 812 to 832 that can be placed alone still loaded with factory values.
- 832 itself (a "With Pan" cab) can't be placed alone, so 831 stood in for it.
- Step 6 (back to an older build) was not done.
