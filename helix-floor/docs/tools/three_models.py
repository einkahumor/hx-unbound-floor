"""The main programs of the Floor, the LT and the Rack (stock 3.80.0) side by side, for a Python prompt or a short script:
  dis("RACK", a, e) disassembles with literals and strings, bls("LT", t) lists the calls of t, lits("RACK", v) the places that hold the word v.
Needs capstone (the venv of hx-unbound-floor-ngk) and the three stock files."""
import sys, os, re, struct
R = "/Users/gusti/Code/hx-unbound-floor-all/"
sys.path[:0] = [R + "helix-floor/scripts", R + "helix-floor/floor", R + "tools", R + "helix-floor/models"]
import patch_amp as pa, stage_main as sm, capstone
S = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs/Downloads/")
F = {"FLOOR": os.path.expanduser("~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf"), "LT": S + "Helix_LT_v3.80.0_0x7d01f5efb.hxf", "RACK": S + "Helix_Rack_v3.80.0_0x7d01f5efb.hxf"}
IM = {n: sm.Image(pa.get_entry_swapped(pa.load_l6ia_from_any(f)[0], 0)) for n, f in F.items()}
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
md.skipdata = True
def s(n, a):
    try:
        b = IM[n].rd(a, 60).split(b"\0")[0]
        return b.decode() if len(b) > 1 and all(32 <= c < 127 for c in b) else None
    except BaseException: return None
def dis(n, a, e):
    for i in md.disasm(IM[n].rd(a, e - a), a):
        x = ""
        m = re.search(r"\[pc, #(0x[0-9a-f]+|\d+)\]", i.op_str)
        if m and i.mnemonic.startswith("ldr"):
            at = (i.address + 4 & ~3) + int(m.group(1), 0)
            try: v = IM[n].u32(at); x = f"  ; ={v:#x} {s(n, v) or ''}"
            except BaseException: pass
        print(f"{i.address:#x}: {i.mnemonic} {i.op_str}{x}")
def bls(n, t):
    out = []
    for _, p, l, d, _ in IM[n].segs:
        if d >= 0x60000000: continue
        b = bytes(IM[n].b[p:p + l])
        for k in range(0, len(b) - 3, 2):
            h1, h2 = struct.unpack_from("<HH", b, k)
            if h1 & 0xF800 == 0xF000 and h2 & 0x9000 == 0x9000:
                S_, j1, j2 = h1 >> 10 & 1, h2 >> 13 & 1, h2 >> 11 & 1
                o = (S_ << 24 | (1 ^ j1 ^ S_) << 23 | (1 ^ j2 ^ S_) << 22 | (h1 & 0x3FF) << 12 | (h2 & 0x7FF) << 1) - (S_ << 25)
                if d + k + 4 + o == t: out.append(d + k)
    return [hex(x) for x in out]
def lits(n, v):
    out = []
    for _, p, l, d, _ in IM[n].segs:
        b = bytes(IM[n].b[p:p + l]); q = struct.pack("<I", v); k = b.find(q)
        while k >= 0: out.append(hex(d + k)); k = b.find(q, k + 1)
    return out
