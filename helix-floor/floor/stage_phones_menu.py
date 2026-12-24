#!/usr/bin/env python3
"""Headphones Monitor menu, DSP and model-database part (NAM_PHONES_MENU=1; docs/PHONES_MONITOR.md).
Run after stage_main (built with NAM_PHONES_MENU=1, which adds the value names); build_floor2.py does both.

Entry 5, Blob 0 (DSP1 system graph 0x600001): test build 2's table (stage_phones_ret34b): Return 3/4
receives and a bus-10 write at 197..201, the headphone group moved to 238..242. Plus: the bus write
(201) is bound to a new root port 48, and the root's port count goes 48 -> 49.
Entry 5, blob 2 (HD2_AppDSP1): test 2's four renumbered words, and the parameter map gets 12 nodes
so that Headphones Monitor = 1..7 switches ports 36/39/42/45 and the new 48 (table in the plan).
New node/edge tables are appended to the map (hxtra patch_comp's method); the init records and the
relocation list are rebuilt after it, with a default of 0 (off) for port 48.
Entry 4 (model database): phonesSelect's int max 3 -> 7.

NAM_PHONES_DIGITAL=1 (docs/PHONES_DIGITAL_PLAN.md): values 8..11 put Digital In (S/PDIF in, link channels 34 / 35)
in the headphones instead of Return 3/4. No new members: 197 / 198 (today fillers, the same Return 3/4 receives)
stay; 199 / 200 receive channels 34 / 35 into the same buffers 4 / 5 and are bound to a new root port 49 (on for
8..11), so they overwrite Return 3/4 only then. Root ports 50; port 48 (the bus-10 write) on for 4..11; the
phonesSelect max 3 -> 11.

usage: stage_phones_menu.py <in.l6ia> <out.l6ia>
"""
import struct
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import l6ia  # noqa: E402
import patch_amp as pa  # noqa: E402
from stage_model import BLOB0_CAP  # noqa: E402
from stage_slots import sums, GRAPHS  # noqa: E402
import stage_phones_ret34b as t2  # noqa: E402
import phones_menu_arm  # noqa: E402

E_DB, E_GL = 4, 5
NEW_PORT = 48
DIGITAL = phones_menu_arm.DIGITAL
DIG_PORT = 49                                       # NAM_PHONES_DIGITAL: enables 199 / 200 (Digital In receives)
DIG_CH = {199: 34, 200: 35}                         # S/PDIF in L / R (the Key list's S/PDIF L / R, input_tap.MAP)
if DIGITAL:
    PORT_BITS = {36: (1, 2, 4, 5, 8, 9), 39: (1, 3, 4, 6, 8, 10), 42: (1, 4, 8), 45: (1, 4, 8),
                 48: tuple(range(4, 12)), 49: (8, 9, 10, 11)}
else:
    PORT_BITS = {36: (1, 2, 4, 5), 39: (1, 3, 4, 6), 42: (1, 4), 45: (1, 4), 48: (4, 5, 6, 7)}
PORT_BITS_RET = {36: (1, 2, 4, 5), 39: (1, 3, 4, 6), 42: (1, 4), 45: (1, 4), 48: (4, 5, 6, 7)}
# values 1..7 switch exactly as without Digital In; port 49 is off for them
assert all(tuple(v for v in on if v <= 7) == PORT_BITS_RET.get(p, ()) for p, on in PORT_BITS.items())
NEW_PORTS = sorted(p for p in PORT_BITS if p >= NEW_PORT)
N_PORTS = NEW_PORT + len(NEW_PORTS)                 # root ports: 49, or 50 with Digital In
STOCK_PORT_BITS = {36: (1, 2), 39: (1, 3), 42: (1,), 45: (1,)}
VALUES = range(1, phones_menu_arm.MAX_VALUE + 1)

# the stock parameter-map pieces this rewires (node index -> what), checked before use
IN, C1, C2, C3, OR36, OR39 = 102, 100, 103, 101, 150, 151
W36, W39, W42, W45 = 106, 105, 104, 163
STOCK_EDGES = [(OR36, W36), (OR39, W39), (C1, W42), (C1, W45)]


# ---------------------------------------------------------------- parameter map

def pmap_sizes(pm):
    """hxtra patch_comp.pmap_sizes: the size words (header 12..17) as the tables give them."""
    a = pm[0]
    nA, _, nC, nD, nE, _ = pm[18:24]
    nodes = [pm[a + 10 * k: a + 10 * k + 10] for k in range(nA)]
    inputs = sum(n[8] for n in nodes)
    return [sum(n[5] for n in nodes), nA, nD + sum(n[4] for n in nodes) + inputs, nC + nD + inputs, nD, nE]


def tables(pm):
    a, c = pm[0], pm[4]
    nodes = [list(pm[a + 10 * k: a + 10 * k + 10]) for k in range(pm[18])]
    edges = [list(pm[c + 4 * k: c + 4 * k + 4]) for k in range(pm[20])]
    return nodes, edges


def evaluate(b, pm, value, writer_ports):
    """Value of each port writer for Headphones Monitor = value: int input (op 11), == const (op 67),
    OR (op 88), write (op 1). Only nodes on the way from the input to these writers are evaluated."""
    nodes, edges = tables(pm)
    ins = {}
    for f, t, _, k in edges:
        ins.setdefault(t, []).append((k, f))
    memo = {}

    def val(n):
        if n in memo:
            return memo[n]
        nd = nodes[n]
        src = [f for _, f in sorted(ins.get(n, []))]
        op = nd[3]
        if n == IN:
            v = value
        elif op == 67:
            assert len(src) == 1
            v = int(val(src[0]) == pm[nd[0]])
        elif op == 88:
            assert len(src) == 2
            v = int(bool(val(src[0]) or val(src[1])))
        elif op == 1:
            assert len(src) == 1
            v = val(src[0])
        else:
            raise AssertionError(f"node {n}: op {op} on the Headphones Monitor path")
        memo[n] = v
        return v
    return {port: val(w) for port, w in writer_ports.items()}


def writer_of(b, pm, port):
    nodes, _ = tables(pm)
    w = [k for k, nd in enumerate(nodes) if nd[3] == 1 and list(pm[nd[0]: nd[0] + 3]) == [13, port, 0]]
    assert len(w) == 1, f"{len(w)} writers of root port {port}"
    return w[0]


def new_pmap(pm):
    """The parameter map with the new nodes and rewired edges (new tables appended).
    Returns (map, old node count, {port: blob-map offset of its writer's path data}, new nodes)."""
    if DIGITAL:
        return new_pmap_digital(pm)
    pm = list(pm)
    assert pmap_sizes(pm) == pm[12:18], "the map's size words do not follow its tables"
    nodes, edges = tables(pm)
    nA = len(nodes)
    # stock checks
    assert nodes[IN][3] == 11
    for n, k in ((C1, 1), (C2, 2), (C3, 3)):
        assert nodes[n][3] == 67 and pm[nodes[n][0]] == k and [f for f, t, _, _ in edges if t == n] == [IN]
    for n in (OR36, OR39):
        assert nodes[n][3] == 88
    for n, port in ((W36, 36), (W39, 39), (W42, 42), (W45, 45)):
        assert nodes[n][3] == 1 and list(pm[nodes[n][0]: nodes[n][0] + 3]) == [13, port, 0]
    for f, t in STOCK_EDGES:
        assert [e for e in edges if e[1] == t] == [[f, t, 0, 0]], f"edge into {t} is not stock"

    data = len(pm)                                   # constants 4..7, then W48's {path 13, port 48, 0}
    pm += [4, 5, 6, 7, 13, NEW_PORT, 0]
    cmp_t, or_t, wr_t = nodes[C1], nodes[OR36], nodes[W36]
    new = {}

    def add(name, tmpl, data_off=None):
        n = list(tmpl)
        n[2] = len(nodes)
        if data_off is not None:
            n[0] = data_off
        new[name] = len(nodes)
        nodes.append(n)
    for k in (4, 5, 6, 7):
        add(f"c{k}", cmp_t, data + k - 4)
    for name in ("o45", "o46", "o67", "X36", "X39", "X1", "X48"):
        add(name, or_t)
    add("W48", wr_t, data + 4)
    N = new
    rm = {tuple(e) for e in STOCK_EDGES}
    edges = [e for e in edges if (e[0], e[1]) not in rm]
    add_e = [(IN, N["c4"], 0), (IN, N["c5"], 0), (IN, N["c6"], 0), (IN, N["c7"], 0),
             (N["c4"], N["o45"], 0), (N["c5"], N["o45"], 1),
             (N["c4"], N["o46"], 0), (N["c6"], N["o46"], 1),
             (N["c6"], N["o67"], 0), (N["c7"], N["o67"], 1),
             (OR36, N["X36"], 0), (N["o45"], N["X36"], 1),
             (OR39, N["X39"], 0), (N["o46"], N["X39"], 1),
             (C1, N["X1"], 0), (N["c4"], N["X1"], 1),
             (N["o45"], N["X48"], 0), (N["o67"], N["X48"], 1),
             (N["X36"], W36, 0), (N["X39"], W39, 0), (N["X1"], W42, 0), (N["X1"], W45, 0),
             (N["X48"], N["W48"], 0)]
    edges += [[f, t, 0, k] for f, t, k in add_e]
    edges.sort(key=lambda e: e[0])                   # stock order: by source node (stable)
    pm[0] = len(pm)
    pm += [w for nd in nodes for w in nd]
    pm[4] = len(pm)
    pm += [w for e in edges for w in e]
    pm[18], pm[20] = len(nodes), len(edges)
    pm[12:18] = pmap_sizes(pm)
    return pm, nA, {NEW_PORT: data + 4}, N


def stock_map_check(pm, nodes, edges):
    assert nodes[IN][3] == 11
    for n, k in ((C1, 1), (C2, 2), (C3, 3)):
        assert nodes[n][3] == 67 and pm[nodes[n][0]] == k and [f for f, t, _, _ in edges if t == n] == [IN]
    for n in (OR36, OR39):
        assert nodes[n][3] == 88
    for n, port in ((W36, 36), (W39, 39), (W42, 42), (W45, 45)):
        assert nodes[n][3] == 1 and list(pm[nodes[n][0]: nodes[n][0] + 3]) == [13, port, 0]
    for f, t in STOCK_EDGES:
        assert [e for e in edges if e[1] == t] == [[f, t, 0, 0]], f"edge into {t} is not stock"


def new_pmap_digital(pm):
    """NAM_PHONES_DIGITAL: the same kinds of nodes (== const, 2-input OR, root-port write) for values 4..11 and
    ports 36 / 39 / 42 / 45 / 48 / 49 (PORT_BITS); verify() checks the result with the evaluator."""
    pm = list(pm)
    assert pmap_sizes(pm) == pm[12:18], "the map's size words do not follow its tables"
    nodes, edges = tables(pm)
    nA = len(nodes)
    stock_map_check(pm, nodes, edges)
    data = len(pm)                                   # constants 4..11, then {13, 48, 0}, {13, 49, 0}
    pm += list(range(4, 12)) + [13, NEW_PORT, 0, 13, DIG_PORT, 0]
    cmp_t, or_t, wr_t = nodes[C1], nodes[OR36], nodes[W36]
    new = {}
    add_e = []

    def add(name, tmpl, data_off=None, srcs=()):
        n = list(tmpl)
        n[2] = len(nodes)
        if data_off is not None:
            n[0] = data_off
        new[name] = len(nodes)
        nodes.append(n)
        for k, f in enumerate(srcs):
            add_e.append((f, new[name], k))
        return new[name]
    c = {k: add(f"c{k}", cmp_t, data + k - 4, (IN,)) for k in range(4, 12)}
    o = lambda name, a, b: add(name, or_t, None, (a, b))
    p45, p67, p89, p1011 = o("p45", c[4], c[5]), o("p67", c[6], c[7]), o("p89", c[8], c[9]), o("p1011", c[10], c[11])
    p48, p610 = o("p48", c[4], c[8]), o("p610", c[6], c[10])
    v47, v811 = o("v47", p45, p67), o("v811", p89, p1011)
    X48 = o("X48", v47, v811)
    X36 = o("X36", OR36, o("q36", p45, p89))
    X39 = o("X39", OR39, o("q39", p48, p610))
    X1 = o("X1", C1, p48)
    add("W48", wr_t, data + 8, (X48,))
    add("W49", wr_t, data + 11, (v811,))
    rm = {tuple(e) for e in STOCK_EDGES}
    edges = [e for e in edges if (e[0], e[1]) not in rm]
    add_e += [(X36, W36, 0), (X39, W39, 0), (X1, W42, 0), (X1, W45, 0)]
    edges += [[f, t, 0, k] for f, t, k in add_e]
    edges.sort(key=lambda e: e[0])                   # stock order: by source node (stable)
    pm[0] = len(pm)
    pm += [w for nd in nodes for w in nd]
    pm[4] = len(pm)
    pm += [w for e in edges for w in e]
    pm[18], pm[20] = len(nodes), len(edges)
    pm[12:18] = pmap_sizes(pm)
    return pm, nA, {NEW_PORT: data + 8, DIG_PORT: data + 11}, new


def rebuild_blob2(b):
    """Blob 2 with the new map; init records and relocation list rebuilt after it (hxtra's layout),
    one new init record per new root port (48; 49 with Digital In) = 0."""
    b = list(b)
    assert b[0] == 3 and b[6] < b[10] < b[4] < b[8] and b[8] + 2 * b[9] == len(b), "unexpected blob layout"
    po, pl, pin, npin, ini, nini, sub, nsub = b[6], b[7], b[10], b[11], b[4], b[5], b[8], b[9]
    pm, nA_old, wr_data, N = new_pmap(b[po: po + pl])
    assert sorted(wr_data) == NEW_PORTS
    pins = [b[pin + 4 * k: pin + 4 * k + 4] for k in range(npin)]
    ports = sorted(r[1] for r in pins if b[r[0]: r[0] + 2] == [1, 0] and r[3] == 2)
    assert ports == list(range(NEW_PORT)), "root port defaults are not ports 0..47"
    out = b[:po]
    new_po = len(out)
    assert new_po == po
    out += pm
    new_pin = len(out)
    nnew = len(NEW_PORTS)
    vals = new_pin + 4 * (npin + nnew) + 2 * (nini + 2 * nnew) + 2 * nsub
    for r in pins:
        out += r
    for k, port in enumerate(NEW_PORTS):             # each its own value array, as in stock
        out += [13, port, vals + 2 * k, 2]           # root port 48 (49): {1, 0} = off until the map sets it
    new_ini = len(out)
    for k in range(nini):
        t, off = b[ini + 2 * k: ini + 2 * k + 2]
        if po <= off < po + pl:
            off += new_po - po
        elif pin <= off < pin + 4 * npin:
            off += new_pin - pin
        else:
            raise AssertionError(f"relocation at {off:#x} is in no table this moves")
        out += [t, off]
    for k, port in enumerate(NEW_PORTS):
        out += [1, new_po + wr_data[port]]           # W48's (W49's) path word
        out += [1, new_pin + 4 * (npin + k)]         # its new init record's path word
    new_sub = len(out)
    assert all(w < po for w in b[sub: sub + 2 * nsub]), "a relocation-list entry points past the node tree"
    out += b[sub: sub + 2 * nsub]
    assert len(out) == vals
    out += [1, 0] * nnew
    out[4], out[5], out[6], out[7] = new_ini, nini + 2 * nnew, new_po, len(pm)
    out[8], out[10], out[11] = new_sub, new_pin, npin + nnew
    return out, N


# ---------------------------------------------------------------- Entry 5

def replace_blob(w, k, words):
    """Entry 5 words with blob k replaced in place; later blobs move by the length difference."""
    d, nb = w[3], w[2]
    ln, off = w[d + 2 * k], w[d + 2 * k + 1]
    assert not (off < d < off + ln), "the directory is inside the blob"
    delta = len(words) - ln
    out = w[:off] + list(words) + w[off + ln:]
    for h in (3, 4):                                 # header: directory offset, Blob 0 offset
        if w[h] > off:
            out[h] = w[h] + delta
    nd = out[3]                                      # (the directory itself may have moved)
    out[nd + 2 * k] = len(words)
    for j in range(nb):
        if j != k and w[d + 2 * j + 1] > off:
            out[nd + 2 * j + 1] = w[d + 2 * j + 1] + delta
    out[5] = len(out)
    assert t2.directory(out)[0][1] == out[4], "Blob 0's offset and the header disagree"
    return out


def apply_e5(e5):
    w = list(struct.unpack('<%dI' % (len(e5) // 4), e5))
    dirs = t2.directory(w)
    (l0, o0), (l2, o2) = dirs[0], dirs[t2.BLOB_DSP1]
    b0, b2 = w[o0: o0 + l0], w[o2: o2 + l2]
    t2.check_stock(b0, b2)
    old_types = t2.member_types(b0)
    heap = [max(sums(b0, g)[k] for g in GRAPHS) for k in (0, 1)]

    mo = t2.STOCK_HDR[3]
    table = [list(b0[mo + 20 * m: mo + 20 * m + 20]) for m in range(t2.N_OLD)]
    new = t2.new_records(b0)
    table = table[:197] + [new[m] for m in range(197, 202)] + table[202:] + \
        [new[m] for m in range(t2.MOVE_TO, t2.MOVE_TO + 5)]
    new_mo = l0
    conn_word = new_mo + 20 * len(table)             # {2 * port, 0}, then the 3-word connection record
    conn_rec = conn_word + 2
    r177 = t2.record(b0, 177)
    stock177_conn = b0[r177[2]: r177[2] + 3]
    assert stock177_conn[0] == 2 and b0[stock177_conn[1]: stock177_conn[1] + 2] == [2 * 42, 0], "member 177's binding"
    table[201][1], table[201][2] = r177[1], conn_rec
    extra = [2 * NEW_PORT, 0, 2, conn_word, 0]
    if DIGITAL:                                      # 199 / 200: channels 34 / 35, bound to port 49 (own records)
        for m, ch in sorted(DIG_CH.items()):
            assert table[m][6] == 0x232b and table[m][1] == 0 and b0[table[m][12]: table[m][12] + 2] == [1, ch - 8]
            at = conn_word + len(extra)              # {2 * 49, 0}, its connection record, the init pair {1, ch}
            extra += [2 * DIG_PORT, 0, 2, at, 0, 1, ch]
            table[m][1], table[m][2], table[m][12] = r177[1], at + 2, at + 5
        words = [x for r in table for x in r] + extra
    else:
        words = [x for r in table for x in r] + extra

    d, nb = w[3], w[2]
    end = o0 + l0
    assert d < end, "the directory is after Blob 0"
    out = w[:end] + words + w[end:]
    out[d] = l0 + len(words)
    for k in range(1, nb):
        if dirs[k][1] >= end:
            out[d + 2 * k + 1] = dirs[k][1] + len(words)
    out[5] = len(out)
    ctab = b0[0x10]
    hdr = o0 + ctab + 7 * (t2.COMP - 0x600000)
    assert out[hdr] == NEW_PORT
    out[hdr], out[hdr + 2], out[hdr + 3] = N_PORTS, t2.N_NEW, new_mo

    l2n, o2n = t2.directory(out)[t2.BLOB_DSP1]
    nb2 = list(out[o2n: o2n + l2n])
    for wd, (old, nv) in t2.B2_REFS.items():
        assert nb2[wd] == old
        nb2[wd] = nv
    nb2, N = rebuild_blob2(nb2)
    out = replace_blob(out, t2.BLOB_DSP1, nb2)

    l0n, o0n = t2.directory(out)[0]
    l2n, o2n = t2.directory(out)[t2.BLOB_DSP1]
    verify(b0, b2, out[o0n: o0n + l0n], out[o2n: o2n + l2n], old_types, heap, N)
    return struct.pack('<%dI' % len(out), *out), N


def verify(b0, b2, nb0, nb2, old_types, heap, N):
    err = pa.sharc_blob0_check(list(nb0), BLOB0_CAP)
    assert err is None, err
    ctab = b0[0x10]
    hdr = ctab + 7 * (t2.COMP - 0x600000)
    diff = [k for k in range(len(b0)) if b0[k] != nb0[k]]
    assert diff == [hdr, hdr + 2, hdr + 3], f"old Blob 0 words changed: {diff[:8]}"
    assert list(nb0[hdr: hdr + 4]) == [N_PORTS, 9, t2.N_NEW, len(b0)]
    t = t2.member_types(nb0)
    assert t[:197] == old_types[:197] and t[202:238] == old_types[202:238] and t[238:243] == old_types[197:202]
    assert t[197:202] == [0x232b] * 4 + [0x25e8]
    mo = nb0[hdr + 3]
    r = nb0[mo + 20 * 201: mo + 20 * 202]
    cr = nb0[r[2]: r[2] + 3]
    assert r[1] == 3 and cr[0] == 2 and list(nb0[cr[1]: cr[1] + 2]) == [2 * NEW_PORT, 0], "201 is not bound to port 48"
    stock_rx = {197: 26, 198: 27, 199: 26, 200: 27}
    rx = {m: (DIG_CH[m] if DIGITAL and m in DIG_CH else ch) for m, ch in stock_rx.items()}
    for m, ch in rx.items():                         # the four receives: channel, buffer, binding
        q = nb0[mo + 20 * m: mo + 20 * m + 20]
        assert list(nb0[q[12]: q[12] + 2]) == [1, ch] and list(nb0[q[10]: q[10] + q[9]]) == [4 + (m - 197) % 2], m
        if DIGITAL and m in DIG_CH:
            cr = nb0[q[2]: q[2] + 3]
            assert q[1] == 3 and cr[0] == 2 and cr[2] == 0 and list(nb0[cr[1]: cr[1] + 2]) == [2 * DIG_PORT, 0], \
                f"{m} is not bound to port {DIG_PORT}"
        else:
            assert q[1] == 0, f"{m} is bound"
        st = t2.record(b0, 58 + (m - 197) % 2)       # the stock receive it was copied from: all else the same
        assert [q[k] for k in range(20) if k not in (0, 1, 2, 5, 10, 12)] == \
            [st[k] for k in range(20) if k not in (0, 1, 2, 5, 10, 12)] and q[0] == q[5] == m, f"member {m}"
    s = sums(nb0, t2.COMP)
    assert s[0] <= heap[0] and s[1] <= heap[1], f"DSP1 graph {s[:2]} > heaps {heap}"
    # blob 2: the four test-2 words, the rest before the map unchanged
    po = b2[6]
    assert all(nb2[k] == b2[k] for k in range(12, po) if k not in t2.B2_REFS)
    assert all(nb2[k] == v for k, (_, v) in t2.B2_REFS.items())
    # the parameter map: stock nodes unchanged, stock edges unchanged except the four rewired
    pm0, pm1 = b2[po: po + b2[7]], nb2[nb2[6]: nb2[6] + nb2[7]]
    n0, e0 = tables(pm0)
    n1, e1 = tables(pm1)
    assert n1[:len(n0)] == n0, "a stock node changed"
    rm = {tuple(e) for e in STOCK_EDGES}
    assert [e for e in e0 if (e[0], e[1]) not in rm] == [e for e in e1 if e[0] < len(n0) and e[1] < len(n0)
                                                         and (e[0], e[1]) not in rm], "stock edges changed"
    assert pmap_sizes(list(pm1)) == list(pm1[12:18])
    # truth table: stock map for 1..3, new map for 1..7
    wp0 = {p: writer_of(b2, pm0, p) for p in STOCK_PORT_BITS}
    wp1 = {p: writer_of(nb2, pm1, p) for p in PORT_BITS}
    for v in VALUES:
        got = evaluate(nb2, pm1, v, wp1)
        want = {p: int(v in on) for p, on in PORT_BITS.items()}
        assert got == want, f"value {v}: ports {got}, want {want}"
        if v <= 3:
            stock = evaluate(b2, pm0, v, wp0)
            assert {p: got[p] for p in stock} == stock, f"value {v} differs from stock"
    # the new init records: ports 48 (49) off
    pin, npin = nb2[10], nb2[11]
    rel = [nb2[nb2[4] + 2 * k + 1] for k in range(nb2[5])]
    nnew = len(NEW_PORTS)
    for k, port in enumerate(NEW_PORTS):
        at = pin + 4 * (npin - nnew + k)
        rec = nb2[at: at + 4]
        assert rec[:2] == [13, port] and rec[3] == 2 and list(nb2[rec[2]: rec[2] + 2]) == [1, 0]
        path_word = nb2[6] + n1[N[f"W{port}"]][0]   # blob offset of W48's {13, 48, 0} (W49's)
        assert nb2[path_word: path_word + 3] == [13, port, 0]
        assert at in rel and path_word in rel, "relocation entries missing"
    assert len(rel) == len(set(rel)) == b2[5] + 2 * nnew
    va = [nb2[pin + 4 * k + 2] for k in range(npin)]
    assert len(va) == len(set(va)), "an init record value array is used by more than one record (stock never shares)"


# ---------------------------------------------------------------- Entry 4

def apply_e4(e4):
    db = pa.parse_entry3_full(e4)
    m = pa.find_model(db, 'HD2_AppDSP1')
    p = [q for q in m['params'] if q['name'] == 'phonesSelect']
    assert len(p) == 1
    off = p[0]['off']
    rec = struct.unpack_from('<5I3i', e4, off)
    assert rec[3:] == (2, 44, 1, 3, 1), f"phonesSelect record {rec} is not stock"
    e4 = bytearray(e4)
    struct.pack_into('<i', e4, off + 24, phones_menu_arm.MAX_VALUE)
    assert struct.unpack_from('<5I3i', e4, off)[3:] == (2, 44, 1, phones_menu_arm.MAX_VALUE, 1)
    return bytes(e4), off


def main():
    src, out = sys.argv[1], sys.argv[2]
    data, _ = pa.load_l6ia_from_any(src)
    new5, N = apply_e5(pa.get_entry_swapped(data, E_GL))
    new4, off = apply_e4(pa.get_entry_swapped(data, E_DB))
    img, _, _ = l6ia.rebuild_archive(data, {E_GL: new5, E_DB: new4})
    open(out, "wb").write(img)
    print(f"phones-menu: 0x600001 243 members, root ports {N_PORTS} (201 -> port 48"
          f"{'; 199 / 200 = Digital In ch 34 / 35 -> port 49' if DIGITAL else ''}); HD2_AppDSP1 map +{len(N)} nodes "
          f"({', '.join(f'{k}={v}' for k, v in N.items())}); truth table 1..{phones_menu_arm.MAX_VALUE} OK")
    print(f"phones-menu: Entry 4 phonesSelect max 3 -> {phones_menu_arm.MAX_VALUE} (record {off:#x})")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
