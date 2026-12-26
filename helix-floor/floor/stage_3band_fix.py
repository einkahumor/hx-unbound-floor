"""stage_3band_fix.py in.l6ia out.l6ia | --check image: NAM_3BAND_FIX=1, a fault of Line 6's in the stock 3-Band Comp (stereo).

Its low band has two low-pass filters a side, both on the Lo X Freq knob. The stereo model's blob sends the knob to the right side's
first one (path 31) twice and to the left side's first one (path 28) never: that one stays at 1000 Hz. So with Lo X Freq away from
1000 Hz the left low band has another slope and another phase than the right. The mono model is right: the same writer (map node 34)
goes to the low band's first filter there.

The fix is one word of blob 393 (Entry 5): that writer's path, 31 -> 28. Nothing else changes: knobs, preset values, DSP cost. A preset with
this block sounds a little different on the left. 3-Band Comp Key (NAM_KEY_3BAND) copies the stock blob, so it has the fix with it.
It runs late here (no block of this branch copies the stock blob): build_floor2.py, after stage_browse. docs/TBC_TEST1.md."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from upstream import TOOLS
sys.path.insert(0, TOOLS)
import graph_lib as gl
import l6ia
import model_blob as mb
import patch_amp as pa

E_DB, E_GL = 4, 5
MODEL, MONO = "HD2_Compressor3BandCompStereo", "HD2_Compressor3BandCompMono"
NODE, WRONG, RIGHT, FREQ, SLOT = 34, 31, 28, 2, 4      # the writer, its path, the left filter's; pid 2, Lo X Freq's slot


def lo_x_writers(x):
    """[(map node, path)] of the writers of a biquad's frequency that hang on Lo X Freq."""
    pm = x.pm
    nodes, edges = gl.map_tables(pm)
    knob = {r[0] for r in (pm[pm[6] + 4 * k: pm[6] + 4 * k + 4] for k in range(pm[21])) if r[2] == SLOT}
    return [(k, x.value(pm[nd[0]])[0]) for k, nd in enumerate(nodes)
            if nd[3] == 1 and pm[nd[0] + 1] == FREQ and any(e[1] == k and e[0] in knob for e in edges)]


def fix(words):
    """The stereo model's blob with the writer on its own filter. -> (words, the word's place)"""
    x = mb.Blob.load(words)
    got = lo_x_writers(x)
    paths = sorted(p for _, p in got)
    assert dict(got).get(NODE) == WRONG and paths == [17, 18, 22, 23, 29, WRONG, WRONG, 32], f"not stock's 3-Band Comp: {got}"
    at = gl.map_tables(x.pm)[0][NODE][0]
    x.pm[at] = x.array([RIGHT])
    new = x.dump()
    diff = [k for k, (a, b) in enumerate(zip(words, new)) if a != b]
    assert len(new) == len(words) and len(diff) == 1 and not mb.stock_rules(x)
    check_blob(new)
    return new, diff[0]


def check_blob(words):
    """Every crossover filter has the knob once, the left side's (17, 18, 28, 29) as the right side's (22, 23, 31, 32)."""
    paths = sorted(p for _, p in lo_x_writers(mb.Blob.load(words)))
    assert paths == [17, 18, 22, 23, 28, 29, 31, 32], f"Lo X Freq writes {paths}"


def parts(data):
    db = pa.parse_entry3_full(pa.get_entry_swapped(data, E_DB))
    return db, gl.e2_words(pa.get_entry_swapped(data, E_GL))


def apply(data):
    db, w = parts(data)
    k = pa.find_model(db, MODEL)["blob_index"]
    assert [m["name"] for m in db["models"] if m["blob_index"] == k] == [MODEL], "another model shares the blob"
    mono = dict(lo_x_writers(mb.Blob.load(gl.blob(w, pa.find_model(db, MONO)["blob_index"]))))
    assert mono[NODE] == 13, "the mono model's writer is not on its low band's first filter"
    new, at = fix(gl.blob(w, k))
    out = gl.replace_blob(w, k, new)
    assert len(out) == len(w) and sum(a != b for a, b in zip(out, w)) == 1
    return struct.pack(f"<{len(out)}I", *out), k, at


def write(data, new5, dst):
    """The image with this Entry 5 and nothing else changed (stage_hdrive_fix.py uses it too)."""
    img, _, _ = l6ia.rebuild_archive(data, {E_GL: new5})
    for j in range(16):
        if j == E_GL:
            continue
        try:
            a, b = pa.get_entry_swapped(img, j), pa.get_entry_swapped(data, j)
        except IndexError:
            break
        assert a == b, f"Entry {j} changed"
    assert pa.get_entry_swapped(img, E_GL) == new5
    with open(dst, "wb") as f:
        f.write(img)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--check" in sys.argv:
        db, w = parts(pa.load_l6ia_from_any(args[0])[0])
        check_blob(gl.blob(w, pa.find_model(db, MODEL)["blob_index"]))
        print(f"3-band fix check: {os.path.basename(args[0])}: Lo X Freq reaches all eight low-crossover filters of {MODEL}")
        return
    src, dst = args
    data, _ = pa.load_l6ia_from_any(src)
    new5, k, at = apply(data)
    write(data, new5, dst)
    print(f"3-band fix: blob {k} ({MODEL}) word {at}: Lo X Freq's writer {NODE} goes to path {RIGHT} (the left low band's first filter), "
          f"was {WRONG} (the right one's, a second time)\nwrote {dst}")


if __name__ == "__main__":
    main()
