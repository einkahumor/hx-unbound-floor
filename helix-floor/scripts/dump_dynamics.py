#!/usr/bin/env python3
"""How the stock dynamics blocks are wired (read-only), to pick the ones a Sidechain/Key version can be made of.

    dump_dynamics.py <stock .hxf or .l6ia>                  a list: one line per block in Dynamics' folders
    dump_dynamics.py <stock .hxf or .l6ia> NAME [NAME ...]  all details of the models whose name contains NAME

The details are what stage_sidechain.Model needs: the composite's members (type, kind, buffers in / out, init pairs,
connections, memory words), nested composites, the model blob's paths, writers and meter path, the parameters.
A block is a candidate when its detector is a separate member that reads its own buffer (the key buffer), as Hard
Gate's: InputTap then goes in front of it.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "floor"))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import patch_amp as pa  # noqa: E402
import graph_lib as gl  # noqa: E402
import model_blob as mb  # noqa: E402
import stage_main as smain  # noqa: E402
import stage_sidechain as sidechain  # noqa: E402

DYNAMICS, COMP = 3, 0x600000


def folder_items(im):
    """[(folder name, item name, model name index, preset id)] of Dynamics' folders."""
    out = []
    for sub in range(im.u32(smain.SUBCAT_CNT + 4 * DYNAMICS)):
        folder = im.rd(smain.SUBCAT_NAMES + 104 * DYNAMICS + 26 * sub, 26).split(b"\0")[0].decode("latin1")
        k = 4 * (4 * DYNAMICS + sub)
        lp, lc = im.u32(smain.BLIST_PTR_TAB + k), im.u32(smain.BLIST_CNT_TAB + k)
        for j in range(lc):
            it = im.rd(lp + 48 * j, 48)
            _, ni, _, pid = struct.unpack_from("<IIiH", it, 0)
            out.append((folder, it[14:40].split(b"\0")[0].decode("latin1"), ni, pid))
    return out


def root_comp(blob):
    return blob[blob[2] + 1]


def members(b0, comp, indent="  ", seen=()):
    """The member lines of a composite, nested composites below their member."""
    _, h = gl.header(b0, comp)
    out = [f"{indent}composite {comp:#x} header {h[:3] + [h[4]] + h[6:]} (ports, buffers, members, w4, w6)"]
    for k, r in enumerate(gl.table(b0, comp)):
        out.append(f"{indent}{k:2} type {r[6]:#x} kind {r[4]} {gl.io(b0, r, 7)}->{gl.io(b0, r, 9)}"
                   f" init {[hex(x) for x in gl.init_list(b0, r)]} conn {r[1]}:{gl.conns(b0, r)} mem {r[13:]}")
        if COMP <= r[6] < COMP + b0[0xf] and r[6] not in seen:
            out += members(b0, r[6], indent + "    ", seen + (comp,))
    return out


def blob_lines(words):
    x = mb.Blob.load(words)
    nodes, edges = gl.map_tables(x.pm)
    dt = [x.pm[x.pm[6] + 4 * k: x.pm[6] + 4 * k + 4] for k in range(x.pm[21])]
    out = [f"  blob: tree {[[t[0], hex(t[1]), t[3]] for t in x.tree]} map word 23 = {x.pm[23]}, "
           f"sub {[(x.value(a), x.value(b)) for a, b in x.sub]}",
           f"  slot -> node {[(r[2], r[0]) for r in dt]}; edges {[(a, b) for a, b, _, _ in edges]}"]
    for k, nd in enumerate(nodes):
        if nd[3] == 1:                                 # a writer: {path, pid, kind}
            what = f"writes {x.value(x.pm[nd[0]])} pid {x.pm[nd[0] + 1]} kind {x.pm[nd[0] + 2]}"
        elif nd[3] == 2:                               # the gain-reduction meter's reader
            what = f"reads {x.value(x.pm[nd[0] + 1])}"
        else:
            what = f"data at {nd[0]}"
        out.append(f"    node {k}: op {nd[3]:#x} {nd[4:]} {what}")
    out.append(f"  pins {[(x.value(a), pid, [hex(v) for v in x.value(v_)], kd) for a, pid, v_, kd in x.pins]}")
    bad = mb.stock_rules(x)
    return out + ([f"  STOCK RULES: {bad}"] if bad else [])


def main(path, names):
    data, _ = pa.load_l6ia_from_any(path)
    im = smain.Image(pa.get_entry_swapped(data, 0))
    db = pa.parse_entry3_full(pa.get_entry_swapped(data, 4))
    w = gl.e2_words(pa.get_entry_swapped(data, 5))
    b0 = gl.blob(w, 0)
    _, dm = gl.ldr_view(gl.e2_words(sidechain.e2_payload(data)))
    tab1 = im.u32(smain.TAB1_BASE_PTRS[0])
    cost = {}
    for i in range(823):
        ni, pid, _, c = struct.unpack("<IHHI", im.rd(tab1 + 12 * i, 12))
        cost[ni] = (pid, c)
    by_ni = {m['words'][2]: m for m in db['models']}
    types = set()
    for folder, item, ni, pid in folder_items(im):
        m = by_ni[ni]
        if names and not any(n.lower() in m['name'].lower() for n in names):
            continue
        blob = gl.blob(w, m['blob_index'])
        comp = root_comp(blob)
        tab = gl.table(b0, comp)
        print(f"{folder} / {item}: {m['name']} pid {pid} table1 {cost.get(ni)} blob {m['blob_index']} comp {comp:#x} "
              f"types {[hex(r[6]) for r in tab]} params {[(p['slot'], p['name']) for p in m['params']]}")
        if not names:
            continue
        types |= {r[6] for r in tab if r[4] == 0}
        print("\n".join(members(b0, comp) + blob_lines(blob)))
        for p in m['params']:
            print(f"  param {p['slot']} {p['name']} type {p['type']} {p['min']}..{p['max']} default {p['default']} {p['meta']}")
        print()
    for k in range(290):                         # the registry rows: id, init, .., .., control, process, DM, PM words
        row = [dm.get(0x200000 + 8 * k + j) for j in range(8)]
        if row[0] in types:
            print(f"registry {0x200000 + 8 * k:#x}: {[hex(v) if v is not None else None for v in row]}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
