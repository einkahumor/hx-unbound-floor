import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob(), [uc.HGK, uc.HGKS])); u.events(["press:home"])
    def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
    shot("t0"); u.events(["touch:fs2:long"]); shot("t1_fs2long")
    u.events(["press:home"]); shot("t2_home")
    u.events(["touch:fs1"]); shot("t3_fs1short")
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
