"""Match main-processor functions between two firmwares. Function = reachable code from a call target / code pointer.
Signature: mnemonics + operands, with calls, code/data pointers masked, strings and constants kept."""
import sys,os,pickle,re,bisect,collections,hashlib
from arm_dis import *
RAMTOP=0x40000000
class M(D):
    def __init__(s,k,ent=0):
        super().__init__(k,ent); s.ven={}
        for a in s.starts:
            b=s.im.rd(a,8)
            if b and b[:4]==bytes.fromhex('5ff800f0'): s.ven[a]=struct.unpack('<I',b[4:])[0]&~1
        extra={v for v in s.ven.values() if s.im.fo(v,4) is not None}
        st=sorted((set(s.starts)|extra)-set(s.ven)); s.fst=st; s.fset=set(st); s.f={}
        s.im_ranges=[(d,d+l) for _,l,d in s.im.segs]
        for i,a in enumerate(st): s.f[a]=s.sig(a,st[i+1] if i+1<len(st) else a+0x4000)
    def res(s,t): 
        n=0
        while t in s.ven and n<4: t=s.ven[t]; n+=1
        return t
    def cls(s,v):
        c=s.im.cstr(v,200) if v>=0x10000000 else None
        if c and len(c)>=4: return 'S:'+c
        if v&1 and s.im.fo(v-1,2) is not None and (v-1) in s.ins and v>0x10000000: return 'C'
        if 0x10000000<=v<0x30000000: return 'P'
        return hex(v)
    def sig(s,a,end):
        im=s.im; seen={}; todo=[a]; calls=[]; ptr=[]; lim=min(end,a+0x6000)
        while todo:
            x=todo.pop(); last=None
            while x<lim and x not in seen:
                t=s.ins.get(x)
                if t is None:
                    f0=im.fo(x,4)
                    if f0 is None: break
                    g=list(md.disasm_lite(im.d[f0:f0+4],x))
                    if not g: break
                    t=g[0][1:]
                sz,m,o=t; seen[x]=t
                if m=='.byte' : break
                b=m.split('.')[0]
                if b in('bx','udf') or (b=='pop' and 'pc' in o) or (b.startswith('ldm') and 'pc' in o) or (b=='ldr' and o.startswith('pc') and '[pc, r' not in o) or (b=='mov' and o.startswith('pc')): break
                if b in('tbb','tbh'):
                    w=1 if b=='tbb' else 2; mn=1<<30; i=0
                    while x+4+i*w<mn and i<400:
                        r=im.rd(x+4+i*w,w)
                        if r is None: break
                        z=x+4+2*int.from_bytes(r,'little')
                        if a<=z<lim and z>x: todo.append(z); mn=min(mn,z)
                        i+=1
                    break
                if b=='ldr' and o.startswith('pc, [pc, r'):
                    t0=(x+4)&~3; mn=1<<30; i=0
                    while t0+4*i<mn and i<400:
                        z=im.u32(t0+4*i)
                        if z is None or not z&1 or not(a<=z-1<lim): break
                        todo.append(z-1); mn=min(mn,z-1) if z-1>x else mn; i+=1
                    break
                if b.startswith('b') and o.startswith('#') and b not in('bl','blx','bfi','bfc','bic','bkpt'):
                    z=int(o[1:],0)
                    if a<=z<lim: todo.append(z)
                    if b=='b': break
                if b in('cbz','cbnz'):
                    z=int(o.split('#')[1],0)
                    if a<=z<lim: todo.append(z)
                x+=sz
        ks=sorted(seen); idx={k:i for i,k in enumerate(ks)}; tok=[]
        for k in ks:
            sz,m,o=seen[k]; b=m.split('.')[0]
            if b in('bl','blx') and o.startswith('#'):
                t=s.res(int(o[1:],0)); calls.append(t); tok.append('bl'); continue
            if b.startswith('b') and o.startswith('#') and b not in('bfi','bfc','bic','bkpt'):
                z=int(o[1:],0)
                if z in idx: tok.append(f'{b} @{idx[z]-idx[k]}')
                else: calls.append(s.res(z)); tok.append(b+' OUT')
                continue
            if b in('cbz','cbnz'):
                r,z=o.split(', #'); z=int(z,0); tok.append(f'{b} {r} @{idx[z]-idx[k] if z in idx else "?"}'); continue
            if k in s.lit:
                v=s.lit[k]; c=s.cls(v); tok.append(f'ldr {o.split(",")[0]} {c}'); 
                if c in('P','C'): ptr.append((k,v))
                continue
            if '[pc, #' in o: tok.append(m+' pcrel'); continue
            if b=='adr': tok.append('adr'); continue
            if k in s.mw: tok.append(b+' '+s.cls(s.mw[k])); continue
            tok.append(m.replace('.w','')+' '+o)
        n=sum(seen[k][0] for k in ks)
        return dict(a=a,n=n,tok=tok,h=hashlib.md5('\n'.join(tok).encode()).hexdigest(),calls=calls,ptr=ptr,keys=ks)
def get(k,ent=0):
    f=f'{C}m{k}{ent}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    m=M(k,ent); m.keys=None; pickle.dump(m,open(f,'wb')); return m
import difflib
def ratio(x,y):
    if abs(len(x)-len(y))>0.6*max(len(x),len(y)): return 0
    return difflib.SequenceMatcher(None,x,y,autojunk=False).ratio()
def match(A,B,thr=0.75):
    """-> {addrA: (addrB, similarity)}, ptrs {ptrA: Counter(ptrB)}"""
    ha=collections.defaultdict(list); hb=collections.defaultdict(list)
    for a,f in A.f.items(): ha[f['h']].append(a)
    for b,f in B.f.items(): hb[f['h']].append(b)
    R={}; used=set()
    def add(a,b,r): R[a]=(b,r); used.add(b)
    for h,l in ha.items():
        m=hb.get(h,[])
        if len(l)==1 and len(m)==1 and len(A.f[l[0]]['tok'])>=4: add(l[0],m[0],1.0)
    def seqpass():
        new=0; al=[a for a in A.fst]; pos={b:i for i,b in enumerate(B.fst)}
        # walk gaps between consecutive anchors that are consistent
        anch=[(i,pos[R[a][0]]) for i,a in enumerate(al) if a in R]
        for (i0,j0),(i1,j1) in zip(anch,anch[1:]):
            if not(0<j1-j0<200 and i1-i0<200) or i1-i0==1: continue
            ga=al[i0+1:i1]; gb=B.fst[j0+1:j1]
            if not gb: continue
            sm=difflib.SequenceMatcher(None,[A.f[a]['h'] for a in ga],[B.f[b]['h'] for b in gb],autojunk=False)
            for op,x0,x1,y0,y1 in sm.get_opcodes():
                if op=='equal':
                    for x,y in zip(range(x0,x1),range(y0,y1)):
                        if ga[x] not in R and gb[y] not in used: add(ga[x],gb[y],1.0); new+=1
                elif op=='replace' and (x1-x0)*(y1-y0)<=400:
                    y=y0
                    for x in range(x0,x1):
                        if ga[x] in R: continue
                        best=max(((ratio(A.f[ga[x]]['tok'],B.f[gb[q]]['tok']),-q) for q in range(y,y1) if gb[q] not in used),default=(0,0))
                        if best[0]>=thr: add(ga[x],gb[-best[1]],best[0]); y=-best[1]+1; new+=1
        return new
    def callpass():
        new=0
        for a,(b,r) in list(R.items()):
            ca,cb=A.f[a]['calls'],B.f[b]['calls']; pa=[v-1 for _,v in A.f[a]['ptr'] if v&1 and v-1 in A.f]; pb=[v-1 for _,v in B.f[b]['ptr'] if v&1 and v-1 in B.f]
            for x,y in ((ca,cb),(pa,pb)):
                if len(x)!=len(y): continue
                for p,q in zip(x,y):
                    if p in R or q in used or p not in A.f or q not in B.f: continue
                    rr=1.0 if A.f[p]['h']==B.f[q]['h'] else ratio(A.f[p]['tok'],B.f[q]['tok'])
                    if rr>=0.6 or (rr>=0.45 and len(ca)==len(cb) and len(ca)>2 and r>0.8): add(p,q,rr); new+=1
        return new
    def feats(f):
        o=set(); files={re.search(r'([\w]+\.\w+)$',t)[1] for t in f['tok'] if t.find(' S:')>0 and re.search(r'[\w]+\.(c|cpp|h|hpp|cxx)$',t)}
        for t in f['tok']:
            i=t.find(' S:')
            if i>0:
                if not re.search(r'\.(c|cpp|h|hpp|cxx)$',t): o.add(t[i+1:])
                continue
            m=re.match(r'ldr\S* \w+ (0x[0-9a-f]+)$',t)
            if m and int(m[1],16)>0xff: o.add(m[1])
            m=re.search(r'#(0x[0-9a-f]+)\]?$',t)
            if m and int(m[1],16)>=0x80: 
                o.add((t.split()[0] if '[' in t else '')+m[1])
                if files and re.match(r'mov\w* r2,',t):
                    for x in files: o.add((x,m[1]))
        return o
    def featpass(minscore,margin):
        import math
        fa={a:feats(f) for a,f in A.f.items() if a not in R}; fb={b:feats(f) for b,f in B.f.items() if b not in used}
        df=collections.Counter(x for s_ in fa.values() for x in s_)+collections.Counter(x for s_ in fb.values() for x in s_)
        ib=collections.defaultdict(list)
        for b,s_ in fb.items():
            for x in s_:
                if df[x]<=24: ib[x].append(b)
        def best(src,idx):
            o={}
            for a,s_ in src.items():
                sc=collections.Counter()
                for x in s_:
                    if df[x]<=24:
                        for b in idx.get(x,()): sc[b]+=math.log2(40/df[x])*(2 if type(x) is tuple else 1)
                l=sc.most_common(2)
                if l and l[0][1]>=minscore and (len(l)<2 or l[0][1]>=margin*l[1][1]): o[a]=l[0]
            return o
        ia=collections.defaultdict(list)
        for a,s_ in fa.items():
            for x in s_:
                if df[x]<=24: ia[x].append(a)
        X,Y=best(fa,ib),best(fb,ia); new=0
        for a,(b,sc) in X.items():
            if Y.get(b,(None,))[0]==a and a not in R and b not in used:
                r=ratio(A.f[a]['tok'],B.f[b]['tok'])
                if r>=0.35 or sc>=20: add(a,b,max(r,0.01)); new+=1
        return new
    for _ in range(12):
        if callpass()+seqpass()==0: break
    for ms,mg in ((10,1.5),(7,1.4),(6,1.3)):
        for _ in range(6):
            n=featpass(ms,mg)
            while callpass()+seqpass(): n+=1
            if not n: break
    P=collections.defaultdict(collections.Counter)
    for a,(b,r) in R.items():
        x,y=A.f[a]['ptr'],B.f[b]['ptr']
        if len(x)==len(y):
            for (_,p),(_,q) in zip(x,y): P[p][q]+=1
    return R,P
if __name__=='__main__':
    ks=sys.argv[1:]
    from multiprocessing import Pool
    with Pool(4) as p: p.map(get,ks)
    A=get(ks[0]); ta=sum(f['n'] for f in A.f.values())
    for k in ks[1:]:
        B=get(k); R,P=match(A,B); tb=sum(f['n'] for f in B.f.values())
        ex=[a for a,(b,r) in R.items() if A.f[a]['h']==B.f[b]['h']]
        pickle.dump((R,dict(P)),open(f'{C}match_{ks[0]}_{k}.pkl','wb'))
        ct=[a for a in A.f if a in A.calls]
        print(f'call targets {len(ct)}, matched {sum(a in R for a in ct)}, bytes {sum(A.f[a]["n"] for a in ct if a in R)*100//sum(A.f[a]["n"] for a in ct)}%')
        print(f'{ks[0]} {len(A.f)} fn {ta} B | {k} {len(B.f)} fn {tb} B | matched {len(R)} fn {sum(A.f[a]["n"] for a in R)} B | identical {len(ex)} fn {sum(A.f[a]["n"] for a in ex)} B | shift {collections.Counter(b-a for a,(b,r) in R.items()).most_common(4)}')
