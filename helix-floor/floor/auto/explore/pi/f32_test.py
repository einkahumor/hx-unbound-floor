"""Same-value op 25 writes of the float ids, as float64 and as float32 (msgpack use_single_float). Changes nothing."""
import os, sys, functools
sys.path.insert(0, os.path.expanduser("~/floor-ce")); sys.path.insert(0, os.path.expanduser("~/floor-ce/hx"))
import usb_backend, hx_ctl, msgpack
c = hx_ctl.HxCtl(pid=0x4248, timeout=5.0)
orig = msgpack.packb
try:
    for sid in (15, 16, 150, 153, 164):
        v = c.ed.request(24, {118: sid})[119]
        res = {}
        for name, single in (("f64", False), ("f32", True)):
            hx_ctl.msgpack.packb = functools.partial(orig, use_single_float=single)
            try:
                c.ed.request(25, {118: sid, 119: v}); res[name] = "accepted"
            except hx_ctl.HxError as e:
                res[name] = "refused " + str(e).split("refused: ")[-1]
            finally:
                hx_ctl.msgpack.packb = orig
        print(sid, v, res, "read back", c.ed.request(24, {118: sid})[119])
    if c.nf: c.nf.drain(0.3)
finally:
    hx_ctl.msgpack.packb = orig
    c.close()
