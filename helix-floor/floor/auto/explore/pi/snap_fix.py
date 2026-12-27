import os, sys, time, json, re
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); c = f.ctl
def snap(i): c.ed.request(88, {92: i}, timeout=3); time.sleep(0.8); f.drain()
try:
    f.write(14, 0); time.sleep(0.8)
    f.write(16, 120.0); time.sleep(0.3)
    print("snap 1:", f.read(16))
    f.write(14, 1); time.sleep(0.8)
    print({i: f.read(i, log=False) for i in (14, 15, 16)}, "snapshot", c.current()["raw"].get("92"))
    s = json.dumps(c.get_preset(), default=str)
    print([m.groups() for m in re.finditer(r"\"4\": \"(SNAPSHOT \d)[^\"]*\", \"14\": \w+, \"5\": ([0-9.]+)", s)])
    print("preset-level:", re.search(r"\"5\": \{\"16\": ([0-9.]+)", s).group(1))
finally:
    f.close()
