# DFK1: Dynamix Flanger Key (`NAM_KEY_FLANGER=1`)

Status: built and checked offline 2026-12-25, **not on the unit yet**. The owner confirmed the preset ids, and
the flash once ODT1 has passed. On hold: ODT1 passed only in part (`ODT_TEST1.md`).
Needs `NAM_KEY_PAIRS=1` and `NAM_TABLES_SDRAM=1`.

| Tag | Flags | MD5 |
|---|---|---|
| DFK1 | ODT1 + this one: every block so far (34) | `5f724eae` |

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

## Offline checks (2026-12-25)

- ODT1 without the new flag is byte for byte the same (`03349ad3`).
- Followed through the finished graphs: only the envelope's input changes with the key. With Key = Self and both cuts Off, both blocks are
  the stock ones.
- Every stock knob reaches the same parts through the same steps as in stock, Speed with tempo sync too.
- The code never tests for the two preset ids, and no other menu item goes.
- Every other stock block is stock's.
- Full suite: 358 passed, none failed, 8 skipped (missing Stomp files and tools), four new tests among them. The firmware map: 27 passed.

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

**Risk: low to medium.** The same parts as ODT1's blocks; new is only the folder in Modulation. **Recovery:** ODT1.
