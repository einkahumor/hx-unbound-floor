"""Exploration 2 (edit buffer of the empty scratch preset only, never a save): unassigned switches, EXP 1 / EXP 2 / toe."""
import os, sys, time
H = os.path.expanduser("~/floor-ce"); sys.path[:0] = [H, H + "/hx"]
import unit_check as uc, floor_input as fi
u = uc.Unit(); t0 = time.time()
def say(*a): print(f"{time.time() - t0:6.1f}", *a, flush=True)
def req(op, p): 
    try: return u.open().ed.request(op, p, timeout=5)
    except Exception as e: return f"FAILED {e}"
def listen(sec=0.5):
    return [m for m in u.ctl.nf.drain(sec) if not (isinstance(m, dict) and m.get(105) == 22 and not (m.get(106) or {}).get(106))]
def do(*steps, force=False, sec=0.5):
    listen(0.05); inp.force = force
    fi.run_steps(inp, fi.colon_steps(list(steps))); inp.force = False
    return listen(sec)
def vals():
    b = u.get_blob(); p = uc.path_a(b, 0)
    return {s + 1: (p[s][1], round(p[s][2][0], 3)) for s in sorted(p)}
mode0 = origin = None; toes = 0
try:
    c = u.current()
    if (c.get("raw") or {}).get("117"): sys.exit("unsaved edits: stopping")
    origin = (c["setlist"], c["preset"]); mode0 = req(24, {118: 21}); say("origin", origin, "setting 21 (footswitch mode)", mode0)
    u.select(7, 127); c = u.current()
    if (c["setlist"], c["preset"]) != (7, 127): sys.exit("not on scratch")
    u.set_blob(uc.test_blob(u.get_blob())); inp = fi.Input(ctl=u.open())
    for s in (1, 2, 3): req(39, {98: s, 99: {19: 6, 20: {24: {23: False, 25: 260, 26: -1}, 9: 1, 10: True}}})
    say("assign bypass slot 3 -> FS3", req(56, {98: 3, 102: 2}))
    for s, src in ((1, 1), (2, 2)): say("EXP", src, "-> slot", s, "param 0:", req(37, {98: s, 26: 0, 28: 0, 29: True, 74: src, 71: 4, 129: False}), req(36, {98: s, 26: 0, 28: 0, 29: True}))
    say("values", vals()); listen(0.3)
    for step in ("exp:exp1:100", "exp:exp1:20", "exp:exp2:100", "exp:exp2:20"): n = do(step); say(step, vals(), n[:3])
    n = do("press:toe"); toes += 1; say("TOE", vals(), n[:4])
    for step in ("exp:exp1:90", "exp:exp2:90", "exp:exp1:30", "exp:exp2:30"): n = do(step); say(step, vals(), n[:3])
    n = do("press:toe"); toes += 1; say("TOE", vals(), n[:4])
    for step in ("exp:exp1:64", "exp:exp2:64"): n = do(step); say(step, vals(), n[:3])
    if mode0 is not None and "119" in str(mode0):
        pass
    n = do("press:fs6", force=True); m = req(24, {118: 21}); say("FS6: mode", m, n)
    sw = m != mode0
    n = do("touch:fs3"); say("touch FS3 (assigned)", n)
    if n:
        for st in ("touch:fs4", "press:fs4", "touch:fs9", "press:fs9"): say(st, "(unassigned)", do(st), "current", u.current()["preset"])
finally:
    try:
        if toes % 2: say("toe back", do("press:toe"))
        if mode0 is not None and req(24, {118: 21}) != mode0: do("press:home", "press:fs6", force=True)
        say("mode now", req(24, {118: 21}), "was", mode0)
        if origin: u.select(*origin); c = u.current(); say("back on", c["setlist"], c["preset"], c["name"])
    finally: u.close()
