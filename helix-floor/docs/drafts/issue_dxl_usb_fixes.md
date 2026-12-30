(Posted: FredBend/stomp-dxl #3, 2026-12-29.)

**Title:** Two USB faults in stock 3.80.0 (a 5-second stall, clicks in playback), with fixes that fit Stomp DXL

Hi. While working on a Helix Floor I found two faults in Line 6's 3.80.0 firmware. The HX Stomp XL has the same code. I have fixes for both and would like to offer them to Stomp DXL.

**What happens on stock, with an editor connected**
- **Stall:** USB stops for about 5 seconds.
- **Clicks:** audio played from the computer over USB can click.

**What was tested**

| | Stock | With the fixes |
|---|---|---|
| My Floor: stalls | 118 in 9,000 tries | 0 in 18,000 |
| My Floor: one-minute playback runs with clicks | 19 of 20 | 0 of 30, and none in an hour |
| XL code in an emulator: moments at which USB stalls | 143 of 3,064 | 0 |
| XL code in an emulator: runs with clicks | 6 of 6 | 0 of 6 |

**They have not run on a real XL.** I only have a Floor. On top of Stomp DXL v2.1.1 they go in and the checksums are right.

**To try it:** the tool takes a finished `.hxf`, so build Stomp DXL first, then:

```sh
git clone -b hx-unbound-for-all https://github.com/einkahumor/hx-unbound-floor
python3 hx-unbound-floor/helix-floor/models/usb_fix.py DXL.hxf -o DXL_USBFIX.hxf
```

It checks every place for the stock bytes first and writes nothing if one differs. At most 205 bytes change, build tag included, all in Entry 0's audio core. No DSP memory is used. Useful to compare, stock against fixed: 10 minutes of a steady tone over USB while changing presets in HX Edit. If it doesn't start, hold Page Right at power-on and install your last good file.

The causes are described at the top of [`usb_fix.py`](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/models/usb_fix.py). Addresses and results per model: [USB_FIX_MODELS.md](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/docs/USB_FIX_MODELS.md).

**Next:** if you can confirm it on an XL, I'm happy to turn this into a PR in the form you prefer. I'm offering the same to HXtra. Would you want it in Stomp DXL?

🤖 Drafted with [Claude Code](https://claude.com/claude-code)
