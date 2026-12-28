# NFU6: NFU5 on upstream's newest main

Status: **PASSED on the unit 2026-12-28 (scripted, only what the build changes). By hand: open**

## Build

```
build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NFU6 -o Helix_Floor_ALL_NFU6.hxf
```
Branch full-with-sidechain, c43b3b6e (NFU5's code merged with upstream's main c1e04519).

| | File | MD5 | Log |
|---|---|---|---|
| Test | Helix_Floor_ALL_NFU6.hxf | `ebb7ddeeb397b268bf1b6e7e224619da` | build_nfu6.log |
| Recovery | Helix_Floor_ALL_NFU5.hxf | `fac3a1f3e66252815c8dfc48dee9fe09` | build_nfu5.log |

Log: the same check lines as NFU5, `model_sum` 0x5bfb3633 (the released builds').

Tests on the Mac: settings, firmware map, page, Powercab, sidechain, Headphones Monitor: all pass. `test_fn_release.py`: 48 of 51; the other three
(`test_repo_has_no_re_modules`, `test_build_needs_only_stock`, `test_fn_run_stage`) failed the same way before the merge (doc names, this Mac's system paths).
The builds without any of the owner's options are upstream's byte for byte (none, M, C, SPMC, F).

## What changed

Against NFU5 **Entry 0 only** (96 bytes longer); Entries 1 to 15 are the same byte for byte: the DSP program with NAM Full, the model database, the block graphs.
From upstream, since a3dd4c21:

- #121: the Powercab volume (1,988 bytes behind the settings module, Global Settings > Unbound > Powercab, Off until a cab's source is set). Its hook: the L6 Link
  driver's app callback.
- #126: the Model knob of a NAM block starts locked (a press unlocks it); Unbound's pages show their number past nine.
- #120, #127: the builder page only.

SC Listen Output is still the last settings group, after upstream's new one, and keeps its word (132, bits 25 and 26) and vid.

## On the unit

Only what Entry 0's change can touch (owner, 2026-12-28: check only what we're looking for). About 10 minutes:

1. Suite R with the tag (pi_run.sh). Then **a power cycle first** if the paths don't take a new set-up (UPF1's first start after its flash).
2. Presets, favorites, IRs, setlists against the backup; the captures in the store.
3. NAM Full (3 and 4) and a Lite by sound.
4. Screen: the Unbound pages with their numbers, Powercab's page at Off; SC Listen Output on Ins/Outs, Headphones Monitor's list.
5. The Model knob: a turn does nothing, a press unlocks it, then it steps. (`slot_knob_check.py` turns the knob without the press: it needs one first.)
6. SC Listen and Clear Listen with one block.
7. By hand (the owner): Clear Listen by ear, NAM Full by ear.

Not again: block values, key blocks, audio routing, V Tron, Voice Box, 3-Band Comp, Horizon Drive (their entries are NFU5's), long NAM Full runs (the dropouts are upstream's
too: UPF_TEST1.md, branch upstream-tagged).

| Result | Means | Next |
|---|---|---|
| All pass | the branch is on upstream's newest main | the merge into hx-unbound-for-all |
| A setting is lost or wrong | the settings' places | SETTINGS.md against the pages |
| No sound changes, old routing | UPF1's fault, not the merge's | power cycle, note it |

Risk: low. No Powercab here, so its volume control can't be tried; Off, it sends nothing.
Recovery: NFU5, from the Pi; else footswitches 6 + 12 at power-on, then Line 6 Updater in Offline Mode.
Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself).

## Result, 2026-12-28

Flashed from the Pi 11:22 to 11:46 UTC (owner: yes). Checks (`nfu6_run.sh`): 7 minutes.

| Check | Result |
|---|---|
| Suite R with the tag | pass |
| Presets, favorites, IRs, setlists; the 7 captures | the same as before |
| NAM Full, captures 3 and 4 | 0.000 % off the calculated sound; the paths took their set-up at the first start (UPF1's fault didn't show) |
| NAM A2 Lite 1 | 0.0 % off NFU5's |
| The Model knob (`model_lock_check.py`, 380 and 383) | locked on a new block; a press unlocks it, another locks it again |
| Unbound's pages (`settings_pages.py`) | 11, each with its number; Powercab last, both sources Off, Max Volume 100 % |
| SC Listen Output | on Ins/Outs, page 3 knob 5, as before; 6 of 6 outputs |
| SC Listen and Clear Listen, exclusive, path 2 | pass |

Open, by hand: Clear Listen and NAM Full by ear. NAM Full's 0.5 s dropouts are still there to be expected: its code is NFU5's and upstream's.
