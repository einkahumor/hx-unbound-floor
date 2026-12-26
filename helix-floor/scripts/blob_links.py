#!/usr/bin/env python3
"""What sets each value of a model's graph: every write its model blob makes, followed back to the knobs (slots) and the meters it
comes from, with the graph members it writes to and reads.

  blob_links.py <hxf or l6ia> <model name>

Found with it, 2026-12-25 (ODT1): in Line 6's hidden HD2_CompressorTransientShaperStereo Attack (slot 1) and Sustain (slot 2) reach
the left side's gains (members 24, 25) only; the right's (16, 17) have their envelopes but no knob."""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "helix-floor", "floor"), os.path.join(ROOT, "tools")]
import graph_lib as gl  # noqa: E402
import model_blob as mb  # noqa: E402
import patch_amp as pa  # noqa: E402


def show(path,name):
    d,_=pa.load_l6ia_from_any(os.path.expanduser(path))
    db=pa.parse_entry3_full(pa.get_entry_swapped(d,4)); w=gl.e2_words(pa.get_entry_swapped(d,5)); b0=gl.blob(w,0)
    m=pa.find_model(db,name); x=mb.Blob.load(gl.blob(w,m['blob_index']))
    t=gl.table(b0,x.tree[0][1]); nodes,edges=gl.map_tables(x.pm)
    slot={}
    for k in range(x.pm[21]):
        r=x.pm[x.pm[6]+4*k:x.pm[6]+4*k+4]; slot.setdefault(r[0],[]).append(r[2])
    print('==',os.path.basename(path),name,'nodes',len(nodes),'edges',len(edges),'members',len(t))
    def desc(k):
        nd=nodes[k]
        if nd[3]==2:
            ws=x.pm[nd[0]:nd[0]+4]; vals=[]
            for q in ws:
                try: vals.append(x.value(q))
                except Exception: vals.append(q)
            p=next((v for v in vals if isinstance(v,list)),[0])
        elif nd[3]==1: p=x.value(x.pm[nd[0]])
        if nd[3] in (1,2):
            mem=p[0]; r=t[mem-1] if mem else None
            if nd[3]==2: return f"R{vals}{':'+hex(r[6])+str(gl.io(b0,r,7)) if r else ''}"
            return f"{'W' if nd[3]==1 else 'R'}[{mem}{':'+hex(r[6])+str(gl.io(b0,r,7))+str(gl.io(b0,r,9)) if r else ''} pid {x.pm[nd[0]+1]}]"
        return f"op{nd[3]}"+(f" slot{slot[k]}" if k in slot else '')
    def back(k,seen=()):
        s=[f for f,tt,_,_ in edges if tt==k]
        if k in seen: return '...'
        return desc(k)+(' <- ('+', '.join(back(q,seen+(k,)) for q in s)+')' if s else '')
    for k,nd in enumerate(nodes):
        if nd[3]==1: print('  ',back(k)[:1200])
    rd=[k for k,nd in enumerate(nodes) if nd[3]==2]
    print('  READS',[desc(k) for k in rd])

if __name__ == "__main__":
    show(*sys.argv[1:])
