"""python3 -I run.py unpack <model>=<file.hxf> ...   (models: floor lt rack stomp xl fx; files from Line 6, kept outside the repo)"""
import os,sys,struct,zlib
from fwdir import U,MODELS
def chunks(b,p,e):
    while p+8<=e:
        n=int.from_bytes(b[p+4:p+8],'big'); yield b[p:p+4],b[p+8:p+8+n]; p+=8+n+(n&1)
def unpack(path):
    b=open(path,'rb').read(); assert b[:4]==b'FORM' and b[8:12]==b'L6FF',path
    z=next(d for t,d in chunks(b,12,len(b)) if t==b'data'); a=next((zlib.decompress(z[o:]) for o in (0,4,8) if z[o:o+1]==b'\x78'),None)
    assert a and a[:4]==b'L6IA','no L6IA archive (HX One is another platform)'
    p=0x18
    for _ in range(struct.unpack_from('>I',a,0x14)[0]):
        i,words=struct.unpack_from('>I',a,p)[0],struct.unpack_from('>I',a,p+0x10)[0]; sub=p+0x24
        crc,n=struct.unpack_from('>2I',a,sub+8); d=a[sub+0x200:sub+0x200+n]; d=b''.join(d[j:j+4][::-1] for j in range(0,len(d),4))
        assert zlib.crc32(d)==crc,f'{path} entry {i}: CRC'
        yield i,d; p=sub+4*words
if __name__=='__main__':
    for x in sys.argv[1:]:
        k,f=x.split('=',1); assert k in MODELS,k; os.makedirs(U+k,exist_ok=True); n=0
        for i,d in unpack(f): open(f'{U}{k}/entry{i:02}.bin','wb').write(d); n+=1
        print(k,n,'entries')
