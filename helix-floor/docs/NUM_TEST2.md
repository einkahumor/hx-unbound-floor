# NUM2: user defaults for the block numbers above 832 (`NAM_KEY_NEW_DEFAULTS=1`)

Status: **built and checked offline 2026-12-26. The owner has said yes to the flash once NUM1 has passed; handed to the other session.**
Needs `NAM_KEY_NEW_IDS=1`.

| Tag | What it has | MD5 |
|---|---|---|
| **NUM2** | [NUM1](NUM_TEST1.md) + "save as user default" for the two LA Studio Comp Key blocks | `9db2c17f` |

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

- User defaults are in one file: a record of 290 bytes a number, 833 of them, 236 KB.
- Line 6 keeps 800 KB for it on the memory card (sectors 0x1a0d0d to 0x1a134d). It holds **two copies** of the file, each with room for **1,412 records**.
- A save writes the older copy in full and then a header that makes it the current one. A power cut leaves the old file or the new one.
- So no new place is needed. 36 more records (833 to 868) fit, and all 32 key blocks need only 32.

## How (`floor/more_ids.py`)

- **First save or clear of a new number:** 36 blank records are written behind the 833, in the same save. From then on it is a file of 869 records.
- **Reading:** as stock. Behind the end of the file, Line 6's code already answers "none saved".
- **A new or reset file** gets 869 blank records instead of 833.
- 833 ("no block") and numbers above 868 are never saved.
- 248 bytes of code instead of NUM1's 188. The small code area has 104 bytes left.
- Amp + cab pairs have a file of their own. Not touched.

## Offline checks (2026-12-26, `tests/test_floor_key_defaults.py`)

Line 6's whole file code runs in an emulator, on a memory card made in the test.

- Save, read, clear and power cycle for each number from 834 to 868. All 833 old records stay as they are.
- Saving 835 first: 834 still says "none saved".
- Only sectors in the file's own area change.
- Saving and clearing stock numbers leaves the card byte for byte as NUM1 does.
- Power cut at 12 points of the first save: always the old or the new file, and it goes on working.
- **Back to stock or NUM1 with the longer file:** all stock defaults are there, saving works. Back on NUM2 the new ones are still there.
- NUM1 is unchanged byte for byte (`c8d77d80`) without the flag.
- Whole test suite: 411 passed, none failed, 8 skipped (they need Stomp files or tools that aren't on this computer).
- Not covered: the menu and its messages, and the real card. Only the Floor shows those.

## Checks on the unit (after NUM1 has passed)

**Before:** back up the user defaults (all of them, stock blocks too).

1. Starts up; the owner's presets load; three stock blocks' defaults are as in the backup.
2. LA Studio Comp Key (834): change the knobs, save as user default, add a new one: the saved values. The stereo one (835) still starts with factory settings.
3. The same for 835, and Key Listen on while saving: it comes back Off.
4. Power cycle: both are still there. Read all defaults over USB: every stock block's is as in the backup.
5. Factory default on 834, and clear its user default: factory settings again.
6. Go back to the build before: stock blocks' defaults as in the backup.

Stop and go back if a stock block loses its default or the Floor hangs.
