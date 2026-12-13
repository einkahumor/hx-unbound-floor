# Port plan: Headphones Monitor with Return 3/4 (values 4..7)

Status: **ported 2026-12-11; test 1 (c6105927) passed on the owner's Floor 2026-12-11** ([PHONES_MONITOR_TEST1.md](PHONES_MONITOR_TEST1.md)); test 2 (PHM2 tag, dcd4dc2f) passed 2026-12-11 ([PHONES_MONITOR_TEST2.md](PHONES_MONITOR_TEST2.md)); not
committed. Builder page option H added 2026-12-11 (decision 4). Open: decision 5 (§9). Branch `floor-phones-monitor` (from `main` at `9a20bfc`).
Source: the owner's `helix-floor-nam-lite` personal build, flag `--phones-menu` (its `docs/PHONES_MENU_PLAN.md`;
**passed on the owner's Floor 2026-11-16**, and it has been part of every build there since).

## What the feature does

Global Settings > Ins/Outs > Headphones Monitor (stock setting 158, `phonesSelect`) gets four more values:

| Value | Name | Headphones hear |
|---|---|---|
| 1..3 | Multi / 1/4" / XLR | stock, unchanged |
| 4 | Multi+Ret 3/4 | 1/4" + XLR + digital + FX Return 3/4 |
| 5 | 1/4"+Ret 3/4 | 1/4" + Return 3/4 |
| 6 | XLR+Ret 3/4 | XLR + Return 3/4 |
| 7 | Return 3/4 | Return 3/4 only |

It has three parts:

- **DSP1 system graph** (Entry 5, Blob 0, composite `0x600001`): Return 3/4 link receives and a bus-10 write
  become members 197..201. The stock headphone group moves to 238..242, so the graph has 243 members (cap 245).
  Member 201 is bound to a new root port 48.
- **HD2_AppDSP1 parameter map** (Entry 5, blob 2): 12 new nodes, so that values 1..7 switch ports 36/39/42/45/48.
  Values 1..3 give exactly the stock port writes.
- **Model DB** (Entry 4): `phonesSelect` int max 3 -> 7. **Main program** (Entry 0): one literal (`0x28095260`)
  points the formatter's case 158 at a new 8 x 20 B name list. There are no ARM code changes.

## 1. The switch

- **`NAM_PHONES_MENU=1`**, off by default. It follows this repo's conventions:
  - the `NAM_` prefix, so the firmware map's flag check sees it and the builder page's `setenv` clears it between builds;
  - an `== "1"` test;
  - read once in the module as `ENABLED` (like `screen_mirror`, `ir_filter`).
- Only `build_floor2.py` supports it. `build_floor.py` (13-block layout) and `build_staged.py` refuse it with a clear
  message, so a half build can't happen. A half build would have the ARM names but range max 3: harmless, but confusing.
- Without `-o`, the output name gets `_PHONES`. With the flag off, the name is unchanged.
- First version: **no toggle on the builder page** (`floor-web`); added after test 1, see decision 4 (§9). It would double the reference table (24 -> 48 MD5s),
  and the "back to 1..3 before installing other firmware" rule makes it a personal option. Revisit once it has run on
  a unit from this repo.

## 2. Code layout

New files, all under `helix-floor/` (CONTRIBUTING: keep upstream-origin files' edits small and separate):

| File | From | Changes in the port |
|---|---|---|
| `floor/phones_menu_arm.py` | same name | name list goes to a fixed home (§4), not the cave allocator; `ENABLED` from the env |
| `floor/stage_phones_menu.py` | same name | none expected (imports `stage_model.BLOB0_CAP`, `stage_slots.sums/GRAPHS`: identical here) |
| `floor/stage_phones_ret34b.py` | same name | library for the above (test 2's member table). Stock member records: see §7 (Line 6 data) |
| `floor/test_phones_menu.py`, `floor/test_phones_ret34b.py` | same names | none |
| `docs/PHONES_MONITOR.md` | `PHONES_MENU_PLAN.md` + `HEADPHONES.md` + `PHONES_RET34_TEST2.md` | merged: how it works, addresses, the hardware result of 2026-11-16 (marked as from the other repo's build) |

Small edits to existing files:

- `floor/stage_main.py`, about 8 lines:
  - `import phones_menu_arm` at the top, like the other modules;
  - in `build_e0`: `if phones_menu_arm.ENABLED: log.append(phones_menu_arm.apply(im))`, **after every other module is
    placed** (after `ir_filter.apply`, before the splice);
  - one line in `verify()`.
- `floor/build_floor2.py`, about 8 lines: after `stage_main`, **before** `l6ia_verify`:
  `test_phones_menu.py <stock>`, then `stage_phones_menu.py s4 s4.phones`, then `os.replace`.
  Entries 4/5 are done before DSP_OPT (Entry 2), splash and art (Entries 8/9) and Look A (Entry 0, which asserts every
  other entry unchanged across its own run).
- `floor-web/floor-worker.js`: `helix-floor/floor/phones_menu_arm.py` added to `SOURCES`. Needed because
  `stage_main` imports it, and `tests/test_floor_web_build.py` also counts indented imports. The page's builds don't
  change.
- `docs/firmware_map.json`, then `firmware_map.py doc` to regenerate `FIRMWARE_MAP.md` (§6).

## 3. Byte-identical when off

Ways it's guaranteed:

- every new line sits behind `ENABLED`;
- the stage scripts aren't run when the flag is off;
- `phones_menu_arm` writes nothing on import.

Ways it's verified before any commit:

- the reference mixes, flag unset, built on the PC (`build_floor2.py` with each mix's env, as `floor-worker.js` records):
  - at least `""`, `P`, `M`, `PM`, `PMNL` (+ Look A), and the `plain` mix;
  - every MD5 must equal its `REFERENCE` / `measured` entry;
- `firmware_map.py measure STOCK.hxf` (no `--update`): every module lands where the map says;
- `pytest -m "not slow and not firmware"` and, with `HX_FLOOR_HXF`, the firmware tests.

## 4. Where the name list goes (differs from the source build)

The source put the 160 B list in the seg0 cave. Here the cave is full in most mixes (map `measured`):

| Mix | seg0 cave free | before Look A |
|---|---|---|
| base | 2,004 | 4,268 |
| M / ML | **16** | 1,600 |
| PM / PMNL(+L) | 952 | **4..8** |
| PMNL+filter | 372 | **-8** |

**Recommendation: a fixed home in seg2's unused Entry 2 copy**, the last 160 B, `0x2807bd20..0x2807bdc0`:

- the map's `e2-copy` region: "no code reads", STOCK evidence;
- the NAM tables already live in this copy under `NAM_TABLES_SDRAM=1` (FLOOR evidence);
- it's SDRAM in seg2, the same kind of memory as the stock list at `0x280999f4`;
- no segment grows or moves, so with the flag on, every other module keeps its flag-off address and Entry 0's size
  is unchanged. The only Entry 0 changes are 160 B in dead data and one literal;
- before writing, check that the copy is stock (`E2_COPY_MD5`, as `sdram_tables` does).

Clash: `NAM_TABLES_SDRAM` checks the MD5 of the whole copy as built. First version: **`NAM_PHONES_MENU` excludes
`NAM_TABLES_SDRAM`** (an assert plus the map's `excludes`). Neither the builder page nor the reference mixes use
`TABLES_SDRAM`. A later change can make `sdram_tables` hash only up to `0x2807bd20`.

Alternative (not recommended): the seg0 cave when there's room, else the seg1 tail. It's what was tested. But the
address would depend on the mix, and the list would fit in neither place with M + Look A.

The new home is the one part of the ARM side not tested on the unit. Risk: low (data only, read by stock code).

## 5. Checks carried over and added

Carried over unchanged (they already stop the build on failure):

- `test_phones_ret34b.py`, `test_phones_menu.py` against the stock file:
  - stock checks;
  - truth table 1..7, with 1..3 equal to the stock map's writes;
  - a second application is refused;
  - the list fits its slots.
- `stage_phones_menu.verify` on the real input:
  - `sharc_blob0_check` against `BLOB0_CAP`;
  - only the 3 composite-header words of old Blob 0 change;
  - member types, 201 bound to port 48, DSP1 DM/PM within the heaps;
  - blob 2 unchanged before the map;
  - stock nodes/edges intact except the 4 rewired;
  - size words, truth table, port 48's init record, relocations.
- `phones_menu_arm`: the stock literal and stock list are checked before writing. The written list is read back in
  `stage_main.verify`.
- `l6ia_verify` ALL OK, `bf.slots` (Entry 5 grows ~20 KB, well within its partition), `test_arm_guards.py`,
  `test_ir_title.py`, KernelCheck (unaffected: the stage runs after `stage_kernel`; the member table is appended
  **after** the kernel tables in Blob 0, so their absolute addresses don't move).

New:

- **The stage on this repo's real inputs.** The source only ran it after its own `stage_model`. Here `stage_model`
  differs (NAM Pedal / Lite 16 / 14 add models and blobs). The stage's stock asserts (0x600001 header and records,
  HD2_AppDSP1 length/root, `phonesSelect` record) decide it. Run `stage_phones_menu.py` on the `s4` of the mixes
  `""`, `P`, `M`, `PM` before trusting the port. Also record Blob 0's size against `BLOB0_CAP` for the pedal mixes
  (the kernel tables are larger there).
- **`tests/test_floor_phones_menu.py`** (`firmware` marker, needs `HX_FLOOR_HXF`, in the style of
  `test_floor_tables_sdram.py`):
  - (a) flag off: `stage_main`'s Entry 0 equals the known MD5 for the plain mix;
  - (b) flag on: Entry 0 differs from flag off in exactly the literal and the 160 B;
  - (c) the Entry 4/5 stage passes on a `P` input.
- **Emulator check (optional, cheap here):** run the value-text function in unicorn
  (`tests/test_floor_emulator.py` already has the setup) for ID 158, values 1..7, with the DSP meter's trampoline in
  place. Each must return the new names. This proves the meter's `dm_text` (and later PR #38's `fs_text`) still reach
  stock case 158. **Done 2026-12-11:** `test_value_text_in_emulator` in `tests/test_floor_phones_menu.py` runs the
  stock function from the built Entry 0 (plain and meter mixes): 1..7 give the new names, 1..3 equal flag off, 74
  still answers "On".
- `firmware_map.py check` and `tests/test_floor_web_build.py` pass with the new rows (§6).

## 6. Clashes with this repo's features

| Feature | What it touches | Verdict |
|---|---|---|
| DSP meter (`dm_text`) | trampoline on value text `0x280941c0`, answers 74 / 122, else replays and continues | No clash: case 158's literal `0x28095260` is deeper in the same function, untouched by anyone. Emulator check above |
| Look A (`lp_text`) | re-points the trampoline literal `0x280941c4` at run time, answers 118 / 119 | No clash, same reason. Look A's SDRAM parts go after seg2's end, not into the Entry 2 copy |
| **PR #38** (Global Settings > Unbound, open, currently CONFLICTING) | `fs_text` takes over `0x280941c0`; `fs_limits` on `0x2814ea2c`; `fs_keep` / `fs_saved` carry *its own* IDs over an install; 4 x 2 category grid | No clash expected. 158 isn't a framework ID: its range comes from Entry 4, not `0x2814ea2c` (the map records "-3 for this ID"). We claim no setting ID, and the Ins/Outs page is unchanged. **Note:** 158 isn't carried over an install (stock resets it), so the value is back to its default after every install. Re-run the emulator check once #38 merges |
| DSP_OPT | Entry 2 code groups (reverb/amp/distortion/small kernels) | No overlap (we change Entries 0/4/5). No group names the link-receive (`0x232b`) or bus-write (`0x25e8`) primitives |
| NAM Pedal / Lite 16 / 14 (`stage_model`) | Entries 4/5: new models, composites, blobs; Blob 0 grows | Probably fine (the blob directory is handled; `phonesSelect` is found by name); confirmed only by the dry run in §5 |
| NAM 2-per-DSP / `NAM_PAIR` / `NAM_LB_B0` | DSP1 kernel regions | The 5 added members' DM/PM are checked against the heaps. Cycle cost is small and constant; check DSP B's load on the meter with 1..3 vs 4..7 on the unit |
| `NAM_TABLES_SDRAM` | the Entry 2 copy's MD5 | excluded in the first version (§4) |
| `unbound_info` (`0x4f` `feat`) | the identify table is built into the module | **Don't** add a `phones` feature in v1: a longer table moves the modules after it, and PMNL has 4 B left before Look A |
| DSP1 member cap | 245 (builds at 246/248 failed with -33) | 243 after the port. Any later DSP1 graph feature (e.g. a future Key Listen route) shares the last 2 |
| Setting ID 74 (later Key Listen ports, not this one) | owned here by the DSP meter and PR #38 | noted for later: the source repo's Key Listen Output used 74 |

## 7. Repo bookkeeping

- **firmware_map.json**:
  - flag `NAM_PHONES_MENU` (group `experimental`; `excludes: NAM_TABLES_SDRAM`; floor evidence: "owner's Floor
    2026-11-16, helix-floor-nam-lite build; not yet from this repo");
  - hook: literal `0x28095260`, 4 B, stock `0x280999f4`, `asserts_stock`;
  - region: `phones-names` `0x2807bd20..0x2807bdc0` `within: e2-copy`, and `tables-sdram-zone` ends at `0x2807bd20`;
  - Entry 4/5 rows: `changed_by` + a `stages` row;
  - setting 158's row: limits come from Entry 4's `phonesSelect` record (FLOOR evidence: the menu showed 1..7 after
    that change).
  - Then `firmware_map.py stock STOCK.hxf --update` for the hook's hash.
  - The new modules use no `*_ID = n` constant, so 158 doesn't need a `named_in` row.
- **Line 6 data:** `stage_phones_ret34b.STOCK` / `LISTS` hold 8 stock member records (160 words) and 6 short lists,
  copied from the firmware. CONTRIBUTING says notes and patches carry "addresses, sizes and our own code only", and
  the map stores stock bytes as SHA-256 prefixes. Proposal: read those records from the input and assert their
  SHA-256, keeping only offsets and the few values the stage sets (channels 26/27, bus 10). Same checks, no copied
  data. This is the only real code change to the source modules; the stock-file tests must give the same result
  before and after.
- **Docs:** `docs/PHONES_MONITOR.md`. One line in `README.md`'s build options if there is a list there.
  `floor_builds` gets a row only after a unit test from this repo.

## 8. On the unit (later; owner installs)

- **Before:** set Headphones Monitor to 1..3 on whatever build is installed (values 4..7 exist only in phones builds).
  Back up presets. Recovery: footswitches 6 + 12 at power-on, Updater Offline Mode, with the recovery build or stock 3.80.0.
- **Then:** the source plan's 7 steps:
  - boots, 7 named values;
  - 1..3 stock;
  - 4..6 stock + Return 3/4, 7 Return 3/4 only;
  - with the tuner on, Return 3/4 still plays;
  - the value survives a power cycle;
  - USB / Master Volume / FX loops / DSP load as before;
  - back to 1..3 before installing anything else.
- **Plus:** DSP B on the meter, with values 1..3 vs 4..7. In an L build, the Ins/Outs page looks normal. After #38
  merges, the Unbound pages and the Ins/Outs value text both still work.
- Risk overall: **medium → low**. The DSP part is byte-for-byte the tested stage (if the dry run passes). The new
  parts are the list's home and the neighbours on the value-text chain.

## 9. Decisions (owner, 2026-12-11)

1. **Name-list home: the Entry 2 copy**, fixed address `0x2807bd20..0x2807bdc0` (§4). Not the cave.
2. **`NAM_TABLES_SDRAM`: excluded in v1** (an assert plus the map's `excludes`). `sdram_tables` is not changed.
3. **Stock member records: hashed.** They're read from the input and checked by SHA-256, and no copied Line 6 data
   stays in the code (§7). The stock-file tests must give the same result before and after.
4. **Builder page toggle: later.** In this PR only `phones_menu_arm.py` is added to `SOURCES`, so the page's builds
   don't change. **Done 2026-12-11, after test 1 passed:** option H (off by default) sets `NAM_PHONES_MENU=1` and runs
   `test_phones_menu.py` and `stage_phones_menu.py` after `stage_main`, as `build_floor2.py` does. `REFERENCE` has
   48 MD5s (24 + the same with H, all built on a PC as the page builds them). PMH is test 1's `c6105927`, the only
   entry in `TESTED`. The page states the "back to 1..3" rule at the option and in Install and Recovery.
5. **Upstreaming: this fork only for now.** No PR to `Suddl3/hx-unbound-floor` yet; decide later. **README line added
   2026-12-11** (owner's request): `helix-floor/README.md` has the option under "Optional extras" and the "back to
   1..3" rule there and under "Install and recovery". Upstreaming is still undecided.
