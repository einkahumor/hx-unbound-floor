# RKK1: Rochester Comp and Kinky Comp Key (`NAM_KEY_ROCHESTER=1`, `NAM_KEY_KINKY=1`)

Status: **Rochester and Kinky Comp passed on the unit 2026-12-25**, in the other session's KCA1 (`a6fa1c3e`), see
`SIDECHAIN_REPORT_2026-12-25.md`. The builds below were not flashed. Not run: a power cycle with saved values. The owner's order 2026-12-25. Two flags, either works alone. Both builds include the wah
fix (`LISTEN_FIX_2026-12-25.md`) and need `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 | DSP graph data (buffer 0x92946) |
|---|---|---|---|
| RKS1 | SKP1 + these two | `4e70aea7` | 0x8093d words |
| RKK1 | AHK1 + these two: every block so far | `78dbd3d3` | 0x81f0a words |

## What changed

- **Dynamics -> Sidechain** gets four more items (14 in RKK1). Each is the stock block plus Key, Low Cut, High Cut and Key Listen:

  | Block | Preset id | Was | DSP cost (stock) |
  |---|---|---|---|
  | Kinky Comp, Stereo | 418, 419 | Buzz Saw, Classic Dist | 680 (535), 1210 (1010) |
  | Rochester Comp, Stereo | 420, 421 | Colordrive, Facial Fuzz | 595 (450), 1100 (900) |

  (9,000 = one path.) The owner confirmed these four ids 2026-12-25: they are fixed now, presets name them.
- **Distortion -> Legacy** loses those four. A preset that uses one opens with the new block in its place.
- **The key goes in where the compressor's detector starts,** after the block's own tone filters. Key = Self is heard through
  those filters, as stock. Another key skips them: use Low Cut and High Cut.
- **Stereo:** the louder side works both channels, as stock. A stereo key: left and right each have their own detector.
- **Rochester Comp** delays the sound by 2 ms and the detector is not delayed, as stock. So another key also acts 2 ms early.
- With real-gear names: "Xotic SP Key" and "Ashly CLX-52 Key" under the block ("Comp" is left out of the first: 16 characters).
- No new DSP code.

## Offline checks (2026-12-25)

- Without the two flags AHK1 is byte for byte the same (`339e9228`).
- Every build check and guard test passes. Against SKP1's stages only Entries 0, 4 and 5 differ.
- Followed through the finished graphs (`test_rk_filter_signal_paths`): the key reaches the detector and nothing else; the
  compressed and the dry sound are the block's own; with Self everything but the key filters is stock.
- Rochester's delay-line records are stock's, one per side.
- Kinky Comp's model swaps two part types in (`0x2710`, `0x2711`). The new one has them on the same parts.
- Every stock knob and the meter reach the same part as in the stock block, side by side.
- The four ids are in no compare or range test of the main program's code.
- Whole suite with all blocks: 342 passed, none failed, 8 skipped (Stomp files or tools that are not on this computer).

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists the new items; Distortion -> Legacy lists the rest, and the last one can be picked and plays.
2. Knobs: the stock ones, then Key, Low Cut, High Cut, Key Listen: 9 on Kinky Comp, 12 on Rochester Comp. Titles "Kinky Comp Key"
   and "Rochester Comp Key"; the stereo ones have the stereo icon.
3. Key = Self: each works as its stock twin at the same settings, mono and stereo, the meter too.
4. Key = another input, a steady sound through the block: it is turned down while the key plays, and not without it.
5. Stereo, Key = USB 3-4: either side alone turns both channels down by the same amount.
6. Rochester Comp: no clicks or noise when the block is added, removed, bypassed, or the preset changes (its delay line).
7. Key Listen plays the key; it turns any other block's off; saved Off.
8. Save, reload, power-cycle.

**Risk: medium-low:** the same recipe. New is only that a block with a delay line is copied. **Recovery:** the last build that passed
(footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).
