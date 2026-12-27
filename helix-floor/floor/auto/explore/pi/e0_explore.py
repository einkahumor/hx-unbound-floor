"""Suite E exploration (2026-12-18): loads presets only (0x14), reads the edit buffer; never saves."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl, floor_mirror, unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
c = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
def shot(name):
    uc.save_png(floor_mirror.Mirror(c).frame(), os.path.join(out, name + ".png"))
def dump(name):
    blob = c.get_preset_blob(); open(os.path.join(out, name + ".bin"), "wb").write(blob)
    magic, sec = hx_ctl.decode_preset(blob)
    bl = sec[0][22]
    print(name, "magic", magic, "sections", sorted(sec), "blocks list len", len(bl))
    for i, e in enumerate(bl):
        if e.get(19) != 8:
            body = e.get(20)
            short = {k: (v if k != 11 else {kk: vv for kk, vv in v.items()}) for k, v in body.items()} if isinstance(body, dict) else body
            print("  ", i, "type", e.get(19), json.dumps(hx_ctl.to_json(short))[:400])
start = c.current(); print("start", {k: start[k] for k in ("setlist", "preset", "name")})
dump("start"); shot("start")
names = uc.list_names(c.preset_list(0)); print("setlist 0 first 16:", [(i, uc.preset_label(i), n) for i, n in names[:16]])
c.select(127, setlist=7, settle=1.0); cur = c.current(); print("after select(127, 7):", {k: cur[k] for k in ("setlist", "preset", "name")}); shot("sel127")
c.select(start["preset"], setlist=start["setlist"], settle=1.0); cur = c.current(); print("back:", {k: cur[k] for k in ("setlist", "preset", "name")}); shot("back")
c.close()
