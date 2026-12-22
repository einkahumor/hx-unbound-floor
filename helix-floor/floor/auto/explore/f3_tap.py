"""Exploration 3 (empty scratch preset, never a save): what FS12 (TAP) and FS6 (MODE) report over USB."""
import os, sys, time
H = os.path.expanduser("~/floor-ce"); sys.path[:0] = [H, H + "/hx"]
import unit_check as uc, floor_input as fi
t0 = time.time()
def say(*a): print(f"{time.time() - t0:6.1f}", *a, flush=True)
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()
    def get(i): return u.open().ed.request(24, {118: i}, timeout=5).get(119)
    def listen(sec=0.5):
        return [m for m in u.ctl.nf.drain(sec) if not (isinstance(m, dict) and m.get(105) == 22 and not (m.get(106) or {}).get(106))]
    def do(*steps, force=False, sec=0.6):
        listen(0.05); inp.force = force
        try: fi.run_steps(inp, fi.colon_steps(list(steps)))
        finally: inp.force = False
        return listen(sec)
    origin = mode0 = None
    try:
        c = u.current()
        if (c.get("raw") or {}).get("117"): sys.exit("unsaved edits: stopping")
        names = u.preset_names(7); last = names[-1] if isinstance(names, list) else max(names.items())
        if last[1] != "New Preset": sys.exit(f"scratch not empty: {last}")
        sel, g0, mode0 = get(14), get(15), get(21)
        say("preset", c["setlist"], c["preset"], "tempo select", sel, "global", g0, "current", get(16), "mode", mode0)
        if sel == 2: sys.exit("Tempo Select is Global: stopping")
        origin = (c["setlist"], c["preset"]); u.select(7, 127); c = u.current()
        if (c["setlist"], c["preset"]) != (7, 127): sys.exit("not on scratch")
        inp = fi.Input(ctl=u.open()); say("scratch: current", get(16)); listen(0.3)
        say("touch", do("touch:fs12"), get(16))
        say("one press", do("press:fs12"), get(16)); time.sleep(0)
        listen(2.5)
        for gap in (0.35, 0.65):
            s = []
            for _ in range(5): s += ["press:fs12", f"wait:{gap}"]
            t = time.time(); n = do(*s); say("5 presses, gap", gap, "took", round(time.time() - t, 2), "->", get(16), get(15)); [say("   ", m) for m in n[:12]]
            listen(2.5)
        for _ in range(2): say("FS6", do("press:home", "press:fs6", force=True), "mode", get(21))
    finally:
        try:
            if mode0 is not None and get(21) != mode0: do("press:home", "press:fs6", force=True)
            if origin: u.select(*origin); c = u.current(); say("back on", c["setlist"], c["preset"], c["name"], "mode", get(21), "was", mode0, "global", get(15), "current", get(16))
        finally: u.close()
