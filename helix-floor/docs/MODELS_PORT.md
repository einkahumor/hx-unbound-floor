# HX Unbound for the Helix LT and Rack, from the Floor's builder

Status 2027-01-01: **the page builds HX Unbound for both. It runs on an LT and, since the fix below, on a Rack.**

## On real units (testers, upstream's issues #64 and #65)

| Model | Build | MD5 | Result |
|---|---|---|---|
| Rack (samuellloydshelby) | 1: only the fixes, tag STEP1 | `e2ecc516` | starts, shows the tag, connects to stock HX Edit, normal |
| Rack (samuellloydshelby) | 2: HX Unbound with every box off, tag STEP2 | `0a396285` | **hangs at the start** |
| LT (Jester27) | 1: only the fixes, no tag | `e05cf675` | installs, all seems normal in a quick test |
| LT (Jester27) | 2: HX Unbound with every box off but the fixes (`UKBO`), no tag | `14330f27` | **runs**: starts, presets rebuilt; old and newly converted NAM IRs play; the Hard Gate from Sidechain is there and its Sidechain knob changes the input |
| LT (Jester27) | 3: + boot screen, DSP meter, Focus View, names | `536da4d8` | **runs**: the meter shows P1 and P2, the names switch, Home still goes between Edit and Play; **the boot screen stays Line 6's**: the option replaces the Floor's picture (372), the LT and Rack have their own (370, 371) |
| Rack (samuellloydshelby) | 2 again, with the fix below, tag STEP2B | `8ec2c663` | **runs** (2026-12-30): full start; a converted capture plays; the Hard Gate from Sidechain is there and its Sidechain knob changes the input |
| Rack (samuellloydshelby) | 3: + DSP meter, Focus View, names, without the fixes (`MNKBOH`), tag STEP3 | `230cc806` (made again here from `dbc55c0b`: the same) | **runs** (2026-12-30): the meter shows 33/75 for one NAM A2 Lite block and 66/75 for two on a path, the names switch; Focus View and Headphones Monitor are in it, not reported |
| LT (Jester27) | 3 again, a closer look | `536da4d8` | the meter shows 0/75 on both paths for an empty preset, 33/75 with one NAM A2 Lite block; with Focus View on and no pictures loaded, Home flashes through the chain, an empty chain and the presets; off again, Home works as before |
| LT (Jester27) | 4: + Pedal and Lite blocks (`SPMNUKBO`) | `265c62d9` (our reference) | **starts** (2026-12-30): all four NAM choices are in the list; A2 Lite plays; Pedal, Lite 16 and Lite 14 not tried (no captures for them on a Mac) |
| LT (Jester27) | 5: + IR/NAM filter (`SPMNIUKBO`) | `2b8d20ee` (made again here from `dbc55c0b`: the same) | **runs** (2026-12-30): "working fine", NAM blocks list only captures, IR blocks only IRs |
| LT (Jester27) | 6: + new screens (Look A), without the names (`SPMLIUKBO`) | `347b581a` (made again here from `dbc55c0b`: the same) | **starts** (2026-12-30), but no change seen on the screen. Not known why: whether it asked for a look at the first start, and what Unbound: Interface says, is not reported |

**The Rack's hang (2026-12-30): a fault found and fixed offline, and with the fix (STEP2B) it starts.** The update finished and
the Rack restarted, then stood at "Will restore select Factory Settings..." with the red progress line full, 10 minutes long. After a power
cycle: no message, the line full again, and stuck. The tester went back to Nekoshin00's port.

- **Heap 6 lay on the Rack's own DSP code.** Every build with HX Unbound moves the DSPs' Heap 6 behind the program's code in DDR2, and the
  start clears it. That code ends at `0x30dac0` on the Floor and the LT, at `0x30dc32` on the Rack; the build kept the Floor's `0x30dac0`, so
  the start wiped the last 370 words (instructions `0x61b580..0x61b864`; tables at `0x2008f6..0x200916` point into them).
- It fits all that ran and did not: the Rack's step 1 leaves Heap 6 alone, the LT's code ends where the Floor's does. Nekoshin00's port,
  which runs on a Rack, has Heap 6 at `0x30dc40` ("Rack's LDR data in DDR2 ends at 0x30dc32").
- How it got through: `rack.json` had the number under `numbers_open` (no answer found), and nothing read that list.
- Now: Heap 6 at `0x30dc40..0x325f73` and what follows it from `0x325f80`, worked out from the model's own file (`relink.Dsp.code_ends`);
  `stage_model.expand_blob0` stops a build whose Heap 6 lies on anything the DSP program loads; a test names every number still open, with why.
- Against the file that hung, the same mix and tag differ in three words of Entry 2: Heap 6's start, end and clear start.
- Nothing else that the build adds to the DSP program lies on the Rack's own. (`scripts/dsp_overlap.py STOCK BUILT` says so for any build.) Headphones Monitor, the first suspect, has not run on a Rack yet.
- Not covered offline: no emulator here starts the DSPs. The emulator also stops on the Rack as it opens the model database, with the stock
  file as well (34 tests, below).

| Option | LT | Rack |
|---|---|---|
| Plain (NAM A2 Lite, faster DSP code, browsing settings) | builds | builds |
| Boot screen, Pedal and Lite blocks, DSP meter, Focus View, names, IR/NAM filter, fixes, pedal over USB | builds | builds |
| Sidechain blocks, SC Listen Output (in every build since 2026-12-28) | builds (the Sidechain list says "No Aux", "No Mic", "No Ret 3" ..) | builds |
| Headphones Monitor with Return 3/4 (in every build that can have it) | no Return 3/4 there | builds |
| New screens (Look A), live look | builds; start, home and browsing checked in the emulator | not enough fast memory (about 5.5 KB) |
| NAM store | builds, **not on the page**: it writes the memory card raw, and how these models use theirs is not checked | the same |
| NAM Full | not yet (its DSP program does not fit) | not yet |
| Metronome | not yet: its mode is drawn on the Floor's strips and rings | not yet |

Emulator tests (`models/run_tests.py FLOOR.hxf MODEL.hxf --builds DIR`, 2026-12-28, now with a build of each model): of the 2,399 single
tests that pass on the Floor here, **about 1,450 pass on the LT and 944 on the Rack**. Most of the others don't run there: they compile
code of their own for the Floor, or need a part the model does not get (NAM Full, the store, the Rack's Look A). Of the LT's about 100 failures:

| Tests | Why they fail |
|---|---|
| 53, Home and Focus View | the LT's Home button does something else (below) |
| 30, the home wheel's traces | they name the Floor's addresses; against the LT's own stock firmware all 15 traces are the same |
| about 15 | they read NAM Full's or the store's part, or expect the Floor's file or order |

2026-12-29, with upstream's #128 merged in: Focus View's pictures of the inputs and outputs draw on both as on the Floor (all 50 tests; both models
number their inputs and outputs as the Floor does). Browsing, Focus View and the title row fail in the same places as before.

On the Rack 34 more stop as the emulator opens the model database, with the Rack's stock file as well. Six real faults were found with these
tests and fixed; an emulator does not replace a unit.

| Fault (found 2026-12-26, the last one 2026-12-28; before any build was given out) | Where |
|---|---|
| A module's branches to the stock code kept the Floor's targets: the DSP meter's settings notice would have hung the unit | LT, Rack |
| The stock's memory goes on past the second screen buffer: Look A's level bars and tuner screen kept the Floor's addresses | LT |
| Four variables (the app's key and encoder listeners among them) taken for code | Rack |
| Focus View took the Home button, the LT's only way between Edit and Play view: it starts switched off there | LT |
| Look A's start left the LT in Play view | LT |
| Look A's IN / OUT tiles and level bars read the wrong inputs and outputs: the compiler had added to an address with an OR, which only the Floor's allows | LT |

## Why it can work

The three models' 3.80.0 programs are one source, linked three times. Compared from the stock files:

| Part | LT | Rack |
|---|---|---|
| Main program (Entry 0), lines up with the Floor's | 93% to 100% of each segment | 93% to 100%, one 12 KB data segment 33% |
| Places we patch (hooks), found by themselves | 290 of 334 | 313 of 334 |
| of those, with other code there | 2 | 1 |
| DSP program (Entry 2), lines up | 99%, moved by up to 0x26 parcels | 99.9%, moved by 0, 3, 4 or 6 |
| Models, graphs, model blobs (Entries 4, 5, 11, 14) | nearly the Floor's: other sizes, not compared yet | the Floor's, byte for byte |
| Entries 6 to 10 | the Floor's, byte for byte | the Floor's, byte for byte |

`helix-floor/models/relink.py` makes this comparison and answers "where is this Floor address there"; `tests/test_models_relink.py`.

## What others have

- **LT: [LoyK/hx-unbound-lt](https://github.com/LoyK/hx-unbound-lt)** (branch lt-port, 3d21abf, 2026-12-22, GPL-3.0): this builder at
  upstream d2aa6b1 with LT addresses by hand (`--lt`). Ran on an LT: NAM A2 Lite, the NAM store, DSP meter, settings pages; Look A
  and pictures in part. Not: NAM Full, IR filter, clock fix, metronome, browsing, the NAM knobs. Our finder gives the same address
  for 291 of its 356; 22 differ (some by its own choice of another function), 43 it does not answer.
- **LT: [andreidevs/helix-lt-nam](https://github.com/andreidevs/helix-lt-nam)**, **Rack:
  [Nekoshin00/helix-rack-nam-lite](https://github.com/Nekoshin00/helix-rack-nam-lite)**: NAM A2 Lite, November; both ran on a unit.
- Upstream's issues #64 (Rack) and #65 (LT): owners there offer to test. Upstream itself has Floors only.

## How: one builder, the addresses per model

Not a copy of the builder per model, and no `if LT` at each address: upstream changes too fast for both.

1. `relink.py` finds the addresses (done).
2. A table per model (`models/lt.json`, `rack.json`): every stock address the builder's sources name, found by the tool, checked
   by shape, the rest by hand with the reason.
3. The builder's stages run as they are, with their stock addresses read through that table. An address without an entry stops the
   build. The checks of stock bytes stay: they compare with the model's own bytes at a place of the same shape.
4. The prebuilt modules (`m4/*.bin`): their addresses are exchanged in the finished code, no compiler needed. A compiler hides them
   in more ways than a word: an address made from another (`add r1, r5, #0x358`), negated ones in range checks, tables it worked
   out, one `movt` for two addresses, an addition written as an OR or a bit insert because the Floor's address has zeros there
   (`tests/test_models_bits.py`). `derived.py` follows the registers through the code, Floor and model side by side; where a sum
   comes out wrong, a detour behind the module's end makes the right address, and such an OR becomes an `add`.
5. The page offers a model only the options that build for it and pass the same checks as the Floor's.

Use: `models/build_model.py MODEL.hxf --mix SPMNU -o OUT.hxf`; the tables again after a source changed:
`models/build_model.py --table FLOOR.hxf MODEL.hxf` (30 s, needs capstone); a test on a model's program:
`models/build_model.py --run MODEL.hxf floor/test_x.py MODEL.hxf`, all of them: `models/run_tests.py FLOOR.hxf MODEL.hxf`; the page's
reference files: `scripts/builder_references.py --model MODEL.hxf`. A real difference between the models is data in the Floor's
source, chosen by the environment's `HELIX_MODEL` (`input_tap.MISSING`).

## What differs and needs care

- **Room.** Free space after segment 0: Floor 59,280 bytes, LT 60,760, **Rack 53,160**. Rack builds with much in them need
  `NAM_TABLES_SDRAM=1`, and modules with a fixed place in 0x10011870..0x10013058 need another one there.
- **Screens and controls.** LT: no scribble strips. Rack: neither strips nor rings, another front panel.
- **The LT's two home views.** Edit (0) and Play (8), each reached by Home, the last one kept in setting 0x4A
  (`floor/test_lt_home.py`). What a prebuilt module does otherwise there is in `build_model.py` OTHER.
- **Memory above the screen buffers.** The stock's own ends at 0x29822B44 on the Floor, about 0x2982B8CC on the LT; ours begins at
  0x29830000 on all three.
- **Inputs.** The LT's own input list has no Aux, Mic, Return 3, Return 4 and Return 3/4 (read by running it); the numbers are the
  Floor's. A preset's Key keeps its number on every model.
- **Jumps.** Some patched places are not word aligned there, so a jump goes by a relay at 0x2807A800 (`arm_guards.site_jump`).
- **Memory card.** The LT and Rack may lay theirs out differently: a read-only look at one unit comes before the NAM store.
- **Rack's primitive table** has one row more than the Floor's; ids are the same.
- **LT's model database** is 56 bytes shorter and its Entry 15 is the Floor's; the Rack's Entry 15 is short.
- **DSP cost and long runs:** measured on Floors only.

## Before anyone installs one

A build passes every offline check the Floor's passes; the owner knows the model's own update mode and has the stock file; the first
build is the smallest one. Nobody is asked to install anything before that.
