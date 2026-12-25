# ODT1: Ampeg Opto Comp, Transient Shaper and Ducked Delay Key (`NAM_KEY_OPTO=1`, `NAM_KEY_TRANSIENT=1`, `NAM_KEY_DELAY=1`)

Status: **passed in part on the unit 2026-12-25**, in the other session's ODT1 (`92932b31`): Ampeg Opto Comp, Ducked Delay and the mono
Transient Shaper. **Transient Shaper Key Stereo works on the left side only:** in the stock blob slots 1 and 2 (Attack, Sustain) reach the op
24 nodes of members 24 and 25, but not those of 17 and 16 (paths in the stock composite; the mono blob has both edges). Fixed in
DFK2 (`DFK_TEST1.md`). The numbers: `SIDECHAIN_REPORT_2026-12-25.md`. The owner confirmed the preset ids. The flags work alone too. All need `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 |
|---|---|---|
| ODT1 | TBA1 + these three: every block so far (32) | `03349ad3` |

(`e5834a24` was ODT1 with the real-gear name "Ampeg Octo Comp"; that typo in `names/real_names.csv` is fixed, and only the names and the
checksum differ. TBA1 with the fixed name is `6af197a0`.)

DSP graph data 0x85671 of 0x92946 words. Entry 2 has 3,636 bytes left (as TBA1: no new DSP code), Entry 4 10,444.

## The blocks

| Block | Preset ids | Was | DSP cost mono (stock) | DSP cost stereo (stock) | Folder |
|---|---|---|---|---|---|
| Ampeg Opto Comp Key | 428, 429 | Octave Fuzz, Overdrive | 755 (600) | 1170 (950) | Dynamics -> Sidechain |
| Transient Shaper Key | 586, 587 | the hidden stock Transient Shaper itself | 2295 (2150) | 4150 (3950) | Dynamics -> Sidechain |
| Ducked Delay Key | 431, 434 | Screamer, Tube Drive | 431 (286) | 648 (448) | Delay -> Sidechain (new) |

(9,000 = one path. Distortion -> Legacy keeps Sub Oct Fuzz, Bronze Master and Killer Z.)

- **Ampeg Opto Comp:** Compression is a gain on the block's input, for the sound and the detector, and a second one in the detector. The
  key gets its own copy of the first one on the same knob, so Compression does all of its work with every key. Stereo: a detector per side
  with no link, as stock.
- **Transient Shaper:** a finished stock block that Line 6 left out of the menus. The key feeds its four envelopes per side; Attack and
  Sustain then shape the sound by the key's hits. No gain reduction meter, as stock. With Key = Self it is the hidden block as Line 6 made
  it. The hidden model's Table 1 row goes: our blocks have its ids.
- **Ducked Delay:** the key turns the repeats down, instead of what you play. The dry sound and what goes into the delay are stock's.
  Stereo: left ducks left, right ducks right, as stock. The block has a Low Cut and a High Cut for the repeats already, so the key's are
  called **Key Low Cut** and **Key High Cut**. Order: the 11 stock knobs (12 in stereo, with Scale), then Key, the two cuts, Key Listen.

## New in the build

- **Hidden knobs** (`Model.hidden`): the delay's two tempo sync values are on no page. The Floor shows the first knobs of the list, so they
  stay last and move from slots 13 and 14 to 17 and 18. What the database says about them follows (`coupledIndex`, `toggleSelectIndex`,
  `displayParamCount`).
- The main program finds them by **name**: `0x28124218` reads a knob's `sync` entry ("1") and returns the names `TempoSync1` and
  `SyncSelect1`. So they can move, but not be renamed.
- **A copied gain** (`twins` of type 0x80), as the crossover filters of 3-Band Comp.
- **A stock block without a menu item** (`HIDDEN`): its item is made in the form of the folder's first one.
- **Titles:** from 27 blocks on, the title code searches the preset id in a table (`key_title_arm.MAX_COMPARES`). The old chain of
  compares was out of reach at 32 blocks. Builds with fewer have the old code.

## Offline checks (2026-12-25)

- TBA1 without the new flags is byte for byte the same (`4295687a`, before the name fix).
- Followed through the finished graphs, with every setting of the delay's own Low Cut, High Cut and Dyn Type: only the detectors hear the
  key. With Key = Self and both cuts Off, all six are the stock blocks.
- Every stock knob reaches the same parts through the same steps as in stock, tempo sync too. Compression reaches the copied gains.
- Every other stock block is stock's.
- The title code gives the right title for each of 32 blocks and the stock name for any other, in the Thumb interpreter.
- All six are smaller than 3-Band Comp Key Stereo, which passed on the unit.
- Full suite: 354 passed, none failed, 8 skipped (missing Stomp files and tools), four new tests among them. The firmware map: 27 passed.
  Run again after the name fix: two tests pin the checksum of builds with real-gear names and got new ones; with the old name back they
  have the old checksums.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists the four new ones last, **Delay has a fourth folder, Sidechain,** with two. Distortion -> Legacy
   has Sub Oct Fuzz, Bronze Master and Killer Z, and they play.
2. The titles read right on all blocks, old and new (new title code). The three stereo ones have the stereo icon.
3. **Ampeg Opto Comp:** Key = Self against stock, mono and stereo: equal. Key = USB 3-4: turned down by the key; more with Compression up;
   in stereo each side by itself.
4. **Transient Shaper, Key = Self first:** does the hidden block work at all? A drum loop with Attack at both ends, then Sustain at both
   ends. Then Key = USB 3-4 with a click against a steady tone: Attack raises or lowers the tone at each click.
5. **Transient Shaper Stereo** is the heaviest block here, 46% of a path. Add it to a path with other blocks too.
6. **Ducked Delay:** Key = Self against stock: equal, repeats and ducking. Key = USB 3-4: the repeats go down while the key plays and come
   back after it; with a silent key they are never ducked. Stereo: each side by itself.
7. **Ducked Delay, tempo:** press the Time knob to set a note value, tap a new tempo, save and reload the preset: Time follows. The two
   hidden values must not show on any page.
8. **Ducked Delay, trails:** bypass it and change snapshot while it repeats: as the stock block.
9. Key Listen on each of the six; turning it on in one turns it off in the others. After a reload it is Off.
10. Save, reload, power-cycle, snapshots with Key and Key Low Cut.

**Risk: medium.** New here: a delay as key block with knobs after Key Listen, and a stock block that was never released. **Recovery:**
TBA1 (footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).

## On the unit (2026-12-25, build `92932b31`, flashed 16:36 to 16:55 UTC, 5804 steps)

| Check | Result |
|---|---|
| Standard checks, all 16 key block pairs | no FAIL (Ducked Delay's stopped on a wrong expectation of the check: a delay's last value is Trails; corrected, run again: PASS) |
| Titles and stereo icon, 32 blocks (new title code) | right |
| Ampeg Opto Comp Key | works, mono and stereo (each side by itself); Key = Self = stock within 1 dB |
| Ducked Delay Key | works, mono and stereo (each side by itself, repeats -30 dB with Ducking at 100 %); Key = Self = stock within 1 dB |
| Ducked Delay, tempo | knob 1 pressed gives 1/4; 100 BPM 600.0 ms, tapped 91 BPM right to 0.1 ms; the note value's steps as stock |
| Transient Shaper Key, mono | works: Attack +30 / -30 with Key = Self 4.7 dB apart, Sustain 20 dB; the key's hits lift a steady noise by 6 dB |
| **Transient Shaper Key, stereo** | **only the left side**: Attack and Sustain do nothing on the right, with any key and with Self |
| Distortion -> Legacy: Sub Oct Fuzz, Bronze Master, Killer Z; Dynamics -> Legacy: Boost Comp | let sound through |
| Save and reload with Key, cuts and a note value (four blocks) | read as saved |
| Power cycle with saved values (17:40 UTC) | read as saved; the scratch preset 32D is empty again |
| Key Listen on Opto Comp and Ducked Delay, Clear Listen; Key Listen Off after save and reload | right |
| Not done | Transient Shaper Stereo beside other blocks, Ducked Delay's trails, snapshots, Delay -> Sidechain by hand |

**The right side is Line 6's own fault, not the port's** (`scripts/blob_links.py`): in the stock hidden block Attack (slot 1) and Sustain
(slot 2) reach the op 24 nodes of members 24 and 25 (left) only. Those of members 16 and 17 (right) read their envelopes (members 7, 14)
but have no knob. Fixed in DFK2 (`DFK_TEST1.md`): two more edges, slot 1's and slot 2's nodes to the right's op 24 nodes.
