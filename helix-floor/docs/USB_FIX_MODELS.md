# The USB faults on Helix LT, Rack, HX Stomp, HX Stomp XL and HX Effects

Two faults were found in the Floor's 3.80.0 firmware and fixed there (builds USF1 and UCF1, tested on a unit, 2026-12-24).
This page: which other models have them, and one tool that fixes all six. **On the other models nothing has run on a
unit**; their own code has run in an emulator.

## Which model has what

| | Stall: USB stops for about 5 s with an editor connected | Click: in USB playback with an editor connected | Fix build |
|---|---|---|---|
| Floor | yes | yes | UCF1 (tested on a unit) |
| LT, Rack | yes, the same code | yes, the same code | UCF1 |
| HX Stomp, Stomp XL | yes, same source, built differently | yes | UCF1 |
| HX Effects | yes, the Floor's code at other addresses | no: it has no USB audio | USF1 (stall fix only) |

- **LT and Rack:** the audio core's program differs from the Floor's in one byte, the USB product ID.
- **Stomp and XL:** the same functions at the same addresses in both; only RAM addresses differ between the two.
- The causes and both fixes are described at the top of `models/usb_fix.py`.

## The tool

```sh
python3 helix-floor/models/usb_fix.py STOCK.hxf -o OUT.hxf --tag UCF1                    # every fix the model needs
python3 helix-floor/models/usb_fix.py STOCK.hxf -o OUT.hxf --no-stall --no-click --tag BT4   # the build tag alone
python3 helix-floor/models/usb_fix.py ANY.hxf --check                                    # can the fixes go in?
```

- It reads the model from the file. It takes the stock file or a build made from it.
- Each place must hold the stock bytes, or nothing is written.
- Only Entry 0 changes (at most 205 bytes), its size stays. All other entries stay as they are, the bootloader too.
- For the Floor it makes the tested UCF1, byte for byte.

## The tag on the unit

| | Boot screen | Global Settings |
|---|---|---|
| Floor, LT, Rack | `UCF1` in place of "Firmware" | `UCF1 Firmware 3.80.0-7d01f5e` |
| HX Stomp, XL | `UCF1  3.80.0` in place of "Firmware  3.80.0" | not changed: no such text found |
| HX Effects | `USF1 Firmware` in place of "Firmware Version" (a tag of 8 or 9 characters stands alone) | not changed |

## Other projects' builds

None of them writes to the audio core. **Order: their build first, this tool last**, because their builders only take the
stock file.

| Build | Model | Fixes and tag on top |
|---|---|---|
| HXtra v1.2.1, also with its optional features | Stomp | go in, checksums right. HXtra has its own boot line: `UCF1 v1.2.1` |
| hx-stomp-nam-lite | Stomp, XL, Effects | go in, checksums right |
| Stomp DXL v2.1.1 | XL | go in, checksums right |
| helix-rack-nam-lite | Rack | go in, checksums right |

- Tried by building each project here and running the tool on the result. The audio core is then byte for byte the one of the
  stock file with the fixes, so the emulator results below hold for these builds too.
- HXtra's options tried: `HX_CLICK` with `HX_USB_MONITOR`, and `HX_GR` with `HX_FX_GATE` and `HX_GATE_SC`.
- Not tried: helix-lt-nam (LT; only finished files, no source). `--check` answers for any file.
- HXtra's line and the tag share 23 characters. If they don't fit, the tool stops: use HXtra's `--splash-text`.

## Test plan for a unit

1. **HX Stomp and XL: from memory first.** HXtra's `tools/hxf_ram.py run` starts a build without installing it; a power
   cycle brings back what was there. Its `plan` step accepts both UCF1 files.
2. Boot, tag, sound, footswitches, HX Edit connects, a preset saves and loads.
3. **Stall:** HX Edit connected, change presets and parameters for 10 minutes. No freeze, no lost connection.
4. **Click** (not HX Effects): play a steady tone over USB with HX Edit connected and in use, 10 minutes. Then record over
   USB for a minute. No clicks, no gaps.
5. The same with stock, for comparison. On the Floor stock showed clicks in 19 of 20 one-minute runs.

**Going back:** install the stock file with Line 6 Updater. If the unit doesn't start: update mode first. Stomp: hold Page
Right while powering on (from HXtra's README). Floor: footswitches 6 + 12. LT, Rack, XL and Effects: look it up in Line 6's
manual before installing; not checked here.

## Results in the emulator

`tests/test_usb_fix_models.py`, with `HX_STOCK_DIR` = a folder with the stock files. LT and Rack count as the Floor: the
test proves the one-byte difference.

**Stall:** an editor message comes at every possible moment while the computer reads the device status.

| Moments at which USB stalls | Floor | Stomp | XL | Effects |
|---|---|---|---|---|
| stock, one request | 144 of 3093 | 143 of 3064 | 143 of 3064 | 144 of 3084 |
| stock, a second request right after | 192 of 570 | 192 of 570 | 192 of 570 | 192 of 570 |
| with the fix, all runs | 0 | 0 | 0 | 0 |

**Click:** playback and recording without a break, editor messages at chance moments, 6 runs each.

| | Floor | Stomp | XL |
|---|---|---|---|
| stock: runs with clicks | 5 of 6 | 6 of 6 | 6 of 6 |
| stock without editor messages (3 runs) | 0 | 0 | 0 |
| stock: longest wait of the audio interrupt (its limit is 2.6 us) | 6.9 us | 6.9 us | 6.9 us |
| with the fix: runs with clicks, lost or repeated words | 0 | 0 | 0 |
| with the fix: longest wait (the limit is now 7.8 us) | 3.7 us | 3.6 us | 3.6 us |
| the same with slower peripherals | 4.0 us | 3.9 us | 3.9 us |

Cycle counts are estimates and the operating system is a stand-in. The Floor's results agree with the unit.

## Builds, 2026-12-24

All from the stock 3.80.0 file, none in this repository.

| Tag | Model | MD5 | Status |
|---|---|---|---|
| UCF1 | Helix LT | `50503869c89f6f0062598f911d70106c` | built, not flashed |
| UCF1 | Helix Rack | `00b5aca556159c98cc29b1817695c632` | built, not flashed |
| UCF1 | HX Stomp | `fe897eeba0a1b4611f488445358d4769` | built, not flashed |
| UCF1 | HX Stomp XL | `e3774c3f16458ed021e9305451130627` | built, not flashed |
| USF1 | HX Effects | `cf8f632a8fb5cc9cdd4d8cd9c4463374` | built, not flashed |
| BT4 | Helix LT | `b0ac21121956acead42f2a8c3dfea5f8` | tag only; built, not flashed |
| BT4 | Helix Rack | `165ed9a3d3a4ed4236986def67812c18` | tag only; built, not flashed |
| BT4 | HX Stomp | `04ab8814cdbb144a3dd735ab61ef500a` | tag only; built, not flashed |
| BT4 | HX Stomp XL | `187957182e10bf68e79fd949bb7212a2` | tag only; built, not flashed |
| BT4 | HX Effects | `19c916157a4cae5cb6581de3bc818f9d` | tag only; built, not flashed |

## Addresses in the audio core

| | Floor, LT, Rack | HX Effects | HX Stomp, XL |
|---|---|---|---|
| Request reader (rewritten) | `0x2000137c` | `0x200015c4` | `0x200029a8` |
| "One more request?" checks | `0x200019ba`, `0x200019ec` | `0x20001c02`, `0x20001c34` | `0x200013d4`, `0x2000140e` |
| USB interrupt | `0x200014f8` | `0x20001740` | `0x20002b20` |
| Control task | `0x20001950` | `0x20001b98` | `0x20001364` |
| I2S interrupt | `0x200046d4` | `0x20004560` | `0x20000bb0` |
| Finished packet (click fix) | `0x20001696`, `0x20001700` | | `0x20002cba`, `0x20002d0c` |
| "More work?" (click fix) | `0x200015b4` | | `0x20002bda` |
| First frame mark (click fix) | `0x20004716` | | `0x20000bf2` |
| New code (44 bytes) | `0x20000140` | | `0x20005bc0` |
| Empty stretch around it | `0x20000128..0x20000400` | | `0x20005b8c..0x20006000` |
