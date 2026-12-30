#!/usr/bin/env python3
"""Does anything a build adds to the DSP program lie on the model's own?

    dsp_overlap.py STOCK.hxf BUILT.hxf          (both for the same model)

Reads the boot stream of Entry 2 in both files. Lists the build's blocks that stock does not have, with the stock blocks on the same addresses
(on-chip memory in bytes, so its word sizes compare; DDR2 in 32-bit words), and the DDR2 addresses the code sets that differ (Heap 6's place).
A stock block at the very same address and size is replaced on purpose, and one that stock only clears is loaded after the clearing; any other
overlap is to be looked at by hand: compare with the same mix for the Floor, which has run.
Made for the Rack's hang (2026-12-30): its Heap 6 lay on its own code (stage_model.expand_blob0 refuses that now); no other overlap was found."""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "helix-floor", "floor")]
import dsp_opt_port  # noqa: E402
import patch_amp as pa  # noqa: E402

DDR2 = 0x200000
L48, ZERO = (2, 5), (1, 2, 7, 8)                         # 48-bit words (ZERO_L48, INIT_L48); blocks that only clear


def blocks(path):
    """[(tag, count, address, its data's words)] of the DSP program's boot stream."""
    raw = bytes(pa.get_entry_swapped(pa.load_l6ia_from_any(path)[0], 2))
    w = struct.unpack(f">{len(raw) // 4}I", raw[:len(raw) // 4 * 4])
    out, i = [], 384                                     # (behind the boot kernel)
    while w[i]:
        tag, n, at = w[i:i + 3]
        if tag > 12:
            sys.exit(f"{path}: not a block of the boot stream at word {i}: {tag:#x}")
        size = dsp_opt_port.nwords(tag, n)
        out.append((tag, n, at, w[i + 3:i + 3 + size]))
        i += 3 + size
    return out


def span(tag, n, at):
    """(memory, first, end): on-chip addresses name long, 48-bit, normal or short words of the same memory."""
    if at >= DDR2:
        return "DDR2", at, at + n
    size = 2 if at >= 0x100000 else 6 if tag in L48 else 4 if at >= 0x80000 else 8
    return "chip", at * size, (at + n) * size


def ddr2_immediates(found):
    """The DDR2 addresses above the graphs that the code sets (ureg = 32-bit immediate), as a sorted set."""
    got = set()
    for tag, _, _, data in found:
        for swap in (0, 16):
            hw = [x >> s & 0xFFFF for x in data for s in (swap, 16 - swap)]
            got |= {hw[k + 1] << 16 | hw[k + 2] for k in range(len(hw) - 2) if hw[k] in (0x0F23, 0x0F13, 0x0F04) and 0x297000 <= hw[k + 1] << 16 | hw[k + 2] < 0x330000}
    return got


def main(stock, built):
    s, b = blocks(stock), blocks(built)
    have, odd = set(s), 0
    for tag, n, at, data in b:
        if (tag, n, at, data) in have:
            continue
        kind, lo, hi = span(tag, n, at)
        on = [(t, m, a) for t, m, a, _ in s if (x := span(t, m, a))[0] == kind and x[1] < hi and lo < x[2]]
        same = any((m, a) == (n, at) for _, m, a in on)
        odd += any(t not in ZERO for t, _, _ in on) and not same
        print(f"tag {tag} {at:#x} + {n}: " + ("replaces stock's block" if same else "on stock's " + ", ".join(f"{a:#x} + {m}" + (" (cleared)" if t in ZERO else "") for t, m, a in on) if on else "free in stock"))
    si, bi = ddr2_immediates(s), ddr2_immediates(b)
    code = [(a, a + n) for t, n, a, _ in b if a >= DDR2]
    for v in sorted(bi - si):
        hit = [f"{x:#x}..{y:#x}" for x, y in code if x <= v < y]
        print(f"DDR2 address {v:#x} is new in the code" + (f": INSIDE the program's own {', '.join(hit)}" if hit else ""))
        odd += bool(hit)
    print(f"{odd} to look at")
    return bool(odd)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
