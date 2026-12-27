import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import hx_ctl, unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
def sel():
    b = uc.path_a(u.get_blob()); u.events(["press:bypass"]); a = uc.path_a(u.get_blob())
    f = [s for s in b if b[s][1] != a[s][1]]
    if f: u.events(["press:bypass"])
    return f
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob()))
    for slot, m in ((0, 44), (1, 35), (2, 382)):
        r = u.add_block(uc.wire_slot(0, slot), m); print("add", m, "kind in reply", r.get(24, {}).get(20, {}).get(9))
    got = uc.path_a(u.get_blob()); print({s: v[0] for s, v in got.items()})
    _, sec = hx_ctl.decode_preset(u.get_blob()); print("kinds", [sec[0][22][i][20].get(9) for i in (1, 2, 3)])
    u.events(["press:home"]); shot("s0"); print("selected at start", sel())
    for i in range(3):
        u.events(["press:amp"]); shot(f"amp{i}"); print("after amp", i, sel())
    u.events(["press:joy_right"]); print("after right", sel())   # try to get onto the gate
    while sel() != [2]:
        u.events(["press:joy_right"])
        if len(os.listdir(out)) > 40: break
    print("gate selected", sel())
    vals = []
    for i in range(30):
        u.events(["turn:knob6:1"]); v = uc.path_a(u.get_blob())[2][2][5]; vals.append(v)
        if i < 12: shot(f"key{i:02d}")
    print("key after +1 each:", vals)
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
