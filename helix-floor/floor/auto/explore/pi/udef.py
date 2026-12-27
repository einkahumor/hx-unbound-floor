import sys,os,struct
sys.path[:0]=[os.path.expanduser("~/floor-ce"),os.path.expanduser("~/floor-ce/hx")]
import unit_check as uc, floor_peek
with uc.Services(uc.DEFAULT_SERVICES.split()):
    p=floor_peek.Peek()
    b=p.read(0x283c6ae8,8*833) if hasattr(p,"read") else None
    if b is None: print([m for m in dir(p) if m[0]!="_"])
    else:
        w=struct.unpack("<%dI"%(2*833),b)
        print([(i,w[2*i],w[2*i+1]) for i in range(833) if w[2*i] not in (0xffffffff,0x341)][:60])
