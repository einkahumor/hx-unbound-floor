# CE1: expression pedal through the mirror's input command (`NAM_INPUT_EXT=1`)

Status: **PASSED on the unit 2026-12-17** (owner: "All pass": steps 1–7, incl. Clear Listen). Built 2026-12-17; **flashed 2026-12-17 00:07–00:32 from the Pi** (owner, 2026-12-16: "Go ahead and flash ce1
when done building unless there are any roadblocks"; probe P21 OK first): all 5743 steps answered, 17.7 min, unit back
as P21; settings after: 158 = 1, 120 = 1 (stock, nothing to write, so the live write is still unproven); log
`captures/flasher-20261217-000655-flash.log` on the Pi. A read-only mirror screenshot after boot works (01A home view):
the changed mirror module answers. **Unit checks pending** (owner asleep; nothing pressed). Tag `CE1` (code CE = Control Emulation).
Plan: [CONTROL_EMU_PLAN.md](CONTROL_EMU_PLAN.md) (step 3). Recovery: HGT1 (`ecabe763`).

## Build

HGT1's command plus `NAM_INPUT_EXT=1` and `--tag CE1`, in the build tree `hx-unbound-floor-sc1` with
`floor-control-emu` 609f775 merged in (local merge bf4c0a5; build_floor2.py conflict = both sides' flag checks kept).

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 NAM_KEY_STEREO=1 NAM_KEY_TITLE=1 NAM_INPUT_EXT=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_CE_CE1.hxf --tag CE1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_CE_CE1.hxf` | `a53d3756e9da021fb7d8acf3f969628e` | `build_ce1.log` |
| Recovery | `Helix_Floor_HGT_HGT1.hxf` | `ecabe763f12d8178338a7d2e6066f660` | `build_hgt1.log` |

Checks passed: build log without errors (simulators, guard tests, Clear Listen 33 cases, Key title 18, phones-menu,
l6ia_verify ALL OK twice, relocation checks); `test_screen_mirror.py` in all four variants (plain, spy, pedal,
spy + pedal; 8-byte stack alignment asserted at the new call); `screen_mirror.py --check` for plain and spy
(byte for byte as before) and pedal; firmware map check OK; full pytest in the build tree with HX_FLOOR_HXF:
**364 passed, 4 skipped** (the usual Stomp / arm-gcc skips).

## What changed from HGT1

Entry 0 only (entries 1..15 identical, ediff):
- the mirror module is the pedal variant: **1604 B (+32)** at 0x1008bae8 (`m4/floor_mirror_pedal.bin`). New in
  `fm_input`: class 6 -> `fi_pedal`: bits 11..10 the pedal (0..2 = EXP 1..3), bits 9..7 must be 0, bits 6..0 the
  position -> stock **0x2808c140(pedal, position)**, the MIDI pedal post ({6, pedal, position / 127.0}); anything else
  in class 6 only gets the reply. Classes 5 and 7 still refused.
- everything after the mirror in segment 1 (editor info, Key Listen guards, ...) moved **+0x20**, byte for byte
  otherwise; every changed word elsewhere is a pointer to them +0x20 (literals at 0x280941cc, 0x280accb8,
  0x280b040c, 0x280ce554, 0x280ee598, 0x28101222, 0x28137f6a, 0x28138012, 0x28138502, 0x28139516, 0x281395b0,
  0x2813abde, 0x2814f44a, 0x28151324; movw/movt at 0x280fffee, 0x2813ba7c, 0x2814ea2c) or the tag
  (0x28114f60 "CE1", 0x280c422c "CE1 Firmware ...").
- segment 0 identical.

Why it is safe to call 0x2808c140 from the editor's task: it uses the FPU; the task switch (0x10088ac8) saves
s16..s31 per task when the task used the FPU (EXC_RETURN bit 4), so the editor task's float use is its own.

## On the unit (owner present; tools on the Pi or Mac: `auto/floor_input.py`, v2)

1. **Boot**: the boot screen and Global Settings show **CE1**. Screen mirror works (`floor_mirror.py shot`).
2. **Footswitches and touch still work** (no regression): `press fs1`, `touch fs1`, `touch fs1 long` (Bypass
   Assign appears), `press toe` (EXP 1 / EXP 2 LEDs swap).
3. **Pedal, no assignment**: `exp exp1 0`, `exp exp1 127`: no crash, unit responsive.
4. **Pedal on a block**: a preset with a Wah (EXP 1 controls Position by default) or a Volume Pedal block:
   `sweep exp1 0 127` then `sweep exp1 127 0`: the block's position follows on screen (and in the sound).
   Then move the real pedal: it takes over at once.
5. **EXP 2**: `press toe` (EXP 2 active) or a block on EXP 2: `exp exp2 64` moves it.
6. **Refusals** (offline-tested, quick look): `turn preset 1` refused without `--force`.
7. **Standing checks**: Hard Gate Key (Key sources, Low/High Cut), Key Listen + **Clear Listen**, Headphones
   Monitor, a power-cycle and a second boot.

| Result | Means | Next |
|---|---|---|
| 1–7 pass **(2026-12-17, this result)** | pedal emulation works; every physical control can be driven from a computer | roadmap #3 scripted checks on the owner's word |
| 3/4: nothing moves, no crash | 0x2808c140's event doesn't reach blocks as the pedal task's does | compare with a MIDI CC to the pedal; check the class 6 listeners |
| boot fails / hang | (not expected: only the mirror module + addresses changed) | recovery HGT1 (FS 6 + 12 at power-on) |

Risk: **low**. One 32-byte branch in a command only our tools send; everything else is HGT1 shifted 32 bytes.

Recovery: HGT1 (`Helix_Floor_HGT_HGT1.hxf`, ecabe763), from the Pi; Update Mode by footswitches 6 + 12 at power-on.

Before installing other firmware: Headphones Monitor back to 1..3 (pi_run.sh flash does it itself since
2026-12-16; its live write is not proven yet, so check the menu).
