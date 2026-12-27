# Explorations on the unit

One-off scripts that learned how the Floor behaves before a check was written. Each works on the empty scratch preset's
edit buffer only (never a save) and puts the preset (and footswitch mode, toe switch) back. Run from `~/floor-ce` on
the Pi, with `unit_check.py`, `floor_input.py` and `hx/` beside them. Findings: `docs/UNIT_CHECKS_PLAN.md`.

| Script | Date | Found |
|---|---|---|
| `f1_assign.py` | 2026-12-20 | 10 blocks added (39) in 0.7 s, 10 bypass assignments (56) in 0.1 s; touches and presses are reported |
| `f2_exp.py` | 2026-12-20 | unassigned switches report nothing; EXP on a parameter puts the block on the toe switch; emulated EXP names its pedal |
| `f3_tap.py` | 2026-12-20 | FS6 reports setting 21 (footswitch mode); TAP reports the tempo (16) from the second press on |
| `f4_select.py` | 2026-12-22 | op 78, the joystick and the Amp key report the block they select (39); the Bypass key and knob 1 act on it |
| `f5_switch_loss.py` | 2026-12-22 | with Stomp Mode Switches = 8 (setting 19 false) FS1 / FS7 are Bank Up / Down in Stomp mode too: FS1 twice, then FS2 loaded preset 02A of setlist 7 |

`mac/`: self-tests of `key_block_check.py`'s flanger measures on made-up signals (comb depth, sweep rate, noise floor), run on the Mac before DFK2's checks.
