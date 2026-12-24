import sys,os
from sharc_dis48 import *
SC={0:'R%n=R%n+R%x',1:'R%n=R%n-R%x',2:'R%n=PASS R%x',3:'COMP(R%n,R%x)',4:'sc4 R%n,R%x',5:'R%n=R%x+1',6:'R%n=R%x-1',7:'sc7 R%n,R%x',8:'F%n=F%n+F%x',9:'F%n=F%n-F%x',10:'sc10 %n,%x',11:'sc11 %n,%x',12:'R%n=R%n AND R%x',13:'R%n=R%n OR R%x',14:'F%n=F%n*F%x',15:'sc15 R%n,R%x'}
class Fake:
    def __init__(s,a,b,c): s.v=(a,b,c)
    def get(s,i): return s.v[i%3]
def dec(L,p):
    a=L.get(p); b=L.get(p+1); c=L.get(p+2)
    if a is None: return None
    t4=a>>12; t8=a>>8
    def full(x,y,z): 
        t=dis48(x,y,z,p); return t
    if a==0x0001: return 1,'NOP'
    if t8==0x19: return 1,'RFRAME' if a==0x1901 else f'25c {a:04x}'
    if t4 in(0xc,): return 1,SC[a>>8&15].replace('%n',str(a>>4&15)).replace('%x',str(a&15))
    if t4==0xd: return 1,f'16b? {a:04x}'
    if t4==9:
        if a&0x20: 
            I,M,d,r=a>>9&7,a>>6&7,a>>4&1,a&15; x=f'DM(I{I},M{M})'; return 1,(f'{x}=R{r}' if d else f'R{r}={x}')
        if a&0x30==0x10: return 1,f'DM(M{a>>6&7},I{a>>9&7})=R{a&15}'
        if b is None: return None
        if a&0x3f==8 or a&0xff==8:
            I,d=a>>9&7,a>>8&1; r=b&15; dat=sx(b>>4&0x7f,7); x=f'DM({dat:#x},I{I})'; ex='' if b>>11==0 else f' <{b>>11:#x}>'; return 2,(f'{x}=R{r}' if d else f'R{r}={x}')+ex
        if a&0x3f==0: 
            return 3,full(a,b,c)
        return 2,f'9? {a:04x} {b:04x}'
    if b is None: return None
    if t8==0x01 and a&0x80: return 2,comp((a&0x7f)<<16|b)
    if t8==0x0f and a&0x80: return 2,f'{REG.get(a&0x7f,hex(a&0x7f))}={sx(b,16):#x} (17b)'
    if t8 in(0x02,0x03) or t8 in(4,5,8,9,0xa,0xb,1) or a>>13 in(1,2,3):
        if b&0x7f==0x3f: return 2,full(a,b&0xff80,0)
        if t8 in(0x0a,0x0b) and a&1: return 1,'11c '+f'{a:04x}'
    if c is None: return None
    return 3,full(a,b,c)
def dis48(x,y,z,p):
    class F: 
        def get(s,i): return {0:z,1:y,2:x}[i-p]
    try: t=dis(p,F())
    except Exception as e: t=f'ERR {e}'
    # relative targets in parcels
    t8=x>>8
    if t8 in(7,): 
        adr=(y&0xff)<<16|z; t=t.split('PC')[0]+hex(p+sx(adr,24))+('(DB)' if y>>10&1 else '')
    elif t8 in(0xc,0xd): t=t.split('PC')[0]+hex(p+sx((y&0xff)<<16|z,24))
    elif t8==0x18:
        t=f'CJUMP {(y&0xff)<<16|z:#x}' if (x&0xff)==4 else f'CJUMP PC {p+sx((y&0xff)<<16|z,24):#x} {x:04x}'
    elif t8==9: t+=' (rel parcels)'
    return t
def lin(L,p,e):
    out=[]
    while p<e:
        r=dec(L,p)
        if r is None: out.append((p,1,'--')); p+=1; continue
        out.append((p,r[0],r[1])); p+=r[0]
    return out
if __name__=='__main__':
    k=sys.argv[1]; L=Ldr(e2(k)); 
    for p,n,t in lin(L,int(sys.argv[2],0),int(sys.argv[3],0)): print(f'{p:#x}: {" ".join("%04x"%L.get(p+i) for i in range(n) if L.get(p+i) is not None):15} {t}')
