"""A block's wiring on the DSP, for one more sidechain block: which parts, their buffers, and which knob goes where. Reads files only.

  python wiring.py FILE.hxf WORD ...          every block whose internal name has WORD in it, e.g. CompressorKinkyComp

For each block: number and DSP units; the knobs with their slots; the parts in order (index, type, kernel, enable, inputs -> outputs, start
values); what each knob writes; the pins. How a key goes in: docs/SIDECHAIN.md, floor/stage_sidechain.py (MODELS, _io)."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "floor"))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import graph_lib as gl  # noqa: E402
import model_blob as mb  # noqa: E402
import patch_amp as pa  # noqa: E402
import stage_main as sm  # noqa: E402
import stage_sidechain as sc  # noqa: E402


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    d, _ = pa.load_l6ia_from_any(sys.argv[1])
    w, im = gl.e2_words(pa.get_entry_swapped(d, 5)), sm.Image(pa.get_entry_swapped(d, sm.E_MAIN))
    b0, count = gl.blob(w, 0), pa._decode_thumb_movw(im.rd(sm.TAB1_CNT_INSN, 4))[1]
    rows = {r[0]: r for r in struct.iter_unpack("<IHHI", im.rd(im.u32(sm.TAB1_BASE_PTRS[0]), 12 * count))}
    real = lambda v: round(struct.unpack("<f", struct.pack("<I", v))[0], 4) if v > 1000 else v
    for m in pa.parse_entry3_full(pa.get_entry_swapped(d, sc.E_DB))["models"]:
        if not any(x in m["name"] for x in sys.argv[2:]):
            continue
        blob = gl.blob(w, m["blob_index"]); x = mb.Blob.load(blob); comp = blob[blob[2] + 1]
        row = rows.get(m["words"][2])
        print(f"== {m['name']} ({m['displayName']}): number {row and row[1]}, {row and row[3]} units, composite {comp:#x}")
        print("   knobs:", ", ".join(f"{p['name']} {p['slot']}" for p in m["params"]))
        for r in gl.table(b0, comp):
            print(f"   part {r[0]:3} type {r[6]:#06x} kernel {r[4]} enable {sc.port_of(b0, r) if r[1] == 3 else r[1]}: "
                  f"{gl.io(b0, r, 7)} -> {gl.io(b0, r, 9)}  start {[real(v) for v in gl.init_list(b0, r)][:10]}")
        for wr in sc.writers_of(x):
            print("   writes", wr)
        print("   pins", [(x.value(q[0])[0], q[1], [real(v) for v in x.value(q[2])], q[3]) for q in x.pins][:60])


if __name__ == "__main__":
    main()
