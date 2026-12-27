import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
def wah():
    b = u.get_blob()
    return [(d, s, m[1], round(m[2][0], 3)) for d in (0, 1) for s, m in uc.path_a(b, d).items() if m[0] == uc.WAH]
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob()))
    up, down = uc.WAH_PATH
    u.events(["press:home", "press:joy_up", "press:joy_press"] + ["turn:joy:-1"] * up + ["turn:joy:1"] * down + ["press:joy_right", "press:joy_right", "press:joy_press", "press:home"])
    print("added", wah()); shot("t0")
    for i in range(3):
        u.events(["press:toe"]); time.sleep(0.5); print("after toe", i + 1, wah()); shot(f"t{i + 1}")
    u.events(["exp:exp1:127"]); print("exp1 127", wah())
    u.events(["exp:exp2:0"]); print("exp2 0", wah())
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
