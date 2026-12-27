#!/usr/bin/env python3
"""NAM Full with Headphones Monitor against the same mix without: every word of NAM Full that differs is an address into DSP 1's H4 part, moved
by the amount fn1_layout says (H4_ADD, the tail's H4_ADD + H4_FX15, stage.3 to fx.15's chunk), or the word of the model table that keeps its sum.

    python full_moved_proof.py WITHOUT.hxf WITH.hxf          (e.g. the mixes SMNLFIVU5 and SMNLFIVUH5)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import fn_run  # noqa: E402

_MAP = """
import sys; sys.path.insert(0, sys.argv[1])
import fn1_layout as L
m = L.pack()
b1 = sorted((a, b, n) for n, (a, b) in m.span.items() if m.region[n] in [r[0] for r in L.B1_REGIONS])
print(repr(dict(b1=b1, tail=L.H4_TAIL, rec={n: r["h4"] for n, r in L.REC.items()}, span=dict(m.span))))
"""


def layout(moved):
    env = {k: v for k, v in os.environ.items() if k != "FN_H4_MOVED"}
    if moved:
        env["FN_H4_MOVED"] = "1"
    return eval(fn_run.stage(["-c", _MAP, HERE], env=env))


def mover(l0, l1):
    """old address -> new address, for the words of Block 1 NAM Full names."""
    at = {}
    for (a, b, n), (c, d, m) in zip(sorted(l0["b1"], key=lambda x: x[2]), sorted(l1["b1"], key=lambda x: x[2])):
        assert n == m and b - a == d - c
        at.update({a + k: {c + k} for k in range(b - a + 1)})
    lo0, lo1, hi = l0["tail"][0], l1["tail"][0], l0["tail"][1]
    for k in range(384 + 1):                              # image L's slots, from the tail's first word (stage.3 was there too)
        at.setdefault(lo0 + k, set()).add(lo1 + k)
    return at, hi


def main():
    import full_classes as fc
    import graph_lib as gl
    import patch_amp as pa
    import fn1_layout as L
    import nam_full_floor as K
    l0, l1 = layout(False), layout(True)
    at, hi = mover(l0, l1)
    same_b03 = {n: s for n, s in l0["span"].items() if n not in {x[2] for x in l0["b1"]}}
    assert all(l1["span"][n] == s for n, s in same_b03.items()), "an item outside Block 1 moved"
    d0, d1 = (pa.load_l6ia_from_any(p)[0] for p in sys.argv[1:3])
    (p0, m0), (p1, m1) = (gl.ldr_view(gl.e2_words(fc.e2_payload(d))) for d in (d0, d1))
    assert p0.keys() == p1.keys() and m0.keys() == m1.keys(), "Entry 2 loads other addresses"
    moved, bad = {}, []

    def judge(where, a, b):
        x, y = a & 0xFFFFFFFF, b & 0xFFFFFFFF
        ok = a >> 32 == b >> 32 and y in at.get(x, ())
        moved.setdefault((x, y), []).append(where) if ok else bad.append((where, hex(a), hex(b)))
    for a in sorted(p0):
        if p0[a] != p1[a]:
            judge(f"pm {a:#x}", p0[a], p1[a])
    for a in sorted(m0):
        if m0[a] != m1[a]:
            judge(f"dm {a:#x}", m0[a], m1[a])
    n2 = sum(map(len, moved.values()))
    b0, b1 = (gl.blob(gl.e2_words(pa.get_entry_swapped(d, 5)), 0) for d in (d0, d1))
    start = L.CLASS_TABLE - L.BLOB0_DM + 7 * b0[0xF]
    diff = [k for k in range(start, len(b0)) if b0[k] != b1[k]]
    data = [(k, b0[k], b1[k]) for k in diff]
    left = []
    tab = b0.index(0x464E4D31, start)                     # the model table: magic, count, the sum of the words after them
    summed, n = tab + 2, b0[tab + 1]
    spare = tab + K.MODEL_HDR + K.RNG_WORDS                # the last unused range's hi (nam_full_floor.model_table)
    assert b0[tab: tab + 2] == b1[tab: tab + 2] and all(sum(b[tab + 3: tab + 3 + n]) & 0xFFFFFFFF == b[summed] for b in (b0, b1)), \
        "the model table's sum"
    assert b0[summed] == b1[summed] and b0[spare - 1: spare + 1] == list(K.RNG_NONE) and b1[spare - 1] == K.RNG_NONE[0], \
        "the model table's sum is not the released builds': no stored capture would load"
    code = {}                                             # image F / L: 48-bit code as packed words; judged as instructions
    for k, x, y in data:
        for bits, add in ((32, 0), (20, 0), (19, 0x80000)):  # a word; an address under flags / a count; a chain pointer (19 bits)
            lo = (1 << bits) - 1
            if x >> bits == y >> bits and (y & lo | add) in at.get(x & lo | add, ()):
                moved.setdefault((x & lo | add, y & lo | add), []).append(f"Blob 0 {k:#x}")
                break
        else:
            if k != spare:
                code[k] = (x, y)
    raw0, raw1 = (struct.pack("<%dI" % len(b), *b) for b in (b0, b1))
    done = set()
    for k in sorted(code):
        if k in done:
            continue
        hit = None
        for at_byte in range(4 * k - 4, 4 * k + 4, 2):    # the instruction (6 bytes, its number in the low 4) that covers this word's change
            i0, i1 = (int.from_bytes(r[at_byte: at_byte + 6], "little") for r in (raw0, raw1))
            if i0 >> 32 == i1 >> 32 and i0 != i1 and (i1 & 0xFFFFFFFF) in at.get(i0 & 0xFFFFFFFF, ()):
                hit = (i0 & 0xFFFFFFFF, i1 & 0xFFFFFFFF, at_byte)
        if hit:
            moved.setdefault(hit[:2], []).append(f"Blob 0 {k:#x} (code)")
            done |= {j for j in (k, k + 1) if j in code and 4 * j < hit[2] + 4}
        else:
            left.append((k, *code[k]))
    print(f"Entry 2: {n2} words name a moved address, {len(bad)} others differ")
    print(f"Blob 0's NAM Full part ({len(b0) - start} words): {len(diff)} words differ, {len(left)} not explained")
    for (x, y), w in sorted(moved.items()):
        print(f"  {x:#x} -> {y:#x} ({y - x:+d}): {len(w)}, e.g. {w[0]}")
    for b in bad[:20]:
        print("  other, Entry 2:", *b)
    for k, x, y in left[:40]:
        print(f"  other, Blob 0 {k:#x}: {x:#010x} -> {y:#010x}")
    print("PASS: nothing but moved addresses (and the word that keeps the model table's sum)" if not bad and not left else "FAIL")
    return 1 if bad or left else 0


if __name__ == "__main__":
    sys.exit(main())
