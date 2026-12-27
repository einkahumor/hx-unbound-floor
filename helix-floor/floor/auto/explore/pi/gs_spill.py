"""Preset Spillover (Preferences 1, knob 6): its knob shows an OK box; pressing it applies the value."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor()
out = "checks/gsg/step4"
try:
    build = f.tag(); r = g.Run(f, out, build); where = {"cat": "prefs", "page": 1, "col": 6}
    f.open_global(); f.go("prefs")
    s0 = f.read_all(); orig = s0.get(128); print("128 now", orig)
    fr0 = f.frame(); r.grab(fr0, 128, orig, "orig", where)
    def diff(a, b): return {i: (a.get(i), b.get(i)) for i in set(a) | set(b) if a.get(i) != b.get(i)}
    res = {**where, "id": 128, "steps": []}
    def step(direction, name):
        f.turn(6, direction); time.sleep(0.5)
        box = f.frame(); r.save(box, f"128_{name}_okbox.png")
        sa = f.read_all()
        f.press_knob(6); time.sleep(1.0)
        fr = f.frame(); sb = f.read_all()
        v = sb.get(128)
        r.grab(fr, 128, v, name, where)
        st = {"turn": direction, "before_press": {str(k): v for k, v in diff(s0, sa).items()},
              "after_press": {str(k): v for k, v in diff(s0, sb).items()}, "value": v, "okbox_png": f"128_{name}_okbox.png"}
        res["steps"].append(st); print(name, json.dumps(st))
        return v
    step(+1, "up1")
    step(+1, "up2")          # past the top?
    # knob press with no box: the default (or a box?)
    f.press_knob(6); time.sleep(1.0)
    fr = f.frame(); v = f.read(128); r.grab(fr, 128, v, "default", where); res["default"] = v; print("default press ->", v)
    step(-1, "down1")
    step(-1, "down2")        # past the bottom?
    ok = f.try_write(128, orig); time.sleep(0.5)
    back = f.read(128); fb = f.frame(); r.save(fb, "128_back.png")
    res.update(writable=ok, restored=back == orig, screen_same=not g.differs(g.cell(fb, 6), g.cell(fr0, 6)))
    left = diff(s0, f.read_all()); res["left_different"] = {str(k): v for k, v in left.items()}
    print("put back:", res["restored"], "writable", ok, "screen_same", res["screen_same"], "others", left)
    open(f"{out}/results.jsonl", "a").write(json.dumps({**res, "build": build, "when": r.when}) + "\n")
    r.flush_ops(); f.keys("home")
finally:
    f.close()
