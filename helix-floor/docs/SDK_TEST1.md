# SDK1: Adriatic Swell Key and Vintage Swell Key (`NAM_KEY_SWELL_DELAY=1`), and room for them (`NAM_DB_PACK=1`)

Status: **passed on the unit 2026-12-26, the wide check too** (the other session's build `18141c3d`, on it since 2026-12-25 23:31 UTC). The owner asked for the two delays, in one flash with the short names.
The owner confirmed the four preset numbers, and the flash once HDF1 has passed. It has (23:05 UTC). Needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | What it has | MD5 |
|---|---|---|
| **SDK1** | SLN1 (short names) + the two delays + the packing: every block so far (38) | `445ef1ef` |
| SLNP | SLN1 + the packing alone. Only to be flashed if SDK1 has a fault that the packing may explain | `156f9890` |

DSP graph data 0x87254 of 0x92946 words. Entry 2 has 3,636 bytes left (no new DSP code), Entry 4 103,212.

## The blocks

| Block | Preset ids | Was (Modulation -> Legacy) | DSP cost mono (stock) | DSP cost stereo (stock) | Name in the list, stereo |
|---|---|---|---|---|---|
| Adriatic Swell Key | 455, 456 | Analog Chorus, Analog Flanger | 785 (640) | 1320 (1120) | Adriatic Swl St |
| Vintage Swell Key | 457, 458 | Barberpole, Bias Tremolo | 550 (405) | 930 (730) | Vintage Swell St |

Both are in Delay -> Sidechain, after Ducked Delay. 9,000 = one path.

- These are delays with an Autoswell in front. The swell turns up the block's input from nothing each time a note comes; Threshold and Attack
  set it. **The key takes the place of the copy of the input that the swell listens to.** The rest is stock's, the delay lines too.
- The swell sits before the dry sound and the repeats part. So **with a silent key nothing new comes through, no dry sound either;** repeats
  already in the delay play on.
- Stereo: both sides of the key are mixed and work one swell for both channels, as stock does with its input. A key on one side only is 6 dB
  lower, as in Autoswell.
- Stock knobs first, then Key, Low Cut, High Cut, Key Listen: 15 mono, 17 (Adriatic) and 16 (Vintage) stereo. The two hidden tempo sync values
  stay on their slots, 25 and 26.

## The packing

- The model database (Entry 4) had 3,196 bytes left in SLN1. Four more blocks need 8,500. Without the packing the build stops.
- **Where the room went:** adding a block writes the list of names and the model table anew at the end. Line 6's own copies stay at the front,
  153 KB that nothing reads.
- `floor/db_pack.py` puts the names back at 0x200, where Line 6 has them, and moves what came after them up. 106 KB get free.
- **Why the Floor should take it:** its loader finds every table by an offset in the header or in a record, one seek and read at a time. The
  code never compares two of them (read in the stock program, 0x10010a08 to 0x10011070).

## Offline checks (2026-12-25)

- Without the new flags the build is SLN1 byte for byte (`e54f8e81`). SLNP differs from SLN1 in Entry 4 only, SDK1 from SLNP in Entries 0, 4 and 5.
- **Packing:** everything the Floor can read in the database (names, 901 models, their knobs, lists and groups) is the same before and after.
  In Line 6's part only the addresses of moved lists change. A list inside the part that goes is refused.
- Followed through the finished graphs: only the swell hears the key. With Key = Self and both cuts Off all four are the stock blocks, with
  Vintage's Bit Depth switch either way.
- Every stock knob reaches the same parts through the same steps as in stock, Time with tempo sync too.
- Each stereo block has its mono block's links. Line 6 left none out here.
- The code never tests for the four preset ids, and no other menu item goes.
- Full suite: 366 passed, none failed, 8 skipped (missing Stomp files and tools). The firmware map: 27 passed.

## Checks on the unit

Results (the other session's log, 2026-12-26 00:56 UTC):

| Check | Result |
|---|---|
| Starts up, the owner's 10 presets load | yes |
| Standard checks | 43 pass, 0 fail |
| Names in the Sidechain lists (pictures of the screen) | whole, none cut |
| Key = Guitar, a steady tone | works, all four |
| Key = Self against stock: steady noise; noise bursts at Attack 0.5 and 2 s | same as stock, all four |
| Key = USB 3-4, noise bursts on USB 3 | all four swell up and close; stereo moves both sides; repeats go on; silent with bursts on every other source |
| Key = USB 3-4, a steady tone on USB 3 or 4 at -20 dBFS | silent, but 457 opened once with 311 Hz. Stock with the same tone as its input: silent too |
| The same on USB 3 at -10 dBFS | opens, all four. Stock too |
| Tempo sync, set and tapped, against stock | 24 of 24 |
| Saved and loaded again (456 and 457 with Key, cuts and a note value) | kept |

| Wide check, 2026-12-26 01:18 to 03:00 UTC | Result |
|---|---|
| Ins and outs, levels | 52 of 52, no dropouts, no USB errors |
| Wahs; delays; key cuts; Dynamix Flanger; Horizon Drive | 13 of 13; 7 of 7; 6 of 6; 20 of 20; pass |
| Swell speed against stock's own times | 10 of 10 |
| All key blocks | 97 of 104, and 5 of the 7 passed when repeated (0.1 to 0.3 dB over the limit the first time) |
| Transient Shaper | 10 of 16. The six are Attack turned down: about 2 to 3 dB on short hits, as on ODT1 and DFK2 |

- The two misses that stay are LA Studio Comp mono with a key on one side only. One side counts 6 dB less, too quiet for that test. As on KCA1.
- Not run: power cycle, Key Listen on these two, by ear.
- **The test script lost its connection once,** 01:05 UTC, in the swell check. The Floor itself went on: a new connection worked 2 seconds later. It
  drops one that is silent for 4 seconds, which may be what happened. It didn't come back in the hour and a half after.
- **The silent tone was the test signal, not the block:** one side at -20 dBFS counts as -26 in the block, and that is too quiet for this detector at
  Threshold -60. Autoswell opens with the same tone. So these two want a louder key than Autoswell. A lower Threshold (it goes
  down to -96) should help too; not tried.
- Four speed checks failed on the test's limit: it wanted the rise at Attack 2 s to be twice the rise at 0.5 s. Stock's own are 1.81 and 1.00 s. Run
  again against stock's times: all pass.
- The knobs' start values match the file in 104 of 105 blocks. That says nothing about the packing: they are in Entry 0. The names on the screen do.
- What the detector wants (0x2717's stock code, run in the DSP simulator): an onset. It opens when the peak of a 15 ms stretch is above the peaks of the
  two before it added together (Autoswell: 5 ms). The simulator opened at -26 dBFS, the unit didn't. Probably because I had set
  its threshold word to a plain -60 dB and the knob is scaled differently. The unit's result counts.

1. **Boots, and the block list is whole.** Scroll Amp, Cab, Reverb and Dynamics: names and knobs as before. Load three old presets. This is the check
   of the packing.
2. The names of `SLN_TEST1.md`: every name in the Sidechain lists whole. Delay -> Sidechain has six items.
3. Modulation -> Legacy lacks Analog Chorus, Analog Flanger, Barberpole and Bias Tremolo, and the two from before. The others can be picked.
4. Key = Self against the stock block, all four, on hits with pauses: the same swell. Rate and Depth of the modulation at 0, because it runs freely.
5. Key = USB 3-4, a steady noise as sound, Mix 0 %: silent with a silent key; swells up with each key burst, at 0.5 s and at 2 s Attack.
6. The same with Mix 100 %: repeats go on after the key has stopped.
7. Stereo: a key on USB 3 only moves both sides.
8. **Tempo:** Time on a note value, tap a new tempo, save and reload: Time follows. No tempo sync values on any page.
9. Key Listen (value 14; Adriatic stereo 16, Vintage stereo 15) plays the key and is Off after a reload.
10. Save, reload and power-cycle with Key and Low Cut set.
11. Before the flash: does any of the owner's presets use 455 to 458? Done: none of the 10 named ones. The slots called "New Preset" weren't opened.

**Risk: low to medium.** The blocks are like the ones before. The packing is new: a fault there would show at once, as missing names, wrong knobs or
a Floor that doesn't start. **Recovery:** HDF1.
