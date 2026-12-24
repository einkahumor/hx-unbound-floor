# Headphones Monitor with FX Return 3/4 (`NAM_PHONES_MENU=1`)

Status: **ported, offline checks pass, passed on the owner's Floor from this repo on 2026-12-11** (test 1
`c6105927`, [PHONES_MONITOR_TEST1.md](PHONES_MONITOR_TEST1.md); PHM2 `dcd4dc2f`,
[PHONES_MONITOR_TEST2.md](PHONES_MONITOR_TEST2.md)). The same feature (built by
`helix-floor-nam-lite`'s `build_floor2.py --phones-menu`) **passed on the owner's Floor on 2026-11-16** and has been
in every build there since. This port uses that build's DSP and model-database stage unchanged. The one new part is
where the 8 value names live (below). Port plan and decisions: [PHONES_MONITOR_PORT_PLAN.md](PHONES_MONITOR_PORT_PLAN.md).

**Before installing any other firmware, set Headphones Monitor back to 1, 2 or 3.** Values 4..7 exist only in these
builds.

## What you get

Global Settings > Ins/Outs > Headphones Monitor (stock setting 158, `phonesSelect`):

| Value | Name | Headphones hear |
|---|---|---|
| 1 | Multi | stock |
| 2 | 1/4" | stock |
| 3 | XLR | stock |
| 4 | Multi+Ret 3/4 | 1/4" + XLR + digital + FX Return 3/4 |
| 5 | 1/4"+Ret 3/4 | 1/4" + Return 3/4 |
| 6 | XLR+Ret 3/4 | XLR + Return 3/4 |
| 7 | Return 3/4 | Return 3/4 only |

Values 1..3 give exactly the stock port writes (checked in every build). Return 3/4 stays audible with the tuner on.
Multi is quieter than the others in stock too (port 45, the headphone gains, is on only for Multi); Multi+Ret 3/4
keeps that.

Values 8..11 (Digital In instead of Return 3/4) come with `NAM_PHONES_DIGITAL=1` on top:
[PHONES_DIGITAL_PLAN.md](PHONES_DIGITAL_PLAN.md).

## Build

```bash
NAM_PHONES_MENU=1 <the mix's other NAM_* settings> python helix-floor/floor/build_floor2.py <stock .hxf>
```

- Only `build_floor2.py` supports it. `build_floor.py` and `build_staged.py` refuse the flag, so no build can have
  the names without the DSP part.
- It excludes `NAM_TABLES_SDRAM` (both use the Entry 2 copy; that flag hashes the whole copy).
- Without `-o`, the output name ends in `_PHONES.hxf`. With the flag off, every build is byte-identical to one
  without this code.
- On the builder page (`floor-web`) as option H, "Headphones Monitor 4..7", off by default (added 2026-12-11). The
  page runs the same steps as below. Its PMH build is test 1's `c6105927`, the same file, so PMH is marked as run on
  a Floor. The page repeats the "back to 1..3" rule beside the option and in its install and recovery steps.

Steps, in `build_floor2.py`: `stage_main` (with the flag: the names and the literal), then `test_phones_menu.py` on
the stock file, then `stage_phones_menu.py` on Entries 4 / 5, then `l6ia_verify` and the rest as usual (DSP_OPT,
splash, art, Look A come after and don't touch Entries 4 / 5).

## How it works

Headphones Monitor only switches root parameter ports of DSP1's system graph (`0x600001`), which decides which
members run. In stock, port 36 enables the 1/4" write into headphone bus 10, 39 the XLR one, 42 the digital ones and
45 the headphone gains. The new Return 3/4 write (member 201) gets a new **port 48**, and the parameter map computes:

| Port | On for values | Stock |
|---|---|---|
| 36 (1/4" -> bus 10) | 1, 2, 4, 5 | 1, 2 |
| 39 (XLR -> bus 10) | 1, 3, 4, 6 | 1, 3 |
| 42 (digital -> bus 10) | 1, 4 | 1 |
| 45 (headphone gains) | 1, 4 | 1 |
| **48 (Return 3/4 -> bus 10)** | 4, 5, 6, 7 | (new) |

### Entry 5, Blob 0: DSP1's system graph (`stage_phones_ret34b.py`, `stage_phones_menu.py`)

A new member table is appended to Blob 0 and the composite header repointed; nothing already in Blob 0 moves:

| Members | What |
|---|---|
| 0..196 | stock 0..196 |
| 197, 198 | LinkPort_Receive ch 26 -> b4, ch 27 -> b5 (fillers, as 199 / 200) |
| 199, 200 | LinkPort_Receive ch 26 (Return 3) -> b4, ch 27 (Return 4) -> b5 |
| 201 | stereo bus write b4 / b5 -> bus 10, bound to root port 48 (a connection record copied from member 177's) |
| 202..237 | stock 202..237 |
| 238..242 | stock 197..201, the headphone group (read bus 10, gains, Headphone_Out), moved to the end |

So the graph has 243 members (DSP1's cap is 245: builds at 246 / 248 failed with -33) and 49 root ports.
DSP1's DM / PM stay within the heaps `stage_slots2` sizes (the source measured 19,179 / 8,638 of 19,213 / 8,638:
PM has no margin, and the stage asserts it). The stage appends 4,865 words after the NAM kernel's tables. Blob 0
then has 93,042 words left below `BLOB0_CAP` in the base / M mixes and 83,182 in the P mixes (measured 2026-12-11).

The stock member records the stage copies (58, 59, 177, 197..201) are read from the input and checked by SHA-256,
so the code holds no Line 6 data.

### Entry 5, blob 2: `HD2_AppDSP1`'s parameter map

Twelve new nodes, all copies of node templates in the same map: `== 4/5/6/7` (op 67) from input node 102, seven
ORs (op 88), and W48, a write of root port 48 (op 1). The writers of ports 36 / 39 / 42 / 45 (nodes 106, 105, 104,
163) are rewired to the new ORs. As in hxtra's `patch_comp.blob_add_knobs`, the new node / edge / input / slot tables
are appended to the map and the header points at them; the size words are recomputed; the init records and the
relocation list are rebuilt after the map, plus one root init record giving port 48 its default, 0 (off). The two
moved members anything names (the headphone gains) are renumbered: blob 2 words 58, 60, 3022, 3026.

### Entry 4: `phonesSelect`'s range

`HD2_AppDSP1`'s `phonesSelect` record (found by name; `0x81bcc` in every mix measured): int max **3 -> 7**. The I/O
store reads the limits from here at boot. Setting 158's limits don't come from the settings limits function
`0x2814ea2c` (it returns -3 for this ID).

### Entry 0: the value names (`phones_menu_arm.py`, in `stage_main`)

- A new 8 x 20 B name list (slot 0 unused, as stock) at **`0x2807bd20..0x2807bdc0`**, the last 160 B of seg2's
  unused copy of Entry 2 (firmware map region `e2-copy`: no code reads it). The copy is checked to be stock (MD5)
  before the write.
- The value formatter's literal for setting 158, `0x28095260` (loaded only by `0x28094ff6`): `0x280999f4` (the
  stock list) -> `0x2807bd20`. The formatter already indexes the list as `list + value * 20`. No ARM code changes.

**Difference from the source build:** there the list went into the seg0 cave. Here the cave is nearly full in the
meter / Look A mixes, so the list has one fixed home in every mix. No segment grows, so with the flag on every other
module keeps its flag-off address. Entry 0 differs from flag off in exactly the literal, the 160 B and the image CRC.
This home is the one part not yet run on a unit. Risk: low (data only, read by stock code).

The DSP meter's and Look A's value-text trampoline (`0x280941c0`) sits earlier in the same function; case 158's
literal is deeper in and untouched by them. No ARM code branches on the Headphones Monitor value.

## Checks

In every flag-on build (each stops the build on failure):

- `test_phones_ret34b.py`, `test_phones_menu.py` on the stock file: stock checks, truth table 1..7 (1..3 = the stock
  map's writes), a second application refused, the list fits its slots.
- `stage_phones_menu.verify` on the real input: `sharc_blob0_check` against `BLOB0_CAP`; only the 3 composite-header
  words of old Blob 0 change; member types; 201 bound to port 48; DSP1 DM / PM within the heaps; blob 2 unchanged
  before the map; stock nodes / edges intact except the 4 rewired; size words, truth table, port 48's init record,
  relocations.
- `phones_menu_arm`: the stock literal, the stock list and the Entry 2 copy checked before writing, read back in
  `stage_main.verify`.
- `l6ia_verify` ALL OK, partition sizes at pack (Entry 5: 14.85 of 16.25 MB in PM).

Tests: `tests/test_floor_phones_menu.py` (the firmware ones need `HX_FLOOR_HXF`): the name list and the Entry 0
write on a fake image; the builds' refusals; flag off = main's pinned Entry 0 MD5s; flag on differs only in the
literal, the list and the CRC; the Entry 4 / 5 stage on a NAM Pedal / Lite 16 / 14 (P) input; the firmware's own
value-text function (`0x280941c0`) run in unicorn on the built image names values 1..7 with the new list, also behind
the DSP meter's trampoline, which still answers ID 74 (needs unicorn).

Port checks (2026-12-11, offline):
- The source stage ran unchanged on this repo's `s4` for the builder mixes `""`, P, M, PM.
- The ported stage gives byte-identical Entries 4 / 5 to the source's, on the stock file and on a P `s4`.
- Flag off, the mixes `""`, P, M, PM, PMNL build byte-identical to the tree before the port.
- Flag on, they build through Look A, with only Entries 0, 4 and 5 changed.
- `firmware_map.py measure` places every module as before.

## On the unit (owner installs)

**Before:** Headphones Monitor to 1..3 on the installed build; back up presets. Recovery: footswitches 6 + 12 at
power-on, Line 6 Updater in Offline Mode, with a known-good build or stock 3.80.0. Headphone level at minimum.

1. Boots; Headphones Monitor lists the 7 values with their names.
2. Values 1..3 behave as stock: no Return 3/4 in the headphones.
3. 4..6: the stock source plus Return 3/4; 7: Return 3/4 only.
4. Tuner on with 4..7: the return stays.
5. Power cycle: the chosen value is kept.
6. USB playback, Master Volume, FX loops, DSP load as before (also: DSP B on the meter, 1..3 vs 4..7).
7. In an L build, the Ins/Outs page looks normal.
8. Set back to 1..3 before installing anything else.

Value 158 isn't carried over an install (stock resets it), so it's back to its default after every install.

## Result on the unit (source build, 2026-11-16): PASS

From `helix-floor-nam-lite` (names in its seg0 cave, otherwise the same):
- It boots, and the menu lists all 7 values with their names. The menu uses the int max, so Entry 4's display
  labels were not needed.
- Every value sounds as in the table, and Return 3/4 stays audible with the tuner on.
- The value survives a power cycle.
- USB playback is heard on 1..6, not on 7 (Return 3/4 only), as wanted.
- Before that, test build 2 (Return 3/4 always in the headphones, members as above) passed too. Return 3 is left,
  Return 4 right; there's no path 2 leak; Master Volume and FX Loop blocks on Return 3/4 work; DSP load looked
  normal.
