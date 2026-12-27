"""The sidechain blocks of a build and what happened to the block numbers. Reads files only.

  python sidechain_blocks.py STOCK.hxf BUILD.hxf

Prints: each block that the build adds (number, internal name, name in the lists, DSP units, and the stock block's), the stock blocks whose
number is gone, numbers that nothing uses, and stock blocks that no menu shows."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "floor"))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import patch_amp as pa  # noqa: E402
import stage_main as sm  # noqa: E402
import stage_sidechain as sc  # noqa: E402


def read(path):
    """-> ({number: (name, DSP units)}, {name: shown name}, the names some menu has)."""
    d, _ = pa.load_l6ia_from_any(path)
    im = sm.Image(pa.get_entry_swapped(d, sm.E_MAIN))
    models = {m["words"][2]: m for m in pa.parse_entry3_full(pa.get_entry_swapped(d, sc.E_DB))["models"]}
    count = pa._decode_thumb_movw(im.rd(sm.TAB1_CNT_INSN, 4))[1]
    rows = struct.iter_unpack("<IHHI", im.rd(im.u32(sm.TAB1_BASE_PTRS[0]), 12 * count))
    ids = {number: (models[i]["name"], units) for i, number, _, units in rows if i in models}
    menu = set()
    for k in range(pa.E0_BLIST_SLOTS):
        at, n = im.u32(sm.BLIST_PTR_TAB + 4 * k), im.u32(sm.BLIST_CNT_TAB + 4 * k)
        if at and n:
            menu |= {models[v]["name"] for v in struct.unpack(f"<{12 * n}I", im.rd(at, 48 * n)) if v in models}
    return ids, {m["name"]: m["displayName"] for m in models.values()}, menu


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    (was, _, menu), (now, shown, _) = map(read, sys.argv[1:])
    units = {name: u for name, u in was.values()}
    here = {name for name, _ in now.values()}
    print(f"{'number':>6}  {'internal name':42} {'shown':28} {'units':>5}  stock's")
    for number, (name, u) in sorted(now.items()):
        if name not in units:
            print(f"{number:6}  {name:42} {shown[name]:28} {u:5}  {units.get(name.replace('Key', ''), '')}")
    print("\nstock blocks without a number:", ", ".join(f"{n} {name}" for n, (name, _) in sorted(was.items()) if name not in here) or "none")
    print("numbers nobody uses, up to 832:", [n for n in range(833) if n not in now])
    print("stock blocks in no menu:", ", ".join(f"{n} {name}" for n, (name, _) in sorted(was.items()) if name not in menu))


if __name__ == "__main__":
    main()
