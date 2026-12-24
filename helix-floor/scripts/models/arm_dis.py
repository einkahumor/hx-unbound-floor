"""Linear Thumb disassembly of every code segment, cached; xrefs; function starts from BL targets + literal ptrs."""
import sys,os,pickle
from fwlib import *
import capstone
from capstone import CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
from fwdir import C
md=capstone.Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS); md.skipdata=True
def load(k,ent=0,segsel=None):
    f=f'{C}{k}{ent}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    im=Img(k,ent); ins={}
    for p,l,d in im.segs:
        for a,sz,m,o in md.disasm_lite(im.d[p:p+l],d): ins[a]=(sz,m,o)
    # resync: also disassemble from every BL target / odd literal pointer
    calls={}; 
    def scan(items):
        for a,(sz,m,o) in items:
            if m in('bl',) and o[:1]=='#': calls.setdefault(int(o[1:],0),set()).add(a)
    scan(list(ins.items()))
    ptrs=set()
    for p,l,d in im.segs:
        for i in range(0,l-3,4):
            v=struct.unpack_from('<I',im.d,p+i)[0]
            if v&1 and im.fo(v-1,2) is not None: ptrs.add(v-1)
    done=set(ins)
    for t in sorted(set(calls)|ptrs):
        if t in done or im.fo(t,4) is None: continue
        a=t; new=[]
        f0=im.fo(t); 
        for a,sz,m,o in md.disasm_lite(im.d[f0:f0+0x400],t):
            if a in done: break
            if m=='.byte': break
            ins[a]=(sz,m,o); done.add(a); new.append((a,(sz,m,o)))
        scan(new)
    lit={}
    for a,(sz,m,o) in ins.items():
        if m.startswith('ldr') and '[pc, #' in o:
            try: x=((a+4)&~3)+int(o.split('#')[-1].rstrip(']'),0)
            except: continue
            v=im.u32(x)
            if v is not None: lit[a]=v
    # movw/movt pairs
    mw={}
    ks=sorted(ins)
    for n,a in enumerate(ks):
        sz,m,o=ins[a]
        if m.startswith('movt'):
            r,h=o.split(', #'); h=int(h,0)
            for b in ks[max(0,n-8):n][::-1]:
                s2,m2,o2=ins[b]
                if m2 in('movw','mov.w','movs','mov') and o2.startswith(r+', #'):
                    mw[a]=(h<<16)|(int(o2.split(', #')[1],0)&0xffff); break
    r=dict(ins=ins,calls=calls,ptrs=ptrs,lit=lit,mw=mw,keys=ks)
    pickle.dump(r,open(f,'wb')); return r
class D:
    def __init__(s,k,ent=0):
        s.im=Img(k,ent); s.__dict__.update(load(k,ent)); s.k=k
        s.starts=sorted(set(s.calls)|{p for p in s.ptrs if s.ins.get(p,(0,'',''))[1].startswith(('push','stmdb','ldr','mov','cmp','sub','str','bx','cbz','add','tst','vpush'))})
        s.refs={}
        for a,v in list(s.lit.items())+list(s.mw.items()): s.refs.setdefault(v,[]).append(a)
    def func(s,a):
        """start of the function holding a: nearest preceding push{..lr}/call target"""
        import bisect
        i=bisect.bisect_right(s.starts,a)-1
        return s.starts[i] if i>=0 else None
    def show(s,a,end=None,n=400):
        out=[]; e=end or a+n
        while a<e:
            t=s.ins.get(a)
            if not t: out.append(f'{a:#x}: ??'); a+=2; continue
            sz,m,o=t; x=''
            if a in s.lit:
                v=s.lit[a]; c=s.im.cstr(v); x=f' ; ={v:#x}'+(f' "{c}"' if c and len(c)>2 else '')
            if a in s.mw:
                v=s.mw[a]; c=s.im.cstr(v); x=f' ; ={v:#x}'+(f' "{c}"' if c and len(c)>2 else '')
            out.append(f'{a:#x}: {m:8} {o}{x}'); a+=sz
        return '\n'.join(out)
