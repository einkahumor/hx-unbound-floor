# Audio checks one sound card at a time

2026-12-23, owner's request: find out whether the Floor's USB stalls seen on BT1 need both sound cards open.

## The stall

Now and then, opening the Floor's USB audio (ALSA card HELIX) makes its USB stop answering for about 5 s. The Pi's
kernel logs `usb 3-2: 3:1: cannot get freq (v2/v3): err -110` (a sample-rate request on the control endpoint timed
out), and the editor session misses its heartbeat and drops. `audio_check.py` reopens the session and runs the case
again (1e01def), so a stall costs a retry, not a result.

## How

`audio_check.py --only HELIX|WING` opens one card only, plays only its sources, records and judges only its outputs.
`--repeat N` runs the selection N times. After each case the kernel log is read for USB audio errors.

```bash
cd ~/floor-ce
.venv/bin/python audio_check.py run usb-loop --only HELIX --repeat 5   # USB in -> DSP -> USB out, WING closed
.venv/bin/python audio_check.py run analog --only WING --repeat 3      # analog + S/PDIF, HELIX closed (USB = control)
.venv/bin/python audio_check.py run stock --repeat 2                   # every case stock firmware can run, both cards
```

- **usb-loop** (8 cases): every USB input pair (3/4, 5/6, 7/8) to every USB output pair (1/2, 3/4, 5/6), over both
  paths; USB 3/4 out Digital, back on S/PDIF in, to USB 5/6; Aux to USB 3/4; Re-amp Src (160 / 161) = Aux, so USB 7/8
  carry the WING's pink noise. Re-amp Src offers only Guitar, Aux, Variax, Variax Mags and Mic: no Digital or USB
  source, so with the WING closed, Aux is the only signal USB 7/8 can carry.
- **analog** (19 cases): the inputs, outputs, S/PDIF loop, Headphones Monitor 1..3 and volume knob cases with no USB
  source; their USB outputs go unjudged.
- **stock** (36 cases): everything but Hard Gate Key and Headphones Monitor 4..11; includes usb-loop and reamp-swap.

## A failed case's files (since 2026-12-23, after BT2's run)

`--out DIR` (default `checks/audio-<time>`) gets, for each failed case and for any case with a dropped session, a kernel
USB error or an xrun:

- `<case>.npz`: the recordings, one array per output, 48 kHz.
- `<case>.json`: all that is needed to run it again. Every tone that played (card, channel, Hz, level), the aplay / arecord
  commands with their times, every sound stream open on the Pi with its program, the case, the cases before it, the
  firmware's tag, kernel lines, xruns; and, **read back from the Floor before anything was changed**, both paths' inputs,
  outputs, levels, splits and blocks and the global settings that touch audio.
- `<case>.preset`: the Floor's edit buffer as it was.

`audio_check.py run --again <case>.json [--repeat N]` runs it again with the same cards, and says what in the Floor's
routing or settings differs from then. Not covered: a stall that ends the session before the Floor could be read (the
.json then has what was asked for, not a read-back).

**The WING too** (`wing_read.py`, over the network, OSC on UDP 2223, read only): every setting at the start of the run in
`wing.json`; in the case's `.json`, the outputs in use with their sources and those sources' settings, and whatever had
changed since the start. `--again` lists what differs on the WING as well. By its settings on 2026-12-23, the Floor's
inputs hang on stage box A: outputs 17 / 18 = USB 1 / 2 (Guitar, Mic), 21..24 = USB 5..8 (Return 1..4), and 19, between
them, OSC 1 = pink noise at -16.5 dB: the Aux feed. The WING's USB 1..10 to the Pi come from box A's inputs 1..10.
These are settings, not meters: a stray tone's level is in the recording.

## Results

| Firmware | Cards | Run | Cases | Result | HELIX opens | Stalls | Sessions dropped |
|---|---|---|---|---|---|---|---|
| BT1 | both | bt1-audio3..5 (01:00-01:31) | 27, about 4 runs | 26/27 (run 5) | about 100 | 3 | 3 |
| BT1 | HELIX only | bt1-usbonly1 (07:29) | 8 x 5 | 40/40 | 80 | 1 (07:31:07) | 1 |
| BT1 | WING only | bt1-wingonly1 (07:36) | 19 x 3 | 57/57 | 0 | 0 | 0 |
| stock 3.80.0 | both | stock-dual1 (08:06) | 36 x 2 | 70/72 (1) | 148 | 0 | 0 |
| stock 3.80.0 | HELIX only | stock-usbonly1 | 8 x 5 | 40/40 | 80 | 0 | 0 |
| stock 3.80.0 | WING only | stock-wingonly1 | 19 x 3 | 57/57 | 0 | 0 | 0 |
| stock 3.80.0 | both | stock-dual2 (08:29) | loop-digital x 2 | 2/2 | 4 | 0 | 0 |
| CE1 | HELIX only | ce1-usbonly1 (08:53) | 8 x 10 | 76/80 (2) | 160 | 0 | 0 |
| BT2 (upstream's base, no options, + tag) | HELIX only | bt2-usbonly1 (11:37) | 8 x 10 | 77/80 (3) | 160 | 0 | 0 |
| BT1 | HELIX only | bt1-usbonly2 (20:26) | 8 x 10 | 80/80 (4) | 160 | 0 | 0 |
| **BT1** | **both** | bt1-loopdual1 (20:38) | 8 x 10 | 77/80 (4) | about 162 | **4** | 4 |

(1) loop-digital failed twice on the case, not the Floor: under Headphones Monitor Multi the phones carry what goes
out Digital (or what comes back on S/PDIF in; the loop can't tell which). The case now sets XLR (158 = 3) like
the other digital cases, and passed 2/2 (stock-dual2).

(2) Not stalls, and nothing on the WING: the check's own mistake. It took single bins of the Aux pink noise for tones
(797, 1307 and 2903 Hz on CE1, 797 Hz on BT2). The first kept recording (BT1, 1811 Hz) settled it: level and phase wander
like at any other frequency, and pink noise alone fails about 4 % of such cases in a simulation. CE1's and BT2's have no
recordings, so for them it is by far the likeliest reading, not shown. Fixed in 9433e9e (a tone
must stand 15 dB, not 10, over the noise round it).

(3) Not stalls either. loop-aux in round 8 is the mistake of (2). loop-c in round 6 and
loop-b in round 7: the 6..12 kHz band at -73 to -81 dBFS on all four outputs (limit -95; the pink noise reads about -36),
so probably a short click, in the Floor's USB audio or an xrun on the Pi. The check then kept neither the recording nor
what aplay / arecord print, so it can't be told. No other loop run showed one: 0 in 120 cases that could, BT2 2 in 60.
BT1's two loops the same evening had none either.

(4) After the recordings were judged again with the fixed rule (the runs' own lines: 79/80 and 76/80; one false tone each).
The three FAILs left are the stall itself: playback to the Floor hung for 5 s, the WING's 5 s of tones were over when the
recording began, so Guitar and Mic were "missing" on USB 7/8.

Runs in `~/floor-ce/checks/` on the Pi. The kernel log (since the Pi's boot on 2026-12-19) holds no other
`cannot get freq` lines: 8 in all, every one on BT1 (3 in the 01:00 hour, 1 at 07:31, 4 from 20:38 to 20:52). Until 2026-12-21 PiPedal kept the HELIX card
open, so it was seldom reopened.

## What it shows

1. **The stall comes when playback to the Floor is opened.** All four caught in bt1-loopdual1 are the same: aplay opens
   HELIX, the Floor's USB answers nothing more (the editor session too), and 5.0 to 5.2 s later the kernel gives up on its
   sample-rate request (err -110). Recording had not begun. The WING's settings hadn't changed, the Pi was idle (load
   0.1), aplay / arecord reported no xruns.
2. **On BT1 it comes almost only with both cards open:** 7 in about 262 opens with both (3 the night before, 4 this
   evening), 1 in 240 with HELIX alone. (The WING and the Floor share the Pi's USB controller; the WING's stream is large:
   48 channels each way.) So it is not that night's: it came back 19 hours later.
3. **Stock didn't, with both cards: 0 in 152.** At BT1's rate (about 2.7 % an open) that has a chance of about 2 %. So
   something in BT1 most likely matters, but not proven: one stock run, at another hour.
4. **CE1 and BT2 have only run with HELIX alone** (0 in 160 each), where BT1 hardly stalls either (at 1 in 240, none in 160
   is what one expects). Those runs say nothing about the options S / P / M / N, the base or CE1's older tree. An earlier
   version of this page read them as "CE1 and BT2 don't stall": withdrawn.
5. Every routing the checks cover works the same on BT1 and stock. in-return4's one failure (BT1 run 4) didn't come back: it
   passed 3/3 WING only on BT1, 2/2 and 3/3 on stock. It sits close to the Aux limit (Return 4's overtones in the 6..12 kHz
   band).

## The suspect: the metronome's part in the audio core (read from the code, not proven)

- The failing request is about interface 3, the Floor's recording side. The Pi switches it on together with playback
  (playback takes its timing from it), so opening playback alone is enough.
- USB audio on / off and the USB control requests are handled by the audio core (the LPC43xx's M0, Entry 0's segment
  0x20000000).
- `helix-floor/scripts/seg_diff.py` against stock: **CE1's audio core is stock, byte for byte. BT1's and BT2's are equal
  and differ from stock** by the metronome's parts only (stage_metro.py, in every upstream mix and web build since PR
  #86, 2026-12-19): the keep-alive (m4/m0_idle.s: hooks at 0x200034b4 in the stream start, 0x200009b8 the stop pointer,
  0x200009a6 the start-up's end) and the click engine (m0_click.s).
- Stock stops the I2S when no USB stream is open. The keep-alive leaves it running all the time, then stops and restarts it
  inside the stream start: the moment the stall comes. It does so whether or not the metronome is switched on in Global
  Settings.
- How it would hang is not found. Look A (L) brings the same keep-alive for its level meters.
- If this is it, BT2 stalls like BT1 with both cards, and stock and CE1 don't.

## Next (the owner's call)

- **BT1's mix without the metronome** (`METRONOME=0 ... --mix SPMN --tag BT3`), then `run usb-loop --repeat 10` with both
  cards. One change from a build known to stall, so it tells more than BT2 with both cards: none in 160 (about 1 to 2 %
  chance at BT1's rate) means the metronome's part does it; a stall clears it.
- Then the fix: the keep-alive only while the metronome is on (or Look A's meters need it), so the stream start is stock's
  otherwise; the same test again; upstream.
- CE1 with both cards the same way, and stock once more, to firm up points 3 and 4.
- Any stall test from now on: both cards.
- BT2's two clicks: not seen again; the next one will have its recording.
- Before every install: `preflash.py apply` (owner's rule, 2026-12-23).
