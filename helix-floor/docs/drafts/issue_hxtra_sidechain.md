(Posted: wisemandenny/hxtra #536, 2026-12-30.)

**Title:** Sidechain for more than the Noise Gate: source and notes from the Helix Floor, if you want them

Hi. For the Helix Floor I made Sidechain versions of 19 stock effects, mono and stereo: [HX Unbound Floor #131](https://github.com/Suddl3/hx-unbound-floor/pull/131). HXtra has Input Sidechain on the Noise Gate, and #418 adds more gates, so you may be able to use some of it.

**What it does on the Floor**
- Hard Gate, Noise Gate, Horizon Gate, seven compressors, Autoswell, Transient Shaper, Mutant Filter, Mystery Filter, Autofilter, Dynamix Flanger, Ducked Delay, Adriatic Swell and Vintage Swell. They are copies next to the stock blocks, which stay as they are.
- **Sidechain** picks what the detector hears: the block itself, Guitar, Aux, Mic, a Return or a USB pair.
- **Low Cut** and **High Cut** for that signal, and **SC Listen** to hear it in the headphones while you set it up.
- About 2% of a path's DSP more than the stock block (3-Band Comp 4 to 7%).

**What might help HXtra, from what I read in `docs/resource-limits.md`**
- **Preset IDs past 832:** you have 6 left. On the Floor I moved the two tables indexed by the ID and raised the checks, so blocks 834 to 865 work, saved user defaults included (`more_ids.py`).
- **DSP code without free DSP RAM:** the sidechain code sits in stock primitives and library functions that nothing uses (`key_tap.py`, `key_listen.py`; `dsp_dead_code.py` finds such places). You already do this for some features.
- **The model database:** `db_pack.py` packs it, which made room for the 38 blocks.
- **Any input as the source:** the code jumps into Line 6's own reader of the chosen input, so it doesn't depend on the Input block or its meters.

**What I don't know:** none of this has been tried on a Stomp or XL, and I only have a Floor. The effects and their graphs are mostly the same on both, but the inputs, IDs, addresses and the whole main program differ, so it would be a port, not a switch. I haven't checked if the same DSP code is unused on the Stomp.

**Tested on my Floor:** all 38 blocks load, a gate opens on the chosen input only, Ducked Delay ducks to Guitar and USB, SC Listen and its cuts work, and presets come back as saved.

How it works: [SIDECHAIN.md](https://github.com/einkahumor/hx-unbound-floor/blob/sidechain-blocks/helix-floor/docs/SIDECHAIN.md). It's GPL-3.0, like HXtra, so take what's useful. If someone wants to port a part of it, I'm happy to answer questions and check the DSP side in the simulator.

**Next on the Floor:** Digital In (S/PDIF, AES) as a source, and Send, Return and FX Loop blocks over USB.

🤖 Drafted with [Claude Code](https://claude.com/claude-code)
