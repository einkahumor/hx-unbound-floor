import os, sys, json, re
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); c = f.ctl
try:
    s = json.dumps(c.get_preset(), default=str)
    print([m.groups()[1] for m in re.finditer(r"\"4\": \"(SNAPSHOT \d)[^\"]*\", \"14\": \w+, \"5\": ([0-9.]+)", s)], "preset-level", re.search(r"\"5\": \{\"16\": ([0-9.]+)", s).group(1), {i: f.read(i, log=False) for i in (14, 15, 16)}, c.current()["raw"].get("92"))
finally:
    f.close()
