import os, sys, json
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); c = f.ctl
try:
    p = c.get_preset()
    s = json.dumps(p, default=str)
    open("checks/gsg/snaptempo/editbuf_after.json", "w").write(s)
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items(): walk(v, f"{path}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o): walk(v, f"{path}[{i}]")
        elif isinstance(o, float) and (abs(o - 141) < 0.01 or abs(o - 115.2) < 0.01 or abs(o - 119) < 0.01 or abs(o-45.2)<0.1):
            print(path, o)
        elif isinstance(o, str) and "tempo" in o.lower(): print(path, o)
    walk(p)
    print(type(p), list(p)[:20] if isinstance(p, dict) else "")
finally:
    f.close()
