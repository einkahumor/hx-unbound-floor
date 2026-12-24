# The Floor's digital I/O: S/PDIF, AES, Variax and the clock

State of 2026-12-24, stock firmware 3.80.0. Written so that it can be read on its own.

## In short

- **Clock:** the Floor always runs on its own 48 kHz. It has no clock or sync setting, and neither the manual nor the
  firmware shows a way to make it follow another clock.
- **That is less bad than it sounds:** S/PDIF in and out both have a sample rate converter. A mixer at 48 kHz can stay clock
  master and feed the Floor. The other way (Floor into a mixer) works without making the Floor the master only if the
  mixer's digital input has a converter of its own.
- **There is one digital receiver**, shared by S/PDIF in and the Variax jack. The input block switches it, so only one of the
  two works at a time. Multi, Variax or Variax Mags on either path turns S/PDIF in off; use Guitar there instead.
- **The Floor has an AES output but no AES input.** The Variax jack carries AES audio, so it might be made into one.
- **Goal (owner):** stereo AES into the Floor from the WING at 48 kHz, over 15 m. The Variax itself is of no interest.
- **Safest way there:** 15 m of AES cable, a converter from AES to S/PDIF at the Floor, S/PDIF in. No firmware change.

| How sure | What |
|---|---|
| Measured on the rig | S/PDIF out and in convert the rate (44.1 to 96 kHz); the Floor's clock stays at 48 kHz; with the Digital Output on AES the S/PDIF output is off |
| Read in the stock firmware | one shared receiver; the Variax jack's two channels reach the DSPs separately; no clock source command in the digital driver |
| From Line 6's schematic of the first Variax (2002) | the jack's pins, the guitar's own 10 MHz clock, audio only from the guitar to the Floor |
| Not known | whether the Variax jack passes audio with no guitar answering; how S/PDIF in behaves with a source on its own clock; what level S/PDIF in stands |

## What others say about the clock

- Line 6's manual (rev B, firmware 1.00): no clock or sync setting. Sample Rate sets the S/PDIF and AES *outputs* only, and
  both units must be set to the same rate.
- Line 6 support, quoted by a forum user in 2022: the Floor doesn't follow word clock, only the Rack does.
- The driver in the firmware can turn S/PDIF, AES or L6 LINK on and set the rate, nothing more.

## S/PDIF: the clock, measured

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

## An AES input on the Variax jack (owner's idea, 2026-12-24; read from stock, nothing built or tested)

- **First, on stock, with a cable** (XLR 2 / 3 / 1 to RJ-45 5 / 4 / 1, nothing on 2 = +7 V): path 1 input Variax, path 2 input
  Variax Mags, a different tone left and right. Open question: does the digital I/O chip pass audio with no guitar answering?
  That chip's program is not ours and not identified; if it doesn't, no change below helps.
- **Then, stereo as one input:** both DSPs' path-input selectors (DSP0 `0x600002`, DSP1 `0x6001c7`) hold Variax ch 0 (m12 / link
  30) and Mags ch 1 (m25 / link 31) as separate readers, each fed to left and right. Give the Mags option ch 0 on the left and
  it is AES L / R. The main processor already switches the receiver to the jack for that option (command 4 = 1). To check when
  building: the readers' enable lists, so that ch 0 runs with that option.
- S/PDIF in and this input can't run together: one receiver. HX Edit keeps its own name for the option.

## AES from the WING over 15 m: the ways

| Way | For | Against |
|---|---|---|
| **AES cable, powered AES-to-S/PDIF converter at the Floor, short RCA cable** (recommended) | stock firmware, right level, normal stereo input | needs power at the Floor |
| The same with a passive transformer (for example Neutrik NADITBNC-FX, 62 euro at Thomann on 2026-12-24, plus BNC to RCA) | no power | may give more level than S/PDIF expects |
| XLR to RCA cable without a converter | cheap | unbalanced: 2 m at most |
| XLR to RJ-45 adapter at the Floor, Variax jack | balanced all the way, S/PDIF jack stays free (but not usable at the same time) | may not work without a guitar; stereo as one input needs a build |

- **The 15 m:** 110 ohm AES cable, or DMX cable. Ordinary microphone cable often works at that length, but isn't sure to.
- **XLR to RCA:** XLR 2 to the tip, 3 to the sleeve, 1 to the shield at the XLR end only.
- **XLR to RJ-45:** XLR 2 to pin 5, 3 to pin 4, 1 to pin 1; pins 2, 3, 6, 7 and 8 open. Pin 2 is about +7 V. Measure the jack before
  a mixer is connected: one forum post has the power on pin 4.
- **On the rig now:** S/PDIF out is looped to S/PDIF in, and the WING's AES output 1/2 carries oscillator 1 (pink noise). Both
  have to change before an AES test.

## Open questions, and what would answer them

1. Does the Variax jack pass audio without a guitar? The adapter above, stock firmware, path 1 = Variax, path 2 = Variax Mags,
   a different tone left and right. This decides whether the AES build makes sense at all.
2. If not: is it the handshake? The Floor sends F0 00 01 0C 07 00 2A 01 F7 when it sees a guitar; what the guitar answers isn't known.
   Users report that the Helix expects some answer.
3. What is the digital I/O chip, and can its receiver be switched by the main processor alone (command 4)?
4. Is S/PDIF in clean with a source on its own clock? The WING through a converter, then `usb_hunt.py digital` and `clock`.
5. How much delay do the converters add? Not measured.
6. Could S/PDIF in and the jack run at the same time? By what was read, no: one receiver.

## Sources

- [Helix owner's manual, rev B](https://images.static-thomann.de/pics/atg/atgdata/document/misc/helix_owners_manual_rev_b_english_rev.pdf)
- [Line 6 forum: Can Helix not slave to incoming S/PDIF](https://line6.com/support/topic/63475-can-helix-not-slave-to-incoming-spdif)
- [Variax service manual with schematics](http://remontradio.ru/wp-content/uploads/2015/07/Line-6-Variax-Service-Manual.pdf)
- [VDI pinout and notes](https://blekenbleu.github.io/JTV89F/Variax), [Variax reverse engineering](https://blog.brixit.nl/variax/)
- [Report of a handshake between Helix and Variax](https://www.cme-pro.com/crowd-creation-2-0-line6-variax-wireless-vdi-by-christian-graffe/)
- [Forum post with the power on pin 4](https://forum.kemper-amps.com/forum/thread/22060-line-6-helix-next-gen-guitarist-s-wet-dream/?pageNo=13)
  and [another pinout post](https://www.vguitarforums.com/smf/index.php?topic=13484.0), both seen only as search excerpts
- [Sound On Sound: AES into S/PDIF](https://www.soundonsound.com/sound-advice/q-can-connect-aes-output-spdif-input), [RME forum: the
  shield](https://forum.rme-audio.de/viewtopic.php?id=38652)
- [Neutrik NADITBNC-FX](https://www.thomann.de/be/neutrik_naditbncfx_aesebu_bncadapter.htm)
