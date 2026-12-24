"""Do the places our builds add code and data to (firmware_map.json regions the stock Floor leaves free) look free on the other models?
Counts pointers (words of the main program that hold an address inside the region) and stock image bytes there."""
import json,struct,sys
from fwlib import Img
from fwdir import FLOOR
def num(x):
    try: return int(x,16) if isinstance(x,str) else x
    except ValueError: return None
def main():
    d=json.load(open(FLOOR+'/docs/firmware_map.json')); R=[]
    for r in d['regions']:
        a,b=num(r.get('start') or r.get('lo')),num(r.get('end') or r.get('hi'))
        if a and b and r.get('owner') not in (None,'stock') and (0x10000000<=a<0x10100000 or 0x20000000<=a<0x30000000): R.append((r['id'],r['owner'],a,b))
    ks=sys.argv[1:] or ('floor','lt','rack'); W={}
    for k in ks:
        im=Img(k); n=len(im.d)//4; W[k]=(im,sorted(struct.unpack(f'<{n}I',im.d[:4*n])))
        print(k,'segments',[f'{d_:#x}..{d_+l:#x}' for _,l,d_ in im.segs])
    import bisect
    for i,o,a,b in R:
        out=[]
        for k in ks:
            im,w=W[k]; p=bisect.bisect_left(w,b)-bisect.bisect_left(w,a); img=sum(max(0,min(b,d_+l)-max(a,d_)) for _,l,d_ in im.segs); out.append((p,img))
        if any(out[j]!=out[0] for j in range(1,len(out))) or '-v' in sys.argv: print(f'{i:34} {o:12} {a:#x}..{b:#x}',dict(zip(ks,out)))
    print(len(R),'regions checked')
if __name__=='__main__': main()
