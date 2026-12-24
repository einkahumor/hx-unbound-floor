import struct,os,re
from fwdir import U
class Img:
    def __init__(s,k,ent=0):
        s.k=k; s.d=open(f'{U}{k}/entry{ent:02}.bin','rb').read(); s.segs=[]
        off=0x34
        for _ in range(struct.unpack_from('<I',s.d,16)[0]):
            l,dst,nx=struct.unpack_from('<3I',s.d,off); s.segs.append((off+12,l,dst)); off=nx
    def fo(s,v,n=1):
        for p,l,d in s.segs:
            if d<=v and v+n<=d+l: return p+v-d
    def va(s,f):
        for p,l,d in s.segs:
            if p<=f<p+l: return d+f-p
    def u32(s,v):
        f=s.fo(v,4); return None if f is None else struct.unpack_from('<I',s.d,f)[0]
    def rd(s,v,n):
        f=s.fo(v,n); return None if f is None else s.d[f:f+n]
    def cstr(s,v,m=80):
        f=s.fo(v)
        if f is None: return None
        e=s.d.find(b'\0',f,f+m); 
        b=s.d[f:e if e>=0 else f+m]
        return b.decode('latin1') if b and all(32<=c<127 or c in(9,10,13) for c in b) else None
    def find(s,b):
        r=[];i=s.d.find(b)
        while i>=0: r.append(s.va(i)); i=s.d.find(b,i+1)
        return r
