"""Exploration 1 (edit buffer of the empty scratch preset only, never a save): 10 light blocks by command 39, bypass on
10 switches by command 56, read back with 33, listen on the notify stream. Usage: f1_assign.py MODEL OUT"""
import json, os, sys, time
H = os.path.expanduser("~/floor-ce"); sys.path[:0] = [H, H + "/hx"]
import unit_check as uc
MODEL, OUT = int(sys.argv[1]), sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SLOTS = [uc.wire_slot(0, i) for i in range(5)] + [uc.wire_slot(1, i) for i in range(5)]
FS = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11]
u = uc.Unit(); t0 = time.time()
def say(*a): print(f"{time.time() - t0:6.1f}", *a, flush=True)
def on():
    b = u.get_blob()
    return {uc.wire_slot(d, s): m[1] for d in (0, 1) for s, m in uc.path_a(b, d).items()}
def listen(sec=0.5):
    out = []
    for m in u.ctl.nf.drain(sec):
        if isinstance(m, dict) and m.get(105) == 22 and not (m.get(106) or {}).get(106): continue     # idle
        out.append(m)
    return out
origin, mode = None, False
try:
    c = u.current(); say("current", c["setlist"], c["preset"], c["name"], "raw", c["raw"])
    if (c.get("raw") or {}).get("117"): sys.exit("unsaved edits on the unit: stopping, nothing changed")
    names = u.preset_names(7); say("scratch name", names[-1] if isinstance(names, list) else list(names.items())[-1])
    origin = (c["setlist"], c["preset"])
    u.select(7, 127); c = u.current(); say("now", c["setlist"], c["preset"], c["name"])
    if (c["setlist"], c["preset"]) != (7, 127): sys.exit("not on the scratch preset")
    u.set_blob(uc.test_blob(u.get_blob())); listen(0.3)
    t = time.time()
    for s in SLOTS:
        try: u.open().ed.request(39, {98: s, 99: {19: 6, 20: {24: {23: False, 25: MODEL, 26: -1}, 9: 1, 10: True}}}, timeout=10)
        except Exception as e: say("add", s, "FAILED", e)
    say(f"added 10 in {time.time() - t:.2f} s", on())
    say("notify after adds", listen()[:4])
    t = time.time()
    for s, f in zip(SLOTS, FS):
        try: r = u.open().ed.request(56, {98: s, 102: f - 1}, timeout=5)
        except Exception as e: r = f"FAILED {e}"
        if f in (1, 11) or "FAIL" in str(r): say("assign", s, "FS", f, r)
    say(f"assigned in {time.time() - t:.2f} s"); say("notify", listen()[:3])
    for f in range(1, 13):
        try: say("switch", f, u.open().ed.request(33, {102: f}, timeout=5))
        except Exception as e: say("switch", f, e)
    uc.save_png(u.frame(), OUT + "/blocks.png"); say("shot")
    def touch(f):
        listen(0.1); a = u.frame(); u.events([f"touch:fs{f}"]); n = listen(); d = uc.diff_ratio(a, u.frame())
        say(f"touch fs{f} -> screen {100 * d:.2f} %", n); return d > 0.002 or bool(n)
    u.events(["press:home"])
    stomp = touch(2) or touch(3)                  # a touch selects the block in Stomp mode only
    if not stomp:
        say("no reaction: Preset mode; FS6 -> Stomp"); mode = True
        u.events(["press:fs6"], force=True); say("notify", listen())
        stomp = touch(2) or touch(3)
    if not stomp: sys.exit("Stomp mode not confirmed: no footswitch pressed")
    touch(1); touch(8)
    uc.save_png(u.frame(), OUT + "/touched.png")
    before = on()
    for f in (1, 2, 3):
        listen(0.1); u.events([f"press:fs{f}"]); n = listen(); now = on(); say(f"press fs{f} -> changed", [k for k in now if now[k] != before.get(k)], n); before = now
    c = u.current(); say("still on", c["setlist"], c["preset"])
finally:
    try:
        if mode: u.events(["press:home", "press:fs6"], force=True); say("FS6 again: mode put back")
        if origin: u.select(*[origin[0], origin[1]]); c = u.current(); say("back on", c["setlist"], c["preset"], c["name"])
    finally: u.close()
