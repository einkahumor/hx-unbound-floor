# Digital Input: S/PDIF, or AES on the Variax jack (plan)

Status: **plan, agreed with the owner 2026-12-27. Nothing built; AES into the Variax jack tested on stock and works (step 3). The rest is read from the stock 3.80.0 files.**
Replaces `PHONES_MONITOR_DIGITAL_PLAN.md` (PMD), which gives up the Variax for the whole build. Background: `DIGITAL_IO_MODELS.md`;
pinout, cables and the WING: `DIGITAL_IO.md` (branch `floor-unit-checks-usb`, local).

## What it does

A Global Setting, **Digital Input**, with three choices; Headphones Monitor gets its Digital options (8..11) back.

| Digital Input | Headphones Monitor | Jack the receiver is on | Variax |
|---|---|---|---|
| S/PDIF + Variax (default) | Multi, 1/4", XLR, Return 3/4 | as stock: the last one selected wins | works |
| S/PDIF + Variax | any Digital option | S/PDIF | silent |
| S/PDIF only | any | S/PDIF | silent |
| AES | any | Variax jack (XLR to RJ-45 adapter) | silent |

So: Variax is silent when Digital Input is not the default, **or** Headphones Monitor is on a Digital option, or both.

While it is silent:
- Path inputs Variax and Variax Magnetics: silent, and skipped in the input list. A preset or HX Edit can still pick them; they are then silent.
- Multi = Guitar + Aux, by itself: it reads the same Variax reader. No extra input type is needed. The digital feed can't leak into it.
- Key and Re-amp Src on Variax: silent.
- The input "S/PDIF" plays the digital input in stereo, from either jack (could be called "AES" with that choice).
- Multi no longer moves the receiver: Multi on one path and the digital input on the other, or in the headphones, work together.

## How

**Main program.** One place works out the jack, muted or not, and Variax silent or not. It runs at power-on (stock leaves the receiver muted until an input
that uses it is selected), when either setting changes (from HX Edit too) and when a path input or a preset changes. Back on the default without
a Digital option it sets the jack again from the current path inputs, or a Variax on Multi would stay silent. Hook the settings write and the boot
init, no polling. Stock sends commands 4 (jack) and 6 (mute) only in the path input function (`0x28118c88`, the branch at `0x28118cf6`).
A short message when a Digital headphone option silences the Variax.

**Silencing the Variax**, in this order:

1. **While running (needed for the table above).** The receiver feeds converter 0 (S/PDIF pair) and converter 2 (Variax pair). Muting converter 2 alone would silence
   every Variax reader on both DSPs without a graph change. **Not checked yet: can it be muted or cut off by itself?** The place would be DSP0's handler of
   command 4 (`0x608cf5` Variax jack, `0x608d26` S/PDIF). The main program's sender takes 0..2; the Floor's DSP ignores 2 (the Rack's AES).
2. **Fallback, fixed in the build:** the Variax pair's eight graph records get the stock type "Silence" (`0x238e`): `0x600002` members 12, 25; `0x600011` 2, 12;
   `0x6001c7` 2, 12; `0x6001c8` 6, 9. Then it is an option on the build page and the Variax is gone in that build.

## How the Rack does it

One receiver too, three jacks (command 4: 0 S/PDIF, 1 Variax, 2 AES/EBU). No setting of its own: global setting 6, the Floor's Digital Output, also picks the
input's jack. One input, "Digital (S/PDIF or AES/EBU)"; Variax and Variax Magnetics stay beside it, the last one selected wins.

## Steps

1. Read up: can converter 2 be muted by itself? Decides between the two ways.
2. S/PDIF in the headphones was never checked on the unit. Needs a build with 8..11 (HPD1 to CE1 have them; CE1 is on the never-flash list).
3. **Done 2026-12-27: it does**, on stock, from the WING, no guitar needed, level exact, both channels (`DIGITAL_IO.md`, "Measured with the WING").
   So the choice AES can be built. Was: does the Variax jack take AES? Measure it first (pin 2 about +7 V; connect nothing if 4 or 5 has a steady voltage), then XLR 2 / 3 / 1 to RJ-45
   5 / 4 / 1, path input Variax. From the Floor's own AES output, then from the WING. If not: "S/PDIF only" still stands.
4. Build, one feature: Digital Input. Then Headphones Monitor's Digital options on top.

## Limits and open points

- One receiver: S/PDIF and AES never at the same time.
- HX Edit keeps its own names for the inputs.
- Stock behaviour is the default, so it could be offered upstream (PMD could not).
- Not known: the converters' delay; how S/PDIF in behaves with a source on its own clock.
