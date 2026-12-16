"""Step 1 (control emulation): send controls through 0x51 the way the hardware does, screenshot after each,
print the current preset/snapshot info. Never saves. Usage on the Pi (fretwire-serve stopped):
  step1.py OUTDIR ACTION [ACTION ...]
ACTION: press:CODE (1, 2, 3)  hold:CODE (1, 5, 2)  turn:KNOB:COUNTS  wait:S  shot:NAME
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import floor_input as fi  # noqa: E402
import floor_mirror  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
inp = fi.Input()
mir = floor_mirror.Mirror(inp.ctl)


def shot(name):
    a = mir.frame()
    open(os.path.join(out, name + ".png"), "wb").write(floor_mirror.png(a))


def cur():
    try:
        c = inp.ctl.current()
        return {k: c.get(k) for k in (0x6b, 0x6c, 0x6d, 0x75)} if isinstance(c, dict) else c
    except Exception as e:  # noqa: BLE001
        return f"current: {e}"


try:
    for n, act in enumerate(sys.argv[2:]):
        kind, *v = act.split(":")
        if kind == "press":
            c = int(v[0], 0)
            for val in (fi.PRESS, fi.RELEASE, fi.RELEASE_HELD):
                inp.event(fi.KEY, c, val)
                time.sleep(0.05)
        elif kind == "hold":
            c = int(v[0], 0)
            inp.event(fi.KEY, c, fi.PRESS)
            time.sleep(1.2)
            inp.event(fi.KEY, c, fi.HOLD)
            time.sleep(0.3)
            inp.event(fi.KEY, c, fi.RELEASE)
        elif kind == "turn":
            inp.turn(int(v[0]), int(v[1]))
        elif kind == "wait":
            time.sleep(float(v[0]))
            continue
        elif kind == "shot":
            shot(v[0])
            print(f"{act}: {cur()}", flush=True)
            continue
        time.sleep(0.6)
        name = f"{n:02d}_{act.replace(':', '_')}"
        shot(name)
        print(f"{act}: {cur()}", flush=True)
finally:
    inp.close()
