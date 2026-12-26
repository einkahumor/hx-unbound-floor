# DFK2: Dynamix Flanger Key (`NAM_KEY_FLANGER=1`), and the fix of Transient Shaper Key Stereo

Status: **PASSED on the unit 2026-12-25** (scripted; one fault of looks, see "Results on the unit"). Flashed 20:32-20:51 UTC, instead of
DFK1. The unit's build is `ec0f10e4` (the same code from `hx-unbound-for-all-ngk` 6d3b4df, mix letter 9).
Needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 |
|---|---|---|
| **DFK2** | DFK1 + the fix of Transient Shaper Key Stereo | `80f301c6` |
| DFK1 | ODT1 + the flanger: every block so far (34). Not to be flashed | `5f724eae` |

DSP graph data 0x85e18 of 0x92946 words. Entry 2 has 3,636 bytes left (as ODT1: no new DSP code), Entry 4 6,212.

## The block

| Block | Preset ids | Was | DSP cost mono (stock) | DSP cost stereo (stock) | Folder |
|---|---|---|---|---|---|
| Dynamix Flanger Key | 453, 454 | 80A Flanger, AC Flanger (Modulation -> Legacy) | 535 (390) | 730 (530) | Modulation -> Sidechain (new) |

- One control signal moves the flanger's delay. **Ctl Select** picks where it comes from: LFO, Envelope or Manual. Each has a gate that is
  open for its own setting only.
- **The key goes into the envelope's chain,** in front of all of it (Env Input, Env Lag, CV Decay, CV Dynamics) and in front of its gate.
  So it works with Ctl Select on Envelope only. The sound, the LFO and the Manual knob never meet it.
- The stock mono block starts on LFO and the stereo one on Envelope. Both Key blocks keep that.
- Stereo: the larger side of the key works one envelope, and that moves both sides, as in stock.
- 13 stock knobs, then Key, Low Cut, High Cut, Key Listen: 17 on three pages. The two hidden tempo sync values move from slots 14 and 15 to
  18 and 19, as Ducked Delay's.

The report called this block hard because the envelope and the LFO meet in one signal. They meet after the envelope is made, so they are
no obstacle.

## The fix of Transient Shaper Key Stereo

- In Line 6's hidden stereo block the Attack and Sustain knobs reach the left side's gains only (members 24 and 25). On the Floor the right
  side of ODT1's block did nothing, with any key and with Self.
- The right side is complete but for those two links: its parts, constants and level curves are the mono block's, one for one.
- `Model.links` adds them: Attack to member 17's gain, Sustain to member 16's, as in the mono block. No flag: `NAM_KEY_TRANSIENT` always
  has it. The hidden stock block itself is left alone, because no menu or preset number leads to it.
- DFK2 and DFK1 differ in this one block's data (8 words) and the checksum. Same DSP cost.

## Offline checks (2026-12-25)

- **New: every stereo block against its mono version,** all 17 pairs (`test_stereo_blocks_have_the_mono_links`). It finds both of Line 6's
  faults, this one and the stock 3-Band Comp's, and no other.

- DFK1 without the new flag was byte for byte ODT1 (`03349ad3`). TBA1 is still the same (`6af197a0`).
- Followed through the finished graphs: only the envelope's input changes with the key. With Key = Self and both cuts Off, both blocks are
  the stock ones.
- Every stock knob reaches the same parts through the same steps as in stock, Speed with tempo sync too.
- The code never tests for the two preset ids, and no other menu item goes.
- Every other stock block is stock's.
- Full suite: 359 passed, none failed, 8 skipped (missing Stomp files and tools), five new tests among them. The firmware map: 27 passed.

## Checks on the unit

1. Boots. **Modulation has a fourth folder, Sidechain,** with two items. Modulation -> Legacy lacks 80A Flanger and AC Flanger only.
2. Titles: "Dynamix Flanger Key", the stereo one with the stereo icon.
3. Key = Self against the stock block, mono and stereo, on each of LFO, Envelope and Manual: equal. (The LFO runs freely, so compare its
   sweep, not sample by sample.)
4. Ctl Select = Envelope, Key = USB 3-4, a steady noise as sound: the flanging moves with the key and stands still with a silent key.
   Stereo: the key on one side only moves both sides.
5. Ctl Select = LFO, then Manual, with a loud key: no effect of the key.
6. **Tempo:** set Speed to a note value, tap a new tempo, save and reload: Speed follows. No tempo sync values on any page.
7. Key Listen (value 16) plays the key and is Off after a reload.
8. Save, reload and power-cycle with Key and Low Cut set.
9. **Transient Shaper Key Stereo (587):** Self, hits on the guitar, Attack at both ends, then Sustain at both ends: left and right equal, and
   as the mono block. Key = USB 3-4, Attack up: hits on USB 3 move the left side only, on USB 4 the right side only. The same with Sustain.
10. Transient Shaper Key mono, Ampeg Opto Comp and Ducked Delay: a quick look that they are as in ODT1.

**Risk: low to medium.** The same parts as ODT1's blocks; new is only the folder in Modulation. **Recovery:** TBA1, the last
build that passed completely.

## Results on the unit (2026-12-25, build `ec0f10e4`)

| Check | Result |
|---|---|
| Boot, tag, standard checks with all 16 key blocks expected | 41 passed, none failed |
| Flanger, Key = Self against stock 304 / 305: LFO, Envelope, Manual | equal: delay within 0.02 ms, LFO within 0.01 Hz |
| Ctl Select = Envelope, Key = USB 3-4 | the key moves the delay (0.31 -> 9.67 ms mono, 5.1 ms stereo), one side moves both; other sources do nothing |
| Ctl Select = LFO, Manual, with a loud key | no effect of the key |
| Tempo sync at 1/4, 60 and 40 BPM | 1.00 and 0.67 Hz, as stock |
| Save and reload with Key, cuts and a note value; Key Listen after it | as saved; Off |
| Titles, folder Modulation -> Sidechain, Legacy starts with Goatkeeper and ends with Sweeper | as planned |
| **Transient Shaper Key Stereo, Attack +30:** hits on USB 3, on USB 4 | left only 9.8 dB, right only 9.9 dB: **the fix works** |
| Transient Shaper, Attack -30 | 2 to 3 dB of swing, mono and stereo alike, on the key's own side only: under the check's limit (4 dB), as ODT1 |
| Ampeg Opto Comp 8/8, Ducked Delay 8/8 and tempo 12/12, Hard Gate 8/8 against stock | passed |

The flanger's first run gave 8 fails: the check read the LFO's speed wrong, on stock's block too. The table has the second run, with
limits set from plain noise (the check's code, branch `floor-unit-checks-usb`).

**Fault of looks, in every Sidechain folder:** some long stereo names are cut in the model list, with a piece of the category's name after
them: "Dynamix Flanger S Modul", "Noise Gate Stereo Dynam", "Deluxe Comp Stere Dynam", "Autofilter Stereo Filte". Scrolling leaves bits
of it at the right edge. Seen on names of 17 letters or more ("Hard Gate Stereo", 16, is fine); the title below is right. Fixed
in the code after HDF1 (`SLN_TEST1.md`).

Not run: a power cycle with the flanger's values, Ducked Delay's trails, a snapshot change with Key values.
