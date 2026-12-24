"""List every DAI/SRU/S-PDIF/SRC/PCG register access per function, folding read-modify-write into field=value."""
import sys,re
from sharc_visa import *
F5=lambda *n:[(i*5,5,x) for i,x in enumerate(n)]
F6=lambda *n:[(i*6,6,x) for i,x in enumerate(n)]
RG={0x2430:('CLK0',F5('SPORT0_CLK','SPORT1_CLK','SPORT2_CLK','SPORT3_CLK','SPORT4_CLK','SPORT5_CLK')),
0x2431:('CLK1',F5('SRC0_CLK_IP','SRC0_CLK_OP','SRC1_CLK_IP','SRC1_CLK_OP','SRC2_CLK_IP','SRC2_CLK_OP')),
0x2432:('CLK2',F5('SRC3_CLK_IP','SRC3_CLK_OP','DIT_CLK','c2_3','c2_4','c2_5')),
0x2433:('CLK3',F5('c3_0','c3_1','c3_2','c3_3','c3_4','DIT_HFCLK')),
0x2434:('CLK4',F5('c4_0','c4_1','c4_2','c4_3','c4_4','c4_5')),0x2435:('CLK5',F5('SPORT6_CLK','SPORT7_CLK','c5_2','c5_3','c5_4','c5_5')),
0x2440:('DAT0',F6('SPORT0_DA','SPORT0_DB','SPORT1_DA','SPORT1_DB','SPORT2_DA')),0x2441:('DAT1',F6('SPORT2_DB','SPORT3_DA','SPORT3_DB','SPORT4_DA','SPORT4_DB')),
0x2442:('DAT2',F6('SPORT5_DA','SPORT5_DB','SRC0_DAT_IP','SRC1_DAT_IP','SRC2_DAT_IP')),0x2443:('DAT3',F6('SRC3_DAT_IP','SRC0_TDM','SRC1_TDM','SRC2_TDM','SRC3_TDM')),
0x2444:('DAT4',F6('DIT_DAT','d4_1','d4_2','d4_3','d4_4')),0x2445:('DAT5',F6('d5_0','d5_1','d5_2','d5_3','DIR_I')),0x2446:('DAT6',F6('d6_0','d6_1','d6_2','d6_3','d6_4')),
0x2450:('FS0',F5('SPORT0_FS','SPORT1_FS','SPORT2_FS','SPORT3_FS','SPORT4_FS','SPORT5_FS')),0x2451:('FS1',F5('SRC0_FS_IP','SRC0_FS_OP','SRC1_FS_IP','SRC1_FS_OP','SRC2_FS_IP','SRC2_FS_OP')),
0x2452:('FS2',F5('SRC3_FS_IP','SRC3_FS_OP','DIT_FS','f2_3','f2_4','f2_5')),0x2453:('FS3',F5(*['f3_%d'%i for i in range(6)])),0x2454:('FS4',F5(*['f4_%d'%i for i in range(6)])),
0x2478:('PBEN0',F6('PBEN1','PBEN2','PBEN3','PBEN4','PBEN5')),0x2479:('PBEN1',F6('PBEN6','PBEN7','PBEN8','PBEN9','PBEN10')),0x247a:('PBEN2',F6('PBEN11','PBEN12','PBEN13','PBEN14','PBEN15')),0x247b:('PBEN3',F6('PBEN16','PBEN17','PBEN18','PBEN19','PBEN20'))}
P7=lambda b:[(i*7,7,f'PB{b+i:02}_I') for i in range(4)]
for i in range(5): RG[0x2460+i]=(f'PIN{i}',P7(1+4*i))
CL={i:f'PB{i+1:02}' for i in range(20)}; CL.update({0x14+i:f'SPORT{i}' for i in range(6)}); CL.update({0x1a:'DIR',0x1b:'DIR_TDM',0x1c:'PCG_A',0x1d:'PCG_B',0x1e:'LOW',0x1f:'HIGH'})
DT={i:f'PB{i+1:02}' for i in range(20)}
for i in range(6): DT[0x14+2*i]=f'SPORT{i}_DA'; DT[0x15+2*i]=f'SPORT{i}_DB'
DT.update({0x20+i:f'SRC{i}_DAT_OP' for i in range(4)}); DT.update({0x24+i:f'SRC{i}_TDM' for i in range(4)}); DT.update({0x28:'DIR_DAT'})
def fields(reg,mask,val):
    nm,fs=RG[reg]; o=[]
    for s,w,n in fs:
        m=((1<<w)-1)<<s
        if mask&m:
            v=(val&m)>>s; t=CL if w==5 else DT
            o.append(f'{n}={t.get(v,hex(v)) if w<7 and "PBEN" not in n else hex(v)}'+('' if mask&m==m else '(part)'))
    return o
OT={0x2490:'SRCCTL0',0x2491:'SRCCTL1',0x2492:'SRCMUTE',0x24a0:'DITCTL',0x24a1:'DITCHANA',0x24a2:'DITCHANB',0x24a8:'DIRCTL',0x24a9:'DIRSTAT',0x24aa:'DIRCHANA',0x24ab:'DIRCHANB'}
def run(k,lo,hi):
    L=Ldr(e2(k)); R={}; M={}; out=[]
    last=None
    for p,n,t in lin(L,lo,hi):
        m=re.fullmatch(r'(R\d+)=DM\((0x24[0-9a-f]{2})[^)]*\)',t)
        if m: M[m[1]]=(int(m[2],16),0,0xffffffff,0); continue     # (reg, setval, andmask, known)
        m=re.fullmatch(r'([RIM]\d+)=(-?0x[0-9a-f]+)( \(17b\))?',t)
        if m: R[m[1]]=int(m[2],16)&0xffffffff; M.pop(m[1],None); continue
        m=re.fullmatch(r'(?:R\d+)=(R\d+) (AND|OR) (R\d+)',t)
        if m and m[1] in M and m[3] in R:
            r,s,a,_=M[m[1]]; v=R[m[3]]
            M[m[1]]=(r,s&v,a&v,0) if m[2]=='AND' else (r,s|v,a&~v,0); continue
        m=re.fullmatch(r'(R\d+)=(BSET|BCLR) (R\d+) BY (\d+)',t)
        if m and m[3] in M:
            r,s,a,_=M[m[3]]; b=1<<int(m[4]); M[m[1]]=(r,s|b,a&~b,0) if m[2]=='BSET' else (r,s&~b,a&~b,0); continue
        m=re.fullmatch(r'DM\((0x24[0-9a-f]{2})[^)]*\)=(\w+)',t)
        if m:
            r=int(m[1],16)
            if m[2] in M and M[m[2]][0]==r:
                _,s,a,_=M[m[2]]; chg=~a&0xffffffff
                out.append((p,r,fields(r,chg,s) if r in RG else [f'{OT.get(r,hex(r))} mask {chg:#x} val {s:#x}']))
            else:
                v={'M5':0,'M6':1}.get(m[2],R.get(m[2]))
                out.append((p,r,[f'{OT.get(r,RG[r][0] if r in RG else hex(r))} := {hex(v) if v is not None else m[2]}']+(fields(r,0xffffffff,v) if r in RG and v is not None else [])))
            continue
        if 'RFRAME' in t: out.append((p,0,['--- end of function']))
    return out
if __name__=='__main__':
    last=None
    for p,r,f in run(sys.argv[1],int(sys.argv[2],0),int(sys.argv[3],0)):
        if r==0 and last==0: continue
        print(hex(p),'; '.join(f)); last=r
