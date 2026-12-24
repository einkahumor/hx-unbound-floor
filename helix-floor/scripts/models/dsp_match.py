"""Align the DSP programs of two models: masked instructions, unique 6-grams as anchors, extended both ways."""
import sys,re,pickle,os,collections
from sharc_visa import *
from fwdir import C
def toks(k):
    f=C+f'dsp_{k}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    L=Ldr(e2(k)); out=[]
    for p in sorted(L.start48):
        try: t=dis(p,L)
        except Exception: t='ERR'
        out.append(('48',p,t))
    ps=sorted(L.visa); i=0; runs=[]
    for p in ps:
        if runs and p==runs[-1][1]: runs[-1][1]=p+1
        else: runs.append([p,p+1])
    for a,b in runs:
        for p,n,t in lin(L,a,b): out.append(('v',p,t))
    pickle.dump(out,open(f,'wb')); return out
HX=re.compile(r'0x[0-9a-f]+')
def mask(t):
    def r(m):
        v=int(m[0],16); return m[0] if v<0x3000 or v>=0x3000000 else 'A'
    return HX.sub(r,t)
def match(a,b,n=6):
    A,B=toks(a),toks(b); x=[mask(t[2]) for t in A]; y=[mask(t[2]) for t in B]
    def grams(z):
        d={}
        for i in range(len(z)-n+1):
            g=tuple(z[i:i+n]); d[g]=-1 if g in d else i
        return d
    gx,gy=grams(x),grams(y); m={}; rev={}
    for g,i in gx.items():
        if i<0: continue
        j=gy.get(g,-1)
        if j is None or j<0 or i in m: continue
        u,v=i,j
        while u<len(x) and v<len(y) and x[u]==y[v] and u not in m and v not in rev: m[u]=v; rev[v]=u; u+=1; v+=1
        u,v=i-1,j-1
        while u>=0 and v>=0 and x[u]==y[v] and u not in m and v not in rev: m[u]=v; rev[v]=u; u-=1; v-=1
    return A,B,m
if __name__=='__main__':
    a,b=sys.argv[1:3]; A,B,m=match(a,b)
    ptr=collections.defaultdict(collections.Counter)
    for i,j in m.items():
        for p,q in zip(HX.findall(A[i][2]),HX.findall(B[j][2])):
            p,q=int(p,16),int(q,16)
            if p>=0x3000: ptr[p][q]+=1
    pickle.dump(({A[i][1]:B[j][1] for i,j in m.items()},dict(ptr)),open(C+f'dmatch_{a}_{b}.pkl','wb'))
    n48=sum(t[0]=='48' for t in A); mm=sum(A[i][0]=='48' for i in m)
    nn=[t for t in A if t[2] not in('NOP','--') and not t[2].startswith('?')]
    print(f'{a}->{b}: 48-bit {mm}/{n48} ({mm/max(1,n48):.1%}), VISA {len(m)-mm}/{len(A)-n48} ({(len(m)-mm)/(len(A)-n48):.1%})')
    for s in (0xc3b9b,0xc7360,0x200000,0x297318,0x2af64b,0x21cd06,0x96ba4,0x9ba5f,0xe4466,0xe674a,0x328000,0xed7000,0x9bb60,0x9c530,0xb2000,0xb73b8,0x9cfa7,0xe3e53,0x8dd00):
        c=ptr.get(s); print('   ',hex(s),'->',[(hex(q),n) for q,n in c.most_common(2)] if c else None)
