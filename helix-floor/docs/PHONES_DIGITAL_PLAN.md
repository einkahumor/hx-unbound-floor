# Headphones Monitor + Digital In: plan (`NAM_PHONES_DIGITAL=1`)

Status: **approved by the owner 2026-12-15** (names 8..10 "...+Digital In"; either Return 3/4 or Digital In; the
owner has an S/PDIF source). Code done 2026-12-15 (below); unit build HPD1: [HPD_TEST1.md](HPD_TEST1.md).
Step 5 of the Gate key port plan (nam-lite `GATE_KEY_PORT_PLAN.md`, "Headphones Monitor + Digital In"), on
Headphones Monitor's own branch `floor-phones-monitor`. It does not depend on Sidechain, and Sidechain does not
depend on it.

## What you get

Headphones Monitor gets values 8..11. Values 1..7 stay as they are. New values are only ever appended:

| Value | Name | Headphones hear |
|---|---|---|
| 8 | Multi+Digital In | 1/4" + XLR + digital outputs + Digital In (as 4, but Digital In instead of Return 3/4) |
| 9 | 1/4"+Digital In | 1/4" + Digital In |
| 10 | XLR+Digital In | XLR + Digital In |
| 11 | Digital In | Digital In only |

Digital In = the S/PDIF input, left and right: link channels 34 and 35, the same channels as Key = S/PDIF L/R.
You get either Return 3/4 or Digital In in the headphones, never both at once.

## Design: no new members, no new DSP code

Today, DSP1 members 197 and 198 are only fillers (the same Return 3/4 receives as 199 and 200; PHONES_RET34_TEST2).
The new layout keeps 243 members:

| Member | Today | New |
|---|---|---|
| 197, 198 | receive ch 26 / 27 → b4 / b5 (filler) | the same, always on: Return 3/4 |
| 199, 200 | receive ch 26 / 27 → b4 / b5 | receive **ch 34 / 35** → b4 / b5, enabled by **new root port 49** |
| 201 | write b4 / b5 → bus 10, root port 48 | the same |

- Members 199 and 200 run after 197 and 198. When port 49 is on, Digital In overwrites Return 3/4 in b4 / b5.
  When it is off, they don't run and b4 / b5 keep Return 3/4.
- The binding is a copy of the one member 201 got for port 48 (stock pattern: 63 stock DSP1 members and four
  member types have one, including sub-graphs and plain primitives). No stock receive has one, so a bound receive
  is new. Because so many different types are bound, the enable is most likely handled per member by the graph
  runner, whatever the type. **Settled by a unit result** (2026-12-15, before building): nam-lite GK3 (passed
  2026-11-22) bound a mono bus read (`0x2618`, never bound in stock) to a root port in the gate block; Key = Self
  played as stock, so the switched-off read did not run, and Key = DI worked, so the on one did. The DSP code itself
  was not read for this.
- The root gets 50 ports (stock 48; Headphones Monitor 49, passed on the unit).
- In the parameter map (blob 2), more `==` / OR nodes of the same kinds:

| Port | On for values |
|---|---|
| 36 (1/4") | 1, 2, 4, 5, **8, 9** |
| 39 (XLR) | 1, 3, 4, 6, **8, 10** |
| 42 (digital outputs), 45 (headphone gains) | 1, 4, **8** |
| 48 (b4 / b5 → bus 10) | 4..7, **8..11** |
| **49 (Digital In receives)** | **8..11** |

- Entry 4: `phonesSelect`'s int max 7 → 11.
- Entry 0: the name list becomes 12 × 20 B. It still ends where the Entry 2 copy ends (`0x2807bdc0`), so it starts
  80 B earlier, at `0x2807bcd0`. The literal points there. Data only, read by stock code.

Already proven on the unit: SC1 Key = Guitar / Aux / Mic on path 2 receives link channels 29 / 33 / 28 on DSP1.
Stock DSP1 never receives those, so the DSP0 → DSP1 frame carries channels beyond the stock receives. 34 / 35 sit
between 33 and 36 (USB 1, stock-received), so they are almost certainly in it too, but not yet heard.

## Checks (each stops the build)

- Stock bytes and records checked by SHA-256 before use; values 1..7 must give exactly today's port writes (the
  truth table for 1..11), and 1..3 stock.
- Member types and order; 197..200's channels / buffers; 199 / 200 bound to port 49, 201 to 48; DSP1 DM / PM within
  the heaps (no member size changes, so the heap use stays as now); `sharc_blob0_check`; `l6ia_verify`.
- Flag off: every build byte-identical to today's. Flag on: only Entries 0, 4 and 5 differ from the same build
  without it.
- The emulator test names values 1..11 from the new list (also behind the DSP meter's trampoline).
- The mix with Sidechain + Key Listen Output (KLO1's mix): the Sidechain stage still runs on the changed blob 2 and
  its checks pass.

## Unit build

- **HPD1** = KLO1's mix + `NAM_PHONES_DIGITAL=1`, tag `HPD1` (new code HPD in BUILD_TAG.md). Built in the merge
  tree, as KLO1.
- Recovery: KLO1 (`06a8e37f`).
- Risk: **low to medium**. Data and graph records only, no DSP code. Unknowns: a receive with an enable binding;
  50 root ports; S/PDIF on channels 34 / 35.
- Before other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.

Unit checks (outline): boot; the menu lists 11 names; 1..7 as before; 8..11 with an S/PDIF source (left and right
on the correct sides; nothing when nothing is plugged in); switching 7 ↔ 11 live; tuner on; power-cycle keeps the
value; Key = S/PDIF L on path 2 opens the gate (the same channels, a cross-check); Key Listen and Listen Output as on
KLO1; DSP meter as before.

## Code (2026-12-15, floor-phones-monitor)

- `phones_menu_arm.py`: `NAM_PHONES_DIGITAL`, `names()` / `home()`, `HOME_DIG = 0x2807bcd0`; refuses the flag
  without `NAM_PHONES_MENU`.
- `stage_phones_menu.py`: `PORT_BITS` for 1..11 (asserted equal to today's for 1..7), `new_pmap_digital` (24 nodes:
  `==` 4..11, 14 ORs, writers of 48 / 49), `rebuild_blob2` with one init record per new port, 199 / 200 rebound
  (own connection records and init pairs `{1, 34}` / `{1, 35}` appended after the table), root ports 50. `verify`
  checks all four receives (channel, buffer, binding, the rest of the record = stock 58 / 59).
- `build_floor2.py`: needs `NAM_PHONES_MENU`; output name `_PHONESDIG`. `build_floor.py` / `build_staged.py` refuse it.
- Flag off: the stage's output is byte-identical to before (stock input, MD5 `8d8923fe`).
- `tests/test_floor_phones_digital.py` (12): names; the fake-image write; refusals; the stage on stock with
  `l6ia_verify`; 9 deliberate mistakes in the stage output, all refused by `verify`; Entry 0 with vs. without the
  flag differs only in the list, the literal and the CRC; the firmware's value-text code (unicorn) names 1..11.
- Firmware map: flag, `phones-names-digital` (`0x2807bcd0..0x2807bd20`), stage text; `tables-sdram-zone` now
  ends at `0x2807bcd0`. Full suite: 280 passed, 8 skipped (Stomp files, zig, arm gcc not here).

## Questions (answered 2026-12-15)

1. Values and names 8..11 as in the table above?
2. Either Return 3/4 or Digital In, not both, OK? (Both at once would need a 244th member: untested, cap 245.)
3. Can you feed the S/PDIF input (it has to run at the Floor's sample rate)? Without a source, 8..11 can only be
   checked for "no noise".
