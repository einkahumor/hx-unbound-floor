"""Global Settings walk: steps then a shot, repeated. usage: gs_walk.py OUTDIR 'name=steps' ...  (steps in floor_input do form, ',' between)"""
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl, floor_mirror, floor_input as fi, unit_check as uc
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
c = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
try:
    inp = fi.Input(ctl=c); m = floor_mirror.Mirror(c)
    for spec in sys.argv[2:]:
        name, _, steps = spec.partition("=")
        if steps:
            fi.run_steps(inp, fi.colon_steps(steps.split(",")), say=lambda *a: None); time.sleep(0.6)
        if c.nf: c.nf.drain(0.1)
        uc.save_png(m.frame(), os.path.join(out, name + ".png")); print("shot", name)
finally:
    c.close()
