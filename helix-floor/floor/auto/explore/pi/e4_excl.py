import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob(), [uc.HGK, uc.HGKS])); u.events(["press:home"])
    shot("x0"); u.events(["press:page_right"]); shot("x1_p2")
    u.events(["turn:knob3:4"]); shot("x2_s1_on")
    u.events(["press:joy_right"]); shot("x3_s2")
    u.events(["press:page_right"]); shot("x4_s2_p2")
    u.events(["turn:knob3:4"]); shot("x5_s2_on")
    u.events(["press:joy_left"]); shot("x6_s1")
    u.events(["press:page_right"]); shot("x7_s1_p2")
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
