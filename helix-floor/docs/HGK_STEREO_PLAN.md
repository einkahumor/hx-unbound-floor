# Hard Gate Key Stereo: plan (2026-12-15)

Status: **plan, awaiting the owner's approval. Nothing built.** Owner's ranking 2026-12-15: item 1 of 7.
Basis: [SIDECHAIN.md](SIDECHAIN.md) (the mono Hard Gate Key, SC1..KLO1, labels SCL1) and nam-lite's
`docs/KEY_DYNAMICS_PLAN.md` ("Hard Gate Stereo, concretely"), checked again against the Floor 3.80.0 image below.

## What the owner gets

A second model in Dynamics → Sidechain/Key, listed after the mono one: **Hard Gate Key Stereo**. It is the stock
Hard Gate Stereo plus everything the mono Hard Gate Key has in the same build: Key (Self, Guitar, Aux, Mic,
Return 1..4, Digital L/R, USB 1..8, Variax, Variax Mags), Low Cut / High Cut on the key, Key Listen with all guards,
Key Listen Output. One key drives both channels. Key = Self is the stock behaviour (the gate hears L+R).

## The stock model (verified offline, stock 3.80.0)

`HD2_GateHardGateStereo`: blob 293, composite `0x600035`, header `[0, 5, 10, ...]` (5 buffers, 10 members), preset
id 127, cost 218, 5 parameters (as mono), Table 2 row word 20 = `0x10500` (mono `0x500`: bit 16 = stereo).

| Member | Type | In → Out | Role |
|---|---|---|---|
| 0 | in | → [0, 1] | L, R |
| 1 | `0x89` | [0, 1] → [2] | **detector = L + R** (−6 dB each, init list) |
| 2 | `0x23f0` | [1, 2] → [1] | gate core, right |
| 3 | `0x80` | [1] | Level, right |
| 4 | copy | [0] → [3] | |
| 5 | copy | [2] → [4] | the detector for the second core |
| 6 | `0x23f0` | [3, 4] → [3] | gate core, left |
| 7 | `0x80` | [3] | Level, left |
| 8 | copy | [3] → [0] | |
| 9 | out | [0, 1] | |

Model blob: tree / sub list paths 8, 4, 7, 3, 2 (map word 23 = 5); every knob input writes both cores (paths 3 and
7), Level writes both Levels (4 and 8); the gain-reduction meter (op 2) reads path 7; the sum (path 2) has only its
two pins (−6 dB). No stock-rule breaks.

## Design

**Composite** (new, a copy of `0x600035`): InputTap inserted after the sum, writing **buffer 2** (Self: writes
nothing, so the stock L + R stays), the two key filters on buffer 2, ListenWrite reading buffer 2 right before the
output. Member 5's copy then hands the same key to the left core, so both channels open and close together.

| Member | | Path |
|---|---|---|
| 0 in, 1 sum | stock | 1, 2 |
| 2 InputTap → [2] | new (as mono member 2) | 3 |
| 3 high-pass, 4 low-pass on [2] | new (as mono members 3, 4) | 4, 5 |
| 5 core R, 6 Level R, 7 copy, 8 copy, 9 core L, 10 Level L, 11 copy | stock 2..8 | 6..12 |
| 12 ListenWrite [2] → bus 11 | new (as mono member 7) | 13 |
| 13 out | stock 9 | 14 |

In both models the key buffer is member 1's output list (mono: the self copy → [1]; stereo: the sum → [2]), so
the same placement rule covers both. One difference handled: the stereo sum has an init list (mono's copy has
none), so the filters get an empty init list of their own instead of member 1's.

**Model blob**: Hard Gate Stereo's, paths renumbered (3 → 6, 4 → 7, 7 → 10, 8 → 11; the sum stays 2), tree and
sub-list entries for InputTap and the filters (map word 23 = 5 + 3 = 8, member table moved to the map's end),
Key / Low Cut / High Cut / Key Listen inputs as on mono (slots 6, 7, 8, 9). Pins as mono's additions.

**Entry 4**: `HD2_GateHardGateKeyStereo`, Hard Gate Stereo's record, parameters and states + Key, KeyLowCut,
KeyHighCut, KeyListen (same names as mono: presets of both models use the same parameter names).

**Entry 0**: Table 1 row preset id **383**, cost **308** (218 + mono's additions: InputTap 25, filters 55, Listen
10); Table 2 row copied from Hard Gate Stereo's (keeps the stereo bit), 9 parameters, short name
**"Hard Gate Key St"** (the field has 16 bytes; 95 stock names fill all 16); the Sidechain/Key folder gets a second
item **"Hard Gate Key Stereo"** after the mono one (the picker shows items in list order).

**Key Listen guards**: one more row in `listen_table_arm.MODELS`: `("HD2_GateHardGateKeyStereo", 383, 8)`
(5 stock values + Key, Low Cut, High Cut → Listen = value 8). Every guard (save, load, flow, clipboard, exclusive,
assignments, Clear Listen, warning) reads the table; nam-lite's table tests already run mixed models. 4 more bytes
of guard code after segment 1 (the firmware map's overlap check must stay OK).

**Unchanged**: Entry 2 (no new DSP code: InputTap, the biquads, ListenWrite are reused), the system graphs, the
mono model (its bytes stay as in SCL1), Headphones Monitor.

## Code work (floor-sidechain, local commits)

1. **Refactor, no behaviour change**: `stage_sidechain.py` gets a per-model spec (source model, composite,
   preset id, names, stock cost, path map, sub-list count, meter path) read by the composite, blob, Entry 4,
   Entry 0 and check code; the mono model is its only entry. `stage_main.py`'s Sidechain rows become a count
   (today: one row each, a one-item folder). **Check: the SCL1 command rebuilds SCL1 byte for byte (MD5
   5919e327)**, all tests pass.
2. **Stereo** under a new flag `NAM_KEY_STEREO=1` (needs `NAM_SIDECHAIN=1`; takes the filters / Listen / Listen
   Output of the build). Both composites are added in one Blob 0 relocation. Flag off = step 1's output. Tests:
   composite members / buffers / init lists against the stock stereo, blob stock rules and round trip, writers
   (each knob still writes both cores), Entry 4 parameters and states, Entry 0 rows and the two-item folder, the
   table guards with both rows (unicorn), the firmware map.
3. **Build HGS1** = SCL1's command + `NAM_KEY_STEREO=1`, `--tag HGS1`. Expected vs SCL1: Entries 0, 4, 5 differ,
   **Entry 2 identical**. Test doc `HGS_TEST1.md`, BUILD_TAG row (code HGS).

## Unit checks (draft)

1. Boots, `HGS1` on the boot screen and in Global Settings. SCL1 features as before.
2. Dynamics → Sidechain/Key: Hard Gate Key, then **Hard Gate Key Stereo**; the block shows as stereo.
3. Stereo, Key = Self, stereo source: behaves like the stock Hard Gate Stereo (same settings, same gating).
4. Key = Guitar, then Digital L, on path 1 (DSP0) and path 2 (DSP1): both channels open and close together on
   the key.
5. Low Cut / High Cut change the gate's reaction (key only, never the audio).
6. Key Listen on the stereo block: the key in the phones; Listen Output routes it as on mono; Listen on the stereo
   block turns the mono block's Off and back (exclusive); Clear Listen; saved Off; snapshots / controllers can't
   turn it On.
7. DSP meter: the stereo block costs more than the stock Hard Gate Stereo (308 vs 218 units).
8. Presets: an SCL1 preset with the mono block loads unchanged; a preset with the stereo block keeps Key and cuts
   after save, reload and a power-cycle.
9. Headphones Monitor back to 1..3, Key Listen Output back to Phones.

## Risk

**Medium.** Only data (graphs, model DB, tables), no new DSP code, but a new composite shape (14 members, 5
buffers): a wrong one would fail when the block is added, not at boot (presets without it load as on SCL1).
Recovery: SCL1 (or HPD1), footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode. If HGS1 fails, the
bisect is stereo with Key only (no filters, no Listen), then add them back.

## Questions for the owner

1. **One build with full parity** (Key + cuts + Listen + Listen Output on the stereo model), bisect only on a
   failure? (Recommended: every part except the stereo composite already passed on the mono model.)
2. **Names**: picker and model "Hard Gate Key Stereo", the 16-byte short name "Hard Gate Key St"?
3. **Preset id 383** (fixed for good once presets are saved; free after it: 381, 517, 518, 605).
4. **Tag code HGS** (HGS1)?
5. The key stays **one mono source** for both channels (Self = L + R as stock). A stereo key (e.g. Return 1/2 as
   a pair) is not part of this.
