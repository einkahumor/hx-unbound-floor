(Posted 2026-12-28 as #129.)

Title: NAM A2 Full: no more 0.5 s dropouts

Now and then a NAM A2 Full block goes silent for half a second and comes back by itself. On your `main` (`c1e04519`, mix `SMNLFIV`) it did so after 5 min 42 s on my Floor. In my fork's build, which has more options but the same NAM Full code, it happened about once every 4 to 15 minutes.

**Cause.** The block's own self-check on DSP 1. It mutes the block for 1,500 blocks (0.5 s) when a layer starts later than its deadline, and the deadlines come from `LIMIT` = 118,000 of a block's 150,000 cycles. `fn1_layout.py` already says that normal blocks take up to 116,000, so there was little room. I made a test build in which the length of the silence tells the cause: all four dropouts it caught were layer 8, at most 255 cycles late. The sound itself was never late.

**Fix.** `LIMIT` is 122,000. Going by the limits you tried before (111,000, 114,500, 118,000), each 3,500 cycles more make a trip about 1,000 times rarer. The check for a DSP that is really full (idle word under 3 %) stays as it is.

**Stored captures keep working.** The deadlines are part of the model table, and a capture in the NAM store carries the checksum of the whole table. With new deadlines alone, the Floor would refuse every capture stored so far and play the silent built-in one. So a spare word in the table evens out the checksum, and the layout id stays `558F6EB3`. `tests/test_fn_stored_captures.py` checks that a capture stored by an earlier release fits.

**Result on my Floor**, NAM Full alone on path 1, both paths on Multi, recorded over USB and compared sample by sample:

| | 118,000 | 122,000 |
|---|---|---|
| Dropouts | 3 in 30 minutes | 0 in 45 minutes |
| Sound of a stored capture | | the same as before (difference -122 dB) |

Both columns are my fork's build, with the same change to the limit and the same spare word. The build of this branch itself hasn't been on a Floor.

**Reference builds:** the four on the short list with NAM Full (letter F) change, the other eight are identical. The recommended build `SMNLFIV` is one of the four, so the page no longer marks it as run on a Floor. Against your `main`, its model table differs in the 24 deadlines and the spare word only. The pins in `test_fn_release.py` are new for the same reason.

In one of the three 15-minute runs the USB recording jumped by 59 samples with a click. Your `main` did the same once (58 samples), in a run where NAM Full wasn't computing, so it isn't this. I don't know yet whether it comes from the Floor or from my recorder.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
