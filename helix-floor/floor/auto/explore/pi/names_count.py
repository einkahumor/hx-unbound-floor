import sys,os
sys.path[:0]=[os.path.expanduser("~/floor-ce"),os.path.expanduser("~/floor-ce/hx")]
import unit_check as uc
from collections import Counter
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u=uc.Unit()
    try:
        for s in range(8):
            n=list(u.preset_names(s)); c=Counter(x[1] for x in n)
            print(s,len(n),"named New Preset:",c["New Preset"],"others:",len(n)-c["New Preset"],flush=True)
    finally: u.close()
