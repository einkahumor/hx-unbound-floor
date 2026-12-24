#!/usr/bin/env python3
"""The USB stall and click fixes (models/usb_fix.py, docs/USB_FIX_MODELS.md) as a build stage on a finished image.

usage: usb_fix_stage.py <in.l6ia> <out.l6ia>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "models")]
import usb_fix  # noqa: E402
import l6ia  # noqa: E402
import patch_amp as pa  # noqa: E402


def apply_l6ia(src, dst):
    """The fixes the model needs, in Entry 0 of the archive src -> dst; the other entries stay. -> the log line."""
    with open(src, "rb") as f:
        data = f.read()
    e0 = pa.get_entry_swapped(data, 0)
    name, new, log = usb_fix.apply(e0)
    img = bytes(l6ia.rebuild_archive(data, {0: new})[0])
    count = len(l6ia.parse(data))
    assert len(img) == len(data) and pa.get_entry_swapped(img, 0) == new
    assert all(pa.get_entry_swapped(img, i) == pa.get_entry_swapped(data, i) for i in range(1, count))
    with open(dst, "wb") as f:
        f.write(img)
    return f"USB fixes ({name}): {', '.join(log)}; {sum(a != b for a, b in zip(e0, new))} bytes of Entry 0"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(apply_l6ia(*sys.argv[1:]))
