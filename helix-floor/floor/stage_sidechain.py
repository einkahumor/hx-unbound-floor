#!/usr/bin/env python3
"""NAM_SIDECHAIN=1, step 1 (docs/SIDECHAIN.md): the "Sidechain/Key" folder in Dynamics with Hard Gate Key, a
copy of Hard Gate Mono whose key can come from any input. The stock Hard Gate stays stock.

Runs after stage_kernel, before stage_main (which adds the Entry 0 rows and the folder through e0_rows()).

Entry 2   InputTap (input_tap.py) in the dead code of unused primitives 0x100 / 0x209; 0x100's registry row
          becomes InputTap's (init: the stock 4-word clear; control: the link receive's, pid 1 = the Key index).
          Stock bytes and rows hashed first; ssim runs InputTap against the stock readers / link receive.
Entry 5   Blob 0: a new composite, Hard Gate Mono's (0x6000e0) with InputTap inserted as member 2 (after the
          self tap, writing the key buffer 1; 4 DM words); core, Level and output become members 3, 4, 5.
          A new model blob: Hard Gate Mono's on the new composite, paths renumbered (core [3] -> [4], Level
          [4] -> [5]), InputTap's tree and sub-list entries (path [3]), map word 23 = 3 with its member table
          moved to the map's end, and an int input on slot 6 (Key) writing InputTap's pid 1 (as stock
          HD2_AppDSPFlow2Input's linkLChannel writes its link receive's pid 1).
Entry 4   The model HD2_GateHardGateKeyMono, "Hard Gate Key": Hard Gate Mono's record, parameters and states,
          plus Key (slot 6, int list, Self .. Variax Mags, default Self) and its state.
Entry 0   (e0_rows, called by stage_main) Table 1 row (preset id 382, DSP cost 140), Table 2 row (6 parameters),
          folder 3 of category 3 "Sidechain/Key" with the one item.

NAM_KEY_FILTERS=1 (needs NAM_SIDECHAIN=1; step 2, docs/SIDECHAIN.md): Key Low Cut / Key High Cut, nam-lite GK11's
filters (passed on the unit 2026-11-24) on Hard Gate Key. Two stock biquads (primitive 0x102, copies of the EQ
"Low and High Cut" block's member 2) filter the key buffer 1 -> 1 after InputTap: members 3 high-pass, 4 low-pass;
core, Level and output become members 5, 6, 7. The model blob sets their pids (type 4 / 3, 19.9 / 20100 Hz, gain 0,
Q 0.707) and two float inputs on slots 7, 8 write their pid 2; map word 23 = 5. Entry 4 gets KeyLowCut /
KeyHighCut with the EQ block's ranges ("Key Low Cut" / "Key High Cut"); DSP cost 140 -> 195 (GK11: + 55).

NAM_KEY_LISTEN=1 (needs NAM_KEY_FILTERS=1; step 3, key_listen.py): Key Listen. ListenWrite / ListenRead code and rows
(Entry 2); ListenWrite as member 7 of Hard Gate Key (output -> 8), enabled by root port 0; an int input on slot 9
writing root port 0; Entry 4 KeyListen (Off / On); DSP cost + 10. The system graphs (DSP0 member 85 -> bus 11, DSP1's
headphone read -> ListenRead) change in a separate pass, `--graphs`, after Headphones Monitor's stage. The guards
(main program: save / load / paste / exclusive / Clear Listen / warning) are stage_main's (key_listen_arm.py).

usage: stage_sidechain.py <in.l6ia> <out.l6ia>
       stage_sidechain.py --graphs <in.l6ia> <out.l6ia>   (NAM_KEY_LISTEN: the system graphs, after Headphones Monitor)
       stage_sidechain.py --check <image>      (the finished image: InputTap and the model still as built)
"""
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import l6ia  # noqa: E402
import patch_amp as pa  # noqa: E402
import graph_lib as gl  # noqa: E402
import model_blob as mb  # noqa: E402
import input_tap as it  # noqa: E402
import key_listen as kl  # noqa: E402
import key_listen_out as klo  # noqa: E402
from stage_kernel import E2_MAX  # noqa: E402
from stage_slots import sums  # noqa: E402

E_MAIN, E_COPY, E_DSP, E_DB, E_GL = 0, 1, 2, 4, 5
ENABLED = os.environ.get("NAM_SIDECHAIN") == "1"
KEY_FILTERS = os.environ.get("NAM_KEY_FILTERS") == "1"
KEY_LISTEN = kl.ENABLED
KEY_LISTEN_OUT = klo.ENABLED                   # step 4: Listen Output routing (key_listen_out.py)
SRC_MODEL = "HD2_GateHardGateMono"
NAME, DISPLAY, SHORT = "HD2_GateHardGateKeyMono", "Hard Gate Key", "Hard Gate Key"
FOLDER = (3, "Sidechain/Key")                  # category 3 = Dynamics (Mono, Stereo, Legacy): its 4th folder
# Preset id: fixed (saved presets name it). Ids must be <= 832 (a reverse map of 833 entries, FINDINGS.md); stock
# leaves 380..383, 516..518, 572, 605, 768 free; NAM takes 380 (A2 Lite), 516, 572 (Lite 16 / 14), 768 (Pedal).
MODEL_PID = 382
SRC_COST, COST_SC, COST_KF = 115, 140, 195    # Hard Gate 115; InputTap at most 315 instructions a call (~0.2% of
#                                                a DSP, ~19 units of 9,000), rounded up with a margin; the two
#                                                biquads + 55 (GK11: Hard Gate 115 -> 170)
GATE, CORE, LEVEL = 0x6000e0, 0x23f0, 0x80
GATE_TYPES, GATE_KINDS = [0, 0, CORE, LEVEL, 0], [4, 1, 0, 0, 8]
TAP_MEMBER = 2
TAP_PATH = TAP_MEMBER + 1                      # paths are 1-based member numbers
N_SRC_PAR, KEY_SLOT, KEY_NAME = 5, 6, "Key"
INT_INPUT_OP, WRITE_OP, READ_OP, FLOAT_INPUT_OP = 0x0b, 1, 2, 10
# NAM_KEY_FILTERS: the EQ block's biquad, two copies after InputTap
EQ_DONOR, EQ = "HD2_EQLowCutHighCutMono", 0x6000d2
BIQUAD = 0x102
Q = 0.707
F = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
# (member path, biquad type, frequency = Off, knob slot, Entry 4 name, the donor's parameter, display, short)
FILTERS = ((4, 4, 19.9, 7, "KeyLowCut", "LowCut", "Key Low Cut", "Key LoCut"),
           (5, 3, 20100.0, 8, "KeyHighCut", "HighCut", "Key High Cut", "Key HiCut"))


class Layout:
    """Member layout of Hard Gate Key: step 1 (SC), with the key filters (KF), with Key Listen too (KL). `out`
    (KLO, Listen Output) changes no member: only the Listen code in Entry 2 (lx) and the system graphs."""
    def __init__(self, kf, listen=False, out=False):
        assert kf or not listen, "Key Listen builds on the key filters (Listen = value 8)"
        assert listen or not out, "Listen Output builds on Key Listen: NAM_KEY_LISTEN_OUT=1 needs NAM_KEY_LISTEN=1"
        self.kf, self.listen, self.out = kf, listen, out
        self.lx = klo if out else kl                   # the Entry 2 part: ListenRead, or ListenOut and its control
        self.filters = FILTERS if kf else ()
        n, nl = len(self.filters), int(listen)
        self.types = [0, 0, it.TAP_ID] + [BIQUAD] * n + [CORE, LEVEL] + [kl.LW_ID] * nl + [0]
        self.slot_move = {3: 4 + n, 4: 5 + n, 5: 6 + n + nl}  # core, Level, output (tree slot / path = member + 1)
        self.core_path, self.level_path = 4 + n, 5 + n
        self.lw_member = 5 + n if listen else None
        self.cost = (COST_KF if kf else COST_SC) + kl.COST_ADD * nl
        self.n_par = N_SRC_PAR + 1 + n + nl


LAY = Layout(KEY_FILTERS, KEY_LISTEN, KEY_LISTEN_OUT)
COST = LAY.cost
SLOT_MOVE = LAY.slot_move
N_STOCK_BLOBS = 863                            # Floor 3.80.0: blobs 0..862 (stage_model.N_MODELS)


# ---------------------------------------------------------------- Entry 2
def e2_payload(data):
    e = l6ia.parse(data)[E_DSP]
    return data[e['payload_off']: e['payload_off'] + e['payload_len']]


def check_stock_e2(pm, dm):
    for (lo, hi), crc in it.STOCK_CRC.items():
        got = zlib.crc32(b"".join(pm[a].to_bytes(6, 'little') for a in range(lo, hi))) & 0xffffffff
        assert got == crc, f"the code at {lo:#x}..{hi:#x} is not stock (another stage wrote it?)"
    for a, rec in it.STOCK_RECS.items():
        assert [dm.get(a + k) for k in range(8)] == rec, f"registry row {a:#x} is not stock"
    ids = [dm.get(0x200000 + 8 * k) for k in range(2256 // 8)]
    assert ids.count(it.TAP_ID) == 1 and ids.count(it.TAIL_ID) == 1


def apply_e2(e2, lay=LAY):
    w = gl.e2_words(e2)
    pm, dm = gl.ldr_view(w)
    check_stock_e2(pm, dm)
    secs, syms, code, (na, nb) = it.assemble()
    ldr = []
    for s in secs:
        assert s.kind == "pm"
        ldr += pa.pack_init_l48(s.addr, s.words)
    ldr += pa.pack_init_l32(it.TAP_REC, it.NEW_REC)
    nl = 0
    if lay.listen:                                     # Key Listen: ListenWrite / ListenRead (Out) and their rows
        lb, nl = lay.lx.e2_blocks(pm, dm, pa.pack_init_l48, pa.pack_init_l32)
        ldr += lb
    _, fin = gl.ldr_blocks(w)
    w2 = w[:fin] + ldr + w[fin:]
    new = struct.pack('<%dI' % len(w2), *w2)
    assert len(new) <= E2_MAX, f"Entry 2 {len(new):#x} > {E2_MAX:#x}"
    return new, (na, nb, nl), len(e2), len(new)


def check_e2(e2, lay=LAY):
    """InputTap's code and row as built, and the simulator on this Entry 2. Returns the simulator's numbers."""
    pm, dm = gl.ldr_view(gl.e2_words(e2))
    _, _, code, _ = it.assemble()
    pad = {a for a in range(it.A_LO, it.A_HI) if a not in code} | {a for a in range(it.B_LO, it.B_HI) if a not in code}
    assert all(pm.get(a) == v for a, v in code.items()), "InputTap's code is not as built"
    assert [dm.get(it.TAP_REC + k) for k in range(8)] == it.NEW_REC, "InputTap's registry row is not as built"
    assert [dm.get(it.TAIL_REC + k) for k in range(8)] == it.STOCK_RECS[it.TAIL_REC], "0x209's row changed"
    fails, n_max, n_self = it.simulate(pm, dm)
    assert not fails, "InputTap simulator: " + "; ".join(fails[:5]) + (f" (+{len(fails) - 5})" if len(fails) > 5 else "")
    if lay.listen:
        n_l, n_lmax = lay.lx.check_e2(pm, dm)
        return n_max, n_self, len(pad), (n_l, n_lmax)
    assert [dm.get(kl.LW_REC + k) for k in range(8)] == kl.STOCK_RECS[kl.LW_REC], "0x20f's row changed"
    return n_max, n_self, len(pad), None


# ---------------------------------------------------------------- Entry 5, Blob 0
def other_graph_users(data, ids):
    """InputTap's ids in the I/O pair graphs: Entry 7 (graphs in Entry 5's format) and Entry 6 (no such word at all)."""
    e7 = pa.get_entry_swapped(data, 7)
    w7 = gl.e2_words(e7)
    assert w7[0] == 0x28267e5e, "Entry 7 is not a graph library"
    hits = gl.users_of(gl.blob(w7, 0), ids)
    w6 = gl.e2_words(pa.get_entry_swapped(data, 6))
    hits += [("Entry 6", i) for i, x in enumerate(w6) if x in ids]
    return hits


def check_stock_gate(b0):
    _, h = gl.header(b0, GATE)
    assert h[:3] == [0, 2, 5] and h[4] == 0, f"Hard Gate Mono's header {h}"
    g = gl.table(b0, GATE)
    assert [r[6] for r in g] == GATE_TYPES and [r[4] for r in g] == GATE_KINDS, "Hard Gate Mono's members"
    assert all(r[0] == r[5] == k and r[1] == 0 for k, r in enumerate(g)), "member indices / connections"
    assert gl.io(b0, g[1], 9) == [1] and gl.io(b0, g[2], 7) == [0, 1], "the self tap -> buffer 1 -> the core's key"
    return h, g


def stereo_write_template(b0):
    """A stock stereo bus write of DSP1 (bus 2: member 23), 1 DM word; GK30 took DSP1's 201 (the same record)."""
    r = list(gl.table(b0, kl.DSP1)[23])
    assert r[6] == kl.ST_WRITE and r[4] == 0 and r[13:16] == [1, 0, 0] and r[11] == 1 and gl.init_list(b0, r) == [1, 2]
    return r


def biquad_template(b0):
    """The EQ "Low and High Cut" block's member 2: a stock biquad, buffer 1 -> 1, no init list."""
    tmpl = list(gl.table(b0, EQ)[2])
    assert tmpl[6] == BIQUAD and tmpl[13:16] == [9, 4, 0] and tmpl[11] == 0 and tmpl[4] == 0
    assert tmpl[7] == 1 and tmpl[9] == 1
    return tmpl


def add_composite(b0, lay=LAY):
    """Blob 0 with a new composite: Hard Gate Mono's members, InputTap inserted as member 2 (and with the key
    filters, two biquads as members 3, 4). Hard Gate Mono's table and lists are copied as one relocated block (as
    patch_amp.clone_composite_in_blob0), the table longer, InputTap's init list [1, 0] after the lists. No existing
    composite changes."""
    assert not gl.users_of(b0, (it.TAP_ID, it.TAIL_ID)), "InputTap's ids are already used in Blob 0"
    h, g = check_stock_gate(b0)
    nf = len(lay.filters)
    nl = int(lay.listen)
    n, ctab = b0[0xf], b0[0x10]
    tab0, tab_end, src_end = h[3], h[3] + 20 * len(g), h[5] + 4 * h[4]
    for r in g:
        for col in (2, 8, 10, 12):
            assert tab_end <= r[col] <= src_end, "a list outside the composite's block"
    lists = list(b0[tab_end: src_end])
    nb = list(b0)
    new_ctab = len(nb)
    nb += b0[ctab: ctab + 7 * n] + [0] * 7
    dst = len(nb)
    lists_at = dst + 20 * (len(g) + 1 + nf + nl)
    rel = lambda ref: ref - tab_end + lists_at
    tap_init = lists_at + len(lists)
    extra = [1, 0]                                     # InputTap's init list
    lw = []
    if nl:                                             # ListenWrite (GK30's member): key buffer 1 -> bus 11, one DM
        tmpl = stereo_write_template(b0)               # word, enabled by root port 0 ({2 * port, 0}, as GK3's Peek)
        lw_init, port = tap_init + 2, tap_init + 4
        en = port + 2
        extra += [1, kl.LBUS, 2 * kl.PORT, 0, 2, port, 0]
        r = list(tmpl)
        r[6] = kl.LW_ID
        r[1], r[2] = 3, en
        r[7], r[8] = 1, rel(g[1][10])                  # in [1]: the key (the self tap's out list)
        r[9], r[10] = 0, rel(g[1][10])
        r[12] = lw_init
        lw = [r]
    end = tap_init + len(extra)
    out_ref = rel(g[1][10])                            # the self tap's output list [1]
    tap = [TAP_MEMBER, 0, end, 0, 0, TAP_MEMBER, it.TAP_ID, 0, out_ref, 1, out_ref, 1, tap_init,
           it.DM_WORDS, 0, 0, 0, 0, 0, 0]              # (the link receive's shape: no inputs, one output, pid 1)
    filt = []
    if nf:                                             # GK11's biquads: buffer 1 -> 1, no enable, an empty init
        tmpl = biquad_template(b0)                     # list (the model blob sets the pids)
        for _ in lay.filters:
            r = list(tmpl)
            r[1], r[2] = 0, rel(g[1][2])
            r[8], r[10] = out_ref, out_ref
            r[12] = rel(g[1][12])
            filt.append(r)
    members = []
    for r in g[:TAP_MEMBER] + [tap] + filt + g[TAP_MEMBER:-1] + lw + g[-1:]:
        r = list(r)
        if r[6] not in (it.TAP_ID, BIQUAD, kl.LW_ID):
            for col in (2, 8, 10, 12):
                r[col] = rel(r[col])
        k = len(members)
        r[0] = r[5] = k
        members.append(r)
    nb += [x for r in members for x in r] + lists + extra
    assert len(nb) == end
    comp = 0x600000 + n
    nb[new_ctab + 7 * n: new_ctab + 7 * n + 7] = [h[0] + nl, h[1], len(members), dst, h[4], end, h[6]]
    nb[0xf], nb[0x10] = n + 1, new_ctab
    return nb, comp


def verify_composite(b0, nb, comp, cap, lay=LAY):
    err = pa.sharc_blob0_check(nb, max_words=cap)
    assert err is None, f"the SHARC would refuse this Blob 0: {err}"
    assert nb[:len(b0)][:0xf] == b0[:0xf] and nb[0x11:len(b0)] == b0[0x11:], "Blob 0 changed before its end"
    n = b0[0xf]
    assert [gl.header(nb, 0x600000 + c)[1] for c in range(n)] == [gl.header(b0, 0x600000 + c)[1] for c in range(n)], \
        "an existing composite header changed"
    old, new = gl.table(b0, GATE), gl.table(nb, comp)
    nf, nl = len(lay.filters), int(lay.listen)
    assert [r[6] for r in new] == lay.types
    assert all(r[0] == r[5] == k for k, r in enumerate(new))
    hn, ho = gl.header(nb, comp)[1], gl.header(b0, GATE)[1]
    assert hn[0] == ho[0] + nl and hn[1] == ho[1] and hn[2] == len(new), f"header {hn}"
    for k, j in ((0, 0), (1, 1), (2, 3 + nf), (3, 4 + nf), (4, 5 + nf + nl)):
        a, b = old[k], new[j]
        assert [a[c] for c in range(20) if c not in (0, 2, 5, 8, 10, 12)] == \
            [b[c] for c in range(20) if c not in (0, 2, 5, 8, 10, 12)], f"member {k} changed"
        assert gl.io(b0, a, 7) == gl.io(nb, b, 7) and gl.io(b0, a, 9) == gl.io(nb, b, 9), f"member {k}'s buffers"
        assert gl.init_list(b0, a) == gl.init_list(nb, b), f"member {k}'s init list"
    t = new[TAP_MEMBER]
    assert t[4] == 0 and t[1] == 0 and gl.io(nb, t, 7) == [] and gl.io(nb, t, 9) == [1]
    assert gl.init_list(nb, t) == [1, 0] and t[13:] == [it.DM_WORDS, 0, 0, 0, 0, 0, 0]
    extra = [it.DM_WORDS, 0, 0]
    if nl:                                             # ListenWrite: key in, nothing out, bus 11, root port 0
        r, tw = new[lay.lw_member], stereo_write_template(b0)
        assert r[6] == kl.LW_ID and gl.io(nb, r, 7) == [1] and gl.io(nb, r, 9) == [] and gl.init_list(nb, r) == [1, kl.LBUS]
        assert r[1] == 3 and nb[r[2]] == 2 and nb[r[2] + 2] == 0 and nb[nb[r[2] + 1]: nb[r[2] + 1] + 2] == [2 * kl.PORT, 0]
        assert r[3:5] == tw[3:5] and r[11] == tw[11] and r[13:] == tw[13:] == [1, 0, 0, 0, 0, 0, 0]
        assert lay.lw_member == len(new) - 2 and new[-1][4] == 8, "ListenWrite is not right before the output"
        extra = [extra[0] + 1, 0, 0]
    if nf:
        tmpl = biquad_template(b0)
        for j in range(nf):
            r = new[TAP_MEMBER + 1 + j]
            assert r[1] == 0 and r[4] == 0 and r[6:8] == tmpl[6:8] and r[9] == tmpl[9] and r[11] == 0
            assert r[13:] == tmpl[13:] and gl.init_list(nb, r) == []
            assert gl.io(nb, r, 7) == gl.io(nb, r, 9) == [1], "a key filter is not buffer 1 -> 1"
        extra = [extra[i] + nf * tmpl[13 + i] for i in range(3)]
    assert gl.io(nb, new[3 + nf], 7) == [0, 1], "the core does not take [audio, key]"
    assert sums(nb, comp) == [a + b for a, b in zip(sums(b0, GATE), extra)]
    assert gl.users_of(nb, (it.TAP_ID, it.TAIL_ID)) == [(comp, TAP_MEMBER)]


# ---------------------------------------------------------------- Entry 5, the model blob
def key_blob(words, comp, lay=LAY):
    """Hard Gate Mono's model blob on the new composite, with InputTap's entries and the Key input (and with the
    key filters: their tree / sub-list entries, init records and two float inputs writing their pid 2)."""
    SLOT_MOVE = lay.slot_move
    x = mb.Blob.load(words)
    assert x.tree[0][:2] == [0, GATE] and x.tree[0][3] == len(x.tree) - 1
    assert sorted(t[0] for t in x.tree[1:]) == [3, 4] and all(t[1] == 0xffffffff and t[3] == 0 for t in x.tree[1:])
    x.tree[0][1] = comp
    for t in x.tree[1:]:
        t[0] = SLOT_MOVE[t[0]]
    x.tree.append([TAP_PATH, 0xffffffff, 0, 0])
    for fl in lay.filters:
        x.tree.append([fl[0], 0xffffffff, 0, 0])
    x.tree[0][3] = len(x.tree) - 1

    def remap(ref):
        v = x.value(ref)
        assert len(v) == 1
        return x.array([SLOT_MOVE.get(v[0], v[0])])
    pm = x.pm
    nodes, edges = gl.map_tables(pm)
    writers = [k for k, nd in enumerate(nodes) if nd[3] == WRITE_OP]
    readers = [k for k, nd in enumerate(nodes) if nd[3] == READ_OP]     # op 2: {1, path, ...}, the core's meter
    assert len(readers) == 1 and x.value(pm[nodes[readers[0]][0] + 1]) == [3], "the op 2 node does not read the core"
    assert sorted(x.map_refs) == sorted([nodes[k][0] for k in writers] + [nodes[readers[0]][0] + 1]), \
        "a map ref that is neither a writer's path nor the op 2 node's"
    for k in x.map_refs:
        pm[k] = remap(pm[k])
    for r in x.pins:
        r[0] = remap(r[0])
    for s in x.sub:
        s[0] = remap(s[0])
    ords = sorted(x.value(s[1])[0] for s in x.sub)
    assert ords == list(range(1, len(x.sub) + 1)), f"sub list ordinals {ords}"
    x.sub.append([x.array([TAP_PATH]), x.array([len(x.sub) + 1])])
    for fl in lay.filters:
        x.sub.append([x.array([fl[0]]), x.array([len(x.sub) + 1])])
    # the map: an int input on the Key slot -> a writer of InputTap's pid 1 (a member parameter, kind 1)
    assert gl.pmap_sizes(pm) == pm[12:18], "the map's sizes do not follow its tables"
    nA, nC, nD, nE = pm[18], pm[20], pm[21], pm[22]
    ct = [pm[pm[4] + 4 * k: pm[4] + 4 * k + 4] for k in range(nC)]
    dt = [pm[pm[6] + 4 * k: pm[6] + 4 * k + 4] for k in range(nD)]
    et = [pm[pm[8] + 4 * k: pm[8] + 4 * k + 4] for k in range(nE)]
    assert sorted(r[2] for r in dt) == list(range(1, N_SRC_PAR + 1)), "slot map is not slots 1..5"
    assert pm[23] == len(x.sub) - 1 - len(lay.filters) == 2, "map word 23 is not the gate's sub-list count"
    wtp = next(nodes[k] for k in writers if pm[nodes[k][0] + 2] == 1)
    data = len(pm)
    pm += [x.array([TAP_PATH]), 1, 1]                 # writer data: {path [3], pid 1, a member parameter}
    x.map_refs.append(data)
    x.reloc_order.append(("m", data))
    i, wi = len(nodes), len(nodes) + 1
    nodes.append([nodes[0][0], 0, i, INT_INPUT_OP, 1, 2, 0, 0, 1, 0])   # (nam-lite build 3's Key input)
    dt.append([i, len(et), KEY_SLOT, 0])
    et.append([i, len(et), len(et), 0])
    nodes.append([data, 0, wi] + list(wtp[3:]))
    ct.append([i, wi, 0, 0])
    if lay.filters:                                    # GK11's knob map: a float input per filter -> its pid 2
        fin = next(nd for nd in nodes if nd[3] == FLOAT_INPUT_OP)
        for path, typ, hz, knob, *_ in lay.filters:
            data = len(pm)
            pm += [x.array([path]), 2, 1]              # writer data: {path, pid 2, a member parameter} (the EQ's)
            x.map_refs.append(data)
            x.reloc_order.append(("m", data))
            i, wi = len(nodes), len(nodes) + 1
            nodes.append([fin[0], 0, i] + list(fin[3:]))
            dt.append([i, len(et), knob, 0])
            et.append([i, len(et), len(et), 0])
            nodes.append([data, 0, wi] + list(wtp[3:]))
            ct.append([i, wi, 0, 0])
    if lay.listen:                                     # GK30's Listen map: an int input on slot 9 -> root port 0
        root_ref = x.array([0])
        data = len(pm)
        pm += [root_ref, kl.PORT, 0]                   # writer data: {root, port 0, 0} (as GK3's Key writer)
        x.map_refs.append(data)
        x.reloc_order.append(("m", data))
        i, wi = len(nodes), len(nodes) + 1
        nodes.append([nodes[0][0], 0, i, INT_INPUT_OP, 1, 2, 0, 0, 1, 0])
        dt.append([i, len(et), kl.SLOT, 0])
        et.append([i, len(et), len(et), 0])
        nodes.append([data, 0, wi, WRITE_OP, 0, 3, 3, 3, 0, 0])
        ct.append([i, wi, 0, 0])
    pm[0] = len(pm)
    pm += [w for nd in nodes for w in nd]
    pm[4] = len(pm)
    pm += [w for r in ct for w in r]
    pm[6] = len(pm)
    pm += [w for r in dt for w in r]
    pm[8] = len(pm)
    pm += [w for r in et for w in r]
    pm[18], pm[20], pm[21], pm[22] = len(nodes), len(ct), len(dt), len(et)
    gl.member_table(pm, len(x.sub))
    pm[12:18] = gl.pmap_sizes(pm)
    root = x.array([0])
    pins = [[root, KEY_SLOT, x.value_array([0]), 1], [x.array([TAP_PATH]), 1, x.value_array([0]), 1]]
    for path, typ, hz, knob, *_ in lay.filters:        # (Key = Self, InputTap pid 1 = 0) the filters' pids, Off
        p = x.array([path])
        pins += [[p, 1, x.value_array([typ]), 1], [p, 2, x.value_array([F(hz)]), 1],
                 [p, 3, x.value_array([0]), 1], [p, 4, x.value_array([F(Q)]), 1]]
    for path, typ, hz, knob, *_ in lay.filters:        # the knobs' root defaults
        pins.append([root, knob, x.value_array([F(hz)]), 1])
    if lay.listen:                                     # Key Listen = Off, root port 0 = 0 (GK30's defaults)
        pins += [[root, kl.SLOT, x.value_array([0]), 1], [root, kl.PORT, x.value_array([0]), 2]]
    for r in pins:
        x.reloc_order.append(("p", len(x.pins)))
        x.pins.append(r)
    return x.dump()


def writers_of(x):
    """[(path, pid, kind, [source node ops], [source slots])] of every writer node."""
    nodes, edges = gl.map_tables(x.pm)
    dts = [x.pm[x.pm[6] + 4 * k: x.pm[6] + 4 * k + 4] for k in range(x.pm[21])]
    out = []
    for k, nd in enumerate(nodes):
        if nd[3] == WRITE_OP:
            src = [f for f, t, _, _ in edges if t == k]
            out.append((x.value(x.pm[nd[0]]), x.pm[nd[0] + 1], x.pm[nd[0] + 2], [nodes[s][3] for s in src],
                        [r[2] for r in dts if r[0] in src]))
    return out


def verify_key_blob(old_words, new_words, nb0, comp, lay=LAY):
    SLOT_MOVE, nf = lay.slot_move, len(lay.filters)
    old, new = mb.Blob.load(old_words), mb.Blob.load(new_words)
    assert new.dump() == new_words, "the new blob does not round-trip"
    assert not mb.stock_rules(new), f"the blob breaks the stock array rules: {mb.stock_rules(new)}"
    types = [r[6] for r in gl.table(nb0, comp)]
    assert types == lay.types
    assert new.tree[0][1] == comp and sorted(t[0] for t in new.tree[1:]) == \
        sorted([TAP_PATH, lay.core_path, lay.level_path] + [fl[0] for fl in lay.filters])
    wo, wn = writers_of(old), writers_of(new)
    nl = int(lay.listen)
    assert len(wn) == len(wo) + 1 + nf + nl
    for (po, pid, kd, so, sl), (pn, qid, kn, sn, sm) in zip(wo, wn):
        assert (pid, kd, so, sl) == (qid, kn, sn, sm) and pn == [SLOT_MOVE.get(po[0], po[0])]
        if po != [0]:
            assert types[pn[0] - 1] == GATE_TYPES[po[0] - 1], f"writer {po} -> {pn} now hits another type"
    assert wn[len(wo)] == ([TAP_PATH], 1, 1, [INT_INPUT_OP], [KEY_SLOT]) and types[TAP_PATH - 1] == it.TAP_ID
    for w, (path, typ, hz, knob, *_) in zip(wn[len(wo) + 1:], lay.filters):
        assert w == ([path], 2, 1, [FLOAT_INPUT_OP], [knob]) and types[path - 1] == BIQUAD, w
    if nl:
        assert wn[-1] == ([0], kl.PORT, 0, [INT_INPUT_OP], [kl.SLOT]), wn[-1]
    v = new.value
    pins_o = [(old.value(r[0]), r[1], old.value(r[2]), r[3]) for r in old.pins]
    pins_n = [(v(r[0]), r[1], v(r[2]), r[3]) for r in new.pins]
    assert pins_n[:len(pins_o)] == [([SLOT_MOVE.get(p[0], p[0])], pid, val, k) for p, pid, val, k in pins_o]
    want = [([0], KEY_SLOT, [0], 1), ([TAP_PATH], 1, [0], 1)]
    for path, typ, hz, knob, *_ in lay.filters:
        want += [([path], 1, [typ], 1), ([path], 2, [F(hz)], 1), ([path], 3, [0], 1), ([path], 4, [F(Q)], 1)]
    want += [([0], knob, [F(hz)], 1) for path, typ, hz, knob, *_ in lay.filters]
    if nl:
        want += [([0], kl.SLOT, [0], 1), ([0], kl.PORT, [0], 2)]
    assert pins_n[len(pins_o):] == want
    assert [(v(a), v(b)) for a, b in new.sub] == [([lay.level_path], [1]), ([lay.core_path], [2]), ([TAP_PATH], [3])] + \
        [([fl[0]], [4 + j]) for j, fl in enumerate(lay.filters)]
    rd = [(v(new.pm[nd[0] + 1])) for nd in gl.map_tables(new.pm)[0] if nd[3] == READ_OP]
    assert rd == [[lay.core_path]], "the op 2 node (gain-reduction meter) does not read the core"
    pm = new.pm
    D = [pm[pm[6] + 4 * k: pm[6] + 4 * k + 4] for k in range(pm[21])]
    assert sorted(r[2] for r in D) == list(range(1, lay.n_par + 1)), "slot map"
    ns = len(new.sub)
    assert pm[23] == ns == 3 + nf and pm[10] == pm[8] + 4 * pm[22] and len(pm) == pm[10] + 8 * ns \
        and not any(pm[pm[10]:]), "the member table is not an empty table of 8 x word 23 after the E table"


def append_blob(w, words):
    """Entry 5 words with one more blob at the end. The directory already sits at the tail (stage_model's
    add_model_entry4 moved it there with Blob 0 and the NAM blobs after it): the tail is rebuilt as that does."""
    nblobs, dir_off = w[2], w[3]
    pairs = gl.directory(w)
    assert dir_off > 6 and pairs[0][1] == dir_off + 2 * nblobs, "the directory is not at the tail (run stage_model first)"
    assert all(off + ln <= dir_off for ln, off in pairs[1:N_STOCK_BLOBS]), "a stock blob after the directory"
    tail = [list(w[off: off + ln]) for ln, off in pairs[N_STOCK_BLOBS:]] + [list(words)]
    out = list(w[:dir_off])
    cur = dir_off + 2 * (nblobs + 1)
    new_pairs = [(pairs[0][0], cur)]
    cur += pairs[0][0]
    new_pairs += pairs[1:N_STOCK_BLOBS]
    for b in tail:
        new_pairs.append((len(b), cur))
        cur += len(b)
    for ln, off in new_pairs:
        out += [ln, off]
    out += list(w[pairs[0][1]: pairs[0][1] + pairs[0][0]])
    for b in tail:
        out += b
    out[2], out[3], out[4], out[5] = nblobs + 1, dir_off, new_pairs[0][1], len(out)
    assert len(out) == cur
    return out, nblobs


def apply_e5(data, e5, src_blob, lay=LAY):
    from stage_model import BLOB0_CAP
    w = gl.e2_words(e5)
    b0 = gl.blob(w, 0)
    hits = other_graph_users(data, (it.TAP_ID, it.TAIL_ID))
    assert not hits, f"InputTap's ids are used by the I/O pair graphs: {hits[:4]}"
    if lay.listen:
        hits = other_graph_users(data, (kl.LW_ID, kl.LR_ID))
        assert not hits, f"ListenWrite / ListenRead's ids are used by the I/O pair graphs: {hits[:4]}"
        assert not gl.users_of(b0, (kl.LW_ID, kl.LR_ID)), "ListenWrite / ListenRead's ids are already used in Blob 0"
    nb0, comp = add_composite(b0, lay)
    verify_composite(b0, nb0, comp, BLOB0_CAP, lay)
    old = gl.blob(w, src_blob)
    assert old[old[2] + 1] == GATE, f"blob {src_blob} is not Hard Gate Mono's"
    kb = key_blob(old, comp, lay)
    verify_key_blob(old, kb, nb0, comp, lay)
    out = gl.replace_blob(w, 0, nb0)
    out, k = append_blob(out, kb)
    for j, (ln, off) in enumerate(gl.directory(w)):
        if j:
            assert gl.blob(out, j) == w[off: off + ln], f"blob {j} changed"
    assert gl.blob(out, 0) == nb0 and gl.blob(out, k) == kb and len(gl.directory(out)) == len(gl.directory(w)) + 1
    return struct.pack('<%dI' % len(out), *out), comp, k, (len(b0), len(nb0))


# ---------------------------------------------------------------- Entry 4 (the model database)
def apply_e4(e4, blob_index, lay=LAY):
    from stage_model import _floor_copy
    add_model_entry3 = _floor_copy(pa.add_model_entry3)
    db = pa.parse_entry3_full(e4)
    S = db['strings']
    m = pa.find_model(db, SRC_MODEL)
    assert m['name'] == SRC_MODEL and not any(x['name'] == NAME for x in db['models'])
    d = m['words']
    assert (d[6], d[7]) == (N_SRC_PAR, N_SRC_PAR) and [p['slot'] for p in m['params']] == list(range(1, N_SRC_PAR + 1))
    states = [struct.unpack_from('<5I', e4, d[10] + 20 * k) for k in range(N_SRC_PAR)]
    assert len({s[1] for s in states}) == 1 and [s[4] for s in states] == list(range(N_SRC_PAR))
    assert "KeyState" in S and "displayType" in S and "list" in S
    params = []
    for p in m['params']:
        raw = list(struct.unpack_from('<5I3I', e4, p['off']))
        meta = [(S[a], t, S[v] if t == 7 else v) for a, t, v in
                (struct.unpack_from('<3I', e4, raw[1] + 12 * k) for k in range(raw[0]))]
        st = next(S[s[2]] for s in states if S[s[2]] == p['name'] + 'State')
        params.append({'name': p['name'], 'type': p['type'], 'raw': raw, 'meta': meta, 'state': st})
    key_meta = [("displayType", 7, "list")] + [(str(k), 7, s) for k, s in enumerate(it.KEYS)]
    params.append({'name': KEY_NAME, 'type': 2, 'raw': [0, 0, 0, 2, KEY_SLOT, 0, it.N_IDX - 1, 0],
                   'meta': key_meta, 'state': 'KeyState'})
    if lay.filters:
        dn = {p['name']: p for p in pa.find_model(db, EQ_DONOR)['params']}
    for path, typ, hz, knob, name, src, disp, short in lay.filters:
        d = dn[src]
        raw = list(struct.unpack_from('<5I3I', e4, d['off']))
        meta = [(S[a], t, S[v] if t == 7 else v) for a, t, v in
                (struct.unpack_from('<3I', e4, raw[1] + 12 * k) for k in range(raw[0]))]
        meta = [(a, t, disp if a == 'displayName' else v) for a, t, v in meta if a != 'displayNameShort']
        meta.append(('displayNameShort', 7, short))
        raw[4] = knob
        params.append({'name': name, 'type': d['type'], 'raw': raw, 'meta': meta, 'state': name + 'State'})
    if lay.listen:
        params.append(kl.param())
    new, model_id, groups = add_model_entry3(e4, m, NAME, DISPLAY, blob_index, params)
    # states as the gate's (its own word 1, one per map input in E-table order), the Key's after them
    db2 = pa.parse_entry3_full(new)
    S2 = db2['strings']
    nm = pa.find_model(db2, NAME)
    e = bytearray(new)
    st_new = b"".join(struct.pack('<5I', *s) for s in states) + \
        struct.pack('<5I', 0, states[0][1], S2.index("KeyState"), 2, N_SRC_PAR)
    for j, fl in enumerate(lay.filters):              # (map inputs in E-table order: the gate's, Key, the filters)
        st_new += struct.pack('<5I', 0, states[0][1], S2.index(fl[4] + "State"), 3, N_SRC_PAR + 1 + j)
    if lay.listen:                                    # then Key Listen (an int list, as Key)
        st_new += struct.pack('<5I', 0, states[0][1], S2.index(kl.NAME + "State"), 2, lay.n_par - 1)
    assert nm['words'][6] == lay.n_par
    e[nm['words'][10]: nm['words'][10] + len(st_new)] = st_new
    h = list(struct.unpack_from('<10I', e, 0))
    assert h[2] == len(e)
    return bytes(e), model_id, groups, nm['words'][2]


def verify_e4(old, new, blob_index, lay=LAY):
    a, b = pa.parse_entry3_full(old), pa.parse_entry3_full(new)
    assert [(x['name'], x['model_id'], x['blob_index']) for x in a['models']] == \
        [(x['name'], x['model_id'], x['blob_index']) for x in b['models'][:len(a['models'])]], "a model changed"
    noff = lambda ps: repr([{x: q[x] for x in q if x != 'off'} for q in ps])      # (NaN-safe; added models' records move)
    for ma, mbb in zip(a['models'], b['models']):
        assert noff(ma['params']) == noff(mbb['params']), ma['name']
    assert b['strings'][:len(a['strings'])] == a['strings']
    g, k = pa.find_model(b, SRC_MODEL), pa.find_model(b, NAME)
    assert k['name'] == NAME and k['blob_index'] == blob_index and len(b['models']) == len(a['models']) + 1
    assert [p['name'] for p in k['params']] == [p['name'] for p in g['params']] + [KEY_NAME] + \
        [fl[4] for fl in lay.filters] + [kl.NAME] * int(lay.listen)
    if lay.listen:
        q = k['params'][-1]
        assert q['slot'] == kl.SLOT and q['type'] == 2 and q['meta'] == {
            'displayName': kl.DISPLAY, 'displayNameShort': kl.SHORT, 'displayType': 'list', '0': 'Off', '1': 'On'}
        assert struct.unpack('<3I', struct.pack('<3f', q['min'], q['max'], q['default'])) == (0, 1, 0)
    for p, q in zip(g['params'], k['params']):
        assert {x: p[x] for x in p if x != 'off'} == {x: q[x] for x in q if x != 'off'}, p['name']
    dn = {p['name']: p for p in pa.find_model(b, EQ_DONOR)['params']}
    for q, (path, typ, hz, knob, name, src, disp, short) in zip(k['params'][N_SRC_PAR + 1:], lay.filters):
        d = dn[src]
        assert q['slot'] == knob and (q['type'], q['min'], q['max'], q['default']) == \
            (d['type'], d['min'], d['max'], d['default']), name
        assert q['meta'] == {**{a: (disp if a == 'displayName' else v) for a, v in d['meta'].items()},
                             'displayNameShort': short}, q['meta']
        assert struct.unpack('<f', struct.pack('<f', hz))[0] == d['default']
    kp = k['params'][N_SRC_PAR]
    assert kp['slot'] == KEY_SLOT and kp['type'] == 2 and kp['meta'] == \
        {'displayType': 'list', **{str(j): s for j, s in enumerate(it.KEYS)}}
    assert struct.unpack('<3I', struct.pack('<3f', kp['min'], kp['max'], kp['default'])) == (0, it.N_IDX - 1, 0)
    S = b['strings']
    gw, kw = g['words'], k['words']
    meta = lambda e, dd: [(S[x], t, S[v] if t == 7 else v) for x, t, v in
                          (struct.unpack_from('<3I', e, dd[1] + 12 * j) for j in range(dd[0]))]
    assert meta(new, kw) == [(x, t, DISPLAY if x == 'displayName' else v) for x, t, v in meta(new, gw)]
    st = lambda dd: [struct.unpack_from('<5I', new, dd[10] + 20 * j) for j in range(dd[6])]
    assert st(kw)[:N_SRC_PAR] == st(gw) and st(kw)[N_SRC_PAR] == (0, st(gw)[0][1], S.index("KeyState"), 2, N_SRC_PAR)
    assert st(kw)[N_SRC_PAR + 1:] == [(0, st(gw)[0][1], S.index(fl[4] + "State"), 3, N_SRC_PAR + 1 + j)
                                      for j, fl in enumerate(lay.filters)] + \
        ([(0, st(gw)[0][1], S.index(kl.NAME + "State"), 2, lay.n_par - 1)] if lay.listen else [])
    return k


# ---------------------------------------------------------------- Entry 0 (from stage_main.tables)
def e0_rows(im, smain, db, free, taken, lay=LAY):
    """Hard Gate Key's Table 1 and Table 2 rows and its new folder: (t1 row, t2 row, (list index, count, items),
    (category, folder index, name bytes), log). Called by stage_main.tables() when NAM_SIDECHAIN=1."""
    g_ni = pa.find_model(db, SRC_MODEL)['words'][2]
    k = pa.find_model(db, NAME)
    assert k['name'] == NAME, "run stage_sidechain first"
    ni, n_par = k['words'][2], len(k['params'])
    assert n_par == lay.n_par, f"Hard Gate Key has {n_par} parameters, the layout {lay.n_par} (NAM_KEY_FILTERS?)"
    COST = lay.cost
    assert MODEL_PID in free and MODEL_PID not in taken, f"preset id {MODEL_PID} is not free (free: {free})"
    tab1 = im.u32(smain.TAB1_BASE_PTRS[0])
    rows = [struct.unpack('<IHHI', im.rd(tab1 + 12 * i, 12)) for i in range(823)]
    (g1,) = [r for r in rows if r[0] == g_ni]
    assert g1[3] == SRC_COST, f"Hard Gate Mono's DSP cost is {g1[3]}"
    t1 = struct.pack('<IHHI', ni, MODEL_PID, 0, COST)
    tab2 = im.u32(smain.TAB2_BASE_PTR)
    (row,) = [bytearray(im.rd(tab2 + 44 * i, 44)) for i in range(823) if im.u32(tab2 + 44 * i) == g_ni]
    assert struct.unpack_from('<3I', row, 24) == (N_SRC_PAR,) * 3
    struct.pack_into('<I', row, 0, ni)
    row[4:20] = SHORT.encode('latin1')[:16].ljust(16, b'\0')
    struct.pack_into('<3I', row, 24, n_par, n_par, n_par)
    cat, fname = FOLDER
    lp, lc = im.u32(smain.BLIST_PTR_TAB + 4 * (4 * cat)), im.u32(smain.BLIST_CNT_TAB + 4 * (4 * cat))
    items = [bytearray(im.rd(lp + 48 * j, 48)) for j in range(lc)]
    (item,) = [x for x in items if struct.unpack_from('<I', x, 4)[0] == g_ni]
    bt, _, ci, u12 = struct.unpack_from('<IIiH', item, 0)
    assert ci == -1 and u12 == g1[1] and struct.unpack_from('<2I', item, 40) == (1, 0)
    struct.pack_into('<IIiH', item, 0, bt, ni, ci, MODEL_PID)
    item[14:40] = DISPLAY.encode('latin1')[:25].ljust(26, b'\0')
    nsub = im.u32(smain.SUBCAT_CNT + 4 * cat)
    assert nsub == 3 and not im.u32(smain.BLIST_PTR_TAB + 4 * (4 * cat + nsub)), "Dynamics' 4th folder is taken"
    assert not any(im.rd(smain.SUBCAT_NAMES + 104 * cat + 26 * nsub, 26))
    fb = fname.encode('latin1')[:25].ljust(26, b'\0')
    log = [f"sidechain: Table 1 row: {DISPLAY} preset id {MODEL_PID}, DSP cost {COST} (Hard Gate {SRC_COST}); "
           f"Table 2 row ({n_par} parameters); new folder '{fname}' = subcategory {nsub} of category {cat}, 1 item"]
    return t1, bytes(row), (4 * cat + nsub, 1, bytes(item)), (cat, nsub, fb), log


def check_e0(im, smain, ni, lay=LAY):
    """The finished Entry 0: the rows, the folder and its one item."""
    cat, fname = FOLDER
    tab1 = im.u32(smain.TAB1_BASE_PTRS[0])
    n1 = smain.pa._decode_thumb_movw(im.rd(smain.TAB1_CNT_INSN, 4))[1]
    rows = [struct.unpack('<IHHI', im.rd(tab1 + 12 * i, 12)) for i in range(n1)]
    assert [r for r in rows if r[0] == ni] == [(ni, MODEL_PID, 0, lay.cost)] and [r[1] for r in rows].count(MODEL_PID) == 1
    tab2 = im.u32(smain.TAB2_BASE_PTR)
    n2 = smain.pa._decode_thumb_movw(im.rd(smain.TAB2_CNT_INSN, 4))[1]
    assert [im.u32(tab2 + 44 * i) for i in range(n2)].count(ni) == 1
    assert im.u32(smain.SUBCAT_CNT + 4 * cat) == 4
    assert im.rd(smain.SUBCAT_NAMES + 104 * cat + 26 * 3, 26).split(b'\0')[0] == fname.encode()
    lp, lc = im.u32(smain.BLIST_PTR_TAB + 4 * (4 * cat + 3)), im.u32(smain.BLIST_CNT_TAB + 4 * (4 * cat + 3))
    assert lc == 1 and struct.unpack_from('<IIiH', im.rd(lp, 48), 0)[1:] == (ni, -1, MODEL_PID)


# ---------------------------------------------------------------- the stage
def apply(data, lay=LAY):
    e2 = e2_payload(data)
    new2, (na, nb, nl), n_old, n_new = apply_e2(e2, lay)
    n_max, n_self, _, lsim = check_e2(new2, lay)
    e4 = pa.get_entry_swapped(data, E_DB)
    e5 = pa.get_entry_swapped(data, E_GL)
    db = pa.parse_entry3_full(e4)
    src_blob = pa.find_model(db, SRC_MODEL)['blob_index']
    new5, comp, k, (l0, l1) = apply_e5(data, e5, src_blob, lay)
    new4, model_id, groups, ni = apply_e4(e4, k, lay)
    verify_e4(e4, new4, k, lay)
    log = [f"sidechain: InputTap {it.TAP_ID:#x} at {it.A_LO:#x} ({na} instructions) + {it.B_LO:#x} ({nb}); registry row "
           f"{it.TAP_REC:#x} -> {[hex(x) for x in it.NEW_REC]}; Entry 2 {n_old:#x} -> {n_new:#x} bytes ({E2_MAX - n_new} spare)",
           f"sidechain: simulator PASS ({it.N_IDX} keys + out-of-range, both DSPs, 4 cycles; at most {n_max} "
           f"instructions a call, Self {n_self})",
           f"sidechain: composite {comp:#x} = Hard Gate Mono with InputTap as member {TAP_MEMBER}; Blob 0 {l0:#x} -> {l1:#x} words",
           f"sidechain: model blob {k} (Hard Gate Mono's blob {src_blob}, renumbered; Key slot {KEY_SLOT} -> InputTap pid 1)",
           f"sidechain: model DB '{DISPLAY}' ({NAME}) = model {model_id} on blob {k}, name index {ni}, groups {groups}"]
    if lay.filters:
        log.append(f"sidechain: key filters (NAM_KEY_FILTERS): members 3 high-pass, 4 low-pass ({BIQUAD:#x}, buffer 1 -> 1), "
                   f"core / Level / output -> 5 / 6 / {lay.slot_move[5]}; knobs {', '.join(fl[6] for fl in lay.filters)} on slots "
                   f"{', '.join(str(fl[3]) for fl in lay.filters)} -> pid 2; DSP cost {lay.cost}")
    if lay.out:
        log.append(f"sidechain: key listen output (NAM_KEY_LISTEN_OUT): ListenWrite {kl.LW_ID:#x} / ListenOut "
                   f"{klo.LO_ID:#x} + its control ({nl} instructions at {kl.DEAD_LO:#x}, 0x104's code from "
                   f"{kl.KEEP_104:#x} stock); rows {kl.LW_REC:#x}, {klo.LO_REC:#x} (1 DM word); Key Listen Output in "
                   f"{klo.LOUT_A:#x} (mono bus 11); simulator PASS (every output read x Listen Output value x flags, the "
                   f"phones' hand-over of DSP0's feed from the frame, two blocks, control; M / L registers dirty; at "
                   f"most {lsim[1]} instructions a call)")
    elif lay.listen:
        log.append(f"sidechain: key listen (NAM_KEY_LISTEN): ListenWrite {kl.LW_ID:#x} / ListenRead {kl.LR_ID:#x} "
                   f"({nl} instructions at {kl.DEAD_LO:#x}, 0x104's code from {kl.KEEP_104:#x} stock); rows "
                   f"{kl.LW_REC:#x}, {kl.LR_REC:#x}; simulator PASS (blocks on either DSP, DSP0's feed from the frame, "
                   f"flags at the 0.5 edge, dirty L / M registers; at most {lsim[1]} instructions a call)")
    if lay.listen:
        log.append(f"sidechain: key listen: ListenWrite = member {lay.lw_member} (output -> {lay.lw_member + 1}), root port "
                   f"{kl.PORT}; slot {kl.SLOT} '{kl.DISPLAY}' (Off / On) -> root port {kl.PORT}; DSP cost {lay.cost}; "
                   f"system graphs: stage_sidechain.py --graphs")
    return {E_DSP: new2, E_DB: new4, E_GL: new5}, log


def members_of_id(b0, ids):
    """[(composite, member)] of every member of a type in ids (an int or a tuple)."""
    ids = (ids,) if isinstance(ids, int) else ids
    return gl.users_of(b0, ids)


def apply_graphs_image(data, lay=LAY):
    """--graphs (NAM_KEY_LISTEN): DSP0 member 85 reads bus 11, DSP1's headphone read becomes ListenRead. Runs after
    Headphones Monitor's stage (which checks the stock headphone group); finds the read wherever it is.
    NAM_KEY_LISTEN_OUT also: DSP1's output reads of buses 2..5 -> ListenOut, and HD2_AppDSP1's blob 2 gets slot 55
    writing their pid 2 (key_listen_out.py). -> (Entry 5, {"hp": member, "sw": {bus: member}, "blob2": ...})."""
    w = gl.e2_words(pa.get_entry_swapped(data, E_GL))
    b0 = gl.blob(w, 0)
    hits = other_graph_users(data, (kl.LW_ID, kl.LR_ID))
    assert not hits, f"ListenWrite / ListenRead's ids are used by the I/O pair graphs: {hits[:4]}"
    nb, k = kl.apply_graphs(b0, gl.table, gl.header, gl.init_list)
    from stage_model import BLOB0_CAP
    err = pa.sharc_blob0_check(nb, max_words=BLOB0_CAP)
    assert err is None, f"the SHARC would refuse this Blob 0: {err}"
    k2 = kl.check_graphs(b0, nb, gl.table, gl.header, gl.init_list, members_of_id)
    assert k2 == k
    info = {"hp": k}
    if lay.out:
        nb2, sw = klo.apply_out_reads(nb)
        klo.check_out_reads(nb, nb2, sw, k)
        err = pa.sharc_blob0_check(nb2, max_words=BLOB0_CAP)
        assert err is None, f"the SHARC would refuse this Blob 0: {err}"
        nb, info["sw"] = nb2, sw
    check_listen_users(nb, lay)
    out = gl.replace_blob(w, 0, nb)
    changed = {0}
    if lay.out:
        db = pa.parse_entry3_full(pa.get_entry_swapped(data, E_DB))
        kb = pa.find_model(db, klo.APP)['blob_index']
        blob = gl.blob(out, kb)
        nblob, i_in, ws = klo.apply_blob2(blob, info["sw"])
        klo.verify_blob2(blob, nblob, i_in, ws)
        out = gl.replace_blob(out, kb, nblob)
        assert gl.blob(out, kb) == nblob
        info["blob2"] = (kb, len(blob), len(nblob), i_in, ws)
        changed.add(kb)
    for j, (ln, off) in enumerate(gl.directory(w)):
        if j not in changed:
            assert gl.blob(out, j) == w[off: off + ln], f"blob {j} changed"
    assert gl.blob(out, 0) == nb
    return struct.pack('<%dI' % len(out), *out), info


def check_listen_users(b0, lay=LAY):
    """ListenWrite only in Hard Gate Key's composite (the member the layout says), ListenRead only in DSP1 (the
    headphone read; with Listen Output also the four output reads), bus 11 read only by DSP0 85 / ListenRead and
    written only by ListenWrite; 0x104 used by no Blob 0 graph; with Listen Output, mono bus 11 used by none."""
    lw = members_of_id(b0, kl.LW_ID)
    assert len(lw) == 1 and gl.table(b0, lw[0][0])[lw[0][1]][6] == kl.LW_ID, lw
    assert lw[0][1] == lay.lw_member
    assert [c for c, _ in members_of_id(b0, kl.LR_ID)] == [kl.DSP1] * (1 + len(klo.OUT_BUSES) * int(lay.out))
    if lay.out:
        klo.check_mono_bus(b0)
    assert not members_of_id(b0, 0x104), "0x104 is used in Blob 0"
    users = []
    for c in range(0x600000, 0x600000 + b0[0xf]):
        try:
            tt = gl.table(b0, c)
        except Exception:
            continue
        for k, r in enumerate(tt):
            if r[4] == 0 and r[6] in (kl.ST_READ, kl.ST_WRITE) and gl.init_list(b0, r)[1:] == [kl.LBUS]:
                users.append((c, k, r[6]))
    assert users == [(kl.DSP0, kl.D0_RD, kl.ST_READ)], f"bus 11 users: {users}"


def check_image(path, lay=LAY):
    """The finished image (after DSP_OPT and everything else): InputTap as built and simulated again, the model,
    its composite and blob, the Entry 0 rows."""
    import stage_main as smain
    data, _ = pa.load_l6ia_from_any(path)
    n_max, n_self, _, lsim = check_e2(e2_payload(data), lay)
    db = pa.parse_entry3_full(pa.get_entry_swapped(data, E_DB))
    k = pa.find_model(db, NAME)
    assert k['name'] == NAME
    w = gl.e2_words(pa.get_entry_swapped(data, E_GL))
    kb = gl.blob(w, k['blob_index'])
    comp = kb[kb[2] + 1]
    b0 = gl.blob(w, 0)
    assert [r[6] for r in gl.table(b0, comp)] == lay.types
    assert gl.users_of(b0, (it.TAP_ID, it.TAIL_ID)) == [(comp, TAP_MEMBER)]
    x = mb.Blob.load(kb)
    nf = len(lay.filters)
    nl = int(lay.listen)
    wr = writers_of(x)
    assert not mb.stock_rules(x) and wr[-1 - nf - nl] == ([TAP_PATH], 1, 1, [INT_INPUT_OP], [KEY_SLOT])
    assert wr[len(wr) - nf - nl: len(wr) - nl] == [([fl[0]], 2, 1, [FLOAT_INPUT_OP], [fl[3]]) for fl in lay.filters]
    if nl:
        assert wr[-1] == ([0], kl.PORT, 0, [INT_INPUT_OP], [kl.SLOT])
        check_listen_users(b0, lay)
        d0 = gl.table(b0, kl.DSP0)[kl.D0_RD]
        assert d0[6] == kl.ST_READ and gl.init_list(b0, d0) == [1, kl.LBUS], "DSP0 member 85 does not read bus 11"
        hk = kl.hp_read(b0, gl.table, gl.init_list)
        assert gl.table(b0, kl.DSP1)[hk][6] == kl.LR_ID, "DSP1's headphone read is not ListenRead (--graphs not run?)"
        sw = klo.out_reads(b0)
        d1 = gl.table(b0, kl.DSP1)
        app = pa.find_model(db, klo.APP)
        if lay.out:                                   # Listen Output: the four reads, blob 2, Entry 4, hooks W / B / L / F
            assert all(d1[m][6] == klo.LO_ID for m in sw.values()), "an output read is not ListenOut"
            klo.check_blob2(gl.blob(w, app['blob_index']), sw)
            name_idx = klo.check_e4(pa.get_entry_swapped(data, E_DB), pa)
            klo.check_e0(smain.Image(pa.get_entry_swapped(data, E_MAIN)), name_idx)
        else:
            assert all(d1[m][6] == kl.ST_READ for m in sw.values()) and len(app['params']) == klo.N_APP
    else:
        assert not members_of_id(b0, (kl.LW_ID, kl.LR_ID))
    assert len(k['params']) == lay.n_par
    check_e0(smain.Image(pa.get_entry_swapped(data, E_MAIN)), smain, k['words'][2], lay)
    return (f"sidechain check: {os.path.basename(path)}: InputTap code, row and simulator PASS (at most {n_max} "
            f"instructions a call); '{DISPLAY}' on composite {comp:#x}, blob {k['blob_index']}, preset id {MODEL_PID}, "
            f"folder '{FOLDER[1]}'" + (", key filters" if lay.filters else "")
            + (f", key listen (ListenRead DSP1 member {hk}, simulator PASS, at most {lsim[1]} instructions a call)"
               if nl and not lay.out else "")
            + (f", key listen output (ListenOut DSP1 members {hk} and {', '.join(str(m) for m in sw.values())}; "
               f"HD2_AppDSP1 slot {klo.SLOT} {klo.NAME} = string {name_idx}, hooks W / B / L / F; simulator PASS, at "
               f"most {lsim[1]} instructions a call)" if lay.out else ""))


def main():
    assert ENABLED or not KEY_FILTERS, "NAM_KEY_FILTERS=1 needs NAM_SIDECHAIN=1"
    assert KEY_FILTERS or not KEY_LISTEN, "NAM_KEY_LISTEN=1 needs NAM_KEY_FILTERS=1"
    assert KEY_LISTEN or not KEY_LISTEN_OUT, "NAM_KEY_LISTEN_OUT=1 needs NAM_KEY_LISTEN=1"
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--check" in sys.argv:
        print(check_image(args[0]))
        return
    if "--graphs" in sys.argv:                         # NAM_KEY_LISTEN: the system graphs, after Headphones Monitor
        assert KEY_LISTEN, "--graphs is NAM_KEY_LISTEN's"
        src, dst = args
        data, _ = pa.load_l6ia_from_any(src)
        new5, info = apply_graphs_image(data)
        k = info["hp"]
        new = {E_GL: new5}
        if LAY.out:                                   # Listen Output: HD2_AppDSP1's parameter, hook W's string index
            import stage_main as smain
            e4, e0 = pa.get_entry_swapped(data, E_DB), pa.get_entry_swapped(data, E_MAIN)
            new4, name_idx = klo.apply_e4(e4, pa)
            klo.verify_e4(e4, new4, name_idx, pa)
            new0, strid_va = klo.apply_e0(e0, name_idx, smain)
            new.update({E_DB: new4, E_MAIN: new0})
        img, _, _ = l6ia.rebuild_archive(data, new)
        for j in range(16):
            if j in new:
                continue
            try:
                a, b = pa.get_entry_swapped(img, j), pa.get_entry_swapped(data, j)
            except IndexError:
                break
            assert a == b, f"Entry {j} changed"
        assert pa.get_entry_swapped(img, E_GL) == new5
        if LAY.out:
            assert pa.get_entry_swapped(img, E_DB) == new4
            e0n = pa.get_entry_swapped(img, E_MAIN)        # (repacking refreshes Entry 0's internal CRCs)
            assert len(e0n) == len(e0) and sum(x != y for x, y in zip(e0n, e0)) <= 4 + 16, "Entry 0 changed elsewhere"
            klo.check_e0(smain.Image(e0n), name_idx)
        open(dst, "wb").write(img)
        print(f"sidechain --graphs: DSP0 member {kl.D0_RD} reads bus {kl.LBUS} (-> link {kl.LINK_L} / {kl.LINK_R}); DSP1 "
              f"member {k} (the headphone bus {kl.HBUS} read) -> {'ListenOut' if LAY.out else 'ListenRead'} "
              f"{kl.LR_ID:#x}; DSP1 members unchanged in number")
        if LAY.out:
            kb, l_old, l_new, i_in, ws = info["blob2"]
            print(f"sidechain --graphs: Listen Output: DSP1 output reads "
                  f"{', '.join(f'{m} (bus {b})' for b, m in info['sw'].items())} -> ListenOut (type only); {klo.APP} blob "
                  f"{kb} {l_old} -> {l_new} words, slot {klo.SLOT} input node {i_in} -> pid {klo.PID} of "
                  f"{', '.join(f'{m} (node {n})' for m, n in ws.items())}; Entry 4 {klo.NAME} (string {name_idx}) int "
                  f"{klo.MIN}..{klo.MAX} default {klo.DEFAULT}; hook W's string index at {strid_va:#x}")
        print(f"wrote {dst}")
        return
    src, dst = args
    data, _ = pa.load_l6ia_from_any(src)
    new, log = apply(data)
    img, _, _ = l6ia.rebuild_archive(data, {E_DSP: l6ia.swap32(new[E_DSP]), E_DB: new[E_DB], E_GL: new[E_GL]})
    for j in range(16):
        if j in new:
            continue
        try:
            a, b = pa.get_entry_swapped(img, j), pa.get_entry_swapped(data, j)
        except IndexError:
            break
        assert a == b, f"Entry {j} changed"
    assert e2_payload(img) == new[E_DSP] and pa.get_entry_swapped(img, E_GL) == new[E_GL] and \
        pa.get_entry_swapped(img, E_DB) == new[E_DB]
    open(dst, "wb").write(img)
    for line in log:
        print(line)
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
