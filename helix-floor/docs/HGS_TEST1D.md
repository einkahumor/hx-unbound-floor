# HGS1D: Clear Listen diagnostic on HGS1 (`NAM_CL_DIAG=1`)

Status: **built 2026-12-16; flashed 2026-12-16 07:42–08:00 from the Pi** (owner: "Flash HGS1D when it's built"; probe
P21 OK first): all 5743 steps answered, 17.7 min, unit back as P21; log `captures/flasher-20261216-074201-flash.log` on
the Pi. **PASSED on the unit 2026-12-16: Clear Listen works in HGS1D** (`CL f1 s0 g0 v0` in every case; see "Result on
the unit"). Tag `HGS1D` (D = diagnostic; owner approved 2026-12-16: "Approved, build HGS1D"). Not for release.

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

| Build | File | MD5 | Log |
|---|---|---|---|
| **Test** | `Helix_Floor_HGS_HGS1D.hxf` | `77445b4bb6f28d26e04257076c4a3b51` | `build_hgs1d.log` |
| **Recovery** | SCL1 `Helix_Floor_SCL_SCL1.hxf` (Clear Listen works there) | `5919e327439ac92fd28e32e1736d57a9` | `build_scl1.log` |

Built in `hx-unbound-floor-sc1` (merge b5283ec of floor-sidechain 51667c5). Checks that passed:
- **Log vs. HGS1:** only Clear Listen (748 B, the diagnostic noted), hook K and the Listen Output hooks 256 B later
  (guards end 0x1008cc98, before Look A's header 0x1008cd00), hook W's string index written at its new place, the tag,
  sizes, the Clear Listen test's 33 cases. Every guard test, both `l6ia_verify` ALL OK, `--check` PASS.
- **Against HGS1:** only Entry 0 differs (Entries 1–15 identical). In it: the guards up to J identical; hooks K, L, F,
  W, B byte for byte HGS1's, 256 B later, and their five sites (0x280ce554, 0x2814ea2c, 0x280941c8, 0x2814f448,
  0x28151320) pointing there; J's code; the two tag strings. Nothing else.
- **Tests:** floor-sidechain with the stock image (`HX_FLOOR_HXF`): 324 passed, 4 skipped (HX Stomp files, ARM gcc).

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

## Result on the unit (2026-12-16)

Owner: "CL f1 s0g0v0 in all cases. Clear Listen worked in all cases. Snapshots did not load Key Listen on."

| Step | Result |
|---|---|
| 1 Boot, tag | not reported; the `CL ...` message shows HGS1D's code is running |
| 2 Hard Gate Key, path 1 | `CL f1 s0 g0 v0`; Clear Listen works |
| 3 Hard Gate Key Stereo | `CL f1 s0 g0 v0`; Clear Listen works |
| 4 Path 2 | `CL f1 s0 g0 v0`; Clear Listen works |
| 5 Public set | a snapshot doesn't turn Key Listen On: as designed (the assignments guard, hook S, added after GK25: snapshots and controllers can't turn Listen On). Knob-in-a-snapshot and HX Edit not reported; not needed, `s0` shows the public set takes |
| 6 Headphones Monitor / Key Listen Output reset | not reported |

The table's row: **`CL f1 s0 g0 v0`, Listen Off: works in HGS1D**. One block set Off, the set accepted, the read-back
reads Off.

**HGS1D vs. HGS1, offline (2026-12-16).** Entries 1–15 are identical; in Entry 0 only J's code, the 256 B move of hooks
K, L, F, W, B (and their five site pointers) and the tags differ. Every pointer from stock code into the guards (4
literals, 12 `movw` / `movt` pairs) matches its log line in SCL1, HGS1 and HGS1D: no stale address anywhere. HGS1's J is
SCL1's J byte for byte (4 B later), and HGS1D's J calls the same set with the same arguments (its value: the type byte
from the read, 4 zero bytes; nothing from stale stack). So HGS1's failure is one of:
- **(a) where the code sits.** The guards are in local SRAM after segment 1 (`0x1008ba38`..`0x10092000`). That stock
  code leaves that range alone at run time is unproven (FIRMWARE_MAP_UNKNOWNS.md question 3; FINDINGS.md "Correction").
  A stock write landing in HGS1's J (or what J calls) would break it there and miss it in SCL1 (4 B earlier) and HGS1D
  (256 B of different code).
- **(b) the unit's state** during the HGS1 session, not HGS1's code.

**Next (plan, not started):** flash **HGS1 again, unchanged** (`34a2beca`, nothing built), as a control: Clear Listen as
in HGS_TEST1.md step 6, and note whether "Key Listen Off" shows for a second. If it works, (b): build HGT1 (approved)
without the diagnostic, with Clear Listen in its checks. If it fails again, (a): plan a padding-only build (HGS1 with
256 zero bytes after J, no diagnostic) to confirm that position alone decides it; then the fix is where the guards live.

**Control:** owner 2026-12-16: "flash HGS1". HGS1 (`34a2beca`, unchanged) flashed again 2026-12-16 17:26–17:45 from
the Pi (probe P21 OK first; 5743 steps, 17.7 min, unit back as P21; `captures/flasher-20261216-172631-flash.log`).
Unit on HGS1. **Control result (owner, 2026-12-16): "Key Listen works flawlessly now"**: Clear Listen works on the
same HGS1 file that failed on 2026-12-16 morning. So (b): the failure came with the unit's state in that session, not
with HGS1's code or where it sits; what that state was is not known. Clear Listen stays in every later build's checks;
FIRMWARE_MAP_UNKNOWNS.md question 3 stays open (this result doesn't point at it). Next: HGT1 (approved 2026-12-16:
"When Clear Listen is sorted, build HGT1 as one build yes").

**Risk: low.** HGS1 plus a message: the same blocks set Off the same way; one more read per block. The text is built in a
48-byte buffer inside Clear Listen's own code (local SRAM, written at run time, as hook K's counter is).

**Recovery:** SCL1 (passed; Clear Listen works there). Hold footswitches 6 + 12 at power-on (update mode), then Line 6
Updater in Offline Mode.

Before installing other firmware: Headphones Monitor back to 1..3, Key Listen Output back to Phones.
