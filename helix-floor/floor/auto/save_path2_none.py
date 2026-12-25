"""Does a saved preset keep path 1's block when path 2's input or output is None? On the scratch preset (32D of the last setlist), which
must be empty and is emptied again after each case. HDF1, 2026-12-25: lost whenever path 2's OUTPUT is None, a stock Gain block too; the
input does no harm. Stock 3.80.0 not tried."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc, control_check as cc, audio_check as ac, saved_key_check as sk
def ids(u): return {k:b[0] for k,b in sk.blocks(u).items()}
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u=uc.Unit(); rig=cc.Rig(u); fl=ac.Floor(rig)
    try:
        rig.start()
        assert sk.load(u)==sk.EMPTY and not sk.blocks(u)
        empty=u.get_blob()
        i=lambda:rig.req(42,{98:20,51:0}); o=lambda:rig.req(42,{98:29,52:0}); add=lambda:(u.add_block(uc.wire_slot(0,0),cc.GAIN),fl.keep(.3))
        def sel(s): return lambda:(u.select(*s),u.settle(1))
        for name,fs in (("path 2 in None, add",(i,add)),("path 2 out None, add",(o,add)),("add, path 2 in None",(add,i)),("add, path 2 out None",(add,o)),("add, path 2 both None",(add,i,o)),("both None, 10 s, add",(i,o,lambda:fl.keep(10),add))):
            for f in fs: f(); fl.keep(.4)
            before=ids(u); sk.save(u,sk.NAME); n=sk.load(u)
            print(f"{name}: before {before}, loaded {n!r} {ids(u)}",flush=True)
            u.set_blob(empty); sk.save(u,sk.EMPTY); assert sk.load(u)==sk.EMPTY and not sk.blocks(u), "not empty again"
    finally:
        try:
            fl.put_back(); print("back" if rig.back() else "NOT back")
        finally: u.close()
