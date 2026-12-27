"""Key Listen Output, the Global Setting (NAM_KEY_LISTEN_OUT=1, docs/SIDECHAIN.md step 4). Ported from
helix-floor-nam-lite listen_out_arm.py (GK31's setting, GK33's names; GK33 passed on the unit 2026-12-06).

Values (nam-lite owner, 2026-12-01 / 12-06): 1 Phones (default), 2 Phones + 1/4", 3 Phones + XLR, 4 Phones + Digital.
The key always stays on the phones; the names say so.

Changes from nam-lite:
- The setting is main-store ID 120 (listen_store_arm.ID), not 74: here 74 / 122 are the DSP meter's settings and
  118 / 119 Look A's. 120 is spare in stock (empty labels, no stock get / set call; stock limits bool, default 1, so a
  unit that never wrote it holds 1 = Phones). Hook L makes it an int 1..4.
- Hook F sits at 0x280941c8, after the value formatter's first 8 bytes (push.w {r4-r9, lr}; vpush {d8}), not on them:
  the DSP meter (NAM_DSP_METER) puts its own trampoline there and runs those two instructions in its dm_text before it
  goes on at 0x280941c8 (and Look A chains in front of dm_text through the same literal). So F runs after the stock
  push, whichever way the formatter was entered, and the meter's code and checks stay as they are.

Patches (Entry 0, every stock byte checked first):
- Label: ID 120's empty 27-byte slot in the long-label table (0x28097c58 + 27 * 120) gets "Key Listen\\nOutput"
  (the short-label slot stays empty, as in GK31..GK33).
- Ins/Outs (section 0, table 0x280c3e2c, 6 knobs a page) page 3 knob 5 .. page 4 knob 2 (nam-lite owner's layout,
  2026-12-01): Headphones Monitor, **Key Listen Output**, Digital Output | Digital Out Level, Sample Rate. Every
  reader of the table looks it up by page * 6 + knob (0x280c2cd8, 0x280c323c.., 0x280c3794, 0x280c3bb6).
- L, the limits fill 0x2814ea2c(record) (boot and reset): its first 10 bytes (`ldr r3,[r0,#4]; cmp.w r3,#0x17e;
  bge.w 0x2814f0f0`) become `movw ip; movt ip; bx ip` -> CAVE_L. The ID: int, min 1, max 4, default 1 (value 1, as
  stock writes its default there), returns 0. Any other ID: the stock compare and branch, back at 0x2814ea36.
- F, the value formatter 0x280941c0(ID, record {type, value}, out, len) (the settings slot paint 0x280c2da4 and the
  model-database text path call it): its 8 bytes at 0x280941c8 (`sub sp,#0x5c; movs r5,#0; str r5,[sp,#0x14];
  cmp r3,#0x14`: position independent; nothing branches or points into them, checked) become
  `ldr.w pc, [pc, #-0]; .word CAVE_F|1`. CAVE_F, with the formatter's push.w / vpush done and r0..r3 its arguments:
  the ID with an int value 1..4: memcpy(out, names[value - 1], min(len, 32)) on an 8-byte-aligned stack, returns 0
  through `vpop {d8}; pop.w {r4-r9, pc}` (the formatter's own epilogue for its pushes). Anything else: those 8 stock
  bytes and on at 0x280941d0 (the flags of their cmp reach the stock `it hs` at 0x280941de as before; a value
  outside 1..4 shows as stock shows the ID: its number). r4 is the only register CAVE_F changes before it decides
  (the formatter's push saved it and its own code sets it at 0x280941da).
"""
import struct

import key_words
import listen_store_arm as ls
import listen_table_arm as lt
import listen_warn_arm as lw
import save_guard_arm as sg

ID = ls.ID
NAMES, SLOT = ("Phones", 'Phones + 1/4"', "Phones + XLR", "Phones + Digital"), 32   # nam-lite GK33 (`LISTEN_PLUS`):
# callers pass len 0x20 (the settings slot paint 0x280c2dee) or 0x11, both hold "Phones + Digital" and its 0
MIN, MAX, DEFAULT = 1, len(NAMES), 1
LABEL = f"{key_words.WORD} Listen\nOutput".encode()
LABELS, LABEL_LEN = 0x28097C58, 27
LABEL_VA = LABELS + LABEL_LEN * ID
SHORT_VA = 0x28098ACC + LABEL_LEN * ID                   # the short-label slot: checked empty, left empty

TABLE = 0x280C3E2C                                       # Ins/Outs page table (halfword IDs, 6 a page)
EMPTY = 0x17E
STOCK_TABLE = (0x1F, 0x08, 0x20, 0x96, 0x9F, 0x99, 0, 1, 2, 3, 4, 5,
               0xA0, 0xA1, 0x9C, 0x9E, 0x06, 0xA4, 0x07, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY)
NEW_TABLE = STOCK_TABLE[:16] + (ID, 0x06, 0xA4, 0x07) + (EMPTY,) * 4

LIMITS, LIMITS_ON, LIMITS_ERR = 0x2814EA2C, 0x2814EA36, 0x2814F0F0
FORMAT = 0x280941C0                                      # the value formatter (its first 8 bytes: the meter's, if on)
F_SITE, F_ON = 0x280941C8, 0x280941D0                    # hook F's 8 bytes, and where the stock code goes on
MEMCPY = 0x281564A4
STOCK = {LIMITS: bytes.fromhex("4368" "b3f5bf7f" "80f25d83"),      # ldr r3,[r0,#4]; cmp.w r3,#0x17e; bge.w
         F_SITE: bytes.fromhex("97b0" "0025" "0595" "142b")}       # sub sp,#0x5c; movs r5,#0; str r5,[sp,#0x14]; cmp r3,#0x14
FORMAT_HEAD = bytes.fromhex("2de9f043" "2ded028b")                 # push.w {r4-r9, lr}; vpush {d8} (or the meter's trampoline)
SUB_SP4, ADD_SP4 = sg._t16(0xB081), sg._t16(0xB001)
VPOP_D8 = bytes.fromhex("bdec028b")                                # vpop {d8}
POP_R4_R9_PC = bytes.fromhex("bde8f083")                           # pop.w {r4-r9, pc}
LDR_PC = bytes.fromhex("5ff800f0")                                 # ldr.w pc, [pc, #-0] (the meter's trampoline form)
IP = 12
NE, LT_, HI, LS = 0x1, 0xB, 0x8, 0x9
TYPE_INT = 2


def str_imm(rt, rn, off): assert off % 4 == 0 and off < 128; return sg._t16(0x6000 | off >> 2 << 6 | rn << 3 | rt)
def ldr_imm(rt, rn, off): assert off % 4 == 0 and off < 128; return sg._t16(0x6800 | off >> 2 << 6 | rn << 3 | rt)


def names_bytes():
    out = b""
    for n in NAMES:
        raw = n.encode("ascii")
        assert len(raw) < SLOT
        out += raw.ljust(SLOT, b"\0")
    return out


def _program():
    a = lw.Asm()
    # ---- CAVE_L: the limits fill, r0 = the setting's record (ID at +4)
    a.label("L")
    a.raw(ldr_imm(3, 0, 4)); a.raw(sg.cmpi(3, ID)); a.bcc(NE, "Ls")
    a.raw(sg.movs(3, TYPE_INT)); a.raw(sg.movs(2, DEFAULT)); a.raw(sg.movs(1, MIN))
    for off, reg in ((0xC, 2), (0x14, 1), (0x24, 2)):                    # value, min, default
        a.raw(sg.strbw(3, 0, off - 4)); a.raw(str_imm(reg, 0, off))
    a.raw(sg.movs(1, MAX)); a.raw(sg.strbw(3, 0, 0x18)); a.raw(str_imm(1, 0, 0x1C))   # max
    a.raw(sg.movs(0, 0)); a.raw(lw.eg.bx(14))
    a.label("Ls")                                        # stock: cmp.w r3, #0x17e; bge.w error; else on
    a.raw(STOCK[LIMITS][2:6]); a.bcc(LT_, "Lc")
    a.ldr_lit(15, "l_err")
    a.label("Lc")
    a.ldr_lit(15, "l_on")
    # ---- CAVE_F: after the formatter's push.w {r4-r9, lr}; vpush {d8}; r0 = ID, r1 = record {u8 type, u32 value},
    # r2 = out, r3 = len, lr = the caller's return (also saved by the push)
    a.label("F")
    a.raw(sg.cmpi(0, ID)); a.bcc(NE, "T")
    a.raw(sg.ldrb(4, 1, 0)); a.raw(sg.cmpi(4, TYPE_INT)); a.bcc(NE, "T")
    a.raw(ldr_imm(4, 1, 4)); a.raw(lt.subsi(4, MIN)); a.raw(sg.cmpi(4, MAX - MIN)); a.bcc(HI, "T")
    a.raw(sg.mov(0, 2))
    a.raw(sg.cmpi(3, SLOT)); a.bcc(LS, "K"); a.raw(sg.movs(3, SLOT))
    a.label("K")
    a.adr(1, "names")
    assert SLOT & (SLOT - 1) == 0
    for _ in range(SLOT.bit_length() - 1):               # r4 * SLOT
        a.raw(lt.add_reg(4, 4))
    a.raw(lt.add_reg(1, 4)); a.raw(sg.mov(2, 3))
    a.raw(SUB_SP4)                                       # 36 bytes pushed on an aligned caller stack: realign
    a.ldr_lit(3, "memcpy"); a.raw(sg.blx(3))             # memcpy(out, names[value - 1], min(len, SLOT))
    a.raw(ADD_SP4)
    a.raw(sg.movs(0, 0))
    a.label("ret")
    a.raw(VPOP_D8); a.raw(POP_R4_R9_PC)                  # the formatter's pushes undone, 0 returned
    a.label("T")                                         # the 8 stock bytes, then on
    a.raw(STOCK[F_SITE])
    a.ldr_lit(15, "f_on")
    a.word("l_err", LIMITS_ERR | 1)
    a.word("l_on", LIMITS_ON | 1)
    a.word("f_on", F_ON | 1)
    a.word("memcpy", MEMCPY | 1)
    nb = names_bytes()
    for k in range(0, len(nb), 4):
        a.word("names" if k == 0 else f"names_{k}", struct.unpack("<I", nb[k:k + 4])[0])
    return a


def offsets():
    return ls._labels(_program())


def build():
    """-> (code, offset of CAVE_L, offset of CAVE_F) for a word-aligned base (position independent)."""
    o = offsets()
    return _program().assemble(0), o["L"], o["F"]


def _far(target):
    t = target | 1
    return sg.movw(IP, t & 0xFFFF) + sg.movt(IP, t >> 16) + lw.eg.bx(IP)


def site_patches(cave_l, cave_f):
    assert F_SITE % 4 == 0                               # ldr.w pc, [pc, #-0] reads F_SITE + 4
    return {LIMITS: _far(cave_l), F_SITE: LDR_PC + struct.pack("<I", cave_f | 1),
            LABEL_VA: LABEL.ljust(LABEL_LEN, b"\0"),
            TABLE: struct.pack("<24H", *NEW_TABLE)}


def apply(im, put, log):
    for va, want in STOCK.items():
        assert im.rd(va, len(want)) == want, f"Listen Output site {va:#x} is not stock: {im.rd(va, len(want)).hex()}"
    head = im.rd(FORMAT, 8)
    assert head == FORMAT_HEAD or head[:4] == LDR_PC, f"the value formatter's start is neither stock nor a trampoline: {head.hex()}"
    assert im.rd(LABEL_VA, LABEL_LEN) == bytes(LABEL_LEN), f"ID {ID}'s long label slot is not empty"
    assert im.rd(SHORT_VA, LABEL_LEN) == bytes(LABEL_LEN), f"ID {ID}'s short label slot is not empty"
    assert im.rd(TABLE, 48) == struct.pack("<24H", *STOCK_TABLE), "the Ins/Outs page table is not stock"
    assert len(LABEL) < LABEL_LEN
    code, ol, of = build()
    va = put(code)
    assert va % 4 == 0 and _program().assemble(va) == code                 # position independent
    for site, b in site_patches(va + ol, va + of).items():
        im.wr(site, b)
    log.append(f"Key Listen Output (ID {ID}): {len(code)} B at {va:#x}; limits {LIMITS:#x} -> {va + ol:#x} "
               f"(int {MIN}..{MAX}, default {DEFAULT}), formatter {F_SITE:#x} (after its push) -> {va + of:#x} "
               f"({', '.join(NAMES)}); label {LABEL_VA:#x}; Ins/Outs page 3 knob 5")
    return va, ol, of


def verify(im, va, ol, of):
    code = build()[0]
    assert im.rd(va, len(code)) == code
    for site, b in site_patches(va + ol, va + of).items():
        assert im.rd(site, len(b)) == b
