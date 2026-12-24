# HPD1: Headphones Monitor + Digital In (`NAM_PHONES_DIGITAL=1`)

Status: **built 2026-12-15; flashed 2026-12-15 02:36–02:54 from the Pi (Claude, owner asked: "if there aren't any issues, go ahead and build it ... flash it"): all 5742 steps answered, 17.7 min, unit back as P21; log `captures/flasher-20261215-023608-flash.log` on the Pi. **Recorded as passed on the unit 2026-12-15 (owner: "All Pass"), but Digital In was not checked** (owner, 2026-12-24: "I never checked the digital input on hpd1"): steps 4 to 7 and 9 need a signal on S/PDIF In, so they are open. Owner's follow-up, not an HPD fault: rename labels in Hard Gate Key (Sidechain): the filter knobs "Key Low Cut" / "Key High Cut" → "Low Cut" / "High Cut", and the Key sources "S/PDIF L" / "S/PDIF R" → "Digital". HPD1 is the new known-good build.** Tag: `HPD1` (code HPD = Headphones Monitor Digital In;
[PHONES_DIGITAL_PLAN.md](PHONES_DIGITAL_PLAN.md)).

## Build

KLO1's command plus `NAM_PHONES_DIGITAL=1` and `--tag HPD1`, built in the KLO1 tree (worktree
`hx-unbound-floor-sc1`) with `floor-phones-monitor` 95e9c43 merged in (local merge commits c757b61, 3a51162).

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_HPD_HPD1.hxf --tag HPD1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_HPD_HPD1.hxf` | `8cebfc5e9e1afc3d5ebc916dd055a55d` | `build_hpd1.log` |
| **Recovery** | KLO1 `Helix_Floor_KLO_KLO1.hxf` (passed 2026-12-15) | `06a8e37ff832713899d36741000fd385` | `build_klo1.log` |

The first build attempt stopped at the Sidechain stage's blob 2 check (`model_blob.stock_rules`): the two new
root-port defaults shared one value array, which no stock blob does. Fixed in 95e9c43 (one array each; the stage's
own `verify` and a test now check it); flag off unchanged.

Checks that passed (log and offline):
- **Log vs. KLO1:** only the expected lines differ: the 12 names at `0x2807bcd0`; `phones-menu: PASS` with 24 map
  nodes and truth table 1..11; root ports 50, 199 / 200 = Digital In ch 34 / 35 → port 49; phonesSelect max 11;
  Entry 5 sizes; `--graphs` blob 2 32148 → 33466 words (Key Listen Output's step on the new map); the tag. KernelCheck,
  simulator, guard and hook tests, `l6ia_verify` ALL OK (twice), `stage_sidechain.py --check` PASS as in KLO1.
- **model_blob:** no stock-rule breaks; 863 of 863 stock-layout blobs round-trip; 863..866 skipped (NAM).
- **Against KLO1:** Entries 0, 4, 5 differ, nothing else.
  - Entry 5, by content: DSP0's graph the same (only offsets moved). DSP1's: root ports 49 → 50; members 199 / 200
    init `{1, 26}` / `{1, 27}` → `{1, 34}` / `{1, 35}`, now bound to port 49; nothing else. Blob 2 (finished, after
    Key Listen Output's re-layout): truth table 1..11 as planned, 1..7 equal to KLO1's, port 49 on only for 8..11.
  - Entry 4: phonesSelect int max 7 → 11 (its stock record and the copy Key Listen Output made at the end).
  - Entry 0: the name list, the literal, the image CRC, the two tag strings.
- **Tests:** floor-phones-monitor full suite 280 passed, 8 skipped; build tree 110 passed (map, Headphones Monitor,
  Digital In, Sidechain, builder).

## What changed (vs. KLO1)

One feature: Headphones Monitor values **8..11**.

| Value | Name | Headphones hear |
|---|---|---|
| 8 | Multi+Digital In | 1/4" + XLR + digital outputs + Digital In |
| 9 | 1/4"+Digital In | 1/4" + Digital In |
| 10 | XLR+Digital In | XLR + Digital In |
| 11 | Digital In | Digital In only |

Values 1..7 unchanged. Return 3/4 or Digital In, never both. No new DSP members, no DSP code.

## Risk

**Low to medium.** Data and graph records only. New on the unit:
- a link receive with an enable binding (GK3's bound bus read worked; stock binds many types);
- 50 root ports on DSP1's graph (49 passed);
- Digital In on link channels 34 / 35 (SC1 proved 28 / 29 / 33 on DSP1; 34 / 35 not yet heard);
- names up to 16 characters (Return 3/4's were up to 13): the value field may cut them.

**Recovery:** KLO1 (or KL1 / DM1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in
Offline Mode.

## Unit checks

Headphones on, level low; an S/PDIF source at the Floor's sample rate in **S/PDIF In**; guitar in **Guitar In**.

1. Boots; boot screen and Global Settings show `HPD1`. DSP meter, Key Listen and Key Listen Output as on KLO1.
2. Ins/Outs → Headphones Monitor lists 1..11; names 8..11 readable (report if cut off).
3. Values 1..7 sound as before (4..7: Return 3/4 in the headphones).
4. **8..10:** the named outputs plus the S/PDIF source in the headphones; **11:** only the S/PDIF source. Left on
   left, right on right.
5. **11 with the S/PDIF source unplugged or stopped:** silence, no noise.
6. Switch 7 ↔ 11 while listening: the headphones change between Return 3/4 and Digital In at once.
7. Tuner on with 8..11: Digital In stays audible (as Return 3/4 does with 4..7).
8. Power-cycle on 11: the value is kept.
9. Cross-check: Hard Gate Key on path 2, Key = S/PDIF L: the gate opens on the S/PDIF signal.
10. USB playback, Master Volume, DSP meter (DSP B with 1..7 vs 8..11) as before.
11. Set **Headphones Monitor back to 1..3**.

| Result | Means | Next |
|---|---|---|
| **"All Pass" (2026-12-15, owner), Digital In not checked (owner, 2026-12-24)** | HPD1 runs; whether Digital In works is open | steps 4 to 7 and 9 with an S/PDIF source |
| All pass, with an S/PDIF source | Digital In works | next step on the owner's word |
| No boot | DSP1's graph (50 ports or the bound receives) | KLO1 (footswitches 6 + 12) |
| 8..11 silent, 1..7 fine | channels 34 / 35 not in DSP1's frame, or the S/PDIF clock | check the source's rate; report |
| 8..11 play Return 3/4 | 199 / 200 not enabled (binding) | report |
| 4..7 play Digital In, or Return 3/4 gone | 199 / 200 run while off | **KLO1**; report |
| A number or garbage for 8..11 | the name list | report |

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.
