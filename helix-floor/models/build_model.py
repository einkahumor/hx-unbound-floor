#!/usr/bin/env python3
"""The Floor's builder for the Helix Rack and LT: its stages run as they are, their stock addresses read through a table.

  build_model.py MODEL.hxf --mix none -o OUT.hxf [--tag T]     a build (MODEL.hxf: Line 6's own 3.80.0 file of the Rack or LT)
  build_model.py --table FLOOR.hxf MODEL.hxf                   makes models/<model>.json again (needs both stock files)

The sources name stock places as Floor addresses. While a stage's source is compiled here, every whole number that is one
becomes the model's (models/<model>.json, made by relink.py; `by_hand` holds the ones it does not answer, each with its
reason), and every hex text that holds the Floor's stock bytes of a place becomes the model's bytes of the same shape. So the
checks of stock bytes stay checks. A number without an answer becomes one no segment has: the first use stops the build.

The prebuilt modules (m4/*.bin) and machine code in the sources get the same exchange: in the words their code loads
(`ldr rX, [pc, #]`), in movw / movt pairs, and in aligned words that their source names. What each file gets is in the table.

The table has addresses, lengths and the few bytes the builder's sources already have; no code of Line 6's.
OFFLINE ONLY so far: no build made here has run on a unit (docs/MODELS_PORT.md).
"""
import ast
import builtins
import collections
import hashlib
import importlib.machinery
import io
import json
import os
import re
import runpy
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.realpath(os.path.join(HERE, "..", ".."))
FLOOR = os.path.join(TOP, "helix-floor", "floor")
M4 = os.path.join(FLOOR, "m4")
FLOOR_MD5 = "805caa03e8a30fd6ff7892f32ed5a9f4"
MODELS = {"4ef2fdf2e5a45e80ccf3ccdf23cf017d": "rack", "7505704bd858864e38147e776b3cb7b2": "lt"}
CODE_TEXT = 128                              # hex digits: a longer text is machine code of ours, if it isn't stock's
_open = builtins.open
NOWHERE = 0x7E000000                         # + the place in the table's `unknown`: an address no segment has
HEX = re.compile(r"(?:[0-9a-fA-F]{2}){4,}")
ADDR = ((0x10000000, 0x10100000), (0x20000000, 0x20080000), (0x28000000, 0x2A000000))


def is_addr(v):
    return type(v) is int and any(lo <= v < hi for lo, hi in ADDR)


DSP_FILES = ("stage_slots.py", "stage_slots2.py", "stage_model.py", "stage_kernel.py", "nam_floor.py", "nam_floor2.py",
             "nam_floor3.py", "nam_floor4.py", "nam_floor5.py")
KEY_FILES = ("input_tap.py", "key_tap.py", "key_listen.py", "key_listen_out.py", "stage_sidechain.py")     # the key blocks' DSP side
# Numbers of the DSP side that no instruction loads: a fixed distance from one that does (or from the static data's end).
DSP_FROM = {0x9B6B1: (0x9BA5F, "heap a's end - 0x3ae (a normal slot's DM)"), 0xE6624: (0xE674A, "heap b's end - 0x126"),
            0x2B0201: (0x2AF982, "slot 1's top word: the 128 flags + 0x87f"), 0xE729A: ("data end", "the end of Block 3's data"),
            0x30DAC0: ("code end", "behind the DSP code in DDR2 (Heap 6's new place)"),
            0x325E00: ("code end", "behind Heap 6's new place")}
CODE_END = 0x30DAC0                          # where the Floor's DSP code in DDR2 ends; the Rack's is longer (0x30dc32): there Heap 6 on
#                                              the Floor's place wiped 370 words of it, and the Rack hung at the start (2026-12-30)
CACHE, CACHE_AT = 0xEE64FC, (0x12E2FFC, 0x12E64FB, 0x12E64FC)      # a DSP's resource cache; AFB's reserve in it

# Places relink.py leaves open, each with the way to them that was read in the disassembly: ("literal", the Floor's place of the
# word that holds it (or it - more), more), ("from", an address that is found, more), ("call", bytes around it): a bl's own
# place, ("case", the Floor's place of a tbb / tbh table, k): its k-th target,
# ("pool", an ldr): the place of the word it reads, ("same", why): no address at all.
HAND = {0x2815C1AC: ("literal", 0x1000E2C8, 0), 0x28166654: ("literal", 0x1000E2CC, 0), 0x28166658: ("literal", 0x1000E2CC, 4),
        0x284E03E4: ("literal", 0x2813C53C, 0x24), 0x28267E5E: ("same", "the model blobs' magic number"),
        0x2814EA34: ("from", 0x2814EA2C, 8), 0x28090308: ("call", 0x200), 0x281F2030: ("literal", 0x281060F8, 8),
        0x28115982: ("call", 0x200), 0x28093292: ("call", 0x200), 0x280C3210: ("case", 0x280C320A, 5), 0x280C32EA: ("case", 0x280C320A, 2),
        0x281973C9: ("from", 0x281973AC, 0x1D), 0x285B9710: ("from", 0x285A3F50, 0x157C0),      # a widget's flag; line 55 of the picture
        0x281F2034: ("literal", 0x281060F8, 12),                              # (only the tests': the cursor's row, behind its place)
        0x28115980: ("from", 0x28115982, -2),
        0x281C98C4: ("from", 0x281C927C, 20 * 0x50 + 8),                      # the editor's command 0x50: its check (m4/live_bulk.s)
        0x280B075E: ("case", 0x280B0414, 0), 0x280B06C4: ("case", 0x280B0414, 2), 0x280AC354: ("pool", 0x280AC1F0)}
# The same for one model, where it differs from the Floor in more than addresses.
# Key Listen Output's knob: the LT's Ins/Outs pages are others. The block picker's press closes it: the LT sets no r0 before the
# call the Floor gives 0, so its place is the call. The foot switches' loop waits in one place, the Floor's in two.
HAND_OF = {"lt": {0x280C3E4C: ("from", 0x280C3E2C, 22), 0x280CB676: ("from", 0x280CB3B8, 0x2BE),
                  0x280A1F95: ("behind", 0x280A1E59, 0x200), 0x280A1FFF: ("behind", 0x280A1E59, 0x200),
                  0x280937B4: ("at", 0x28093FCC, "the literal with the knob panel's node where the screens register")},
           "rack": {0x280937B4: ("pool", 0x2809365C), 0x10090000: ("at", 0x10090000, "free there too (test_unbound_info.py's bytes)")}}


NAMES = {"lt": {f"HD2_AppDSP{k}": f"HelixLT_AppDSP{k}" for k in (0, 1)}}     # the DSP programs' models, by another name
NO_ADDRESS = {0x10032E2E: "browse.bin: a text's first bytes", 0x20010E4F: "look_panel_far*.bin: a picture's bytes",
              0x28100000: "look_boot.c: the range the view's node lies in"}


DATA = 0x28156D20                             # the Floor's image ends here: data from here on (before it: routines and constants)
AUDIO = (0x20000000, 0x20010000)              # the audio core's program and memory: the same program but for the unit's letter


# What a module does otherwise on a model: {model: ((module, how its name starts; its bytes; the bytes there), ..)}.
# LT: Home is the stock's way between its two home views (Edit and Play), so Focus View, which takes that key, is Off until it is
# switched on (pictures_settings.FOCUS_DEFAULT). A field at 0 is a setting's default, so the bit now says On:
#   fe_focus: subs r1, #PICTURES_OFF; clz r1, r1; lsrs r1, r1, #5 (1 where the bit is set) -> subs; it ne; movne r1, #1; nop
#   the first-time question (look_ask.h ANSWER_SET, word 62's bit 12): both answers leave Focus View Off
#   Look A's start (look_boot.c redraw): Home twice with Focus View Off too (to Play view and back), not the joystick and Home
OTHER = {"lt": (("focus_emmc.bin", "1539b1fa81f14909", "153918bf012100bf"),
                ("look_boot_", "3e000000001000000010000000000000", "3e000000001000000000000000000000"),
                ("look_boot_", "4007c0f20a083cd4", "4007c0f20a0800bf"))}
STOCK_END = 0x29822B44                      # the Floor's: the first byte of SDRAM that no stock code names; ours from 0x29830000
FRAMES = (0x285A3F50, 0xBB800)              # the two screen buffers, side by side: the first one's start, the bytes of one
PLACE = {"title_row.bin": 0x28030000}        # where a module lies that branches to the stock code (title_row.HOME)
LOOK = (0x1008CD00, 0x10092000)               # Look A's part of the local SRAM, and the 4 KB after it


STUBS = (bytes.fromhex("5ff800f0"), bytes.fromhex("dff800f0"))


def ours(path):
    p = os.path.realpath(path)
    return p.startswith(TOP + os.sep) and "site-packages" not in p and not p.startswith(HERE + os.sep)


def mov16(h, i):
    return (h[i] & 15) << 12 | (h[i] >> 10 & 1) << 11 | (h[i + 1] >> 12 & 7) << 8 | h[i + 1] & 255


def places(code):
    """[(kind, offset, offset of the movt or None, value)] of the addresses Thumb code may hold: "word" aligned words that an
    ldr literal reads, "data" the other aligned words, "mov" movw / movt pairs of one register (also a movw whose movt is where
    the next jump goes), "half" a movt with an address's upper half and no movw before it. Read instruction by instruction, past the literal pools: the second half of a long
    instruction is never taken for an ldr."""
    h, out, read, last = struct.unpack(f"<{len(code) // 2}H", code[:len(code) & ~1]), [], set(), {}
    i = 0

    def jump(t):
        if 0 <= t < len(h) - 1 and h[t] & 0xFBF0 == 0xF2C0 and not h[t + 1] & 0x8000 and h[t + 1] >> 8 & 15 in last:
            k = last[h[t + 1] >> 8 & 15]
            if i - k <= 8:
                out.append(("mov", 2 * k, 2 * t, mov16(h, t) << 16 | mov16(h, k)))
    while i < len(h):
        x = h[i]
        if 2 * i in read:
            i += 2
            continue
        if x & 0xF800 == 0xE000:
            jump(i + 2 + ((x & 0x7FF ^ 0x400) - 0x400))
        elif x & 0xF000 == 0xD000 and x & 0xF00 < 0xE00:
            jump(i + 2 + ((x & 0xFF ^ 0x80) - 0x80))
        if x & 0xF800 == 0x4800:
            read.add((2 * i + 4 & ~3) + 4 * (x & 255))
        elif x >= 0xE800 and i + 1 < len(h):
            y = h[i + 1]
            if x in (0xF8DF, 0xF85F):
                read.add((2 * i + 4 & ~3) + (y & 0xFFF) * (1 if x == 0xF8DF else -1))
            elif x & 0xFBF0 == 0xF240 and not y & 0x8000:
                last[y >> 8 & 15] = i
            elif x & 0xFBF0 == 0xF2C0 and not y & 0x8000:
                k, hi = last.pop(y >> 8 & 15, None), mov16(h, i) << 16
                if k is not None and i - k <= 64:
                    out.append(("mov", 2 * k, 2 * i, hi | mov16(h, k)))
                elif is_addr(hi):
                    out.append(("half", 2 * i, None, hi))
            elif x & 0xFFF0 == 0xE8D0 and y & 0xFFE0 == 0xF000:              # tbb / tbh: its table ends at the nearest target
                at, end, wide = 2 * i + 4, len(code), 1 + (y >> 4 & 1)
                while at < end:
                    end = min(end, 2 * i + 4 + 2 * int.from_bytes(code[at:at + wide], "little"))
                    at += wide
                i = (at + 1) // 2 - 2
            i += 1
        i += 1
    out += [("word" if o in read else "data", o, None, struct.unpack_from("<I", code, o)[0]) for o in range(0, len(code) - 3, 4)]
    return out


def rebranch(code, at, by):
    """The branch at `at` (b.w, bl or b<cond>.w) reaching `by` bytes further."""
    h, g = struct.unpack_from("<2H", code, at)
    s, j1, j2 = h >> 10 & 1, g >> 13 & 1, g >> 11 & 1
    if g & 0x9000 != 0x8000:                                                 # b.w, bl
        off = s << 24 | (j1 ^ s ^ 1) << 23 | (j2 ^ s ^ 1) << 22 | (h & 0x3FF) << 12 | (g & 0x7FF) << 1
        off += by - (s << 25)
        b = branch_w(0, off + 4)
        return struct.pack("<2H", struct.unpack("<H", b[:2])[0], struct.unpack("<H", b[2:])[0] | g & 0x4000)
    off = (s << 20 | j2 << 19 | j1 << 18 | (h & 0x3F) << 12 | (g & 0x7FF) << 1) - (s << 21) + by
    assert -1 << 20 <= off < 1 << 20, f"{at:#x}: too far for a branch with a condition"
    return struct.pack("<2H", h & 0xFBC0 | (off >> 20 & 1) << 10 | off >> 12 & 0x3F,
                       g & 0xD000 | (off >> 18 & 1) << 13 | (off >> 19 & 1) << 11 | off >> 1 & 0x7FF)


def exchange(code, changes, made={}, leaves={}, adds={}):
    """code with {offset: [old, new]} (an offset "a/b" is a movw / movt pair), and made: {offset: [old, new, the instruction]} of
    the `add.w rd, rn, #n` that make a routine's address from another's (derived.py): those load it behind the module's end. Two movw may share a movt, one of them with a jump
    to it (`movw; b movt`): where the two then differ in it, that one gets a movt of its own behind the module's end.
    adds: {offset: the instruction} of the `orr` and `bfi` that add to an address (derived.bits()): the additions they stand for."""
    b, done, own = bytearray(code), {}, []

    def put(o, was, v):
        h = struct.unpack_from("<2H", code, o)
        assert mov16(h, 0) == was, f"{o:#x}: another module than the table's"
        return struct.pack("<2H", h[0] & 0xFBF0 | v >> 12 | (v >> 11 & 1) << 10, h[1] & 0x8F00 | (v >> 8 & 7) << 12 | v & 255)
    pairs = [(*(int(x, 16) for x in at.split("/")), int(old, 16), int(new, 16)) for at, (old, new) in changes.items() if "/" in at]
    for lo, hi, old, new in sorted(pairs, key=lambda x: x[0] + 4 != x[1]):               # (the movw right before its movt first)
        if done.setdefault(hi, new >> 16) == new >> 16:
            b[lo:lo + 4], b[hi:hi + 4] = put(lo, old & 0xFFFF, new & 0xFFFF), put(hi, old >> 16, new >> 16)
        else:
            own.append((lo, hi, old, new))
    # a pair that is not in `changes` (the same address on both) must not lose its movt either
    kept = {hi: v >> 16 for k, lo, hi, v in places(code) if k == "mov" and f"{lo:#x}/{hi:#x}" not in changes} if done else {}
    for hi, v in kept.items():
        assert done.get(hi, v) == v, f"{hi:#x}: one movt for an address that stays and one that moves"
    for lo, hi, old, new in own:
        jump = struct.unpack_from("<H", code, lo + 4)[0]
        assert jump & 0xF800 == 0xE000 and lo + 8 + (((jump & 0x7FF) ^ 0x400) - 0x400) * 2 == hi, f"{lo:#x}: a movw that shares a movt without a jump to it"
        b += bytes(-len(b) % 4)
        at = len(b)
        b[lo:lo + 4] = branch_w(lo, at)
        b += put(lo, old & 0xFFFF, new & 0xFFFF) + put(hi, old >> 16, new >> 16) + branch_w(at + 8, hi + 4)
    for at, (_, new, _) in made.items():
        o, v = int(at, 16), int(new, 16)
        h = struct.unpack_from("<2H", code, o)
        assert h[0] & 0xFBF0 in (0xF100, 0xF1A0, 0xF200, 0xF2A0) and not h[1] & 0x8000, f"{at}: not an add or sub of a number"
        rd, back = h[1] >> 8 & 15, len(b) + -len(b) % 4
        assert rd < 13, f"{at}: into r{rd}"
        b += bytes(-len(b) % 4)
        b[o:o + 4] = branch_w(o, back)
        b += b"".join(struct.pack("<2H", op | x >> 12 | (x >> 11 & 1) << 10, (x >> 8 & 7) << 12 | rd << 8 | x & 255)
                      for op, x in ((0xF240, v & 0xFFFF), (0xF2C0, v >> 16))) + branch_w(back + 8, o + 4)
    for at in adds:
        o = int(at, 16)
        h = struct.unpack_from("<2H", code, o)
        if h[0] & 0xFFC0 == 0x4300:                                          # orrs rd, rm -> adds rd, rd, rm
            b[o:o + 2] = struct.pack("<H", 0x1800 | (h[0] >> 3 & 7) << 6 | (h[0] & 7) << 3 | h[0] & 7)
        elif (h[0] & 0xFFE0 == 0xEA40 or h[0] & 0xFBE0 == 0xF040 and not h[1] & 0x8000) and h[0] & 15 < 13 and h[1] >> 8 & 15 < 13:
            b[o:o + 2] = struct.pack("<H", h[0] + 0xC0)                      # orr.w -> add.w: the rest is written alike
        else:                                                                # bfi rd, rn, #lsb, #wide: rd + (rn's bits << lsb)
            assert h[0] & 0xFFF0 == 0xF360 and h[0] & 15 < 13 and h[1] >> 8 & 15 < 13, f"{at}: not an orr or a bfi"
            rn, rd, lsb = h[0] & 15, h[1] >> 8 & 15, (h[1] >> 12 & 7) << 2 | h[1] >> 6 & 3
            t = next(r for r in range(8) if r not in (rn, rd))
            b += bytes(-len(b) % 4)
            back = len(b)
            b[o:o + 4] = branch_w(o, back)
            b += struct.pack("<6H", 0xB400 | 1 << t, 0xF3C0 | rn, t << 8 | (h[1] & 31) - lsb, 0xEB00 | rd,       # push, ubfx, add.w, pop
                             (lsb >> 2) << 12 | rd << 8 | (lsb & 3) << 6 | t, 0xBC00 | 1 << t) + branch_w(back + 12, o + 4)
    for at, (old, new) in changes.items():
        if "/" not in at:
            assert struct.unpack_from("<I", code, int(at, 16))[0] == int(old, 16), f"{at}: another module than the table's"
            struct.pack_into("<I", b, int(at, 16), int(new, 16))
    for at, (old, new) in leaves.items():                                    # (branches to the stock code: its place there)
        o = int(at, 16)
        b[o:o + 4] = rebranch(code, o, int(new, 16) - int(old, 16))
    if len(b) > len(code) and code[-4:] == code[:4]:                         # the browsing module ends with its mark: again
        b += bytes(-len(b) % 4) + code[-4:]
    return bytes(b)


def branch_w(at, to):
    """b.w at `at` to `to`."""
    off = to - at - 4
    s, i1, i2 = off >> 24 & 1, off >> 23 & 1, off >> 22 & 1
    return struct.pack("<2H", 0xF000 | s << 10 | off >> 12 & 0x3FF, 0x9000 | (1 ^ i1 ^ s) << 13 | (1 ^ i2 ^ s) << 11 | off >> 1 & 0x7FF)


class Table:
    def __init__(self, name):
        d = json.load(open(os.path.join(HERE, name + ".json"), encoding="utf-8"))
        self.name, self.md5, self.d = name, d["stock_md5"], d
        self.at = {int(k, 16): int(v, 16) for k, v in d["found"].items()}
        self.at.update({int(k, 16): int(v[0], 16) for k, v in d["by_hand"].items()})
        self.at.update({int(k, 16): NOWHERE + i for i, k in enumerate(d["unknown"])})
        self.text = dict(d["stock_bytes"])
        self.numbers, self.kept = d.get("numbers", {}), {int(x, 16) for x in d["same"]}
        self.code, self.md5s = d.get("code", {}), {}

    def module(self, name, code, strict=True):
        c = self.code.get(name)
        assert c is None or c["sha"] == hashlib.sha256(code).hexdigest()[:16], f"{name} is newer than models/{self.name}.json"
        assert not (strict and c and c["unknown"]), f"{name} names addresses not known on the {self.name}: {', '.join(c['unknown'][:8])}"
        out = exchange(code, c["at"], c.get("made", {}), c.get("leaves", {}), c.get("adds", {})) if c else code
        for start, old, new in OTHER.get(self.name, ()):
            if name.startswith(start):
                old, new = bytes.fromhex(old), bytes.fromhex(new)
                assert out.count(old) == 1 and len(old) == len(new), f"{name}: not what OTHER knows"
                out = out.replace(old, new)
        return out

    def number(self, v):
        """An address (or a segment's length) anywhere: the model's."""
        new = self.numbers.get(f"{v:#x}")
        if new or not is_addr(v):
            return int(new[0], 0) if new else v
        if v not in self.at and v not in self.kept:
            raise SystemExit(f"{v:#x}: an address that models/{self.name}.json does not have (make the table again)")
        return self.at.get(v, v)

    def symbols(self, text):
        """A module's JSON: its addresses, and the MD5s of the modules as they are read here."""
        for f in os.listdir(M4) if not self.md5s else ():
            if f.endswith(".bin"):
                b = _open(os.path.join(M4, f), "rb").read()
                try:
                    self.md5s[hashlib.md5(b).hexdigest()] = hashlib.md5(self.module(f, b, False)).hexdigest()
                except AssertionError:                                       # (a module no build of this model can use)
                    continue
        text = re.sub(r'"([0-9a-f]{32})"', lambda x: f'"{self.md5s.get(x[1], x[1])}"', text)
        return re.sub(r'"(0x[0-9a-fA-F]{8})"', lambda x: f'"{self.number(int(x[1], 16)):#x}"', text)

    def tree(self, source, path):
        t, me, base = ast.parse(source, path), self, os.path.basename(path)
        names = NAMES.get(self.name, {})

        for v, n in pairs(t):
            key = f"{base}@{v:#x}:{n.value.lower()}"
            if key in self.text:
                n.value, n.done = self.text[key], True          # (one model's text may be the Floor's of another place)

        class Swap(ast.NodeTransformer):
            def visit_Constant(self, n):
                v = n.value
                if getattr(n, "done", False):
                    return n
                if type(v) is int:
                    new = me.numbers.get(f"{base}:{v:#x}")
                    new = int(new[0], 0) if new else me.number(v)
                elif v in names:
                    new = names[v]
                elif type(v) is str:
                    new = me.text.get(f"{base}:{v.lower()}") or me.text.get(v.lower(), v)
                    if new is v and len(v) >= CODE_TEXT and HEX.fullmatch(v):
                        new = me.module("text " + hashlib.sha256(bytes.fromhex(v)).hexdigest()[:16], bytes.fromhex(v)).hex()
                else:
                    return n
                return n if new == v else ast.copy_location(ast.Constant(new), n)
        return Swap().visit(t)


def install(table, strict=True):
    """From here on every source of the repository is compiled through the table (imports, and scripts run by runpy)."""
    loader = importlib.machinery.SourceFileLoader
    get_code, run_path = loader.get_code, runpy.run_path

    def code(self, name):
        path = self.get_filename(name)
        if not ours(path):
            return get_code(self, name)
        return compile(table.tree(self.get_data(path), path), path, "exec", dont_inherit=True)

    def run(path, init_globals=None, run_name=None):
        if not ours(path):
            return run_path(path, init_globals, run_name)
        c = compile(table.tree(open(path, "rb").read(), path), path, "exec", dont_inherit=True)
        m = type(sys)(run_name)
        m.__dict__.update(init_globals or {}, __file__=path, __builtins__=__builtins__)
        held, sys.modules[run_name] = sys.modules.get(run_name), m
        try:
            exec(c, m.__dict__)
        finally:
            if held is not None:
                sys.modules[run_name] = held
        return m.__dict__
    real_open = _open

    def opened(file, mode="r", *a, **k):
        name = os.path.basename(str(file))
        mine = os.path.join(HERE, f"{table.name}_{name}")
        if name == "dsp_opt_floor.json" and "r" in mode:
            return real_open(mine, mode, *a, **k)
        if mode == "rb" and name.endswith(".bin") and os.path.dirname(os.path.realpath(str(file))) == M4:
            with real_open(file, "rb") as f:
                return io.BytesIO(table.module(name, f.read(), strict))
        if "r" in mode and "b" not in mode and name.endswith(".json") and os.path.dirname(os.path.realpath(str(file))) == M4:
            with real_open(file, encoding="utf-8") as f:
                return io.StringIO(table.symbols(f.read()))
        return real_open(file, mode, *a, **k)
    was = loader.get_code, runpy.run_path, builtins.open
    loader.get_code, runpy.run_path, builtins.open = code, run, opened

    def undo():
        """The page builds the next file in the same Python."""
        loader.get_code, runpy.run_path, builtins.open = was
        os.environ.pop("HELIX_MODEL", None)
        for n, m in list(sys.modules.items()):
            if ours(str(getattr(m, "__file__", "") or "")):
                del sys.modules[n]
    return undo


def sources():
    """{file: tree} of every source the builder may load, with the tests that can run on a build (--run) and the files those load."""
    out = {}
    for folder in (FLOOR, os.path.join(FLOOR, "auto"), os.path.join(TOP, "tools"), os.path.join(TOP, "tools", "sharc")):
        for f in sorted(os.listdir(folder)):
            if f.endswith(".py"):
                out[os.path.join(folder, f)] = ast.parse(open(os.path.join(folder, f), encoding="utf-8").read())
    return out


def dsp_numbers(floor, model):
    """{"file:number": [the model's, why]} for the DSP constants in DSP_FILES that differ, and the numbers left open."""
    import relink
    d = relink.Dsp(floor, model)
    rows = {}
    for prim in (0x128, 0x822):
        at = d.registry(prim)
        assert None not in at, f"primitive {prim:#x} has no row"
        rows[at[0]] = (at[1], f"primitive {prim:#x}'s registry row")
        for k in range(1, 7):
            rows[d.F[1][at[0] + k]] = (d.M[1][at[1] + k], f"primitive {prim:#x}'s row, word {k}")
    out, open_ = {}, {}
    base = d.number(CACHE).at
    if base != CACHE:                        # places in a DSP's resource cache, in any file: they move with its start
        out.update({f"{v:#x}": [f"{v + base - CACHE:#x}", "in the resource cache"] for v in CACHE_AT})
    for f in DSP_FILES:
        for n in ast.walk(ast.parse(open(os.path.join(FLOOR, f), encoding="utf-8").read())):
            v = n.value if isinstance(n, ast.Constant) else None
            if type(v) is not int or not 0x8C000 <= v < 0x2000000 or 0x600000 <= v < 0x601000:
                continue
            r = d.number(v)
            if v in DSP_FROM:
                base, why = DSP_FROM[v]
                if base == "code end":                                       # (from the next 64 words on)
                    old, new = (x + 0x3F & ~0x3F for x in d.code_ends())
                    assert old == CODE_END, f"the Floor's DSP code in DDR2 ends at {old:#x}"
                else:
                    old, new = d.ends() if base == "data end" else (base, d.number(base).at)
                assert base != "data end" or old == v, f"{v:#x} is not the data's end ({old:#x})"
                w = v + new - old
            elif v in rows and f == "stage_kernel.py":
                w, why = rows[v]
            elif r:
                w, why = r.at, f"loaded at {r.n} places"
            else:
                open_[f"{f}:{v:#x}"] = n.lineno
                continue
            if w != v:
                out[f"{f}:{v:#x}"] = [f"{w:#x}", why]
    for f in KEY_FILES:
        c = {n.value: n.lineno for n in ast.walk(ast.parse(open(os.path.join(FLOOR, f), encoding="utf-8").read()))
             if isinstance(n, ast.Constant) and type(n.value) is int}
        for v, line in c.items():
            got = dsp_place(d, v)
            if got is None:
                open_[f"{f}:{v:#x}"] = line
            elif got[0] != v:
                out[f"{f}:{v:#x}"] = [f"{got[0]:#x}", got[1]]
        ends = sorted({v for v in c if 0x8C000 <= v < 0xA0000})              # CRC-32 of the stock instructions lo..hi - 1
        for lo in ends:
            for hi in [x for x in ends if lo < x <= lo + 0x100] + [lo + 24]:
                crc = zlib.crc32(code48(d.F[0], lo, hi) or b"")
                if crc in c and code48(d.F[0], lo, hi):
                    to = dsp_place(d, lo)[0]
                    out[f"{f}:{crc:#x}"] = [f"{zlib.crc32(code48(d.M[0], to, to + hi - lo)):#x}", f"the instructions {to:#x}..{to + hi - lo:#x}"]
    return out, open_


def code48(program, lo, hi):
    """The 48-bit instructions at the PM addresses lo..hi - 1, 6 bytes each, or None."""
    import relink
    p = [program.get(relink.dsp_opt_port.pm_parcel(a) + k) for a in range(lo, hi) for k in range(3)]
    return None if None in p else struct.pack(f"<{len(p)}H", *p)


def dsp_place(d, v):
    """-> (the model's, how) for a DSP address the key files name; (v, ..) for a number that is none; None if it is not known."""
    if 0x200000 <= v < 0x200A00:
        k = v & 7
        to = d.registry(d.F[1].get(v - k))[1] if v - k in d.F[1] else None
        return (v, "the first row") if v == 0x200000 else to and (to + k, "the same primitive's row")
    if 0x8C000 <= v < 0xA0000 or 0x601000 <= v < 0x680000:
        words = {d.M[1].get(d.registry(d.F[1][a])[1] + k) for a in range(0x200000, 0x200A00, 8) for k in range(1, 7)
                 if d.F[1].get(a + k) == v and d.registry(d.F[1][a])[1]}
        if len(words) == 1:
            return words.pop(), "a word of a primitive's row"
        import relink
        to = d(relink.dsp_opt_port.pm_parcel(v)) if v < 0xA0000 else d(v)
        return None if words or to is None else (to if v > 0xA0000 else v + (to - relink.dsp_opt_port.pm_parcel(v)) // 3, "where the code around it went")
    if 0xB0000 <= v < 0xF0000:
        to = d.word(v)
        return to and (to.at, f"named at {to.n} places")
    return v, "no address"


_numbers = {}


def value(n, names, others):
    """The number of a constant, a name, `module.NAME` or a sum of them, or None."""
    if isinstance(n, ast.Constant):
        return n.value if type(n.value) is int else None
    if isinstance(n, ast.Name):
        return names.get(n.id)
    if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in others:
        return numbers_of(others[n.value.id]).get(n.attr)
    if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub)):
        a, b = value(n.left, names, others), value(n.right, names, others)
        return None if a is None or b is None else a + b if isinstance(n.op, ast.Add) else a - b
    return None


def numbers_in(tree):
    """({name: number}, {alias: module}) that a source's top level gives."""
    names, others = {}, {a.asname or a.name: a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    for n in getattr(tree, "body", ()):
        for t in n.targets if isinstance(n, ast.Assign) else ():
            both = zip(t.elts, n.value.elts) if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) else [(t, n.value)]
            for x, y in both:
                v = value(y, names, others) if isinstance(x, ast.Name) else None
                if v is not None:
                    names[x.id] = v
    return names, others


def numbers_of(module):
    """{name: number} of a module of the builder, at the Floor's addresses."""
    if module not in _numbers:
        _numbers[module] = {}
        path = os.path.join(FLOOR, module + ".py")
        if os.path.exists(path):
            with _open(path, encoding="utf-8") as f:
                _numbers[module] = numbers_in(ast.parse(f.read()))[0]
    return _numbers[module]


def pairs(tree):
    """[(address, the hex text's node)] of `address: bytes.fromhex("..")` and `(address, "..", ..)`: short texts too. The address
    may be a name or a sum (value)."""
    out, (names, others) = [], numbers_in(tree)
    for n in ast.walk(tree):
        two = zip(n.keys, n.values) if isinstance(n, ast.Dict) else [n.elts[:2]] if isinstance(n, ast.Tuple) and len(n.elts) > 1 else ()
        for k, v in two:
            texts = [c for c in ast.walk(v) if isinstance(c, ast.Constant) and type(c.value) is str] if v else []
            at = value(k, names, others) if k else None
            if is_addr(at) and len(texts) == 1 and re.fullmatch("(?:[0-9a-fA-F]{2})+", texts[0].value):
                out.append((at, texts[0]))
    return out


def dsp_rewrites(floor, model, name):
    """floor/<name> (dsp_opt_port's groups at the Floor's Entry 2 addresses) at the model's. A group's stock range must be the
    same code at one distance; the operands that differ there (data addresses) are the only values translated in the rewrite,
    and dsp_opt_port.jump_faults reads every jump of the result."""
    import relink
    port, d = json.load(open(os.path.join(FLOOR, name), encoding="utf-8")), relink.Dsp(floor, model)
    F, M, moved, groups = d.F[0], d.M[0], {}, []
    for g in port["groups"]:
        a, b = d(g["first"]), d(g["end"] - 1)
        assert a is not None and b is not None and b - a == g["end"] - 1 - g["first"], f"{g['name']}: not one stretch"
        for p in range(g["first"], g["end"]):
            v, w = F[p], M[p + a - g["first"]]
            if v != w:
                assert v >= 0x3000 and abs(v - w) <= 0x40 and moved.setdefault(v, w) == w, f"{g['name']}: {v:#x} -> {w:#x}"
        groups.append((g, a - g["first"]))
    out = []
    for g, off in groups:
        s, new = dict(g["set"]), []
        still = {F[p] for p in range(g["first"], g["end"]) if F[p] == M[p + off]}
        for p, v in g["set"]:
            near = {s.get(p + k, F.get(p + k)) for k in (-1, 1)}
            t = relink.dsp_opt_port.word_jump(v, s.get(p + 1, F.get(p + 1)), s.get(p + 2, F.get(p + 2))) if off else None
            if t and t >= 0x80000 and g["first"] <= relink.dsp_opt_port.pm_parcel(t) < g["end"]:
                assert off % 3 == 0 and (t + off // 3) >> 16 == t >> 16, f"{g['name']}: the jump at {p:#x} does not move in one parcel"
                new.append([p + off, v + off // 3])                          # a jump inside the routine itself moves with it
                continue
            if v in moved and near & {0x9, 0xE}:
                v = moved[v]
            else:
                assert v not in moved or v in still, f"{g['name']}: {v:#x} at {p:#x} may be an address"
                assert not (near & {0x9, 0xE} and 0x3000 <= v and any(abs(v - k) <= 0x10 for k in moved)), \
                    f"{g['name']}: {v:#x} at {p:#x} is near a moved address"
            new.append([p + off, v])
        stock = [M[p + off] for p in range(g["first"], g["end"])]
        out.append(dict(g, first=g["first"] + off, end=g["end"] + off, offset=g["offset"] + off, set=new,
                        stock_sha256=relink.dsp_opt_port.sha(stock)))
    port = dict(port, groups=out)
    e2 = relink.pa.l6ia.swap32(relink.pa.get_entry_swapped(relink.pa.load_l6ia_from_any(model)[0], 2))
    faults = relink.dsp_opt_port.jump_faults(port, e2)
    assert not faults, faults[:4]
    return port, {f"{k:#x}": f"{v:#x}" for k, v in sorted(moved.items())}


def segment_numbers(m):
    """{number: [the model's, why]}: segment starts, lengths and ends, and the end of the unused DSP program copy."""
    out, sm = {}, sys.modules["relink"].sm
    for (a, b), (c, d) in zip(m.F.segs, m.M.segs):
        for v, w, why in ((a, c, "start"), (len(b), len(d), "length"), (a + len(b), c + len(d), "end")):
            if v != w and v >= 0x10000:
                out[f"{v:#x}"] = [f"{w:#x}", f"the {why} of the segment at {a:#x}"]
    out[f"{sm.E2_COPY[1]:#x}"] = [f"{sm.E2_COPY[0] + m.M.e2_len:#x}", "the end of the unused DSP program copy"]
    return out


def same_but_literals(m, lo, hi, at):
    """Is the model's code at `at` the Floor's lo..hi but for branches out of it and literals the map knows?"""
    from capstone import CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB, Cs
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
    md.skipdata = True
    a, b = m.F.rd(lo, hi - lo), m.M.rd(at, hi - lo)
    code = [list(md.disasm(x, v)) for x, v in ((a, lo), (b, at))]
    ends = [next((i.address - v for i in reversed(c) if i.mnemonic in ("b", "bx", "pop", "pop.w", "ldm.w")), 0) + 2
            for c, v in zip(code, (lo, at))]                                 # the last way out: literals behind it
    if len(code[0]) != len(code[1]) or ends[0] != ends[1]:
        return False
    for x, y in zip(*code):
        if x.address - lo >= ends[0]:
            break
        if x.mnemonic != y.mnemonic or x.size != y.size:
            return False
        if x.op_str != y.op_str and not (x.mnemonic[0] in "bc" and "#0x" in x.op_str):
            return False
        if x.op_str != y.op_str:
            u, w = (int(i.op_str.rsplit("#", 1)[1], 16) for i in (x, y))
            if lo <= u < hi and u - lo != w - at or not lo <= u < hi and m(u | 1) and (m(u | 1).at | 1) != w | 1:
                return False
    for k in range((ends[0] + 3) & ~3, (hi - lo) & ~3, 4):
        u, w = (int.from_bytes(c[k:k + 4], "little") for c in (a, b))
        if u != w and not (m(u) and m(u).at == w):
            return False
    return True


def checksums(m, trees):
    """{MD5 text of the Floor's bytes lo..hi: the model's} for the pairs lo, hi of numbers in one source."""
    out, unknown, homes = {}, {}, set()
    for tree in trees.values():
        homes |= {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and is_addr(n.value)
                  and 0x28000000 <= n.value <= 0x2807BDC0 and not n.value & 0xFF}
    for file, tree in trees.items():
        c = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
        texts = {v for v in c if type(v) is str and re.fullmatch("[0-9a-f]{32}", v)}
        nums = sorted({v for v in c if is_addr(v) and v < STOCK_END} | homes) if texts else ()
        for lo in nums if texts else ():
            for hi in nums:
                b = m.F.rd(lo, hi - lo) if lo < hi <= lo + 0x80000 else None
                t = hashlib.md5(b).hexdigest() if b and len(b) == hi - lo else None
                if t in texts:
                    same = 0x28000000 <= lo and hi <= 0x2807BDC0              # (a home in the copy: the same place)
                    x, y = (lo, hi) if same else (m(lo) and m(lo).at, m(hi) and m(hi).at)
                    if hi == 0x2807BDC0:
                        y = 0x28000000 + m.M.e2_len
                    if x and y:
                        out[t] = hashlib.md5(m.M.rd(x, y - x)).hexdigest()
        for n in range(16, 512, 16) if texts else ():                        # the last bytes of the unused DSP program copy
            t = hashlib.md5(m.F.rd(0x2807BDC0 - n, n)).hexdigest()
            if t in texts:
                out[t] = hashlib.md5(m.M.rd(0x28000000 + m.M.e2_len - n, n)).hexdigest()
        for n in ast.walk(tree):                                             # (address, (length, SHA-256), ..): code of one shape
            if isinstance(n, ast.Tuple) and len(n.elts) > 1 and isinstance(n.elts[1], ast.Tuple) and len(n.elts[1].elts) == 2:
                v, size, sha = (getattr(x, "value", None) for x in (n.elts[0], *n.elts[1].elts))
                if is_addr(v) and type(size) is int and type(sha) is str and len(sha) == 64 and m(v | 1):
                    assert hashlib.sha256(m.F.rd(v, size)).hexdigest() == sha, f"{v:#x}: not the Floor's bytes"
                    if m.same_shape(v, size, m(v | 1).at & ~1):
                        out[sha] = hashlib.sha256(m.M.rd(m(v | 1).at & ~1, size)).hexdigest()
        for n in ast.walk(tree):                                             # (from, to, the SHA-256's first 16 digits, ..)
            if isinstance(n, ast.Tuple) and len(n.elts) > 2:
                lo, hi, sha = (getattr(x, "value", None) for x in n.elts[:3])
                if is_addr(lo) and is_addr(hi) and lo < hi and type(sha) is str and re.fullmatch("[0-9a-f]{16}", sha):
                    assert hashlib.sha256(m.F.rd(lo, hi - lo)).hexdigest()[:16] == sha, f"{lo:#x}: not the Floor's bytes"
                    q = m(lo | 1)
                    if q and (m.same_shape(lo, hi - lo, q.at & ~1) or same_but_literals(m, lo, hi, q.at & ~1)):
                        out[sha] = hashlib.sha256(m.M.rd(q.at & ~1, hi - lo)).hexdigest()[:16]
                    else:
                        unknown[sha] = os.path.basename(file)
        unknown.update({t: os.path.basename(file) for t in texts - set(out)})
    return out, {t: f for t, f in unknown.items() if t not in out}


def hand_of(m):
    return {**HAND, **HAND_OF.get(m.M.model.lower(), {})}


def case_of(p, at, k):
    """The k-th target of the tbb / tbh at `at`."""
    h, h2 = struct.unpack("<2H", p.rd(at, 4))
    if h & 0xFFF0 != 0xE8D0 or h2 & 0xFFE0 != 0xF000:
        return None
    wide = 1 + (h2 >> 4 & 1)
    return at + 4 + 2 * int.from_bytes(p.rd(at + 4 + wide * k, wide), "little")


def pool_of(p, at):
    """The place of the word that the ldr at `at` reads."""
    h, h2 = struct.unpack("<2H", p.rd(at, 4))
    return (at + 4 & ~3) + ((h & 255) * 4 if h & 0xF800 == 0x4800 else h2 & 0xFFF) if h & 0xF800 == 0x4800 or h == 0xF8DF else None


def by_hand(m, v):
    """-> (the model's address, how) for a place of HAND or a veneer; None if the way does not lead there on this model."""
    kind, *a = hand_of(m).get(v, ("veneer",))
    if kind == "same":
        return v, a[0]
    if kind == "at":
        return a[0], a[1]
    if kind == "literal":
        q = m(a[0])
        if m.F.rd(a[0], 4) != struct.pack("<I", v - a[1]) or not q:
            return None
        w = struct.unpack("<I", m.M.rd(q.at, 4))[0]
        return (w + a[1], f"the word at {q.at:#x} (the Floor's {a[0]:#x})" + (f" + {a[1]:#x}" if a[1] else "")) if is_addr(w) else None
    if kind == "case":
        q = m(a[0] - 4 | 1)
        assert case_of(m.F, a[0] - 4, a[1]) == v, f"{v:#x} is not target {a[1]} of the table at {a[0]:#x} on the Floor"
        to = q and case_of(m.M, q.at & ~1, a[1])
        return to and (to, f"target {a[1]} of the jump at {q.at & ~1:#x}")
    if kind == "pool":
        q = m(a[0])
        assert pool_of(m.F, a[0]) == v, f"the ldr at {a[0]:#x} does not read {v:#x} on the Floor"
        to = q and pool_of(m.M, q.at)
        return to and m.M.rd(to, 4) == m.F.rd(v, 4) and (to, f"what the ldr at {q.at:#x} reads") or None
    if kind == "behind":                                                     # behind the only call of the same function in a loop
        import relink
        q, call = m(a[0]), (v & ~1) - 4
        goal = call + 4 + relink.branch(*struct.unpack("<2H", m.F.rd(call, 4)))
        to = q and (m(goal | 1) or m.veneer(goal))
        hits = [x for x in range(q.at & ~1, (q.at & ~1) + a[1], 2) for h in [struct.unpack("<2H", m.M.rd(x, 4))]
                if h[0] & 0xF800 == 0xF000 and h[1] & 0xD000 == 0xD000 and x + 4 + relink.branch(*h) == to.at & ~1] if to else []
        return (hits[0] + 4 | v & 1, f"behind the only call of {goal:#x} in {a[1]:#x} bytes from {q.at:#x}") if len(hits) == 1 else None
    if kind == "from":
        q = m(a[0])
        at = q.at if q else a[0] in hand_of(m) and (by_hand(m, a[0]) or (None,))[0]
        return at and (at + a[1], f"{a[0]:#x} is {at:#x} there")
    q = m.call(v, a[0]) if kind == "call" else m.veneer(v)
    return q and (q.at, "the only call of that function there" if kind == "call" else "the long call's stub for that function")


# Data that a compiled loop reaches only where derived() reads on past its last row (it does not count the rows): behind the
# model list's 17 rows, and the pointer behind the last of the Command Center's 24 pictures.
PAST_ROWS = ((0x2818A324, 0x2818A984), (0x2819767C, 0x281976A4))


def tidy(sure):
    """The sure data places without those that moved alone while both their neighbours moved alike (an instruction read as a
    pointer)."""
    s = sorted(x for x in sure if x[0] >= DATA)
    while True:
        k = [x for i, x in enumerate(s) if not 0 < i < len(s) - 1 or s[i - 1][1] - s[i - 1][0] != s[i + 1][1] - s[i + 1][0]
             or x[1] - x[0] == s[i - 1][1] - s[i - 1][0]]
        if len(k) == len(s):
            return s
        s = k


def made_addresses(b, at, there, here, sure, table):
    """-> ({offset: [old, new, instruction]} of the routines' addresses that a module makes from others and that lie elsewhere
    on the model, {offset: instruction} of the additions written as bit operations that the model's addresses do not allow,
    what is not right and cannot be put right)."""
    import bisect
    import derived
    ch, made, bad = collections.defaultdict(dict), collections.defaultdict(dict), {}
    for k, (old, new) in at.items():
        ch[int(k.split("/")[-1], 16)][int(old, 16)] = int(new, 16)
    words, memo = {o for kind, o, _, _ in places(b) if kind == "word"}, {}

    def right(old, new):
        if here(old) or any(lo <= old < hi for lo, hi in PAST_ROWS):
            return True
        if old >= DATA:                                                      # a field: the sure places on both sides moved as far
            i = bisect.bisect_left(sure, (old, 0))
            near = [w - v == new - old for v, w in sure[max(i - 1, 0):i + 1]]
            if all(near):
                return True
        if old not in memo:
            memo[old] = there(old)
        return memo[old] is not None and memo[old] in (new, new ^ 1) or (any(near) if old >= DATA and memo[old] is None else False)
    for _ in range(20):
        again, bad, found = False, {}, {}
        for u in derived.derived(b, 0, ch, words, made, found=found):
            if u.old < DATA and u.kind == "mem" and u.base[0] is not None and right(*u.base) and table(*u.base, u.old):
                continue
            if not is_addr(u.old) or right(u.old, u.new) or u.base[0] is not None and is_addr(u.base[0]) and not right(*u.base):
                continue
            if u.kind == "value" and u.old < DATA and memo.get(u.old) and u.size == 4 and u.op.startswith(("add", "sub")) \
                    and u.at not in made:
                made[u.at][u.old], again = memo[u.old], True
                ops = made.setdefault("ops", {})
                ops[u.at] = u.op
            else:
                bad[f"{u.old:#x} (made at {u.at:#x}: {u.op})"] = 1
        if not again:
            break
    ops, adds = made.pop("ops", {}), {}
    for o, says in sorted(found.items()):
        how, op = {x for x, _ in says}, next(iter(says))[1]
        if how == {"add"}:
            adds[f"{o:#x}"] = op
        elif how != {"same"}:
            bad[f"an address through bits (at {o:#x}: {op})"] = 1
    return {f"{o:#x}": [f"{old:#x}", f"{new:#x}", ops[o]] for o, x in made.items() for old, new in x.items()}, adds, sorted(bad)


def make_table(floor, model):
    import relink
    m = relink.Map(floor, model)
    name = m.M.model.lower()
    path = os.path.join(HERE, name + ".json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    hand, keep = {}, old.get("ours", {})
    copy_end, cave = relink.sm.E2_COPY[1], relink.sm.CAVE
    a, b = (p.rd(AUDIO[0], 0x66C4) for p in (m.F, m.M))
    assert [i for i in range(len(a)) if a[i] != b[i]] == [0x521E], "the audio core's program is another one"
    found, unknown, text, code, several, same = {}, {}, {}, {}, [], set()

    reads = collections.defaultdict(list)                                    # {a literal's place: the ldr that read it}
    for at, b in m.F.segs[:3]:
        h = struct.unpack(f"<{len(b) // 2}H", b)
        for i in range(copy_end - at >> 1 if at == 0x28000000 else 0, len(h) - 1):
            if h[i] & 0xF800 == 0x4800 or h[i] == 0xF8DF:
                q = pool_of(m.F, at + 2 * i)
                w = m.F.rd(q, 4)
                if q % 4 == 0 and w and is_addr(struct.unpack("<I", w)[0]):
                    reads[q].append(at + 2 * i)

    holds = [collections.defaultdict(list), collections.defaultdict(list)]     # {value: the aligned words that hold it}
    for p, out in zip((m.F, m.M), holds):
        for at, b in p.segs[:3]:
            for i in range(p.e2_len if at == 0x28000000 else 0, len(b) - 3, 4):
                out[struct.unpack_from("<I", b, i)[0]].append(at + i)

    def here(v):
        """A place of ours, or no address that a model could have elsewhere."""
        return (AUDIO[0] <= v < AUDIO[1] or 0x28000000 <= v < copy_end - 0x1000 or cave <= v <= 0x10020000 or v >= STOCK_END or f"{v:#x}" in keep
                or v & 0xFFFFFF == 0 or f"{v & ~1:#x}" in keep)

    # Local SRAM after the stock code there (segment 1): the Floor's builds put modules right after it, up to LOOK, where Look A
    # begins. They come right after the model's; Look A stays in its place where that leaves it free.
    ends = [next(d + len(b) for d, b in p.segs if d >> 16 == 0x1008) for p in (m.F, m.M)]

    frames = m(FRAMES[0]).at
    assert m(FRAMES[0] + FRAMES[1]).at == frames + FRAMES[1], "the two screen buffers are not side by side there"

    def there(v):
        if FRAMES[0] < v < FRAMES[0] + 2 * FRAMES[1]:
            return v + frames - FRAMES[0]
        if ends[0] <= v < LOOK[0]:
            return v + ends[1] - ends[0]
        if LOOK[0] <= v < LOOK[1] and v not in hand_of(m):
            return v if ends[1] <= ends[0] else None
        for k in (v, v ^ 1):
            if f"{k:#x}" not in hand and (k in hand_of(m) or m.veneer(k)):
                got = by_hand(m, k)
                if got:
                    hand[f"{k:#x}"] = [f"{got[0]:#x}", got[1]]
        for k in (v, v ^ 1):
            if f"{k:#x}" in hand:
                return int(hand[f"{k:#x}"][0], 16) ^ (k ^ v)
        if v not in reads:
            r = m(v)
            if r and not (r.how == "code" and r.n < 24):
                return r.at
            back = 4 * (v & 1)                                               # (a Thumb address behind a call: where it returns to)
            r = m.same_call((v & ~1) - back)
            if r:
                hand[f"{v:#x}"] = [f"{r.at + back | v & 1:#x}", ("behind " if back else "") + r.how]
            return r and r.at + back | v & 1
        # A literal: the only word that holds this value on both, else the word that the same ldr reads (a pool's order may
        # differ), else where the code around it went. It must hold the same thing there: many cases of a switch look the same.
        a, r = struct.unpack("<I", m.F.rd(v, 4))[0], m(v)
        w = m(a) and m(a).at
        if w and len(holds[0][a]) == len(holds[1][w]) == 1:
            return holds[1][w][0]
        its = {pool_of(m.M, q.at & ~1) for q in map(m, reads[v]) if q and q.how == "code" and q.n >= 24} - {None}
        if not its and r and not (r.how == "code" and r.n < 24):
            its = {r.at}
        if w:
            its = {x for x in its if m.M.rd(x, 4) == struct.pack("<I", w)}
        return its.pop() if len(its) == 1 else None

    sure = tidy(m.sure)

    def table(f, g, to):
        """Is the stock's table of pointers and numbers at f, up to the word at `to`, the same on the model at g?"""
        n = (to - f) // 4 + 1
        if not 0 < n <= 64 or f & 3 or m.F.rd(f, 4 * n) is None or m.M.rd(g, 4 * n) is None:
            return False
        return all(v == w or is_addr(v) and m(v) and m(v).at == w for v, w in
                   zip(struct.unpack(f"<{n}I", m.F.rd(f, 4 * n)), struct.unpack(f"<{n}I", m.M.rd(g, 4 * n))))

    def module(name, b, named):
        import derived
        at, open_ = {}, []
        its = places(b)
        code_at = derived.runs(b, {o for kind, o, _, _ in its if kind == "word"})
        for kind, o, hi, v in its:
            if kind == "data" and code_at & {o - 2, o, o + 2}:
                continue
            if kind == "data" and v >= DATA and not here(v) and v not in NO_ADDRESS and m(v):
                named = named | {v}                                          # (a table's entry that the compiler worked out)
            if kind == "mov" and is_addr(-v & 0xFFFFFFFF) and not here(-v & 0xFFFFFFFF):        # (x - address: a range check)
                w = there(-v & 0xFFFFFFFF)
                if w is None:
                    open_.append(f"-{-v & 0xFFFFFFFF:#x}")
                else:
                    at[f"{o:#x}/{hi:#x}"] = [f"{v:#x}", f"{-w & 0xFFFFFFFF:#x}"]
                continue
            if not is_addr(v) or here(v) or kind == "data" and not {v, v ^ 1} & named or v in NO_ADDRESS:
                continue
            if kind == "half":
                open_.append(f"{v:#x} (a movt at {o:#x})")
                continue
            w = there(v)
            if w is None:
                open_.append(f"{v:#x}")
            elif w != v:
                at[f"{o:#x}" if hi is None else f"{o:#x}/{hi:#x}"] = [f"{v:#x}", f"{w:#x}"]
        made, adds, bad = made_addresses(b, at, there, here, sure, table)
        far = {}
        for o, to in sorted(derived.leaves(b, {o for kind, o, _, _ in its if kind == "word"}).items()):
            assert name in PLACE, f"{name}: a branch at {o:#x} leaves the module: its place belongs in PLACE"
            v = PLACE[name] + to
            w = there(v)
            if w is None or m.F.rd(v, 2) is None:
                open_.append(f"{v:#x} (a branch at {o:#x})")
            elif w != v:
                far[f"{o:#x}"] = [f"{v:#x}", f"{w:#x}"]
        code[name] = {"sha": hashlib.sha256(b).hexdigest()[:16], "unknown": sorted(set(open_)) + bad, "at": at}
        if far:
            code[name]["leaves"] = far
        if made:
            code[name]["made"] = made
        if adds:
            code[name]["adds"] = adds
    for file, tree in sources().items():
        f = os.path.basename(file)
        for v, n in pairs(tree):
            b = bytes.fromhex(n.value)
            if len(b) == 8 and b[:4] in STUBS and m.F.rd(v, 8) == b and there(v) is not None:       # a long call's stub
                a, w = struct.unpack("<I", b[4:])[0], struct.unpack("<I", m.M.rd(there(v) + 4, 4))[0]
                if m.M.rd(there(v), 4) == b[:4] and m(a) and m(a).at == w:
                    text[f"{f}@{v:#x}:{n.value.lower()}"] = m.M.rd(there(v), 8).hex()
                continue
            if m.F.rd(v & ~1, len(b)) == b and there(v) is not None:
                its = m.M.rd(there(v) & ~1, len(b)).hex()
                if m.same_shape(v & ~3, 4 + len(b), there(v) - (v & 3)):
                    text[f"{f}@{v:#x}:{n.value.lower()}"] = its
        c = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
        nums = {v & ~1 for v in c if is_addr(v)}
        for h in {v for v in c if type(v) is str and HEX.fullmatch(v)}:
            b = bytes.fromhex(h)
            at = [v for v in nums if m.F.rd(v, len(b)) == b]
            its = {m.M.rd(there(v) & ~1, len(b)).hex() for v in at if there(v) and m.same_shape(v, len(b), there(v))}
            if len(its) == 1 and its != {h.lower()}:
                text[f"{f}:{h.lower()}"] = its.pop()
            elif len(its) > 1:
                several.append(f"{f}:{h}")
        for n in ast.walk(tree):
            v = n.value if isinstance(n, ast.Constant) else None
            if type(v) is str and len(v) >= CODE_TEXT and HEX.fullmatch(v) and f"{f}:{v.lower()}" not in text:
                b = bytes.fromhex(v)
                if not any(b in seg for _, seg in m.F.segs):
                    module("text " + hashlib.sha256(b).hexdigest()[:16], b, set())
            k = f"{v:#x}" if is_addr(v) else None
            if not k:
                continue
            if k in keep or v & 0xFFFFFF == 0 and v < 0x29000000:
                same.add(v)
                continue
            if here(v):
                same.add(v)                                                  # (homes of ours, the same on every model)
                continue
            r = there(v)
            if k in hand:
                continue
            if r is None and v >= DATA and (f.startswith("test_") or f.endswith("_emu.py")):       # only a test's: a field of a
                g = m._between(v)                                            # struct, or a round place it keeps things of its own in
                if g is None and not v & 0xFF:
                    same.add(v)
                    continue
                r = g and g.at
            if r is not None:
                found[k] = f"{r:#x}"
                unknown.pop(k, None)
            elif k not in found:
                unknown[k] = f"{f}:{n.lineno}"
    for f in sorted(os.listdir(M4)):
        for x in re.findall(r'"(0x[0-9a-fA-F]{8})"', open(os.path.join(M4, f), encoding="utf-8").read()) if f.endswith(".json") else ():
            v = int(x, 16)
            if is_addr(v) and here(v):
                same.add(v)
            elif is_addr(v) and f"{v:#x}" not in found:
                w = there(v)
                if f"{v:#x}" not in hand and w is not None:
                    found[f"{v:#x}"] = f"{w:#x}"
                elif w is None:
                    unknown.setdefault(f"{v:#x}", f)
    numbers, open_numbers = dsp_numbers(floor, model)
    numbers.update(segment_numbers(m))
    md5s, open_md5s = checksums(m, sources())
    text.update({k: v for k, v in md5s.items() if k != v})
    everywhere = {int(k, 16) for d in (found, hand) for k in d}                  # (tables that a Python source writes)
    for f in sorted(os.listdir(M4)):
        if f.endswith(".bin") and f != "look_font.bin":
            stem, named = f[:-4], set()
            while stem and not any(os.path.exists(os.path.join(M4, stem + x)) for x in (".s", ".c")):
                stem = stem.rpartition("_")[0]
            for x in (".s", ".c"):
                if stem and os.path.exists(os.path.join(M4, stem + x)):
                    named |= {int(v, 16) for v in re.findall(r"0x[0-9a-fA-F]{8}\b", open(os.path.join(M4, stem + x), encoding="utf-8").read())}
            module(f, open(os.path.join(M4, f), "rb").read(), named | everywhere)
    out = {"model": name, "stock_md5": m.M.md5, "found": dict(sorted(found.items())), "by_hand": dict(sorted(hand.items())), "ours": keep,
           "numbers": numbers, "numbers_open": open_numbers, "unknown": dict(sorted(unknown.items())), "same": [f"{v:#x}" for v in sorted(same)],
           "checksums_open": dict(sorted(open_md5s.items(), key=lambda x: (x[1], x[0]))), "bytes_open": several, "stock_bytes": dict(sorted(text.items())), "code": code}
    with open(path, "w", encoding="utf-8", newline="\n") as g:
        g.write(json.dumps(out, indent=1) + "\n")
    port, moved = dsp_rewrites(floor, model, "dsp_opt_floor.json")
    with open(os.path.join(HERE, f"{name}_dsp_opt_floor.json"), "w", encoding="utf-8", newline="\n") as g:
        g.write(json.dumps(port, separators=(",", ":")) + "\n")
    print(f"{len(port['groups'])} DSP rewrites, {len(moved)} moved operands: {moved}")
    print(f"{name}.json: {len(found)} found, {len(hand)} by hand, {len(unknown)} unknown, {len(text)} stock byte texts, "
          f"{sum(len(c['at']) for c in code.values())} addresses in {len(code)} modules ({sum(bool(c['unknown']) for c in code.values())} with unknown ones)")


def loose_jumps(stock, built):
    """The `ldr.w pc, [pc]` + address that a build wrote where the code is not word aligned: it would read the wrong word."""
    import relink
    a, b, out = relink.Program(stock), relink.Program(built, True), []
    for at, code in b.segs:
        for x in re.finditer(rb"[\x5f\xdf]\xf8\x00\xf0", code):
            if (at + x.start()) % 4 == 2 and a.rd(at + x.start(), 4) != x[0]:
                out.append(at + x.start())
    return out


def whole_pages():
    """The tests map the Floor's memory in the emulator, to whole pages: a model's begins and ends inside one. Map the pages it
    touches (once), and a page that a test writes to, or puts a stub in, and did not map."""
    try:
        import unicorn.unicorn_py3.unicorn as u
    except ImportError:
        return
    stock_map, stock_write = u.Uc.mem_map, u.Uc.mem_write

    def mem_map(self, at, size, *a, **k):
        for p in range(at & ~0xFFF, at + size + 0xFFF & ~0xFFF, 0x1000):
            if not any(lo <= p <= hi for lo, hi, _ in self.mem_regions()):
                end = min([lo for lo, _, _ in self.mem_regions() if lo > p] + [at + size + 0xFFF & ~0xFFF])
                stock_map(self, p, end - p, *a, **k)

    def mem_write(self, at, data, *a):
        try:
            return stock_write(self, at, data, *a)
        except u.UcError:
            if not (0x28000000 <= at < 0x2A000000 or 0x10000000 <= at < 0x10100000):   # (the SDRAM, the local SRAM)
                raise ValueError(f"a write to {at:#x}: not mapped") from None
            mem_map(self, at, len(data))
            return stock_write(self, at, data, *a)
    stock_hook = u.Uc.hook_add

    def hook_add(self, kind, call, user_data=None, begin=1, end=0, *a, **k):
        if begin <= end <= begin + 1 and 0x28000000 <= begin < 0x2A000000:                # (a stub in place of a stock routine)
            mem_map(self, begin, 2)
        return stock_hook(self, kind, call, user_data, begin, end, *a, **k)
    u.Uc.mem_map, u.Uc.mem_write, u.Uc.hook_add = mem_map, mem_write, hook_add


# The mixes' letters that a model's build can have, and why not the others.
CAN = {"lt": "SPMDWNLCIVUKBO5", "rack": "SPMDWNCIUKBOH5"}
WHY = {"F": "NAM Full's DSP program does not fit this model's yet", "L": "the new screens need more fast memory than the Rack has free",
       "V": "the live look needs the new screens' room on this model", "H": "the LT has no Return 3 and 4 to listen to"}


def check_mix(model, mix):
    bad = [c for c in mix if c not in CAN[model]] if mix != "none" else []
    if bad:
        raise SystemExit("\n".join(f"not for the Helix {model.upper() if model == 'lt' else model.title()}: {c} ({WHY.get(c, 'unknown letter')})"
                                   for c in bad))


def main(argv):
    if argv[:1] == ["--table"]:
        return make_table(argv[1], argv[2])
    run = argv[:1] == ["--run"]                                              # --run MODEL.hxf SCRIPT|pytest ARGS..: a test
    argv = argv[run:]
    md5 = hashlib.md5(open(argv[0], "rb").read()).hexdigest()
    if md5 not in MODELS:
        raise SystemExit("not Line 6's own 3.80.0 file of the Helix Rack or LT")
    table = Table(MODELS[md5])
    table.text[FLOOR_MD5] = md5
    os.environ["HELIX_MODEL"] = table.name
    if "--mix" in argv:
        check_mix(table.name, argv[argv.index("--mix") + 1])
    if os.environ.get("METRONOME", "1") == "1":                              # (its mode is drawn on the Floor's strips and rings)
        os.environ["METRONOME"] = "0"
    undo = install(table, not run)                                           # (a test may load a module that no build here has)
    script = os.path.join(FLOOR, "build_floor2.py")
    sys.path[:0] = [FLOOR] + [HERE] * (HERE not in sys.path)                 # (runpy in the page: HERE is not there)
    if run:
        whole_pages()
        os.environ["HX_FLOOR_HXF"] = argv[0]
        import own_code
        if argv[1] == "pytest":                                              # (its own import hook would read the tests past ours)
            import pytest
            own_code.install(table, M4, _open, lambda why: pytest.skip(why, allow_module_level=True))
            raise SystemExit(pytest.main(["--assert=plain", "-p", "no:cacheprovider", "-p", "no:xdist", *argv[2:]]))
        own_code.install(table, M4, _open, lambda why: None)
        script = os.path.realpath(argv[1])
        sys.path.insert(0, os.path.dirname(script))
        sys.argv = [script] + argv[2:]
        runpy.run_path(script, run_name="__main__")
        return
    sys.argv = [script] + argv
    try:
        runpy.run_path(script, run_name="__main__")
        if "-o" in argv:
            out = argv[argv.index("-o") + 1]
            bad = loose_jumps(argv[0], out)
            if bad:
                os.remove(out)
                raise SystemExit(f"build_model: jumps at places that are not word aligned: {', '.join(hex(x) for x in bad)}")
    finally:
        undo()


if __name__ == "__main__":
    main(sys.argv[1:])
