(Posted: #65, 2026-12-29.)

Hi all. On my fork, the Floor's builder page can now build HX Unbound for the LT too, from your own stock 3.80.0 file.

**No build from it has been installed on an LT yet.** I only have a Floor, so this has only run in an emulator (about 1,450 of the 2,400 tests that pass for the Floor pass for the LT too; most of the rest can't run there: they need code compiled for the LT, or cover parts it doesn't get). It may not start on a real unit. I'm looking for someone to try it.

Page: https://einkahumor.github.io/hx-unbound-floor/floor-web/ (choose your file, then tick "HX Unbound (experimental)")
Code: [`hx-unbound-for-all`](https://github.com/einkahumor/hx-unbound-floor/tree/hx-unbound-for-all), notes in [MODELS_PORT.md](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/docs/MODELS_PORT.md)

There is also [LoyK's LT port](https://github.com/LoyK/hx-unbound-lt), which has already run on an LT with NAM A2 Lite, the NAM store and the DSP meter. Mine is a different approach: one builder for the Floor, LT and Rack, which finds the LT's addresses itself. I compared them with LoyK's, which helped a lot.

**What it can build for the LT**
- NAM A2 Lite, Pedal and Lite 16 / 14
- DSP meter, Focus View, real-gear names, boot screen
- The new screens (Look A) and live look
- IR/NAM filter
- Sidechain: 38 blocks (19 effects, mono and stereo: gates, compressors, filters, delays and more) that listen to another input, with SC Listen to hear it. These are in every HX Unbound build (Aux, Mic, Return 3 and Return 4 aren't there on the LT)
- Fixes for Line 6's own bugs: the USB stall and clicks, and two stereo faults (3-Band Comp, Horizon Drive)
- A build tag, shown when it starts

Not everything fits at once; the page tells you when to switch something off. Focus View starts switched off on the LT, because Home switches between Edit and Play view there.

**Not yet:** the NAM store, NAM Full, the metronome. Headphones Monitor's extra sources don't apply, as the LT has no Return 3/4.

**Before you start:** back up your presets and IRs, and have Line 6's stock 3.80.0 file and Line 6 Updater ready. To recover, hold footswitches 6 + 12 while switching on, then install the stock file in Offline Mode. That's from Line 6's support page; I've only done it on a Floor. Keep the volume low, and don't use it at a gig. Presets with the Lite blocks from andreidevs' build may not carry over.

**Please go in this order, and stop if something is wrong:**
1. Only the fixes and a build tag. Does it start, show the tag, connect to HX Edit and sound normal?
2. Tick HX Unbound, with every other new box off. Convert a capture on the page, import it as a User IR and play it through a NAM A2 Lite block. Then add a Hard Gate from Dynamics > Sidechain: does its Sidechain knob pick the input it listens to?
3. Add the boot screen, DSP meter, Focus View and names. Does Home still switch between Edit and Play view?
4. Then one option at a time, the new screens last.

For each step, please post the options, the MD5 the page shows, and what worked or didn't.

@ardanazeduardo-dotcom @Jester27 you both already run modified firmware. Would one of you like to try step 1? @wynnphillips thanks for offering too. As this would be your first custom firmware, I'd wait until someone else has got through steps 1 and 2.

**Planned next:** fixing what you find, then a read-only check of how the LT uses its memory card (needed before the NAM store), then NAM Full and the metronome. Once it has run on real units I'd like to offer the builder here as a PR. The sidechain blocks come first, in a PR of their own.

Thanks to andreidevs and LoyK, whose LT ports showed that this works on real hardware.

🤖 Drafted with [Claude Code](https://claude.com/claude-code)
