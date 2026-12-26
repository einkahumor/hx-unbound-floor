# HX Unbound for the Helix LT and Rack, from the Floor's builder

Status 2026-12-26: **feasible; started. No build for either model yet, nothing has run on a unit.**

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
4. The prebuilt modules (`m4/*.bin`): their addresses are words in them, exchanged the same way. Modules in C can hide an address
   as another one plus an offset: those need compiling again per model (zig).
5. The page offers a model only the options that build for it and pass the same checks as the Floor's.

Order: Rack first (its models and graphs are the Floor's), plain mix; then the LT; then option by option.

## What differs and needs care

- **Room.** Free space after segment 0: Floor 59,280 bytes, LT 60,760, **Rack 53,160**. Rack builds with much in them need
  `NAM_TABLES_SDRAM=1`, and modules with a fixed place in 0x10011870..0x10013058 need another one there.
- **Screens and controls.** LT: no scribble strips. Rack: another front panel. The new screens (Look A) come last, if at all.
- **Rack's primitive table** has one row more than the Floor's; ids are the same.
- **LT's model database** is 56 bytes shorter and its Entry 15 is the Floor's; the Rack's Entry 15 is short.
- **DSP cost, long runs, recovery:** measured on Floors only.

## Before anyone installs one

A build passes every offline check the Floor's passes; the owner knows the model's own update mode and has the stock file; the first
build is the smallest one. Nobody is asked to install anything before that.
