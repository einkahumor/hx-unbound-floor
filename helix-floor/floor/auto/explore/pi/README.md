# Helper scripts that existed only on the Pi

Copied 2026-12-27 from `~/floor-ce/` and `~/floor-ce/checks/` as they were, so that nothing is lost: one-off probes from 2026-12-18 to 2026-12-26 (Global Settings, Global EQ, snapshots, tempo, MODE / TAP, path 2, saved defaults). Not maintained. They run from `~/floor-ce`.

| Script | What its own text says |
|---|---|
| `addtest.py` | (no text) |
| `bpm_fix.py` | (no text) |
| `e0_explore.py` | Suite E exploration (2026-12-18): loads presets only (0x14), reads the edit buffer; never saves. |
| `e2_touch.py` | (no text) |
| `e3_mode.py` | FS6 (MODE) exploration: shots right after the press, current()'s raw before/after, touch test, FS6 back. Never saves. |
| `e4_excl.py` | (no text) |
| `e5_path2.py` | Path 2 test (2026-12-18): Fretwire's add-block (op 39) at wire slot 21 = path 2A slot 1, in 32D's edit buffer. Never saves. |
| `e6_amp.py` | (no text) |
| `e7_toe.py` | (no text) |
| `f32_test.py` | Same-value op 25 writes of the float ids, as float64 and as float32 (msgpack use_single_float). Changes nothing. |
| `first_start.py` | The question a first start of a build with the new screens asks ("Choose your screens"): first_start.py DIR [default/look] saves the screen, and with a choice turns/press |
| `gap.py` | Does the Floor drop an editor session that is silent for N seconds, and how long is key_block_check --swell silent after a take? |
| `geq_look.py` | (no text) |
| `geq_onoff.py` | (no text) |
| `gs_batch.sh` | Step 4 (safe settings): Preferences (not DSP Meter Blocks/Paths), MIDI/Tempo (not MIDI Over USB), EXP Pedals. |
| `gs_ins.sh` | Ins/Outs (owner's word 2026-12-18): all but Mic In 48V Phantom (p1 knob 2) and Key Listen Output (p3 knob 5, ours). |
| `gs_lowcut.py` | Mic In Low Cut (150) step size: one count at a time up from Off (12 counts) and down from the top (6), each read over USB and grabbed; then the original written back (op  |
| `gs_phantom.sh` | Ins/Outs (owner's word 2026-12-18): all but Mic In 48V Phantom (p1 knob 2) and Key Listen Output (p3 knob 5, ours). |
| `gs_read.py` | Read-only: op 24 for ids 0..400, saved as JSON (the globals backup). |
| `gs_redraw.py` | Redraw test: op 25 write of one id while Global Settings shows it, a shot after, then the original back. |
| `gs_spill.py` | Preset Spillover (Preferences 1, knob 6): its knob shows an OK box; pressing it applies the value. |
| `gs_spill_default.py` | Preset Spillover default: from On (op 25, no dialog), one knob-6 press, grab, then OK (knob 6), read; Off written back. |
| `gs_walk.py` | Global Settings walk: steps then a shot, repeated. usage: gs_walk.py OUTDIR 'name=steps' ...  (steps in floor_input do form, ',' between) |
| `lr.py` | (no text) |
| `names_count.py` | (no text) |
| `ring_test.py` | Ring colors seen by the camera. Edit buffer of the empty scratch preset only, never a save; the edit buffer that was on is kept in a file and written back. CAM_URL in the |
| `set122.py` | (no text) |
| `snap_buf.py` | (no text) |
| `snap_check.py` | (no text) |
| `snap_fix.py` | (no text) |
| `snap_probe.py` | (no text) |
| `snap_tempo.py` | (no text) |
| `spill_probe.py` | (no text) |
| `step1.py` | Step 1 (control emulation): send controls through 0x51 the way the hardware does, screenshot after each, print the current preset/snapshot info. Never saves. Usage on the |
| `tempo15.py` | What is id 15? Reversible tests (no save): tap tempo, op 25 to 15, preset reload, Tempo Select = Global. |
| `tempo15b.py` | (no text) |
| `tempo15r.py` | (no text) |
| `udef.py` | (no text) |
| `ui.py` | One UI step on the Floor: optional preset select, floor_input steps, then a screenshot. Never saves. usage: ui.py OUT.png [--select SETLIST:PRESET] [steps in floor_input  |
