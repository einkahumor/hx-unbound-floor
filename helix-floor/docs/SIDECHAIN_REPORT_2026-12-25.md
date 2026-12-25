# Sidechain work, 2026-12-24 to 25: tests, fixes, what we learned

Branch `claude/pensive-wright-en0ye8`. State at 03:45 UTC on 2026-12-25.
"Offline" = checked on the computer with the stock firmware file. "On the Floor" = checked on the unit.

## Correction, 04:10 UTC: don't use these builds

After this report I found two faults of mine in the builds below (`LISTEN_FIX_2026-12-25.md`):

- **Ten stock wahs are broken in every build with Key Listen**, SKP1 and NGK1 included. The tests on the Floor didn't cover wahs.
- **16 delays have one damaged instruction in every build with stereo keys.** It may or may not be audible.

Both are fixed in the code. The fixed SKP1 is on the Floor since 04:54 UTC, as the other session's SKP2 (`8a1f0209`): 26 unit checks
and 16 of 16 sound checks passed. **By sound, 13 of 13 wahs filter and 7 of 7 delays have the right time.** Still open: wahs on path 2, the stereo
delays, a delay next to a stereo-keyed block, and Key Listen by sound on the phones.
The other builds were not flashed; the queue is halted for the night. The fix also takes the Legacy filters
V Tron and Voice Box out of every build with Key Listen.

**Also new since the report:** Rochester Comp and Kinky Comp have a key, mono and stereo, built offline (`RKK_TEST1.md`). They take
the numbers of the Legacy distortions Colordrive, Facial Fuzz, Buzz Saw and Classic Dist (confirmed).

After those: LA Studio Comp and Red Squeeze, mono and stereo, built offline (`LRS_TEST1.md`). They take the numbers of the Legacy
distortions Fuzz Pi, Heavy Dist, Jet Fuzz and Jumbo Fuzz (confirmed).

**Later the same day:** the fixed Autoswell and Horizon Gate builds passed on the Floor. The filter build's keys work, but "Off" on the
key's Low Cut was still a 19.9 Hz filter, in every key block since KF1; fixed offline (`KCO_TEST1.md`). The Floor also hung once
while that build was on it. A hang test (50 loads with the stock filter, 50 with the key one) went fine, so nothing points at the
filters, but the cause is unknown (`LISTEN_FIX_2026-12-25.md`).

**Your presets:** none of the 10 named ones uses a number that any of these blocks takes. Presets still called "New Preset" were not opened.

## In short

- Seven more effects have a sidechain key, each mono and stereo: 14 new blocks. Before this only Hard Gate had one.
- **On the Floor: Noise Gate, Deluxe Comp and the stereo keys passed.** The filters, Autoswell and Horizon Gate are offline only.
- The Key knob now takes stereo sources. Digital and Variax are out of the list.
- 12 Legacy effects gave up their numbers. 65 more could.
- **The other session is now flashing its own builds** (DSP1, FOC1, ALL1). ASK1, HZK1 and EFK1 are approved to follow.

## The blocks

9,000 DSP units = one path. The number is what a preset uses to name the block.

| Block | Where | Numbers (mono, stereo) | Taken from | DSP units with key (stock) | Status |
|---|---|---|---|---|---|
| Hard Gate | Dynamics > Sidechain | 382, 383 | free | 250 (115), 353 (218) | **passed**, with stereo keys |
| Noise Gate | same | 381, 605 | free | 285 (150), 325 (190) | **passed**, with stereo keys |
| Deluxe Comp | same | 435, 436 | Vetta Comp, Vetta Juice | 320 (175), 497 (297) | **passed**, with stereo keys |
| Mutant Filter | Filter > Sidechain | 449, 450 | Tron Down, Tron Up | 324 (179), 463 (263) | offline |
| Mystery Filter | same | 442, 443 | Q Filter, Seeker | 326 (181), 461 (261) | offline |
| Autofilter | same | 451, 452 | Voice Box, V Tron | 425 (280), 625 (425) | offline |
| Autoswell | Dynamics > Sidechain | 415, 416 | Blue Comp, Blue Comp Treb | 325 (180), 415 (215) | offline |
| Horizon Gate | same | 430, 433 | Red Comp, Tube Comp | 445 (300), 700 (500) | offline |

Each has the stock knobs plus Key, Low Cut, High Cut and Key Listen. In the other session's builds Hard Gate Stereo is 518.

**Key list:** Self, Guitar, Aux, Mic, Return 1, 2, 3, 4, Return 1-2, 3-4, USB 1-2, 3-4, 5-6, 7-8.

**What a stereo key does:** a single input feeds both sides; a pair goes left to left and right to right.

- Horizon Gate Stereo: a separate detector per side.
- Deluxe Comp Stereo and the stereo filters: the louder side works both, as stock.
- Autoswell Stereo: both sides added, as stock.
- Hard Gate, Noise Gate and all mono blocks: the mix of both sides.

## Builds

| Build | What it adds | MD5 of my build | On the Floor |
|---|---|---|---|
| NGK1 | Noise Gate | `85427284` | **passed**, as the other session's build `0da8e75d` |
| DCK1 | Deluxe Comp, old Key list | `f3ae80bc` | never flashed; SKP1 replaces it |
| SKP1 | Deluxe Comp, stereo keys, new Key list | `2a595f7a` | **passed**, as the other session's build `f5856d01` |
| ASK1 | SKP1 + Autoswell | `20db29ba` | not flashed |
| HZK1 | SKP1 + Horizon Gate | `0b71d576` | not flashed |
| EFK1 | SKP1 + the three filters | `ee7c79e2` | not flashed |
| AHK1 | all of it | `7d32b5b4` | not flashed; after EFK1 |

What to check on the unit: `NGK_TEST1.md`, `SKP_TEST1.md`, `EFK_TEST1.md`, `AHK_TEST1.md`.

## On the Floor

The other session flashes and tests; these are its results.

- **NGK1** (01:31 to 01:50 UTC). Unit checks: 25 passed, 2 skipped. Sound checks: 15 of 15, with Noise Gate mono and stereo and
  Hard Gate Stereo keyed from Guitar, Mic, Return 1, USB 1 and USB 5. Also fine: titles, stereo icon, Clear Listen, and Key
  Listen on one block at a time.
  Not checked: Low Cut, High Cut and Key Listen by ear; saving and reloading; snapshots.
- **KLO2** (02:02 to 02:21 UTC, `053d3703`): the other session's own build, which adds Key Listen Output. It starts and answers
  over USB, and it passed: the key plays on exactly the outputs that each of the four settings names.
- **SKP1** (03:09 to 03:28 UTC). Unit checks: 26 passed, 2 skipped. Sound checks: 15 of 15.
  - All 14 Key names are on the screen. Hard Gate opens on either half of all six pairs, and on nothing else.
  - Deluxe Comp: Guitar turns Aux down by 22 dB. One half of USB 3-4 alone gives 10.3 dB mono and 15.3 dB stereo, the same for
    either half, as designed.
  - **Not explained:** on Return 1-2 the right half turns the sound down 3 dB more than the left. USB halves are equal, and in the
    simulator both Returns are read exactly as by Line 6's own code, so the test setup's levels are the likely cause. Swapping
    the two cables would settle it.
  - Not checked: Key = Self against the stock blocks, Low Cut and High Cut, both halves at once, how Key Listen sounds with a pair,
    saving and reloading, snapshots, the Legacy list, path 2.
  - No named preset on the unit uses Vetta Comp or Vetta Juice. Presets still called "New Preset" were not opened, so look there
    if you ever used either.

## Offline tests

- **Whole test suite with all blocks: 331 passed, none failed, 8 skipped.** The skipped ones need Stomp files or tools that
  aren't on this computer.
- **Older builds don't change.** Without the new flags, NGK1, SKP1 and EFK1 still come out byte for byte the same.
- **The key code** ran in a DSP simulator for every source on both DSPs and gave the same samples as Line 6's own input code.
  Six deliberately broken versions were all caught.
- **Signal paths:** each block's finished wiring was followed from input to output. Only the key reaches the detector, the sound
  is the block's own, and with Key = Self it equals the stock block (except the key's cut filters, which start Off).
- **Knobs:** every stock knob still reaches the same parts as in the stock block.
- **Key Listen safety:** the guards against saving, loading, copying or assigning it On know all 16 blocks, Hard Gate included.
- **Reused numbers:** no code in the main program tests for any of the 12.

## Faults found and fixed

| Fault | Fix |
|---|---|
| NGK1 didn't build: two Key Listen Output texts had no room left in the model database | The sidechain step now leaves room for them |
| Deluxe Comp Stereo's Key Listen mix read its two sides in an order stock never uses | Order corrected, and every build now checks for it |
| No numbers left after Noise Gate | Blocks take the numbers of Legacy effects, whose menu items go |
| The table memory was full: 8 bytes left, the filters need 552 | They need the option that moves the tables to the big memory (`NAM_TABLES_SDRAM`). It ran in the NGK1 and SKP1 that passed |
| Mystery Filter has no gain meter, and the build stopped on that | Blocks may now have none, one or two |
| The web builder's file list lacked the new key code | Added |

All were found before anything was flashed. A footswitch fault the other session looked into was **not** the firmware: its test
script sent 8 assignments within 30 ms and the last two got lost. An older build does the same.

## What we learned

**Numbers**
- A preset names each block by a number up to 832. Only 381 and 605 were still free, and Noise Gate took those.
- 65 more Legacy numbers are safe to take: 23 modulation, 16 delay, 15 distortion, 5 synth, 3 filter, 2 pitch, 1 dynamics.
  Without the delays, 49.
- Taking one means that a preset with the old effect opens with the new block in its place. Scan the presets first.

**Room**
- Numbers are no longer the tight spot. The DSP program file is: about 3.6 KB left. None of the seven later effects needed any.
- The wiring data passes 2 MB in EFK1. I first called that untried on a Floor, which was wrong: the NAM Full image that passed on
  2026-12-09 must have had more, going by its code. So this is no longer a special risk.

**Stock blocks**
- Most detectors can take a key with wiring alone, no new DSP code. That includes Horizon Gate, which I first said needed code.
- A stock part that takes two signals expects them in neighbouring buffers, in ascending order.
- One stock knob can drive several parts at once. That is how a single Key knob sets both sides.

**Hidden blocks**
- Transient Shaper (586, 587) is in the firmware and was never released. It costs 2,150 mono and 3,950 stereo: 24% and 44% of a
  path. Horizon Gate costs 300 and 500.
- The hidden 12-String, Poly Sustain and Glitch Delay look like early versions of released blocks. I first called them unreleased.

## Good to know before using these builds

- From SKP1 on, Key values after Return 4 mean something else than before. In older presets that use one, set Key again.
- Hard Gate, Noise Gate and the mono blocks mix a pair at half level each, so a key on one side only counts 6 dB lower.
- The filters are in a new folder, **Filter > Sidechain**. That place was my choice.

## Decided (2026-12-25)

- Autoswell and Horizon Gate keep the numbers of Blue Comp, Blue Comp Treb, Red Comp and Tube Comp. Dynamics > Legacy is left with
  Boost Comp only.
- Kinky Comp and Rochester Comp keep the numbers of Buzz Saw, Classic Dist, Colordrive and Facial Fuzz.
- LA Studio Comp and Red Squeeze keep the numbers of Fuzz Pi, Heavy Dist, Jet Fuzz and Jumbo Fuzz.
- KCO1 (the filters with the Low Cut fix) may be flashed after the hang test. If the hang is the filters', that is fixed first.
- KCA1 (every block) may be flashed once KCO1 has passed.
- The other session may flash the fixed builds: SKP1 first, then ASK1, HZK1 and EFK1. It first merges them into its own branch, where the table layout differs, and
  scans all presets for the numbers they take.

## What's next

1. The hang test on the filter build is done: no hang (`LISTEN_FIX_2026-12-25.md`). Next KCO1 (`KCO_TEST1.md`), and KCA1 with every block.
   Both have your OK: KCO1 after the hang test, KCA1 once KCO1 has passed. Still open by sound: wahs on path 2, stereo delays, a delay next to a stereo-keyed block.
2. By ear: Low Cut, High Cut, Key Listen. Also saving and reloading, and Key = Self next to the stock block.
3. More blocks, if you want them (Rochester Comp, Kinky Comp, LA Studio Comp and Red Squeeze are built now):
   - hard: 3-Band Comp and Dynamix Flanger;
   - not practical: Feedbacker.
4. Later, as you said: the hidden blocks, Transient Shaper with a key first.
