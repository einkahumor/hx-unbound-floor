"""Who calls a routine of the main program: every bl / b.w and pointer to an address, and a disassembly with literals. Run in tests/ of a
worktree with HX_FLOOR_HXF set and PYTHONPATH=. (found command 111 = clear a user default, 2026-12-27). stock_show.py ADDR:LEN ... prints code."""
import os, sys, struct
sys.path[:0] = [".", "../helix-floor/floor", "../tools", "../helix-floor"]
import test_floor_more_ids as t, patch_amp as pa, capstone
e = pa.get_entry_swapped(pa.load_l6ia_from_any(os.environ["HX_FLOOR_HXF"])[0], 0)
segs = [(d, bytes(e[p:p+n])) for _, p, n, d, _ in t.sm.segments(e)]
def rd(va, n):
    for d, b in segs:
        if d <= va < d + len(b): return b[va-d:va-d+n]
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
def bl(target):
    out = []
    for d, b in segs:
        for i in range(0, len(b) - 3, 2):
            h1, h2 = struct.unpack_from("<HH", b, i)
            if h1 & 0xF800 == 0xF000 and h2 & 0xD000 in (0xD000, 0x9000):
                s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
                off = (s << 24) | ((~(j1 ^ s) & 1) << 23) | ((~(j2 ^ s) & 1) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
                if s: off -= 1 << 25
                if d + i + 4 + off == target: out.append(d + i)
    ptr = struct.pack("<I", target | 1)
    for d, b in segs:
        i = b.find(ptr)
        while i >= 0: out.append(("ptr", hex(d + i))); i = b.find(ptr, i + 1)
    return out
def dis(a, n):
    for i in md.disasm(rd(a, n), a):
        x = ""
        if "[pc, #" in i.op_str and i.mnemonic.startswith("ldr"):
            off = int(i.op_str.split("#")[1].rstrip("]"), 0); x = "  ; =%#x" % struct.unpack("<I", rd(((i.address+4) & ~3)+off, 4))[0]
        print(f"{i.address:#x} {i.mnemonic} {i.op_str}{x}")
if __name__ == "__main__":
    for n, v in (("D read", 0x28126F0C), ("W save", 0x28126F88), ("K clear", 0x28127180)):
        c = bl(v); print(n, [x if isinstance(x, tuple) else hex(x) for x in c])
