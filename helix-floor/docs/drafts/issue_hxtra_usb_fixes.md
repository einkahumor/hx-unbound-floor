(Posted: wisemandenny/hxtra #535, 2026-12-29.)

**Title:** Two USB faults in stock 3.80.0 (a 5-second stall, clicks in playback), with fixes that fit HXtra

Hi. While working on a Helix Floor I found two faults in Line 6's 3.80.0 firmware. The HX Stomp and HX Stomp XL have the same code. I have fixes for both and would like to offer them to HXtra.

**What happens on stock, with an editor connected**
- **Stall:** USB stops for about 5 seconds.
- **Clicks:** audio played from the computer over USB can click.

**Why**
- **Stall:** when another USB interrupt comes before the control task has read a request, the same request is reported twice. The task then waits for its second answer to be fetched, which never happens.
- **Clicks:** the I2S interrupt has 2.6 µs before the hardware sends a word of its own, and the USB interrupt can keep it out for longer.

**The fixes:** a request counts only while the USB controller still holds it. The I2S queue gets two words more (7.8 µs), and the USB interrupt lets I2S through between two packets. At most 205 bytes change, build tag included, all in Entry 0's audio core. No DSP memory is used.

**What was tested**

| | Stock | With the fixes |
|---|---|---|
| My Floor: stalls | 118 in 9,000 tries | 0 in 18,000 |
| My Floor: one-minute playback runs with clicks | 19 of 20 | 0 of 30, and none in an hour |
| Stomp and XL code in an emulator: moments at which USB stalls | 143 of 3,064 | 0 |
| Stomp and XL code in an emulator: runs with clicks | 6 of 6 | 0 of 6 |

**They have not run on a real Stomp or XL.** I only have a Floor. On top of HXtra v1.2.1 they go in and the checksums are right. I haven't tried them on `next`.

**To try it:** the tool takes a finished `.hxf`, so build HXtra first, then:

```sh
git clone -b hx-unbound-for-all https://github.com/einkahumor/hx-unbound-floor
python3 hx-unbound-floor/helix-floor/models/usb_fix.py HXTRA.hxf -o HXTRA_USBFIX.hxf
```

It checks every place for the stock bytes first and writes nothing if one differs. Your `tools/hxf_ram.py` can start the result from memory, so nobody has to install it to test. Useful to compare, stock against fixed: 10 minutes of a steady tone over USB while changing presets in HX Edit.

Code: [`usb_fix.py`](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/models/usb_fix.py). Addresses and results per model: [USB_FIX_MODELS.md](https://github.com/einkahumor/hx-unbound-floor/blob/hx-unbound-for-all/helix-floor/docs/USB_FIX_MODELS.md).

**Next:** if someone with a Stomp or XL can confirm it, I'm happy to turn this into a PR in the form you prefer, for example a feature module of its own. Would you want it in HXtra?

🤖 Drafted with [Claude Code](https://claude.com/claude-code)
