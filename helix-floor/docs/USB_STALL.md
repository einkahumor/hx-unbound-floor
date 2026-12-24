# The Floor's USB stall and the channel slip: what stock 3.80.0 does

2026-12-24. Stock stalls like our builds (USB loop with both cards, round 12: 00:15:14, same kernel line). The traffic was
recorded (floor/auto/usbwatch.c, read with scripts/usb_stall.py), the audio core's code read (Entry 0, segment 0x20000000,
stock 3.80.0). **Read from the code and one recording; the tests that prove or refute it are at the end.**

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
- A new request from the computer empties the endpoint, and the wait ends.

A fix would be small: take "one more request" only if ENDPTSETUPSTAT is still set.

## The slip

USB playback goes to the DSP through I2S0, word by word, from the interrupt at 0x200046d4: 8 words a frame, 384,000 a second.
The hardware queue holds 8 words: about 21 us. The USB interrupt runs with every interrupt blocked (0x20004d14 at its
start). If it keeps the I2S interrupt waiting longer than the queue lasts, a word too many goes out and the channels move
by one. The frame's first word carries a mark in its lowest bit, by which the DSP could find its place again. Whether that is
what happened on BT3 (two frames, AUDIO_ONE_CARD.md) is not shown yet.

## Tests

`floor/auto/usb_hunt.py`, under `watched.sh`:

- `control`: descriptor reads, no audio: with the editor session closed, idle, busy. Expected if the above is right: stalls
  without any audio, more of them with a busy session.
- `slip`: every sample of USB 3..6 checked, with and without the WING, with a busy session, with the S/PDIF loop open.
- `usb_stall.py --data` on a recorded slip: was what the Pi sent right?
