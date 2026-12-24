# The Floor's digital inputs: S/PDIF and Variax

## S/PDIF: the clock (measured, stock 3.80.0, 2026-12-24)

`usb_hunt.py clock`, with the rig's cable from S/PDIF out to S/PDIF in: USB 3/4 -> Digital, S/PDIF -> USB 5/6.

| Digital output | Tone back (sent 2083 Hz) | Rest without the tone (RMS / peak, dBFS) | The Floor's own clock, by the Pi's |
|---|---|---|---|
| S/PDIF 48 kHz | 2083.0000 Hz | -107.8 / -87.6 | 48000.3 Hz |
| S/PDIF 44.1 kHz | 2083.0000 Hz | -123.9 / -110.0 | 48000.5 Hz |
| S/PDIF 88.2 kHz | 2083.0000 Hz | -117.5 / -103.9 | 48000.5 Hz |
| S/PDIF 96 kHz | 2083.0000 Hz | -129.6 / -118.5 | 48000.3 Hz |
| AES 48 kHz | nothing (the S/PDIF output is off) | | 48000.4 Hz |
| S/PDIF 48 kHz again | 2083.0000 Hz | -79.1 / **-25.4: a click** | 48000.7 Hz |

(The click came after the 4 s that were saved; `usb_hunt.py digital` looks for more, USB_STALL.md.)

So output and input both have a sample rate converter, and the Floor always runs on its own 48 kHz. What comes in on S/PDIF
needs no sync to the Floor and doesn't change its clock. Not tested: a signal from a device with a clock of its own (here
both ends hang on the Floor's crystal).

## Variax (VDI): from schematics and code, not measured (no Variax on the rig)

**The guitar** (Line 6's service manual for the first Variax, schematic of 2002, found on a repair site; not kept here):

- RJ-45: 1 GND, 2 +7 V (to the guitar), 3 / 6 control data out + / -, 4 / 5 AES - / +, 7 / 8 control data in + / -. The
  often-copied "Ben Craven" pinout is the same.
- The AES pair only goes out: the receive half of that driver isn't connected. So the guitar can't take a clock; the
  receiver has to follow it.
- Its master clock is a 10.000 MHz oscillator that feeds both the converters (AK4528, 24 bit) and the DSP's AES output.
  At 256 clocks a sample that is 39.0625 kHz; 48 kHz can't be divided from it. (Forum posts say 24 bit / 48 kHz without
  saying how they know; later guitars, JTV and Standard, may differ.)
- Control data: MIDI messages over RS-422 (MAX3490), not MIDI's usual current loop.

**The Floor** (stock 3.80.0, M4):

- One receiver for S/PDIF and Variax, switched by the input block: 0x28118cea sends command 4 (0x10009388) to the digital
  I/O chip with 1 for Multi, Variax and Variax Mags, 0 for S/PDIF. That is why the manual blocks S/PDIF in while another
  input block is Multi or Variax.
- S/PDIF in has a rate converter (above). The same receiver must then take the Variax's odd rate to 48 kHz: likely, not
  measured.
- variax.c: the chip reports "guitar connected" (1) and control bytes (3); the Floor sends with 2. On connection it sends
  F0 00 01 0C 07 00 2A 01 F7 (00 01 0C = Line 6).
- The DSPs get two channels, frame slots 30 / 31: Variax (model or magnetics, by the guitar's switch) and Variax Mags.
