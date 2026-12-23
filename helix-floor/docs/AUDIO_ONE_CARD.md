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
them, OSC 1 (so most likely the Aux feed's pink noise). The WING's USB 1..10 to the Pi come from box A's inputs 1..10.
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

(1) loop-digital failed twice on the case, not the Floor: under Headphones Monitor Multi the phones carry what goes
out Digital (or what comes back on S/PDIF in; the loop can't tell which). The case now sets XLR (158 = 3) like
the other digital cases, and passed 2/2 (stock-dual2).

(2) Not stalls: in rounds 6 and 10 the Aux feed itself carried a tone for a few seconds (797 Hz, 1307 Hz, 2903 Hz
and 1307 Hz, at -52 to -58 dBFS, judged as Return 2 / Return 4 / USB 6), seen only in the two cases that route Aux
(loop-aux, loop-reamp-aux). Nothing on the Pi played them: the WING card was closed, the only player was the run's
own HELIX aplay. Something on the WING side put sound on the Aux bus now and then (cause unknown); the same cases
passed 5/5 on BT1 and stock earlier that morning.

(3) Not stalls either. loop-aux in round 8: Return 2's tone on the Aux feed (-49 dBFS), as in (2). loop-c in round 6 and
loop-b in round 7: the 6..12 kHz band at -73 to -81 dBFS on all four outputs (limit -95; the pink noise reads about -36),
so probably a short click, in the Floor's USB audio or an xrun on the Pi. The check keeps neither the recording nor
what aplay / arecord print, so it can't tell. No other loop run showed one: 0 in 120 cases that could, BT2 2 in 60.

Runs in `~/floor-ce/checks/` on the Pi. The kernel log (since the Pi's boot on 2026-12-19) holds no other
`cannot get freq` lines: 3 in the 01:00 hour, 1 at 07:31, all BT1. Until 2026-12-21 PiPedal kept the HELIX card
open, so it was seldom reopened.

## What it shows

1. **The stalls need only the Floor's own USB audio.** HELIX alone reproduces them; WING alone never stalled and
   never dropped a session in 57 cases, with the editor session open the whole time.
2. **Stock and CE1 didn't stall: stock 0 in about 230 HELIX opens, CE1 0 in 160, against BT1's 4 in about 180.** At BT1's rate (about 2 % an
   open), 0 in 230 has a chance of about 1 %, 0 in 160 about 3 %. So the cause is most likely in BT1, not in the rig
   or the Pi; and as CE1 (more features, our older tree) doesn't stall, most likely in what BT1 has and CE1 hasn't:
   upstream's code since CE1's base (BT1 = upstream d2aa6b1 + build tags, mix SPMN). Not proof: the runs were at
   different hours on the same Pi boot.
3. Every routing the checks cover works the same on BT1 and stock. in-return4's one failure (BT1 run 4) didn't
   come back: it passed 3/3 WING only on BT1, 2/2 and 3/3 on stock. It sits close to the Aux limit
   (Return 4's overtones in the 6..12 kHz band).

4. **BT2 (BT1's tree without the four options) didn't stall: 0 in 160.** That points to an option (S, P, M or N) or
   its combination with the base, but weakly: BT1 stalled once in 80 opens with HELIX alone (3 of its 4 stalls came
   with both cards, in one hour of one night). At that rate, none in 160 has a chance of about 13 %; at BT1's overall
   rate, about 3 %. The same limit holds for CE1's 0 in 160.

## Next (the owner's call)

- **First: BT1 again with the same loop (HELIX x 10, then both cards)**, to see that it still stalls. If it doesn't, the
  stalls were that night's, not BT1's, and one-option builds would find nothing.

- Which part of BT1 does it: CE1 and BT2 done (no stall; BT2 also carries the tag). If BT1 stalls again: builds with one
  or two of the options (S, P, M, N) of upstream's tree, until one stalls.
- `audio_check.py`: keep a failed case's recordings and print the xruns aplay / arecord report.
- Aux feed: find what put tones on the WING's Aux bus (CE1 run, 08:59 and 09:04); save a failed case's recordings so
  the next one can be looked at.
- Before every install: `preflash.py apply` (owner's rule, 2026-12-23).
