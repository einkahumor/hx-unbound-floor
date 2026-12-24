"""Translate stock Floor addresses (hooks + stock symbols of firmware_map.json) to the other models."""
import json,sys
from arm_match import *
from fwdir import FLOOR
FM=FLOOR+'/docs/firmware_map.json'; OUT=FLOOR+'/docs/model_addresses.json'
class Map:
    def __init__(s,a,b):
        s.A,s.B=get(a),get(b); s.R,s.P=pickle.load(open(f'{C}match_{a}_{b}.pkl','rb')); s.al={}; s.pool={}
        A=s.A
        for f in s.R:
            for k in A.f[f]['keys']:
                if k in A.lit:
                    o=A.ins.get(k)
                    if o and '[pc, #' in o[2]:
                        s.pool.setdefault(((k+4)&~3)+int(o[2].split('#')[-1].rstrip(']'),0),(f,k))
        s.pk=sorted(p for p,c in s.P.items() if c.most_common(1)[0][1]*2>sum(c.values()) and p>=0x10000000)
    def align(s,f):
        if f not in s.al:
            g=s.R[f][0]; x,y=s.A.f[f],s.B.f[g]
            sm=difflib.SequenceMatcher(None,x['tok'],y['tok'],autojunk=False); d={}
            for op,i0,i1,j0,j1 in sm.get_opcodes():
                if op=='equal' or (op=='replace' and i1-i0==j1-j0):
                    for i,j in zip(range(i0,i1),range(j0,j1)): d[x['keys'][i]]=(y['keys'][j],op=='equal')
            s.al[f]=d
        return s.al[f]
    def code(s,v):
        i=bisect.bisect_right(s.A.fst,v)-1
        while i>=0 and v-s.A.fst[i]<0x6000:
            f=s.A.fst[i]
            if v in s.A.f[f]['keys'] or v==f:
                if f not in s.R: return None,'function not matched'
                g,r=s.R[f]; same=s.A.f[f]['h']==s.B.f[g]['h']
                if v==f: return g,('same function' if same else f'function changed ({r:.0%} alike)')
                h=s.align(f).get(v)
                if h: return h[0],('same function' if same else 'same instruction, function changed' if h[1] else 'instruction differs')
                return None,f'instruction gone (function {g:#x})'
            i-=1
            if v-s.A.fst[i]>0x3000: break
        return None,None
    def conv(s,v):
        for off in (0,4):
            e=(v&~1)-off
            if e in s.A.ven:   # veneer (or its address word): the other model's veneer to the same function
                t,h=s.code(s.A.ven[e])
                for a,x in s.B.ven.items():
                    if t and x==t: return a+off+(v&1),'veneer'
        t,h=s.code(v&~1)
        if h: return (t+(v&1) if t else None),h
        if v in s.pool:
            f,k=s.pool[v]; h=s.align(f).get(k)
            if h and h[0] in s.B.ins and '[pc, #' in s.B.ins[h[0]][2]:
                return ((h[0]+4)&~3)+int(s.B.ins[h[0]][2].split('#')[-1].rstrip(']'),0),'literal of '+('same function' if s.A.f[f]['h']==s.B.f[s.R[f][0]]['h'] else 'changed function')
        if v in s.P:
            c=s.P[v].most_common(2)
            if c[0][1]*2>sum(s.P[v].values()): return c[0][0],f'data, {c[0][1]} references'
        i=bisect.bisect_right(s.pk,v)-1
        lo=s.pk[i] if i>=0 else None; hi=s.pk[i+1] if i+1<len(s.pk) else None
        dl=s.P[lo].most_common(1)[0][0]-lo if lo else None; dh=s.P[hi].most_common(1)[0][0]-hi if hi else None
        if lo and v-lo<0x2000 and dl==dh: return v+dl,f'data, between two matches'
        if lo and v-lo<0x40: return v+dl,'data, offset from a match'
        for n in (64,32,16):
            r=s.A.im.rd(v&~1,n)
            if r and len(set(r))>4 and len(s.A.im.find(r))==1:
                q=s.B.im.find(r)
                if len(q)==1 and q[0]: return q[0]+(v&1),f'same {n} bytes'
        return None,'not found'
def dsp_groups(k):
    """dsp-opt's code ranges: address in the other model if every instruction is the same apart from addresses."""
    import dsp_match as d; o=json.load(open(FLOOR+'/floor/dsp_opt_floor.json')); cm,P=pickle.load(open(f'{C}dmatch_floor_{k}.pkl','rb'))
    A={t[1]:t[2] for t in d.toks('floor')}; B={t[1]:t[2] for t in d.toks(k)}; r={}
    for g in o['groups']:
        ks=[p for p in A if g['first']<=p<g['end']]; off={cm[p]-p if p in cm and d.mask(A[p])==d.mask(B[cm[p]]) else None for p in ks}
        r[g['name']]=(g['first'],g['first']+off.pop(),'yes','same DSP code') if len(off)==1 and None not in off else (g['first'],None,'no','DSP code differs')
    return r,P
def verdict(t,why):
    if t is None: return 'no'
    return 'yes' if any(w in why for w in ('same function','data, ','veneer','register','bytes','DSP')) else 'check'
def num(x):
    try: return int(x,16)
    except Exception: return None
def main():
    d=json.load(open(FM)); res={'about':'Floor 3.80.0 hook and symbol addresses in the other models, 3.80.0 (scripts/models/port_map.py). Per model: [address, verdict, why]. yes = same function or data found; check = found, but the code around it changed; no = not found. Read from the files, nothing tested on a unit.','hooks':{},'dsp_code':{},'symbols':{}}
    items=[('hooks',h['id'],h['owner'],num(h.get('addr',''))) for h in d['hooks'] if h['space']=='arm' and not h.get('not_in_stock_image')]+[('symbols',x['name'],None,num(x['addr'])) for x in d['stock_symbols']]
    for m in sys.argv[1:] or ('lt','rack','stomp','xl','fx'):
        M_=Map('floor',m); G,P=dsp_groups(m); own=collections.defaultdict(collections.Counter)
        for kind,n,o,v in items:
            if not v or (kind=='symbols' and v<0x8c000): continue       # structure offsets
            if v>=0x40000000: t,why=v,'chip register'
            elif v<0x700000: c=P.get(v); t,why=(c.most_common(1)[0][0],'data, DSP') if c else (None,'not found (DSP)')
            else: t,why=M_.conv(v)
            e=res[kind].setdefault(n,{'floor':hex(v),**({'owner':o} if o else {})}); e[m]=[hex(t) if t else None,verdict(t,why),why]; own[o or 'stock symbols'][e[m][1]]+=1
        for n,(v,t,ok,why) in G.items(): res['dsp_code'].setdefault(n,{'floor':hex(v)})[m]=[hex(t) if t else None,ok,why]; own['dsp-opt'][ok]+=1
        print(m); [print(f"   {o:14} yes {c['yes']:3}  check {c['check']:3}  no {c['no']:3}") for o,c in sorted(own.items())]
    if '--write' in sys.argv or len(sys.argv)==1:
        def row(x): return json.dumps(x,ensure_ascii=False)
        with open(OUT,'w') as f:
            f.write('{\n "about": '+row(res['about']))
            for k in ('hooks','dsp_code','symbols'): f.write(f',\n "{k}": {{\n'+',\n'.join(f'  {row(n)}: {row(e)}' for n,e in res[k].items())+'\n }')
            f.write('\n}\n')
if __name__=='__main__': main()
