"""48-bit SHARC (ADSP-2146x) disassembler, enough for control code. Compute field shown raw unless simple."""
import sys,os
from sharc_ldr import *
SHO={0:'LSHIFT',4:'ASHIFT',8:'ROT',0x20:'OR LSHIFT',0x24:'OR ASHIFT',0x40:'FEXT',0x48:'FEXT(SE)',0x44:'FDEP',0x4c:'FDEP(SE)',0x64:'OR FDEP',0x6c:'OR FDEP(SE)',0x80:'EXP',0x84:'EXP(EX)',0x88:'LEFTZ',0x8c:'LEFTO',0x90:'FPACK',0x94:'FUNPACK',0xc0:'BSET',0xc4:'BCLR',0xc8:'BTGL',0xcc:'BTST'}
COND=['EQ','LT','LE','AC','AV','MV','MS','SV','SZ','FLAG0','FLAG1','FLAG2','FLAG3','TF','BM','NOT_LCE','NE','GE','GT','NOT_AC','NOT_AV','NOT_MV','NOT_MS','NOT_SV','NOT_SZ','NF0','NF1','NF2','NF3','NOT_TF','NBM','']
SREG={0:'USTAT1',1:'USTAT2',2:'MODE1',3:'MMASK',4:'MODE2',5:'FLAGS',6:'ASTATx',7:'ASTATy',8:'STKYx',9:'STKYy',10:'IRPTL',11:'IMASK',12:'IMASKP',13:'MODE1STK',14:'USTAT3',15:'USTAT4'}
ALU={0x01:'R%n=R%x+R%y',0x02:'R%n=R%x-R%y',0x05:'R%n=R%x+R%y+CI',0x06:'R%n=R%x-R%y+CI-1',0x0a:'COMP(R%x,R%y)',0x0b:'COMPU(R%x,R%y)',0x21:'R%n=PASS R%x',0x22:'R%n=-R%x',0x29:'R%n=R%x+1',0x2a:'R%n=R%x-1',0x30:'R%n=ABS R%x',0x40:'R%n=R%x AND R%y',0x41:'R%n=R%x OR R%y',0x42:'R%n=R%x XOR R%y',0x43:'R%n=NOT R%x',0x61:'R%n=MIN(R%x,R%y)',0x62:'R%n=MAX(R%x,R%y)',0x81:'F%n=F%x+F%y',0x82:'F%n=F%x-F%y',0xa1:'F%n=PASS F%x',0xca:'F%n=FLOAT R%x',0xc9:'R%n=FIX F%x',0xda:'F%n=FLOAT R%x BY R%y',0xd9:'R%n=FIX F%x BY R%y',0x8a:'COMP(F%x,F%y)'}
SH={0x00:'R%n=LSHIFT R%x BY R%y',0x01:'R%n=ASHIFT R%x BY R%y',0x02:'R%n=ROT R%x BY R%y',0x08:'R%n=R%n OR LSHIFT R%x BY R%y',0x10:'R%n=FEXT R%x BY R%y',0x12:'R%n=FEXT R%x BY R%y(SE)',0x11:'R%n=FDEP R%x BY R%y',0x19:'R%n=R%n OR FDEP R%x BY R%y',0x30:'R%n=BSET R%x BY R%y',0x31:'R%n=BCLR R%x BY R%y',0x32:'R%n=BTGL R%x BY R%y',0x33:'BTST R%x BY R%y'}
def comp(c):
    c&=0x7fffff
    if c==0: return ''
    if c>>22: return f'<multi {c:#x}>'
    cu=c>>20&3; op=c>>12&0xff; n,x,y=c>>8&15,c>>4&15,c&15
    t={0:ALU,2:SH}.get(cu,{}).get(op if cu==0 else op)
    if cu==2: t=SH.get(op)
    if t: return t.replace('%n',str(n)).replace('%x',str(x)).replace('%y',str(y))
    if cu==1:
        if op==0x30: return f'F{n}=F{x}*F{y}'
        if op&0xc0==0x40 or op&0xc0==0x80: return f'<mul {op:#x} n{n} x{x} y{y}>'
        return f'<mul {op:#x} n{n} x{x} y{y}>'
    if cu==2 and op in SHO:
        t=SHO[op]; return (f'R{n}={t} R{x}' if op in(0x80,0x84,0x88,0x8c,0x90,0x94) else f'{t} R{x} BY R{y}' if op==0xcc else f'R{n}={t} R{x} BY R{y}')
    return f'<cu{cu} op{op:#x} n{n} x{x} y{y}>'
def shimm(op,data,dreg):  # type 6: shiftimm op 6 bits, data 8, rn, rx
    pass
def sx(v,b): return v-(1<<b) if v>>(b-1)&1 else v
def dis(p,L):
    a,b,c=L.get(p),L.get(p+1),L.get(p+2)
    w=c<<32|b<<16|a                     # c = high parcel
    t3=w>>45&7; top8=w>>40&0xff
    r=lambda x: REG.get(x,hex(x))
    cj=lambda c: f'IF {COND[c]} ' if c!=31 else ''
    if w==0: return 'NOP'
    if top8==0x00: return 'NOP' if w>>39&1==0 else ('IDLE' if w==0x008000000000 else f'?0 {w:012x}')
    if top8==0x01: return cj(w>>33&31)+comp(w)
    if top8 in(0x02,0x03): # type 6b shift imm / type 6a
        g=0; 
        op=w>>16&0x3f; dl=w>>8&0xff; de=w>>27&15; rn=w>>4&15; rx=w&15
        full=de<<8|dl; nm=SHO.get(op<<2)
        if op in(0x10,0x12,0x11,0x13,0x19,0x1b): return cj(w>>33&31)+f'R{rn}={nm} R{rx} BY {full&63}:{full>>6}'
        if op==0x33: return cj(w>>33&31)+f'BTST R{rx} BY {full}'
        if nm: return cj(w>>33&31)+f'R{rn}={nm} R{rx} BY {sx(full,8) if op in(0,1,2,8,9) else full}'
        return cj(w>>33&31)+f'SHIFTIMM op{op:#x} data={full:#x} R{rn},R{rx}'
    if top8==0x04 or top8==0x05: return cj(w>>33&31)+f'MODIFY({"DM" if not w>>38&1 else "PM"} I{(w>>30&7)+(8 if w>>38&1 else 0)},M{(w>>27&7)+(8 if w>>38&1 else 0)}); '+comp(w)
    if top8 in(0x06,0x07):
        call=w>>39&1; pc=top8==7; adr=w&0xffffff; dl='(DB)' if w>>26&1 else ''; 
        if pc: tgt=f'PC{sx(adr,24):+#x} [{p2a(p)+sx(adr,24):#x}]'
        else: tgt=hex(adr)
        return cj(w>>33&31)+('CALL ' if call else 'JUMP ')+tgt+dl
    if top8 in(0x08,0x09):
        call=w>>39&1; dl='(DB)' if w>>26&1 else ''; els=' ELSE' if w>>25&1 else ''
        t=f'(M{(w>>27&7)+8},I{(w>>30&7)+8})' if top8==8 else f'PC{sx(w>>27&63,6):+#x} [{p2a(p)+sx(w>>27&63,6):#x}]'
        return cj(w>>33&31)+('CALL ' if call else 'JUMP ')+t+dl+els+(' ,'+comp(w) if comp(w) else '')
    if top8 in(0x0a,0x0b): return cj(w>>33&31)+('RTS' if top8==0xa else 'RTI')+('(DB)' if w>>26&1 else '')+(' ,'+comp(w) if comp(w) else '')
    if top8==0x0c: return f'LCNTR={w>>24&0xffff:#x}, DO PC{sx(w&0xffffff,24):+#x} UNTIL LCE [{p2a(p)+sx(w&0xffffff,24):#x}]'
    if top8==0x0d: return f'LCNTR={r(w>>32&0x7f)}, DO PC{sx(w&0xffffff,24):+#x} UNTIL LCE [{p2a(p)+sx(w&0xffffff,24):#x}]'
    if top8==0x0e: return f'DO PC{sx(w&0xffffff,24):+#x} UNTIL {COND[w>>33&31] or "FOREVER"}'
    if top8==0x0f: return f'{r(w>>32&0x7f)}={w&0xffffffff:#x}'
    if top8>>2==4:
        m='PM' if w>>41&1 else 'DM'; d=w>>40&1; u=r(w>>32&0x7f); x=f'{m}({w&0xffffffff:#x}{" "+IOP[w&0xffffffff] if w&0xffffffff in IOP else ""})'
        return f'{x}={u}' if d else f'{u}={x}'
    if top8 in(0x14,0x15): return f'BIT {["SET","CLR","TGL","?","TST","XOR","?","?"][w>>37&7]} {SREG[w>>32&15]} {w&0xffffffff:#x}'
    if top8 in(0x16,): return f'MODIFY/BITREV I{(w>>32&7)+(8 if w>>38&1 else 0)},{sx(w&0xffffffff,32):#x}'
    if top8==0x17: return f'PUSH/POP {w>>32&0xff:#x}'
    if top8==0x18: return f'CJUMP/RFRAME {w:012x}'
    if t3==0: return f'? {w:012x}'
    if t3==2: # type 3
        g=w>>32&1; d=w>>31&1; I=(w>>41&7)+8*g; M=(w>>38&7)+8*g; u=r(w>>23&0x7f); m='PM' if g else 'DM'
        x=f'{m}(I{I},M{M})' if w>>44&1 else f'{m}(M{M},I{I})'
        return cj(w>>33&31)+(comp(w)+', ' if comp(w) else '')+(f'{x}={u}' if d else f'{u}={x}')
    if t3==3:
        if not w>>44&1: # type 4
            g=w>>40&1; d=w>>39&1; U=w>>38&1; I=(w>>41&7)+8*g; dat=sx(w>>27&63,6); dr=f'R{w>>23&15}'; m='PM' if g else 'DM'
            x=f'{m}(I{I},{dat:#x})' if U else f'{m}({dat:#x},I{I})'
            return cj(w>>33&31)+(comp(w)+', ' if comp(w) else '')+(f'{x}={dr}' if d else f'{dr}={x}')
        if not w>>43&1:
            su=(w>>38&31)<<2|(w>>31&3); du=w>>23&0x7f
            return cj(w>>33&31)+(comp(w)+', ' if comp(w) else '')+f'{r(du)}={r(su)}'
        return cj(w>>33&31)+(comp(w)+', ' if comp(w) else '')+f'R{w>>31&3|(w>>38&3)<<2}<->S{w>>23&15}'
    if t3==4:
        if not w>>44&1:
            return cj(w>>33&31)+f'T6 mem+shift {w:012x}'
        g=w>>37&1; I=(w>>41&7)+8*g; M=(w>>38&7)+8*g; return f'{"PM" if g else "DM"}(I{I},M{M})={w&0xffffffff:#x}'
    if t3==5:
        g=w>>44&1; I=(w>>41&7)+8*g; d=w>>40&1; u=r(w>>32&0x7f); x=f'{"PM" if g else "DM"}({sx(w&0xffffffff,32):#x},I{I})'
        return f'{x}={u}' if d else f'{u}={x}'
    if t3==1:
        di,dm,pi,pm=w>>41&7,w>>38&7,w>>30&7,w>>27&7
        return f'T1 {comp(w)}, DM(I{di},M{dm}){"=" if w>>44&1 else "->"}R{w>>33&15}, PM(I{pi+8},M{pm+8}){"=" if w>>37&1 else "->"}R{w>>23&15}'
    if t3 in(6,7):
        d=w>>44&1; I=w>>41&7; M=w>>38&7; dr=w>>23&15
        t=f'(M{(w>>27&7)+8},I{(w>>30&7)+8})' if t3==6 else f'PC{sx(w>>27&63,6):+#x} [{p2a(p)+sx(w>>27&63,6):#x}]'
        return cj(w>>33&31)+f'JUMP {t}, ELSE {comp(w)}, '+(f'DM(I{I},M{M})=R{dr}' if d else f'R{dr}=DM(I{I},M{M})')
    return f'? {w:012x}'
def p2a(p):
    base=(p-0x100000)//2+0x80000; base&=~0x1ffff
    return base+(p-(0x100000+2*(base-0x80000)))//3
def a2p(a): base=a&~0x1ffff; return 0x100000+2*(base-0x80000)+3*(a-base)
if __name__=='__main__':
    k=sys.argv[1]; L=Ldr(e2(k)); a,e=int(sys.argv[2],0),int(sys.argv[3],0)
    while a<e:
        p=a2p(a)
        if p in L.where and p+2 in L.where: print(f'{a:#x} [{p:#x}]{"" if p in L.start48 else "v"}: {dis(p,L)}')
        a+=1
