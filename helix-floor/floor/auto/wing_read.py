"""Read a Behringer WING's settings over the network (OSC, UDP port 2223): routing, gains, faders, mutes, sends. READ
ONLY: a request here never carries a value (on the WING an address with a value sets it), and there is no function that
sends one.

  wing_read.py find                       the WINGs that answer on this network
  wing_read.py routing [--json]           every output that has a source, and that source's settings
  wing_read.py read [PATH ...] [--out F]  every setting under the paths (default: all of ROOTS) -> JSON {path: value}
  wing_read.py diff OLD.json              what is different now

The address: WING_HOST, or the first WING that answers a broadcast "WING?" on UDP 2222. Learned on a wing-rack, firmware
3.1.1 (2026-12-23): an address without a value answers with the names of its children (node) or with its value: text, or
text + 0..1 position + number (",sff" / ",sfi").
"""
import argparse
import json
import os
import socket
import struct
import sys
import time

FIND_PORT, OSC_PORT = 2222, 2223
ROOTS = ("/io", "/ch", "/aux", "/bus", "/main", "/mtx", "/dca", "/mgrp", "/fx", "/cfg", "/cards", "/play", "/rec", "/$globals",
         "/$stat")                                 # not $ctl / $syscfg (screens, layers, network)
MOVING = ("/$stat/time", "/$stat/date", "/$stat/ppm")          # change by themselves: left out
WINDOW = 24                                        # requests on their way at once


class WingError(Exception):
    pass


def find(timeout=2.0):
    """[(address, name, model, firmware)] of the WINGs that answer the broadcast."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.3)
    out, end = {}, time.monotonic() + timeout
    try:
        s.sendto(b"WING?", ("255.255.255.255", FIND_PORT))
        while time.monotonic() < end and not out:
            try:
                d, a = s.recvfrom(2048)
            except socket.timeout:
                continue
            f = d.decode("latin1").strip("\0").split(",")
            if f[0] == "WING":
                out[a[0]] = (a[0], *(f[i] if len(f) > i else "" for i in (2, 3, 5)))
    finally:
        s.close()
    return list(out.values())


def request(address):
    """The OSC message for one address: no arguments, ever."""
    if not address.startswith("/") or any(c in address for c in " ,\0*?#[]{}"):
        raise ValueError(f"not a plain address: {address!r}")
    a = address.encode("ascii")
    return a + b"\0" * (4 - len(a) % 4) + b",\0\0\0"


def parse(d):
    """An OSC message -> (address, type letters, values)."""
    def text(i):
        j = d.index(b"\0", i)
        return d[i:j].decode("latin1"), (j // 4 + 1) * 4
    a, i = text(0)
    t, i = text(i)
    out = []
    for c in t[1:]:
        if c == "s":
            v, i = text(i)
        elif c in "if":
            v = struct.unpack(">" + c, d[i:i + 4])[0]
            i += 4
        else:
            raise WingError(f"{a}: type {t} not known")
        out.append(v)
    return a, t[1:], out


def value(types, vals):
    """What a setting holds, as the WING shows it: a level's number (its text is rounded), else the text, as a number
    when it is one. (A choice's own number is its place in the list, from 0: output A.22's "in" is "6" and 5.)"""
    if types.endswith("f"):
        return round(vals[-1], 4)
    v = vals[0]
    return int(v) if isinstance(v, str) and v.lstrip("-").isdigit() else v


class Wing:
    def __init__(self, host=None, tick=None):
        """`tick()` is called about twice a second during a long read (a USB session's heartbeat)."""
        host = host or os.environ.get("WING_HOST")
        if not host:
            got = find()
            if not got:
                raise WingError("no WING answers on this network (WING_HOST=address to name one)")
            host = got[0][0]
        self.host, self.tick = host, tick
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.connect((host, OSC_PORT))
        self.last = time.monotonic()

    def close(self):
        self.s.close()

    def ask(self, addresses, timeout=0.4, tries=4):
        """{address: (types, values)}; an address that never answers is left out. Up to WINDOW at a time."""
        todo, out = list(dict.fromkeys(addresses)), {}
        for _ in range(tries):
            left, waiting = [a for a in todo if a not in out], set()
            if not left:
                break
            left.reverse()
            self.s.settimeout(timeout)
            while left or waiting:
                while left and len(waiting) < WINDOW:
                    a = left.pop()
                    self.s.send(request(a))
                    waiting.add(a)
                try:
                    a, t, v = parse(self.s.recv(65536))
                except socket.timeout:
                    waiting.clear()                      # lost: the next try asks again
                    continue
                if a in waiting:
                    waiting.discard(a)
                    out[a] = (t, v)
                if self.tick and time.monotonic() - self.last > 0.5:
                    self.tick()
                    self.last = time.monotonic()
        return out

    def read(self, roots=ROOTS):
        """Every setting under `roots` -> {path: value}, one level of the tree at a time; an address that didn't answer
        is there as None."""
        out, level = {}, [r.rstrip("/") for r in roots]
        while level:
            got, below = self.ask(level), []
            for a in level:
                if a not in got:
                    out[a] = None
                    continue
                t, v = got[a]
                if set(t) == {"s"} and (len(t) > 1 or (a.rsplit("/", 1)[1], v[0]) in ONE_CHILD):
                    below += [f"{a}/{x}" for x in v if f"{a}/{x}" not in MOVING]
                elif t:
                    out[a] = value(t, v)
            level = below
        return out


# (node, child) of the nodes with a single child, which look like a text setting: /bus/N/in, /main/N/in, /mtx/N/in
# (every one in firmware 3.1.1's tree: each text value was tried as a child, 2026-12-23)
ONE_CHILD = {("in", "set")}


def routing(state):
    """{output "A.19": {"source": "OSC.1", "source_settings": {...}}} for every output that has a source."""
    out = {}
    for path, grp in state.items():
        p = path.split("/")
        if path.startswith("/io/out/") and p[-1] == "grp" and grp not in (None, "OFF"):
            n = state.get(f"/io/out/{p[3]}/{p[4]}/in")
            pre = f"/io/in/{grp}/{n}/"
            out[f"{p[3]}.{p[4]}"] = {"source": f"{grp}.{n}",
                                     "source_settings": {k[len(pre):]: v for k, v in state.items() if k.startswith(pre)}}
    return out


def changes(old, new):
    """{path: [then, now]} of what differs."""
    return {k: [old.get(k), new.get(k)] for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("find", "routing", "read", "diff"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "find":
        for w in find():
            print(*w)
        return 0
    w = Wing()
    t0 = time.monotonic()
    if a.cmd == "routing":
        r = routing(w.read(["/io"]))
        if a.json:
            print(json.dumps(r, indent=1))
        for o, x in ({} if a.json else r).items():
            print(f"{o:8s} <- {x['source']:8s} " + ", ".join(f"{k} {v}" for k, v in x["source_settings"].items()
                                                             if v not in ("", None, 0, "0") and "col" not in k))
        return 0
    old = json.load(open(a.args[0])) if a.cmd == "diff" else None
    st = w.read(a.args if a.cmd == "read" and a.args else ROOTS)
    print(f"{len(st)} settings in {time.monotonic() - t0:.1f} s, {sum(v is None for v in st.values())} without an answer",
          file=sys.stderr)
    if old is not None:
        for k, (x, y) in changes(old, st).items():
            print(f"{k}: {x} -> {y}")
    elif a.out:
        with open(a.out, "w") as f:
            json.dump(st, f, indent=0)
    else:
        for k, v in st.items():
            print(k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
