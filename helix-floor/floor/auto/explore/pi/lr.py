import os,sys
sys.path[:0]=[os.path.expanduser("~/floor-ce"),os.path.expanduser("~/floor-ce/hx")]
import numpy as np, control_check as cc, unit_check as uc, audio_check as ac, block_sound_check as bs
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u=uc.Unit(); r=cc.Rig(u); fl=ac.Floor(r); r.start()
    try:
        fl.setting(159,2)
        try: fl.setting(158,3)
        except Exception as e: print("158",e)
        for pid in (445,438):
            fl.paths(("Aux","XLR"),("None","None")); u.add_block(uc.wire_slot(0,0),pid); fl.keep(1)
            rec=ac.play_and_record([],fl.keep)
            o={k:v for k,v in rec.items() if k.startswith(("XLR","Phones"))}
            print(pid,{k:[round(x,1) for x in bs.bands(v)] for k,v in o.items()})
            for a in ("Phones L","Phones R"):
                for b in ("XLR L","XLR R"):
                    x,y=o[a]-o[a].mean(),o[b]-o[b].mean(); n=2*len(x)
                    c=np.fft.irfft(np.fft.rfft(x,n)*np.conj(np.fft.rfft(y,n)))
                    print("  ",a,b,"peak correlation %.3f"%(np.abs(c).max()/np.sqrt((x**2).sum()*(y**2).sum())))
    finally:
        try: fl.restore()
        except AttributeError: print("no restore", [m for m in dir(fl) if m[0]!="_"], fl.saved)
        print("back",r.back())
