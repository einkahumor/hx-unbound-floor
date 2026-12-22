"""Exploration 4 (2026-12-22, the empty scratch preset's edit buffer only, never a save): does the Floor report a block
selection made by op 78, the joystick and the Amp key, and do the Bypass key and knob 1 act on that block?
Run from ~/floor-ce on the Pi (unit_check.py, floor_input.py and hx/ beside it)."""
import os
import sys
import time

H = os.path.expanduser("~/floor-ce")
sys.path[:0] = [H, H + "/hx"]
import floor_input as fi  # noqa: E402
import unit_check as uc  # noqa: E402

t0 = time.time()


def say(*a):
    print(f"{time.time() - t0:6.1f}", *a, flush=True)


with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()

    def req(op, p):
        return u.open().ed.request(op, p, timeout=5)

    def notes(sec=0.4):
        keep = []
        for m in u.ctl.nf.drain(sec):
            if isinstance(m, dict) and m.get(105) == 22 and not (m.get(106) or {}).get(106):
                continue                                  # idle setting copies
            p = (m.get(106) or {}) if isinstance(m, dict) else {}
            keep.append((m.get(105) if isinstance(m, dict) else None, p.get(106) if isinstance(p.get(106), dict) else p))
        return keep

    def on():
        b = u.get_blob()
        return {uc.wire_slot(d, s): m[1] for d in (0, 1) for s, m in uc.path_a(b, d).items()}

    def do(*steps):
        notes(0.05)
        fi.run_steps(inp, fi.colon_steps(list(steps)))
        return notes(0.6)

    origin = None
    try:
        c = u.current()
        if (c.get("raw") or {}).get("117"):
            sys.exit("unsaved edits: stopping")
        names = u.preset_names(7)
        if names[-1][1] != "New Preset":
            sys.exit(f"scratch not empty: {names[-1]}")
        origin = (c["setlist"], c["preset"])
        say("origin", origin, "mode", req(24, {118: 21}).get(119))
        u.select(7, 127)
        u.set_blob(uc.test_blob(u.get_blob()))
        inp = fi.Input(ctl=u.open())
        for slot, mid in ((1, 260), (2, 260), (3, uc.AMPS[0]), (4, uc.AMPS[1]), (21, 260)):
            req(39, {98: slot, 99: {19: 6, 20: {24: {23: False, 25: mid, 26: -1}, 9: 1, 10: True}}})
        time.sleep(0.5)
        say("added", {s: m[0] for d in (0, 1) for s, m in uc.path_a(u.get_blob(), d).items()}, notes(0.3)[:3])
        for target in (2, 1):
            req(78, {98: target, 26: 0})
            say("op 78 ->", target, notes())
        b0 = on()
        n = do("press:bypass")
        b1 = on()
        say("bypass key:", n, "changed", {s: v for s, v in b1.items() if v != b0[s]})
        do("press:bypass")
        p0 = uc.path_a(u.get_blob())[0][2][0]
        n = do("turn:knob1:4")
        say("knob1 +4:", n, "slot1 p0", p0, "->", uc.path_a(u.get_blob())[0][2][0])
        do("turn:knob1:-4")
        for st in ("press:home", "press:joy_down", "press:joy_up", "press:joy_right", "press:joy_left",
                   "press:amp", "press:amp", "press:amp"):
            say(st, do(st))
        req(78, {98: 21, 26: 0})
        say("op 78 -> 21", notes())
        b0 = on()
        n = do("press:bypass")
        b1 = on()
        say("bypass key after op 78 -> 21:", n, "changed", {s: v for s, v in b1.items() if v != b0[s]})
        do("press:bypass")
    finally:
        try:
            if origin:
                u.select(*origin)
                c = u.current()
                say("back on", c["setlist"], c["preset"], c["name"], "mode", req(24, {118: 21}).get(119))
        finally:
            u.close()
