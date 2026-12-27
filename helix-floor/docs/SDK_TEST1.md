# SDK1: Adriatic Swell Key and Vintage Swell Key (`NAM_KEY_SWELL_DELAY=1`), and room for them (`NAM_DB_PACK=1`)

Status: **PASSED on the unit 2026-12-26** (scripted; built from this branch at 7ebc998 as `18141c3d`, flashed 2026-12-25). Not run: a power cycle
with saved values, Key Listen by sound, the block lists by hand. Results at the end. Needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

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
11. Before the flash: does any of the owner's presets use 455 to 458?

**Risk: low to medium.** The blocks are like the ones before. The packing is new: a fault there would show at once, as missing names, wrong knobs or
a Floor that doesn't start. **Recovery:** HDF1 if it has passed, else DFK2.

## Results on the unit (2026-12-25 / 26, `18141c3d`)

| Check | Result |
|---|---|
| Starts, R+E | 43 PASS, no FAIL |
| Database as the unit reads it (`db_look.py`) | 104/105; block 334's note reads 6, the file has 9; it has no saved user default, not looked into further |
| Lists: Delay, Dynamics, Modulation, Filter -> Sidechain | every name whole; Delay -> Sidechain has six items |
| Key (Guitar, USB 3, USB 4, Self against stock), all four blocks, tones at -10 dBFS | 16/16 |
| The same at -20 dBFS (`--onset`) | a steady tone on one USB side opens neither ours nor Line 6's own swell delays |
| Swell speed at Attack 0.5 and 2 s against stock, bursts on USB 3, repeats at Mix 100 %, silent without a key | 20/20, over two runs |
| Tempo: note value, set and tapped | 24/24 |
| Saved and reloaded with Key and cuts set | as saved |
| The owner's presets | none uses 455 to 458 |
| Wide check: audio 52/52, wahs 13/13, delays 7/7, cuts 6/6, flanger 20/20, Horizon Drive | PASS |
| Wide check: the other key blocks | 97/104; 5 misses were 0.1 to 0.3 dB over a limit and passed when repeated (`--twins` 8/8 for Mutant and Autofilter, LA Studio and Opto Comp twice); 2 are LA Studio mono with a key on one side of USB 3-4, as in KCA1 |
| Wide check: Transient Shaper | 10/16, the same six as in DFK2: Attack -30 does little on such short hits |

Once, at about 01:05 UTC, the unit stopped answering the check's USB session, and a new session worked 2 s later. The Floor drops a session that is
silent for 4 s (measured). Whether the script was silent that long isn't known. It did not come back in the 2 hours of checks after it.
