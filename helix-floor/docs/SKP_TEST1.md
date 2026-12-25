# SKP1: stereo keys and the new Key list (`NAM_KEY_PAIRS=1`)

**The MD5s below are from before the wah fix; don't use those builds.** New ones: `LISTEN_FIX_2026-12-25.md`. The fixed build has
run on the unit as SKP2 (`8a1f0209`): the same checks passed, and by sound 13 wahs and 7 delays. Key Listen by sound is still open.

Status: **passed on the unit 2026-12-25** in the other session's build (MD5 `f5856d01`: this branch at 15b5c22 merged as
6f41a12, with Headphones Monitor, Key Listen Output and `NAM_TABLES_SDRAM=1`). My own build `2a595f7a` was not flashed. Tag code SKP. Replaces DCK1 in the queue (Deluxe Comp Key is in this build). Test NGK1 first.

## What changed

- **The Key list** of every Sidechain block, the owner's (2026-12-25), 14 items:

  | Index | Key | Index | Key |
  |---|---|---|---|
  | 0 | Self (default) | 8, 9 | Return 1-2, Return 3-4 |
  | 1, 2, 3 | Guitar, Aux, Mic | 10, 11 | USB 1-2, USB 3-4 |
  | 4..7 | Return 1..4 | 12, 13 | USB 5-6, USB 7-8 |

  Digital, Variax and the single USB channels are gone. **A preset saved with one of those must have its Key set again:**
  numbers 0..7 mean the same as before, 8 and up don't. From now on the list only grows at its end.
- **A pair is a stereo key** on the one Key knob: left feeds left, right feeds right. A single source feeds both sides.

  | Block | What its detector hears | DSP cost (before) |
  |---|---|---|
  | Hard Gate, Noise Gate (mono) | the pair's mix, -6 dB each | 250 (205), 285 (240) |
  | Hard Gate, Noise Gate (stereo) | the same mix: the stock blocks have one detector for both sides | 353 (308), 325 (280) |
  | Deluxe Comp (mono) | the pair's mix, -6 dB each | 320 (275) |
  | Deluxe Comp Stereo | the louder of left and right, **as the stock block** | 497 (397) |

  (9,000 = one path.) With one side silent, the mix is 6 dB lower than that side alone.
- **Deluxe Comp Stereo with Self** now behaves as the stock block; in DCK1 it heard L + R.
- **Key Listen** plays the key in mono: a pair as its mix.
- **How:** a second tap in the place of the unused primitive `0x209`, next to the first one in `0x100`'s; both are one
  code (`floor/key_tap.py`, 57 of 59 instructions) with an entry per side. The Key knob writes both. The blocks' new
  wiring is `Pairs` in `floor/stage_sidechain.py`: stock copies and mixes only.
- Preset ids, knobs and names are DCK1's (`DCK_TEST1.md`), with Vetta Comp / Vetta Juice's ids 435 / 436 for Deluxe Comp.

## Offline checks (2026-12-25, on branch `claude/pensive-wright-en0ye8`, NGK1's flags + `NAM_KEY_COMP=1 NAM_KEY_PAIRS=1`)

- Without the flag the builds are byte for byte the earlier ones: DCK1 `f3ae80bc`, NGK1 `85427284`, `6679df30`.
- SKP1 `2a595f7a`: every build check and guard test passes.
- Both taps give the stock readers' samples for every source, on both DSPs, and Self writes nothing (simulator).
- Each of the six blocks, followed through its finished graph (`test_pair_signal_paths`): what the detector and Key
  Listen hear for a pair, a single source and Self; with Self the audio path is the stock block's.
- The stock mix gives the exact half sum when it writes over its first input (simulator).

## Result (2026-12-25, flashed 03:09 to 03:28 UTC; reported by the session that runs the unit)

- Unit checks: 26 pass, 2 skipped. All 14 Key names on the screen, titles, stereo icon, Clear Listen, Key Listen on one block at
  a time (Hard Gate with Noise Gate and with Deluxe Comp, across paths).
- Audio checks: 15 of 15. Hard Gate opens on either half of all six pairs and on nothing else; Hard Gate Stereo and both Noise
  Gates the same on USB 3-4.
- Deluxe Comp (Threshold -40 dB, 6:1, a -20 dBFS tone): Guitar turns Aux down by 22 dB, mono and stereo. One half of USB 3-4
  alone: 10.3 dB mono, 15.3 dB stereo, the same for either half. That fits the mix at -6 dB each (mono) and the louder of the
  two (stereo).
- On Return 1-2 the right half ducks 3 dB more than the left. Not explained. The USB halves are equal, and in the simulator the
  taps read both Returns exactly as the stock readers do, so the rig's input levels are the likely cause. To settle it: swap the
  two cables.
- Not checked: Self against the stock blocks, Low Cut / High Cut, both halves playing at once, how Key Listen sounds with a
  pair, save / reload / power cycle, snapshots, Dynamics -> Legacy without the two Vetta models, path 2.

## Checks on the unit

1. Boots. Dynamics -> Sidechain lists six items. The Key knob shows the 14 names above, Self first.
2. **Self:** each block works as its stock twin at the same settings. Deluxe Comp Stereo too with a sound on one side only.
3. **Single source:** Guitar, Aux, Mic and a Return each trigger a block on path 1 and on path 2.
4. **Pair:** play a sound to USB 3 only, then to USB 4 only, with Key = USB 3-4. Both trigger every block; Deluxe Comp
   Stereo reduces both channels, equally much for either side. USB 1 / 2 / 5 must not trigger it. Return 1-2 the same way.
5. **Mono mix:** the same sound on USB 3 and 4 opens a gate at a 6 dB higher Threshold than on USB 3 alone.
6. Low Cut / High Cut work on both halves of a pair in Deluxe Comp Stereo.
7. Key Listen plays the key of a pair (both halves) and of a single source; only one block listens at a time.
8. Save, reload, power-cycle: the Key names stay. A snapshot changes Key without a noise burst.
9. DCK1's checks 1..8 (`DCK_TEST1.md`), but for its L + R note.

**Risk: medium.** A second DSP primitive in unused code, new graph shapes, taken-over preset ids. A wrong graph would
fail when the block is added, not at boot. **Recovery:** the last build that passed (footswitches 6 + 12 at power-on,
Line 6 Updater in Offline Mode).
