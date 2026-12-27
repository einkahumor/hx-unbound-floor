"""Captures into the Floor's NAM store (builds with the store: mix letter C or F), without HX Edit Unbound.

  nam_put.py pack BUNDLE N=NAME:FILE[,FILE...] ...   on the Mac: checks and converts the files (FLOOR_SRC = helix-floor/floor of the build)
        a converted .wav (nam-floor-convert): NAM A2 Lite, Lite 16, Lite 14 or Pedal, whichever its own words say -> that version of amp N
        a .nam with an 8-channel model: NAM A2 Full -> number N itself (the firmware does not play a Full from a version slot yet)
  nam_put.py try BUNDLE                              on the Mac: the writes on the firmware's own code in the emulator
  nam_put.py list                                    on the Pi: the store's state and what is in it
  nam_put.py put BUNDLE                              on the Pi: writes what is not there yet, one at a time, and checks each

Never overwrites: a number or version that holds something else stops the run. The wire is hx-edit-unbound's floor_store_contract.py
(command 0x13): open the write gate, BEGIN, PUT, COMMIT (the Floor reads the card back and compares the CRC), gate locked, then LIST; a
Full is read back whole. The first write formats a store that was never used."""
import base64
import hashlib
import json
import os
import re
import secrets
import struct
import sys
import time
import zlib

CMD = 0x13
INFO, LIST, BEGIN, PUT, COMMIT, ABORT, READ, ARM = 0, 1, 2, 3, 4, 5, 7, 0x48
ARM_MAGIC = 0x57524954
PLACES = {(2, 0): (1, "A2 Lite"), (2, 16): (2, "Lite 16"), (2, 14): (3, "Lite 14"), (3, 0): (4, "Pedal")}
STATES = {0: "ok", 1: "damaged", 2: "foreign", 3: "needs-resend", 4: "needs-fix"}
IDLE = {0: "pending", 1: "mounted", 2: "blank", 3: "foreign", 4: "given up", 5: "mounted"}


# ---- on the Mac
def lite(path, NS):
    """A converted WAV's 8,192 bytes and (kind, layer byte), checked by the store's own rules."""
    b = open(path, "rb").read()
    i = b.index(b"data")
    raw = b[i + 8:]
    assert b[:4] == b"RIFF" and struct.unpack_from("<I", b, i + 4)[0] == len(raw) == NS.LITE_PLEN, f"{path}: not a converted capture"
    w, f = struct.unpack("<2048I", raw), struct.unpack("<2048f", raw)
    assert w[:3] == NS.LITE_SIG and all(abs(x) <= NS.FLOAT_BOUND for x in f), f"{path}: not a capture the store takes"
    assert f[3] in [float(1 << k) for k in range(7)], f"{path}: scale {f[3]}"
    kind = {v: k for k, v in NS.LITE_W4.items()}[w[4]]
    if kind == NS.KIND_PEDAL:
        assert w[6] == w[7] == 0, f"{path}: pedal words 6 / 7"
        return raw, kind, 0
    return raw, kind, next(n for n, words in NS.LITE_W7.items() if w[7] in words)


def pack(out, specs):
    sys.path.insert(0, os.environ["FLOOR_SRC"])
    import nam_full_raw
    import nam_store as NS
    items = []
    for spec in specs:
        n, name, files = re.fullmatch(r"(\d+)=([^:]+):(.+)", spec).groups()
        for path in files.split(","):
            if path.endswith(".nam"):
                raw, m = nam_full_raw.to_raw_v1(path)
                assert (m["layout"], m["vmap"]) == (NS.LAYOUT, NS.VMAP), f"{path}: another table"
                cid = m["cid"] if isinstance(m["cid"], bytes) else bytes.fromhex(m["cid"])
                it = dict(place=0, what="A2 Full", kind=1, layout=NS.LAYOUT, vmap=NS.VMAP)
            else:
                raw, kind, layer = lite(path, NS)
                cid = hashlib.sha256(raw).digest()[:16]
                place, what = PLACES[kind, layer]
                it = dict(place=place, what=what, kind=kind | layer << 8, amp=zlib.crc32(name.encode()) or 1)
            items.append(dict(it, idx=int(n), name=name, crc=zlib.crc32(raw), cid=cid.hex(), file=os.path.basename(path),
                              data=base64.b64encode(raw).decode()))
    at = [(i["idx"], i["place"]) for i in items]
    assert len(set(at)) == len(at) and all(1 <= n <= 128 for n, _ in at), f"a place twice: {at}"
    assert not {n for n, p in at if p == 0} & {n for n, p in at if p}, "a Full needs a number of its own (it would hide that number's versions)"
    json.dump(items, open(out, "w"))
    for i in items:
        print(f"{i['idx']:3}  {i['what']:8} {i['name']:20} {len(base64.b64decode(i['data'])):6} B  crc {i['crc']:08x}  {i['file']}")


# ---- on the Pi
class Store:
    def __init__(self, lib):
        self.lib = lib

    def ask(self, op, **kw):
        r = self.lib.request(CMD, {1: op, **{int(k[1:]): v for k, v in kw.items()}}, timeout=8)
        assert r, f"op {op:#x}: an empty answer {r!r}"
        return r

    def info(self):
        r = self.ask(INFO)
        return dict(mounted=r.get(5), free=r.get(6), uptime_ok=r.get(8), armed=r.get(14), idle=IDLE.get((r.get(35) or 0) & 0xFF),
                    versions={0: "not mounted", 1: "mounted", 2: "blank"}.get(r.get(39)), vfree=r.get(40), phase=r.get(30), result=r.get(32))

    def listing(self):
        """{(number, place): entry}; place 0 = the number itself (a Full), 1..4 its versions."""
        out, start = {}, 0
        while True:
            r = self.ask(LIST, k2=start, k3=16, k16=1)
            for e in r[2]:
                out[e[11], e.get(42, 0)] = dict(state=STATES.get(e.get(16), e.get(16)), kind=e.get(5), crc=e.get(7), length=e.get(6),
                                                name=(e.get(8) or b"").decode("utf-8", "replace"), cid=(e.get(9) or b"").hex(), amp=e.get(43))
            start += len(r[2])
            if not r[2] or start >= r[1]:
                return out

    def gate(self, on):
        return self.ask(ARM, k12=ARM_MAGIC, k13=int(on)).get(14)

    def write(self, it):
        raw, token = base64.b64decode(it["data"]), secrets.randbits(32) or 1
        assert zlib.crc32(raw) == it["crc"], "the bundle is damaged"
        begin = dict(k2=token, k5=it["kind"], k6=len(raw), k7=it["crc"], k8=it["name"].encode()[:63], k9=bytes.fromhex(it["cid"]), k11=it["idx"])
        begin.update(dict(k10=it["layout"], k14=it["vmap"]) if it["place"] == 0 else dict(k15=it["amp"]))
        try:
            assert self.gate(True) == 1, "the write gate did not open"
            r = self.ask(BEGIN, **begin)
            assert r.get(11) == it["idx"], f"BEGIN gave number {r.get(11)}"
            step = min(960, r.get(4) or 960)
            for o in range(0, len(raw), step):
                r = self.ask(PUT, k2=token, k3=o, k4=raw[o:o + step])
                assert r.get(3) == min(o + step, len(raw)), f"PUT at {o}: the Floor is at {r.get(3)}"
            r = self.ask(COMMIT, k2=token)
            for _ in range(400):
                if r.get(30) != 1:
                    break
                r = self.ask(INFO)
            assert r.get(30) != 3, f"the Floor's write failed: {r.get(32)}"
        except BaseException:
            try:
                self.ask(ABORT, k2=token)
            except Exception as e:
                print(f"     (ABORT: {e})")
            raise
        finally:
            print(f"     gate locked: {self.gate(False) == 0}")

    def read(self, n, length):
        out = b""
        while len(out) < length:
            out += self.ask(READ, k11=n, k3=len(out), k12=min(960, length - len(out)))
        return out


def same(e, it):
    return e is not None and (e["state"], e["kind"], e["cid"], e["amp"] or 0) == ("ok", it["kind"], it["cid"], it.get("amp", 0)) and \
        e["crc"] in (None, it["crc"])


def show(have):
    names = {0: "A2 Full", **{p: w for p, w in PLACES.values()}}
    for (n, p), e in sorted(have.items()):
        print(f"{n:3}  {names.get(p, p):8} {e['name']:20} {e['length']} B  {e['state']}")
    print(f"{len(have)} captures")


def on_floor(work):
    import unit_check as uc
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            return work(Store(u.open().lib))
        finally:
            u.close()


def dry_run(path):
    """The same writes on the firmware's own store code in the emulator (floor/test_store_versions.py's Floor), twice: a store never used,
    then the full one. Mac: HX_FLOOR_HXF = the stock file."""
    sys.path.insert(0, os.environ["FLOOR_SRC"])
    import test_store_versions as V
    fl = V.lite_floor()
    fl.idle(0)                                  # as on the unit: the first tick mounts the store or finds it never used

    class Lib:
        def request(self, cmd, params, timeout=None):
            assert cmd == CMD
            kind, val = fl.op(params)
            assert kind == "ok", f"refused: {val}"
            return val
    for _ in range(2):
        put_all(Store(Lib()), json.load(open(path)))


def put(path):
    items = json.load(open(path))
    on_floor(lambda st: put_all(st, items))


def put_all(st, items):
    i = st.info()
    print("before:", i)
    assert i["uptime_ok"], "the Floor takes writes from 2 minutes after its start on"
    assert i["mounted"] or i["idle"] == "blank", "the store is neither in use nor empty: not touched"
    assert i["versions"] in ("mounted", "blank"), "the version slots are neither in use nor empty: not touched"
    have = st.listing()
    for it in items:
        e = have.get((it["idx"], it["place"]))
        assert e is None or same(e, it), f"number {it['idx']} {it['what']} holds something else: {e}"
    for it in items:
        if (it["idx"], it["place"]) in have:
            print(f"{it['idx']:3}  {it['what']:8} {it['name']:20} there already")
            continue
        t = time.time()
        st.write(it)
        e = st.listing().get((it["idx"], it["place"]))
        assert same(e, it), f"not as sent: {e}"
        back = ""
        if it["place"] == 0:
            assert st.read(it["idx"], e["length"]) == base64.b64decode(it["data"]), "read back: other bytes"
            back = ", read back whole"
        print(f"{it['idx']:3}  {it['what']:8} {it['name']:20} stored, crc {it['crc']:08x}{back} ({time.time() - t:.1f} s)")
    print("after:", st.info())
    show(st.listing())


def main():
    a = sys.argv[1:]
    if a[:1] == ["pack"] and len(a) > 2:
        pack(a[1], a[2:])
    elif a == ["list"]:
        on_floor(lambda st: (print(st.info()), show(st.listing())))
    elif a[:1] == ["try"] and len(a) == 2:
        dry_run(a[1])
    elif a[:1] == ["put"] and len(a) == 2:
        put(a[1])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
