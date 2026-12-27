import sys,os
sys.path[:0]=[os.path.expanduser("~/floor-ce"),os.path.expanduser("~/floor-ce/hx")]
import control_check as cc, unit_check as uc
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u=uc.Unit(); r=cc.Rig(u); r.start()
    try:
        for pid in (122,127,123,128,119,124,120,121,476,137,382,122,127,122):
            r.clear()
            try:
                u.add_block(uc.wire_slot(0,0),pid); g=uc.path_a(u.get_blob(),0).get(0); print(pid,"ok",g[0],[round(x,3) if isinstance(x,float) else x for x in g[2]][:12],flush=True)
            except Exception as e: print(pid,"REFUSED",e,flush=True)
    finally:
        print("back",r.back())
