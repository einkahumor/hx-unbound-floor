# The Floor's USB stall and the channel slip: what stock 3.80.0 does

2026-12-24. Stock stalls like our builds (USB loop with both cards, round 12: 00:15:14, same kernel line). The traffic was
recorded (floor/auto/usbwatch.c, read with scripts/usb_stall.py), the audio core's code read (Entry 0, segment 0x20000000,
stock 3.80.0). **The stall is reproduced on stock without any audio (below), at the moment the code says. The slip is still open.**

## The stall

What the recording shows: the Pi asks for the sample rate (control read `a1 01 0100 1001`, 4 bytes). The Floor sends the
answer (`80 bb 00 00` = 48000) but never takes the empty packet that ends the request. For 5.0 s it also takes and sends
nothing on the editor's bulk endpoints, while its HID endpoint and the WING on the same controller go on. The Pi gives
up, sends the next request, and the Floor works again within 1 ms. In normal starts the request takes 0.4 to 0.6 ms. In the
stall an editor message left the Floor 0.04 ms after the request.

What the code does (all of the USB driver is in the audio core):

- The USB interrupt (0x200014f8) reports "new request" to 0x200018e0 as long as the controller's ENDPTSETUPSTAT bit is set.
  Only the control task (0x20001950) clears it, a little later. **Any other USB interrupt in between reports the same request
  a second time**; 0x200018e0 then sets "one more request" (0x20007538).
- The task answers, sees "one more", and answers the same request again (0x200019c0). It does so without marking itself
  busy (0x20007748 stays 0), so the "answer was read" event of the first answer is queued meanwhile.
- The second answer is never read by the computer. Handling the queued event, the task wants to send an empty packet and
  waits at 0x20000e9a until the endpoint is free: for ever. The end of the request is never accepted.
- A new request from the computer empties the endpoint, and the wait ends. But it arrives while the task is busy, so it is
  marked "one more" as well: another *read* sticks in the same way, one *without data* gets through and ends the chain.

### Reproduced without audio (stock, 2026-12-24)

`usb_hunt.py control`: reads the device descriptor (every computer does that at plug-in), no sound card open, WING silent.

| Editor session | Reads | Stalls |
|---|---|---|
| closed | 9000 | 0 |
| open, idle | 9000 | 2 |
| open, asking for the preset's name all the time | 9000 | 118 |

- **The moment decides.** `usb_stall.py --race` on the last run (9052 reads, 51 stalls): 48 stalls came with an editor
  message from the Floor finished 0.08 to 0.15 ms after the read's start (up to 47 % of such reads stall); the 3 others
  had one *to* the Floor, finished 0.03 to 0.07 ms after it. No stall without an editor message near it. The keyboard endpoint's messages (every 2 ms, often in
  the same window) don't do it. The audio stall of 00:15:14 had an editor message 0.04 ms after its read.
- **The chain is as the code says.** In the first run nothing but reads followed the stall: all 183 after it stuck, for 65 s,
  with the editor session closed too. The first "set interface" (opening the audio sends it) was answered in 0.1 ms and freed the
  Floor.
  usb_hunt.py now sends a harmless request without data after each stall.
- So neither the WING, nor the Pi's audio, nor our builds are needed. The computer only has to ask something while the
  editor session talks. Opening the audio does exactly that (it asks for the sample rate): 1 stall in about 480 opens on
  stock in the 30-round loop.
- Not shown: that the code path above is the one. The last proof is a build with the fix that no longer stalls.

A fix would be small: take "one more request" only if ENDPTSETUPSTAT is still set.

## The slip

USB playback goes to the DSP through I2S0, word by word, from the interrupt at 0x200046d4: 8 words a frame, 384,000 a second.
The hardware queue holds 8 words: about 21 us. The USB interrupt runs with every interrupt blocked (0x20004d14 at its
start). If it keeps the I2S interrupt waiting longer than the queue lasts, a word too many goes out and the channels move
by one. The frame's first word carries a mark in its lowest bit, by which the DSP could find its place again. Whether that is
what happened on BT3 (two frames, AUDIO_ONE_CARD.md) is not shown yet.

## The digital I/O's clock (stock, 2026-12-24)

`usb_hunt.py clock`, with the rig's cable from S/PDIF out to S/PDIF in: USB 3/4 -> Digital, S/PDIF -> USB 5/6.

| Digital output | Tone back (sent 2083 Hz) | Rest without the tone (RMS / peak, dBFS) | The Floor's own clock, by the Pi's |
|---|---|---|---|
| S/PDIF 48 kHz | 2083.0000 Hz | -107.8 / -87.6 | 48000.3 Hz |
| S/PDIF 44.1 kHz | 2083.0000 Hz | -123.9 / -110.0 | 48000.5 Hz |
| S/PDIF 88.2 kHz | 2083.0000 Hz | -117.5 / -103.9 | 48000.5 Hz |
| S/PDIF 96 kHz | 2083.0000 Hz | -129.6 / -118.5 | 48000.3 Hz |
| AES 48 kHz | nothing (the S/PDIF output is off) | | 48000.4 Hz |
| S/PDIF 48 kHz again | 2083.0000 Hz | -79.1 / **-25.4: a click** | 48000.7 Hz |

(The click came after the 4 s that were saved; `digital` below looks for more.)

So output and input both have a sample rate converter, and the Floor always runs on its own 48 kHz. What comes in on S/PDIF
needs no sync to the Floor and doesn't change its clock. Not tested: a signal from a device with a clock of its own (here
both ends hang on the Floor's crystal).

## Tests

`floor/auto/usb_hunt.py`, under `watched.sh`; `hunt_queue.sh` runs the slip tests in a row:

- `control`, `clock`: done, above.
- `slip`: every sample of USB 3..6 checked, with and without the WING, with a busy session, with the S/PDIF loop open.
- `digital`: every sample that comes back round the S/PDIF cable.
- `usb_stall.py --data [--steady]` on a recorded slip: was what the Pi sent right?
