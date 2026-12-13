# Headphones Monitor test build 1 (hx-unbound-floor, `NAM_PHONES_MENU=1`)

Status: **built 2026-12-11; flashed 2026-12-11 from the Pi (`pi_run.sh`, 5,740 steps OK, 17.7 min, unit back as P21; frame log `captures/flasher-20261211-054305-flash.log` on the Pi). **All unit checks PASSED 2026-12-11 (owner).** Feature doc: [PHONES_MONITOR.md](PHONES_MONITOR.md).

**Before installing this or any other firmware: set Headphones Monitor back to 1, 2 or 3.** Values 4..7 exist only
in builds with `NAM_PHONES_MENU=1`.

## Builds

Both are built with `helix-floor/floor/build_floor2.py` on stock 3.80.0 (MD5 `805caa03…`), Python
`helix-floor-nam-lite/.venv`, `HX_FLOOR_HXF` = the stock file. The mix is the builder page's `BASE_ENV` + Pedal (P) +
Meter (M) toggles + `NAM_DSP_OPT=1`, without `NAM_TABLES_SDRAM`:

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 NAM_FOCUS_VIEW=1 NAM_EMMC_ART=1 \
NAM_DSP_OPT=1 [NAM_PHONES_MENU=1] python helix-floor/floor/build_floor2.py <stock .hxf> -o <outside the repo>
```

| Build | `NAM_PHONES_MENU` | File | MD5 |
|---|---|---|---|
| **Test** | 1 | `Helix_Floor_PM_DSPOPT_PHONES.hxf` | `c6105927da4461f29ec59df36a51b1bc` |
| **Recovery** | unset | `Helix_Floor_PM_DSPOPT_RECOVERY.hxf` | `0dd606f32accc41919a1359df54a8a59` |

- The test build's MD5 matches the offline port check (`c6105927…`).
- The recovery build is byte-identical to the same mix built from a clean `git archive HEAD` (commit `9a20bfc`,
  without the port). So with the flag off, the port changes nothing.
- Neither build has a tag: this repo's `build_floor2.py` has no `--tag`.

Checks that passed in the test build's log:
- `test_phones_menu.py`: `phones-menu: PASS` (12 map nodes, truth table 1..7, Entry 4 record `0x81bcc`, a second
  application refused).
- `stage_phones_menu`: 243 members, 49 root ports, 201 -> port 48, truth table 1..7 OK; `phonesSelect` max 3 -> 7.
- The names are written to `0x2807bd20` and the literal `0x28095260` points there.
- SHARC relocation checks OK; `l6ia_verify` ALL OK; `test_arm_guards.py` and `test_ir_title.py` PASS; DSP_OPT 24
  groups applied.
- Partitions: Entry 5 is 14.85 of 16.25 MB.
- No KernelCheck: `NAM_DIAG=1` in `BASE_ENV` skips it, as in every builder page build.

Other checks:
- `pytest tests/test_floor_phones_menu.py` with `HX_FLOOR_HXF` set: 10 passed.
- `helix-floor/scripts/firmware_map.py check`: OK.

## What changed (test build vs. recovery build)

Only the Headphones Monitor feature (one feature):

- **Entry 0:** a 160 B name list for values 1..7 in seg2's unused Entry 2 copy (`0x2807bd20`). One literal in the
  value formatter (`0x28095260`) now points at it. No ARM code changes.
- **Entry 4:** the `phonesSelect` maximum goes from 3 to 7.
- **Entry 5:**
  - DSP1's system graph gets members 197..201: Return 3/4 receive and a write into headphone bus 10 on the new
    root port 48. The headphone group moves to 238..242, for 243 members (the cap is 245).
  - `HD2_AppDSP1`'s map gets 12 nodes that compute ports 36 / 39 / 42 / 45 / 48 from values 1..7.

The DSP and model-database part is the same stage that **passed on this unit on 2026-11-16** (helix-floor-nam-lite,
`--phones-menu`). The new part is where the names live: here the Entry 2 copy, there the seg0 cave.

## On the unit (the owner installs)

Before you start:
- Set Headphones Monitor to 1..3 on the installed build.
- Back up your presets.
- Turn the headphone level to minimum.

1. **Boot:** it boots to the normal screen, and the NAM / meter features work as on the last builder page build.
2. **Menu:** Global Settings > Ins/Outs > Headphones Monitor lists 7 values with their names:
   - Multi
   - 1/4"
   - XLR
   - Multi+Ret 3/4
   - 1/4"+Ret 3/4
   - XLR+Ret 3/4
   - Return 3/4

   Garbled or empty names point at the name list.
3. **Values 1..3:** as stock, with no Return 3/4 in the headphones.
4. **Values 4..6:** the stock source plus Return 3/4 (Return 3 left, Return 4 right).
5. **Value 7:** Return 3/4 only. USB playback is not heard here, and that is expected.
6. **Tuner on with 4..7:** the return stays audible.
7. **Power cycle:** the chosen value is kept.
8. **General:** USB playback, Master Volume, FX loops on Return 3/4 and DSP load all as before. Check DSP B on the
   meter with 1..3 and with 4..7.
9. **Before installing anything else:** set Headphones Monitor back to 1..3.

| Result | Means | Next |
|---|---|---|
| All steps pass | The port works on the unit, names in the Entry 2 copy included | Owner decides: README / builder page toggle (port plan decisions 4 / 5), commit |
| Boots, names wrong, sound right | Entry 0 name list / literal | Read back `0x2807bd20` in the built image; bisect names vs. DSP |
| Sound wrong, names right | Entries 4 / 5 differ from the source build in this mix | Compare against the source's stage output on this mix |
| Doesn't boot / -33 | Unexpected (the graph is 243 of 245, as in the source) | Recovery build, then bisect Entry 0 vs. Entries 4 / 5 |

## Risk

**Low.**
- The DSP / database part is unchanged from a stage that passed on this unit, and the graph stays under the 245
  cap.
- The new part is data only: 160 B in a region no code reads, read by stock code through one changed literal.
- It is the first unit run of this repo's mix (P + M + DSP_OPT) with the feature. DSP1's PM heap has no margin (as in
  the source); the stage asserts it fits.

## Recovery

- Install `Helix_Floor_PM_DSPOPT_RECOVERY.hxf` (MD5 `0dd606f3…`): the same mix without the feature, identical to
  HEAD.
- If the unit doesn't boot: hold footswitches **6 + 12** at power-on (update mode), then use Line 6 Updater in
  Offline Mode with the recovery build or stock 3.80.0.
- Headphones Monitor isn't carried over an install (stock resets it). Still, set it back to 1..3 before installing.

**Before installing other firmware: Headphones Monitor back to 1..3.**
