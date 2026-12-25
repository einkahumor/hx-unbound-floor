"""Which model folders (the Floor's browser lists) a build changed, as preset ids.

    folder_diff.py STOCK.hxf BUILD.hxf ...

Prints, for each build, every folder whose items differ from the first file's: what left it and what it holds now. The
folder is category and subcategory (3 3 = Dynamics > Sidechain in a build with the key blocks). Files only, no unit."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "floor"))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import patch_amp as pa  # noqa: E402
import stage_main as sm  # noqa: E402


def folders(path):
    im = sm.Image(pa.get_entry_swapped(pa.load_l6ia_from_any(path)[0], 0))
    tab, end = im.u32(sm.TAB1_BASE_PTRS[0]), im.u32(sm.TAB1_END_PTR)
    pid = {}
    for i in range((end - tab) // 12):
        ni, p, _, _ = struct.unpack("<IHHI", im.rd(tab + 12 * i, 12))
        pid.setdefault(ni, p)
    out = {}
    for idx in range(pa.E0_BLIST_SLOTS):
        lp, n = im.u32(sm.BLIST_PTR_TAB + 4 * idx), im.u32(sm.BLIST_CNT_TAB + 4 * idx)
        if lp and 0 < n < 200:
            out[idx] = [pid.get(im.u32(lp + 48 * k + 4)) for k in range(n)]
    return out


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    first = folders(argv[0])
    for path in argv[1:]:
        now = folders(path)
        print(os.path.basename(path))
        for idx in sorted(set(first) | set(now)):
            a, b = first.get(idx, []), now.get(idx, [])
            if a != b:
                print(f"  {idx // 4} {idx % 4}: gone {[x for x in a if x not in b]}, now {b}")


if __name__ == "__main__":
    main(sys.argv[1:])
