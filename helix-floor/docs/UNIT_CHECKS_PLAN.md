# Scripted unit checks (roadmap #3)

Status 2026-12-22: **suite E set up over USB, general checks on stock blocks**: suites R + E **26 / 26 PASS** on CE1
from the Pi (run `checks/re16`, 272 s), see "Suite E over USB" at the end. Branch `floor-unit-checks-usb` (from
`floor-unit-checks`, local only, worktree `~/Code/hx-unbound-floor-ucg`). 2026-12-18: steps 0–3 done, 21 / 21 PASS
(`checks/re13`). Branch `floor-unit-checks` (from `floor-control-emu`, local only, worktree
`~/Code/hx-unbound-floor-uc`). The unit is on CE1 (a53d3756).

Goal: after each flash, one command on the Pi runs the checks the owner has been doing by hand (boot tag, controls,
Hard Gate Key, Key Listen + Clear Listen, Headphones Monitor, power-cycle) and writes a report: PASS / FAIL / SKIP /
MANUAL / ERROR per check, screenshots beside it. What only ears or eyes can judge stays a short list at the end.

## Owner's answers (2026-12-18)

1. Start steps 0–1; check the Pi's audio.
2. Power: a **Shelly 1** will switch the Floor's power (not here yet). `plug.py` (Kasa) is not used.
3. Audio: every Floor input and output gets its own I/O channel on a **Behringer Wing**, class-compliant USB audio,
   connected **directly to the Pi**.
4. Scratch presets: the **last preset of the last setlist**, then the one before it, and so on; overwriting them is OK.
5. Branch `floor-unit-checks` off `floor-control-emu`, local only.

## Pi audio (checked 2026-12-18, read-only)

- The Pi sees the Floor as ALSA card 2 `HELIX` ("LINE 6 HELIX ... high speed"): **8 in / 8 out, 48 kHz, S32_LE (24 bit)**.
- The card is **held by PiPedal** (`pipedald`, process `ppdl_main`: pcmC2D0p / pcmC2D0c open). Suite A must stop
  `pipedald` for its run and start it again (pi_run.sh already stops it for flashes), or PiPedal must be moved to
  another card. The Wing will be its own card: the runner picks cards **by name**, never by number.
- PipeWire runs too (user session); it doesn't hold the Floor's card.

## Building blocks (all exist)

| Need | Tool | Note |
|---|---|---|
| Act | `floor_input.py` v2 | every key, footswitch press / hold / touch, knobs, joystick, pedal (CE1) |
| Look | `floor_mirror.py` | full frame on a fresh `Mirror` |
| Build tag | `floor_peek.py` (0x50) | `0x4f` (floor_info) has no tag: read "<TAG> Firmware 3.80.0" from SDRAM (CE1: 0x280c422c) |
| Preset state | `hx_ctl` | current, preset list, edit buffer get / set (`summarize`: model id, on/off, knob values); never saves |
| Settings | Fretwire `setting-get` / `setting-set` | needs the USB link: the runner closes its own session first |
| Audio | ALSA (Floor's USB 1..8; Wing channels) | to write (Python `sounddevice` or `alsaaudio`, chosen in step 4) |
| Power | Shelly 1 | HTTP relay on/off; to write when it arrives (step 5) |

## Step 0: inventory of the standing checks

From CE_TEST1, HGT_TEST1, HGS_TEST1, SCL_TEST1, KLO_TEST1, KL_TEST1, KF_TEST1, SC_TEST1 and the phones tests.
Ways: **S** state read back (preset / setting), **V** screen (screenshot compare or a reference region),
**A** audio through the Wing, **P** power-cycle, **M** by hand.

| # | Check | Way | Suite |
|---|---|---|---|
| 1 | Boot tag (Global Settings / boot screen) | S (SDRAM string), M (boot screen) | R |
| 2 | Screen mirror answers, not blank; home view as the reference | V | R |
| 3 | Current preset, setlists readable; scratch preset found | S | R |
| 4 | Settings 158 / 120 readable and in range | S | R |
| 5 | Footswitch press toggles a block (Stomp mode) | S (enabled flag in the edit buffer) | E |
| 6 | Footswitch long touch opens Bypass Assign | V | E |
| 7 | Toe switch swaps EXP 1 / EXP 2 | V (LEDs on screen? else M) | E |
| 8 | Pedal sweep moves a Wah / Volume position | V, A | E |
| 9 | Amp key cycles the amp blocks | V (selected block title) | E |
| 10 | Picker: Dynamics → Sidechain lists Hard Gate, Hard Gate Stereo, not cut off | V (joystick / menu path) | E |
| 11 | Hard Gate Key titles (mono: no icon; stereo: stereo icon) | V | E |
| 12 | Hard Gate Key knobs: Key list, Low Cut / High Cut labels (Digital L / R) | V, S (knob values) | E |
| 13 | Key Listen On → Off by **Clear Listen** (ACTION, page 2, slot 3), both models, both paths | S (Listen knob), V ("Key Listen Off") | E |
| 14 | Exclusive Listen: second block On turns the first Off | S | E |
| 15 | A preset loads with Listen Off; Key and cuts kept | S (scratch preset saved by hand once, or by a save step later) | E |
| 16 | Gate keyed by Self / Guitar / Aux / Mic / Return n / USB n / Digital L/R opens and closes on that input | A | A |
| 17 | Low / High Cut change the gate's response, never the audio | A | A |
| 18 | Key Listen on Phones, + 1/4", + XLR, + Digital (Key Listen Output 1..4) | A | A |
| 19 | Headphones Monitor 1..11 (Multi / 1/4" / XLR, + Return 3/4, + Digital In) | A | A |
| 20 | Pass-through: each output carries the preset's sound | A | A |
| 21 | Power-cycle: boots, tag, settings kept (e.g. 120 = Phones + XLR survives) | P + R | P |
| 22 | DSP meter shows; a block's cost | V (M for the number) | E |
| 23 | Settings back to stock before a flash (158 → 1..3, 120 → Phones) | S | (pi_run.sh flash does it) |

Ways that stay **M**: the boot screen picture, anything that needs a real foot (worn FS2), tone judgment.

## Steps

0. **Inventory** (above). DONE 2026-12-18.
1. **Runner + suite R** (offline). DONE 2026-12-18: `auto/unit_check.py` (`run`, `list`, `ref`), checks R/tag,
   R/mirror, R/screen_ref, R/current, R/scratch, R/settings; report `report.md` + `results.json` + `home.png` in
   `captures/checks-<date>-<time>/`; `errors.txt` for a crashed check (the rest still run). Stops / restarts the Pi
   services holding the USB (`UNIT_CHECK_SERVICES`, default `hxbridge-usb fretwire-serve`). Exit 0 / 1 / 2.
   Tests `tests/test_unit_check.py` (14, fake unit, never USB).
2. **Suite R live on CE1 from the Pi**. DONE 2026-12-18 (owner: "Yes go ahead"), from `~/floor-ce` (its `.venv`;
   `unit_check.py` and `floor_peek.py` copied there, the other tools were already identical):
   - run 1 (`checks/r1`): all PASS, but showed two of the runner's own bugs: the Floor's preset list answers
     `{index: b'name\0'}` (not the Stomp's map, so every name read None) and its index runs across setlists
     (setlist 7 = 896..1023). Fixed: `list_names`, `preset_label` (1023 -> 32D); test added (15 tests).
   - `unit_check.py ref checks/ref-ce1`: the CE1 reference, home view of 01A "New Preset" (an empty preset).
   - run 2 (`checks/r2`, `--expect-tag CE1 --ref checks/ref-ce1`): **6 / 6 PASS**: tag CE1; mirror 800 x 480;
     0.00 % differ from the reference; current setlist 0 01A "New Preset"; scratch = setlist 7 32D (index 1023),
     every preset in setlist 7 is "New Preset" (empty); 158 = 1, 120 = 1. Only fretwire-serve was running (stopped,
     started again; hxbridge-usb was already inactive). About 20 s a run.
   - Open for suite E: whether `hx_ctl.select` takes the index within the setlist or across setlists (`current`
     answered preset 0 on setlist 0, which doesn't tell).
3. **Suite E**. DONE 2026-12-18 (owner: "Yes, go ahead with suite E"). Learned on CE1 first (exploration, loads
   only; scripts in the session's scratchpad, screenshots in the Pi's `~/floor-ce/checks/e0..e2`):
   - `hx_ctl.select(preset, setlist)` takes the preset **within** the setlist (select(127, 7) = 32D).
   - The Floor's edit buffer has the Stomp's 20-entry block list (path A slots = entries 1..8). Path 2 (DSP1) is not
     in it: where it lives is open.
   - Hard Gate Key from the picker: model **382, kind 1, 9 values** `[-50.0, -60.0, 0.01, 0.01, 0.0, 0 (Key: int),
     19.9, 20100.0, 0 (Listen: int)]`. 383 with the same values loads as well (E/load).
   - **The edit buffer always reads Key Listen as 0** (the save guard works on HX Edit's read too): Listen is checked
     on screen only. Low Cut etc. read back live.
   - A joystick turn moves **one row** whatever its count. Knob steps aren't symmetric (Open +4 / -4: -50 -> -46.08
     -> -49.92). HOME doesn't leave knob page 2.
   - A block added from the picker has **no footswitch**: FS presses don't toggle it; the Bypass key does.
   - **Touch did nothing** (FS1, FS2; short and long) on 2026-12-18, where on 2026-12-17 (Stomp mode) it worked:
     most likely the footswitch mode differs. E/touch_assign SKIPs with that note until the owner decides.
   - Screen thresholds from real shots: knob 3 Off -> On differs 4.7 % of its box, equal shots 0.0 %: "changed" is
     > 1 %, "same" is < 2 %.

   Checks: E/scratch (refuses when the current preset has unsaved edits, unless `--force`), E/picker (UI path + read
   back 382; screen vs `ref/e_picker.png`), E/load (382 + 383 read back as sent), E/bypass, E/knob, E/listen_clear
   (screen: On, then ACTION page 2 Clear Listen: Off + "Key Listen Off"), E/touch_assign (FS2 long; SKIP outside
   Stomp mode), E/restore (always: the preset that was on). Tests: 24 (a simulated unit; fixture
   `tests/data/floor_ce1_empty_editbuf.bin` = CE1's edit buffer of an empty preset).
   - run `checks/re1`: 13 PASS, 2 FAIL (knob: the check expected symmetric steps; touch: see above), fixed.
   - run `checks/re2` (`--suite RE`): **12 PASS, 1 SKIP (touch)**, exit 0, about 1 min; unit back on 01A.
     `e_picker.png` copied to `checks/ref-ce1/`.

   - Owner 2026-12-18: FS1 / FS7 are bank up / down; Global Settings -> Footswitches -> Stomp Mode = 10 switches.
     Looked (Menu, knob 6 press = Global Settings, joystick right / "joy_up" / left to Footswitches; nothing
     changed): **Stomp Mode Switches already 10 Switches**, Stomp Select Touch, Preset Mode Switches 8 Presets,
     Snapshot Mode Switches Auto Return, Up/Down Switches Banks, Swap Up/Down Off. So the touches failing points to
     the unit being in **Preset mode** (FS1 / FS7 banks there), not Stomp mode. Screens `~/floor-ce/checks/gs`.
   - In Global Settings the joystick turn does nothing, right / left move between icons, and key 9 (floor_input's
     `joy_up`) moved **down** a row; key 8 (`joy_down`) changed the knob page. The names were swapped (owner
     confirmed 2026-12-18): now `joy_up` = 8, `joy_down` = 9.

   - Owner 2026-12-18: "Switch to Stomp mode for the check and back. Joystick up/down is swapped (confirmed)."
     Explored (`checks/e3`): **FS6 toggles Preset <-> Stomp mode** (Preset Mode Switches = 8 Presets); 0x17's answer
     doesn't change with it and nothing on screen names the mode, but in Stomp mode a long FS2 touch opens Bypass
     Assign ("Assign footswitch to bypass selected block?", Cancel / OK) and HOME closes it, while in Preset mode the
     touch does nothing. E/touch_assign now: touch first (already Stomp: no FS6); else FS6 (forced, this check only),
     touch, HOME, FS6 again, and the touch must be inert again (mode back). If the run breaks between the two
     FS6 presses, E/restore probes with the touch and presses FS6 only when it finds Stomp mode.
     `floor_input`: `joy_up` = 8, `joy_down` = 9 now.
   - run `checks/re3` (`--suite RE`): **14 / 14 PASS**, exit 0; picker 0.00 % from the reference; unit back on 01A,
     Preset mode. Tests: 30 in test_unit_check.py (49 with test_floor_input.py).

   - Owner 2026-12-18: "Go ahead with the pedal sweep and exclusive Listen checks. The long-touch bypass assign time
     window is very short." Explored (`checks/w`, `checks/e4`):
     - **Wah** from the picker: category 10 from None (Wah) -> Mono -> first = **Vox V846, model 272, kind 1, values
       [Position, Mix, Level] = [0.0, 1.0, 4.0]**, off (toe), Position shown "[0%]": the picker assigns EXP 1 to it.
       EXP 1 127 -> Position 1.0 (screen "[100%]"), 64 -> 0.504, 0 -> 0.0: **the pedal reads back** in the edit buffer.
     - **Exclusive Listen**: slot 1 On, slot 2 (Stereo) On ("Key Listen On" reminder), back on slot 1: Off. Selecting a
       block shows knob page 1. The Stereo model's title has the stereo icon.
   - New: **E/exclusive** (screen: knob 3 of slot 1 Off -> On, slot 2 Off -> On, slot 1 Off again; Clear Listen
     after), **E/pedal** (Wah from the picker, EXP 1 127 / 64 / 0 read back), **E/touch_assign** takes the screen
     **while the switch is still touched** and once after the release (`Unit.touch_held`), so a short Bypass Assign
     window is not missed (also in E/restore's probe).
   - run `checks/re4` (`--suite RE`): **16 / 16 PASS**, exit 0. Tests: 33 in test_unit_check.py (52 with
     test_floor_input.py). Fretwire's service was found stopped before the run (left stopped by the Wah exploration):
     started again.

   - **Path 2** (owner 2026-12-18: "Can we not find out how Fretwire adds blocks to path 2A?"). Fretwire
     (`~/Code/fretwire`, crates/fretwire-protocol `edit::add_block`, `lib.rs`, docs/helix-floor.md): path 2 is the
     preset's **key 1 -> 22**, the same 20-entry list as key 0 -> 22; HX Edit's edit commands address a block by one
     **wire slot = dsp * 20 + index** (path 1A slot 1 = 1, path 2A slot 1 = 21), checked by Fretwire on a Floor
     capture. **Add block = editor command 39** `{98: slot, 99: {19: 6, 20: {24: {23: false, 25: model, 26: -1},
     9: 1, 10: true}}}` on the same envelope hx_ctl uses; the unit fills in the model's defaults itself and answers
     with the new block. Tried on CE1 (`checks/e5`): Hard Gate Key at 21 -> key 1 -> 22 entry 1 = 382 with the
     picker's defaults; on screen on the second row.
   - Owner 2026-12-18: the usual routing is **path 1 output -> Path 2A, path 2 input None**; an empty preset has
     path 2's input None and nothing routed to it, so path 2 gets no audio (suite A must set path 1's output;
     Fretwire knows that command too: `output_type` 2 = Path 2A).
   - **E/load now uses command 39** (`Unit.add_block`, `wire_slot`) on a preset emptied on both paths (no more
     blocks written into the preset blob on the unit). **E/path2**: command 39 at slot 21; HOME, right, left, joystick
     **down** selects it (the Bypass key toggles key 1 -> 22's block); Key Listen On there; joystick **up**, path 1's
     On; back down: path 2 reads Off (exclusive across the DSPs); Clear Listen; up again.
   - Run `checks/re5`: E/pedal FAILED (the Wah went onto path 2A: the selection was still there, the check read
     path 1 only). Fixed: E/path2 ends on path 1, E/pedal presses up first and finds the Wah on either path. Run
     `checks/re6`: **17 / 17 PASS**; the Wah still landed on **path 2A** (after the emptying preset write, joystick up
     didn't bring the selection to path 1: open, harmless for the check). Tests: 37 in test_unit_check.py (56 with
     test_floor_input.py).

   - Owner 2026-12-18: "Go ahead with the amp key and Key list label checks." Explored (`checks/a`, `checks/e6`):
     picker Amp = category 12 (-> Guitar / Bass / NAM); Guitar's first two: **Hiwatt DR103 = 44, Supro S6616 = 35**,
     type 17. Command 39 with Fretwire's fixed `9: 1` still gives type 17 for amps (the unit sets it). **The Amp key
     cycles the amp blocks** (slot 1 -> 2 -> 1 -> 2 with two amps). **Key knob: 4 counts per entry** (the first step
     took 2).
   - **E/amp**: amps added (command 39) to path 1A slots 3, 4; three Amp presses select 3 -> 4 -> 3 (the selected
     block found by the Bypass key, `selected_slot`). **E/key_labels**: Hard Gate Key in slot 1 (joystick left until
     selected), Key stepped +4 counts per entry with each step read back (0..19, **exactly 20 entries** required), a
     strip of knob 6's value per entry plus page 2's knob names, compared to `ref/e_key_labels.png` **entry by
     entry** (one wrong label is only ~1.4 % of the whole strip: a whole-strip threshold missed it in a test).
   - Run `checks/re7`: 19 / 19 PASS, key_labels without a reference; the strip checked by eye against SIDECHAIN.md's
     table (Self, Guitar, Aux, Mic, Return 1..4, Digital L, Digital R, USB 1..8, Variax, Variax Mags; page 2 Low Cut,
     High Cut, Key Listen): **identical**, copied to `checks/ref-ce1/`.
   - Run `checks/e8` (E alone): key_labels PASS against the reference, but **E/listen_clear FAILED**: knob 3 +4 left
     Key Listen Off (no reminder on the ACTION page). The encoder keeps part-steps between turns (the unit stays on
     across runs), so a fixed +4 can fall short. Fix: `listen_on` turns knob 3 by 2 counts until the screen changes
     (max 16 counts); used by listen_clear, exclusive and path2. Test with a lost first turn added.
   - Runs `checks/re9` (R + E) **19 / 19 PASS** and `checks/re10` (E) **13 / 13 PASS**. Tests: 41 in
     test_unit_check.py (60 with test_floor_input.py).

   - Owner 2026-12-18: CE1 has **Real Gear Names** (most amps / effects renamed; inputs / outputs unchanged), names
     from helixhelp.com/models; the list is `helix-floor/names/real_names.csv` (internal, Floor name, real name; 534
     rows). Doesn't matter to the checks: they go by model number and picker position; the reference screens hold
     only unrenamed names (Dynamics / Sidechain / Hard Gate, the Key list = inputs). Stock / real names noted at the
     constants: 44 WhoWatt 100 / Hiwatt DR103, 35 Soup Pro / Supro S6616, 272 UK Wah 846 / Vox V846. If a stock-names
     build ever orders the picker differently, the read-back's model number fails the check (never a false PASS).
   - **E/dsp_meter** (owner: "go ahead with the dsp meter checks"): the P1 / P2 bars (insides x 601..648 and
     687..734, y 25..32; lit columns counted, any colour). On a preset emptied on both paths: 0 / 0; an amp (44) on
     path 1A: P1 only; the same amp on path 2A: P2 about as much (within 2 px), P1 unchanged; a second amp (35) on
     path 1: more of P1, P2 unchanged. CE1: Hard Gate Key 1 px, both gates 3 px, one amp 16 px, two amps 26 px.
   - Run `checks/re11`: dsp_meter FAILED with P2 1 px on the empty preset: my P2 range held the box's left border
     (box x 686..735, not 685..734). Fixed; run `checks/re12`: **20 / 20 PASS** (dsp_meter: 0/0, 16/0, 16/16, 26/16).
     Tests: 42 in test_unit_check.py (61 with test_floor_input.py).

   - Owner 2026-12-18: "Add the toe switch check. There's a scribble strip above the expression pedal that shows
     exp1/exp2 selection." The mirror holds only the main screen (not the scribble strips), but the picker's Wah
     follows the toe switch: explored (`checks/e7`): Wah off -> toe -> on -> off -> on; EXP 1 still moves Position,
     EXP 2 doesn't. (That session pressed the toe 3 times, then loaded 01A: owner asked to look at the strip.)
   - **E/toe**: E/pedal's Wah (fact `wah`), toe pressed **twice**: on/off must flip, then flip back, so the pedal
     selection ends as it began. A camera shot of the strip can join it later. Run `checks/re13`: **21 / 21 PASS**
     (Wah off -> on -> off: EXP 2 -> 1 -> 2). Tests: 44 in test_unit_check.py (63 with test_floor_input.py).

   Suite E covers the inventory's rows 5–15 and 22 now (row 15's save / reload stays by hand: the runner never
   saves).

   Original plan: scratch preset (last of the last setlist) loaded, its edit buffer replaced by a test preset built with
   `hx_ctl.set_model` (Hard Gate Key 382 / Hard Gate Key Stereo 383, Key and cuts set, a Wah for the pedal); checks 5–15;
   the original preset reloaded at the end. Nothing saved unless a check needs it (then only the scratch slot).
4. **Suite A**: when the Wing is wired. A channel map file (`wing_map.json`: which Wing input hears which Floor
   output, which Wing output feeds which Floor input), tones and level measures; stops `pipedald` for the run.
   Checks 16–20.
5. **Suite P**: when the Shelly 1 is here. Relay off / on, wait for the unit on USB, suite R again; check 21.
6. **Optional**: `pi_run.sh flash` runs suite R by itself after the unit is back (owner decides).

## Safety rules (all suites)

- Suite R writes nothing. Suite E writes only the edit buffer (and, if ever, only the scratch preset slots).
- Every suite records the current preset and settings first and puts them back at the end.
- `floor_input`'s guards stay on: save, mode (FS6) and the preset knob are refused.
- Never runs during a flash (the flasher's lock); never touches setting writes except the ones a check names.

## Controls check over USB (`auto/control_check.py`, 2026-12-20)

The set-up and the reading back go over USB; only the controls under test are emulated (`emulated`) or used for real
(`foot`). On CE1, from the Pi: `emulated` passed in about 40 s (10 switches 24 s, EXP 1 / EXP 2 5 s, toe 1 s), without
screenshots. `foot` passed on CE1 the same day (owner): the 10 switches, pedal + toe swap, MODE, TAP. What the session showed (all on CE1):

- The Floor reports on the notify stream: 39 block selected (touch), 41 switch number (0-based) + state, 49 bypass,
  30 parameter, 22 setting. Adding 10 blocks (39) took 0.7 s, assigning 10 switches (56) 0.1 s.
- An unassigned switch (FS4, FS9 touched and pressed in Stomp mode) reports nothing and changes nothing. Nor does a
  touch when its block is already selected, so the check first selects path 1's input (78, slot 0).
- Setting 21 is the footswitch mode: 0 Stomp, 1 Preset. No need to probe it by touch any more (E/touch_assign does).
- A parameter put on EXP 1 or 2 (37, source 1 or 2) also puts its block's bypass on the toe switch (switch 12).
- An emulated pedal event moves the EXP it names whatever the toe switch selected: the swap needs a real foot.
- FS6 (MODE) reports setting 21 at each change. FS12 (TAP) reports the tempo in use (16, float) at every press after
  the first: presses 0.66 s apart gave 91.0 BPM, 0.96 s apart 62.5; the stored global tempo (15) didn't move with
  Tempo Select = Per Preset. Reloading the preset puts the tempo back. With Tempo Select = Global TAP is a SKIP.
- Not covered: the touch of FS6 and FS12 (FS12's reports nothing), and their long presses.

## Suite E over USB (2026-12-22)

Owner 2026-12-20 / 22: the set-up goes over USB, only the control under test is emulated, the general checks use stock
blocks, and a check whose feature a build lacks is a SKIP, so the checks also run on other people's builds (first:
the build tags build). What changed in `unit_check.py`:

- Each check sets up its own preset on the scratch preset as HX Edit does: emptied, blocks added (39), one selected
  (78), switches and pedals assigned (56 / 37). Results come from the edit buffer and the notifications (39 selected,
  49 bypass, 30 parameter, 22 setting), the screen only for the picker, the meter, Key Listen and Bypass Assign.
- General checks (stock Gain 260, amps 44 / 35, UK Wah 272): bypass, knob, path2 (joystick down / up), amp, picker
  (Wah -> Mono, first; reference `e_picker_wah.png`), dsp_meter; and control_check's emulated checks: switches, mode,
  tap, pedal, toe. E/touch_assign switches to Stomp mode by setting 21 (no probing by touch any more).
- Feature checks: E/hgk_picker looks for Hard Gate Key in the model list (Dynamics -> Sidechain); only when it is there
  do hgk_load, listen_clear, exclusive, listen_path2 and key_labels run (command 39 never gets a model the build may
  not have: an odd add-block once crashed a POD Go, Fretwire). E/dsp_meter looks for the P1 / P2 boxes' edges; E/pedal
  SKIPs when an emulated EXP moves nothing (classes 5..7 of 0x51 only get the reply without `NAM_INPUT_EXT`, upstream
  too). `--expect hgk,exp,meter` makes a missing feature a FAIL (for our own builds); the report lists what was found.
- R/settings: 120 may hold upstream's settings pack word (bits 30..27 = 0xA, upstream `settings.py`): a PASS, noted.
- E/restore: the toe switch, the footswitch mode and the preset, through control_check's Rig.

Learned on CE1 (scripts in `auto/explore/`):

- f4: op 78 selects (and reports 39); the Bypass key and knob 1 act on that block (Gain +4 counts: 0.0 -> 5.4 dB).
  Joystick down / up / right / left and the Amp key report the block they select (Amp: 3 -> 4 -> 3).
- f5: the unit's **Stomp Mode Switches is 8 Switches** now (setting 19 false; 10 on 2026-12-18 and 20, cause not
  known). Then FS1 / FS7 are Bank Up / Down in Stomp mode too: E/switches pressed FS1 twice and FS2 then loaded
  setlist 7 02A (`checks/re14`, `re15`: ERROR, nothing saved). The check now reads 19 and Stomp Select (17) and never
  changes them: with 8 switches it uses FS2-5 / FS8-11 and leaves FS1 / FS7 alone; without Touch it skips the touch.
- The picker adds the model where the selection is. Joystick up from path 1 went to path 2, so the Wah and Hard Gate
  Key both landed on path 2A slot 1; the picker checks look on both paths.

Run `checks/re16` (`run --suite RE --expect-tag CE1 --expect hgk,exp,meter --ref checks/ref-ce1`): **26 / 26 PASS**,
272 s (key_labels 56 s, the Listen checks 23..26 s each), unit back on setlist 2 04D in Preset mode. Not yet run on a
build without the features (the build tags build is next).
