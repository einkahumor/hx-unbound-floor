import sys,os; R=os.path.expanduser('~/Code/hx-unbound-floor-all'); sys.path[:0]=[R+'/tools',R+'/helix-floor/floor']
import patch_amp as pa
a,b=(pa.load_l6ia_from_any(p)[0] for p in sys.argv[1:3])
for e in range(16):
    x,y=pa.get_entry_swapped(a,e),pa.get_entry_swapped(b,e)
    if x!=y:
        d=[i for i in range(min(len(x),len(y))) if x[i]!=y[i]]; print('entry',e,len(x)==len(y),len(d),'bytes differ',[(x[i-8:i+8],y[i-8:i+8]) for i in d[:3]])
