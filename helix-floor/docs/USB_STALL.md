# The Floor's USB stall and the channel slip: what stock 3.80.0 does

2026-12-24. Stock stalls like our builds (USB loop with both cards, round 12: 00:15:14, same kernel line). The traffic was
recorded (floor/auto/usbwatch.c, read with scripts/usb_stall.py), the audio core's code read (Entry 0, segment 0x20000000,
stock 3.80.0). **The stall is reproduced on stock without any audio (below), at the moment the code says. The slip is reproduced on stock too.**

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
- The last proof that the code path above is the one: the build with the fix no longer stalls (below).

A fix is built on stock as a proof of concept (USF1, branch `floor-usb-stall-fix`, USF_TEST1.md; flashed 2026-12-24: 0 stalls in 18,000 busy reads, stock 118 in 9000): a request
counts only while ENDPTSETUPSTAT is still set. In an emulator, with the audio core's own code, stock stalls when an editor
message falls between the request and the moment the task reads it; the fix never does.

## The slip

Stock slips too (2026-12-24, steady tones, every sample checked):

| Run, 10 minutes each unless noted | Slips | Extra words | Late for good (of USB 3..6) |
|---|---|---|---|
| `slip --with-wing`, editor session open, idle | 1 | 1 | none (only the 8th input, not checked) |
| `slip --with-wing --busy` | 2 | 3, then 1 more | USB 6, then USB 5 and 6 |
| `slip --with-wing --digital-out aes` (S/PDIF loop open) | 0 | | |
| `slip`, WING closed | 1 | 3 | USB 6 |
| `digital`, WING closed (tones round the S/PDIF cable) | 1 | | |
| `slip --every 4` (a message about every 4 ms), WING closed | 2 | | |
| `slip --every 20`, WING closed | 2 | | |
| **`slip --closed`: editor session closed, 30 minutes** | **0** | | |
| `slip --closed` again, 60 minutes | **0** | | |
| `slip --digital-out aes`, WING closed, 60 minutes | 2 | | USB 6, then USB 5 and 6 |

Slips come mostly in the first 40 seconds of a run, so the long runs above can't be compared minute by minute. `slip_ab.sh`:
30 runs of one minute, the three kinds in turn (2026-12-24, 08:41 to 09:26, WING closed):

| Runs | Editor session | S/PDIF output | Runs with a slip | Slips |
|---|---|---|---|---|
| `ab*-open` | open, a message about every 4 ms | on | 10 of 10 | 11 |
| `ab*-aes` | open, a message about every 4 ms | off | 9 of 10 | 14 |
| **`ab*-closed`** | **closed** | on | **0 of 10** | **0** |

- **Not the Pi:** in all four recordings every frame it sent was right (`usb_stall.py --data --steady`: 0 of 5.5 million differ).
- **One word too many between the audio core and the DSPs.** During a slip every input holds its left neighbour's sample; it
  ends within 16 frames, one DSP block (the DSP looks for the frame's mark once a block). But the extra word stays: from
  then on the last inputs are a frame behind the others. That is what one extra word in an 8-word frame does.
- **How it can come about** (code of the I2S interrupt, 0x200046d4): it sends one word for each word it receives, 384,000 a
  second, when 4 have come in. The start-up leaves only 4 words on the way, so the hardware's queue to the DSPs is empty by
  then: if the interrupt has to wait longer than one word's time (2.6 us), the hardware sends something of its own, and the
  interrupt never takes a word back. (Corrected 2026-12-24: 21 us, the whole queue of 8 words, was wrong. Seen in the emulator
  with stock's code: `tests/test_usb_click_fix.py`, branch `floor-usb-click-fix`.)
- **Why the slips come early and then stop:** each extra word stays in the queue, so the next slip needs a wait one word
  longer. In the emulator stock slips once or twice in a run, as on the unit.
- **The "Extra words" in the table above are probably too high:** they assume that a run starts in step. The mark of the
  frame starts at a chance place, and a start two words off looks the same in USB 3..6. Then a slip is one word, as in the emulator.
- **What makes it wait:** the USB interrupt. The I2S interrupt has the highest priority (0, USB has 1: 0x200047d0), but the USB
  interrupt switches all interrupts off from its first to its last instruction (0x20001506 to 0x200015f8), so the priority
  is of no use. The more one run of it has to do, the longer the I2S waits.
- **It takes an editor message.** One-minute runs: 19 of 20 slip with the session open, 0 of 10 with it closed (chance: about
  1 in 3 million). In the runs with an idle session every slip has an editor transfer 2.0 to 2.5 ms before the click
  reaches the Pi (4.7 ms round the S/PDIF cable), though these come in only two or three groups a second
  (`usb_stall.py --slip`). In the long runs more messages didn't bring more slips, so something else must meet the message.
  In the emulator it is what the USB interrupt has to do for the message, met by the moment the 4 words are in.
- The WING isn't needed, and neither is the S/PDIF loop: as many slips with the S/PDIF output off (table).
- Open: in 15 of the 30 short runs (5 of them `closed`) USB 5/6, or USB 6 alone, were already a frame late when the check began. The session
  is still open while a `closed` run starts its audio, so this doesn't show whether it takes the editor too.

Fixed in UCF1 (flashed 2026-12-24; UCF_TEST1.md on branch `floor-usb-click-fix`): two words more in the queue, and the I2S interrupt is
let through between two packets of the USB interrupt. No click in 20 one-minute runs with the session open (stock 19 of 20, USF1 16
of 20), nor in one hour with a busy editor. The late USB 5/6 at the start of some runs is still there (4 of 30): another fault.

The digital I/O's clock (measured the same night): DIGITAL_IO.md.

## Another editor does the same: TonePush (stock, 2026-12-24)

`--tonepush`: our session closed, TonePush's command line (0.9.1, on the Pi) the only editor. "watch" is connected and sends a
keep-alive every 0.7 s, "busy" reads all preset names over and over.

| | closed | TonePush watch | TonePush busy |
|---|---|---|---|
| Stalls in 60,000 control reads each | 0 | 0 | 2 |
| Two-minute slip runs with a slip | | 3 of 6 (4 slips) | 7 of 8 (12 slips) |

Runs `checks/stock-tp*` on the Pi. One more run of 1 minute (busy) had none. Three runs didn't start and aren't counted: twice our own
session, opened after a TonePush run, got only 11 of 1024 bytes of a reply (unexplained), once the tones didn't come back as sent.

## What it means in use

Both faults need an open editor session (shown with our scripts and TonePush; Fretwire's service holds one too). With it closed: no stall in 9000 control
reads, no slip in 90 minutes and in ten short runs. So for recording over USB: close the editor. Not tried: HX Edit itself, a Mac or a PC.

## Tests

`floor/auto/usb_hunt.py`, under `watched.sh`; `hunt_queue.sh` runs the slip tests in a row, `slip_ab.sh` the short
runs in turn (`slip_ab.sh PREFIX count` counts them); that is the test for a fixed build:

- `control`, `clock`: done, above.
- `slip`, `digital`: done, above. Runs `checks/stock-*` on the Pi, 2026-12-24.
- `usb_stall.py --data [--steady]` on a recorded slip: was what the Pi sent right?
