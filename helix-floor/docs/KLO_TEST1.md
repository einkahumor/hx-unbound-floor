# KLO1: Key Listen Output (`NAM_KEY_LISTEN_OUT=1`)

**Broken wahs in this build:** `LISTEN_FIX_2026-12-25.md`. The addresses below are from before the fix.

Status: **built 2026-12-14; flashed 2026-12-14 22:21–22:39 from the Pi (Claude, at the owner's request): all 5742 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261214-222108-flash.log` on the Pi. PASSED on the unit 2026-12-15 (owner: "All pass", all 12 steps).** Tag: `KLO1` (code KLO = Sidechain Key Listen Output; [SIDECHAIN.md](SIDECHAIN.md)).

## Build

KL1's command plus `NAM_KEY_LISTEN_OUT=1` and `--tag KLO1`, built from the SC1 tree (worktree `hx-unbound-floor-sc1`)
with `floor-sidechain` f460cb9 merged in as local merge commit a1f235c.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_KLO_KLO1.hxf --tag KLO1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_KLO_KLO1.hxf` | `06a8e37ff832713899d36741000fd385` | `build_klo1.log` |
| **Recovery** | KL1 `Helix_Floor_KL_KL1.hxf` (passed 2026-12-14) | `26d36afc9d02577ac66c0050c65a3dfb` | `build_kl1.log` |

Checks that passed (log and offline):
- **Sidechain stage:** ListenWrite `0x20f` word for word as KL1's; ListenOut `0x105` + its control: 70 instructions
  at `0x8ea06` (of 72 before `0x104`'s code, which stays stock); rows `0x200590`, `0x200598` (1 DM word). Simulator
  PASS, 407 cases: each output read with each Listen Output value, flags all / part / none / at the 0.5 edge, the
  phones' hand-over of DSP0's feed from the link frame, two blocks in a row with ListenWrite, the control; M / L
  registers dirty; at most 303 instructions a call. It catches 7 kinds of broken code (tests).
- **stage_main:** Key Listen guards and hooks after segment 1 at `0x1008c298..0x1008cb94` (2300 B, before Look A's
  header `0x1008cd00`): hooks L / F 272 B at `0x1008c8f4`, W / B 400 B at `0x1008ca04`; read back.
- **Hook tests** (capstone, the stock ARM code): Key Listen Output (L / F) 61 cases, routing (W / B) 104 cases:
  PASS. The 10 guard tests as KL1: PASS.
- **`--graphs`** (after Headphones Monitor): DSP1 member 238 (headphones) and members 123, 145, 167, 182 (1/4", XLR,
  Digital L / R) → ListenOut; HD2_AppDSP1 blob 2 31935 → 33253 words, slot 55 → pid 2 of the four; Entry 4
  `keyListenOutput` int 1..4 default 1; hook W's string index written. `l6ia_verify` ALL OK again after it;
  `stage_sidechain.py --check` PASS on the finished image.
- **The rest as in KL1:** `phones-menu: PASS`; tag `'Firmware' -> 'KLO1'`; `l6ia_verify` ALL OK; DSP_OPT; splash.
- **model_blob:** no stock-rule breaks; all 863 stock-layout blobs round-trip (blob 2 too now); 863..866 skipped (NAM).
- **Against KL1:** Entries 0, 2, 4, 5 differ, nothing else. Entry 2 +96 B (ListenOut). Entry 5: Blob 0 (same
  size; only DSP1 members 123, 145, 167, 182: type `0x261a` → `0x105`, init lists unchanged) and blob 2. Entry 4:
  HD2_AppDSP1 57 → 58 parameters. Entry 0: the cave after segment 1 +672 B, and the sites `0x2814ea2c` (L),
  `0x280941c8` (F), `0x2814f448` (W), `0x28151320` (B), the label row of ID 120, the Ins/Outs page table and the tag.
- **Flag off:** the new code builds KL byte-identical to the KL1 code (stages 3, 4 and `--graphs`).
- **Tests:** 240 passed, 26 skipped (`HX_FLOOR_HXF` set); build tree 86 passed.

## What changed (vs. KL1)

One feature: **Key Listen Output**, a new Global Setting (Ins/Outs, page 3, knob 5). It picks where Key Listen
plays the key besides the headphones:

| Value | Key Listen plays on |
|---|---|
| Phones (default) | the headphones only (as KL1) |
| Phones + 1/4" | the headphones and the 1/4" outputs |
| Phones + XLR | the headphones and the XLR outputs |
| Phones + Digital | the headphones and the Digital outputs (left and right) |

With every Listen Off, all outputs play the mix whatever the setting says. DSP cost unchanged (205); Hard Gate
Key's knobs and KL1's guards are unchanged.

- **Setting ID 120**, not nam-lite GK33's 118: Look A owns 118 / 119 on main. 120 is also in open PR #38's
  unassigned pool; the map records that as a known clash.
- **Ins/Outs page layout (as GK33):** Key Listen Output takes page 3 knob 5, so the settings after it move one
  knob later: Digital Output → page 3 knob 6, the next one → page 4 knob 1, Sample Rate → page 4 knob 2.

## Risk

**Medium.** GK33's design passed on the unit in nam-lite (2026-12-06). What is new here:
- **ListenOut** reads DSP0's part from the link frame (KL1's way, passed), combined with GK33's output routing.
- **Hook F** is entered after the value-text function's push (`0x280941c8`), behind the DSP meter's trampoline at
  `0x280941c0`. It runs whenever Global Settings shows a value. A fault would show as wrong text or a freeze in
  Global Settings; the hook tests run the other IDs (the meter's 74 / 122 too) through to the stock code.
- **Hook B** runs once at boot: a fault there means no boot.
- **ID 120** (stock limits bool, default 1): a unit that never wrote it reads 1 = Phones.

**Recovery:** KL1 (or KF1 / DM1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in
Offline Mode.

## Unit checks

Headphones on; guitar in **Guitar In**; something on the 1/4" and XLR outputs that you can hear (Digital only if
you can monitor it). Start with Headphones Monitor at its normal value (1..3).

1. Boots; boot screen and Global Settings show `KLO1`. Wait 15 s: **no** "Key Listen On" warning. Phones, 1/4" and
   XLR play the mix. DSP meter, Headphones Monitor 4..7 and names work as before.
2. Global Settings → Ins/Outs, page 3, knob 5: **Key Listen Output** reads **Phones**. Turn it through **Phones**,
   **Phones + 1/4"**, **Phones + XLR**, **Phones + Digital**: names in full, nothing overlapping.
   Digital Output (page 3 knob 6), page 4 knob 1 and Sample Rate (page 4 knob 2) keep their values and still work.
3. **Phones:** Hard Gate Key on path 1, Key = Guitar, Key Listen On → the headphones play the key; 1/4" and XLR
   play the mix (as KL1). Listen Off.
4. **Phones + 1/4":** Listen On → headphones and 1/4" = the key, XLR = the mix. Listen Off → all back to the mix
   at once.
5. **Phones + XLR:** Listen On → headphones and XLR = the key, 1/4" = the mix. Listen Off.
6. **Phones + Digital** (only if you can hear the digital out): Listen On → digital L and R = the key; 1/4", XLR =
   the mix. Listen Off.
7. Path 2 (DSP1): Hard Gate Key there, Phones + XLR, Listen On → headphones and XLR = the key.
8. With Listen On, change the setting (XLR → Phones): XLR back to the mix at once.
9. Set **Phones + XLR**, power-cycle: the setting reads Phones + XLR; Listen On → XLR and headphones = the key
   without touching the setting.
10. Other Global Settings: the DSP meter's settings (Preferences page 2) keep their values and work; a Headphones
    Monitor change (4..7) keeps the routing.
11. KL1 quick check: exclusive Listen, a saved preset loads Listen Off, Clear Listen, the warning.
12. Set **Key Listen Output back to Phones**.

| Result | Means | Next |
|---|---|---|
| All pass | Key Listen Output works | next step on the owner's word |
| No boot / freeze at boot | hook B, or a system graph | KL1 (footswitches 6 + 12); bisect: ARM hooks only vs. DSP only |
| Global Settings freezes, or another setting shows wrong text | hook F | KL1; report which setting |
| A number instead of a name | hook F didn't match | report |
| The key on an output set to Phones, or with Listen Off | ListenOut's value or flag check | **KL1 at once**; report which output |
| No sound / noise on an output (Listen Off) | ListenOut on that output's read | **KL1 at once**; report which output |
| After a power-cycle the key plays on the phones only | hook B (or W) | report |

Before installing other firmware: Headphones Monitor back to 1..3, **Key Listen Output back to Phones**.
