# Helix Floor, LT, Rack, HX Stomp, Stomp XL and HX Effects: what is the same

Made from the 3.80.0 firmware files with `scripts/models/`, 2026-12-24. **Nothing was tested on a unit.** The HX Stomp
column also holds for the HX Stomp XL, except for addresses in the main program ([below](#hx-stomp-xl)). HX One
(3.83.0a) is another platform: other processor, other archive, no SHARC program. Nothing here applies to it.

## In short

| | Rack | LT | HX Stomp | HX Effects |
|---|---|---|---|---|
| Effect models and their graphs | identical | identical | same, other IDs | same, other IDs, no cabs with pan |
| System graph (inputs, outputs, routing) | identical | identical | different | different |
| DSP program: instructions the Floor's match | 99.7% | 99.8% | 93% | 93% |
| Main program: function bytes that match the Floor's | 97% | 96% | 27% | 43% |
| Screen pictures | identical | identical | different | different |
| Flash layout | same + 1 entry | same | different | different |
| **Porting a Floor feature** | addresses + memory layout | addresses | DSP part only | DSP part only |

**Floor, LT and Rack are one product with three address tables. Stomp and FX share the sound, not the user interface.**

## Archive entries

| Floor entry | Rack | LT |
|---|---|---|
| 0, 1 main program | different | different |
| 2 DSP program | different | different |
| 3 small processor | different | different |
| 4 model database | **identical** | only the names of two system models |
| 5 graph library | **identical** | Blob 0 (all graphs) **identical**; blobs 1 and 2 (system parameter maps) differ |
| 6, 7 I/O models and graphs | identical | identical |
| 8, 9 pictures | identical | identical |
| 10 | identical | identical |
| 11 to 14 presets, setlists | identical | different |
| 15 stock cabs | identical, but it is Entry **16** | identical |

- Rack's own Entry 15 is new, probably the Helix Control program.
- The eMMC partition table is the same for Entries 0 to 14, and the cabs are in the same place on all three.
- Stomp: the cabs are identical to the Floor's (Entry 14). FX has no cabs entry.

## Models and graphs

| | Floor | LT | Rack | Stomp | FX |
|---|---|---|---|---|---|
| Models | 863 | 863 | 863 | 864 | 815 |
| also on the Floor, same parameters | | 861 | 863 | 858 | 811 |
| of those, same model ID | | 861 | 863 | **299** | **0** |
| Composites the Floor has too (454 distinct) | | 454 | 454 | 446 of 451 | 443 of 446 |
| DSP primitives | 290 | 290 | 291 | 282 | 281 |

Every model that two units share has the same graph. **Look models up by name, never by ID**, if a tool should cover Stomp
or FX.

## Main program

Automatic matching of functions by their instructions, addresses masked. On LT and Rack over 99.8% of the matches are in
the same order as on the Floor, which supports them. On Stomp and FX the order differs, so single matches there are less
certain.

- Unchanged on LT and Rack: 88 or 89 of the 127 source files that could be identified.
- Changed: mainly `HelixCoreInternal.c`, `appDspFlow.c`, `sq.c`, footswitch and pedal edit views, factory test, `uiDisplay.c`.
- LT only: `performanceView.c`. Rack only: five Helix Control files.
- FX is built from the same sources with its own footswitch views. It lacks 44 of the Floor's files, among them
  `l6Link.c`, `digitalAudioIo.c`, `signalFlowView.c`, `modelListView.c` and `uiDisplay.c`.
- Stomp has no file names in it, so it can't be compared by file.

## HX Stomp XL

A file of its own (MD5 `329e3a26d60d3de1988b6785fa833ee1`), close to the Stomp's:

| Entries | |
|---|---|
| 2 to 9, 14: DSP program, models, graphs, I/O, pictures, cabs | **identical** |
| 0 main program | another build; 2,593 of the Stomp's 2,681 called functions found (92% of the bytes), most of them 11 to 26 KB further on |
| 1 boot image | same size, different |
| 10 | 2 bytes differ |
| 11 to 13 presets | different |

- Anything done in the DSP program, models or graphs on a Stomp fits the XL unchanged. Main-program changes need the XL's
  addresses.
- The XL's main program has names for more footswitches (`BtnFS0` to `BtnFS9`; the Stomp's stop at `BtnFS4`).
- **Check on the method:** `tools/kit_patch_amp.py` has 25 Stomp addresses with their XL counterparts, found earlier in
  another way. The matching gives the same XL address for all 25.
- Our features on the XL: as in the Stomp column below, except look-a 9 / 5 / 9 and browse 0 / 0 / 141.

## Our features

Every main-program hook and DSP rewrite in `firmware_map.json`, looked up in the other models:
**found / found, but the code around it changed / not found**. All addresses: `model_addresses.json`.

| Feature | LT | Rack | Stomp | FX |
|---|---|---|---|---|
| dsp-opt (24 code ranges) | 24 / 0 / 0 | 24 / 0 / 0 | 24 / 0 / 0 | 24 / 0 / 0 |
| nam-core | 24 / 1 / 0 | 23 / 0 / 2 | 12 / 0 / 13 | 4 / 10 / 11 |
| nam-store | 1 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 1 | 0 / 1 / 0 |
| ir-filter | 6 / 0 / 0 | 6 / 0 / 0 | 2 / 1 / 3 | 3 / 2 / 1 |
| amp-list | 2 / 0 / 0 | 2 / 0 / 0 | 1 / 1 / 0 | 1 / 1 / 0 |
| look-a | 21 / 2 / 0 | 21 / 2 / 0 | 7 / 5 / 11 | 4 / 1 / 18 |
| settings | 26 / 3 / 0 | 24 / 2 / 3 | 0 / 2 / 27 | 1 / 3 / 25 |
| bridge-port | 12 / 1 / 0 | 11 / 2 / 0 | 2 / 3 / 8 | 2 / 8 / 3 |
| metronome | 4 / 1 / 0 | 3 / 2 / 0 | 0 / 0 / 5 | 0 / 3 / 2 |
| dsp-meter | 1 / 1 / 0 | 1 / 1 / 0 | 0 / 0 / 2 | 0 / 1 / 1 |
| live-tools | 8 / 0 / 0 | 8 / 0 / 0 | 1 / 1 / 6 | 1 / 1 / 6 |
| clk-stop | 6 / 0 / 0 | 6 / 0 / 0 | 0 / 0 / 6 | 0 / 0 / 6 |
| screen-mirror, unbound-info, dfu-probe, tuner-trails | 6 / 0 / 0 | 6 / 0 / 0 | 4 / 0 / 2 | 2 / 3 / 1 |
| **browse** | 88 / 34 / 19 | 105 / 23 / 13 | 0 / 1 / 140 | 0 / 5 / 136 |

Without browse, LT has every hook, 9 of 126 to be checked by hand. Rack has 121 of 126, also with 9 to check; the missing
five are in the title of the NAM block and in Global Settings. "Not found" means the tool didn't find it, not that it can't
exist.

The stock bytes at a found hook often differ (LT 114 of 205, Rack 119 of 217), because calls and pointers contain
addresses. A check that compares stock bytes needs its own expected bytes per model.

## Memory our builds use

| | Floor | LT | Rack |
|---|---|---|---|
| Cave after segment 0 (to `0x10020000`) starts at | `0x10011870` | `0x100112a8` | `0x10013058` (**6,120 B less**) |
| Segment 1 ends at | `0x1008ba38` | `0x1008ba18` | `0x1008cfb8` (**5,504 B later**) |
| Highest SDRAM address stock uses, about | `0x29822b44` | `0x2982b8cc` | `0x29825834` |
| Free bytes in the DSP program's partition | 16,960 | 17,000 | 15,424 |

- **Rack: Look A can't stay where it is.** Its header is at `0x1008cd00`, inside the Rack's segment 1. The modules after
  segment 1 and the NAM tables at `0x100119a4` have to move too.
- LT: everything fits where it is on the Floor.
- Our SDRAM areas start at `0x29830000`, above stock on all three.

## How to make features carry over

1. **Put as much as possible in graphs and models.** One edit fits Floor, Rack and LT byte for byte (Blob 0 is the same).
2. **Take addresses from a table per model**, not from the source. `model_addresses.json` is the start: `yes` can be used
   after a check of the stock bytes, `check` has to be read first.
3. **Name a hook by its function and position in it**, and find it by matching. That also covers the next firmware version.
4. **Let the build place the modules** from the end of the model's own segments. The fixed addresses are what breaks on the
   Rack.
5. **DSP code: search for the instructions.** All 24 rewrites were found on all six models. Only addresses inside them differ.
6. **Stomp and FX: share the DSP part and the models**, write the user interface part separately.
7. **Order: LT first** (memory layout fits, all hooks but browse's found), then Rack (graphs and database identical, layout
   has to move). Both need someone with the unit to test.

Digital I/O: `DIGITAL_IO_MODELS.md`.

## Running it again

```
export HELIX_FW=~/helix-fw            # outside the repo; Line 6's files never go into it
cd helix-floor/scripts/models
python3 -I run.py unpack floor=<file.hxf> lt=<file.hxf> rack=<file.hxf> stomp=<file.hxf> xl=<file.hxf> fx=<file.hxf>
./run_all.sh                          # matches, writes docs/model_addresses.json
python3 -I run.py compare_data        # entries, models, graphs, primitives
python3 -I run.py digital_readers     # who reads digital in
python3 -I run.py free_memory         # our memory areas on the other models
```

Needs Python 3 and `capstone`.
