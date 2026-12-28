<!-- POSTED 2026-12-28 as #124. PR from einkahumor:fix/3band-comp-stereo to Suddl3:main. Title:
     Stock stereo 3-Band Comp: Lo X Freq reaches the left side too -->

The stock 3-Band Comp in stereo has a fault of Line 6's: with Lo X Freq below 1000 Hz, its left and right low bands are not the same. This fixes it in every build, with no option on the page.

**Cause.** Each side's low band has two low-pass filters on Lo X Freq. In the stereo block's data, the right side's first filter gets the knob twice and the left side's never, so the left one stays at 1000 Hz. The mono block is right.

**Measured on stock 3.80.0**, the same noise into both sides, left minus right:

| Lo X Freq | Low band alone, around 500 Hz | All bands, other knobs at their defaults |
|---|---|---|
| 200 Hz | +12.5 dB | up to 1.5 dB apart |
| 400 Hz (default) | +3.8 dB | up to 0.8 dB apart |
| 1000 Hz | 0.0 dB | 0.0 dB |

**Fix.** One word of the block's data (Entry 5). Knobs, preset values and DSP cost stay. The new stage refuses anything but stock's block, word for word.

**What people will notice:** a preset with this block in stereo sounds slightly different on the left, unless Lo X Freq is at 1000 Hz. In normal use it's a small difference; it is large only when the low band is turned up or soloed.

**Tested**
- With the fix off (`NAM_3BAND_FIX=0`), `SMNLFIV` is still `afc927ab`, byte for byte. With it on, one byte of Entry 5 differs, and the checksums.
- On my Floor, in a build of my fork (more options, the same block data word for word): left minus right is 0.0 dB in every octave from 63 Hz to 4 kHz with a signal in it. That's with the low band alone and with all bands at their defaults, Lo X Freq at 100, 200, 400 and 1000 Hz.
- **Not yet on a Floor:** this branch's own builds. All 12 reference builds change, so the page's "tested" marks no longer match.

Details: `helix-floor/docs/STOCK_3BAND.md`. The stock stereo Horizon Drive has a similar fault, fixed in #125. These two, #122 and #123 touch some of the same files (firmware map, reference builds), so after one is merged the others need a refresh; I'll do that.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
