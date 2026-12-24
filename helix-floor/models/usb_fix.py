#!/usr/bin/env python3
"""USB fixes and build tag for Helix Floor, LT, Rack, HX Stomp, HX Stomp XL and HX Effects, 3.80.0 (docs/USB_FIX_MODELS.md).

usage: usb_fix.py <in.hxf> -o <out.hxf> [--no-stall] [--no-click] [--tag TAG]
       usb_fix.py <in.hxf> --check

<in.hxf>: the stock file, or a build made from it (HXtra, NAM Lite, HX Unbound ...). The model is read from the file. Only the
places listed below are looked at: each must hold the stock bytes, or the script stops and says which one is taken.
Default: every fix the model needs. --no-stall --no-click --tag TAG: the build tag alone.

The stall (USB stops for about 5 s while an editor is connected; all models): the audio core's USB interrupt reports a control
request again when another USB interrupt comes before the control task has read it. The task answers twice, and waits for ever for
the second answer to be fetched. Fix: a request counts only while the controller still holds it (ENDPTSETUPSTAT bit 0). In the
place of the request reader and of the two checks for "one more request".

The click (USB playback, with an editor connected; not HX Effects, which has no USB audio): the I2S interrupt has only one word's
time (2.6 us) before the hardware sends a word of its own, and the USB interrupt keeps it out for longer. Fix: two words more in the
queue (7.8 us), and the USB interrupt lets it through between two packets. 44 bytes in an empty stretch, four calls to them.

The tag (1..9 of letters, digits, space . _ + -): text only, in place of "Firmware" where the unit shows its version.

Every byte that changes is in Entry 0, whose size stays; all other entries and the container's layout stay as they are.
"""
import contextlib
import hashlib
import io
import os
import re
import runpy
import struct
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floor"))
from upstream import TOOLS  # noqa: E402
sys.path.insert(0, TOOLS)
import hxf  # noqa: E402
import l6ia  # noqa: E402
import patch_amp as pa  # noqa: E402
import stage_main  # noqa: E402
from arm_guards import Asm, ldr_imm, lsls, movs  # noqa: E402
from build_probe import str_imm  # noqa: E402

M0 = 0x20000000                                          # the audio core's program: a segment of Entry 0 (USB, I2S)
USB, SETUPSTAT = 0x40006140, 0x6C                        # USB0 USBCMD; + 0x6C = ENDPTSETUPSTAT


def h(*halfwords):
    return struct.pack(f"<{len(halfwords)}H", *halfwords)


FLAG_R5, FLAG_R11 = h(0x782B, 0x2B00), h(0x465B, 0x781B)  # ldrb r3, [r5]; cmp r3, #0  |  mov r3, fp; ldrb r3, [r3] (cmp follows)

BIG_CORE = dict(                                         # Floor, LT and Rack: one and the same audio core (but for the USB product ID)
    read=0x2000137C, read_len=100, read_sha="decf7f5561cf24c9", read_call=0x20001A82, checks=(0x200019BA, 0x200019EC), flag=FLAG_R5,
    task_end=0x200019E2, code=0x20000140, room=(0x20000128, 0x20000400),
    done=(0x20001696, 0x20001700), again=0x200015B4, mark=0x20004716)
HX_CORE = dict(                                          # HX Stomp and XL: the same source, built differently; the same places in both
    read=0x200029A8, read_len=96, read_sha="4593a32d6eb2cfab", read_call=0x200014D4, checks=(0x200013D4, 0x2000140E), flag=FLAG_R11,
    task_end=0x20001404, code=0x20005BC0, room=(0x20005B8C, 0x20006000),
    done=(0x20002CBA, 0x20002D0C), again=0x20002BDA, mark=0x20000BF2)
FX_CORE = dict(                                          # HX Effects: the Floor's code at other addresses; no USB audio, no click
    read=0x200015C4, read_len=100, read_sha="decf7f5561cf24c9", read_call=0x20001CCA, checks=(0x20001C02, 0x20001C34), flag=FLAG_R5,
    task_end=0x20001C2A, code=None)

BOOT, SETTINGS = b"Firmware\0\0\0\0", b"Firmware Version %01d.%02d.%01d%c\0\0\0"
LINE, VERSION, LABEL = b"   Firmware  \0\0\0", b"3.80.0\0\0", b"Firmware Version\0\0\0\0"

# product: the USB product ID in the audio core; md5: the stock .hxf; texts: (kind, address, its one reference)
MODELS = {
    "Helix_Floor": dict(product=0x4248, md5="805caa03e8a30fd6ff7892f32ed5a9f4", core=BIG_CORE,
                        texts=(("boot", 0x28114F60, 0x281155EC), ("settings", 0x280C422C, 0x280C443C))),
    "Helix_LT": dict(product=0x424A, md5="7505704bd858864e38147e776b3cb7b2", core=BIG_CORE,
                     texts=(("boot", 0x2811BA6C, 0x2811C0F8), ("settings", 0x280C4684, 0x280C4894))),
    "Helix_Rack": dict(product=0x4249, md5="4ef2fdf2e5a45e80ccf3ccdf23cf017d", core=BIG_CORE,
                       texts=(("boot", 0x281192E4, 0x28119708), ("settings", 0x280C6AFC, 0x280C6D0C))),
    "HX_Stomp": dict(product=0x4246, md5="a2cd8f4ae56f49415380270ebc484bf1", core=HX_CORE,
                     texts=(("line", 0x28E24D14, 0x28D92930, 0x28D92938),)),
    "HX_Stomp_XL": dict(product=0x4253, md5="329e3a26d60d3de1988b6785fa833ee1", core=HX_CORE,
                        texts=(("line", 0x28E2B0F8, 0x28D950E0, 0x28D950E8),)),
    "HX_Effects": dict(product=0x4245, md5="7c2ebdf1bffb6bcc5f89dda97f91e40c", core=FX_CORE,
                       texts=(("label", 0x280E849C, 0x280E894C),)),
}


class Taken(Exception):
    """A place this script needs doesn't hold the stock bytes."""


def core_bytes(e0):
    return next(bytes(e0[at:at + n]) for _, at, n, dst, _ in stage_main.segments(e0) if dst == M0)


def model_of(e0):
    """The model, by the USB product ID in the audio core's device descriptor (vendor 0x0e41)."""
    core = core_bytes(e0)
    ids = {struct.unpack_from("<H", core, m.start() + 10)[0]
           for m in re.finditer(rb"(?s)\x12\x01\x00\x02\xef\x02\x01\x40\x41\x0e", core)}
    found = [name for name, m in MODELS.items() if m["product"] in ids]
    if len(ids) != 1 or len(found) != 1:
        raise Taken(f"not a Helix Floor, LT, Rack, HX Stomp, XL or HX Effects 3.80.0 firmware (USB product {ids})")
    return found[0]


# -- the stall fix
def reader(c):
    """-> (the bytes for the reader's place, the address of `pending`)."""
    a = Asm(c["read"])
    a.h(0xB530)                                          # push {r4, r5, lr}
    a.lit(4, "usb")
    a.h(ldr_imm(3, 4, SETUPSTAT))
    a.h(lsls(5, 3, 31))                                  # a request waiting on endpoint 0?
    a.b("eq", "none")
    a.h(str_imm(3, 4, SETUPSTAT))                        # from here on as stock: clear it, wait until it is clear
    a.label("clear")
    a.h(ldr_imm(3, 4, SETUPSTAT))
    a.h(0x2B00)                                          # cmp r3, #0
    a.b("ne", "clear")
    a.h(movs(1, 0xA6))
    a.h(lsls(1, 1, 1))
    a.h(0x5840)                                          # ldr r0, [r0, r1]: the queue heads (+0x14C); endpoint 0's
    a.h(movs(5, 0x80))
    a.h(lsls(5, 5, 6))                                   # the "tripwire" bit (0x2000): goes off when a new request comes
    a.label("copy")
    a.h(ldr_imm(3, 4, 0))
    a.h(0x432B)                                          # orrs r3, r5
    a.h(str_imm(3, 4, 0))
    a.h(ldr_imm(3, 0, 0x28))
    a.h(str_imm(3, 2, 0))
    a.h(ldr_imm(3, 0, 0x2C))
    a.h(str_imm(3, 2, 4))
    a.h(ldr_imm(3, 4, 0))
    a.h(0x422B)                                          # tst r3, r5
    a.b("eq", "copy")
    a.h(0x43AB)                                          # bics r3, r5
    a.h(str_imm(3, 4, 0))
    a.h(0xBD30)                                          # pop {r4, r5, pc}
    a.label("none")                                      # nothing to read: answer nothing
    a.h(0xBC30)                                          # pop {r4, r5}
    a.h(0xB001)                                          # add sp, #4 (the return address)
    a.lit(3, "end")
    a.h(0x4718)                                          # bx r3: the task's end ("one more?", wait for the next event)
    a.label("pending")                                   # r3 (and Z): one more request; r0 (the interrupt state) stays
    if c["flag"] == FLAG_R11:
        a.h(0x465B)                                      # mov r3, fp
        a.h(0x781B)                                      # ldrb r3, [r3]: the flag
    else:
        a.h(0x782B)                                      # ldrb r3, [r5]: the flag
    a.h(0x2B00)                                          # cmp r3, #0
    a.b("eq", "out")
    a.lit(1, "usb")
    a.h(ldr_imm(1, 1, SETUPSTAT))
    a.h(movs(3, 1))
    a.h(0x400B)                                          # ands r3, r1
    if c["flag"] == FLAG_R11:
        a.h(0x4659)                                      # mov r1, fp
        a.h(0x700B)                                      # strb r3, [r1]
    else:
        a.h(0x702B)                                      # strb r3, [r5]: a second report of a request already read is dropped
    a.label("out")
    a.h(0x4770)                                          # bx lr
    a.align4()
    a.word("usb", USB)
    a.word("end", c["task_end"] | 1)
    out = a.assemble()
    assert len(out) <= c["read_len"], len(out)
    return bytes(out) + h(0x46C0) * ((c["read_len"] - len(out)) // 2), a.labels["pending"]        # (nop: mov r8, r8)


def bl(at, to):
    off = to - (at + 4)
    s, i1, i2 = off >> 24 & 1, off >> 23 & 1, off >> 22 & 1
    return h(0xF000 | s << 10 | off >> 12 & 0x3FF, 0xD000 | (1 ^ i1 ^ s) << 13 | (1 ^ i2 ^ s) << 11 | off >> 1 & 0x7FF)


def stall_places(c):
    """-> [(address, new bytes, the stock bytes, or the sha256 they start with)]"""
    body, pending = reader(c)
    return [(c["read"], body, c["read_sha"])] + [(at, bl(at, pending), c["flag"]) for at in c["checks"]]


# -- the click fix
LET_IN = h(0xB662, 0xF3BF, 0x8F6F, 0xB672)               # cpsie i; isb; cpsid i: whatever waits with a higher priority runs
WORDS = 3                                                # empty words at the first frame mark; the queue ends up 2 longer
DONE_STUB = h(0x005B, 0x50D1) + LET_IN + h(0x4770)       # lsls r3, r3, #1; str r1, [r2, r3] (stock's); let in; bx lr
AGAIN_STUB = LET_IN + h(0x22A2, 0x23A4, 0x4770)          # let in; movs r2, #0xa2; movs r3, #0xa4 (stock's); bx lr
MARK_STUB = (h(0x2000, 0x1F3B) + h(0x6018) * WORDS       # movs r0, #0; subs r3, r7, #4 (I2S TXFIFO); str r0, [r3] ...
             + h(0x6162, 0x68E3, 0x4770))                # str r2, [r4, #0x14]; ldr r3, [r4, #0xc] (stock's); bx lr


def click_places(c):
    done, again = c["code"], c["code"] + len(DONE_STUB)
    mark = again + len(AGAIN_STUB)
    code = DONE_STUB + AGAIN_STUB + MARK_STUB
    assert c["room"][0] <= c["code"] and c["code"] + len(code) <= c["room"][1]
    return [(c["code"], code, bytes(len(code)))] + [        # USB interrupt: a finished packet from / to the computer,
        (at, bl(at, done), h(0x005B, 0x50D1)) for at in c["done"]] + [           # "any more work?";
        (c["again"], bl(c["again"], again), h(0x22A2, 0x23A4)),                  # I2S interrupt: the first frame mark
        (c["mark"], bl(c["mark"], mark), h(0x68E3, 0x6162))]


def patch_core(e0, places):
    im = stage_main.Image(e0)
    for at, new, was in places:
        now = im.rd(at, len(new))
        ok = hashlib.sha256(now).hexdigest().startswith(was) if isinstance(was, str) else now == was
        if not ok:
            raise Taken(f"{at:#x} (audio core) is not stock: {now[:16].hex()}{'...' if len(now) > 16 else ''}"
                        + (" - this fix is in the file already" if now == new else ""))
        im.wr(at, new)
    return bytes(im.b)


# -- the tag
def check_tag(tag):
    if not re.fullmatch(r"[A-Za-z0-9 ._+-]{1,9}", tag):
        raise Taken("tag: 1 to 9 letters, digits, space . _ + - only")


def references(im, lo, hi):
    """[(where, value)]: the aligned words of the image that point to lo .. hi - 1"""
    out = []
    for _, at, n, dst, _ in im.segs:
        for i, v in enumerate(struct.unpack_from(f"<{n // 4}I", im.b, at)):
            if lo <= v < hi:
                out.append((dst + 4 * i, v))
    return out


def text(raw):
    return raw.split(b"\0")[0]


def put_tag(e0, texts, tag):
    """-> (Entry 0 with the tag, [what the unit shows])"""
    check_tag(tag)
    im, t, shown = stage_main.Image(e0), tag.encode(), []
    for kind, at, ref, *more in texts:
        stock = dict(boot=BOOT, settings=SETTINGS, line=LINE + VERSION, label=LABEL)[kind]
        now, refs = im.rd(at, len(stock)), references(im, at, at + len(stock))
        if kind == "line":                               # two strings, shown as one: "   Firmware  " and "3.80.0"
            version = im.rd(im_u32(im, more[0]), 24)
            if now == stock and sorted(refs) == sorted([(ref, at), (more[0], at + 16)]):
                new = (b"   " + t + (b"  " if len(t) < 9 else b" ")).ljust(16, b"\0") + VERSION
            elif (ref, at) in refs and len(refs) == 2 and text(version) == b"" and text(now):     # HXtra's own line (splash.py):
                line = t + b" " + text(now)                                                      # the tag goes in front
                if len(line) >= len(stock):
                    raise Taken(f"boot line {text(now).decode()!r}: no room for the tag; set the line in HXtra's build instead")
                new = line.ljust(len(stock), b"\0")
                im.wr(more[0], struct.pack("<I", at + len(line)))
            else:
                raise Taken(f"boot line at {at:#x} is not stock: {now!r}")
            shown.append(f"boot screen: {(text(new) + (VERSION[:6] if new[16:] == VERSION else b'')).decode()!r}")
        else:
            if now != stock or refs != [(ref, at)]:
                raise Taken(f"text at {at:#x} is not stock (tagged already?): {text(now)!r}, references {[hex(r) for r, _ in refs]}")
            if kind == "boot":
                new = t
                shown.append(f"boot screen: {tag!r} in place of 'Firmware'")
            elif kind == "settings":
                new = t + b" Firmware %01d.%02d.%01d%c"
                shown.append(f"Global Settings: '{tag} Firmware 3.80.0-...'")
            else:                                        # HX Effects: one line of 16 characters
                new = t + b" Firmware" if len(t) < 8 else t
                shown.append(f"boot screen: {new.decode()!r} in place of 'Firmware Version'")
            assert len(new) < len(stock)
            new = new.ljust(len(stock), b"\0")
        im.wr(at, new)
    return bytes(im.b), shown


def im_u32(im, at):
    return struct.unpack("<I", im.rd(at, 4))[0]


# -- the file
def apply(e0, stall=True, click=True, tag=None):
    """Entry 0 -> (model, the new Entry 0 with its checksums right, [what was done])"""
    name = model_of(e0)
    c, new, log = MODELS[name]["core"], e0, []
    if stall:
        new = patch_core(new, stall_places(c))
        log.append("stall fix")
    if click and c["code"]:
        new = patch_core(new, click_places(c))
        log.append("click fix")
    elif click:
        log.append("no click fix: this model has no USB audio")
    if tag:
        new, shown = put_tag(new, MODELS[name]["texts"], tag)
        log += [f"tag {tag!r}: {s}" for s in shown]
    return name, l6ia.fix_internal_crcs(bytes(new)), log


def read_file(path):
    """-> (the file, its payload: the archive, and on the HX models a trailer that stays as it is)"""
    raw = open(path, "rb").read()
    payload = zlib.decompress(next(b for c, _, _, b in hxf._chunks(raw) if c == b"data"))
    head = next(b for c, _, _, b in hxf._chunks(raw) if c == b"HEAD")
    assert payload[:4] == b"L6IA" and head[20:36] == hashlib.md5(payload).digest(), "the file is damaged (MD5 in its header)"
    return raw, payload


def pack(raw, old, new):
    """The .hxf again with another payload of the same length: only the header's MD5 and the data change."""
    assert len(old) == len(new)
    body = bytearray(b"L6FF")
    for cid, _, _, b in hxf._chunks(raw):
        if cid == b"HEAD":
            b = b[:20] + hashlib.md5(new).digest() + b[36:]
        elif cid == b"data":
            b = zlib.compress(new, 9)
        body += cid + struct.pack(">I", len(b)) + b + b"\0" * (len(b) & 1)
    return b"FORM" + struct.pack(">I", len(body)) + bytes(body)


def verify(payload):
    """l6ia_verify.py on the archive, in this process (the web builder's Python can start no other)."""
    argv, out = sys.argv, io.StringIO()
    with tempfile.TemporaryDirectory() as t:
        path = os.path.join(t, "x.l6ia")
        with open(path, "wb") as f:
            f.write(payload)
        sys.argv = ["l6ia_verify.py", path]
        try:
            with contextlib.redirect_stdout(out):
                runpy.run_path(os.path.join(TOOLS, "l6ia_verify.py"), run_name="__main__")
        finally:
            sys.argv = argv
    assert "ALL OK" in out.getvalue(), out.getvalue()


def build(src, out, stall=True, click=True, tag=None):
    raw, payload = read_file(src)
    e0 = pa.get_entry_swapped(payload, 0)
    name, new, log = apply(e0, stall, click, tag)
    stock = hashlib.md5(raw).hexdigest() == MODELS[name]["md5"]
    print(f"{name}: {'the stock 3.80.0 file' if stock else 'a modified file, the places needed are stock'}")
    print("\n".join("  " + s for s in log))
    img = bytes(l6ia.rebuild_archive(payload, {0: new})[0])
    count = len(l6ia.parse(payload))
    assert len(img) == len(payload) and len(l6ia.parse(img)) == count and pa.get_entry_swapped(img, 0) == new
    for i in range(1, count):
        assert pa.get_entry_swapped(img, i) == pa.get_entry_swapped(payload, i), f"Entry {i} changed"
    verify(img)
    print(f"  {sum(a != b for a, b in zip(e0, new))} bytes of Entry 0 changed, the other {count - 1} entries as before, checksums ALL OK")
    done = pack(raw, payload, img)
    with open(out, "wb") as f:
        f.write(done)
    assert read_file(out)[1] == img
    print(f"Done: {out}\nPersonal build, don't share it. MD5 {hashlib.md5(done).hexdigest()}")


def check(src):
    e0 = pa.get_entry_swapped(read_file(src)[1], 0)
    name = model_of(e0)
    c = MODELS[name]["core"]
    print(name)
    for what, step in (("stall fix", lambda: patch_core(e0, stall_places(c))),
                       ("click fix", lambda: c["code"] and patch_core(e0, click_places(c))),
                       ("tag", lambda: put_tag(e0, MODELS[name]["texts"], "TEST"))):
        try:
            print(f"  {what}: {'can go in' if step() else 'not needed (no USB audio)'}")
        except Taken as e:
            print(f"  {what}: no. {e}")


def main():
    a = sys.argv[1:]
    stall, click = "--no-stall" not in a, "--no-click" not in a
    a = [x for x in a if x not in ("--no-stall", "--no-click")]
    try:
        if len(a) == 2 and a[1] == "--check":
            return check(a[0])
        if len(a) not in (3, 5) or a[1] != "-o" or a[3:4] not in ([], ["--tag"]) or not (stall or click or a[3:]):
            sys.exit(__doc__)
        build(a[0], a[2], stall, click, *a[4:])
    except Taken as e:
        sys.exit(f"Nothing written: {e}")


if __name__ == "__main__":
    main()
