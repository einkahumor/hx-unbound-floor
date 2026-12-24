"""Headphones Monitor menu, main-program part (NAM_PHONES_MENU=1; docs/PHONES_MONITOR.md).

The Global Settings value formatter shows setting 158 (Headphones Monitor) as `list + value * 20`,
with the list's address in one literal word. This module gives the new 8-entry list (slot 0 unused,
as stock) and the literal. stage_main.py writes the list at HOME, the last 160 B of seg2's unused copy
of Entry 2 (the same place every build, so no other module moves), and repoints the literal. No code
changes. The DSP and model-database part is stage_phones_menu.py, run after stage_main.

Other modules live in the same copy (NAM_TABLES_SDRAM's tables, the title row, Key Listen, the bridge port), each in its
own range (docs/FIRMWARE_MAP.md): only the list's own bytes are checked against stock here.

NAM_PHONES_DIGITAL=1 (needs NAM_PHONES_MENU=1; docs/PHONES_DIGITAL_PLAN.md) appends values 8..11 (Digital In):
a 12-entry list, still ending where the Entry 2 copy ends, so it starts 80 B earlier.
"""
import hashlib
import os

ENABLED = os.environ.get("NAM_PHONES_MENU") == "1"
DIGITAL = os.environ.get("NAM_PHONES_DIGITAL") == "1"

LIT = 0x28095260                  # literal loaded only by 0x28094ff6 (formatter case 158)
STOCK_LIST = 0x280999f4
SLOT = 20
STOCK_NAMES = ("Multi", "Multi", '1/4"', "XLR")
NAMES_RET = ("Multi", "Multi", '1/4"', "XLR", "Multi+Ret 3/4", '1/4"+Ret 3/4', "XLR+Ret 3/4", "Return 3/4")
NAMES_DIG = ("Multi+Digital In", '1/4"+Digital In', "XLR+Digital In", "Digital In")   # values 8..11 (owner 2026-12-15)
E2_END = 0x2807BDC0               # the end of the Entry 2 copy
HOME_RET = 0x2807BD20             # the list's start: 8 names
HOME_DIG = 0x2807BCD0             # 12 names (NAM_PHONES_DIGITAL)


def names(digital=DIGITAL):
    return NAMES_RET + NAMES_DIG if digital else NAMES_RET


def home(digital=DIGITAL):
    """The list is the Entry 2 copy's last SLOT * len(names) bytes."""
    return E2_END - SLOT * len(names(digital))


NAMES = names()
MAX_VALUE = len(NAMES) - 1        # 7; 11 with NAM_PHONES_DIGITAL
STOCK_MD5S = {HOME_RET: "1930c27fd60fc8b9f800c6e76845fb3e", HOME_DIG: "987198d8d91b0ee13dae93368241bc63"}    # 3.80.0's bytes HOME..E2_END
HOME = home()                     # 0x2807bd20; 0x2807bcd0 with NAM_PHONES_DIGITAL
assert home(False) == HOME_RET and home(True) == HOME_DIG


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


def apply(im, e2_copy):
    """stage_main's hook, after every other module is placed: `im` is its Image, `e2_copy` the (start, end) of the
    unused Entry 2 copy. Returns the log line."""
    assert ENABLED or not DIGITAL, "NAM_PHONES_DIGITAL=1 needs NAM_PHONES_MENU=1"
    assert HOME + len(list_bytes()) == e2_copy[1], "the name list is not the Entry 2 copy's last bytes"
    assert hashlib.md5(im.rd(HOME, E2_END - HOME)).hexdigest() == STOCK_MD5S[HOME], \
        f"{HOME:#x}..{E2_END:#x} is not the stock Entry 2 copy"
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
