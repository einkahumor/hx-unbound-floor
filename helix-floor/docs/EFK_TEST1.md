# EFK1: Mutant Filter, Mystery Filter and Autofilter Key (`NAM_KEY_ENVF=1`)

**The MD5s below are from before the wah fix; don't use those builds.** New ones: `LISTEN_FIX_2026-12-25.md`.

Status: **on the unit 2026-12-25 as EFK2 (`d95fe0b1`): the keys work; Key = Self differs from stock on very low lows (fixed in
`KCO_TEST1.md`, passed on the unit), and the Floor hung once, cause unknown (`LISTEN_FIX_2026-12-25.md`).** Tag code EFK. The owner's request 2026-12-25: the three filters before Autoswell.
Test NGK1 and SKP1 first: this build has everything in them.

## What changed

- **Filter -> Sidechain**, a new folder (as Dynamics -> Sidechain), with the three envelope filters, mono and stereo.
  Each is the stock filter plus Key, Low Cut, High Cut and Key Listen: the filter moves with the key instead of the
  block's own signal.

  | Block | Preset id | Was | DSP cost (stock) |
  |---|---|---|---|
  | Mutant Filter, Stereo | 449, 450 | Tron Down, Tron Up | 324 (179), 463 (263) |
  | Mystery Filter, Stereo | 442, 443 | Q Filter, Seeker | 326 (181), 461 (261) |
  | Autofilter, Stereo | 451, 452 | Voice Box, V Tron | 425 (280), 625 (425) |

  (9,000 = one path.)
- **Six stock Legacy filters are gone** (the middle column): their items leave Filter -> Legacy, and a preset that uses one
  opens with the new block in its place. Left there: Obi Wah, Throbber, Slow Filter, Spin Cycle, Comet Trails.
- With real-gear names (`NAM_NAMES`) the new blocks follow the stock ones: Mu-Tron III, Korg A3, Autofilter.
- **Wiring:** the taps and key filters come first, then the whole stock block. Mono: the pair's mix drives the
  envelope. Stereo: the larger of the two sides, as stock; one envelope moves both sides. No new DSP code.
- **Needs `NAM_TABLES_SDRAM=1`:** the seg0 cave had 8 bytes left, and six models take 552 more. The model tables then live
  in SDRAM (headnoodle's option, run on a Floor 2026-12-03, and with the Sidechain blocks in the NGK1 that passed
  2026-12-25). The code after them
  keeps its addresses; Key Title's code (616 bytes) goes to the end of the tables' old place.

## Offline checks (2026-12-25, on branch `claude/pensive-wright-en0ye8`, SKP1's flags + `NAM_TABLES_SDRAM=1 NAM_KEY_ENVF=1`)

- Without the flag the builds are byte for byte the earlier ones: SKP1 `2a595f7a`, NGK1 `85427284`.
- EFK1 `ee7c79e2`: every build check and guard test passes. Against SKP1's stages only Entries 0, 4 and 5 differ.
- Each of the six models, followed through its finished graph (`test_filter_signal_paths`): only the filtered key reaches
  the envelope, the filter works on the block's own signal, and with Self everything but the key filters is stock.
- Every stock knob reaches the same parts as in the stock block; the guards know each block's Listen value (Autofilter: 14).
- The six ids are in no compare or range test of the main program's code.
- No limit on the number of models was found in the main program (879 now, 863 in stock).
- **DSP graph data (Blob 0):** 0x80963 words, past 2 MB (0x80000; SKP1: 0x7fb41). The buffer holds 0x92946, and the main
  program sends it with a 24-bit length in 512-byte pieces. A Floor has started with more: upstream's NAM Full image, passed
  2026-12-09 (FN6c, `firmware_map.json` on main), appends the Full's table (13,495 words), the Lite tables (2,812), two code
  images (4,475 and 4,855) and their chains (102) to stock's 0x7a612, so at least 0x80a9d. Worked out from its code
  (`fn6_relink.py`, `fn6a_images.py`); its size was not written down.

## Checks on the unit

1. Boots (the graph data is read then). Filter lists a 4th folder, Sidechain, with six items; Dynamics ->
   Sidechain still has its six. Filter -> Legacy lists five; the last one can be picked and plays.
2. Knobs: the stock ones, then Key, Low Cut, High Cut, Key Listen: 11 on Mutant and Mystery Filter, 15 (three pages) on
   Autofilter. Titles end in "Key"; the stereo ones have the stereo icon.
3. Key = Self: each works as its stock twin at the same settings, mono and stereo.
4. Key = another input, a steady sound through the block: the filter moves with the key and stays still without it.
5. Key = USB 3-4, a sound on USB 3 only, then on USB 4 only: both move both sides of the stereo ones.
6. Low Cut / High Cut change what it reacts to, not the sound of the filter.
7. Key Listen plays the key; it turns any other block's off (Dynamics ones too); Clear Listen works; saved Off. A
   footswitch or snapshot can't turn it on.
8. Save, reload, power-cycle. Stock blocks and NAM blocks load and play as before; the DSP meter shows sane values.

**Risk: medium-low**, the same recipe as SKP1 and a graph size that has started on a Floor before. If it does stop at the splash,
flash `ad523aa8` next (the same build without `NAM_KEY_ENVF`, graph data as SKP1's): that shows whether the size was it.
**Recovery:** the last build that passed (footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).
