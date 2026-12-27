#!/usr/bin/env python3
"""NAM Full beside the Sidechain blocks (build_floor2.py, mixes with F and K).

NAM Full's kernel checks that the block records it borrows are empty: it compares their class words with two addresses in the graph
library's class table (fn1_layout.CLASS_TABLE + 7 x class), written into the code as numbers. stage_sidechain appends composites to Blob 0,
and the class table moves to Blob 0's end with them. Left alone, the check would never pass and Full would stay silent.

NAM Full's own checks (fn2_checks, fn6c_checks, stage_model.fn6a_model_checks) compare the DSP program and the graphs with the kernel's build,
so they run without the Sidechain blocks' DSP side:
    park(s4, pre, kept)   s4 with Entries 2 and 5 from `pre` (the image right before stage_sidechain); s4 as it was goes to `kept`
    unpark(s4, pre, kept) Entries 2 and 5 back from `kept`, and the two numbers set to the class table's new place
Both check what they do: nothing but Entries 2 and 5 is swapped, nobody changed them in between, stage_sidechain moved none of NAM Full's
words, and only the two numbers' bytes change, each found once per copy of the kernel (Entry 2, and image F in Blob 0)."""
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import l6ia  # noqa: E402
import patch_amp as pa  # noqa: E402
import graph_lib as gl  # noqa: E402
import fn1_layout as L  # noqa: E402

E_DSP, E_GL = 2, 5
CLASSES = (L.FX_HARNESS_MONO, L.NULL_MODEL_MONO)       # in the kernel's order: R12 (the harness), R13 (the model)
COPIES = {E_DSP: 1, E_GL: 1}                           # the kernel in the DSP program, image F in Blob 0
STOCK_LEN = 0x7A612                                    # Blob 0 up to here is stage_slots2's / stage_model's graph


def e2_payload(data):
    e = l6ia.parse(data)[E_DSP]
    return data[e["payload_off"]: e["payload_off"] + e["payload_len"]]


def _load(p):
    return pa.load_l6ia_from_any(p)[0]


def _write(path, data, e2, e5):
    """`data` with these two entries in `path`; every other entry the same."""
    img, _, _ = l6ia.rebuild_archive(data, {E_DSP: l6ia.swap32(e2), E_GL: e5})
    assert e2_payload(img) == e2 and pa.get_entry_swapped(img, E_GL) == e5
    for j in range(len(l6ia.parse(data))):
        if j not in (E_DSP, E_GL):
            assert pa.get_entry_swapped(img, j) == pa.get_entry_swapped(data, j), f"Entry {j} changed"
    open(path, "wb").write(img)


def class_offset(e5):
    """Blob 0's class table, as an offset in Blob 0 (its word 0x10)."""
    w = gl.e2_words(e5)
    return w[w[4] + 0x10]


def pair(class_table):
    """The kernel's two instructions `R12 = class word; R13 = class word;` for a class table at this DM address, as 12 bytes."""
    a, b = (class_table + 7 * (c - 0x600000) for c in CLASSES)
    return b"".join((op << 32 | v).to_bytes(6, "little") for op, v in ((0x0F0C, a), (0x0F0D, b)))


def find(raw, pat):
    out, k = [], raw.find(pat)
    while k >= 0:
        out.append(k)
        k = raw.find(pat, k + 1)
    return out


def park(s4, pre, kept):
    shutil.copyfile(s4, kept)
    p = _load(pre)
    _write(s4, _load(kept), e2_payload(p), pa.get_entry_swapped(p, E_GL))


def moved_only_by_sidechain(e5_pre, e5):
    """stage_sidechain changed Blob 0 only behind NAM Full's words and in the header / the class table's place: every word of NAM
    Full's part (behind the stock graph) and the two classes' records are where they were. -> the class table's (old, new) offset."""
    w0, w1 = gl.e2_words(e5_pre), gl.e2_words(e5)
    a, b = gl.blob(w0, 0), gl.blob(w1, 0)
    old, new = a[0x10], b[0x10]
    assert old == L.CLASS_TABLE - L.BLOB0_DM, f"the class table was at {old:#x} before the Sidechain blocks"
    n = 7 * a[0xF]
    assert STOCK_LEN == old and b[old + n: len(a)] == a[old + n:], "NAM Full's words in Blob 0 moved"
    assert new >= len(a) or new == old, f"the new class table at {new:#x} lies inside the old Blob 0"
    assert b[new: new + n] == a[old: old + n], "the classes' rows changed"
    assert new + 7 * b[0xF] <= len(b)
    return old, new


def unpark(s4, pre, kept):
    """-> a log line."""
    d, k, p = _load(s4), _load(kept), _load(pre)
    assert e2_payload(d) == e2_payload(p) and pa.get_entry_swapped(d, E_GL) == pa.get_entry_swapped(p, E_GL), \
        "Entry 2 or 5 changed while the Sidechain blocks' were parked"
    new = {E_DSP: e2_payload(k), E_GL: pa.get_entry_swapped(k, E_GL)}
    old_off, new_off = moved_only_by_sidechain(pa.get_entry_swapped(p, E_GL), new[E_GL])
    a, b = pair(L.BLOB0_DM + old_off), pair(L.BLOB0_DM + new_off)
    at = {}
    for e, raw in new.items():
        hits = find(raw, a)
        assert len(hits) == COPIES[e] and (a == b or not find(raw, b)), f"Entry {e}: the class words at {[hex(x) for x in hits]}"
        out = raw.replace(a, b)
        assert len(out) == len(raw) and find(out, b) == hits
        new[e], at[e] = out, hits
    _write(s4, d, new[E_DSP], new[E_GL])
    check(s4)
    return (f"full_classes: the class table moved {old_off:#x} -> {new_off:#x} (DM {L.BLOB0_DM + new_off:#x}); NAM Full's two class words "
            f"set in Entry 2 at {at[E_DSP][0]:#x} and in image F, Entry 5 at {at[E_GL][0]:#x}")


def check(path):
    """The finished image: each copy of the kernel holds the class words of this image's class table, and no copy others'."""
    d = _load(path)
    e5 = pa.get_entry_swapped(d, E_GL)
    off = class_offset(e5)
    for e, raw in ((E_DSP, e2_payload(d)), (E_GL, e5)):
        assert len(find(raw, pair(L.BLOB0_DM + off))) == COPIES[e], f"Entry {e}: NAM Full's class words do not fit this image's class table"
        assert off == L.CLASS_TABLE - L.BLOB0_DM or not find(raw, pair(L.CLASS_TABLE)), f"Entry {e}: a copy with the old class words"
    return f"full_classes check: NAM Full's class words = the class table at {off:#x} (Entry 2 and image F) PASS"


if __name__ == "__main__":
    assert sys.argv[1:2] == ["--check"], __doc__
    print(check(sys.argv[2]))
