"""FS6 (MODE) exploration: shots right after the press, current()'s raw before/after, touch test, FS6 back. Never saves."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import unit_check as uc, floor_input as fi, floor_mirror
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
def raw(t): print(t, json.dumps(u.current()["raw"]))
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob(), [uc.HGK, uc.HGKS])); u.events(["press:home"])
    raw("before"); shot("m0")
    inp = fi.Input(ctl=u.open(), force=True)
    inp.press_name("fs6"); time.sleep(0.3); shot("m1_fs6"); time.sleep(1.5); shot("m2_fs6_later"); raw("after fs6")
    inp.touch("fs2", long=True); time.sleep(0.6); shot("m3_fs2long")
    inp.press_name("home"); time.sleep(0.6); shot("m4_home")
    inp.press_name("fs6"); time.sleep(0.3); shot("m5_fs6_back"); time.sleep(1.5); raw("after fs6 again")
    inp.touch("fs2", long=True); time.sleep(0.6); shot("m6_fs2long_back")
    inp.press_name("home"); time.sleep(0.6)
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
