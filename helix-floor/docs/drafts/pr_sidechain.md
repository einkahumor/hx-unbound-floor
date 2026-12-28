(Posted 2026-12-28 as #131. Branch `sidechain-blocks`, worktree `~/Code/hx-unbound-floor-sk`.)

Title: Sidechain blocks: 38 blocks that listen to another input (optional)

19 stock blocks, mono and stereo, whose detector can listen to another input than the block's own signal: a gate that opens when the kick on Return 1 hits, a delay that ducks under the mic, a compressor worked by USB 3-4. They are copies in a new **Sidechain** folder in Dynamics, Filter, Modulation and Delay; the stock blocks stay as they are. One box on the builder page adds them, **off by default**. Without it every build is byte for byte what it was: all 12 reference builds are identical.

**The blocks:** Hard Gate, Noise Gate, Horizon Gate, Deluxe Comp, Rochester Comp, Kinky Comp, LA Studio Comp, Red Squeeze, 3-Band Comp, Ampeg Opto Comp, Autoswell, Transient Shaper, Mutant Filter, Mystery Filter, Autofilter, Dynamix Flanger, Ducked Delay, Adriatic Swell, Vintage Swell.

These are the blocks that have a Sidechain on Line 6's Helix Stadium: all its Dynamics models but Feedbacker ([manual](https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks)), and Mutant Filter, Mystery Filter and Autofilter (named in the manual of [Stadium Native](https://manuals.line6.com/helix-stadium-native/v1.4/effect-blocks)). I left out the Legacy compressors, and added five that have no Sidechain there as far as the manuals say: Dynamix Flanger, Ducked Delay, Adriatic Swell, Vintage Swell, and Transient Shaper, which the Stadium doesn't have.

**Each has its stock knobs and four more:**
- **Sidechain**: Self (as stock), Guitar, Aux, Mic, Return 1 to 4, Return 1-2, 3-4, USB 1-2, 3-4, 5-6, 7-8
- **Low Cut** and **High Cut** for the sidechain signal
- **SC Listen**: hear that signal in the headphones while you set it up. It is never saved, only one block can have it on, the screen says so while it is on, and Clear Listen in the Action panel turns it off. Global Settings > Ins/Outs, page 3, SC Listen Output adds the 1/4", XLR or Digital outputs.

They cost about 2% of a path's DSP more than the stock block (3-Band Comp 4 to 7%).

**What it changes in the firmware** (all of it only with the option):
- Block numbers go past 832, stock's last one (834 to 865): the free numbers are nearly used up by the NAM blocks. User defaults work for them too. No stock block loses its number, but for Transient Shaper, which no list of the Floor shows: its Sidechain version takes 586 and 587.
- The DSP code is in primitives and library functions that nothing uses. The build checks the stock bytes, runs our code in the simulator against Line 6's own input readers, and compares the finished image again.
- With NAM Full: its fixed addresses follow the graphs, which move.

`helix-floor/docs/SIDECHAIN.md` has the numbers, the costs, what each block does with a stereo pair, and how it works.

**Tested on my Floor:** this branch's `SMNLFIVK` build as it was just before I merged #128 into it, with only a build tag added (#122). With #128 only the main ARM program differs: the DSP code, graphs and model database are identical. That newer build passes the offline tests and has not been on a Floor. (On my Mac two tests in `test_fn_release.py` fail, `test_build_needs_only_stock` and `test_fn_run_stage`; both fail the same way on `main`, over macOS paths.) I played it: a gate opens on the chosen input only, SC Listen and its cuts work, Clear Listen turns it off, and NAM A2 Lite and NAM Full play next to it. By script:

| Check | Result |
|---|---|
| All 38 blocks load with their defaults, and SC Listen is on in one block at a time | pass |
| Ducked Delay, mono and stereo: ducks to Guitar, USB 3 and USB 4, and sounds like the stock block with Sidechain on Self | 8 of 8 |
| SC Listen Output: off, Phones, + 1/4", + XLR, + Digital, cleared | 6 of 6 |
| A saved preset loads as it was saved | pass |

My fork's builds have had the blocks since 25 December. There, more of them were checked by sound, and presets, a favorite and user defaults came back after a power cycle. The `SPMNLVK` build has not been on a Floor. HX Edit doesn't know the blocks; I haven't tried what it does with a preset that has one.

**Good to know**
- It goes with the page's two builds only (`SMNLFIVK`, `SPMNLVK`), so there are two more reference builds, not twice as many.
- 3-Band Comp Stereo is a copy of the stock block, so it has the fault that #124 fixes. When #124 is merged, I'll put the same fix in the copy.
- It touches the firmware map and the reference table, as my other open PRs do (#122 to #125, #129). #128 has put those five in conflict; I'll refresh them, and whichever is left each time one is merged.

**Planned next**, each a PR of its own:
- Digital In (S/PDIF, and AES through the Variax jack) as a sidechain source, with a setting for the digital input
- More sources in the headphones: Return 3/4 and Digital In in Headphones Monitor
- Send, Return and FX Loop blocks that go to USB and Digital
- The builder page for the Helix LT and Rack too: they build and pass the emulator tests, and I'm looking for people who can try them

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
