# DCK1: Deluxe Comp Key, mono and stereo (`NAM_KEY_COMP=1`)

Status: **replaced by SKP1 (`SKP_TEST1.md`) before any flash: don't flash DCK1.** SKP1 has these blocks with the new Key
list and a stereo key. Third block with a sidechain, after Hard Gate and Noise Gate.

## What changed

- Dynamics -> Sidechain gets **Deluxe Comp** (preset id 435, DSP cost 275) and **Deluxe Comp Stereo** (436, 397). Each is
  the stock Deluxe Comp plus Key, Low Cut, High Cut and Key Listen.
- No new DSP code (Entry 2 is unchanged). Entries 0, 4 and 5 change.
- **How it is wired:** the stock block rectifies its input straight into the detector, so there is no raw key to
  replace. A new first member copies the input to the key buffer; then InputTap, the key filters, ListenWrite, the
  stock rectifier in place, and the stock compressor.
- **Difference from stock:** the stock stereo block detects the louder of left and right. This one detects
  L + R (-6 dB each), as Hard Gate Stereo does. With Key = Self, a sound on one side only is detected 6 dB lower;
  a sound in the middle the same.
- **Preset ids:** no free id was left, so the two models take those of two stock Legacy compressors, **Vetta Comp** (435)
  and **Vetta Juice** (436) (the owner's choice, 2026-12-25; docs/SIDECHAIN.md, "Preset ids"). Both leave Dynamics ->
  Legacy, and a preset that uses one (a factory or downloaded one too) opens with Deluxe Comp Key in its place. The
  first DCK1 build (`afdea7e6`, ids 586 / 587 of the hidden Transient Shaper) is replaced: don't flash it.

## Offline checks (2026-12-24, on branch `claude/pensive-wright-en0ye8`, NGK1's flags)

- Without the flag the build is byte for byte NGK1 (`85427284`), and without Noise Gate too the one before (`6679df30`).
- DCK1 `f3ae80bc` (2026-12-25): every build check and guard test passes.
- `test_deluxe_comp_signal_path` follows the signal through the finished graph: with a key, only the filtered key
  reaches the detector, on both sides; with Self, the block's own signal.
- The stock rectifier, in the simulator, works on its own input buffer.
- **Room:** 8 bytes are left in the seg0 cave. A further block needs `NAM_TABLES_SDRAM=1` or another home for the tables.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists six items, Deluxe Comp and Deluxe Comp Stereo last. Dynamics -> Legacy lists
   five: Tube Comp, Red Comp, Blue Comp, Blue Comp Treb, Boost Comp; the last one can be picked and plays.
2. Deluxe Comp: 11 knobs (Threshold, Ratio, Attack, Release, Mix, Level, Knee, Key, Low Cut, High Cut, Key Listen);
   title "Deluxe Comp Key"; the stereo one has the stereo icon. The gates keep their titles.
3. Key = Self: compresses like the stock Deluxe Comp at the same settings, with the same gain-reduction meter.
4. Key = another input: ducks on that input only (Threshold low, Ratio 20:1), both channels together on the stereo one;
   paths 1 and 2.
5. Low Cut / High Cut change what it reacts to, not the sound itself.
6. Key Listen plays the key, not the compressed signal; it turns the gates' Key Listen off and the other way round;
   Clear Listen works; saved Off.
7. Save, reload and power-cycle a preset with both. A preset with Hard Gate Key and Noise Gate Key loads the same.
8. Stock Deluxe Comp still works as before.

**Risk: medium.** Stock parts, but a new graph shape and taken-over preset ids. A wrong graph would fail when the block
is added, not at boot. **Recovery:** the last build that passed (footswitches 6 + 12 at power-on, Line 6 Updater in
Offline Mode).
