# TBC1: 3-Band Comp Key (`NAM_KEY_3BAND=1`) and the fix of the stock 3-Band Comp (`NAM_3BAND_FIX=1`)

On `hx-unbound-for-all` only the fix is in, in every mix of the web builder (`tests/test_3band_fix.py`); the key block and the files named
below are on `hx-unbound-for-all-ngk`.

Status: **passed on the unit 2026-12-25**, in the other session's TBA1 (`12b8b4d3`): the key, the split, the sides and the stock fix, see
`SIDECHAIN_REPORT_2026-12-25.md`. TBC1 was not flashed. Not run: a power cycle with saved values. The owner's order 2026-12-25: the key split in three bands, these preset ids, and Line 6's fault fixed in
both blocks. The two flags work alone too. `NAM_KEY_3BAND` needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 |
|---|---|---|
| TBC1 | SKP1 + `NAM_KEY_CUT_OFF` + these two, `NAM_TABLES_SDRAM=1` | `26084ac8` |
| TBA1 | KCA1 + these two: every block so far | `4295687a` |

DSP graph data of TBA1: 0x840bf of 0x92946 words. Entry 2 has 3,636 bytes left, Entry 4 19,100.

## The key block

Dynamics -> Sidechain gets two more items (20 in TBA1):

| Block | Preset id | Was | DSP cost (stock) |
|---|---|---|---|
| 3-Band Comp Key | 426 | L6 Distortion | 765 (400) |
| 3-Band Comp Key Stereo | 427 | L6 Drive | 1440 (800) |

(9,000 = one path. Both ids confirmed by the owner. Distortion -> Legacy keeps Tube Drive, Screamer, Overdrive, Sub Oct Fuzz, Octave Fuzz,
Bronze Master and Killer Z.)

- `Key -> Low Cut -> High Cut -> split -> the low, mid and high detectors`. Each band of the key works only the same band of the sound.
- The key's split is a copy of the block's own crossover filters (8 mono, 16 stereo), on the same Lo X Freq and Hi X Freq knobs.
- Key Listen plays the key after the cuts and before the split.
- Key = Self with both cuts Off is the stock block. Stereo: left keys left, right keys right; with the stock Detector knob on its linked
  setting the louder side works both.
- No new DSP code. New in the build: `twins`, copies of stock filters that share the stock knobs.

## The fix in the stock block

- 3-Band Comp in **stereo**: each side's low band has two filters on Lo X Freq. Line 6's data sends the knob to the right side's first one
  twice and to the left side's first one never: that one stays at 1000 Hz.
- Lo X Freq goes from 20 to 1000 Hz and starts at 400. Anywhere below 1000 the left low band ends less steeply than the right one and
  reaches further into the mids.
- The mono block is right, and shows what was meant: the same writer goes to the low band's first filter there.
- The fix is one word of blob 393 (`stage_3band_fix.py`). The key block copies the stock data, so it has the fix with it.
- **Presets with the stereo block sound a little different on the left.** Knobs, preset values and DSP cost stay.

## Offline checks (2026-12-25)

- Without the two flags KCO1 and KCA1 were byte for byte the same (`9e34477d`, `24817ef1`). After that check LA Studio Comp and Red Squeeze
  got folder names without "Key", like the other blocks: KCA1 is now `dfdd760d`, and only those four names and the checksum differ.
- `NAM_3BAND_FIX` alone, on a build without any Sidechain block, changes one byte of the graph data and nothing else.
- Followed through the finished graphs: each detector hears its own band of the key through the same filters as the sound; the sound's own
  path is stock's.
- Every copied filter has the settings and the knobs of its original, with the fix and without.
- The fix changes one word of one effect's blob; the check runs again on the finished image.
- The new blocks are smaller than stock's largest in every count (members, buffers, map nodes, knobs).
- Full suite: 350 passed, none failed, 8 skipped (missing Stomp files and tools), five new tests among them.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists both; Distortion -> Legacy ends with Killer Z ("Boss MT-2" with real names), which can be picked and plays.
2. Knobs: the 12 stock ones (13 in stereo, with Detector), then Key, Low Cut, High Cut, Key Listen. Three gain reduction meters.
3. Key = Self, cuts Off: equal to the stock block at the same settings, mono and stereo, both Detector settings.
4. The split: a 60 Hz tone as the key turns down only the lows of a pink noise, a 1 kHz one only the mids, an 8 kHz one only the highs
   (Lo X 200 Hz, Hi X 4 kHz). Then with Lo X at 100 Hz and at 500 Hz, a 250 Hz key changes band.
5. Stereo, Key = USB 3-4, one side at a time: only that side is turned down; linked, both are.
6. Low Cut at 200 Hz: the 60 Hz key works much less. Key Listen plays the whole key after the cuts.
7. **The fix, stock 3-Band Comp in stereo:** Lo X at 200 Hz, the same noise left and right, mid and high gain at minimum: left and right are
   now equal. Before the fix the left has more between 200 Hz and 1 kHz.
8. Save, reload, power-cycle.

**Risk: medium-low.** The stereo key block is the largest one so far. **Recovery:** the last build that passed (footswitches 6 + 12 at
power-on, Line 6 Updater in Offline Mode).
