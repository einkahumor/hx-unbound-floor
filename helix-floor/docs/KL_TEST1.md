# KL1: Key Listen on Hard Gate Key (`NAM_KEY_LISTEN=1`)

**Broken wahs in this build:** `LISTEN_FIX_2026-12-25.md`. The addresses below are from before the fix.

Status: **built 2026-12-14; flashed 2026-12-14 21:02–21:21 from the Pi (Claude, at the owner's request): all 5741 steps answered, 17.7 min, unit back as P21; frame log `captures/flasher-20261214-210229-flash.log` on the Pi. Unit checks: ALL PASSED 2026-12-14 (owner).** Tag: `KL1` (code KL = Sidechain Key Listen; [SIDECHAIN.md](SIDECHAIN.md)).

## Build

KF1's command plus `NAM_KEY_LISTEN=1` and `--tag KL1`, built from the SC1 tree (worktree `hx-unbound-floor-sc1`)
with `floor-sidechain` 06b050f merged in as local merge commit 7b60c3d.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_KL_KL1.hxf --tag KL1
```

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_KL_KL1.hxf` | `26d36afc9d02577ac66c0050c65a3dfb` | `build_kl1.log` |
| **Recovery** | KF1 `Helix_Floor_KF_KF1.hxf` (passed 2026-12-14) | `74980515dc20c00389741d3f363a3c3f` | `build_kf1.log` |

Checks that passed (log and offline):
- **Sidechain stage:** as in KF1, plus Key Listen. ListenWrite `0x20f` / ListenRead `0x105`: 54 instructions at
  `0x8ea06`, `0x104`'s code from `0x8ea4e` stays stock, rows `0x200590`, `0x200598`. Simulator PASS: blocks on
  either DSP, DSP0's feed from the link frame (checked against the stock link receive), flags at the 0.5 edge,
  dirty L / M registers; at most 347 instructions a call. ListenWrite is member 7, the output member 8; cost 205.
- **stage_main:** Key Listen guards after segment 1 at `0x1008c298..0x1008c8f4` (1628 B, before Look A's header);
  read back.
- **The 10 guard tests** (capstone, the stock ARM code): save 42, exclusive 38, load 54, flow 27, clip 66,
  notify 74, listen table 1740, assignments 70, Clear Listen 24, warning 14 cases: all PASS.
- **The rest as in KF1:** `phones-menu: PASS`; tag `'Firmware' -> 'KL1'`; `l6ia_verify` ALL OK; DSP_OPT 24 groups.
- **`--graphs`** (after Headphones Monitor): DSP0 member 85 reads bus 11; DSP1 member 238 (the headphone read)
  → ListenRead. `stage_sidechain.py --check` PASS on the finished image (after DSP_OPT and the splash).
- **Against KF1:** Entries 0, 2, 4, 5 differ, nothing else. In Entry 5: Blob 0 and blob 867. The only composites
  that differ are Hard Gate Key (8 → 9 members, + `0x20f`), DSP0 (member 85: same type, its bus 1 → 11) and DSP1
  (member 238: `0x261a` → `0x105`).
- **Against nam-lite GK30** (passed on the unit 2026-12-01): ListenWrite code, rows, the Listen knob's model-blob
  nodes and its Entry 4 parameter are identical. Differences: InputTap for Peek, root port 0 for 1, and ListenRead
  takes DSP0's part from the link frame.
- **Flag off:** the new code builds KF byte-identical to the KF1 code.

## What changed (vs. KF1)

One feature: **Key Listen** (Off / On, the 9th knob) on Hard Gate Key. On: the **headphones** play the key (after
Key Low / High Cut) instead of the mix. The main outputs never change. DSP cost 195 → 205. With all of nam-lite
GK30's guards:
- Listen is never saved On: presets, user default, Favorites, preset images, copy / paste.
- A loaded preset starts with Listen Off.
- Only one block listens: turning one On turns the others Off.
- Controllers and snapshots can't turn it On.
- **Clear Listen** on every panel, page 2.
- "Key Listen On" shows about every 5 s while any block listens.

## Risk

**Medium.** The DSP and guard designs passed on the unit in nam-lite (GK30). What is new here:
- the guards at new ARM addresses (after this repo's segment-1 code), with the model table naming Hard Gate Key 382;
- ListenRead reads DSP0's part from the link frame (it had its own DSP1 member in GK30);
- DSP0's member 85 now reads bus 11 (it read the unused bus 1);
- the headphone read is Headphones Monitor's member 238.

A fault would most likely show at boot, when the headphones play, or when a block is added. Presets saved on KF1
with Hard Gate Key load with Listen Off.

**Recovery:** KF1 (or SC1 / DM1). Hold footswitches 6 + 12 at power-on (update mode), then Line 6 Updater in Offline
Mode. **Before installing other firmware: Headphones Monitor back to 1..3.**

## Unit checks (all passed 2026-12-14)

Headphones on; guitar in **Guitar In**. Start with Headphones Monitor at its normal value (1..3).

1. Boots; boot screen and Global Settings show `KL1`. Wait 15 s: **no** "Key Listen On" warning. DSP meter,
   Headphones Monitor 4..7 and names work as before; the headphones play the mix.
2. Hard Gate Key has 9 knobs: …, Key, Key Low Cut, Key High Cut, **Key Listen** (Off). Stock Hard Gate unchanged.
3. Hard Gate Key on path 1 (DSP0), Key = Guitar, **Key Listen On**: the headphones play the key (the dry guitar);
   the main outputs still play the mix. Within about 5 s "Key Listen On" shows, then about every 5 s.
4. With Listen On: Key Low Cut up / Key High Cut down → you hear the key get thinner / darker. Key = Self: you hear
   the block's own input. Listen Off: the headphones play the mix again; the warnings stop.
5. The same on path 2 (DSP1).
6. **Exclusive:** two Hard Gate Keys (one per path if you like). Listen On on one, then the other → the first
   turns Off. Never two On.
7. **Save:** Listen On, save the preset, power-cycle / reload → Listen Off. Copy / paste the block with Listen On
   → the copy is Off. Same for Favorites / user default if you use them.
8. **Controllers / snapshots:** assign Key Listen to a footswitch or the pedal, or store it in a snapshot. It can
   turn Listen **Off** but never **On**.
9. **Clear Listen:** ACTION, page 2, slot 3 on every panel → "Key Listen Off", all Listen Off, warnings stop.
10. **Headphones Monitor 4..7:** with each value, Listen On → the key in the headphones; Off → that monitor
    value's sound as before.
11. A KF1 preset with Hard Gate Key loads: Key and the cuts kept, Listen Off.
12. DSP meter: the block costs about as on KF1 (a little more at most).

| Result | Means | Next |
|---|---|---|
| All pass | Key Listen works with all guards | KLO (Listen Output routing) on the owner's word |
| Freeze / reboot at boot | an ARM guard or a system graph | KF1 (footswitches 6 + 12); bisect: guards only vs. DSP only |
| No sound / noise in the headphones (Listen Off) | ListenRead on DSP1's headphone read | KF1; report Headphones Monitor value |
| Listen On but no key (or only on one path) | DSP0's link feed (path 1) or bus 11 (path 2) | report which path |
| A guard fails (saved On, two On, a snapshot turns it On) | that guard's site | report which; KF1 if it matters |

Before installing other firmware: Headphones Monitor back to 1..3.
