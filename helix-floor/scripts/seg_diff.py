#!/usr/bin/env python3
"""Where Entry 0 (the LPC43xx: M4 program and M0 audio core) differs between a reference and other builds, by load segment.

  seg_diff.py REFERENCE.hxf BUILD.hxf [BUILD.hxf ...] [--seg 0x20000000]

Segment 0x20000000 is the audio core (M0): USB audio, the USB control requests, I2S. Read only; nothing is written next
to the builds (they are unpacked into a temporary folder). First use 2026-12-23: CE1's audio core is stock, BT1 and BT2
carry the metronome's keep-alive and click engine there (docs/AUDIO_ONE_CARD.md, the USB stalls)."""
import argparse
import os
import subprocess
import sys
import tempfile

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
sys.path.insert(0, TOOLS)
import hxf_ram  # noqa: E402
import patch_amp  # noqa: E402


def segments(hxf, tmp):
    out = os.path.join(tmp, "x.l6ia")
    subprocess.run([sys.executable, os.path.join(TOOLS, "hxf.py"), "unpack", hxf, out], check=True, capture_output=True)
    with open(out, "rb") as f:
        return {a: bytes(b) for a, b in hxf_ram.app_segments(patch_amp.get_entry_swapped(f.read(), 0))[0]}


def ranges(a, b, gap=4):
    """[(offset, length)] where two byte strings differ (past the shorter one's end counts), close ones joined."""
    out = []
    for i in range(max(len(a), len(b))):
        if a[i:i + 1] != b[i:i + 1]:
            if out and i - out[-1][1] <= gap:
                out[-1][1] = i
            else:
                out.append([i, i])
    return [(s, e - s + 1) for s, e in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference")
    ap.add_argument("builds", nargs="+")
    ap.add_argument("--seg", type=lambda x: int(x, 0), help="only this load address")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        ref = segments(a.reference, tmp)
        for h in a.builds:
            new = segments(h, tmp)
            print(os.path.basename(h))
            for base in sorted(set(ref) | set(new)):
                if a.seg is not None and base != a.seg:
                    continue
                r = ranges(ref.get(base, b""), new.get(base, b""))
                print(f"  {base:#010x} ({len(ref.get(base, b'')):#x} -> {len(new.get(base, b'')):#x}): " +
                      ("same" if not r else f"{sum(n for _, n in r)} bytes in {len(r)} places: " +
                       ", ".join(f"{base + s:#x}+{n}" for s, n in r[:12]) + (" ..." if len(r) > 12 else "")))


if __name__ == "__main__":
    main()
