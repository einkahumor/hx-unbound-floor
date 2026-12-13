"""Headphones Monitor menu, main-program part (NAM_PHONES_MENU=1; docs/PHONES_MONITOR.md).

The Global Settings value formatter shows setting 158 (Headphones Monitor) as `list + value * 20`,
with the list's address in one literal word. This module gives the new 8-entry list (slot 0 unused,
as stock) and the literal. stage_main.py writes the list at HOME, the last 160 B of seg2's unused copy
of Entry 2 (the same place every build, so no other module moves), and repoints the literal. No code
changes. The DSP and model-database part is stage_phones_menu.py, run after stage_main.

NAM_TABLES_SDRAM=1 hashes the whole Entry 2 copy as it builds it, so the two exclude each other for now.
"""
import hashlib
import os

ENABLED = os.environ.get("NAM_PHONES_MENU") == "1"

LIT = 0x28095260                  # literal loaded only by 0x28094ff6 (formatter case 158)
STOCK_LIST = 0x280999f4
SLOT = 20
STOCK_NAMES = ("Multi", "Multi", '1/4"', "XLR")
NAMES = ("Multi", "Multi", '1/4"', "XLR", "Multi+Ret 3/4", '1/4"+Ret 3/4', "XLR+Ret 3/4", "Return 3/4")
MAX_VALUE = len(NAMES) - 1        # 7
HOME = 0x2807BD20                 # the Entry 2 copy's last SLOT * len(NAMES) bytes (it ends at 0x2807bdc0)


def slots(names):
    out = b""
    for n in names:
        raw = n.encode("ascii")
        assert len(raw) < SLOT, n
        out += raw.ljust(SLOT, b"\0")
    return out


STOCK_BYTES = slots(STOCK_NAMES)


def list_bytes():
    return slots(NAMES)


def apply(im, e2_copy, e2_copy_md5):
    """stage_main's hook, after every other module is placed: `im` is its Image, `e2_copy` the (start, end) of the
    unused Entry 2 copy and `e2_copy_md5` its stock MD5. Returns the log line."""
    assert os.environ.get("NAM_TABLES_SDRAM") != "1", "NAM_PHONES_MENU excludes NAM_TABLES_SDRAM (both use the Entry 2 copy)"
    assert HOME + len(list_bytes()) == e2_copy[1], "the name list is not the Entry 2 copy's last bytes"
    assert hashlib.md5(im.rd(e2_copy[0], e2_copy[1] - e2_copy[0])).hexdigest() == e2_copy_md5, \
        "seg2 does not start with 3.80.0's unused copy of Entry 2"
    assert im.u32(LIT) == STOCK_LIST, f"{LIT:#x} is not the stock literal: {im.u32(LIT):#x}"
    assert im.rd(STOCK_LIST, len(STOCK_BYTES)) == STOCK_BYTES, "the stock Headphones Monitor list moved"
    im.wr(HOME, list_bytes())
    im.wr(LIT, HOME.to_bytes(4, "little"))
    return f"Headphones Monitor names: {len(NAMES)} x {SLOT} B at {HOME:#x} (the Entry 2 copy); literal {LIT:#x} -> {HOME:#x}"


def verify(im):
    assert im.u32(LIT) == HOME, f"{LIT:#x} does not point at the new list"
    assert im.rd(HOME, SLOT * len(NAMES)) == list_bytes(), "Headphones Monitor list not as built"
    assert im.rd(STOCK_LIST, len(STOCK_BYTES)) == STOCK_BYTES, "the stock list changed"
    return HOME
