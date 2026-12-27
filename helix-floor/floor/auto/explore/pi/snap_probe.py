import os, sys
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
f = g.Floor(); c = f.ctl
try:
    print("current", c.current())
    print({i: f.read(i, log=False) for i in (14, 15, 16)})
finally:
    f.close()
