# PHM2: Headphones Monitor build 2 (build tag)

Status: **PASSED on the unit 2026-12-11** (owner: all checks pass). Flashed 2026-12-11 07:31–07:50 from the Pi (all 5740 steps answered, unit came back). Tag: `PHM2` (naming: [BUILD_TAG.md](BUILD_TAG.md)).

`--tag` and `stage_build_tag.py` are on branch `floor-build-tag` (their own feature, split out on 2026-12-13);
this branch keeps this doc as a record of a Headphones Monitor build that passed.

The one change against test 1 (passed on the unit 2026-12-11, see [PHONES_MONITOR_TEST1.md](PHONES_MONITOR_TEST1.md)) is
the build tag. It tests `stage_build_tag.py` in this repo, ported from helix-floor-nam-lite.

## Build

The same command and mix as test 1, plus `--tag PHM2`:

```bash
<test 1's environment, NAM_PHONES_MENU=1> python helix-floor/floor/build_floor2.py <stock .hxf> \
  -o ~/Code/floor-builds/Helix_Floor_PM_DSPOPT_PHONES_PHM2.hxf --tag PHM2
```

| Build | File | MD5 |
|---|---|---|
| **Test** | `Helix_Floor_PM_DSPOPT_PHONES_PHM2.hxf` | `dcd4dc2f840771d723f5c263ce2bf6e2` |
| **Recovery** | test 1, `Helix_Floor_PM_DSPOPT_PHONES.hxf` (passed, untagged) | `c6105927da4461f29ec59df36a51b1bc` |

Checks:
- **In the build log** (`~/Code/floor-builds/build_phm2.log`): `phones-menu: PASS`; build tag `'Firmware' -> 'PHM2'`;
  `l6ia_verify` ALL OK; guard and IR-title tests PASS; DSP_OPT applied.
- **Against test 1** (both unpacked): Entries 1..15 identical. Entry 0 is the same length and differs in 44 bytes
  (the two strings and its header checksum).
- **pytest:** `tests/test_floor_build_tag.py` passes, and the full suite has 216 passed with the stock file.

## On the unit (the owner installs)

Headphones Monitor can stay on any value from 1..7: both builds have the feature. To install anything else, set it
back to 1..3 first.

1. **Boot screen:** a grey **PHM2**, then the white version.
2. **Global Settings:** **"PHM2 Firmware 3.80.0-7d01f5e"** where stock says "Firmware Version 3.80.0-7d01f5e".
3. **Everything else:** as test 1 (Headphones Monitor's 7 names, NAM, meter).

| Result | Means | Next |
|---|---|---|
| Tag shows in both places, rest as test 1 | the tag port works | every later build gets a feature tag |
| Garbled text, or the rest misbehaves | the tag stage | flash test 1 back (recovery above), report |
