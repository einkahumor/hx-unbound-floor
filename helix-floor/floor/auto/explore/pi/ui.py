"""One UI step on the Floor: optional preset select, floor_input steps, then a screenshot. Never saves.
usage: ui.py OUT.png [--select SETLIST:PRESET] [steps in floor_input 'do' form ...] [--blob OUT.bin]"""
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl, floor_mirror, floor_input as fi, unit_check as uc
args = sys.argv[1:]; out = args.pop(0); sel = blob = None
if "--select" in args:
    i = args.index("--select"); sel = args[i + 1]; del args[i:i + 2]
if "--blob" in args:
    i = args.index("--blob"); blob = args[i + 1]; del args[i:i + 2]
c = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
try:
    if sel:
        s, p = (int(x) for x in sel.split(":")); c.select(p, setlist=s, settle=1.0)
    cur = c.current(); print("current", cur["setlist"], cur["preset"], cur["name"])
    inp = fi.Input(ctl=c)
    if args:
        fi.run_steps(inp, fi.colon_steps(args)); time.sleep(0.6)
    uc.save_png(floor_mirror.Mirror(c).frame(), out); print("shot", out)
    if blob:
        b = c.get_preset_blob(); open(blob, "wb").write(b)
        magic, sec = hx_ctl.decode_preset(b)
        for e in hx_ctl.summarize(sec): print("  block", e)
finally:
    c.close()
