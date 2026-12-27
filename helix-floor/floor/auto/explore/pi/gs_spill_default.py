"""Preset Spillover default: from On (op 25, no dialog), one knob-6 press, grab, then OK (knob 6), read; Off written back."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); out = "checks/gsg/step4"
try:
    build = f.tag(); r = g.Run(f, out, build); where = {"cat": "prefs", "page": 1, "col": 6}
    f.open_global(); f.go("prefs")
    orig = f.read(128); print("128 now", orig)
    f.write(128, 1); time.sleep(0.8)
    fr = f.frame(); v = f.read(128); r.grab(fr, 128, v, "dt_set", where); print("after op 25 = 1:", v)
    f.press_knob(6); time.sleep(1.0)
    fr = f.frame(); v = f.read(128); r.grab(fr, 128, v, "dt_press", where); print("after knob press:", v)
    seq = []
    f.press_knob(6)                                  # OK sits on knob 6
    for t in (1, 3, 6):
        time.sleep(t - (seq[-1][0] if seq else 0))
        fr = f.frame(); v = f.read(128); r.grab(fr, 128, v, f"dt_ok_{t}s", where); seq.append((t, v)); print(f"{t} s after OK:", v)
    if g.differs(g.cell(fr, 6), g.cell(f.frame(), 6)) or v == 1:
        pass
    final = v
    if f.read(128) != orig:
        f.write(128, orig); time.sleep(0.8)
    back = f.read(128); fb = f.frame(); r.save(fb, "128_dt_back.png"); print("put back", orig, "->", back)
    open(f"{out}/results.jsonl", "a").write(json.dumps({**where, "id": 128, "test": "default", "after_ok": seq,
        "default": final, "restored": back == orig, "build": build, "when": r.when}) + "\n")
    r.flush_ops(); f.keys("home")
finally:
    f.close()
