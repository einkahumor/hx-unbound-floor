import struct,sys,collections,os
from fwdir import U
from dsp_opt_port import Ldr as _L
class Ldr(_L):
    def __init__(s,b):
        super().__init__(b); w=struct.unpack('<%dI'%(len(b)//4),b); s.data32={}
        nw={5:lambda c:((c+1)&~1)*3//2,4:lambda c:c,3:lambda c:(c+1)//2,6:lambda c:c*2,10:lambda c:c,9:lambda c:c}; i=384
        while 1:
            t,c,a=w[i:i+3]; o=i+3
            if t==0: break
            if t==10:
                for j in range(c):
                    s.where[2*(a+j)]=(o+j)*4; s.where[2*(a+j)+1]=(o+j)*4+2; s.visa.add(2*(a+j)); s.visa.add(2*(a+j)+1)
            if t in(4,10,9):
                for j in range(c): s.data32[a+j]=w[o+j]
            i+=3+nw.get(t,lambda c:0)(c)
def e2(k):
    d=open(U+f'{k}/entry02.bin','rb').read(); return struct.pack('<%dI'%(len(d)//4),*struct.unpack('>%dI'%(len(d)//4),d))
def blocks(k):
    b=e2(k); w=struct.unpack('<%dI'%(len(b)//4),b); i=384; out=[]
    nw={5:lambda c:((c+1)&~1)*3//2,4:lambda c:c,3:lambda c:(c+1)//2,6:lambda c:c*2,10:lambda c:c,9:lambda c:c}
    while 1:
        t,c,a=w[i:i+3]; out.append((t,c,a,i+3))
        if t==0: break
        i+=3+nw.get(t,lambda c:0)(c)
    return w,out
REG={}
for i in range(16):
    for b,n in ((0,'R'),(0x10,'I'),(0x20,'M'),(0x30,'L'),(0x40,'B'),(0x50,'S')): REG[b+i]=f'{n}{i}'
REG.update({0x60:'FADDR',0x61:'DADDR',0x63:'PC',0x64:'PCSTK',0x65:'PCSTKP',0x66:'LADDR',0x67:'CURLCNTR',0x68:'LCNTR',0x69:'EMUCLK',0x6a:'EMUCLK2',0x6b:'PX',0x6c:'PX1',0x6d:'PX2',0x6e:'TPERIOD',0x6f:'TCOUNT',0x70:'USTAT1',0x71:'USTAT2',0x72:'MODE1',0x73:'MMASK',0x74:'MODE2',0x75:'FLAGS',0x76:'ASTATx',0x77:'ASTATy',0x78:'STKYx',0x79:'STKYy',0x7a:'IRPTL',0x7b:'IMASK',0x7c:'IMASKP',0x7d:'MODE1STK',0x7e:'USTAT3',0x7f:'USTAT4'})
IOP={0x2490:'SRCCTL0',0x2491:'SRCCTL1',0x2492:'SRCMUTE',0x2498:'SRCRAT0',0x2499:'SRCRAT1',0x24a0:'DITCTL',0x24a8:'DIRCTL',0x24a9:'DIRSTAT',0x24c0:'PCG_CTLA0',0x24c1:'PCG_CTLA1',0x24c2:'PCG_CTLB0',0x24c3:'PCG_CTLB1',0x24c4:'PCG_PW',0x24c5:'PCG_SYNC'}
def scan(k,lo=0x100,hi=0x10000):
    L=Ldr(e2(k)); r=[]
    ps=L.where
    for p in sorted(ps):
        a,b,c=L.get(p),L.get(p+1),L.get(p+2)
        if None in(b,c): continue
        for (x,y,z,f) in ((a,b,c,'v'),(c,b,a,'48')):
            if f=='48' and p not in L.start48: continue
            if f=='v' and p not in L.visa: continue
            v=y<<16|z
            if (x>>10)==4 and lo<=v<hi: r.append((p,f,('PM' if x&0x200 else 'DM'),v,'W' if x&0x100 else 'R',REG.get(x&0x7f,hex(x&0x7f))))
            elif (x>>8)==0x0f and lo<=v<hi: r.append((p,f,'imm',v,'=',REG.get(x&0x7f)))
    return L,r
if __name__=='__main__':
    k=sys.argv[1]
    w,b=blocks(k)
    print(len(b),[(t,hex(c),hex(a)) for t,c,a,_ in b if a<0x80000][:40])
    L,r=scan(k,0x400,0x7000)
    c=collections.Counter()
    for p,f,m,v,d,reg in r:
        if v>=0x2400 or 1: print(hex(p),f,m,hex(v),IOP.get(v,''),d,reg)
