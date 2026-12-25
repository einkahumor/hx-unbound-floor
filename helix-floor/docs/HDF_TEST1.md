# HDF1: the fix of the stock Horizon Drive, stereo (`NAM_HDRIVE_FIX=1`)

Status: **passed on the unit 2026-12-25**, in the other session's HDF1 (`6a481565`), flashed 22:09 to 22:27 UTC. Results at the end.
The owner asked for the fix and confirmed the flash.

| Tag | Flags | MD5 |
|---|---|---|
| **HDF1** | DFK2 + this fix: every block so far (34) | `5a842ad3` |

## How Horizon Drive's gate works

- Its detector hears the block's input: after a fixed low cut and a fixed input stage, before the Drive knob does anything.
- The gate itself is the block's last part, after the drive, Bright and Level. So the block is its own keyed gate already. A key of its own
  would add only outside sources, so it isn't on the list of Sidechain blocks.
- The detector is made of the same parts as Horizon Gate's.

## The fault

- **Gate Range** picks one of two curves for the gate: Authentic (the default) or Extended. In the stereo block the knob is linked to the right
  side's gate only (path 30). The left one (path 60) has no such link, so the knob can't reach it.
- The mono block has the link. So do both sides of the stereo Horizon Gate, stock and with a key.
- Read in the stock file, then **measured on the unit with DFK2** by the other session (preset numbers 583 stereo, 582 mono; the same noise on both
  sides, Gate at maximum, left / right in dBFS):

  | Noise | Stereo, Authentic | Stereo, Extended | Mono, Extended |
  |---|---|---|---|
  | -45 | -50.0 / -50.1 | -50.0 / -50.1 | -50.0 / -50.1 |
  | -55 | -59.1 / -59.1 | **-59.1 / -68.5** | -68.5 / -68.5 |
  | -65 | -78.1 / -78.2 | **-78.1 / -79.6** | -79.6 / -79.6 |
  | -75 | -87.2 / -87.2 | **-87.2 / -87.9** | -87.9 / -87.9 |
- All else on the two sides is equal, part by part: settings, curves and knobs. Only the gate filter's Q differs (0.1 left, 0.707 right).
  This type of filter seems to have no use for it: of the 1,522 in stock none has a knob on its Q, and 412 have one on the gain. Left alone.

## The fix

- One link more in the knob map of blob 474 (`stage_hdrive_fix.py`), as on the right side. Four words. HDF1 and DFK2 differ in this only.
- Numbers, knobs, preset values and DSP cost stay. **A preset with the stereo Horizon Drive on Extended gates harder on the left.** On
  Authentic nothing changes.

## Offline checks (2026-12-25)

- `test_hdrive_fix`: both sides' gates have the same links, every other link, setting and stock block is as it was, and the stage refuses anything but
  stock's block.
- Without the flag DFK2 (`80f301c6`) and TBA1 (`6af197a0`) come out the same.
- Full suite: 360 passed, none failed, 8 skipped (missing Stomp files and tools). The firmware map: 27 passed.

## Checks on the unit

0. Before the flash, on DFK2: check 2 below, to see the fault itself. Done: the fault is there (above).
1. Boots. Horizon Drive, mono and stereo, plays.
2. **Stereo, Gate Range = Extended,** Gate up, the same signal on both sides, falling below the gate: left and right equal.
3. Stereo, Gate Range = Authentic: left and right equal, and as before the fix.
4. Switch Gate Range while a quiet signal plays: both sides change.
5. Save and reload with Extended: still equal.

**Risk: low.** One stock block's knob map; no new code. **Recovery:** DFK2, which passed.

## Results on the unit (from the other session's log, 23:05 UTC)

| Check | Result |
|---|---|
| Standard checks, all key blocks | 41 of 41 pass |
| Stereo (583), Extended, noise at -55 dBFS | -68.5 left, -68.5 right (before the fix -59.1 left, -68.5 right) |
| Stereo (583), Authentic | same as before the fix |
| Mono (582) | same as before the fix |
| Gate Range turned with the knob | both sides change |
| Saved on Extended, loaded again | both sides alike, -68.6 |
| Key values saved and loaded again | all kept |

- Not run: power cycle.
- **Seen on the way, not from this fix:** with path 2's output set to None (over USB), a saved preset came back without path 1's block, a stock Gain
  too. Not known yet whether stock 3.80.0 does the same. Until then, don't save presets with path 2's output on None.
