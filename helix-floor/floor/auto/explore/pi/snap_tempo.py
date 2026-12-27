import os, sys, time, json
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g, unit_check as uc
out = "checks/gsg/snaptempo"; f = g.Floor(); c = f.ctl; n = [0]; log = open(out + "/steps.jsonl", "a")
def snap(i): c.ed.request(88, {92: i}, timeout=3); time.sleep(0.8); f.drain()
def step(what):
    n[0] += 1; cur = c.current()["raw"]
    r = {"n": n[0], "what": what, "snapshot": cur.get("92"), "k117": cur.get("117"), **{str(i): f.read(i, log=False) for i in (14, 15, 16)}}
    r["png"] = f"s{n[0]:02d}.png"; uc.save_png(f.frame(), f"{out}/" + r["png"])
    print(json.dumps(r)); log.write(json.dumps(r) + "\n"); return r
try:
    f.open_global(); f.go("midi")
    a = step("start (Per Preset)")
    f.write(14, 0); time.sleep(0.8); b = step("Tempo Select = Per Snapshot")
    o0 = b["16"]
    f.turn(6, +10); time.sleep(0.5); step("snapshot 1: knob +10")
    snap(1); s1 = step("switched to snapshot 2"); o1 = s1["16"]
    f.turn(6, -10); time.sleep(0.5); step("snapshot 2: knob -10")
    snap(0); step("back to snapshot 1")
    snap(1); step("back to snapshot 2")
    f.keys("tap"); time.sleep(0.4); f.keys("tap"); time.sleep(0.4); f.keys("tap"); time.sleep(0.8); step("snapshot 2: three taps")
    snap(0); step("snapshot 1 after taps on 2")
    # put back: each snapshot its own tempo, then snapshot 1, Tempo Select Per Preset
    snap(1); f.write(16, o1); time.sleep(0.3); step("put back snapshot 2")
    snap(0); f.write(16, o0); time.sleep(0.3); step("put back snapshot 1")
    f.write(14, a["14"]); time.sleep(0.8); step("Tempo Select back")
    f.keys("home")
finally:
    f.close()
