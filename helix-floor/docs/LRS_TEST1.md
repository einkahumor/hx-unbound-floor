# LRS1: LA Studio Comp and Red Squeeze Key (`NAM_KEY_STUDIO=1`, `NAM_KEY_SQUEEZE=1`)

Status: **LA Studio Comp and Red Squeeze passed on the unit 2026-12-25**, in the other session's KCA1 (`a6fa1c3e`), see
`SIDECHAIN_REPORT_2026-12-25.md`. The builds below were not flashed. Not run: a power cycle with saved values. The owner's order 2026-12-25. Two flags, either works alone. Both builds include the wah
fix (`LISTEN_FIX_2026-12-25.md`) and need `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 | DSP graph data (buffer 0x92946) |
|---|---|---|---|
| LRS1 | SKP1 + these two | `9993a8c9` | 0x80e2d words |
| LRA1 | RKK1 + these two: every block so far | `02e2e305` | 0x831f8 words |

## What changed

- **Dynamics -> Sidechain** gets four more items (18 in LRA1). Each is the stock block plus Key, Low Cut, High Cut and Key Listen:

  | Block | Preset id | Was | DSP cost (stock) |
  |---|---|---|---|
  | LA Studio Comp, Stereo | 422, 423 | Fuzz Pi, Heavy Dist | 723 (578), 1280 (1080) |
  | Red Squeeze, Stereo | 424, 425 | Jet Fuzz, Jumbo Fuzz | 1042 (897), 1423 (1223) |

  (9,000 = one path.) The owner confirmed these four ids on 2026-12-25.
  In LRS1, LRA1 and the first KCA1 the folder shows them with "Key" ("LA-2A Key"), unlike the other blocks. Fixed after those builds:
  the folder has the plain names, the title keeps "Key".
  None of the 10 named presets on the unit uses one of them (scanned 2026-12-25; presets called "New Preset" were not opened).
- **Distortion -> Legacy** loses those four. A preset that uses one opens with the new block in its place.
- **The key goes in where the compressor's detector starts,** after the block's own tone filters, as in Kinky Comp Key. Key = Self is
  heard through those filters, as stock. Another key skips them: use Low Cut and High Cut.
- LA Studio Comp's **Peak Reduction** and **Emphasis** work on the key, whatever it is.
- **Stereo:** the louder side works both channels, as stock. A stereo key: left and right each have their own detector.
- With real-gear names: "LA-2A Key" and "Dyna Comp Key".
- No new DSP code.

## How

- Both stock models run on one pair of composites (`0x6000cb`, `0x60001e`); their blobs swap other part types in. Each Key model has
  its own copy with its own blob's swaps.
- The stock stereo graph finishes the right detector before the left tone filters start. So the right key goes in after member 3
  and the left one after member 11 (`side_key`), and the stock members keep their order.

## Offline checks (2026-12-25)

- Without the two flags SKP1 and RKK1 are byte for byte the same (`19081b43`, `78dbd3d3`).
- Every build check and guard test passes. Against SKP1's stages only Entries 0, 4 and 5 differ.
- Followed through the finished graphs (`test_rk_filter_signal_paths`): the key reaches the detector and nothing else; the
  compressed and the dry sound are the block's own; with Self everything but the key filters is stock.
- Every stock knob, the meter and every swapped part type are on the same part as in the stock block, side by side.
- The four ids are in no compare or range test of the main program's code.
- The DSP parts that LRS1 and LRA1 change are the same as SKP1's: no stock block uses them.
- Full suite: 342 passed, 8 skipped (missing Stomp files and tools). One new test first failed on a wrong expected value of its own
  (which part type Red Squeeze swaps out); corrected, it passes. The blocks and the builds did not change.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists the new items; Distortion -> Legacy lists the rest, and the last one can be picked and plays.
2. Knobs: the stock ones, then Key, Low Cut, High Cut, Key Listen: 10 on LA Studio Comp, 7 on Red Squeeze. Titles "LA Studio Comp
   Key" and "Red Squeeze Key"; the stereo ones have the stereo icon.
3. Key = Self: each works as its stock twin at the same settings, mono and stereo, the meter too. LA Studio Comp in both Types.
4. Key = another input, a steady sound through the block: it is turned down while the key plays, and not without it.
5. Stereo, Key = USB 3-4: either side alone turns both channels down by the same amount.
6. Key Listen plays the key; it turns any other block's off; saved Off.
7. Save, reload, power-cycle.

**Risk: medium-low:** the same recipe. New is only that the stereo key's two sides go in at two places. **Recovery:** the last build
that passed (footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).
