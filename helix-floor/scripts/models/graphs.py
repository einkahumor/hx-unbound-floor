"""Model database + graph library + DSP primitive registry of one unpacked firmware."""
import struct,sys,os
from fwdir import U
ENT={'floor':(4,5,6,7,2),'lt':(4,5,6,7,2),'rack':(4,5,6,7,2),'stomp':(3,4,5,6,2),'xl':(3,4,5,6,2),'fx':(3,4,5,6,2)}
def rd(k,i): return open(f'{U}{k}/entry{i:02}.bin','rb').read()
class DB:
    def __init__(s,db):
        m,ver,ts,so,sc,sl,mt,mc,gt,gc=struct.unpack_from('<10I',db,0); assert m==0x4023245e
        ns,_=struct.unpack_from('<2I',db,so); b=so+8+12*ns; s.str=[]
        for i in range(ns):
            r,_,n=struct.unpack_from('<3I',db,so+8+12*i); s.str.append(db[b+r:b+r+n].decode('latin1'))
        s.models=[]
        for i in range(mc):
            q=struct.unpack_from('<14I',db,mt+56*i); meta={}
            for j in range(q[0]):
                a,t,v=struct.unpack_from('<3I',db,q[1]+12*j); meta[s.str[a]]=s.str[v] if t==7 and v<len(s.str) else v
            ps=[]
            for p in range(q[7]):
                pc,po,pn,pt,sl_,mn,mx,df=struct.unpack_from('<5I3f',db,q[11]+32*p); ps.append((s.str[pn],pt,sl_,mn,mx,df))
            s.models.append(dict(name=s.str[q[2]],id=q[3],blob=q[13],meta=meta,params=ps))
class GL:
    def __init__(s,gl):
        w=struct.unpack('<%dI'%(len(gl)//4),gl[:len(gl)//4*4]); assert w[0]==0x28267e5e
        s.w=w; s.dirs=[(w[w[3]+2*k],w[w[3]+2*k+1]) for k in range(w[2])]; s.b0=s.blob(0); s.ncomp=s.b0[0xf]
    def blob(s,i): n,o=s.dirs[i]; return s.w[o:o+n]
    def hdr(s,c): t=s.b0[0x10]+7*(c-0x600000); return s.b0[t:t+7]
    def mem(s,c):
        h=s.hdr(c); return [s.b0[h[3]+20*k:h[3]+20*k+20] for k in range(h[2])]
    def pl(s,n,o): return s.b0[o:o+n]
    def desc(s,r):   # record -> dict
        t=r[6]; init=[tuple(s.b0[r[12]+2*j:r[12]+2*j+2]) for j in range(r[11])]
        return dict(idx=r[0],type=t,ins=list(s.pl(r[7],r[8])),outs=list(s.pl(r[9],r[10])),init=init,dm=r[13],pm=r[14],sd=r[15],flag=r[4],ncon=r[1]>>1,con=[tuple(s.b0[r[2]+3*j:r[2]+3*j+3]) for j in range(r[1]>>1)])
    def walk(s,c,path=()):
        for k,r in enumerate(s.mem(c)):
            d=s.desc(r); yield path+(k,),d
            if r[4]==0 and 0x600000<=r[6]<0x600000+s.ncomp: yield from s.walk(r[6],path+(k,))
def load(k):
    a,b,c,d,e=ENT[k]; return DB(rd(k,a)),GL(rd(k,b)),DB(rd(k,c)),GL(rd(k,d))
def registry(k):
    from sharc_ldr import Ldr,e2
    L=Ldr(e2(k)); R={}; a=0x200000
    while a in L.data32:
        r=[L.data32.get(a+j,0) for j in range(8)]
        if r[5] and r[0] not in R: R[r[0]]=r
        a+=8
        if a>0x201000: break
    return R
