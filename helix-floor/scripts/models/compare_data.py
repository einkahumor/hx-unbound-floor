"""Archive entries, models, graphs and DSP primitives: what each model shares with the Floor."""
import glob,hashlib,collections
from fwdir import U,MODELS
from graphs import *
def entries():
    H=collections.defaultdict(list)
    for k in MODELS:
        for f in sorted(glob.glob(f'{U}{k}/entry*.bin')): d=open(f,'rb').read(); H[hashlib.md5(d).digest()].append((k,int(f[-6:-4]),len(d)))
    for l in H.values():
        if len({x[0] for x in l})>1: print('  identical:',', '.join(f'{k} {i}' for k,i,_ in l),f'({l[0][2]:,} B)')
def shapes(gl):
    memo={}
    def h(c):
        if c in memo: return memo[c]
        memo[c]='rec'; o=[]
        for r in gl.mem(c):
            t=r[6]; o.append((h(t) if 0x600000<=t<0x600000+gl.ncomp else t,gl.pl(r[7],r[8]),gl.pl(r[9],r[10]),gl.pl(2*r[11],r[12]),r[13:16],r[4]))
        memo[c]=hashlib.md5(repr(o).encode()).hexdigest(); return memo[c]
    return {c:h(c) for c in range(0x600000,0x600000+gl.ncomp)}
if __name__=='__main__':
    print('entries'); entries(); X={k:load(k) for k in MODELS}; H={k:set(shapes(X[k][1]).values()) for k in MODELS}; R={k:registry(k) for k in MODELS}
    F={m['name']:m for m in X['floor'][0].models}
    for k in MODELS:
        B={m['name']:m for m in X[k][0].models}; both=F.keys()&B.keys(); same=[n for n in both if repr(F[n]['params'])==repr(B[n]['params'])]
        print(f"{k}: {len(B)} models, {len(both)} also on the Floor, {len(same)} of them with the same parameters, {sum(F[n]['id']==B[n]['id'] for n in both)} with the same ID; "
              f"{len(H[k])} composites, {len(H[k]&H['floor'])} the Floor has too; {len(R[k])} primitives, extra {[hex(t) for t in sorted(R[k].keys()-R['floor'].keys())]}, missing {[hex(t) for t in sorted(R['floor'].keys()-R[k].keys())]}")
        print('    only here:',sorted(B.keys()-F.keys())); print('    only on the Floor:',sorted(F.keys()-B.keys())[:8],'...' if len(F.keys()-B.keys())>8 else '')
