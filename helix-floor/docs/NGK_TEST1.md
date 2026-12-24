# NGK1: Noise Gate Key, mono and stereo (`NAM_KEY_NOISE=1`)

Status: **built offline, not flashed.** Tag code NGK. Owner's request 2026-12-24: more dynamics blocks with a
sidechain, Noise Gate first.

## What changed

- Dynamics -> Sidechain gets two more items: **Noise Gate** (preset id 381, DSP cost 240) and **Noise Gate Stereo**
  (605, 280). Each is the stock Noise Gate plus Key, Low Cut, High Cut and Key Listen, as on Hard Gate Key.
- No new DSP code (Entry 2 is unchanged). Entries 0, 4 and 5 change.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists Hard Gate, Hard Gate Stereo, Noise Gate, Noise Gate Stereo.
2. Noise Gate: 7 knobs (Threshold, Decay, Level, Key, Low Cut, High Cut, Key Listen); title "Noise Gate Key"; the
   stereo one has the stereo icon. Hard Gate still says "Hard Gate Key".
3. Key = Self: gates like the stock Noise Gate at the same settings. Mono on path 1, stereo on path 2.
4. Key = another input: opens on that input only, both channels together on the stereo one.
5. Key Listen plays the key; turning it on in Noise Gate turns Hard Gate's off and the other way round; Clear Listen
   works with each; saved Off.
6. Save, reload and power-cycle a preset with both; an older preset with Hard Gate Key still loads the same.

**Risk: medium-low.** Same recipe as Hard Gate Key Stereo, with stock parts. A wrong composite would fail when the
block is added, not at boot. **Recovery:** the last build that passed (footswitches 6 + 12 at power-on, Line 6 Updater
in Offline Mode).
