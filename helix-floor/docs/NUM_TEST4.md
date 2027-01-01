# NUM4: five sidechain blocks on numbers of their own

Status: **PASSED on the unit 2027-01-01** (scripted; results at the end). Not done: a listen by ear, HX Edit.

HXtra bass has blocks of its own on five numbers our sidechain blocks used (https://github.com/Suddl3/hx-unbound/pull/14). They move:

| Block | Up to DGI4 | NUM4 |
|---|---|---|
| Noise Gate SC, mono and stereo | 381, 605 | 866, 867 |
| Hard Gate SC Stereo | 518 | 868 |
| Transient SC, mono and stereo | 586, 587 | 869, 870 |

Hard Gate SC mono stays on 382. 586 and 587 are stock's hidden Transient Shaper again. Numbers go up to 872, and so does the file of saved defaults
(873 records; the builds from NUM2 to DGI4 made it 869 long, and what is saved there stays).

## Build

`NAM_DIGITAL_INPUT=1 build_floor2.py <stock 3.80.0> --mix SMNLFIVUKBOH5 --tag NUM4`, branch `digital-input`.

| Tag | File | MD5 | For |
|---|---|---|---|
| **NUM4** | `Helix_Floor_ALL_NUM4.hxf`, `build_num4.log` | `cd01f7bc9c72398a9cbc979cb54bb335` | the test |
| DGI4 | `Helix_Floor_ALL_DGI4.hxf` | `bafae1bb79c807bf58c11198d63c2666` | compared with; recovery |
| NFU8 | `Helix_Floor_ALL_NFU8.hxf` | `a7b9bf94ba6e493c5949a9bfccc4b645` | recovery without Digital Input |

Offline: the same check lines as DGI4. Only Entry 0 differs (the two tables by number, the checks' limits, our code behind them 24 bytes further on, the tag).
Of 867 blocks only these five have another number, each with its number of values; 586 and 587 are stock's with 6. Line 6's own code run for every number and
for the defaults' file, also with a file from an earlier build (`test_floor_more_ids.py`, `test_floor_key_defaults.py`).

## On the unit (`floor/auto/num4_run.sh`, about half an hour, all scripted)

Before the flash, on DGI4 (`num4_check.py before`): a preset with each of the five old numbers is kept as a file, and a default is saved for 850.

1. Starts, tag, suite R; presets, favorites and defaults as in the backup.
2. The kept presets on NUM4: what is left of each? 850's default is still there and works; cleared. A default for 870 saved, used, cleared.
3. The five blocks' knob pages (pictures); SC Listen and Clear Listen; adding them from the list and over USB.
4. A saved preset with 866, 867, 868, 870 and 382; loaded again, after a power cycle too.
5. Sound: each of the five reacts to its key only, and with Sidechain on Self it is the stock block.

Not repeated: NAM, Digital Input, the freeze tests (DGI4 passed them; none of that code changed).

Risk: low (tables and limits that passed on the unit as NUM1 to DGI4, now with four more numbers). Recovery: DGI4, then NFU8; footswitches 6 + 12 at power-on.

Before installing other firmware: Headphones Monitor back to 1..3 (`pi_run.sh flash` does it itself).

## Results (2027-01-01, flashed 17:59 to 18:18 GMT from the Pi)

| Check | Result |
|---|---|
| Tag, suite R, start | pass |
| 22 presets, favorites, IRs, saved defaults: after the flash, after all tests, with the owner's settings back | as before the flash |
| A default saved for 850 on DGI4 | still there on NUM4, a new block gets it; cleared |
| A default for 870: saved, used, cleared | pass, no other default changed |
| Knob pages of the five blocks (pictures) | name, stereo symbol, knobs and defaults right |
| Adding from the list and over USB, SC Listen in one block at a time, Clear Listen (suite E, ten checks) | 10 of 10 |
| A saved preset with 866, 867, 868, 382, 870: loaded again, and after a power cycle | same blocks and values |
| Sound: Hard Gate and Noise Gate, mono and stereo: react to their key only, and with Sidechain on Self are the stock block | 16 of 16; one key side alone 8 of 8 |
| Sound: Transient Shaper, mono and stereo | 10 of 16: the same six, with the same levels, as on every build since DFK2 (Attack -30 takes little off such short hits) |

**Presets from before.** A preset with any of the five old numbers comes up with no blocks at all, not only without that one (each of the five between two Gain
blocks, made on DGI4 and written into the edit buffer on NUM4; a stored preset couldn't be tried, as every way to store one goes through the edit buffer. With
the values of the old Hard Gate both gave the same: `stored_load_check.py`). With the number in the file changed to the new one, all three blocks are there with
their values (`num4_check.py convert`), so a backup made before the update can be repaired.

Found on the way: on `hx-unbound-for-all` the letter K without B had the stereo Hard Gate still on 518; `value_guard.py` refused to build it. K has the new
numbers since 0046808d. Builds with K and B, NUM4 among them, are the same with and without that change.
