# Build tag on the unit (`build_floor2.py --tag TAG`)

The unit shows which build is installed. Every test build and recovery build gets a tag from now on (owner's
request, 2026-12-11).

- **Code:** `helix-floor/floor/stage_build_tag.py`, ported from helix-floor-nam-lite. There it has been on every
  build since GK5 (passed on the unit 2026-11-22) up to GK33. This port drops nam-lite's GK18 probe case.
- **Tests:** `tests/test_floor_build_tag.py`.
- **On the unit (this repo):** build PHM2 (`dcd4dc2f`, 2026-12-11) carried `--tag PHM2` and passed on the owner's
  Floor: the tag showed in both places below and the rest worked as the untagged build. PHM2 was a Headphones
  Monitor build (branch `floor-phones-monitor`); the tag stage is the same file as here.

## What the unit shows

| Where | Stock | With `--tag PHM2` |
|---|---|---|
| Boot screen | grey "Firmware", white version | grey "PHM2", white "Firmware 3.80.0" (as seen with GK5) |
| Global Settings | "Firmware Version 3.80.0-7d01f5e" | "PHM2 Firmware 3.80.0-7d01f5e" |

## What it changes

Text only, in Entry 0. Entry 1 and Entries 2..15 stay as they are.

- **The boot screen label:** `Firmware` at `0x28114f60` (12 bytes, one reference at `0x281155ec`) becomes the
  tag.
- **The Global Settings format:** `Firmware Version %01d.%02d.%01d%c` at `0x280c422c` (37 bytes, one reference
  at `0x280c443c`) becomes `TAG Firmware %01d.%02d.%01d%c`. The printf conversions are the same, in the same
  order.
- **Not changed:** the version numbers and the build hash `7d01f5e` at `0x280c4250` (4 references, possibly what
  USB reports).

The stage checks before writing:
- the stock bytes are there;
- each string has exactly one reference, and no word points inside either string;
- afterwards, no byte outside the two strings has changed.

Applying it to an already tagged image is refused.

**Tag rules:** 1..9 characters, from letters, digits, space and `. _ + -`.

## In the build

- **Order:** `--tag` runs right after `stage_main`, so `l6ia_verify` and the guard tests run on the tagged image.
- **Early check:** the tag is validated before the long stages start.
- **File name:** without `-o`, the tag is added to the file name (`..._PHM2.hxf`). With `-o`, put the tag in the
  name yourself.

Offline check (2026-12-11): `--tag PM2` on an unpacked build (`c6105927`):
- only Entry 0 differs, in 43 bytes (the two strings and its header checksum);
- `l6ia_verify` ALL OK;
- a 10-character tag is refused.

## Naming

A tag says what the build is for: **a short code for the feature being built or tested, plus a running number
for that feature**. For example, nam-lite used `GK<n>` for its Gate Key builds, and other prefixes for the
features before that. Start a new code when the work moves to a new feature, and record each tag in its
`*_TEST*.md`.

| Code | Feature |
|---|---|
| `PHM` | Headphones Monitor + Return 3/4 (`NAM_PHONES_MENU`, branch `floor-phones-monitor`) |
| `RGN` | real-gear names, the builder page's N (RGN_TEST1.md, branch `floor-phones-monitor`) |
| `SPMNH` | the builder page mix S P M N H: every option except New Screens (SPMNH_TEST1.md, branch `floor-phones-monitor`) |
| `FG` | Focus View parameter grid (`NAM_FOCUS_GRID`, FOCUS_GRID_TEST1..5.md, branch `focus-grid`; parked 2026-12-13) |
| `DM` | DSP meter without Focus View and the gear pictures (DM_TEST1.md, branch `floor-phones-monitor`) |
| `SC` | Sidechain/Key blocks (`NAM_SIDECHAIN`, SIDECHAIN.md, SC_TEST1.md, branch `floor-sidechain`) |
| `KF` | Sidechain key filters: Key Low / High Cut (`NAM_KEY_FILTERS`, SIDECHAIN.md, KF_TEST1.md, branch `floor-sidechain`) |
| `KL` | Sidechain Key Listen: hear the key on the headphones, with all guards (`NAM_KEY_LISTEN`, SIDECHAIN.md, KL_TEST1.md, branch `floor-sidechain`) |
| `KLO` | Sidechain Key Listen Output: Key Listen also on 1/4", XLR or Digital (Global Setting ID 120) (`NAM_KEY_LISTEN_OUT`, SIDECHAIN.md, KLO_TEST1.md, branch `floor-sidechain`) |
| `HPD` | Headphones Monitor + Digital In: values 8..11 (`NAM_PHONES_DIGITAL`, PHONES_DIGITAL_PLAN.md, HPD_TEST1.md, branch `floor-phones-monitor`) |
| `SCL` | Sidechain labels: Hard Gate Key's Low Cut / High Cut and Key Digital L / R (SIDECHAIN.md, SCL_TEST1.md, branch `floor-sidechain`) |
| `HGS` | Hard Gate Key Stereo (`NAM_KEY_STEREO`, HGK_STEREO_PLAN.md, HGS_TEST1.md, branch `floor-sidechain`) |
| `CE` | Control emulation: the mirror's input command 0x51 also moves the expression pedals (`NAM_INPUT_EXT`, CONTROL_EMU_PLAN.md, CE_TEST1.md, branch `floor-control-emu`) |
| `BT` | Build tags rebased on upstream main for the PR (`--tag`, BT_TEST1.md on `build-log`, branch `floor-build-tag`) |
| `USF` | USB stall fix in the audio core (`usb_stall_fix.py`, USF_TEST1.md, branch `floor-usb-stall-fix`); USF1 is stock + this fix only |
| `UCF` | USB click fix in the audio core (`usb_click_fix.py`, UCF_TEST1.md, branch `floor-usb-click-fix`); UCF1 has the stall fix too |
| `UCF` | USB click fix and USB stall fix (`models/usb_fix.py`, USB_FIX_MODELS.md, branch `claude/wonderful-mayer-ywg9w7`) |
| `USF` | USB stall fix only (`models/usb_fix.py --no-click`, USB_FIX_MODELS.md, branch `claude/wonderful-mayer-ywg9w7`) |
| `BT` | the build tag alone on a stock file (`models/usb_fix.py --no-stall --no-click`, USB_FIX_MODELS.md, branch `claude/wonderful-mayer-ywg9w7`) |

| Tag | Build | Status |
|---|---|---|
| PHM2 | a Headphones Monitor build + `--tag PHM2`: the first tagged build from this repo | passed 2026-12-11 |
| RGN1 | PHM2 + real-gear names (mix PMNH), `d8c9a38f`; step 1 of 2 | flashed 2026-12-12, passed 2026-12-12 |
| SPMNH1 | RGN1 + boot screen (mix SPMNH + DSP_OPT), `68f5e6fb`; step 2 of 2 | flashed 2026-12-12, passed 2026-12-13; flashed again 2026-12-13 after FG5, boot checks passed |
| FG1 | SPMNH1 + Focus View parameter grid, `1613bc03` | partly passed 2026-12-13 (Dual Cab / Amp+Cab half only, no live update) |
| FG2 | FG1 + live values, both models of Dual Cab / Amp+Cab, `0e983688` | partly passed 2026-12-13 (knob lag grows with rows) |
| FG3 | FG2 + one cell read per knob turn, `e6620804` | partly passed 2026-12-13 (lag unchanged) |
| FG4 | FG2's full reads + a timing line, `18eb9aeb` | partly passed 2026-12-13 (timings 0: cycle counter off) |
| FG5 | FG4 + one cell drawn per knob step, cycle counter on, `61bce750` | failed 2026-12-13 (lag same; reading ~30x drawing); grid parked |
| DM1 | SPMNH1 without Focus View and the gear pictures, `15f1b398` | flashed 2026-12-13, passed 2026-12-13 |
| SC1 | DM1 + Dynamics → Sidechain/Key → Hard Gate Key, `90e58f27` | flashed 2026-12-14, PASSED 2026-12-14 |
| KF1 | SC1 + Key Low Cut / Key High Cut on Hard Gate Key, `74980515` | flashed 2026-12-14, PASSED 2026-12-14 |
| KL1 | KF1 + Key Listen (all guards, headphones) on Hard Gate Key, `26d36afc` | flashed 2026-12-14, PASSED 2026-12-14 |
| KLO1 | KL1 + Key Listen Output (Phones / + 1/4" / + XLR / + Digital), `06a8e37f` | flashed 2026-12-14, PASSED 2026-12-15 |
| HPD1 | KLO1 + Headphones Monitor 8..11 (Digital In), `8cebfc5e` | flashed 2026-12-15, PASSED 2026-12-15 except Digital In: not checked (owner, 2026-12-24; HPD_TEST1.md) |
| SCL1 | HPD1 + Hard Gate Key labels (Low Cut / High Cut, Key Digital L / R), `5919e327` | flashed 2026-12-15, PASSED 2026-12-15; flashed again 2026-12-16 (Clear Listen backtrack): Clear Listen works, both paths |
| HGS1 | SCL1 + Hard Gate Key Stereo (preset id 383), `34a2beca` | flashed 2026-12-15, partly passed 2026-12-16 (Clear Listen doesn't work, works on SCL1; picker label too long); flashed again 2026-12-16 (control): Clear Listen works (the first failure came with the unit's state) |
| HGS1D | HGS1 + Clear Listen diagnostic (`NAM_CL_DIAG`, message shows the set result), `77445b4b`; not for release | flashed 2026-12-16, PASSED 2026-12-16 (Clear Listen works: `CL f1 s0 g0 v0` in every case) |
| HGT1 | HGS1 + Hard Gate Key names (`NAM_KEY_TITLE`: folder Sidechain, picker Hard Gate / Hard Gate Stereo, title Hard Gate Key, stereo icon), `ecabe763` | built 2026-12-16 (rebuilt with the folder named Sidechain; first build `e2825cdf` never flashed), flashed 2026-12-16, PASSED 2026-12-16 |
| CE1 | HGT1 + pedal through 0x51 (`NAM_INPUT_EXT`: class 6 -> stock 0x2808c140), `a53d3756` | built 2026-12-17, flashed 2026-12-17 from the Pi; **PASSED 2026-12-17** (all 7 checks, Clear Listen too). **Has the wah fault: use CE2** |
| BT1 | upstream main d2aa6b1's builder mix SPMN + build tags (`floor-build-tag` d1ff67c), `3b468e6d` | built 2026-12-22, flashed 2026-12-22 from the Pi; scripted checks PASSED 2026-12-22 (R + E: 19 PASS, 7 SKIP = what BT1 lacks); power cycle (Shelly) + second boot PASSED 2026-12-23, boot screen "BT1 Version 3.80.0" on camera; audio 2026-12-23: 26/27 PASS (in-return4: the check's Aux limit, see BT_TEST1.md); flashed again 2026-12-23 20:05, suite R PASSED: USB stalls with both cards open, 4 in about 162 opens (0 in 160 with the Floor's card alone) |
| BT2 | upstream main d2aa6b1's builder mix "" (base, no options) + build tags (`floor-build-tag` d1ff67c), `c4e51b4e` | built 2026-12-23, flashed 2026-12-23 from the Pi; suite R PASSED; USB loop x 10, the Floor's card alone: 0 stalls in 160 opens, 78/80 (2 clicks, most likely BT3's one-channel slip, see BT_TEST2.md and BT_TEST3.md); with both cards not run |
| BT3 | BT1 without the metronome (`METRONOME=0`, mix SPMN, `floor-build-tag` d1ff67c), `ee60eb8b` | built 2026-12-23, flashed 2026-12-23 21:14 from the Pi; suite R PASSED; USB loop x 10 with both cards: 1 stall in about 162 opens, 77/80 (2 clicks): the metronome is not the stall's cause, or not the only one (BT_TEST3.md) |
| USF1 | stock 3.80.0 + the USB stall fix, nothing else from HX Unbound but the tag, `f58f1782` | built 2026-12-24, flashed 2026-12-24 from the Pi; the stall is gone: PASSED (scripted): 0 in 18,000 busy control reads, stock 118 in 9000; clicks as on stock, as expected (16 of 20 runs, stock 19 of 20) (USF_TEST1.md) |
| UCF1 | USF1 + the USB click fix (stock 3.80.0, both fixes and the tag), `1958c967` | built 2026-12-24, flashed 2026-12-24 from the Pi; scripted steps PASSED 2026-12-24: 0 clicks in 30 one-minute runs and in one hour with a busy editor, 0 stalls in 9000 busy reads, USB loop 80/80; by hand and HX Edit open (UCF_TEST1.md) |
| UCF1 (Helix LT) | stock + click fix + stall fix, `50503869` | built 2026-12-24, not flashed |
| UCF1 (Helix Rack) | stock + click fix + stall fix, `00b5aca5` | built 2026-12-24, not flashed |
| UCF1 (HX Stomp) | stock + click fix + stall fix, `fe897eeb` | built 2026-12-24, not flashed |
| UCF1 (HX Stomp XL) | stock + click fix + stall fix, `e3774c3f` | built 2026-12-24, not flashed |
| USF1 (HX Effects) | stock + stall fix (no USB audio, so no click), `cf8f632a` | built 2026-12-24, not flashed |
| BT4 (Helix LT) | stock + tag, `b0ac2112` | built 2026-12-24, not flashed |
| BT4 (Helix Rack) | stock + tag, `165ed9a3` | built 2026-12-24, not flashed |
| BT4 (HX Stomp) | stock + tag, `04ab8814` | built 2026-12-24, not flashed |
| BT4 (HX Stomp XL) | stock + tag, `18795718` | built 2026-12-24, not flashed |
| BT4 (HX Effects) | stock + tag, `19c91615` | built 2026-12-24, not flashed |
| BASE1 (no tag) | `hx-unbound-for-all` with no new option = upstream main 0a172e5's mix SPMN, byte for byte, `cf799a52` | built 2026-12-24, flashed 2026-12-24 21:48-22:07 from the Pi (5773 steps, 17.7 min); suites R+E PASSED 2026-12-24 (17 PASS, 8 SKIP: no Hard Gate Key, no EXP command; the tag check then only knew tagged builds, fixed and re-run) |
| USB1 (no tag) | BASE1 + USB fixes (mix SPMNU), `126cfb46` | built 2026-12-24, flashed 2026-12-24 22:13-22:32 from the Pi (17.7 min); PASSED 2026-12-24: basics 11/11, 0 stalls in 9000 reads, 0 slips in 2 one-minute runs with an editor session open |
| TAG1 | USB1 + the build tag (mix SPMNU, `--tag`), `f76d6130` | built 2026-12-24; flashed 2026-12-24 22:38-22:57 from the Pi (recovery USB1); PASSED: suites R+E short run, 11 of 11 (tag TAG1 read, mirror, settings, bypass, knob, picker, DSP meter) |
| HGK1 | TAG1 + Hard Gate with a key, mono and stereo (SPMNUK; stereo id 518, no Digital keys), `4ae2abbb` | built 2026-12-24; rebuilt with the hard gate's DSP code in place of dead stock code (Entry 2 keeps its size) before any flash; flashed 2026-12-24 22:59-23:19 from the Pi (recovery TAG1); suites R+E: hard gate checks PASS (picker, load, Clear Listen, exclusive, path 2, 18 Key names), E/switches failed in about 1 run in 3: the CHECK's fault, not the build's. TAG1 (re-flashed 2026-12-25 00:01-00:23 as a control) does the same: 8 footswitch assignments sent over USB within 30 ms, the last two are gone 0.5 s later (6 of 6 set-ups; 0 of 6 with 0.3 s between them; whether stock does it too is not known). With the gap in control_check.py: 8 of 8 runs pass on TAG1. PASSED (the switches not re-run on HGK1 itself; HPM1 has the same code) |
| HPM1 | HGK1 + Headphones Monitor 4..7 (SPMNUKH), `26f78534` | built 2026-12-24 ; flashed 2026-12-25 00:56-01:15 from the Pi (recovery TAG1); PASSED, with the 5-build check: suites R+E 24 PASS / 2 SKIP (checks/hpm1), audio 26/26 (checks/hpm1-audio: Headphones Monitor 1..7, inputs, outputs, Hard Gate Key on Guitar, Mic, Return 1..4, USB 1..8), USB control reads 0 stalls in 9000, slip 0 in 1 min with the editor busy. Not checked: the names of 4..7 on the settings page |
| NGK1 | HPM1 + Noise Gate with a key, mono 381 and stereo 605 (SPMNUKGH; the sidechain session's aa201c0 merged on branch hx-unbound-for-all-ngk, 05fefa6), `0da8e75d` | built 2026-12-25; first try refused by the flasher (its build log was not on the Pi: nothing written); flashed 2026-12-25 01:31-01:50 UTC from the Pi (recovery HPM1); PASSED: suites R+E 25 PASS / 2 SKIP (checks/ngk1; Key Listen exclusive between hard and noise gate, Clear Listen, titles, stereo icon), audio 15/15 (noise gate mono and stereo, stereo hard gate, each on Guitar, Mic, Return 1, USB 1, USB 5). Not checked: Low / High Cut and Key Listen by ear, save / reload, snapshots |
| SKP1 | NGK1 + Deluxe Comp with a key (435 / 436, taken from Vetta Comp / Vetta Juice) + stereo keys and the 14-item Key list (SPMNUKGXYH, letters X and Y; the sidechain session's 15b5c22 merged on hx-unbound-for-all-ngk, 6f41a12), `f5856d01` | built 2026-12-25; flashed 2026-12-25 03:09-03:28 UTC from the Pi (recovery NGK1); PASSED: suites R+E 26 PASS / 2 SKIP (checks/skp1; 14 Key names, titles, stereo icon, Key Listen exclusive, Clear Listen); audio: hard gate opens on either half of all six pairs; Deluxe Comp Key on Guitar, Return 1-2, USB 3-4 (Threshold -40 dB, 6:1) turns Aux down by 22 dB on Guitar, by 10 (mono) / 15 dB (stereo) on one half of USB 3-4, the same for either half; on Return 1-2 the right half 3 dB more than the left (the rig's input levels? not looked into); stereo hard gate and both noise gates open on either half of USB 3-4 (12 + 3 cases, all PASS). Not checked: Self against stock, Low / High Cut, save / reload, snapshots, Dynamics > Legacy without the two Vetta models |
| ASK1 | SKP1 + Autoswell with a key (415 / 416, from Blue Comp / Blue Comp Treb; SPMNUKGXYAH), `c273d5df` | built 2026-12-25 on hx-unbound-for-all-ngk (the sidechain session's 98c10e4 merged); not flashed: has the wah fault, needs a rebuild |
| HZK1 | SKP1 + Horizon Gate with a key (430 / 433, from Red Comp / Tube Comp; SPMNUKGXYBH), `a0f84ba3` | built 2026-12-25 on hx-unbound-for-all-ngk (the sidechain session's 98c10e4 merged); not flashed: has the wah fault, needs a rebuild |
| EFK1 | SKP1 + Mutant, Mystery and Autofilter with a key (six ids of stock Legacy filters; SPMNUKGXYEH), `05691141` | built 2026-12-25 on hx-unbound-for-all-ngk (the sidechain session's 98c10e4 merged); not flashed: has the wah fault, needs a rebuild |
| KLO2 | HPM1 + Key Listen Output on the settings framework (SPMNUKOH), `053d3703` | built 2026-12-24; flashed 2026-12-25 02:02-02:21 UTC from the Pi (recovery NGK1): 5778 steps, back and answering over USB. PASSED for its own feature 2026-12-25 03:07 UTC (listen_out_check.py, checks/klo2-out): with Key Listen on, the key plays on the phones and on exactly the output each of the four values names, the mix on the others; Clear Listen puts the mix back; the page shows the tag and the four names. The basics (suites R+E) were NOT run on this build (a wrong check name in the command) |
| DSP1 | KLO2 with the DSP meter alone, no Focus View (SPDNUKOH), `0e9ac212` | built 2026-12-24; flashed 2026-12-25 03:43-04:02 UTC from the Pi (recovery SKP1): back and answering over USB, NOT CHECKED yet. **Has the wah fault** (below) |
| HGK2, KLO3, DSP2, FOC2, ALL2 | HGK1, KLO2, DSP1, FOC1, ALL1 with the wah fix (hx-unbound-for-all 212ae9a; Key Listen's code moved, without the Legacy filters V Tron and Voice Box), `890edf71`, `c4a04c22`, `ba62d301`, `bafb43b2`, `62ab81d8` | built 2026-12-25, not flashed |
| NGK2 | NGK1 with the wah fix (hx-unbound-for-all-ngk e8cdc83), `e1f1789b` | built 2026-12-25, not flashed |
| SKP2 | SKP1 with the wah fix and the delay fix (KeyTap no longer zeroes an instruction of 16 delays; e8cdc83), `8a1f0209` | flashed 2026-12-25 04:35-04:54 UTC from the Pi (recovery TAG1); PASSED: suites R+E 26 PASS / 2 SKIP (checks/skp2), Filter > Legacy without V Tron and Voice Box, its first and last item load (checks/skp2-legacy); audio 16/16 (Headphones Monitor 1..7, whose DSP read has moved; hard gate on Guitar, Return 1-2, USB 3-4, USB 7-8, its stereo version on Guitar and USB 3-4, Deluxe Comp Key Stereo on both, Noise Gate Key Stereo on USB 3-4). block_sound_check.py: the ten wahs, two of them in stereo too, and Teardrop Bass Q 13/13 (filtered sound, the phones the same as the XLR); seven mono delays that run 0x46f 7/7 (echo at the Time knob's time to 0.3 ms, modulation off). Key Listen by sound: the key on the phones only, the mix on the other outputs, back after Clear (listen_out_check.py --no-output, checks/skp2-listen2). NOT checked: the stereo delays, a delay next to a keyed block |
| ASK2 | SKP2 + Autoswell with a key, mono and stereo (415 / 416, from Blue Comp / Blue Comp Treb; e8cdc83), `62792291` | built 2026-12-25; flashed 2026-12-25 06:00-06:19 UTC from the Pi (recovery SKP2); PASSED: suites R+E without a FAIL (checks/ask2; Autoswell Key's knobs, Key Listen exclusive with the hard gate, Clear Listen), key_block_check.py swl 8/8 (mono and stereo: silent without the key, in on Guitar and on either side of USB 3-4; with Key Self the same level as stock's Autoswell on steady noise). NOT checked: the swell's course in time |
| HZK2 | SKP2 + Horizon Gate with a key, mono and stereo (430 / 433, from Red Comp / Tube Comp; without Autoswell Key; e8cdc83), `9c53e86f` | built 2026-12-25; flashed 2026-12-25 06:30-06:49 UTC from the Pi (recovery ASK2); PASSED: suites R+E 28 PASS / 6 SKIP (checks/hzk2), key_block_check.py hzn: Guitar opens both models, each side of USB 3-4 opens its own side of the stereo one, Key Self within 2 dB of stock's Horizon Gate. One side of USB 3-4 opens the mono one only part of the way (+11 / +9 dB; the check first asked for 15 and said FAIL): it hears the mean of both sides, so one alone counts 6 dB less, and this gate opens gradually (--sides: equal to the stereo one with the key 6 dB down, within 0.3 dB) |
| EFK2 | SKP2 + Mutant, Mystery and Autofilter with a key (six ids of stock Legacy filters; without Autoswell and Horizon Gate Key; e8cdc83), `d95fe0b1` | built 2026-12-25; flash started 2026-12-25 07:02 UTC from the Pi (recovery HZK2), done 07:19. Starts, R+E 30 PASS / 4 SKIP, the key moves all six filters. **Two problems.** (1) Key Self is not quite stock: the key's Low Cut runs as a 19.9 Hz filter when it is Off, stock's cut block switches its filters out there. On noise with deep lows Mutant's bands differ by up to 8.6 dB, Autofilter's by 2.2; without the lows below 100 Hz both are stock to 0.1 dB (key_block_check.py --noise). The key filters are the same in every key block since KF1. (2) **The Floor hung about 08:20 UTC**: USB control lost once at about 08:16-08:18 (it answered again after), then for good while a check loaded an empty path; all outputs at the noise floor, USB still listed. Power cycled 08:42 UTC with the Shelly (the owner's word). It didn't come back: the check before it repeated twice, then 50 loads and clears with stock's Mutant Filter and 50 with Mutant Filter Key (key_block_check.py --loads), the slowest 9.9 and 10.0 s. **Cause still unknown**; the same signs on 2026-11-09 and 2026-11-11 (FINDINGS.md), on other builds. **5-build check: PASSED** 09:20-09:27 UTC: audio 26/26 (inputs, outputs, phones 1..7), 0 stalls in 9000 reads, 0 slips in 1 min with the editor busy. |
| KCO1 | EFK2 + the key's Low Cut and High Cut out of the graph at Off (NAM_KEY_CUT_OFF, mix letter Z; 35d9301), `eaa5b452` | built 2026-12-25; flashed 2026-12-25 10:15-10:34 UTC from the Pi (5784 steps, 17.9 min; recovery HZK2), PASSED (scripted): R+E no FAIL; Mutant and Autofilter Key with Key Self or Guitar equal stock (0.0 dB) on noise from 5 Hz and from 100 Hz (EFK2: up to 1.6 dB apart); twins on Aux noise 8/8; Hard Gate Key Low Cut and High Cut Off / 1 kHz / Off 6/6, mono and stereo. Not run: Hard Gate noise against stock, a cut saved over a power cycle. Found: the unit holds a user default for the stock Hard Gate (122) with 9 values, from an old nam-lite GK build; the Floor refuses to add that block over USB (error -3). Not the build's fault; presets with it load |
| KCA1 | KCO1 + Autoswell, Horizon Gate, Rochester, Kinky, LA Studio Comp and Red Squeeze with a key (35d9301), `a6fa1c3e` | built 2026-12-25; flashed 2026-12-25 11:16-11:35 UTC from the Pi (5795 steps, 17.9 min; recovery KCO1), PASSED (scripted): R+E no FAIL; Rochester, Kinky, LA Studio, Red Squeeze Key 30/32, the two misses (LA Studio mono, one side of USB 3-4 alone) explained by the mono block hearing one side 6 dB less (--sides 4/4); Key Self = stock on all; Rochester makes no clicks stock does not (4/4); the Legacy folders' remaining blocks play (432 428 625 626 417 445 438). Not run: Autoswell / Horizon by sound (passed on ASK2 / HZK2), power cycle with saved values |
| TBA1 | KCA1 + 3-Band Comp with a key (426 / 427, from L6 Distortion / L6 Drive) + the fix of Line 6's fault in the stock stereo 3-Band Comp (d82bdc2; mix letters 3 and 4), `12b8b4d3` | built 2026-12-25; flashed 2026-12-25 12:15-12:34 UTC from the Pi (5798 steps, 18.0 min; recovery KCA1; no preset uses 426 / 427), PASSED (scripted): R+E no FAIL; 3-Band Key 8/8 (Key works, others do not, Key Self = stock); each band of the key works only its own band, Detector off / on right, 18/18 (first runs failed on the check itself: the low window reached into the mids at Lo X 100, Detector sent as a number); stock stereo 3-Band low band left = right, 0.0 dB (the fault itself was not measured on a build without the fix). Not run: saved values over a power cycle |
| ODT1 | TBA1 + Ampeg Opto Comp, Transient Shaper and Ducked Delay with a key (428 / 429, 586 / 587, 431 / 434; hx-unbound-for-all-ngk 3007500, mix letters 6, 7, 8) + the name Ampeg Opto Comp, `92932b31` | built 2026-12-25 (Entries 0, 4, 5 differ from TBA1; TBA1's own mix rebuilt from the same code = 12b8b4d3); no preset uses those ids; flashed 2026-12-25 16:36-16:55 UTC from the Pi (5804 steps, 18.1 min; recovery TBA1), PARTLY PASSED: R+E no FAIL in the build; Opto Comp and Ducked Delay Key work by sound, mono and stereo, Key Self = stock, tempo right to 0.1 ms; Transient Shaper Key works in mono, in stereo only on the left: Line 6's own hidden block has Attack and Sustain linked to the left gains only (ODT_TEST1.md); Key values OK after save, reload and a power cycle; preset 32D empty again |
| CE2 | CE1 with the wah fix (ce1-build 0c1c097; without V Tron and Voice Box), `5c847458` | built 2026-12-25, not flashed (CE_TEST2.md on ce1-build) |
| ALL3 | ALL2 + the expression pedal over USB (mix SPMNLCIVUKOH5, hx-unbound-for-all d981a28), `013713e6` | built 2026-12-25; flashed 2026-12-25 15:05-15:23 UTC from the Pi (5785 steps, 17.9 min; recovery TBA1), PASSED (scripted): R+E no FAIL with unit_check.py --look (the first run failed on the picker, the meter and the hard gate's picker because the check knew the stock screens only; 0b554d9); EXP 1 / EXP 2 over USB each move only their own parameter; Hard Gate mono + stereo in the Sidechain tab, Key Listen exclusive, 18 keys; wahs 13/13; audio 30/30 (inputs, outputs, phones 1..7, hard gate on Guitar, Return 1, USB 3, USB 7), no stall, no xrun. Not run: NAM blocks and the NAM store by sound, IR/NAM filter, live look, power cycle with saved values. Has no 3-Band Comp fix (that came after, aeabf33) |
| ALL4 | ALL3 + the 14-item Key list, the key's cuts really off, the stock stereo 3-Band Comp fix (mix SPMNLCIVUKOH5, hx-unbound-for-all e879022), `5d3c946e` | built 2026-12-25 (Entries 0, 2, 4, 5 differ from ALL3); flashed 2026-12-25 18:08-18:27 UTC from the Pi (5785 steps, 17.9 min; owner: yes, although ODT1 passed in part; recovery TBA1), PASSED (scripted, 18:28-18:49 UTC): R+E no FAIL with --look (hgk, pairs, exp, meter expected); key cuts by sound 6/6; hard gate mono by sound with Key Guitar, USB 3 and USB 4; audio 52/56: inputs, outputs, loops, phones 1..7, volume knob and the hard gate on all 12 outside keys pass; the 4 FAIL are phones-digital-8..11, Headphones Monitor values this build does not have (mix letter H = 1..7), so the wrong case list, not a fault; no dropped session, no xrun. Not run: hard gate against stock (key_block_check.py hgk stops there: the Floor refuses to add 122, error -3, the old saved user default), 3-Band Comp fix by sound, power cycle with saved values |
| DFK2 | ODT1 + Dynamix Flanger with a key, mono and stereo (453 / 454, from 80A Flanger / AC Flanger) + the fix of Transient Shaper Key Stereo's right side (hx-unbound-for-all-ngk 6d3b4df, mix letter 9; replaces the sidechain session's DFK1, never flashed), `ec0f10e4` | built 2026-12-25 (Entries 0, 4, 5 differ from ODT1); no preset uses 453 / 454; flashed 2026-12-25 20:32-20:51 UTC from the Pi (5806 steps, 18.1 min; owner: yes, once ALL4 passed; recovery TBA1), PASSED (scripted, 20:52-22:00 UTC): R+E 41 PASS, no FAIL, all 16 key blocks expected; flanger 20/20 against stock and by key (second run, the check's speed reading was wrong in the first); Transient Shaper Stereo works on both sides now; Opto Comp 8/8, Ducked Delay 8/8, tempo 12/12; Hard Gate against stock 8/8 (first time: the old saved default of 122 is deleted, owner's word, Factory Default over USB); save / reload with Key values OK, 32D empty again. Fault of looks in all Sidechain folders: long stereo names cut in the model list ("Dynamix Flanger S Modul"). Not run: power cycle, Ducked Delay trails, snapshots |
| HDF1 | DFK2 + the fix of the stock stereo Horizon Drive: Gate Range reaches the left side too (hx-unbound-for-all-ngk f2bbe01, mix letter 2), `6a481565` | built 2026-12-25 (against DFK2 only blob 474, four words, and the tag differ); the fault measured on DFK2 first (left stays on Authentic, 9.4 dB at -55 dBFS); flashed 2026-12-25 22:09-22:27 UTC from the Pi (5806 steps, 18.0 min; owner: yes; recovery DFK2); **PASSED** 2026-12-25: R+E 41 PASS, Gate Range the same on both sides (Extended -68.5 / -68.5 at -55 dBFS, Authentic as before), by the knob and after save + reload too; no power cycle |
| SDK1 | HDF1 + Adriatic Swell Key 455/456 and Vintage Swell Key 457/458 (in place of four Legacy modulation blocks), the short list names, the packed model database (hx-unbound-for-all-ngk 7ebc998, mix letters 1 and 0), `18141c3d` | built 2026-12-25 (against HDF1 only Entries 0, 4, 5 differ; the database reads the same but for the four new models); flashed 2026-12-25 23:12-23:31 UTC from the Pi (5806 steps, 18.0 min; owner: yes; recovery HDF1), **PASSED** 2026-12-26 (scripted): R+E 43 PASS; swell delays key 16/16, speed / bursts / repeats 20/20, tempo 24/24, save + reload; five-build wide check: audio 52/52, wahs, delays, cuts, flanger, Horizon Drive all PASS, key blocks 97/104 (5 borderline ones passed on repeat, 2 = LA Studio mono, one key side, as in KCA1), Transient Shaper 10/16 (the same six as DFK2). One USB session dropped at about 01:05 UTC, cause unknown, not repeated in 2 h. Not run: power cycle with saved values |
| ALL5 | the first build on upstream's base a3dd4c2 (#114, #117, #118): every option but NAM Full (mix SPMNLCIVUKBOH5, hx-unbound-for-all 61bedb6), `2ea1ac70` | built 2026-12-26; flashed 2026-12-26 14:18-14:37 UTC from the Pi (owner: yes; recovery SDK1), **PASSED** 2026-12-26 (scripted): R+E all PASS with Look A, audio 52/52, key blocks 78/88 (all ten explained: LA Studio one side 2, 3-Band Comp judge 3, Mutant Filter noise 4, Adriatic 1 as stock's), cuts 6/6, flanger 20/20, wahs, delays, Horizon Drive OK, Transient Shaper 10/16 as before |
| NUM1 | SDK1 + LA Studio Comp Key on block numbers above Line 6's 832: 834 / 835 instead of 422 / 423, Fuzz Pi and Heavy Dist back (`NAM_KEY_NEW_IDS=1`, sidechain branch cdb09b1 merged into hx-unbound-for-all-ngk), `d99bfab7` | built 2026-12-26 (without the flag the tree gives SDK1 byte for byte; only Entry 0 differs), flashed 2026-12-26 21:50-22:08 UTC, **PASSED** (scripted: R+E 43/43, save, power cycle, edits, favorites, saved defaults, presets as in the backup; LA Studio 6 of 8 with the known one-sided-key misses). Saving a default on 834 / 835 does nothing though the screen says it did. HX Edit not tried |
| NUM2 | NUM1 + saved defaults ("save as user default") for 834 / 835: the first save makes the Floor's defaults file 869 records long instead of 833 (`NAM_KEY_NEW_DEFAULTS=1`, sidechain branch df80ac0 merged into hx-unbound-for-all-ngk), `6456c581` | built 2026-12-26 (without the flag the tree gives NUM1 byte for byte; only Entry 0 differs) |
| NFU2 | NFU1 + the stock stereo 3-Band Comp fix (mix SMNLFIVU, hx-unbound-for-all aeabf33), `42172eef` | built 2026-12-25 (against NFU1 only the tag, the checksum and the fix's one byte differ); flashed 2026-12-25 15:55-16:14 UTC from the Pi (5788 steps, 18.1 min; recovery ALL3), PASSED (scripted): R+E no FAIL (pedal and hard gate SKIP, not in this build); wide five-build check: audio 22/22 (inputs, outputs, phones 1..3), 0 stalls in 9000 reads, 0 slips in 1 min with the editor busy, 0 xruns. NAM blocks: A2 Full, A2 Lite, Lite 16, Lite 14 and Pedal load; all silent, as README says for a unit whose NAM store was never written. Not done: a NAM capture by sound, the 3-Band fix by sound |
| FOC1 | KLO2 with Focus View alone, no meter (SPWNUKOH), `725f000f` | built 2026-12-24 |
| ALL1 | every option without NAM Full (SPMNLCIVUKOH), `0f366c4e` | built 2026-12-24 |
| NFU1 | every option NAM Full allows (SMNLFIVU), `7b00e517` | built 2026-12-24, not flashed; NFU2 instead |

**The wah fault (found 2026-12-25 by the sidechain session, confirmed here in the stock file, the old builds' fault itself was never heard on a unit):** Key
Listen's ListenWrite took the place of DSP type `0x20f`, which no graph uses. But a model can swap a member's type, and the ten
wahs (mono and stereo, preset ids 265..284) swap `0x20f` in as their filter; Teardrop Bass Q (813 / 814) doesn't. Every build
with Key Listen has it: KL1, KLO1, HPD1, SCL1, HGS1, HGS1D, HGT1, CE1, HGK1, HPM1, NGK1, KLO2, SKP1, DSP1, and FOC1, ALL1, ASK1,
HZK1, EFK1 (not flashed). SC1 and KF1 (no Key Listen), BASE1, USB1, TAG1, NFU1 don't. **Fixed 2026-12-25** (`docs/LISTEN_FIX_2026-12-25.md`
on hx-unbound-for-all): ListenWrite is type `0x838`, its code and ListenOut's are where `0x105` and `0x449` had theirs, so V Tron and
Voice Box leave those builds. Second fault, fixed with it: in builds with stereo keys (SKP1, ASK1, HZK1, EFK1) a zero lay on the
first instruction of `0x46f`, which 16 delays run. `helix-floor/scripts/primitive_audit.py` finds both in a finished file.
