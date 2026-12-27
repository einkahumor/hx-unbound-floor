import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab, unit_check as uc
f = gs_grab.Floor()
try:
    f.open_global(); f.go("midi")
    print("16 =", f.read(16, log=False), "15 =", f.read(15, log=False))
    uc.save_png(f.frame(), "checks/gsg/bpm_before.png")
    for _ in range(4):
        if abs(f.read(16, log=False) - 120.0) < 1e-3: break
        f.turn(6, -1); print("turn -1 -> 16 =", f.read(16, log=False))
    uc.save_png(f.frame(), "checks/gsg/bpm_after.png")
    print("16 =", f.read(16, log=False), "15 =", f.read(15, log=False))
    try:
        f.write(15, 120.0); print("write 15 = 120.0 accepted")
    except Exception as e:
        print("write 15:", e)
    f.keys("home")
finally:
    f.close()
