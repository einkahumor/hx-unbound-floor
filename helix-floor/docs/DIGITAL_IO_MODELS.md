# Digital I/O in Helix Floor, LT and Rack

Read from the 3.80.0 firmware files with `scripts/models/` (`digital_routing.py`, `digital_readers.py`), 2026-12-24.
**Nothing here has been tested on a unit.** Addresses are DSP or main-program addresses in the stock files.

## In short

- Digital in is **one receiver inside DSP0**. A switch connects it to one jack at a time.
- Everything it receives goes through sample rate converters to the unit's own 48 kHz, whichever jack it came from.
- The "S/PDIF" and "Variax" channels are two copies of the same receiver, so they always carry the same audio.
- **LT = Floor**, including code for the S/PDIF jack it doesn't have. **Rack = Floor + AES/EBU in + word clock in.**
- The graph edits for a digital-in feature are the same on all three. Only main-program addresses differ.
- HX Effects has code for the Variax jack only. HX Stomp and FX wire their DSP differently; not looked into further.

## Input

| Command 4 on port `0x113` (`variax.c`) | Receiver pin | Jack | Models |
|---|---|---|---|
| 0 | PB05 | S/PDIF in | Floor, Rack (LT: code, no jack) |
| 1 | PB06 | Variax | all three |
| 2 | PB08 | AES/EBU in | Rack |

| Command 6 | |
|---|---|
| 1 | receiver muted; sent once at power-on |
| 0 | unmuted; sent together with command 4 |

Both are sent only when a path input is set: Multi, Variax and Variax Mags send 1, S/PDIF sends 0 (on the Rack 0 or 2, by
global setting 6). The other senders are the factory test. So:

- **The last digital input selected wins.** Path 1 on Multi and path 2 on S/PDIF can't both work.
- **From power-on until one of those inputs is selected, digital in is muted** and on the Variax pin.
- Selecting Guitar afterwards doesn't switch it back.

"Variax connected" is only the receiver's lock flag while the Variax pin is selected (DSP `0x608a76`). No reply from a
guitar is needed. In the firmware, an AES signal on the Variax jack is as good as one on S/PDIF. What is open is electrical.

## Signal path

```
jack -> receiver -> converter 0 -> "S/PDIF" pair -> DSP0; to DSP1 on link channels 34 / 35
                 -> converter 2 -> "Variax" pair -> DSP0; to DSP1 on link channels 30 / 31
```

### Every reader (same member numbers on Floor, LT and Rack)

| Where | Used by | Variax pair | S/PDIF pair |
|---|---|---|---|
| composite `0x600002` | DSP0 members 0, 24 (path inputs) | members 12, 25 | 34, 36 |
| composite `0x600011` | DSP0 member 4 | 2, 12 | 18, 20 |
| DSP0 `0x600000` itself | sends to DSP1 | 145, 147 | 132, 134 |
| composite `0x6001c7` | DSP1 members 63, 76 (path inputs) | 2, 12 | 18, 20 |
| composite `0x6001c8` | DSP1 member 223 (Re-amp Src) | 6, 9 | none |

Nothing else in the graph library reads them, apart from the factory test graph (Entry 7). **Multi** is a sum of Guitar,
Aux and Variax channel 0.

**To silence a reader:** set its type to `0x238e` (stock "Silence", writes zeros every block), init count to 0 and DM size
to 0: words 6, 11 and 13 of the 20-word record. Same record size, less memory.

## Output

Port `0x212` (`digitalAudioIo.c`), DSP1. Commands 1, 2, 3 set the transmitter to L6 LINK, S/PDIF or AES/EBU.
**Command 4 is the output's sample rate**, global setting 7: 0 = 44.1, 1 = 48, 2 = 88.2, 3 = 96, 4 = 192 kHz. L6 LINK sets
96 kHz. On the Rack, adding `0x20` selects the external word clock (DAI pin 20).

**Correction:** earlier notes called this command an input selector and concluded that digital in is dead while an L6 LINK
amp is connected. Wrong: only the output is affected.

## Addresses

| | Floor | LT | Rack |
|---|---|---|---|
| Path input function (sends commands 4 and 6) | `0x28118c88` | `0x2811f7d0` | `0x2811cba0` |
| Its branch for Multi | `0x28118cf6` to `0x28118d10` | `0x2811f83e` to `0x2811f858` | `0x2811cc10` to `0x2811cc56` |
| DSP: pin to Variax | `0x608cf5` | `0x608cf5` | `0x608d36` |
| DSP: pin to S/PDIF | `0x608d26` | `0x608d26` | `0x608d67` |
| DSP: pin to AES/EBU | none | none | `0x608d06` |
| DSP number (0 or 1), data word | `0xc7360` | `0xc7352` | `0xc735e` |

## Open

1. Variax jack: pinout, voltages and level. Measure before connecting anything.
2. Delay through the converters.
3. Whether the S/PDIF jack takes a professional AES stream (through a transformer).
