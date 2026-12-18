import os, sys
sys.path.insert(0, os.getcwd())
from upstream import TOOLS
sys.path.insert(0, TOOLS)
import patch_amp as pa, stage_main, capstone
data, _ = pa.load_l6ia_from_any(os.path.expanduser("~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf"))
e0 = pa.get_entry_swapped(data, 0)
segs = {d: e0[p:p+n] for _, p, n, d, _ in stage_main.segments(e0)}
def rd(va, n):
    for d, s in segs.items():
        if d <= va < d + len(s): return s[va-d:va-d+n]
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
for a in sys.argv[1:]:
    va, n = a.split(":"); va = int(va, 16); n = int(n)
    print(f"=== {va:#x}")
    for i in md.disasm(rd(va, n), va):
        print(f"{i.address:#x}: {i.mnemonic} {i.op_str}")
