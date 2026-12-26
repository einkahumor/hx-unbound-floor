# HDF1: the fix of the stock Horizon Drive, stereo (`NAM_HDRIVE_FIX=1`)

Status: **PASSED on the unit 2026-12-25** (flashed 22:09-22:27 UTC from the Pi, 5806 steps; built on the test branch from f2bbe01, `6a481565`).
Not run: power cycle.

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

## Result on the unit (2026-12-25)

The same noise on both sides, Gate at maximum, left / right in dBFS (`auto/hdrive_check.py`):

| Noise | Stereo, Authentic | Stereo, Extended | Mono, Extended |
|---|---|---|---|
| -45 | -50.0 / -50.1 | -50.0 / -50.1 | -50.0 / -50.1 |
| -55 | -59.1 / -59.1 | **-68.5 / -68.5** | -68.5 / -68.5 |
| -65 | -78.1 / -78.2 | **-79.6 / -79.6** | -79.6 / -79.6 |
| -75 | -87.2 / -87.2 | **-87.9 / -87.9** | -87.9 / -87.9 |

| Check | Result |
|---|---|
| 1. Suites R + E, every Key block expected | 41 PASS, 0 FAIL |
| 2. Stereo, Extended | PASS: the left side gates as the right one |
| 3. Stereo, Authentic | PASS: as before the fix |
| 4. Gate Range turned on the panel | PASS: both sides, -59.1 -> -68.7 |
| 5. Saved on Extended, loaded again | PASS: -68.5 / -68.5 -> -68.6 / -68.6 |
| Key values of 431, 453, 382 saved and loaded again | PASS |

**Seen on the way, not this fix:** a preset saved with **path 2's output set to None** (over USB, command 42) loads without path 1's blocks. A
stock Gain block goes too; path 2's input on None does no harm. Whether stock 3.80.0 does it, or the panel can cause it, is not
known. Check 5's first two runs failed on that: the check itself had set the output to None.
