# AHK1: Autoswell and Horizon Gate Key (`NAM_KEY_SWELL=1`, `NAM_KEY_HORIZON=1`)

**The MD5s below are from before the wah fix; don't use those builds.** New ones: `LISTEN_FIX_2026-12-25.md`.

Status: **Autoswell and Horizon Gate passed on the unit 2026-12-25**, in the other session's builds ASK2 (`62792291`) and HZK2
(`9c53e86f`), see `LISTEN_FIX_2026-12-25.md`. AHK1, all in one, was not flashed. The owner's order 2026-12-25: after the three filters, Autoswell, then Horizon
Gate. Two flags, either works alone. Three builds, all on SKP1 (test that first) with `NAM_TABLES_SDRAM=1`:

| Tag | Flags | MD5 | DSP graph data |
|---|---|---|---|
| ASK1 | `NAM_KEY_SWELL` | `20db29ba` | 0x7fef6 words |
| HZK1 | `NAM_KEY_HORIZON` | `0b71d576` | 0x7ff37 words |
| AHK1 | both, and the filters (`NAM_KEY_ENVF`) | `7d32b5b4` | 0x8110e words |

The first two stay under 2 MB of graph data (0x80000 words), so they are the smaller steps and can be tested
before EFK1 (`EFK_TEST1.md` has why its size should be fine). AHK1 comes after EFK1.

## What changed

- **Dynamics -> Sidechain** gets four more items (10 now). Each is the stock block plus Key, Low Cut, High Cut and Key Listen:

  | Block | Preset id | Was | DSP cost (stock) |
  |---|---|---|---|
  | Autoswell, Stereo | 415, 416 | Blue Comp, Blue Comp Treb | 325 (180), 415 (215) |
  | Horizon Gate, Stereo | 430, 433 | Red Comp, Tube Comp | 445 (300), 700 (500) |

  (9,000 = one path.) The owner confirmed these four ids 2026-12-25: they are fixed now, presets name them.
- **Dynamics -> Legacy** keeps one item, Boost Comp. A preset that uses one of the four opens with the new block in its place.
- **Autoswell:** the swell starts on the key. Stereo: one swell for both sides, from both keys added, as stock.
- **Horizon Gate:** the key opens and closes it. Stereo: two separate detectors, as stock: the key's left side works the left
  channel, its right side the right one. A single-input key (Guitar, Return 1 ...) works both.
- No new DSP code. Needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`, like the filters.

## Offline checks (2026-12-25, on branch `claude/pensive-wright-en0ye8`, EFK1's flags + these two)

- Without the flags the builds are byte for byte the earlier ones: NGK1 `85427284`, SKP1 `2a595f7a`, EFK1 `ee7c79e2`.
- AHK1 `7d32b5b4`: every build check and guard test passes. Against SKP1's stages only Entries 0, 4 and 5 differ.
- Followed through the finished graphs (`test_swell_horizon_signal_paths`): only the filtered key reaches the swell and the
  gate's level meters, the audio is the block's own, and with Self everything but the key filters is stock.
- Every stock knob and level meter reaches the same member as in the stock block, side by side.
- The four ids are in no compare or range test of the main program's code.
- ASK1 and HZK1: the same build checks pass. The graph buffer holds 0x92946 words.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists ten items (ASK1, HZK1: eight); Dynamics -> Legacy lists Boost Comp only (ASK1: Tube
   Comp, Red Comp and Boost Comp; HZK1: Blue Comp, Blue Comp Treb and Boost Comp), and it can be picked and plays.
2. Knobs: the stock ones, then Key, Low Cut, High Cut, Key Listen: 10 on Autoswell, 8 on Horizon Gate. Titles "Autoswell Key"
   and "Horizon Gate Key"; the stereo ones have the stereo icon.
3. Key = Self: each works as its stock twin at the same settings, mono and stereo.
4. Autoswell, key = another input, a steady sound through the block: silent without a key, swells in on each key hit.
5. Horizon Gate, the same: open while the key plays, closed without it, in each Mode.
6. Horizon Gate Stereo, Key = USB 3-4, sound on USB 3 only: the left channel opens, the right stays closed. USB 4: the reverse.
7. Autoswell Stereo, Key = USB 3-4: either side starts the swell on both channels.
8. Key Listen plays the key at about the same level as the other Sidechain blocks; it turns any other block's off; saved Off.
9. Save, reload, power-cycle.

**Risk: medium-low** (ASK1, HZK1; AHK1 once EFK1 has passed): the same recipe, no new kind of change. **Recovery:** the last build that passed
(footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).
