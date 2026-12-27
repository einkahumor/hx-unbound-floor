import os, sys, time, json
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
out = "checks/gsg/geq"
f = g.Floor()
try:
    build = f.tag(); run = g.Run(f, out, build)
    f.keys("home", "menu", "knob5", "page_left", "page_left", "page_left"); time.sleep(0.5)
    where = {"cat": "geq", "page": 1, "col": None, "key": "bypass"}
    v0 = f.read(203); run.grab(f.frame(), 203, v0, "orig", where)
    f.keys("bypass"); time.sleep(0.6)
    v1 = f.read(203); run.grab(f.frame(), 203, v1, "bypass1", where)
    f.keys("bypass"); time.sleep(0.6)
    v2 = f.read(203); run.grab(f.frame(), 203, v2, "bypass2", where)
    print("203:", v0, v1, v2)
    run.flush_ops(); f.keys("home")
finally:
    f.close()
