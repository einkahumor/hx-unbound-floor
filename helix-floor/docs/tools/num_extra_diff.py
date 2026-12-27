"""A.hxf B.hxf: bytes of the main program that differ between a build without and with NAM_KEY_NEW_IDS, outside more_ids.py's own places."""
import sys; sys.path[:0]=['helix-floor/floor']
import more_ids as mi, stage_main as sm, patch_amp as pa
a,b=(sm.Image(pa.get_entry_swapped(pa.load_l6ia_from_any(p)[0],0)) for p in sys.argv[1:3])
pt=mi.patches(0x28070dc4); ours=set()
for va,(w,n) in pt.items(): ours|=set(range(va,va+len(n)))
for name,lo,hi in (('seg2',0x28000000,0x28156D20),('seg0',0x10000000,0x1001FBF0),('seg1',0x20000000,0x200066C4)):
    try: x,y=a.rd(lo,hi-lo),b.rd(lo,hi-lo)
    except SystemExit as e: print(name,e); continue
    d=[lo+i for i in range(len(x)) if x[i]!=y[i] and lo+i not in ours]; runs=[]
    for v in d:
        if runs and v-runs[-1][1]<=8: runs[-1][1]=v
        else: runs.append([v,v])
    print(name,len(d),'bytes in',len(runs),'runs')
    for u,v in [r for r in runs if r[0]>=0x28010000]: print('  ',hex(u),v-u+1,a.rd(u,min(20,v-u+1)).hex(),'->',b.rd(u,min(20,v-u+1)).hex())
