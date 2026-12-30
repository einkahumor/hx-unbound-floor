#!/usr/bin/env python3
"""Where is a Floor address in the Helix LT's or the Rack's main program, or in its DSP program?

The three models' 3.80.0 main programs (Entry 0) are one source linked three times. This tool lines two of them up with
everything a linker changes left out (branch targets, literal loads, addresses), and reads the other model's address of a
function from the line-up, and of data from the literals and calls the two have at the same place.

  relink.py FLOOR.hxf MODEL.hxf                        how much of the Floor's program lines up
  relink.py FLOOR.hxf MODEL.hxf 0x2808b668 ...         these addresses in the model
  relink.py FLOOR.hxf MODEL.hxf --map                  every hook and stock symbol of docs/firmware_map.json
  relink.py FLOOR.hxf MODEL.hxf --dsp                  how far each stretch of the DSP program (Entry 2) moved

How an address was found (`how`), strongest first:
  code     inside a run of equal instructions (the longest such run)
  refs     the places that have it in the Floor have this one in the model (`n` places; one is not enough for data)
  between  data without a reference of its own: the nearest ones below and above moved by the same distance
Anything else is None: look it up by hand. The DSP program is one source linked three times too, but nearly in place: whole
stretches moved by a few words, so there a stretch and its distance are the answer (class Dsp). Reads the files only; no address here has been tried on a unit by itself.
"""
import bisect
import collections
import hashlib
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "floor"), os.path.join(HERE, "..", "..", "tools")]
import dsp_opt_port  # noqa: E402
import patch_amp as pa  # noqa: E402
import stage_main as sm  # noqa: E402

STOCK = {"805caa03e8a30fd6ff7892f32ed5a9f4": "Floor", "7505704bd858864e38147e776b3cb7b2": "LT",
         "4ef2fdf2e5a45e80ccf3ccdf23cf017d": "Rack"}
ADDR = ((0x10000000, 0x10100000), (0x20000000, 0x20080000), (0x28000000, 0x2A000000))
GRAM = 10                    # halfwords that must be unique in both programs to start a run
GAP = 64                     # bytes between two such places that still make one run
FAR = 0x4000                 # `between`: how far the neighbours may be
LONG = 40                                    # halfwords: a run this long is no chance


VENEER = bytes.fromhex("5ff800f0")


# The screens (views) register at the start with VIEW_REGISTER(paint, handler, data), the panels (layers) likewise; each gets the
# next node of a pool, 0x18 bytes: {state, paint, handler, data, ..}. The same eight screens in the same order on all three;
# the LT registers one more before them (0x2808044a, called at 0x2811c950, the screens at 0x2811c958), the Rack one after them
# (0x28119d26, after 0x28119d08). The first layer is the panel with the title and the knobs on all three.
VIEW_REGISTER, VIEWS, VIEW_NODES, NODE = 0x2808A974, 8, 0x28175308, 0x18
BEFORE = {"LT": 1, "Rack": 0}
LAYER_NODES = 0x281737D0
# Other structs whose fields the sources name: (start, end). The start must be sure, and the sure places around a field must have
# moved as far as the start.
STRUCTS = ((0x28185254, 0x281852B8), (0x2818C104, 0x2818C21C), (0x284E03C0, 0x284E8C80), (0x281EE44C, 0x281EE480),
           (0x10086280, 0x10086A30),                                          # the task table
           (0x2818DBDC, 0x2818F624), (0x281B88D4, 0x281B9428),                # the home view's data, the knob panel's widgets
           (0x2819733C, 0x281973AC), (0x28180674, 0x281806CC), (0x281854A0, 0x281855B8),       # a title, a question's state, the tempo
           (0x2971D764, 0x2971DBD4))                                          # the widgets of a full-screen view (the tuner's)


def is_addr(v):
    return any(lo <= v < hi for lo, hi in ADDR)


def tokens(h):
    """The halfwords of a segment (it starts on a word) without what the linker chose."""
    n, t = len(h), h.copy()
    nx = np.append(h[1:], 0)
    for op in (0x4800, 0xA000):                                       # ldr rX, [pc, #]; adr rX
        i = (h & 0xF800) == op
        t[i] = h[i] & 0xFF00 | 0x10000
    i = np.nonzero((h == 0xF8DF) | (h == 0xF85F))[0]                  # ldr.w rX, [pc, #]
    i = i[i + 1 < n]
    t[i], t[i + 1] = 0x1F8DF, h[i + 1] & 0xF000 | 0x20000
    i = np.nonzero(((h & 0xF800) == 0xF000) & ((nx & 0x9000) == 0x9000))[0]        # bl, b.w
    i = i[i + 1 < n]
    t[i], t[i + 1] = 0x30000, h[i + 1] & 0xD000 | 0x30000
    i = np.nonzero(((h & 0xF800) == 0xF000) & ((nx & 0xD000) == 0x8000) & ((h & 0x0380) != 0x0380))[0]     # b<cond>.w
    i = i[i + 1 < n]
    t[i], t[i + 1] = h[i] & 0x03C0 | 0x60000, 0x60001
    i = np.nonzero(((h & 0xFB70) == 0xF240) & ((nx & 0x8000) == 0))[0]             # movw, movt
    i = i[i + 1 < n]
    t[i], t[i + 1] = h[i] & 0xFBF0 | 0x40000, h[i + 1] & 0x0F00 | 0x40000
    a = np.arange(0, n - 1, 2)
    v = h[a] | h[a + 1] << 16
    a = a[np.any([(v >= lo) & (v < hi) for lo, hi in ADDR], axis=0) & (t[a] >> 16 != 6) & (t[a] >> 16 != 3)]     # (not a branch's end)
    t[a], t[a + 1] = 0x50000, 0x50001
    return t


def branch(p, q):
    """The distance of a bl / b.w."""
    s = p >> 10 & 1
    o = s << 24 | (1 - (q >> 13 & 1 ^ s)) << 23 | (1 - (q >> 11 & 1 ^ s)) << 22 | (p & 0x3FF) << 12 | (q & 0x7FF) << 1
    return o - (1 << 25) if s else o


class Program:
    def __init__(self, path, built=False):
        self.md5 = hashlib.md5(open(path, "rb").read()).hexdigest()
        self.model = STOCK.get(self.md5)
        if not self.model and not built:
            raise SystemExit(f"{path}: not the stock 3.80.0 file of the Floor, LT or Rack (MD5 {self.md5})")
        data = pa.load_l6ia_from_any(path)[0]
        e0, self.e2_len = pa.get_entry_swapped(data, 0), len(pa.get_entry_swapped(data, 2))
        self.segs, self.parts = [], []
        for _, p, n, dst, _ in sm.segments(e0):
            b = bytes(e0[p:p + n]) + b"\0" * (n & 1)
            h = np.frombuffer(b, "<u2").astype(np.int64)
            self.segs.append((dst, b))
            self.parts.append((dst, h, tokens(h)))

    def rd(self, at, n):
        for d, b in self.segs:
            if d <= at and at + n <= d + len(b):
                return b[at - d:at - d + n]
        return None

    def part(self, at):
        return next(p for p in self.parts if p[0] <= at < p[0] + 2 * len(p[1]))

    def grams(self):
        """{hash of GRAM tokens that occur once in the program: its address}, as two arrays."""
        at, g = [], []
        for d, _, t in self.parts:
            n = len(t) - GRAM + 1
            z = np.zeros(n, dtype=np.uint64)
            with np.errstate(over="ignore"):
                for k in range(GRAM):
                    z = z * np.uint64(0x100000001B3) + t[k:k + n].astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(1)
            at.append(d + 2 * np.arange(n))
            g.append(z)
        at, g = np.concatenate(at), np.concatenate(g)
        o = np.argsort(g, kind="stable")
        at, g = at[o], g[o]
        one = np.append(True, g[1:] != g[:-1]) & np.append(g[1:] != g[:-1], True)
        return g[one], at[one]


Found = collections.namedtuple("Found", "at how n")


class Map:
    def __init__(self, floor, model):
        self.F, self.M = Program(floor), Program(model)
        assert self.F.model == "Floor" and self.M.model != "Floor", (self.F.model, self.M.model)
        self.runs = self._runs()
        self.code, self.views = {}, None
        for a, b, n in sorted(self.runs, key=lambda r: -r[2]):
            for x in range(n):
                self.code.setdefault(a + 2 * x, (b + 2 * x, n))
        self.refs = self._refs()
        sure = sorted((v, c[0]) for v, c in self.refs.items() if c and (c[1] >= 2 or c[2] >= LONG))
        self.sure = [(v, w) for i, (v, w) in enumerate(sure)              # (two instructions can read as a pointer: such a
                     if any(b - a == w - v for a, b in sure[max(0, i - 4):i + 5] if a != v)]     # one has no company)

    def _runs(self):
        g1, a1 = self.F.grams()
        g2, a2 = self.M.grams()
        _, i, j = np.intersect1d(g1, g2, return_indices=True)
        fl, mo = a1[i], a2[j]
        o = np.argsort(fl)
        fl, mo, k, out = fl[o], mo[o], 0, set()
        while k < len(fl):
            j = k
            while j + 1 < len(fl) and fl[j + 1] - fl[j] <= GAP and mo[j + 1] - mo[j] == fl[j + 1] - fl[j]:
                j += 1
            (d, _, t), (e, _, u) = self.F.part(int(fl[k])), self.M.part(int(mo[k]))
            x, y, n = (int(fl[k]) - d) // 2, (int(mo[k]) - e) // 2, (int(fl[j]) - int(fl[k])) // 2 + GRAM
            while x and y and t[x - 1] == u[y - 1]:
                x, y, n = x - 1, y - 1, n + 1
            while x + n < len(t) and y + n < len(u) and t[x + n] == u[y + n]:
                n += 1
            out.add((d + 2 * x, e + 2 * y, n))
            k = j + 1
        return sorted(out)

    def _refs(self):
        """{Floor address: {the model's: [places, the longest run one is in]}} from literals and calls at places that line up.
        Small functions that differ only in a literal line up in the wrong order now and then: the longest run decides."""
        out = collections.defaultdict(dict)

        def add(v, w, n):
            if (self.F.rd(v & ~1, 2) is None) != (self.M.rd(w & ~1, 2) is None):     # (two literals in another order: a
                return                                                                # variable is no code)
            c = out[v].setdefault(w, [0, 0])
            c[0], c[1] = c[0] + 1, max(c[1], n)
        for a, (b, n) in self.code.items():
            p, q = self.F.rd(a, 4), self.M.rd(b, 4)
            if not p or not q:
                continue
            if not a & 3 and not b & 3:
                v, w = struct.unpack("<I", p)[0], struct.unpack("<I", q)[0]
                if is_addr(v) and is_addr(w):
                    add(v, w, n)
            (p, p2), (q, q2) = struct.unpack("<2H", p), struct.unpack("<2H", q)
            if p & 0xF800 == 0xF000 == q & 0xF800 and p2 & 0x9000 == 0x9000 == q2 & 0x9000:
                add(a + 4 + branch(p, p2) | 1, b + 4 + branch(q, q2) | 1, n)
        self.base = {v: max(out[v].items(), key=lambda x: x[1][1])[0] for v in (VIEW_NODES, LAYER_NODES)}      # (the longest run's)
        return {v: self._pick(c) for v, c in out.items()}

    @staticmethod
    def _pick(c):
        """-> (the model's address, places, longest run) of what the refs say, or None: most places, or by far the longest run."""
        o = sorted(c.items(), key=lambda x: (-x[1][0], -x[1][1]))
        (w, (k, n)), rest = o[0], o[1:]
        if k * 4 >= 3 * sum(x[0] for x in c.values()) or k >= 4 and k >= 4 * rest[0][1][0]:
            return w, k, n
        o = sorted(c.items(), key=lambda x: -x[1][1])
        (w, (k, n)), second = o[0], o[1][1][1]
        return (w, 1, n) if n >= LONG and n >= 3 * second else None

    def __call__(self, v):
        """The model's address of the Floor's v -> Found or None. The Thumb bit stays as given."""
        if self.F.rd(v & ~1, 2) is None:
            if self.views is None:
                self.views = self.screens()
            for a, k, b in self.views:
                if a <= v <= k:
                    return Found(v + b - a, "screen", 1)
            if VIEW_NODES <= v < VIEW_NODES + 8 + VIEWS * NODE:
                return Found(self.base[VIEW_NODES] + v - VIEW_NODES + BEFORE[self.M.model] * NODE * (v >= VIEW_NODES + 8), "node", 1)
            if LAYER_NODES <= v < LAYER_NODES + 8 + NODE:
                return Found(self.base[LAYER_NODES] + v - LAYER_NODES, "node", 1)
        c = self.refs.get(v) or self.refs.get(v | 1) or (self.refs.get(v & ~1) if v & 1 else None)
        run = self.code.get(v & ~1)
        inside = self.F.rd(v & ~1, 2) is not None
        if c:
            w, k, n = c
            w = w & ~1 | v & 1 if (inside or v & 1) else w
            if run and run[0] | v & 1 != w:
                return Found(run[0] | v & 1, "code", run[1]) if run[1] >= 40 and run[1] > 8 * k else None
            if inside or k > 1 or n >= LONG or self._as_near(v, w):
                return Found(w, "refs", k)
        if run:
            return Found(run[0] | v & 1, "code", run[1])
        r = None if inside else self._between(v)
        if r and any(a < v < e and self(a) and self(a).at - a == r.at - v for a, e in STRUCTS):
            return Found(r.at, "struct", 1)
        return None

    def _between(self, v):
        """Data outside the image that no code names: the distance of the sure places on both sides. A GUESS, right for a field
        of a struct, wrong for an object of its own: taken only for STRUCTS."""
        i = bisect.bisect_left(self.sure, (v, 0))
        if 0 < i < len(self.sure):
            (a, b), (c, d) = self.sure[i - 1], self.sure[i]
            if b - a == d - c and v - a <= FAR and c - v <= FAR:
                return Found(v + b - a, "between", 2)
        return None

    def _registered(self, p, fn):
        """[(call, {r0: .., r1: .., r2: ..}, the literals after it)] of the calls of `fn` in the function that has most of them."""
        calls = []
        for d, b in p.segs:
            h = struct.unpack(f"<{len(b) // 2}H", b[:len(b) & ~1])
            calls += [d + 2 * i for i in range(len(h) - 1) if h[i] & 0xF800 == 0xF000 and h[i + 1] & 0xD000 == 0xD000
                      and d + 2 * i + 4 + branch(h[i], h[i + 1]) == fn]
        groups = []
        for c in calls:
            if groups and c - groups[-1][-1] <= 0x200:
                groups[-1].append(c)
            else:
                groups.append([c])
        first, out = max(groups, key=len)[0], []

        def literals(lo, hi):
            regs = {}
            for x in range(lo, hi, 2):
                h, h2 = struct.unpack("<2H", p.rd(x, 4))
                rd, off = (h >> 8 & 7, (h & 255) * 4) if h & 0xF800 == 0x4800 else (h2 >> 12, h2 & 0xFFF) if h == 0xF8DF else (None, 0)
                if rd is not None:
                    regs[rd] = struct.unpack("<I", p.rd((x + 4 & ~3) + off, 4))[0]
            return regs
        for c in max(groups, key=len):
            out.append((c, literals(max(c - 20, out[-1][0] + 4 if out else first - 20), c), literals(c + 4, c + 20)))
        return out

    def screens(self):
        """The screens (views) in the order they register at the start, from both programs: [(the Floor's data, its end, the
        model's data)] where the data has the same size, and how many register before them on the model. A view's data ends at
        the word that keeps its node, written right after the call."""
        both = []
        for p, fn in ((self.F, VIEW_REGISTER), (self.M, self(VIEW_REGISTER | 1).at & ~1)):
            rows, r = [], self._registered(p, fn)
            for k, (_, regs, after) in enumerate(r[:VIEWS]):
                keeps = [x for x in after.values() if regs.get(2) and regs[2] < x <= regs[2] + 0x4000]
                rows.append((regs.get(2), min(keeps) if keeps else None))
            both.append(rows)
        return [(a, k, b) for (a, k), (b, m) in zip(*both) if a and b and k and m and k - a == m - b]

    def _as_near(self, v, w):
        """Did data with a single reference move as far as a sure neighbour? (Four such places disagreed with LoyK's LT port.)"""
        i = bisect.bisect_left(self.sure, (v, 0))
        return any(abs(a - v) <= FAR and b - a == w - v for a, b in self.sure[max(i - 1, 0):i + 2] if a != v)

    def veneer(self, v):
        """A long call's stub (`ldr.w pc, [pc, #-0]` and its word; v: the stub or its word): the model's, by the function it
        jumps to. None if v is no stub or the model has no or several stubs for that function."""
        at = v if self.F.rd(v, 4) == VENEER else v - 4
        if at & 3 or self.F.rd(at, 4) != VENEER:
            return None
        to = self(struct.unpack("<I", self.F.rd(at + 4, 4))[0])
        hits = [d + i for d, b in self.M.segs for i in range(0, len(b) - 7, 4)
                if b[i:i + 4] == VENEER and to and struct.unpack_from("<I", b, i + 4)[0] == to.at]
        return Found(hits[0] + v - at, "veneer", 1) if len(hits) == 1 else None

    def call(self, site, near):
        """The model's place of the `bl` at the Floor's `site`: the one call of the same function within `near` bytes of where
        the code around it went. None if there are several."""
        def target(p, a):
            h = struct.unpack("<2H", p.rd(a, 4) or b"\0\0\0\0")
            return a + 4 + branch(*h) if h[0] & 0xF800 == 0xF000 and h[1] & 0xD000 == 0xD000 else None
        to = target(self.F, site) and self(target(self.F, site) | 1)
        guess = [self(site + d).at - d for d in range(-near, near, 2) if self(site + d) and self(site + d).how == "code"]
        if not to or not guess:
            return None
        hits = [a for a in range(min(guess) - near & ~1, max(guess) + near, 2) if (target(self.M, a) or 0) | 1 == to.at]
        return Found(hits[0], "call", 1) if len(hits) == 1 else None

    def same_call(self, site):
        """The model's place of the `bl` at the Floor's `site` when a compiler put the function's blocks in another order: the
        k-th of its n calls of one function is the k-th there. One call there for several of the Floor's: that one. None else."""
        def is_bl(x, y):
            return x & 0xF800 == 0xF000 and y & 0xD000 == 0xD000

        def ends(p):
            out = {0}
            for d, b in p.segs:
                h = struct.unpack(f"<{len(b) // 2}H", b[:len(b) & ~1])
                out |= {d + 2 * i + 4 + branch(h[i], h[i + 1]) for i in range(len(h) - 1) if is_bl(h[i], h[i + 1])}
            return sorted(out)

        def calls(p, a, b, to):
            h = [struct.unpack("<2H", p.rd(x, 4)) for x in range(a, b, 2)]
            return [a + 2 * i for i, (x, y) in enumerate(h) if is_bl(x, y) and a + 2 * i + 4 + branch(x, y) == to]
        h = struct.unpack("<2H", self.F.rd(site, 4) or b"\0\0\0\0")
        if not is_bl(*h):
            return None
        self.ends = getattr(self, "ends", None) or (ends(self.F), ends(self.M))
        goal = site + 4 + branch(*h)
        k = bisect.bisect_right(self.ends[0], site)
        a, b = self.ends[0][k - 1], self.ends[0][k]
        to, start = self(goal | 1), self(a | 1)
        if not to or not start or b - a > 0x4000:
            return None
        c = start.at & ~1
        k = bisect.bisect_right(self.ends[1], c)
        f, g = calls(self.F, a, b, goal), calls(self.M, c, self.ends[1][k], to.at & ~1)
        if site not in f or len(g) not in (1, len(f)):
            return None
        at = g[0] if len(g) == 1 else g[f.index(site)]
        return Found(at, f"call {f.index(site) + 1} of {len(f)} of {goal:#x} in {a:#x}" + (", one there" if len(g) < len(f) else ""), len(g))

    def same_shape(self, v, n, at=None):
        """Do the n bytes at the Floor's v and at the model's place read the same but for what a linker changes?"""
        f = Found(at, "given", 0) if at else self(v)
        if not f or not self.F.rd(v & ~1, n) or not self.M.rd(f.at & ~1, n):
            return False
        (d, _, t), (e, _, u) = self.F.part(v & ~1), self.M.part(f.at & ~1)
        x, y = ((v & ~1) - d) // 2, ((f.at & ~1) - e) // 2
        return list(t[x:x + (n + 1) // 2]) == list(u[y:y + (n + 1) // 2])


class Dsp:
    """The DSP program (Entry 2) of the Floor against the model's: stretches of (first, end, distance), for the program in
    16-bit parcels (dsp_opt_port.pm_parcel) and for the data in 32-bit words. Inside a stretch every unique run of `gram`
    equal units has the same distance; between two stretches the address is None."""

    def __init__(self, floor, model):
        self.F, self.M = self._read(floor), self._read(model)
        self.program = self._stretches(self.F[0], self.M[0], 9)
        self.data = self._stretches(self.F[1], self.M[1], 4)
        self.loads = collections.defaultdict(collections.Counter)       # {number: {the model's: places}} of `R = number` loads
        self.words = collections.defaultdict(collections.Counter)       # the same for every address of a data word in the code
        f, g = self.F[0], self.M[0]
        for a in f:
            b = self(a)
            if b is not None and f[a] & 0xFF00 == 0x0F00 == g.get(b, 0) & 0xFF00 and f[a] == g[b]:
                v, w = ((p.get(x + 1, 0) << 16 | p.get(x + 2, 0)) for p, x in ((f, a), (g, b)))
                if v >= 0x8C000:
                    self.loads[v][w] += 1
            if b is not None:
                for hi, lo in ((a, a + 1), (a + 1, a)):                  # (short code has the high half first, 48-bit code last)
                    if 0xB <= f.get(hi, 0) <= 0xE and lo in f:
                        self.words[f[hi] << 16 | f[lo]][g.get(b + hi - a, 0) << 16 | g.get(b + lo - a, 0)] += 1

    @staticmethod
    def _read(path):
        e2 = pa.l6ia.swap32(pa.get_entry_swapped(pa.load_l6ia_from_any(path)[0], 2))
        ldr = dsp_opt_port.Ldr(e2)
        w, i, data, top, code = struct.unpack("<%dI" % (len(e2) // 4), e2), 384, {}, 0, 0
        while w[i] != 0:
            tag, n, at = w[i:i + 3]
            if tag in (1, 2, 4) and 0xE0000 <= at < 0xE8000:                 # (1, 2: cleared words)
                top = max(top, at + n)
            if 0x300000 <= at < 0x328000:                                    # (up to heap c)
                code = max(code, at + n)
            if tag == 4:
                data.update((at + k, w[i + 3 + k]) for k in range(n))
            i += 3 + dsp_opt_port.nwords(tag, n)
        return {p: ldr.get(p) for p in ldr.where}, data, top, code

    @staticmethod
    def _stretches(f, g, gram):
        def once(d):
            out = {}
            for a in d:
                key = tuple(d.get(a + i) for i in range(gram))
                if None not in key:
                    out[key] = None if key in out else a
            return {k: a for k, a in out.items() if a is not None}
        gf, gg, out = once(f), once(g), []
        for a, b in sorted((a, gg[k]) for k, a in gf.items() if k in gg):
            if out and out[-1][2] == b - a and a - out[-1][1] < 400:
                out[-1][1], out[-1][3] = a + gram, out[-1][3] + 1
            else:
                out.append([a, a + gram, b - a, 1])
        merged = []
        for a, b, o, n in out:
            if n < 12:                                  # (a chance match: a table's row, a loop's end)
                continue
            if merged and merged[-1][2] == o:
                merged[-1][1] = b
            else:
                merged.append([a, b, o])
        return [tuple(r) for r in merged]

    def __call__(self, at, data=False):
        return next((at + o for a, b, o in (self.data if data else self.program) if a <= at < b), None)

    def number(self, v):
        """The model's number for one the Floor's DSP code loads (heap ends, buffers, tables) -> Found or None."""
        c = self.loads.get(v)
        if not c:
            return None
        (w, k), = c.most_common(1)
        return Found(w, "loads", k) if k * 4 >= 3 * sum(c.values()) else None

    def word(self, v):
        """The model's address of a data word (0xB0000..0xEFFFF) that the Floor's DSP code names -> Found or None."""
        c = self.words.get(v)
        if not c:
            return None
        (w, k), = c.most_common(1)
        return Found(w, "words", k) if k * 4 >= 3 * sum(c.values()) else None

    def ends(self):
        """Where Block 3's static data ends: (the Floor's, the model's)."""
        return self.F[2], self.M[2]

    def code_ends(self):
        """Where the program's code in DDR2 (from 0x300000 on) ends: (the Floor's, the model's)."""
        return self.F[3], self.M[3]

    def registry(self, prim):
        """(the Floor's address, the model's) of a primitive's row (8 words from 0x200000, the id first)."""
        return tuple(next((a for a in range(0x200000, 0x200A00, 8) if d.get(a) == prim), None) for d in (self.F[1], self.M[1]))


def floor_places():
    """[(address, bytes, what)] of the main program in docs/firmware_map.json: hooks and stock symbols."""
    m = json.load(open(os.path.join(HERE, "..", "docs", "firmware_map.json"), encoding="utf-8"))
    hooks = [(int(h["addr"], 16), int(h.get("len", 2)), f"{h['owner']}: {h['id']}") for h in m["hooks"]
             if h["space"] == "arm" and "addr" in h]
    return hooks, [(int(s["addr"], 16), 2, s["name"]) for s in m["stock_symbols"]]


def main(argv):
    if argv[2:] == ["--dsp"]:
        d = Dsp(argv[0], argv[1])
        for what, runs, units in (("program", d.program, d.F[0]), ("data", d.data, d.F[1])):
            print(f"{what}: {sum(any(a <= u < b for a, b, _ in runs) for u in units):,} of {len(units):,} units in {len(runs)} stretches")
            for a, b, o in runs:
                print(f"  {a:#x}..{b:#x}  {o:+#x}")
        return
    m = Map(argv[0], argv[1])
    if argv[2:] == ["--map"]:
        hooks, symbols = floor_places()
        gone = collections.Counter()
        for what, places in (("hooks", hooks), ("stock symbols", symbols)):
            places = [p for p in places if is_addr(p[0])]
            found = [(p, m(p[0])) for p in places]
            print(f"{what}: {sum(f is not None for _, f in found)} of {len(found)} found in the {m.M.model}")
            for (at, n, name), f in found:
                if f is None:
                    gone[name.split(":")[0]] += what == "hooks"
                    print(f"  not found  {at:#x}  {name}")
                elif what == "hooks" and m.F.rd(at, n) and not m.same_shape(at, n):
                    print(f"  differs    {at:#x} -> {f.at:#x} ({f.how})  {name}")
        return
    if argv[2:]:
        for x in argv[2:]:
            f = m(int(x, 0))
            print(f"{int(x, 0):#x} -> " + (f"{f.at:#x}  {f.how} {f.n}" if f else "not found"))
        return
    for d, h, _ in m.F.parts:
        print(f"segment {d:#x}: {100 * sum(d + 2 * x in m.code for x in range(len(h))) / len(h):.1f}% of {2 * len(h):,} bytes line up")


if __name__ == "__main__":
    main(sys.argv[1:])
