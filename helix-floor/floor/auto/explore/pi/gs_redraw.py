"""Redraw test: op 25 write of one id while Global Settings shows it, a shot after, then the original back."""
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl, floor_mirror, unit_check as uc
out, sid = sys.argv[1], int(sys.argv[2]); os.makedirs(out, exist_ok=True)
c = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
try:
    m = floor_mirror.Mirror(c)
    rd = lambda: c.ed.request(24, {118: sid})[119]
    orig = rd(); print("read", sid, orig)
    uc.save_png(m.frame(), f"{out}/{sid}_before.png")
    new = (not orig) if isinstance(orig, bool) else orig + 1
    print("write", new, "->", c.ed.request(25, {118: sid, 119: new}))
    time.sleep(0.8); print("notes", c.nf.drain(0.3) if c.nf else None)
    print("read", rd()); uc.save_png(m.frame(), f"{out}/{sid}_written.png")
    print("write back", orig, "->", c.ed.request(25, {118: sid, 119: orig}))
    time.sleep(0.8); c.nf and c.nf.drain(0.3)
    back = rd(); print("read", back, "RESTORED" if back == orig else "NOT RESTORED")
    uc.save_png(m.frame(), f"{out}/{sid}_back.png")
finally:
    c.close()
