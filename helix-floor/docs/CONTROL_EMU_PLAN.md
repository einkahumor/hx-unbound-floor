# Physical-control emulation: plan (roadmap #2)

Status: **steps 0 and 1 DONE (2026-12-16/17). Next: step 3 (CE1, pedal) and step 4 (host tool), on the owner's word.** Nothing built, nothing flashed, nothing saved.

Goal: drive every physical control of the Floor from a computer (the Mac or the Pi), the same way the hardware drives
it, so the later scripted unit checks (roadmap #3) can run without hands on the unit. The controls: footswitch press
and hold, footswitch **touch**, the expression pedal (position and toe switch), the panel buttons, the 6 knobs and
their presses, the joystick and its press.

## What already exists (in every build with NAM_SCREEN_MIRROR=1, HGT1 included)

- Editor command **0x51** (`m4/floor_mirror.s` `fm_input`): one UI event packed in the request's 16-bit seq
  (class bits 14..12, code 11..6, value 5..0 signed), posted through the stock UI event post `0x2808b668` from the
  editor's task. Classes 1 (keys) and 2 (knobs) post as is; 0/3/4 carry key codes 64..255; **5, 6, 7 are refused**
  (class 7 code 0 once hung the unit).
- Host `auto/floor_input.py`: `tap`, `hold`, `turn`, `raw`, `scan`, `do ... --shot`; `auto/floor_mirror.py` for the
  screen. HGT1's live.json: mirror 0x1008bae8.
- Key codes known (FIRMWARE_MAP "Input: events, keys, knobs"): 0 Save, 1 Menu, 2 Home, 5 Action, 7 page right,
  9/10/11 joystick down/left/right, 12..17 knob presses, 18 preset knob press, 19 joystick press, 31 TAP,
  **0x20..0x2c the 13 footswitches** (from the code only: never sent to the unit through 0x51).

## New findings (offline, stock 3.80.0, 2026-12-16)

1. **Footswitch scan 0x2808b7e0** (13 switches, GPIO 0x28156868(k), posts class 1 code 0x20 + k):
   - a **short press posts 1, 2, 3** (press, release, then 3 because the switch was not held);
   - a **held press posts 1, 5 (after the hold time), 2**.
   floor_input's `tap` sends only 1, 2 and `hold` sends 1, 5, 2 (right). So `tap` is not what a foot does: a host fix
   (send 1, 2, 3), **no firmware change**. 13 switches = 12 footswitches + very likely the **toe switch (k 12, code
   0x2c)**: to be confirmed on the unit.
2. **Pedal task 0x2808b8c0** (every 10 ms): calls the footswitch scan, the class 5 poster, then posts
   **class 4** (a float: probably the volume knob), **class 6 code 0..2 = EXP 1..3** (float 0..1, only on a change),
   and the class 3 code 0 tick.
3. **0x2808c140(pedal, n)** = the stock "pedal from MIDI" post: clamps n to 127, posts class 6 {pedal, n / 127.0}.
   Called from the MIDI code (0x280c8262). Calling it from 0x51 gives the exact event a MIDI CC to the pedal gives.
4. **Class 5 (0x2808b6c0)**: 4 inputs, values 6/7 on a change (looks like jack plug/unplug: EXP 2/3 etc.). Not needed.
5. **Touch is in none of these.** A second task, **0x2808b788**, receives messages from a queue (seg0 0x10002754) and
   posts the ones whose type byte is 1 as UI events: the likely path for the panel MCU (Entry 3, 29.7 KB, the
   "mcu/ui" program), and so for footswitch touch. Class/code of a touch: unknown.
6. HGT1's event post 0x2808b668 is stock (no Focus View / eMMC art), so the mirror's **event spy**
   (NAM_MIRROR_SPY=1, `auto/floor_spy.py`) fits the HGT1 mix: it logs every posted event (class, code, low value byte)
   except the class 3 tick. Spy and Focus View can't be in one build (same site; FIRMWARE_MAP alt_group).

## Step 0 results (offline, stock 3.80.0, 2026-12-16)

**Touch = class 1 key codes 20..31, from the panel MCU.** The task 0x2808b788 reads uiComm channel 0 (seg0 0x10002754,
opened by 0x10003d28(7, 15, 1)): an 8-byte header {u32 length, u32 type}, then the payload; type 1 payloads are whole
8-byte UI events, posted unchanged through 0x2808b668. Entry 3 (29.7 KB, LPC-style vector table, code base = file
offset 0x10, source paths mcu/shared/src/driver/uiComm.c, uart.c, mcu/ui/src/app/app.c, PODPlay spi.c) is that MCU's
program. Its 10 ms loop (Entry 3 0x1830):
- 0x171c: **class 2, codes 0..7** (8 encoders; delta from 0xedc(k); code 7 skipped while a flag & 0xf00 is set);
- 0x1758: **class 1, codes 0..31**: 0..19 from 20 GPIO pins (0xf08, table of port/pin pairs, active low) = the panel
  buttons, knob presses and joystick; **20..31 from a 12-bit word kept by a separate 10 ms SPI task** (0x287c reads
  it, 0x283c fills it) = **the 12 footswitch touch sensors**. Values as the footswitch scan: 1 press, 5 hold (after
  the hold time), 2 release, then 3 when it was not held;
- class 3 code 0 value 0 (the ~70-100/s tick) also comes from here.
Events are queued (100 max, 0x197e; repeated class 2 code 7 turns are summed) and sent as type 1 messages
(0x19c8 -> uiComm send 0x11d8).
This fits the 2026-11-13 scan: 31 opened the tempo panel = touch on footswitch 12 (TAP); 20..30 "nothing seen" from
the home view with the mirror's 1, 2 taps. **So touch needs no firmware change: 0x51 class 1 already sends 20..31.**
Which code is which footswitch: step 1.

**Pedal**: the pedal state array 0x28175a14 (20 B per pedal; +8 last value, +0x11, +0x12 "present") is read only in
the input module (0x2808bdb0 get +0x12, 0x2808c284 set +0x11, the task, init). Pages get the pedal from **class 6
events** only, so an emulated class 6 event is what they see; the pedal task posts only on a change, so the emulated
position holds until the real pedal moves.

**Footswitches / toe**: unchanged from above (13 switches, 0x20..0x2c, 1,2,3 / 1,5,2); k 12 = toe switch to check in
step 1. Class 4 (pedal task, float) not looked into (proposed out of scope).

Consequence for step 3 (CE1): only the **pedal (class 6)** needs firmware; step 2 (SPY1) is not needed.

## Step 1 results so far (live, HGT1 ecabe763, from the Pi, 2026-12-16)

Set-up: tools copied to the Pi (~/floor-ce: floor_input.py, floor_mirror.py, usb_backend.py, hx/hx_ctl.py,
hx/hx_dfu_reboot.py, step1.py; venv with pyusb 1.3.1, numpy 2.4.6, msgpack). Each session stops fretwire-serve
(it holds interface 0), runs, starts it again. The USB link only claims/releases interface 0 (no reset). A full
mirror frame takes ~1.6 s over the Pi. Scratch preset: 01A "New Preset" (empty), nothing saved.

| Sent (0x51, class 1) | Sequence | Seen |
|---|---|---|
| 31 (touch, footswitch 12 = TAP) | 1, 2, 3 | Tempo panel opened: **touch emulation works** |
| 2 (Home) | 1, 2, 3 | panel closed |
| 0x20 (footswitch k 0) | 1, 2, 3 | nothing on the screen (01A stays) |
| 0x21 (footswitch k 1) | 1, 2, 3 | **preset 01A -> 04A** (footswitches in a preset/bank mode); 01A loaded back with hx_ctl select 0 (0x14, no flash write) |

Then (owner at the unit, **Stomp mode**; 3 blocks added to 01A's edit buffer with `fretwire add-block 1 388`, `2 101`,
`3 154` (slot 0 was refused, -303); the owner assigned them by hand to FS1, FS2, FS7; nothing saved):

| Sent | Seen | Result |
|---|---|---|
| touch 20..30, 1,2,3 each | 20 selects FS1's block, 21 FS2's, 26 FS7's; 22..25, 27..30 nothing (unassigned) | **touch code = 19 + FS number** (31 = FS12 TAP) |
| long touch 21 (1, 5 after 1.2 s, 2), block selected | "Bypass Assign: Assign footswitch to bypass selected block?" | **long touch works** |
| then knob 6 press (17) | dialog closed, no assignment seen (owner: no strip) | 17 did not confirm OK: open |
| long touch 20 (earlier, before the owner's own selection) | nothing | not repeated; open |
| press 0x20 / 0x21 / 0x26, 1,2,3 | Xotic / Scream 808 / 70s Chorus bypassed; again: on | **press code = 0x1F + FS number** |
| press 0x2c x4, 3 s apart | owner: EXP 1 / EXP 2 LEDs swapped back and forth | **0x2c = toe switch** |
| turn 0 +4 / -4 | Cho Rate 5.7 -> 6.1 -> 5.7 | knob 1 |
| turn 5 +4 / -4 | Level +1.0 -> +3.4 -> +0.7 dB | knob 6 (steps not symmetric) |
| turn 6 +4 / -4 | 01A -> 01B (browse) -> 01A loaded again (**unsaved edits dropped**) | **6 = preset knob** |
| turn 7 +4 / -4 | empty slot -> Cab Cartog Guv Blend -> empty | **7 = joystick turn** (from the panel MCU, class 2 code 7) |
| keys 3, 4, 6 then Home | nothing on the home view | 2026-12-17 (CE1, block selected on 01C): **4 = Bypass** (block greys, again turns it on), **6 = Page left** (knob page 2 -> 1); **3 = Amp** (owner 2026-12-17: jumps to the preset's amp block, cycles through several; 01C had none, hence no effect; confirmed 2026-12-17 on 01C with two amps: Bassman Brt -> Fender 5C3 Jump -> Bassman Brt) |
| keys 8, 9, 10, 11 | 8 path 1 -> 2, 9 path 2 -> 1, 10 left, 11 right | joystick: 10 left, 11 right, 8/9 down/up (2 paths: not told apart). **Corrected 2026-12-18 (owner confirmed): 8 = up, 9 = down** |

Notes: a session must not sit idle ~5 s before its first request (one 0x51 request then timed out; the unit was fine,
next session normal). hx_ctl's `current()` returns other keys than 0x6b..0x75 here (step1 prints None): fix in step 4.
Danger list for scripts: turn 6 (preset knob) drops the edit buffer; press 0x25 (FS6 MODE in Stomp mode, not sent)
switches the footswitch mode; key 0 (Save) opens Save; Action-menu page 2 knob presses (user default).

## Steps (one feature per build, every build tagged)

**Step 0: offline, no unit.** Read the queue path behind 0x2808b788 and Entry 3 for the touch message (class, code,
values for touch / release); check whether pages read the pedal from events only or also from the task's stored value
(`[sl,#8]` per pedal); confirm k 12 = toe switch in code if possible; what class 4 is. Output: findings appended here
and in FIRMWARE_MAP. If touch is settled here, the spy build in step 2 may not be needed.

**Step 1: live, no build, no flash (HGT1 as it is).** From the computer the unit is plugged into, on a scratch
preset, never saving: footswitches 0x20..0x2b with the real 1, 2, 3 sequence and with hold; 0x2c (toe?); knobs 0..6;
joystick; screenshot after each through the mirror. Checks what already works and the code-to-switch map. The owner
watches the unit (a footswitch can switch a preset or a snapshot). No blind scans (a blind scan once saved a user
default in the Action menu).

**Step 2 (only if step 0 can't settle touch): build SPY1** = HGT1 mix + NAM_MIRROR_SPY=1, tag **SPY1**, recovery
HGT1. Owner touches / presses / moves each control; `floor_spy.py` reads the events. No new code (existing option).

**Step 3: build CE1** = HGT1 mix + **NAM_INPUT_EXT=1**, tag **CE1**, recovery HGT1. In `fm_input` only (flag off =
today's mirror byte for byte, so builder-page builds don't change):
- **class 6 (pedal)**: code bits 11..10 = pedal 0..2, bits 6..0 = position 0..127 -> calls stock 0x2808c140
  (same event as a MIDI CC; 128 steps);
- **touch**: whatever class/code steps 0/2 found; if it is a class 1 key code, nothing to add;
- classes 5 and 7 stay refused; class 4 (volume?) stays refused unless the owner wants it.
Emulator tests in test_screen_mirror.py (the posted events, the 0x2808c140 call, refusals, 8-byte stack alignment).

**Step 4: host, no build.** `floor_input.py` v2: named controls (`fs1..fs12`, `toe`, `exp1 0..127`, `knob3 +4`,
`press knob3`, `joy left`, `action`, `home`, `touch fs5`), footswitch tap = 1, 2, 3; hold = 1, 5, 2; pedal sweeps;
a `do` script format for roadmap #3; a guard that refuses sequences unless the mirror shows the home view first
(the Action-menu accident). Works on the Mac and on the Pi (same libusb path as pi_settings.py). Unit-tested on the
host side.

Unit checks for CE1 (doc CE_TEST1.md when built): every footswitch, toe switch, EXP 1 sweep (and EXP 2/3 if plugged),
touch on a few switches, knobs, joystick, panel buttons; then the standing checks: Hard Gate Key (Key sources,
Low/High Cut), Key Listen + **Clear Listen**, Headphones Monitor.

## Branch and build

Branch **floor-control-emu** from main (worktree ~/Code/hx-unbound-floor-ce), local commits only. The build tree
merges it on top of the HGT1 mix (sc1 style) for CE1. Nothing touches the bootloader, link port 1 / DMA channel 1,
RAM run or USB reset.

## Questions for the owner

1. Live steps (1, and the checks): run the tools on the **Pi** (unit stays on it, over ssh) or with the unit on the
   **Mac**?
2. If offline research doesn't settle touch: OK to flash **SPY1** (an existing option, no new code) to find it?
   (Alternative: the RAM event log `floor_evlog.py`, but it uploads code to SDRAM at run time: treated as off-limits
   under "no RAM run" unless you say otherwise.)
3. Pedal: 128 steps (the stock MIDI path) enough?
4. Volume knob (class 4) and jack plug events (class 5): leave out? (proposed: yes)
5. OK to start with step 0 (offline) and step 1 (live session on HGT1, no build, nothing saved)?
