import sys,os
sys.path[:0]=[os.path.expanduser("~/floor-ce"),os.path.expanduser("~/floor-ce/hx")]
import control_check as cc, unit_check as uc, hx_ctl
def t(n,f):
    try: print(n,"ok",f(),flush=True)
    except Exception as e: print(n,"ERR",e,flush=True)
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u=uc.Unit(); r=cc.Rig(u); r.start()
    try:
        r.clear()
        def blob(pid,n):
            b=u.get_blob(); magic,sec=uc.decode(b); hx_ctl.set_model(sec,0,0,pid,params=n,kind=uc.HGK_KIND)
            u.set_blob(hx_ctl.encode_preset(magic,sec,like=b)); return uc.path_a(u.get_blob(),0).get(0)
        for slot in (1,3):
            r.clear(); t(f"add 122 slot {slot}",lambda:(u.add_block(uc.wire_slot(0,slot),122),uc.path_a(u.get_blob(),0).get(slot))[1])
        r.clear(); u.add_block(uc.wire_slot(0,0),127); print(uc.path_a(u.get_blob(),0).get(0))
        for k9 in (0,1,2,3):
            r.clear()
            t(f"add 122 kind {k9}",lambda:(u.open().ed.request(39,{98:uc.wire_slot(0,0),99:{19:6,20:{24:{23:False,25:122,26:-1},9:k9,10:True}}},timeout=10),uc.path_a(u.get_blob(),0).get(0))[1])
        r.clear(); t("blob 122",lambda:blob(122,[-50.0,-60.0,0.01,0.01,0.0]))
    finally:
        r.clear(); print("back",r.back())
