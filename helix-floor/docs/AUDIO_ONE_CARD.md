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

(1) loop-digital failed twice on the case, not the Floor: under Headphones Monitor Multi the phones carry what goes
out Digital (or what comes back on S/PDIF in; the loop can't tell which). The case now sets XLR (158 = 3) like
the other digital cases, and passed 2/2 (stock-dual2).

Runs in `~/floor-ce/checks/` on the Pi. The kernel log (since the Pi's boot on 2026-12-19) holds no other
`cannot get freq` lines: 3 in the 01:00 hour, 1 at 07:31, all BT1. Until 2026-12-21 PiPedal kept the HELIX card
open, so it was seldom reopened.

## What it shows

1. **The stalls need only the Floor's own USB audio.** HELIX alone reproduces them; WING alone never stalled and
   never dropped a session in 57 cases, with the editor session open the whole time.
2. **Stock didn't stall: 0 in about 230 HELIX opens, against BT1's 4 in about 180.** At BT1's rate (about 2 % an
   open), 0 in 230 has a chance of about 1 %. So the cause is most likely in BT1 (SPMN: boot screen, NAM Pedal / Lite,
   DSP meter + Focus View + pictures, real-gear names), not in the rig or the Pi. Not proof: the runs were at
   different hours on the same Pi boot.
3. Every routing the checks cover works the same on BT1 and stock. in-return4's one failure (BT1 run 4) didn't
   come back: it passed 3/3 WING only on BT1, 2/2 and 3/3 on stock. It sits close to the Aux limit
   (Return 4's overtones in the 6..12 kHz band).

## Next (the owner's call)

- Which part of BT1 does it: the HELIX-only loop x 10 on CE1 (more features), then on builds with one part each
  (S, P, M, N), until one stalls.
- Before every install: `preflash.py apply` (owner's rule, 2026-12-23).
