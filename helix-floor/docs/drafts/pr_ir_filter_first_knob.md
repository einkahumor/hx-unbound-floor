<!-- POSTED 2026-12-27 as Suddl3/hx-unbound-floor#123. PR from einkahumor:fix/ir-filter-first-knob (c9b741f) to Suddl3:main. Title:
     IR / NAM slot filter: new blocks keep knob 1's exact default -->

With the IR/NAM filter in the build, some new blocks start with knob 1 slightly off its default. For example, AM Ring Mod starts at 1300 Hz instead of 1280, and MM4 Jet Flanger at 0.60 instead of 0.55.

**Cause.** After every model assignment, the filter sends a step of 0 on knob 1, to put IR and NAM blocks on a slot that holds something they can play. Other blocks get that step too. The comment says it changes nothing for them, but the stock step code rounds a decimal value to its display step even when the step is 0.

**Fix.** A step of 0 now puts the old value back before the slot rule runs. The code that sets the turn's direction got shorter to make room, so both modules (`ir_filter.bin`, `ir_filter_lite.bin`) keep their size and symbols, and nothing else moves.

**Result on my Floor**, adding every block to an empty preset and comparing its knobs with the defaults in the firmware file:

| | Before | After |
|---|---|---|
| Blocks with knob 1 rounded | 70 | 0 |
| IR block | starts on the first slot with an IR | the same |
| Turning an IR block's knob 1 | not checked this way | up and down through exactly the 66 slots that hold an IR, stops at both ends |
| Turning a NAM block's knob 1, captures in the store | not checked this way | only the numbers that hold a capture for that block, stops at both ends (NAM Lite, Lite 16, Lite 14, Pedal, Full) |

Tested in my fork's build, which has more options than the page here, with the same filter code. The build of this branch itself hasn't been on a Floor.

**Reference builds:** the four on the short list with the filter (letter I) change, the other eight are identical. The recommended build `SMNLFIV` is one of the four, so the page no longer marks it as run on a Floor; `SPMNLV` keeps its mark. In the builds I compared, only the filter's bytes and Entry 0's checksum differ. `test_ir_filter.py` has new cases for the step of 0.

Presets saved with a rounded value keep it; only new blocks are affected.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
