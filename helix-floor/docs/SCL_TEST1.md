# SCL1: Hard Gate Key labels (Low Cut / High Cut, Digital L / R)

Status: **built 2026-12-15; flashed 2026-12-15 08:29–08:47 from the Pi (Claude, owner asked: "Approved, build SCL1 and flash it"): all 5742 steps answered, 17.7 min, unit back as P21; log `captures/flasher-20261215-082906-flash.log` on the Pi. **PASSED on the unit 2026-12-15** (owner: "All pass", all 7 steps). SCL1 is the new known-good build.** Tag: `SCL1` (code SCL = Sidechain labels; [SIDECHAIN.md](SIDECHAIN.md)).
Asked for by the owner on 2026-12-15 after HPD1 passed: "Filters should be Low Cut and High Cut, S/pdif should be
Digital". Approved the same day ("Approved, build SCL1 and flash it").

## Build

HPD1's command with `--tag SCL1`, built in the HPD1 tree (worktree `hx-unbound-floor-sc1`) with `floor-sidechain`
ee14287 merged in (local merge commit fcf8e7a). No new flag: the change is in `NAM_KEY_FILTERS` (labels) and
`NAM_SIDECHAIN` (Key list) themselves.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_SCL_SCL1.hxf --tag SCL1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_SCL_SCL1.hxf` | `5919e327439ac92fd28e32e1736d57a9` | `build_scl1.log` |
| **Recovery** | HPD1 `Helix_Floor_HPD_HPD1.hxf` (passed 2026-12-15) | `8cebfc5e9e1afc3d5ebc916dd055a55d` | `build_hpd1.log` |

Checks that passed (log and offline):
- **Log vs. HPD1:** only the expected lines differ: the key filters' log line, the tag, Entry 4 12 bytes shorter,
  keyListenOutput's string index 4278 → 4274 (four strings fewer). Every PASS / ALL OK line as in HPD1.
- **Against HPD1:** Entries 0 and 4 differ, nothing else (Entries 2 and 5, DSP code and graphs, identical).
  - Entry 0, four runs: the image CRC, the two tag strings, and hook W's string index (`0xb6` → `0xb2` at
    `0x23e5c`, = 4278 → 4274, written by `stage_sidechain.py --graphs`).
  - Entry 4, read back: Hard Gate Key's KeyLowCut = "Low Cut" (no short name), KeyHighCut = "High Cut" / short
    "Hi Cut" (the EQ block's own labels, unchanged); Key list 8 / 9 = "Digital L" / "Digital R".
- **Tests:** floor-sidechain full suite 240 passed, 26 skipped (with the regenerated FIRMWARE_MAP.md).

## What changed (vs. HPD1)

Labels only, in Hard Gate Key (Dynamics → Sidechain/Key):

| | HPD1 | SCL1 |
|---|---|---|
| knob 7 | Key Low Cut (short Key LoCut) | **Low Cut** |
| knob 8 | Key High Cut (short Key HiCut) | **High Cut** (short Hi Cut) |
| Key 8 / 9 | S/PDIF L / S/PDIF R | **Digital L / Digital R** |

The parameter names stored in presets (`KeyLowCut`, `KeyHighCut`) and the Key index stay, so presets keep their
cut values and Key source. Headphones Monitor (1..11) and Key Listen Output (1..4) as in HPD1.

## Risk

**Low.** Text in the model database and one string index the Key Listen Output hook already reads; no DSP code,
no graph change.

**Recovery:** HPD1 (or KLO1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline Mode.

## Unit checks

1. Boots; boot screen and Global Settings show `SCL1`.
2. Hard Gate Key: knobs 7 / 8 read **Low Cut** / **High Cut** (on a narrow field High Cut may show "Hi Cut").
3. Key list: entries after Return 4 read **Digital L**, **Digital R**; the rest unchanged.
4. A preset saved on HPD1 with Hard Gate Key keyed from S/PDIF L and cuts set: loads with Key = Digital L and the
   same Low Cut / High Cut values.
5. Key Listen Output still shows its four values (Phones, + 1/4", + XLR, + Digital) and routes as on KLO1 / HPD1.
6. Headphones Monitor 8..11 as on HPD1 (quick listen).
7. Set **Headphones Monitor back to 1..3** and **Key Listen Output back to Phones**.

| Result | Means | Next |
|---|---|---|
| **All pass (2026-12-15, owner)** | the labels are in | next step on the owner's word (HGS1 built) |
| Old labels | wrong file installed (check the tag) | report |
| Key Listen Output shows a number or a wrong name | hook W's string index | HPD1; report |
| Preset loses its cuts or source | the stored names (not expected: unchanged) | HPD1; report |

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.
