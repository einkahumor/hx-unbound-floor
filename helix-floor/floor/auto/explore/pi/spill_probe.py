import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab, unit_check as uc
f = gs_grab.Floor()
try:
    f.open_global(); f.go("prefs")
    s0 = f.read_all(); uc.save_png(f.frame(), "checks/gsg/spill_0.png")
    f.turn(6, +1); time.sleep(1.0)
    s1 = f.read_all(); uc.save_png(f.frame(), "checks/gsg/spill_1.png")
    print("after +1:", {i: (s0.get(i), s1.get(i)) for i in set(s0) | set(s1) if s0.get(i) != s1.get(i)})
    time.sleep(2.0); s2 = f.read_all()
    print("2 s later:", {i: (s0.get(i), s2.get(i)) for i in set(s0) | set(s2) if s0.get(i) != s2.get(i)})
    f.turn(6, -1); time.sleep(1.0)
    s3 = f.read_all(); uc.save_png(f.frame(), "checks/gsg/spill_2.png")
    print("after -1:", {i: (s0.get(i), s3.get(i)) for i in set(s0) | set(s3) if s0.get(i) != s3.get(i)})
    f.keys("home")
finally:
    f.close()
