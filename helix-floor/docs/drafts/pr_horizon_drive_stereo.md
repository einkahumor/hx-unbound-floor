<!-- POSTED 2026-12-28 as #125. PR from einkahumor:fix/horizon-drive-stereo to Suddl3:main. Title:
     Stock stereo Horizon Drive: Gate Range reaches the left side too -->

The stock Horizon Drive in stereo has a fault of Line 6's: Gate Range changes the gate on the right side only. This fixes it in every build, with no option on the page.

**Cause.** The block ends in a gate a side, and Gate Range picks its curve, Authentic or Extended. In the stereo block's data the knob is linked to the right gate only, so the left one stays on Authentic. The mono block and the stereo Horizon Gate have the link on every side.

**Measured on stock 3.80.0**, Gate Range on Extended, Gate at its highest, the same noise into both sides:

| Noise in | Stereo, left / right | Mono |
|---|---|---|
| -55 dBFS | **-59.1 / -68.5** | -68.6 |
| -65 dBFS | **-78.1 / -79.6** | -79.6 |
| -75 dBFS | **-87.2 / -87.9** | -87.9 |

**Fix.** The missing link: four words in the block's data (Entry 5). They come off the end of the old stock directory, which nothing reads after `stage_model.py`, so Entry 5 keeps its length and NAM Full's table stays where it's read from. Knobs, preset values and DSP cost stay. The new stage refuses anything but stock's block, word for word.

**What people will notice:** a preset with this block in stereo **and** Gate Range on Extended gates harder on the left. On Authentic, the default, nothing changes.

**Tested**
- With the fix off (`NAM_HDRIVE_FIX=0`), `SMNLFIV` is still `afc927ab`, byte for byte.
- On my Floor, in a build of my fork (more options, the same block data word for word), measured as above: left and right are the same on both settings, at all six levels from -20 to -75 dBFS. Extended now gives -68.6 / -68.6, -79.6 / -79.6 and -87.9 / -87.9. The mono block is as before.
- **Not yet on a Floor:** this branch's own builds. All 12 reference builds change, so the page's "tested" marks no longer match.

Details: `helix-floor/docs/STOCK_HORIZON_DRIVE.md`. The stock stereo 3-Band Comp has a similar fault, fixed in #124. These two, #122 and #123 touch some of the same files (firmware map, reference builds), so after one is merged the others need a refresh; I'll do that.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
