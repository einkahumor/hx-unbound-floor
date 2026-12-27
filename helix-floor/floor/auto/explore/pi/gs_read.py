"""Read-only: op 24 for ids 0..400, saved as JSON (the globals backup)."""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl
out = sys.argv[1]
c = hx_ctl.HxCtl(pid=0x4248, timeout=5.0)
got, t0 = {}, time.time()
try:
    for i in range(0, 401):
        try:
            r = c.ed.request(24, {118: i}, timeout=3)
        except hx_ctl.HxError as e:
            got[i] = {"err": str(e)}
            continue
        v = r.get(119) if isinstance(r, dict) else r
        if isinstance(v, bytes): v = {"bytes": v.decode("latin1")}
        got[i] = {"v": v, "type": type(r.get(119)).__name__ if isinstance(r, dict) else type(r).__name__}
    if c.nf: c.nf.drain(0.3)
finally:
    c.close()
json.dump({"when": time.strftime("%Y-%m-%d %H:%M:%S"), "ids": got}, open(out, "w"), indent=0)
ok = [i for i, g in got.items() if "v" in g]
print(f"{len(ok)} ids answered, {len(got) - len(ok)} refused, {time.time() - t0:.1f} s; first: {[(i, got[i]) for i in ok[:12]]}")
