import os, sys, time, json
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g
out = "checks/gsg/tempo15r"
f = g.Floor(); c = f.ctl
def rd(): return {i: f.read(i, log=False) for i in (14, 15, 16)}
try:
    cur = c.current(); sl, pr = cur["setlist"], cur["preset"]
    build = f.tag(); run = g.Run(f, out, build)
    print("build", build, "before", rd())
    f.write(14, 2); time.sleep(0.8)
    print("select=Global", rd())
    f.open_global(); f.go("midi")
    run.find_id = lambda col, s0: (15, f.frame(), None)
    r = run.step_col("midi", 1, 6)
    with open(os.path.join(out, "results.jsonl"), "a") as fh:
        fh.write(json.dumps({**r, "build": build, "when": run.when}) + "\n")
    print(json.dumps(r))
    print("after step", rd())
    f.write(14, 1); time.sleep(0.8)
    f.write(15, 120.0); f.write(16, 120.0); c.select(pr, setlist=sl, settle=1.0); f.drain()
    print("put back", rd())
    run.flush_ops()
    f.keys("home")
finally:
    f.close()
