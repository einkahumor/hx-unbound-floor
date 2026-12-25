# KCO1: the key's Low Cut and High Cut really off at Off (`NAM_KEY_CUT_OFF=1`)

Status: **KCO1 and KCA1 passed on the unit 2026-12-25**, in the other session's builds (`eaa5b452`, `a6fa1c3e`): Mutant and Autofilter Key with
Self equal stock to 0.0 dB on noise from 5 Hz. Results: `SIDECHAIN_REPORT_2026-12-25.md`. Not run: Mystery Filter and Hard Gate in the
noise comparison, saved cuts after a power cycle. Needs `NAM_KEY_PAIRS=1`.

| Tag | Flags | MD5 |
|---|---|---|
| KCO1 | EFK1 + this flag | `9e34477d` |
| KCA1 | LRA1 (every block) + this flag | `dfdd760d` (was `24817ef1`: four folder names, see `LRS_TEST1.md`) |

## The fault

- The other session measured it on EFK2 (2026-12-25): with **Key = Self** and both cuts Off, Mutant and Autofilter Key did not match
  the stock blocks on noise from Aux (Mutant up to -8.6 dB between 1.6 and 6.4 kHz, Autofilter up to -2.2 dB above 6.4 kHz).
- The cause is below 100 Hz. The same made noise on Guitar: from 5 Hz they differ (up to 1.6 and 0.5 dB); from 100 Hz they equal
  stock to 0.1 dB.
- "Off" was a real filter at 19.9 Hz. It takes the very lowest sounds out of the key, the stock detector hears them, and an envelope
  filter turns that into a different sweep.
- **Every key block since KF1 has it,** Hard Gate too. Only Mutant and Autofilter were measured. The sound itself never went through
  these filters, only the key.

## The fix

- Line 6's own Low and High Cut block takes its filters out of the graph at Off. The knob also goes through a comparison (from 20 Hz up;
  up to 20 kHz) that sets an on/off input of the graph, and the filter runs only while that is on.
- The key blocks now do the same, with the same nodes: one on/off input per cut. The stage compares them with the stock block node for
  node and stops if they differ.
- No new DSP code. Knobs, preset values, preset ids and DSP costs stay the same.

## Offline checks (2026-12-25)

- Without the flag SKP1, EFK1 and LRA1 are byte for byte the same (`19081b43`, `fc1c5a87`, `02e2e305`).
- All 24 key blocks: with Key = Self and both cuts Off, the graph computes exactly what the stock block's does, with no extra filter.
  With a cut on, its filters are where they were.
- Not run in the simulator: the comparisons themselves, which are Line 6's compressed code. What they do is read from the stock block.
- Full suite: 345 passed, 8 skipped (missing Stomp files and tools), three new tests among them.

## Checks on the unit

1. Mutant and Autofilter Key, Key = Self, cuts Off, against stock: the same noise from Aux, and from 5 Hz on Guitar. Now equal.
2. The same for Hard Gate and Deluxe Comp Key.
3. Low Cut from Off to 100 Hz to 1 kHz and back, High Cut from Off to 1 kHz and back, with Key Listen on: the key loses its lows or
   highs, and at Off it is whole again. On a stereo block both sides.
4. A preset saved with Low Cut at 200 Hz: after loading and after a power cycle the cut is on without touching the knob. Snapshots
   with different cuts.
5. Low Cut at exactly 20 Hz: on, and no click louder than on Line 6's own Low and High Cut block.

**Then KCA1,** which has every key block (18 in Dynamics -> Sidechain, 6 in Filter -> Sidechain): all of the above on one block
of each kind, then `RKK_TEST1.md` (Rochester, Kinky Comp) and `LRS_TEST1.md` (LA Studio Comp, Red Squeeze), whose blocks have not been on
the unit yet.

**Risk: low** for KCO1, medium-low for KCA1. **Recovery:** the last build that passed (footswitches 6 + 12 at power-on, Line 6 Updater in Offline Mode).
