"""Mic In Low Cut (150) step size: one count at a time up from Off (12 counts) and down from the top (6), each read
over USB and grabbed; then the original written back (op 25, float32)."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); out = "checks/gsg/step4"
try:
    build = f.tag(); r = g.Run(f, out, build); where = {"cat": "ins", "page": 1, "col": 4}
    f.open_global(); f.go("ins")
    orig = f.read(150); print("150 now", orig)
    f.press_knob(4); vals = [f.read(150)]
    for i in range(12):
        f.turn(4, +1); v = f.read(150); vals.append(v); r.grab(f.frame(), 150, round(v, 2), f"up{i + 1}", where)
    f.turn(4, +31 * 3)
    top = [f.read(150)]
    for i in range(6):
        f.turn(4, -1); v = f.read(150); top.append(v); r.grab(f.frame(), 150, round(v, 2), f"down{i + 1}", where)
    print("up from Off:", [round(v, 3) for v in vals])
    print("down from top:", [round(v, 3) for v in top])
    ok = f.try_write(150, orig); back = f.read(150)
    print("put back", ok, back == orig)
    open(f"{out}/results.jsonl", "a").write(json.dumps({**where, "id": 150, "test": "step", "up_from_off": vals,
        "down_from_top": top, "restored": back == orig, "build": build, "when": r.when}) + "\n")
    r.flush_ops(); f.keys("home")
finally:
    f.close()
