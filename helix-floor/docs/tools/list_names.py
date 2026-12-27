import os,sys,struct
R=os.path.expanduser('~/Code/hx-unbound-floor-all'); sys.path[:0]=[R+'/tests',R+'/helix-floor/floor',R+'/tools']
os.environ.setdefault('HX_FLOOR_HXF',os.path.expanduser('~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf'))
import test_floor_model_names as T
M=T.M
u=T.Unit(sys.argv[1]); before=u.all()
r0,i0=T.live(u.rd)
u.run(M.load()[1]['nm_apply'],1); r1,i1=T.live(u.rd)
z=lambda b:b.split(b'\0')[0].decode()
seen=set()
for k in r1:
    if k[1] in seen: continue
    seen.add(k[1])
    its=[(z(i0[j][1]),z(i1[j][1]),j[0]) for j in i1 if j[2]==k[1]]
    if ' Key' in z(r0[k][1]) or ' Key' in z(r1[k][1]) or any('Sidechain' in a for a,_,_ in its) or (its and its[0][2]>=44 and ('Key' in z(r0[k][1]))):
        print(k, '|',z(r0[k][1]),'->',z(r1[k][1]),'| list',its)
print('state',u.get(M.HOME+M.HEAD_STATE)); u.run(M.load()[1]['nm_apply'],0); print('back to the image:',u.all()==before)
