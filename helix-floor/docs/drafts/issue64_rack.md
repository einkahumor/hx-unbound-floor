(Posted: #64, 2026-12-29.)

Hi all. On my fork, the Floor's builder page can now build HX Unbound for the Rack too, from your own stock 3.80.0 file.

**No build has been installed on a Rack yet.** I only have a Floor, so this has only run in an emulator (about 940 of the 2,400 tests that pass for the Floor pass for the Rack too; most of the rest can't run there: they need code compiled for the Rack, or cover parts it doesn't get, like the new screens). It may not start on a real unit. I'm looking for someone to try it.

Page: https://einkahumor.github.io/hx-unbound-floor/floor-web/ (choose your file, then tick "HX Unbound (experimental)")
Code: [`hx-unbound-for-all`](https://github.com/einkahumor/hx-unbound-floor/tree/hx-unbound-for-all), notes in [MODELS_PORT.md](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/docs/MODELS_PORT.md)

**What it can build for the Rack**
- NAM A2 Lite, Pedal and Lite 16 / 14
- DSP meter, Focus View, real-gear names, boot screen
- IR/NAM filter
- Sidechain: 38 blocks (19 effects, mono and stereo: gates, compressors, filters, delays and more) that listen to another input, with SC Listen to hear it. These are in every HX Unbound build
- Headphones Monitor with more sources, also in every HX Unbound build
- Fixes for Line 6's own bugs: the USB stall and clicks, and two stereo faults (3-Band Comp, Horizon Drive)
- A build tag, shown when it starts

**Not yet:** the new screens (Look A; about 5.5 KB of fast memory short), the NAM store, NAM Full, the metronome.

**Before you start:** back up your presets and IRs, and have Line 6's stock 3.80.0 file and Line 6 Updater ready. To recover, hold knobs 1 + 6 while switching on, then install the stock file in Offline Mode. That's from Line 6's support page; I've only done the Floor's version. Keep the volume low, and don't use it at a gig.

**Please go in this order, and stop if something is wrong:**
1. Only the fixes and a build tag. Does it start, show the tag, connect to HX Edit and sound normal?
2. Tick HX Unbound, with every other new box off. Convert a capture on the page, import it as a User IR and play it through a NAM A2 Lite block. Then add a Hard Gate from Dynamics > Sidechain: does its Sidechain knob pick the input it listens to?
3. Add the boot screen, DSP meter, Focus View and names. With the meter you can read what a NAM block costs on a Rack, which is still open in the list above.
4. Then one option at a time. Before installing any other firmware, set Headphones Monitor back to Multi, 1/4" or XLR.

For each step, please post the options, the MD5 the page shows, and what worked or didn't.

@samuellloydshelby thanks for the soak test of Nekoshin00's port. You and @mighty190E both offered to test: would one of you like to try step 1? Step 3 then covers the DSP cost you asked about.

**Planned next:** fixing what you find, then a read-only check of how the Rack uses its memory card (needed before the NAM store), then NAM Full, the new screens and the metronome. Once it has run on real units I'd like to offer the builder here as a PR. The sidechain blocks come first, in a PR of their own.

Thanks to Nekoshin00, whose Rack port showed that this works on real hardware.

🤖 Drafted with [Claude Code](https://claude.com/claude-code)
