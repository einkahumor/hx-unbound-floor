# Sidechain/Key blocks (`NAM_SIDECHAIN=1`)

A new folder in Dynamics, **Sidechain/Key**, for blocks whose key (sidechain) signal can come from any input.
Step 1 has one block: **Hard Gate Key**, Hard Gate Mono plus a **Key** parameter. The stock Hard Gate stays
stock, so a preset that doesn't need a key pays nothing extra.

Ported from the owner's Hard Gate Mono key work in helix-floor-nam-lite (builds GK3..GK33), redesigned as a separate
block family on one new DSP primitive, **InputTap**. Plan: nam-lite `helix-floor/docs/GATE_KEY_PORT_PLAN.md`
(approved 2026-12-14). Sidechain doesn't depend on Headphones Monitor (`NAM_PHONES_MENU`).

## On the unit

- **Dynamics → Sidechain/Key → Hard Gate Key.** Its knobs are Hard Gate's (Open, Close, Hold, Decay, Level) plus
  **Key**.
- **Key** picks what the gate listens to:

  | Index | Key | Index | Key |
  |---|---|---|---|
  | 0 | Self (default: as stock Hard Gate) | 10..17 | USB 1..8 |
  | 1 | Guitar | 18 | Variax |
  | 2 | Aux | 19 | Variax Mags |
  | 3 | Mic | | |
  | 4..7 | Return 1..4 | | |
  | 8, 9 | S/PDIF L, R | | |

  Presets store the index, so this order is final: new sources are only ever added at the end.
- **Preset id 382**, DSP cost **140** (Hard Gate: 115).

### Key Low Cut / Key High Cut (`NAM_KEY_FILTERS=1`, step 2, needs `NAM_SIDECHAIN=1`)

- Two more knobs on Hard Gate Key: **Key Low Cut** (19.9 Hz = Off .. 1 kHz) and **Key High Cut** (1 kHz .. 20.1 kHz =
  Off), the EQ "Low and High Cut" block's ranges. They filter only the key, whichever source it comes from
  (Self too), never the audio. Both at Off: the gate behaves as without them.
- DSP cost **195** (nam-lite GK11: + 55 for the two biquads). Parameters are now 8 (slots 7 and 8).
- These are nam-lite GK11's filters (passed on the unit 2026-11-24): two stock biquads (primitive `0x102`, copies of
  the EQ block's member 2, 12 dB/oct) as members 3 (high-pass, type 4) and 4 (low-pass, type 3), buffer 1 → 1 after
  InputTap. Core, Level and output become members 5, 6, 7. The model blob sets the biquads' pids (type, frequency,
  gain 0, Q 0.707), and two float inputs on slots 7, 8 write their pid 2. Map word 23 = 5, its member table moved to
  the map's end (the fix GK11 needed). The composite's members, the filters' init records and the knobs' defaults
  are GK11's, member 2 aside (InputTap for GK11's Peek). No DSP code changes.

## How it works

**InputTap** is a new SHARC primitive (`floor/input_tap.py`).
- It sits in the dead code of two primitives no graph uses:
  - `0x100`, 38 instructions at ISA `0x8d0a5`;
  - `0x209`, 21 instructions at `0x8d3c1`.
- It takes `0x100`'s registry row `0x2000d8`: `[0x100, 0x60fd4d, 0, 0, 0x611246, 0x8d0a5, 4, 0]`.
  - Init is the stock 4-word clear.
  - Control is the link receive's: pid 1 → state word 0. It converts the value to float and truncates it back,
    so an int stays an int.
- Per call it reads the Key index from its state:
  - **0 (Self):** returns at once; the key buffer keeps the gate's own input.
  - **On DSP1:** tail-jumps into the stock link receive for that input's link channel.
  - **On DSP0:** tail-jumps into the stock hardware reader of that input, with zero latency. Its channel goes in
    word 1; the Guitar reader keeps its two state words in words 2 and 3.
  - **Anything else:** 16 zeros.
- **Which DSP it's on:** stock `DM(0xc7360)`, 0 on DSP0 and 1 on DSP1, set at boot. The stock port setup reads the
  same word.

**Hard Gate Key**
- **Composite:** Hard Gate Mono's composite (`0x6000e0`) copied as a new composite, with InputTap inserted as
  member 2. It sits after the self tap, which copies the input into the key buffer 1, and writes buffer 1. The
  core, Level and output follow as members 3, 4, 5.
- **Model blob:** Hard Gate Mono's, renumbered, with two additions:
  - InputTap's tree and sub-list entries, and the member table (map word 23 = 3) moved to the map's end;
  - an int input on slot 6 (Key) writing InputTap's pid 1.

  Stock `HD2_AppDSPFlow2Input` drives its link receives' channel the same way (`linkLChannel` / `linkRChannel`,
  int input → writer → pid 1).
- **Model DB:** `HD2_GateHardGateKeyMono` has Hard Gate Mono's record, parameters and states, plus Key and its
  state.
- **Entry 0:**
  - Table 1 and Table 2 rows;
  - folder index 3 of Dynamics (category 3), named "Sidechain/Key", with the one item. Dynamics has four folder
    slots; stock uses three.

## Checks in the build

`stage_sidechain.py` runs after `stage_kernel`. `stage_main` writes the Entry 0 part, and
`stage_sidechain.py --check` runs on the finished image, after DSP_OPT. They check:
- **Stock bytes:** CRCs of both code regions; the registry rows of `0x100`, `0x209`, `0x236` and `0x232b`.
- **Ids unused:** `0x100` and `0x209` are used by no graph in Blob 0, in Entry 7's I/O graphs or anywhere in
  Entry 6.
- **Simulator (ssim):** InputTap runs against the stock readers and link receive of the same image, for every
  index and out-of-range values, on both DSPs, 4 cycles each. Outputs, reader state, registers and every DM
  write must match. At most 315 instructions a call; Self takes 3.
- **Blob 0:** the SHARC relocation check; no existing composite changes; the new composite's members, buffers,
  init lists and memory (+4 DM words).
- **Model blob:** stock array rules; every old writer still reaches the same member type; Key → InputTap pid 1.
- **Model DB:** read back; the old models are unchanged.
- **With the key filters:** the biquads are the EQ's member 2 (primitive, sizes, no init list), buffer 1 → 1; the core
  still takes [audio, key]; each knob's writer reaches its biquad's pid 2; the gain-reduction reader still reads the
  core; the member table is 5 × 8 zero words at the map's end; the knobs' ranges and states are the EQ's.
- **Entry 0:** read back: rows, preset id unique, the folder and its item.

Tests: `tests/test_floor_sidechain.py`. With `HX_FLOOR_HXF`, it runs the stages, and the simulator must catch
four kinds of broken InputTap code.

## Limits and next steps

- **Preset ids:** ids must be ≤ 832, and only 10 are free in stock. NAM takes 380, 516, 572 and 768, and Hard Gate
  Key takes 382. That leaves 381, 383, 517, 518 and 605 for further Sidechain models.
- **Planned steps** (each its own flag and build):
  - `NAM_KEY_FILTERS`: Key Low/High Cut (built: KF1);
  - `NAM_KEY_LISTEN`: Key Listen with all its guards, headphones only;
  - `NAM_KEY_LISTEN_OUT`: Listen output routing;
  - then more keyed blocks and a stereo Hard Gate Key.
- **HX Edit:** HX Unbound's editor doesn't list Hard Gate Key yet.
