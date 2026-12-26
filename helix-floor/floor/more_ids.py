"""NAM_KEY_NEW_IDS=1 (docs/NUM_TEST1.md): block numbers (preset ids) above stock's 832, so that a Sidechain block needs no Legacy
effect's number. Stock blocks, their presets and their DSP costs stay as they are.

Stock 3.80.0 knows the numbers 0..832; 833 (0x341) means "no block" (a cab slot left empty, for one). Two tables are indexed by them:
  MAP    0x284c8758  number -> the model's name index: filled with -1, then from Table 1 at start-up (0x28134d84)
  ITEMS  0x284e575c  number -> the model's menu item, 0 = none: .bss, filled from the menus at start-up (0x2813e6f4)
Both have 833 words, with other variables behind them. Here they move to HOME, in seg2's unused copy of Entry 2 (as the model tables,
NAM_TABLES_SDRAM=1), with 869 words: 0..MAX. ITEMS starts as zeros there, as in .bss.

The uses of a number that check it, `cmp.w rN, #832; bhi` (32 of them):
  LIMITS   22 get MAX for 832. 833 gets past them now, and finds item 0: each goes on where the bhi went (tests/test_floor_more_ids.py)
  DETOURS  3 (of 6, see below) read no item, or act before they do, so 833 has to stop there as in stock: code of ours, position independent
           A 0x28134f88 (number, out): the name index; 833 is an error
           B 0x281405ee: "has this block a model?", from the number alone
           C 0x2814798c: the block's kind; 833 is error -301
  SMALL    0x2814058c sees only numbers up to 255
  AMP_FILE 6 guard the file of the saved defaults of amps, preamps and cabs: stock
The other blocks' saved defaults are in a file of 833 records of 290 bytes, record = number, and its three functions check nothing. So:
           D 0x28126f0c (number, out) read; W 0x28126f88 (number, record) write; K 0x28127180 (number) clear
           A number above 832: D answers "none saved" (the record a new file is full of) and W, K do nothing. Without them the Floor
           would read what lies behind the file as the block's defaults, and write there. The file never changes
No other table or file goes by the number (searched: every address the code names with room for 833 records, every file seek).
833 stays "no block" everywhere, so ours start at 834. Numbers fit: 16 bits in Table 1 and the menu items, 32 in a preset.
"""
import hashlib
import os
import struct

import excl_guard_arm as eg
import save_guard_arm as sg

ENABLED = os.environ.get("NAM_KEY_NEW_IDS") == "1"
STOCK_MAX, NONE, MAX = 832, 833, 868                  # (MAX: a Thumb-2 immediate; 834..865 for all 32 blocks on Legacy numbers)
COUNT = MAX + 1
# saved presets name them: fixed. 834, 835: the owner, 2026-12-26
IDS = {"HD2_CompressorLAStudioCompKeyMono": 834, "HD2_CompressorLAStudioCompKeyStereo": 835}
OLD_MAP, OLD_ITEMS = 0x284C8758, 0x284E575C
HOME, HOME_END = 0x28011000, 0x28013000                # after the model tables' region (docs/firmware_map.json)
MAP, ITEMS = HOME, HOME + 0x1000
MAP_PTRS = (0x28134DB4, 0x28134FAC)
ITEMS_PTRS = (0x2813E4F8, 0x2813E7A8, 0x2813E7C0, 0x2813E7FC, 0x2813F740, 0x28143FA4, 0x2814547C, 0x28145838, 0x28145B08)
MAP_SIZE = 0x28134D8A                                  # movw r2, #833 * 4: how much of MAP start-up fills with -1
LIMITS = {0x2813E432: 3, 0x2813E488: 3, 0x2813E758: 3, 0x2813E7C4: 0, 0x2813F5A4: 3, 0x2813F682: 3, 0x28143C5A: 2, 0x28143C84: 3,
          0x28143CE2: 3, 0x28143D42: 3, 0x28143DE6: 1, 0x28143E04: 3, 0x28143E3E: 3, 0x28143E90: 1, 0x28143F2C: 3, 0x28145290: 3,
          0x281453BC: 3, 0x281456CE: 2, 0x281457EE: 3, 0x28145962: 2, 0x28145988: 3, 0x28145AE4: 2}       # address: register
SMALL = {0x2814058C: 3}
AMP_FILE = {0x28126FDC: 0, 0x28126FE6: 1, 0x281270D0: 0, 0x281270D6: 1, 0x2812720A: 4, 0x2812721A: 5}
DETOURS = {0x28134F88: bytes.fromhex("b0f5507f" "0346" "05d8"),                    # A: cmp.w r0, #832; mov r3, r0; bhi 0x28134f9c
           0x281405EE: bytes.fromhex("b3f5507f" "94bf" "0123" "0023"),             # B: cmp.w r3, #832; ite ls; movls r3, #1; movhi r3, #0
           0x2814798C: bytes.fromhex("b5f5507f" "31d8" "2046"),                    # C: cmp.w r5, #832; bhi 0x281479f6; mov r0, r4
           0x28126F0C: bytes.fromhex("70b5" "4ff49172" "0c46"),                    # D: push {r4-r6, lr}; mov.w r2, #290; mov r4, r1
           0x28126F88: bytes.fromhex("70b5" "124e" "0546" "4ff49173"),             # W: push {r4-r6, lr}; ldr r6, =FILE; mov r5, r0; mov.w r3, #290
           0x28127180: bytes.fromhex("38b5" "184b" "184d" "4ff49172")}             # K: push {r3-r5, lr}; ldr r3, =BLANK; ldr r5, =FILE; mov.w r2, #290
FILE, BLANK = 0x283C8500, 0x283C862C                   # the file's object; the record buffer K makes its blank record in
EQ, HI = 0x0, 0x8


def pid(name, old):
    """The preset id of a model: old, or its own new one with the flag."""
    return IDS.get(name, old) if ENABLED else old


def new_ids():
    return set(IDS.values()) if ENABLED else set()


def cmp_w(rn, imm):
    """cmp.w rn, #imm (an 8-bit value shifted left by 2)."""
    v = imm >> 2
    assert imm == v << 2 and 128 <= v < 256 and rn < 15, imm
    rot = 30                                           # the value rotated right by 30 = shifted left by 2; its top bit is implied
    imm12 = rot << 7 | v & 0x7F
    return struct.pack("<HH", 0xF1B0 | (imm12 >> 11) << 10 | rn, (imm12 >> 8 & 7) << 12 | 0xF00 | imm12 & 0xFF)


def cmp_imm(rn, imm): assert rn < 8 and imm < 256; return struct.pack("<H", 0x2800 | rn << 8 | imm)


def code():
    """-> (bytes, {site: offset}). Position independent, word aligned. Each leaves the registers the code after it reads as stock."""
    a, PC = eg.Asm(), 15
    a.label("A")                                       # r0 the number, r1 out; r2, r3 free
    a.raw(sg.mov(3, 0))
    a.raw(cmp_w(0, MAX)); a.bcc(HI, "a_bad")
    a.raw(sg.movw(2, NONE)); a.raw(eg.cmp_reg(0, 2)); a.bcc(EQ, "a_bad")
    a.ldr_lit(PC, "a_ok_va")
    a.label("a_bad"); a.ldr_lit(PC, "a_bad_va")
    a.label("B")                                       # r3 the number -> 1 / 0 and flags for the stock `bls` (r2: free)
    a.raw(sg.movw(2, NONE)); a.raw(eg.cmp_reg(3, 2)); a.bcc(EQ, "b_none")
    a.raw(cmp_w(3, MAX)); a.bcc(HI, "b_none")
    a.raw(sg.movs(3, 1)); a.raw(cmp_imm(3, 1))         # equal: "ls"
    a.ldr_lit(PC, "b_va")
    a.label("b_none")
    a.raw(sg.movs(3, 0)); a.raw(cmp_imm(2, 0))         # 833 against 0: "hi"
    a.ldr_lit(PC, "b_va")
    a.label("C")                                       # r5 the number; r3: free
    a.raw(cmp_w(5, MAX)); a.bcc(HI, "c_bad")
    a.raw(sg.movw(3, NONE)); a.raw(eg.cmp_reg(5, 3)); a.bcc(EQ, "c_bad")
    a.raw(sg.mov(0, 4)); a.ldr_lit(PC, "c_ok_va")
    a.label("c_bad"); a.ldr_lit(PC, "c_bad_va")
    push, size2, size3 = bytes.fromhex("70b5"), bytes.fromhex("4ff49172"), bytes.fromhex("4ff49173")
    a.label("D")                                       # r0 the number, r1 out
    a.raw(push); a.raw(size2); a.raw(sg.mov(4, 1))
    a.raw(cmp_w(0, STOCK_MAX)); a.bcc(HI, "d_none")
    a.ldr_lit(PC, "d_va")
    a.label("d_none"); a.ldr_lit(PC, "d_none_va")      # the amps' reader's own "none": the same frame, r4 = out
    a.label("W")                                       # r0 the number, r1 the record
    a.raw(cmp_w(0, STOCK_MAX)); a.bcc(HI, "no")
    a.raw(push); a.ldr_lit(6, "file"); a.raw(sg.mov(5, 0)); a.raw(size3)
    a.ldr_lit(PC, "w_va")
    a.label("K")                                       # r0 the number
    a.raw(cmp_w(0, STOCK_MAX)); a.bcc(HI, "no")
    a.raw(bytes.fromhex("38b5")); a.ldr_lit(3, "blank"); a.ldr_lit(5, "file"); a.raw(size2)
    a.ldr_lit(PC, "k_va")
    a.label("no"); a.raw(bytes.fromhex("7047"))        # bx lr
    for name, va in (("a_ok_va", 0x28134F90), ("a_bad_va", 0x28134F9C), ("b_va", 0x281405F8), ("c_ok_va", 0x28147994),
                     ("c_bad_va", 0x281479F6), ("d_va", 0x28126F14), ("d_none_va", 0x281270A2), ("w_va", 0x28126F92),
                     ("k_va", 0x2812718A)):
        a.word(name, va | 1)
    a.word("file", FILE)
    a.word("blank", BLANK)
    labels, pc = {}, 0
    for it in a.items:
        if it[0] == "label":
            labels[it[1]] = pc
        pc += a._size(it, pc)
    return a.assemble(0), {site: labels[n] for n, site in zip("ABCDWK", DETOURS)}


def patches(at):
    """{address: (stock bytes, new bytes)} with code() at `at`."""
    out = {va: (cmp_w(rn, STOCK_MAX), cmp_w(rn, MAX)) for va, rn in LIMITS.items()}
    out[MAP_SIZE] = sg.movw(2, 4 * NONE), sg.movw(2, 4 * COUNT)
    out.update({va: (struct.pack("<I", OLD_MAP), struct.pack("<I", MAP)) for va in MAP_PTRS})
    out.update({va: (struct.pack("<I", OLD_ITEMS), struct.pack("<I", ITEMS)) for va in ITEMS_PTRS})
    for site, off in code()[1].items():                # ldr.w pc, [pc, #0] reads the word at Align(its address + 4, 4)
        nop = b"\x00\xbf" * (site % 4 == 2)
        new = nop + struct.pack("<HHI", 0xF8DF, 0xF000, at + off | 1)
        out[site] = DETOURS[site], new + b"\x00\xbf" * ((len(DETOURS[site]) - len(new)) // 2)
        assert len(out[site][0]) == len(out[site][1])
    return out


def apply(im, place, log, tables_end, copy):
    """copy: seg2's copy of Entry 2, (start, end). -> (the code's address, that copy's MD5 as built)."""
    assert tables_end <= HOME and MAP + 4 * COUNT <= ITEMS and ITEMS + 4 * COUNT <= HOME_END <= copy[1]
    blob, _ = code()
    at = place(blob)
    assert at % 4 == 0
    for va, rn in {**SMALL, **AMP_FILE}.items():
        assert im.rd(va, 4) == cmp_w(rn, STOCK_MAX), f"{va:#x} is not stock's check"
    for va, (was, new) in patches(at).items():
        assert im.rd(va, len(was)) == was, f"{va:#x} is not stock: {im.rd(va, len(was)).hex()}"
        im.wr(va, new)
    im.wr(MAP, b"\xff" * (4 * COUNT))
    im.wr(ITEMS, bytes(4 * COUNT))
    log.append(f"block numbers up to {MAX} (NAM_KEY_NEW_IDS): {', '.join(f'{p} {n}' for n, p in IDS.items())}; tables of {COUNT} words at "
               f"{MAP:#x} and {ITEMS:#x}, {len(LIMITS)} checks, {len(DETOURS)} detours ({len(blob)} B at {at:#x}); {NONE} stays 'no block'")
    return at, hashlib.md5(im.rd(copy[0], copy[1] - copy[0])).hexdigest()


def verify(im, at):
    assert im.rd(at, len(code()[0])) == code()[0], "the number checks' code"
    for va, (_, new) in patches(at).items():
        assert im.rd(va, len(new)) == new, f"{va:#x}"
    assert im.rd(MAP, 4 * COUNT) == b"\xff" * (4 * COUNT) and not any(im.rd(ITEMS, 4 * COUNT))
