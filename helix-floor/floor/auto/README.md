# Hardware test scripts (Helix Floor)

Scripts that drive a real Floor over USB/MIDI to measure and soak a build. Use at your own risk, and keep the
Floor on a non-NAM preset before installing any build that might hang.

- `probe.py`: alive check (does the Floor still obey a preset change). `midi.py`: MIDI helpers.
- `meter48.py`, `idle48.py`: DSP meter capture (record at 48 kHz over ASIO; 44.1 kHz resamples the frames).
- `tonecheck.py`, `tonerec.py`, `clicktest.py`, `clickscan.py`: record and compare output.
- `namtest.py`, `namtest555.py`: put NAM into the edit buffer only (never saved). `namtest.py` reads `06C_editbuf.bin` and
  `06D_editbuf.bin`: your own preset dumps, not included.
- `soak.py`, `soak_eb.py`, `stab2.py`: unattended stability soaks. `soak*.py` power-cycle a frozen Floor with `plug.py`
  (Kasa smart plug; set `FLOOR_PLUG` to its IP address; python-kasa).
- **Dev mode on a builder-page firmware:** every build from the builder page (floor-web) has the screen mirror and the live poke. After a build the page offers a **Developer file** (`<firmware>.hxf.live.json`, the same file `build_floor2.py` writes): save it as `auto/live.json` or set `HX_LIVE_JSON` to it for the tools that need the build's addresses (`floor_art.py`, `floor_evlog.py`, `floor_ram_art.py`, `floor_homefix.py`). Its `hxf_md5` names the firmware it belongs to.
- `floor_mirror.py`: the Floor's screen on the PC (`shot`, `view`, `bench`) from a build with `NAM_SCREEN_MIRROR=1` (HX Edit closed). Ported from HXtra's screen mirror.
- `floor_input.py`: physical-control emulation through the mirror's input command 0x51: footswitch press / hold / touch (`press fs3`, `touch fs3 long`), toe switch, knobs, joystick, panel keys, and with a CE1 build (`NAM_INPUT_EXT=1`) the expression pedals (`exp exp1 64`, `sweep`); scripts (`run file`), `names` lists the controls. Controls that can lose edits or change the mode need `--force`. Map: `docs/CONTROL_EMU_PLAN.md`.
- `unit_check.py`: scripted unit checks after a flash (`run --suite R --expect-tag CE1`, `list`, `ref DIR`): PASS / FAIL per check, report and screenshots in `captures/checks-*/`. Suite R is read-only. Suite E sets up each check over USB, emulates only the control under test and SKIPs what a build lacks (`--expect hgk,exp,meter`: FAIL instead). On the Pi it stops and restarts the services holding the USB. Plan: `docs/UNIT_CHECKS_PLAN.md`. `explore/`: the explorations behind the checks.
- `rec_tone.py`, `clk_test.py`: tempo tests with an edit-buffer preset (never saved): one tone through a tempo-synced delay while a MIDI clock (or `TAP=1`: CC64 taps) steps the tempo, `STOP_AT=` stops the clock; the tail's pitch is printed. `trace_send.py` logs the DSP tempo sender's callers (RAM only). `clk_fix.py on|off` is the live version of `clk_stop.py` (writes `clk_fix_orig.json` beside it; a restart also undoes it).
