# KF1: Key Low Cut / Key High Cut on Hard Gate Key (`NAM_KEY_FILTERS=1`)

Status: **built 2026-12-14; flashed 2026-12-14 14:54–15:13 from the Pi (Claude, at the owner's request): all 5741 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261214-145440-flash.log` on the Pi. Unit checks: ALL PASSED 2026-12-14 (owner).** Tag: `KF1` (code KF = Sidechain key filters; [SIDECHAIN.md](SIDECHAIN.md)).

## Build

SC1's command plus `NAM_KEY_FILTERS=1` and `--tag KF1`, built from the SC1 tree (worktree `hx-unbound-floor-sc1`)
with `floor-sidechain` effb6b7 merged in as local merge commit 828d567.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_KF_KF1.hxf --tag KF1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_KF_KF1.hxf` | `74980515dc20c00389741d3f363a3c3f` | `build_kf1.log` |
| **Recovery** | SC1 `Helix_Floor_SC_SC1.hxf` (passed 2026-12-14) | `90e58f27e05cb50d78303c21a1e5b3ea` | `build_sc1.log` |

Checks that passed (log):
- **Sidechain stage:** as in SC1 (InputTap, simulator PASS, composite `0x6001cd`, model 867), plus the key filters:
  members 3 high-pass, 4 low-pass (`0x102`, buffer 1 → 1), core / Level / output → 5 / 6 / 7; knobs on slots 7, 8
  → pid 2; DSP cost 195.
- **stage_main:** Table 1 row (preset id 382, cost 195), Table 2 row (8 parameters), the folder; read-back passed.
- **The rest as in SC1:** `phones-menu: PASS`; tag `'Firmware' -> 'KF1'`; `l6ia_verify` ALL OK; guard tests PASS;
  DSP_OPT 24 groups; `stage_sidechain.py --check` PASS after DSP_OPT and the splash.
- **Against GK11** (nam-lite, passed on the unit 2026-11-24): the composite's members 0, 1 and 3..7, the filters'
  init records and the knobs' defaults are identical; only member 2 differs (InputTap for GK11's Peek).
- **Against SC1:** only Entries 0, 4, 5 differ. Entry 2 (DSP code) is identical.
  - Entry 0: 12 bytes (cost 140 → 195, Table 2 counts 6 → 8, the tag, the header).
  - Entry 5: Blob 0 +40 words (the two members), blob 867; no other blob or composite.

## What changed (vs. SC1)

One feature: **Key Low Cut** and **Key High Cut** on Hard Gate Key. They filter only the key signal (from any
Key source, Self too), never the audio. Ranges as the EQ "Low and High Cut" block: Low Cut 19.9 Hz (Off) .. 1 kHz,
High Cut 1 kHz .. 20.1 kHz (Off), 12 dB/oct. DSP cost 140 → 195.

## Risk

Low to medium. The filter recipe is GK11's, which passed on the unit; InputTap is SC1's, which passed. New: the two
together, and the knob names "Key Low Cut" / "Key High Cut" (GK11 showed "Low Cut" / "High Cut"). Presets saved on
SC1 with Hard Gate Key get the two new parameters at their defaults (Off).

**Recovery:** SC1 (or DM1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline Mode.
Before flashing other firmware, set Headphones Monitor back to 1..3.

## Unit checks (all passed 2026-12-14)

1. Boots; boot screen and Global Settings show `KF1`. DSP meter, Headphones Monitor 4..7 and names work as before.
2. Hard Gate Key has 8 knobs: Open, Close, Hold, Decay, Level, Key, **Key Low Cut**, **Key High Cut**. Both cuts
   default to Off. Stock Hard Gate is unchanged (5 knobs).
3. Both cuts at Off: the gate behaves as on SC1 (Key = Self and one other source).
4. **Key Low Cut** up (e.g. 500 Hz+): the gate reacts less to low notes / palm mutes / a kick on the key input.
5. **Key High Cut** down (e.g. 1–2 kHz): the gate reacts less to pick attack / hi-hats on the key input.
6. The cuts never change the tone of the audio passing through (only when the gate opens).
7. A preset saved on SC1 with Hard Gate Key loads, Key kept, cuts at Off. Save with cuts set, power-cycle,
   reload: the cut values are kept.
8. Key on path 2 (DSP1) with a cut set works as on path 1.
9. DSP meter: the block costs about as much as on SC1 (a little more at most).

| Result | Means | Next |
|---|---|---|
| All pass | key filters work with InputTap | KL (Key Listen with all guards) on the owner's word |
| Boot / browser trouble | the model record or the map | flash SC1; bisect (filters' tree only vs. knobs) as GK10 did |
| Cuts do nothing | writers or pids | check the map offline; flash SC1 if needed |
