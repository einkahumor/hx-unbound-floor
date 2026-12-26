"""stage_hdrive_fix.py in.l6ia out.l6ia | --check image: NAM_HDRIVE_FIX=1, a fault of Line 6's in the stock Horizon Drive (stereo).

The block ends in a gate a side, a shelf (paths 30 and 60) that turns the sound down by the level at the block's input. Gate Range picks one of
two curves for it, Authentic or Extended (a node of op 43: input 0 the knob, 1 and 2 the curves). In the stereo model's blob the knob is linked
to the right side's node only; the left side's (path 60) has no input 0, so the knob can't reach that side. The mono model and both
Horizon Gates have the link on every side.

The fix is one link more in the knob map of blob 474 (Entry 5): four words, and the sizes that count it. All else on the left is as on the right,
but for the shelf's Q (0.1 / 0.707), which this type of filter has no use for: none of the 1522 in stock has a knob on it, 412 have one on the gain.
Knobs, preset values and DSP cost stay. A preset with this block and Gate Range on Extended gates harder on the left.
Runs before stage_sidechain. In a NAM Full build (NAM_FULL=1) Blob 0 stays at its place (keep_blob0): the engine reads the Full table in it
from a fixed sector of the eMMC (nam_afb.TPL_SECTOR). docs/HDF_TEST1.md."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from upstream import TOOLS
sys.path.insert(0, TOOLS)
import graph_lib as gl
import model_blob as mb
import patch_amp as pa
from stage_3band_fix import parts, write

MODEL, MONO = "HD2_DistHorizonDriveStereo", "HD2_DistHorizonDriveMono"
SLOT, PICK, GAIN = 5, 43, 3                            # Gate Range's slot; the node that picks a curve; the shelf's gain, pid 3
SIDES = {30: 7, 60: 36}                                # a gate's shelf: its level meter (right, left)


def picks(x):
    """{path of the shelf a curve-picking node sets: (node, {its input: the source node})}, and Gate Range's node."""
    pm = x.pm
    nodes, edges = gl.map_tables(pm)
    (knob,) = [r[0] for r in (pm[pm[6] + 4 * k: pm[6] + 4 * k + 4] for k in range(pm[21])) if r[2] == SLOT]
    out = {}
    for k in [k for k, nd in enumerate(nodes) if nd[3] == PICK]:
        (to,) = [e[1] for e in edges if e[0] == k]
        assert nodes[to][3] == 1 and pm[nodes[to][0] + 1] == GAIN
        out[x.value(pm[nodes[to][0]])[0]] = (k, {e[3]: e[0] for e in edges if e[1] == k})
    return out, knob


def fix(words):
    """The stereo model's blob with the knob on both sides. -> (words, the left side's node)"""
    x = mb.Blob.load(words)
    pm = x.pm
    got, knob = picks(x)
    assert {p: sorted(i) for p, (_, i) in got.items()} == {30: [0, 1, 2], 60: [1, 2]} and got[30][1][0] == knob, \
        f"not stock's Horizon Drive: {got}"
    node, edges = got[60][0], gl.map_tables(pm)[1]
    tables, at = pm[4], pm[4] + 4 * (1 + max(j for j, e in enumerate(edges) if e[0] == knob))
    assert max(x.map_refs) < tables <= at <= tables + 4 * len(edges) == pm[6] < pm[8] < pm[10], "the map's tables are not in stock's order"
    pm[at:at] = [knob, node, 0, 0]                     # (after the source's last: the edges stay grouped by source)
    for h in (6, 8, 10):
        pm[h] += 4
    pm[20] += 1
    pm[12:18] = gl.pmap_sizes(pm)
    new = x.dump()
    assert not mb.stock_rules(x) and mb.Blob.load(new).dump() == new
    check_blob(new)
    verify(words, new)
    return new, node


def verify(old, new):
    """The one link is all that differs."""
    a, b = mb.Blob.load(old), mb.Blob.load(new)
    (na, ea), (nb, eb) = gl.map_tables(a.pm), gl.map_tables(b.pm)
    got, knob = picks(b)
    more = [e for e in eb if e not in ea]
    assert na == nb and more == [[knob, got[60][0], 0, 0]] and [e for e in eb if e not in more] == ea
    assert [e[0] for e in eb] == sorted(e[0] for e in eb)
    rest = lambda x: (x.pm[24:x.pm[4]], x.pm[x.pm[6]:], x.pm[18:20], x.pm[21:24], x.map_refs)
    assert rest(a) == rest(b) and a.tree == b.tree and len(new) == len(old) + 4
    vals = lambda x: ([(x.value(r[0]), r[1], x.value(r[2]), r[3]) for r in x.pins], [(x.value(p), x.value(q)) for p, q in x.sub])
    assert vals(a) == vals(b)


def check_blob(words):
    """Each side's gate picks its curve by the knob, from two curves of its own meter."""
    x = mb.Blob.load(words)
    got, knob = picks(x)
    nodes, edges = gl.map_tables(x.pm)
    assert sorted(got) == sorted(SIDES)
    for p, (k, src) in got.items():
        assert sorted(src) == [0, 1, 2] and src[0] == knob, f"Gate Range does not reach the gate at path {p}"
        rd = [nodes[e[0]] for i in (1, 2) for e in edges if e[1] == src[i]]
        assert [x.value(x.pm[nd[0] + 1]) for nd in rd] == [[SIDES[p]]] * 2, f"the gate at path {p} reads another meter"


def keep_blob0(old, new):
    """Entry 5's words with Blob 0 where it was (old), though a blob in front of it grew: as many words go from the end of the dead stock
    directory after the header (stage_model has the directory rebuilt right before Blob 0; its pin_blob0 does the same for its own models)."""
    d, nb, grown = new[3], new[2], new[4] - old[4]
    pairs = gl.directory(new)
    end = min(off for _, off in pairs)                 # the first blob: up to there the dead directory
    lo = end - grown
    assert grown > 0 and d + 2 * nb == new[4] and end < d, "the directory is not right before Blob 0 (run stage_model first)"
    assert lo >= 6, "no room left in the dead directory"
    out = new[:lo] + new[end:]
    for h in (3, 4, 5):
        out[h] -= grown
    for k in range(nb):
        out[d - grown + 2 * k + 1] -= grown
    assert out[4] == old[4] == gl.directory(out)[0][1] and len(out) == out[5] == len(old)
    assert all(gl.blob(out, k) == gl.blob(new, k) for k in range(nb)), "a blob changed"
    return out


def apply(data, full=False):
    db, w = parts(data)
    k = pa.find_model(db, MODEL)["blob_index"]
    assert [m["name"] for m in db["models"] if m["blob_index"] == k] == [MODEL], "another model shares the blob"
    (one,), knob = (lambda g, n: (list(g.values()), n))(*picks(mb.Blob.load(gl.blob(w, pa.find_model(db, MONO)["blob_index"]))))
    assert one[1][0] == knob, "the mono model has no such link"
    new, node = fix(gl.blob(w, k))
    out = gl.replace_blob(w, k, new)
    assert len(out) == len(w) + 4
    for j in range(len(gl.directory(w))):
        assert gl.blob(out, j) == (new if j == k else gl.blob(w, j)), f"blob {j} changed"
    if full:
        out = keep_blob0(w, out)
    return struct.pack(f"<{len(out)}I", *out), k, node


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--check" in sys.argv:
        db, w = parts(pa.load_l6ia_from_any(args[0])[0])
        check_blob(gl.blob(w, pa.find_model(db, MODEL)["blob_index"]))
        print(f"Horizon Drive fix check: {os.path.basename(args[0])}: Gate Range reaches both sides' gates of {MODEL}")
        return
    src, dst = args
    data, _ = pa.load_l6ia_from_any(src)
    full = os.environ.get("NAM_FULL") == "1"
    new5, k, node = apply(data, full)
    write(data, new5, dst)
    print(f"Horizon Drive fix: blob {k} ({MODEL}): Gate Range is linked to node {node} too, the left side's gate" +
          ("; Blob 0 stays at its place" if full else "") + f"\nwrote {dst}")


if __name__ == "__main__":
    main()
