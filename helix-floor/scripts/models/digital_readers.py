"""Every graph member that reads the digital receiver: S/PDIF reader 0x2a98, Variax reader 0x2a9a, link receives on 30/31/34/35."""
from graphs import *
READ={0x2a98:'S/PDIF',0x2a9a:'Variax'}
def readers(k):
    _,gl,_,_=load(k)
    for c,dsp in ((0x600000,'DSP0'),(0x600001,'DSP1')):
        for path,d in gl.walk(c):
            if d['flag']: continue
            v=[b for _,b in d['init']]; link=[x for x in v if x in (30,31,34,35)]
            if d['type'] in READ or (d['type']==0x232b and link): yield dsp,'.'.join(map(str,path)),READ.get(d['type'],'link receive'),v
if __name__=='__main__':
    for k in sys.argv[1:] or ('floor','lt','rack'):
        print(k)
        for r in readers(k): print('  ',*r)
