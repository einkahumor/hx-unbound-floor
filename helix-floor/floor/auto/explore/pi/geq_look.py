import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g, unit_check as uc
f = g.Floor()
try:
    import json; b=json.load(open("checks/gsg/backup_geq.json"))["ids"]; print({i: b[str(i)] for i in range(188,206) if str(i) in b})
    f.keys("home", "menu", "knob5"); time.sleep(0.6)
    for p in range(1, 4):
        uc.save_png(f.frame(), f"checks/gsg/geq/look_p{p}.png"); f.keys("page_right")
    f.keys("home")
finally:
    f.close()
