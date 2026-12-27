"""Path 2 test (2026-12-18): Fretwire's add-block (op 39) at wire slot 21 = path 2A slot 1, in 32D's edit buffer. Never saves."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import hx_ctl, unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
u = uc.Unit()
def shot(n): uc.save_png(u.frame(), os.path.join(out, n + ".png"))
def p2():
    _, sec = hx_ctl.decode_preset(u.get_blob())
    return [(i, e.get(19), json.dumps(hx_ctl.to_json(e.get(20)))[:200]) for i, e in enumerate(sec[1][22]) if e.get(19) not in (8,)]
try:
    u.select(7, 127); u.set_blob(uc.test_blob(u.get_blob(), [])); u.events(["press:home"])
    print("before", p2())
    ctl = u.open()
    r = ctl.ed.request(39, {98: 21, 99: {19: 6, 20: {24: {23: False, 25: 382, 26: -1}, 9: 1, 10: True}}}, timeout=10)
    print("op 39 reply", r); time.sleep(1.0)
    print("after", p2()); shot("p2_after")
finally:
    try:
        u.select(0, 0); print("back", u.current()["preset"])
    finally:
        u.close()
