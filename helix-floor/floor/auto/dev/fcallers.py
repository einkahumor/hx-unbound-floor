import os, sys, struct
sys.path.insert(0, os.getcwd())
from upstream import TOOLS
sys.path.insert(0, TOOLS)
import patch_amp as pa, stage_main
data, _ = pa.load_l6ia_from_any(os.path.expanduser("~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf"))
e0 = pa.get_entry_swapped(data, 0)
segs = {d: e0[p:p+n] for _, p, n, d, _ in stage_main.segments(e0)}
targets = [int(a, 16) for a in sys.argv[1:]]
for d, s in segs.items():
    for i in range(0, len(s) - 3, 2):
        h1, h2 = struct.unpack_from("<HH", s, i)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xD000) in (0xD000, 0xC000, 0x9000):
            S_ = (h1 >> 10) & 1; imm10 = h1 & 0x3FF; J1 = (h2 >> 13) & 1; J2 = (h2 >> 11) & 1; imm11 = h2 & 0x7FF
            I1 = 1 ^ J1 ^ S_; I2 = 1 ^ J2 ^ S_
            off = (S_ << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
            if S_: off -= 1 << 25
            pc = d + i + 4; t = pc + off
            if (h2 & 0xD000) == 0xC000: t &= ~3
            if t in targets: print(f"{d+i:#x} -> {t:#x} ({'bl' if h2 & 0x4000 else 'b.w'})")
        for t in targets:
            pass
    for t in targets:
        lit = struct.pack("<I", t | 1)
        j = s.find(lit)
        while j != -1:
            if j % 4 == 0: print(f"literal {t|1:#x} at {d+j:#x}")
            j = s.find(lit, j + 1)
