#!/usr/bin/env python3
"""Whose samples are the wrong ones? Reads a case kept by floor/auto/audio_check.py (<case>.npz + <case>.json).

A click on a USB output is a digital copy of what went wrong in the Floor. The tones are known (the .json has them), so
every sample of a USB output that carries one tone can be predicted; where it differs, this names the USB input channel
whose sample is there instead.

    python helix-floor/scripts/usb_slip.py checks/<run>/<case>.json

Needs numpy, and two USB outputs that carry one USB tone each (loop-a..e): they fix the place in the played file.
"""
import json
import sys

import numpy as np

TOL = 2e-6          # the recording is 24 bit; a predicted sample matches to about 1e-7


def fit(x, hz, rate, keep):
    n = np.arange(len(x))
    a = np.c_[np.sin(2 * np.pi * hz * n / rate), np.cos(2 * np.pi * hz * n / rate)]
    with np.errstate(all="ignore"):
        q = np.linalg.lstsq(a[keep], x[keep], rcond=None)[0]
        return a @ q, float(np.arctan2(q[1], q[0]))


def main(path):
    case = json.load(open(path))
    rec = np.load(path[:-5] + ".npz")
    sig = {k: v for k, v in case["signals"].items() if v["card"] == "HELIX"}
    outs = {o: e[0] for o, e in case["definition"]["expect"].items()
            if o.startswith("USB") and len(e) == 1 and e[0] in sig}
    if len(outs) < 2:
        sys.exit("needs two USB outputs with one USB tone each")
    wrong, phases = {}, {}
    for out, src in outs.items():
        x, s = rec[out].astype(float), sig[src]
        keep = np.ones(len(x), bool)
        for _ in range(3):                                    # leave the wrong samples out of the fit
            want, phase = fit(x, s["hz"], s["rate"], keep)
            keep = np.abs(x - want) < max(TOL, 6 * np.median(np.abs(x - want)))
        bad = np.where(np.abs(x - want) > 1e-4)[0]
        wrong[out], phases[src] = bad, phase
        print(f"{out} (should carry {src}): {len(bad)} wrong samples of {len(x)}"
              + (f", {bad[0]}..{bad[-1]}" if len(bad) else ""))
    # where in the played file the recording begins: every tone starts at phase 0 there
    any_sig = next(iter(sig.values()))
    t = np.arange(int(any_sig["seconds"] * any_sig["rate"]))
    err = sum(np.abs(np.angle(np.exp(1j * (2 * np.pi * sig[s]["hz"] * t / sig[s]["rate"] - p)))) for s, p in phases.items())
    start = int(np.argmin(err))
    print(f"the recording begins at sample {start} of the file (or a whole second away; phase error {err[start]:.1e})")
    for out, bad in wrong.items():
        for i in bad[:4]:
            hits = [f"{s} frame {d:+d}" for s, v in sig.items() for d in range(-3, 4)
                    if abs(10 ** (v["dbfs"] / 20) * np.sin(2 * np.pi * v["hz"] * (start + i + d) / v["rate"])
                           - rec[out][i]) < 1e-5]
            print(f"  {out} sample {i}: {rec[out][i]:+.6f} = {', '.join(hits) or 'no USB input'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
