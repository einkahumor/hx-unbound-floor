# HGS1D: Clear Listen diagnostic on HGS1 (`NAM_CL_DIAG=1`)

Status: **coded 2026-12-16, not built.** Tag `HGS1D` (D = diagnostic; owner approved 2026-12-16: "Approved, build
HGS1D"). Not for release.

## Why

HGS1 ([HGS_TEST1.md](HGS_TEST1.md)) passed everything but Action → Clear Listen: with only Hard Gate Key or only Hard
Gate Key Stereo, on either path, the panel closes and Listen stays On (the "Key Listen On" reminder goes on). On SCL1,
flashed again on 2026-12-16, Clear Listen works on both paths. Every Key Listen hook is the same code in both builds
(HGS1's 4 B later), and the reminder, which runs the same block scan and read, finds the block On. So in HGS1 the public
set call (`0x2813abdc` → `0x28137944`) that Clear Listen turns Listen Off with doesn't take. That call refuses when
HelixCore's state isn't 2 (-44 = `-0x2c`, or -307 = `-0x133`), or when its setter `0x2813f3f4` fails. Exclusive
Listen calls that setter directly and works. Snapshots, controllers, HX Edit and pedal edit use the same public call.

## Build

HGS1's command plus `NAM_CL_DIAG=1` and `--tag HGS1D`, in the SCL1 / HGS1 tree (worktree `hx-unbound-floor-sc1`) with
`floor-sidechain`'s HGS1D commit merged in.

```bash
NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 \
NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 \
NAM_NAMES=$PWD/helix-floor/names/real_names.csv NAM_PHONES_MENU=1 NAM_DSP_OPT=1 \
NAM_SPLASH=$PWD/helix-floor/floor/splash/unbound_boot.png NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 \
NAM_KEY_LISTEN_OUT=1 NAM_PHONES_DIGITAL=1 NAM_KEY_STEREO=1 NAM_CL_DIAG=1 \
python helix-floor/floor/build_floor2.py <stock .hxf> -o ~/Code/floor-builds/Helix_Floor_HGS_HGS1D.hxf --tag HGS1D
```

## What changed (vs. HGS1)

Only Clear Listen's press (hook J), with the flag:
- It sets Off exactly the blocks it did before, through the same public call, with the same arguments.
- For each block it sets Off it keeps the call's result, reads Listen back right after (the same getter), and counts.
- Its message, instead of "Key Listen Off" for 1 s: **`CL f<n> s<result> g<read result> v<value>`** for 4 s, numbers in
  hex. `f` = blocks it set Off; `s` = the set call's result for the last of them (0 = accepted, `-2c` = -44,
  `-133` = -307); `g` = the read-back's result (0 = read); `v` = the read-back value (0 = Off).
- Clear Listen's code grows 256 B (492 → 748 B), so hook K and the Listen Output hooks after it sit 256 B later. Everything
  else as HGS1.

Offline: the Clear Listen test runs the diagnostic too (33 cases: a refused set shows `s-2c ... v1`, -307 `s-133`,
nothing found `f0`, three blocks `f3`, 36 blocks `f24`); with the flag off the code is byte for byte HGS1's.

## On the unit

1. Boots; boot screen and Global Settings show `HGS1D`.
2. Only **Hard Gate Key** on path 1, Key Listen On, ACTION → page 2 → Clear Listen. Write down the message exactly,
   and whether the "Key Listen On" reminder goes on.
3. Same with only **Hard Gate Key Stereo**.
4. Same on path 2 (either model).
5. Public-set check: a snapshot that changes a knob's value (e.g. Hard Gate Key's Open Threshold in snapshot 1 vs. 2):
   does recalling it change the knob? With HX Edit connected: does a knob turned in HX Edit change on the unit?
6. Set **Headphones Monitor back to 1..3** and **Key Listen Output back to Phones**.

| Message / result | Means | Next |
|---|---|---|
| `CL f1 s-2c ...` or `s-133`, and snapshots / HX Edit edits don't take | HelixCore refuses every public set in HGS1 | bisect: the stereo model vs. the second Listen-table row |
| `CL f1 s-2c ...` or `s-133`, snapshots / HX Edit work | refused only from Clear Listen's press | read when the state check fails |
| `CL f1 s<other negative> ...` | the setter rejects Listen Off | the model data HGS1 changed |
| `CL f1 s0 g0 v1` (or v non-zero) | accepted, but the value didn't change | read the setter |
| `CL f1 s0 g0 v0`, reminder goes on | set Off, then turned On again | what runs after it |
| `CL f1 s0 g0 v0`, Listen Off | works in HGS1D | compare HGS1D with HGS1 (code moved 256 B) |
| `CL f0 ...` | the scan found nothing On | compare with the reminder's scan |

**Risk: low.** HGS1 plus a message: the same blocks set Off the same way; one more read per block. The text is built in a
48-byte buffer inside Clear Listen's own code (local SRAM, written at run time, as hook K's counter is).

**Recovery:** SCL1 (passed; Clear Listen works there). Hold footswitches 6 + 12 at power-on (update mode), then Line 6
Updater in Offline Mode.

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.
