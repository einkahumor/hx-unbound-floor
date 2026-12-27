# Two faults in the DSP code of the Key builds, fixed 2026-12-25

Found offline while adding Kinky Comp and Rochester Comp. **Don't use a build with Key Listen that was made before this fix.**

## 1. The stock wahs were broken in every build with Key Listen

- **Which:** ten wahs, mono and stereo: Chrome, Chrome Custom, Colorful, Conductor, Fassel, Teardrop 310, Throaty, UK Wah 846,
  Vetta Wah, Weeper. Not Teardrop Bass Q. KL1 (2026-12-14) up to SKP1, and ASK1, HZK1, EFK1, AHK1. Not SC1 or KF1.
- **Why:** ListenWrite replaced primitive `0x20f` because no graph names it. But a model blob can swap a member's type (tree
  row, word 1), and these wahs swap `0x20f` in as their filter.
- **What it did,** from running the DSP code in the simulator: the wah's filter never wrote its output, and a wah switched on set
  Key Listen's flag, so the headphones would play the wah's input. Not heard on a unit.
- **Fix:** `0x20f` is stock again. ListenWrite is `0x838`, in `0x105`'s code (`0x8ea2d`). ListenRead / ListenOut keeps the id
  `0x105` and moves to `0x449`'s code (`0x8d793`), which only the Legacy filters **V Tron and Voice Box** run. So every build with
  Key Listen is without these two. In the EFK builds Autofilter Key already has their numbers (451, 452).
- `0x838`, `0x2392`, `0xe` and `0x205` are also in no graph and no blob, but the stock code beside them jumps into theirs.
  Only their ids are free, not their code.

- **Since 2026-12-27 both filters are back** (offline only, not yet run on a unit): ListenRead / ListenOut is in `0x8cd0d..0x8cd3a`, a square root and a
  fast sine of the C library that nothing in Entry 2 reaches. `scripts/dsp_dead_code.py` follows every jump, call, loop end, interrupt vector,
  constant and data word of the on-chip and DDR2 code, the C compiler's own call (`CJUMP`) too; the test `test_nothing_runs_the_code_listen_takes`
  runs it. The same 45 instructions are at the same address, unreached, in the LT's and the Rack's 3.80.0.

## 2. One instruction of 16 delays was zeroed in every build with stereo keys

- **Which:** Adriatic Delay, Bucket Brigade, Elephant Man, Vintage Digital (and V2), Swell Vintage Digital, Swell Adriatic and Criss
  Cross, mono and stereo. SKP1, ASK1, HZK1, EFK1, AHK1. Not NGK1.
- **Why:** the packer rounds an odd number of instructions up to an even one. KeyTap's right half has 21, so a zero fell on the
  first instruction of the next primitive, `0x46f` ("L1 = 0", a buffer length).
- **What it could do:** if that register was not 0 already, the delay would read the wrong samples. Not heard on a unit.
- **Fix:** the true count is written, as stock's own two odd blocks have it.

## So that it can't come back

- The sidechain stage stops if a graph **or a model blob** uses a type it takes (`check_unused_types`).
- It stops if anything in the DSP program changed except its own instructions and registry rows (`check_only_ours`).
- Tests run the wahs' filter from the stock file and from the new code and compare the output.

## New builds

MD5s of my builds; the other session's mixes have their own.

| Build | Old, don't use | Fixed |
|---|---|---|
| NGK1 | `85427284` | `52a2d2b5` |
| SKP1 | `2a595f7a` | `19081b43` |
| ASK1 | `20db29ba` | `11482e59` |
| HZK1 | `0b71d576` | `0852d4d3` |
| EFK1 | `ee7c79e2` | `fc1c5a87` |
| AHK1 | `7d32b5b4` | `339e9228` |

The other session's builds with this fix (its own mix, merged from 2e5daf9): NGK2 `e1f1789b`, SKP2 `8a1f0209`, ASK2 `62792291`,
HZK2 `9c53e86f`, EFK2 `d95fe0b1`.

## On the unit so far: SKP2 (2026-12-25, flashed 04:35 to 04:54 UTC)

The other session's results. **The wahs and the delays it tried work, measured by sound.**

- Passed: 26 unit checks, 2 skipped (tag, titles, the 14 Key names, Key Listen on one block at a time, Clear Listen).
- Passed: 16 of 16 sound checks (Headphones Monitor 1..7; Hard Gate mono and stereo, Deluxe Comp Stereo and Noise Gate Stereo
  on several keys).
- Wahs, pink noise on path 1, bypassed against on: 13 of 13. The ten mono wahs, Fassel and Weeper in stereo, and Teardrop Bass Q
  all filter, and the phones carry the same as the XLR outputs.
- Delays that run 0x46f, modulation off: 7 of 7, each within 0.4 ms of its knob, and the same on the phones. Adriatic 400.2 ms
  (knob 400), Bucket Brigade 238.3 (238), Elephant Man 375.1 (375), Vintage Digital V2 500.2 (500), Swell Adriatic 400.2 (400),
  Swell Vintage Digital 500.0 (500), Criss Cross 337.2 (Time B 337).
- **Not done:** wahs on path 2, the other stereo wahs, the stereo delays, a delay next to a block with a stereo key, and Key Listen
  by sound on the phones.
- Filter > Legacy starts with Q Filter and ends with Comet Trails; both load.
- The other session found the delay fault in the old files with its own script (`primitive_audit.py`, in its branch): one word at
  0x8d3d6 differs from the base build in SKP1 and EFK1, and no longer in the fixed files.
- Key Listen by sound: passed, by the other session's own notes.

## ASK2, HZK2, EFK2 (2026-12-25, the other session's results)

- **ASK2 passed:** 28 unit checks, 6 skipped; Autoswell Key 8 of 8 by sound.
- **HZK2 passed:** 28 unit checks, 6 skipped; Horizon Gate Key by sound. One side of USB 3-4 alone opens the mono one 6 dB less,
  as designed.
- **EFK2: the keys work, with two findings.** 30 unit checks passed, 4 skipped; the key moves all six filters; Mystery with Key = Self
  matched stock.
  1. Mutant and Autofilter Key with Key = Self differ from stock on noise with very low lows. Cause found and fixed: `KCO_TEST1.md`.
  2. **The Floor hung at about 08:20 UTC.** USB control stopped answering and all outputs went silent while a check loaded an empty
     path; minutes earlier the USB session had dropped once and come back. The cause is not known. `FINDINGS.md` has the
     same signs twice, 2026-11-09 and 2026-11-11: both while presets were changed over USB, on builds without any sidechain block,
     never explained, and not seen again in a 2-hour soak.
     - **Hang test after a power cycle, still on EFK2: no hang.** 50 loads and clears with the stock Mutant Filter and 50 with Mutant Filter
       Key (Key = Guitar), slowest load 9.9 and 10.0 s. The check that ran just before the hang was repeated twice, also fine.
     - It hung while an empty edit buffer was written, with no block added in that run and no sound playing.
     - So nothing points at the filter blocks, but the cause is still unknown.

## Check on the unit

1. Each of two wahs (Fassel, Weeper) on path 1 and on path 2: sounds like stock, and the headphones play the normal mix.
2. Vintage Digital and Bucket Brigade next to a block with a stereo key: no noise, right delay time.
3. Key Listen again, on the phones and on each Key Listen Output: its code has moved.
4. V Tron and Voice Box are gone from Filter > Legacy.
