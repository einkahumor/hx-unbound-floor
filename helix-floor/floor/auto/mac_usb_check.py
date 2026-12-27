"""Clicks and hangs with HX Edit open, on the Mac (docs/USB_STALL.md: both are stock 3.80.0 faults that need an open editor session).

  usb_route.py                                    on the Pi first: path 1 USB 3/4 -> USB 1/2, path 2 USB 5/6 -> USB 3/4 in the empty
                                                  scratch preset's edit buffer (never saved); then the cable goes to the Mac
  mac_usb_check.py clicks [--minutes 10]          steady tones into USB 3..6, every sample that comes back is checked
  mac_usb_check.py opens [--count 200]            opens the Floor's audio again and again; an open over 1 s counts as a hang
  mac_usb_check.py selftest                       no device: a loopback in the program, without and with two clicks put in
  mac_usb_check.py allowed                        may this terminal record? (System Settings > Privacy & Security > Microphone)

Needs: pip install sounddevice; the terminal's microphone permission. HX Edit stays open and gets work that leaves the preset
alone: File > Create Backup, again and again. This script uses the Mac's audio only and never talks to the Floor's editor port."""
import argparse
import os
import queue
import sys
import threading
import time

import numpy as np
import sounddevice as sd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usb_hunt as uh                                      # noqa: E402  (its tones and its comparison)

RATE = uh.RATE


def device(name):
    found = [i for i, d in enumerate(sd.query_devices()) if name.lower() in d["name"].lower()
             and d["max_input_channels"] >= 8 and d["max_output_channels"] >= 8]
    if len(found) != 1:
        sys.exit(f"{len(found)} devices named like {name!r}:\n{sd.query_devices()}")
    return found[0]


def stream(dev, channels, callback):
    how = sd.CoreAudioSettings(change_device_parameters=True, fail_if_conversion_required=True)      # (48 kHz, sample for sample)
    return sd.Stream(device=dev, samplerate=RATE, channels=channels, dtype="float32", latency="high", callback=callback,
                     extra_settings=how)


class Loop:
    """selftest: what goes out comes back 512 frames later, 20 times as fast as real."""
    def __init__(self, dev, channels, callback):
        self.cb, self.ch, self.on = callback, channels, False

    def run(self):
        last = np.zeros((512, self.ch), np.float32)
        while self.on:
            out = np.zeros((512, self.ch), np.float32)
            self.cb(last, out, 512, None, None)
            last = out
            time.sleep(512 / RATE / 20)

    def __enter__(self):
        self.on = True
        threading.Thread(target=self.run, daemon=True).start()

    def __exit__(self, *x):
        self.on = False


def clicks(dev, minutes, channels=8, put=None, fault=()):
    """put: which output each of the 8 tones goes to (selftest: the loopback has no paths). fault: frames where one is left out."""
    ref = uh.steady().astype(np.float32)
    out = np.zeros((RATE, channels), np.float32)
    for i, o in (put or {i: i for i in range(8)}).items():
        out[:, o] = ref[:, i]
    q, at, odd = queue.Queue(), [0, 0], []

    def callback(indata, outdata, frames, when, status):
        if status:
            odd.append((at[0], str(status)))               # (the Mac itself was late: not the Floor's fault)
        k = at[0] + at[1] + np.arange(frames)
        if any(at[0] <= f < at[0] + frames for f in fault):
            at[1] += 1
        outdata[:] = out[k % RATE]
        at[0] += frames
        q.put(indata[:, :4].copy())
    n, start, prev, pos0, behind, second, have = 0, 3, None, None, None, 0, np.zeros((0, 4), np.float32)
    seen, end = 0, time.monotonic() + minutes * 60 + start
    with stream(dev, channels, callback):
        while time.monotonic() < end:
            try:
                have = np.concatenate([have, q.get(timeout=3)])
            except queue.Empty:
                uh.say("HANG: no audio for 3 s")
                return n + 1
            if len(have) < RATE:
                continue
            x, have = have[:RATE].astype(np.float64), have[RATE:]
            second += 1
            if second < start:
                prev = x[-2:]
                continue
            if second == start:
                pos0, err = uh.place(x)
                uh.say(f"levels {[round(20 * float(np.log10(np.abs(x[:, o]).max() + 1e-12)), 1) for o in range(4)]} dBFS, phase error {err:.1e}")
                if err > .01:
                    sys.exit("the tones don't come back as sent: the preset with the paths isn't loaded (usb_route.py), or no microphone permission")
                behind, prev = uh.late(x, pos0), x[-2:]
                continue
            bad, prev = uh.wrong(prev, x), x[-2:]
            seen += 1
            late = [s for f, s in odd if 0 <= second * RATE - f < 3 * RATE]
            if len(bad):
                if late:
                    uh.say(f"second {second}: {len(bad)} wrong samples while the Mac was late ({late[0]}): not counted")
                else:
                    n += 1
                    uh.say(f"CLICK {n} in second {second}: samples {bad[0]}..{bad[-1]}")
            elif uh.late(x, pos0) != behind:
                behind = uh.late(x, pos0)
                uh.say(f"from now on USB 3..6 are behind by {behind} frames")
            if seen % 60 == 0:
                uh.say(f"{seen // 60} min: {n} clicks")
    print(f"clicks: {n} in {seen} s checked; the Mac was late {len(odd)} times")
    return n


def opens(dev, count, channels=8):
    slow, times = 0, []
    for k in range(count):
        first = []

        def callback(indata, outdata, frames, when, status):
            outdata[:] = 0
            if not first:
                first.append(time.monotonic())
        t = time.monotonic()
        with stream(dev, channels, callback):
            while not first and time.monotonic() - t < 15:
                time.sleep(.005)
            time.sleep(.3)
        times.append((first[0] if first else t + 15) - t)
        if times[-1] > 1:
            slow += 1
            uh.say(f"HANG {slow} at open {k + 1}: {times[-1]:.1f} s")
        if (k + 1) % 50 == 0:
            uh.say(f"{k + 1} opens: {slow} hangs, usual {np.median(times):.2f} s, longest {max(times):.2f} s")
    print(f"opens: {slow} hangs in {count}")
    return slow


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("clicks", "opens", "selftest", "allowed"))
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--device", default="Helix")
    a = ap.parse_args()
    if a.what == "selftest":
        stream = Loop                                      # noqa: F811
        put = {i: o for o, i in uh.ROUTES.items()}
        got = clicks(0, .1, 16, put), clicks(0, .1, 16, put, (6 * RATE + 100, 9 * RATE + 7)), opens(0, 5, 16)
        print("selftest:", "PASS" if got == (0, 2, 0) else f"FAIL {got}")
        sys.exit(got != (0, 2, 0))
    if a.what == "allowed":
        x = sd.rec(RATE, samplerate=RATE, channels=1, device=[i for i, d in enumerate(sd.query_devices()) if "Microphone" in d["name"]][0], blocking=True)
        print("microphone:", "allowed" if np.any(x) else "NOT allowed (silence)")
        sys.exit(not np.any(x))
    d = device(a.device)
    sys.exit(1 if (clicks(d, a.minutes) if a.what == "clicks" else opens(d, a.count)) else 0)
