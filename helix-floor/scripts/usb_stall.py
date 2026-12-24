#!/usr/bin/env python3
"""Reads a usbwatch recording (floor/auto/usbwatch.c, pcap link type 220).

  usb_stall.py FILE.pcap              the slowest control request to the Floor, and what every endpoint of the Floor and
                                      the WING did before, during and after it (who stopped answering, who started again)
  usb_stall.py FILE.pcap --data [--steady]
                                      is what the Pi sent to the Floor right? Every 8-channel frame of each playback
                                      is compared with the tones audio_check.py plays (USB 3..8): a frame that differs is
                                      the Pi's fault, a click without one is made later, in the Floor. --steady: the
                                      tones of usb_hunt.py slip / clock (without a break)
  usb_stall.py FILE.pcap --race       a run of usb_hunt.py control: which requests stall? For every read, the time from
                                      its start to the next message on the editor's endpoints, and how many stall by it
  usb_stall.py FILE.pcap --slip 0:2083,1:2357
                                      where in the Floor's own stream do steady tones break (output from 0 : Hz), and what
                                      else was on the wire round it? Also how often editor messages come in this
                                      recording, to judge a coincidence

Needs numpy.
"""
import argparse
import datetime
import sys

import numpy as np

HDR = np.dtype([("id", "<u8"), ("type", "S1"), ("xfer", "u1"), ("ep", "u1"), ("dev", "u1"), ("bus", "<u2"), ("fs", "S1"),
                ("fd", "S1"), ("sec", "<i8"), ("usec", "<i4"), ("status", "<i4"), ("length", "<u4"), ("cap", "<u4"),
                ("setup", "V8"), ("interval", "<i4"), ("frame", "<i4"), ("flags", "<u4"), ("ndesc", "<u4")])
ISO = np.dtype([("status", "<i4"), ("off", "<u4"), ("len", "<u4"), ("pad", "<u4")])
KIND = {0: "audio", 1: "interrupt", 2: "control", 3: "bulk"}
HZ = [0, 0, 2083, 2357, 2621, 2903, 3181, 3457]             # audio_check.SOURCES, USB 1..8 (1 and 2 stay silent)
RATE, LEVEL, SECONDS = 48000, .1, 5.0
FULL = (1 << 31) - 1


def records(path):
    raw = np.memmap(path, np.uint8, "r")
    if raw[:4].tobytes() != b"\xd4\xc3\xb2\xa1" or int.from_bytes(raw[20:24].tobytes(), "little") != 220:
        sys.exit("not a usbwatch recording")
    at = 24
    while at + 16 <= len(raw):
        n = int.from_bytes(raw[at + 8:at + 12].tobytes(), "little")
        if at + 16 + n > len(raw):
            break
        h = np.frombuffer(raw[at + 16:at + 80], HDR)[0]
        yield h, raw[at + 80:at + 16 + n]
        at += 16 + n


def when(t):
    return datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")


def floor_dev(recs):
    """The Floor is the device whose audio was kept whole."""
    for h, d in recs:
        if h["xfer"] == 0 and h["cap"] > 16 * h["ndesc"] and len(d) == h["cap"]:
            return int(h["dev"])
    sys.exit("no audio of the Floor in the recording")


def stall(path):
    recs = [(h, None) for h, d in records(path)]
    dev = floor_dev(records(path))
    t = np.array([h["sec"] + h["usec"] / 1e6 for h, _ in recs])
    open_, slow = {}, []
    for h, x in zip((r[0] for r in recs), t):
        if h["dev"] == dev and h["xfer"] == 2:
            if h["type"] == b"S":
                open_[int(h["id"])] = (x, bytes(h["setup"]))
            elif int(h["id"]) in open_:
                a, s = open_.pop(int(h["id"]))
                slow.append((x - a, a, x, s, int(h["status"])))
    slow.sort(reverse=True)
    print(f"{len(recs)} events, {when(t[0])} .. {when(t[-1])}; the Floor is device {dev}")
    print("control requests to the Floor, slowest first:")
    for took, a, b, s, st in slow[:5]:
        print(f"  {when(a)}  {took * 1000:8.1f} ms  status {st:4d}  type {s[0]:02x} request {s[1]:02x} "
              f"value {s[3]:02x}{s[2]:02x} index {s[5]:02x}{s[4]:02x} length {s[6] | s[7] << 8}")
    if not slow:
        return
    took, a, b, _, _ = slow[0]
    print(f"\nanswers (completions without an error) by endpoint round the slowest, {when(a)} .. {when(b)}:")
    ends = {}
    for (h, _), x in zip(recs, t):
        if h["type"] == b"C":
            ends.setdefault((int(h["dev"]), int(h["xfer"]), int(h["ep"])), []).append((x, int(h["status"])))
    for (d, x, ep), c in sorted(ends.items(), key=lambda e: (e[0][0] != dev, e[0])):
        ok = np.array([v for v, st in c if st == 0])
        err = {}
        for v, st in c:
            if st and a - 1 <= v <= b + 1:
                err[st] = err.get(st, 0) + 1
        inside = ok[(ok > a) & (ok < b)]
        last, first = ok[ok <= a], ok[ok >= b]
        print(f"  {'Floor' if d == dev else f'device {d}':9s} {KIND[x]:9s} {'in ' if ep & 128 else 'out'} {ep & 15}: "
              f"last before {(last[-1] - a) * 1000 if len(last) else float('nan'):9.1f} ms, {len(inside):6d} during"
              + (f" (first +{(inside[0] - a) * 1000:.1f} ms, last +{(inside[-1] - a) * 1000:.1f} ms)" if len(inside) else "")
              + f", first after its end {(first[0] - b) * 1000 if len(first) else float('nan'):9.1f} ms"
              + (f"; errors {err}" if err else ""))


def wanted():
    n = int(SECONDS * RATE)
    k = np.arange(n) / RATE
    a = np.stack([LEVEL * np.sin(2 * np.pi * f * k) if f else np.zeros(n) for f in HZ], 1)
    ramp = np.minimum(1, np.minimum(np.arange(n), n - 1 - np.arange(n)) / (.02 * RATE))
    return np.round(a * ramp[:, None] * FULL).astype("<i4")


def data(path, steady=False):
    dev, plays, last = floor_dev(records(path)), [], None
    bad_len = 0
    for h, d in records(path):
        if h["dev"] != dev or h["xfer"] or h["ep"] & 128 or h["type"] != b"S":
            continue
        t = h["sec"] + h["usec"] / 1e6
        iso = np.frombuffer(d[:16 * h["ndesc"]], ISO)
        body = d[16 * h["ndesc"]:]
        if last is None or t - last > .3:
            plays.append((t, []))
        last = t
        for i in iso:
            bad_len += int(i["len"]) % 32 != 0
            plays[-1][1].append((t, body[i["off"]:i["off"] + i["len"]]))
    want = wanted() if not steady else np.round(np.stack(
        [LEVEL * np.sin(2 * np.pi * f * np.arange(RATE) / RATE) for f in HZ], 1) * FULL).astype("<i4")
    print(f"packets that aren't whole frames: {bad_len}")
    for t, parts in plays:
        times = np.concatenate([np.full(len(p) // 32, x) for x, p in parts])
        x = np.frombuffer(b"".join(p.tobytes() for _, p in parts), "<i4").reshape(-1, 8)
        sizes = np.bincount([len(p) // 32 for _, p in parts])
        some = np.where(np.abs(x[:, 2:]).max(1) > 0)[0]
        print(f"playback from {when(t)}: {len(x)} frames; packets by frames in them: "
              + ", ".join(f"{i}: {n}" for i, n in enumerate(sizes) if n))
        if not len(some):
            continue
        if steady:                                           # (the second repeats: one place in it fits all the frames)
            best = None
            for i0 in some[len(some) // 2:][:50]:            # (a wrong frame can't be the key: try a few)
                for k in np.where((want == x[i0]).all(1))[0]:
                    diff = (x[some[0]:some[-1] + 1] != want[(np.arange(some[0], some[-1] + 1) - i0 + k) % RATE]).any(1)
                    if best is None or diff.sum() < best.sum():
                        best = diff
            if best is None:
                print("  not usb_hunt.py's steady tones")
                continue
            print(f"  frames {some[0]}..{some[-1]} against the steady tones: {int(best.sum())} differ")
            for i in (np.where(best)[0] + some[0])[:8]:
                print(f"    {when(times[i])} frame {i}: sent {(x[i] / FULL).round(5).tolist()}")
            continue
        # the place in the file: match one window, then compare all of it
        i0 = int(some[len(some) // 2])
        key = x[i0:i0 + 8]
        hit = [k for k in np.where((want == key[0]).all(1))[0] if (want[k:k + 8] == key).all()]
        near = [k for k in hit if 0 <= k - i0 + len(x) and (want[max(0, k - i0):][:1] is not None)]
        if not near:
            print("  not audio_check.py's tones")
            continue
        best = None
        for k in near:                                       # (the tones repeat every second)
            off = k - i0
            lo, hi = max(0, -off), min(len(x), len(want) - off)
            diff = (x[lo:hi] != want[lo + off:hi + off]).any(1)
            if best is None or diff.sum() < best[0]:
                best = (int(diff.sum()), off, lo, hi, diff)
        n, off, lo, hi, diff = best
        rest = np.concatenate([x[:lo], x[hi:]])
        print(f"  frames {lo}..{hi - 1} against the file from its frame {lo + off}: {n} differ; outside it "
              f"{int(np.abs(rest).max(1).astype(bool).sum()) if len(rest) else 0} frames not silent")
        for i in (np.where(diff)[0] + lo)[:8]:
            print(f"    {when(times[i])} frame {i}: sent {(x[i] / FULL).round(5).tolist()}, file "
                  f"{(want[i + off] / FULL).round(5).tolist()}")


def race(path):
    recs = [h for h, _ in records(path)]
    dev = max({int(h["dev"]) for h in recs if h["xfer"] == 3}, key=lambda d: sum(h["dev"] == d for h in recs))
    recs = [h for h in recs if h["dev"] == dev]
    t = np.array([h["sec"] + h["usec"] / 1e6 for h in recs])
    bulk = {ep: np.array([x for h, x in zip(recs, t) if h["xfer"] == 3 and h["type"] == b"C" and h["ep"] == ep
                          and h["status"] == 0]) for ep in sorted({int(h["ep"]) for h in recs if h["xfer"] == 3})}
    open_, reads = {}, []
    for h, x in zip(recs, t):
        if h["xfer"] == 2 and h["type"] == b"S" and h["ep"] & 128:
            open_[int(h["id"])] = x
        elif h["xfer"] == 2 and int(h["id"]) in open_:
            reads.append((open_.pop(int(h["id"])), int(h["status"]) != 0))
    at, bad = np.array([r[0] for r in reads]), np.array([r[1] for r in reads])
    print(f"{len(reads)} control reads, {int(bad.sum())} stalls")
    edges = [0, .02, .04, .06, .08, .1, .12, .15, .2, .3, .5, 1, 5, 1e9]
    for ep, b in bulk.items():
        k = np.searchsorted(b, at)
        gap = np.where(k < len(b), b[np.minimum(k, len(b) - 1)] - at, 1e6) * 1000
        print(f"\nnext message done on the editor's endpoint {'in' if ep & 128 else 'out'} {ep & 15} after the read's start:\n"
              "| ms | Reads | Stalls | |\n|---|---|---|---|")
        for lo, hi in zip(edges, edges[1:]):
            m = (gap >= lo) & (gap < hi)
            if m.sum():
                print(f"| {lo}..{hi if hi < 1e6 else ''} | {int(m.sum())} | {int(bad[m].sum())} | {100 * bad[m].mean():.0f} % |")


def slip(path, pairs):
    dev, times, parts, other = floor_dev(records(path)), [], [], []
    for h, d in records(path):
        if h["dev"] != dev:
            continue
        t = h["sec"] + h["usec"] / 1e6
        if h["xfer"]:
            other.append((t, KIND[int(h["xfer"])], h["type"].decode(), int(h["ep"]), int(h["status"]), int(h["length"])))
        elif h["ep"] & 128 and h["type"] == b"C":
            iso, body = np.frombuffer(d[:16 * h["ndesc"]], ISO), d[16 * h["ndesc"]:]
            for k, i in enumerate(iso):
                if i["len"]:
                    parts.append(body[i["off"]:i["off"] + i["len"]].tobytes())
                    times.append(np.full(len(parts[-1]) // 32, t - (len(iso) - 1 - k) * 125e-6))
    x, times = np.frombuffer(b"".join(parts), "<i4").reshape(-1, 8) / 2 ** 31, np.concatenate(times)
    bad = np.zeros(len(x), bool)
    for o, hz in pairs:
        y = x[:, o]
        bad[2:] |= np.abs(y[2:] - 2 * np.cos(2 * np.pi * hz / RATE) * y[1:-1] + y[:-2]) > 1e-4
    at = np.where(bad)[0]
    at = at[at > 4000]                                       # (the beginning: the tones fade in)
    msg = np.array([o[0] for o in other if o[1] == "bulk" and o[2] == "C" and o[3] & 128 and o[4] == 0])
    if len(msg) > 1:
        g = np.diff(msg) * 1000
        print(f"editor messages from the Floor: {len(msg)} in {msg[-1] - msg[0]:.1f} s, in {1 + int((g > 50).sum())} groups; "
              f"pauses over 2.9 ms: {int((g > 2.9).sum())}")
    for s in np.split(at, np.where(np.diff(at) > 2000)[0] + 1) if len(at) else []:
        t = times[s[0]]
        print(f"wrong frames {s[0]}..{s[-1]}, at the Pi {when(t)}; round it (ms):")
        for o in other:
            if -.012 < o[0] - t < .002 and o[1] != "interrupt" and o[2] == "C":
                print(f"  {(o[0] - t) * 1000:8.3f} {o[1]} {'in ' if o[3] & 128 else 'out'} {o[5]:4d} bytes, status {o[4]}")
    if not len(at):
        print("the tones never break")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--data", action="store_true")
    ap.add_argument("--steady", action="store_true")
    ap.add_argument("--race", action="store_true")
    ap.add_argument("--slip", metavar="OUT:HZ,...")
    a = ap.parse_args()
    if a.slip:
        slip(a.file, [tuple(int(v) for v in q.split(":")) for q in a.slip.split(",")])
    elif a.race:
        race(a.file)
    elif a.data:
        data(a.file, a.steady)
    else:
        stall(a.file)
