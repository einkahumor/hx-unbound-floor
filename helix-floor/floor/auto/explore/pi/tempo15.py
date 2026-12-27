"""What is id 15? Reversible tests (no save): tap tempo, op 25 to 15, preset reload, Tempo Select = Global."""
import os, sys, time, struct
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import gs_grab as g, unit_check as uc
f = g.Floor(); c = f.ctl; out = "checks/gsg/tempo15"; os.makedirs(out, exist_ok=True)
def rd(): return {i: round(f.read(i, log=False), 3) if isinstance(f.read(i, log=False), float) else f.read(i, log=False) for i in (14, 15, 16)}
def blob_tempos(b):
    return sorted({round(struct.unpack('>f', b[i:i + 4])[0], 2) for i in range(len(b) - 4)
                   if b[i - 1:i] == b'\xca' and 19 < struct.unpack('>f', b[i:i + 4])[0] < 241} if b else set())
def shot(n): uc.save_png(f.frame(), f"{out}/{n}.png")
def tap(n, gap):
    for _ in range(n):
        f.inp.press_name("tap"); time.sleep(gap)
    time.sleep(1.0); f.drain()
try:
    cur = c.current(); sl, pr = cur["setlist"], cur["preset"]; print("preset", sl, pr, cur.get("name"))
    f.keys("home")
    b0 = c.get_preset_blob(); print("0 start      ", rd(), "blob floats", blob_tempos(b0)); shot("t0")
    tap(5, 0.5)                                        # ~120 BPM is the default: tap faster, ~150
    print("1 tap x5 0.5s", rd()); 
    tap(6, 0.4); b1 = c.get_preset_blob()
    print("2 tap x6 0.4s", rd(), "blob floats", blob_tempos(b1)); shot("t2_tap")
    c.select(pr, setlist=sl, settle=1.0); f.drain()
    print("3 reload     ", rd()); shot("t3_reload")
    f.write(15, 133.0); b4 = c.get_preset_blob()
    print("4 op25 15=133", rd(), "blob floats", blob_tempos(b4)); shot("t4_w15")
    c.select(pr, setlist=sl, settle=1.0); f.drain()
    print("5 reload     ", rd())
    f.write(14, 2)                                    # Tempo Select: Global
    print("6 select=Glob", rd())
    tap(6, 0.4)
    print("7 tap global ", rd()); shot("t7_tapglobal")
    f.write(14, 1); print("8 select=Pres", rd())
    f.write(16, 120.0); c.select(pr, setlist=sl, settle=1.0); f.drain()
    print("9 put back   ", rd())
    f.keys("home")
finally:
    f.close()
