import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g, unit_check as uc
f = g.Floor(); c = f.ctl; out = "checks/gsg/tempo15"
def rd(): return {i: f.read(i, log=False) for i in (14, 15, 16)}
try:
    cur = c.current(); sl, pr = cur["setlist"], cur["preset"]
    f.open_global(); f.go("midi")
    print("a per preset      ", rd()); uc.save_png(f.frame(), f"{out}/m_a_perpreset.png")
    f.write(15, 125.0); time.sleep(0.5)
    print("b 15=125 (per pre)", rd()); uc.save_png(f.frame(), f"{out}/m_b_w15.png")
    f.write(14, 2); time.sleep(0.8)
    print("c select=Global   ", rd()); uc.save_png(f.frame(), f"{out}/m_c_global.png")
    f.turn(6, +1); time.sleep(0.5)
    print("d knob +1 (global)", rd()); uc.save_png(f.frame(), f"{out}/m_d_knob.png")
    f.write(14, 1); time.sleep(0.8)
    print("e select=Preset   ", rd()); uc.save_png(f.frame(), f"{out}/m_e_back.png")
    f.write(15, 120.0); f.write(16, 120.0); c.select(pr, setlist=sl, settle=1.0); f.drain()
    print("f put back        ", rd())
    f.keys("home")
finally:
    f.close()
