"""Scripted unit checks (roadmap #3, docs/UNIT_CHECKS_PLAN.md): run a suite of checks against the Floor after a flash
and write a report (PASS / FAIL / SKIP / MANUAL / ERROR per check, screenshots beside it). Runs on the Pi or a Mac with
the Floor on USB; needs a build with NAM_SCREEN_MIRROR=1 (every HX Unbound build).

  unit_check.py run [--suite R] [--expect-tag CE1] [--ref DIR] [--out DIR] [--only NAME ...]
  unit_check.py list                       the checks, by suite
  unit_check.py ref DIR                    save the reference screenshots (home view) from a known-good build

Suites:
  R  read-only: changes nothing on the unit (no presses, no preset or setting writes). Reads the build tag from SDRAM
     (mirror peek), takes screenshots, reads the current preset, the setlists and settings 158 / 120.
  E  interactive, edit buffer only (never a save): loads the scratch preset (the last of the last setlist), builds a
     test preset there (Hard Gate Key + Hard Gate Key Stereo), drives the controls (floor_input), reads back and
     compares screenshots; at the end loads the preset that was on before (its unsaved edits are lost: the scratch
     select already dropped them).
  A, P (planned, see the plan): audio (Behringer Wing), power-cycle (Shelly 1).

The Floor's USB link takes one program at a time: on the Pi the runner stops the services that hold it (UNIT_CHECK_SERVICES,
default "hxbridge-usb fretwire-serve"; "" stops nothing) and starts again the ones it stopped. Settings go through
Fretwire's tool (FRETWIRE, as flasher/pi_settings.py), with the runner's own session closed meanwhile.
Exit: 0 every check PASS / SKIP / MANUAL, 1 any FAIL or ERROR, 2 the unit didn't answer at all.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "hx"))

PASS, FAIL, SKIP, MANUAL, ERROR = "PASS", "FAIL", "SKIP", "MANUAL", "ERROR"
WIDTH, HEIGHT = 800, 480
HPM, KLO = 158, 120                                  # Headphones Monitor, Key Listen Output (pi_settings.py)
HPM_RANGE, KLO_RANGE = range(1, 12), range(1, 5)     # our builds' values; stock 158 is 1..3, stock 120 unused
TAG_WINDOWS = (0x280c0000, 0x28100000, 0x28040000, 0x28140000)   # CE1: "CE1 Firmware ..." 0x280c422c, "CE1" 0x28114f60
TAG_MARK = b"Firmware 3.80.0"
FRETWIRE = os.environ.get("FRETWIRE", os.path.expanduser("~/fretwire/target/release/fretwire"))
SETTING_LINE = re.compile(r"^(\d+) = (\S+)\s+\[(\w+)\]", re.M)
SETTING_NONE = re.compile(r"^(\d+): no value", re.M)
DEFAULT_SERVICES = "hxbridge-usb fretwire-serve"


class Skip(Exception):
    pass


class Fail(Exception):
    pass


# --------------------------------------------------------------------------- the unit

class Unit:
    """The Floor, through the existing tools; opens the USB session on first use. Every reader here is read-only."""

    def __init__(self, ctl_factory=None, fretwire=FRETWIRE, run=subprocess.run):
        self._factory, self.ctl = ctl_factory, None
        self.fretwire, self._run = fretwire, run

    def open(self):
        if self.ctl is None:
            if self._factory is None:
                import usb_backend  # noqa: F401  (libusb on Windows: libusb-package)
                import hx_ctl
                self._factory = lambda: hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
            self.ctl = self._factory()
        return self.ctl

    def close(self):
        self._input = None
        if self.ctl is not None:
            try:
                self.ctl.close()
            finally:
                self.ctl = None

    # -- suite E: these change the unit's state (preset selection, the edit buffer, UI events); never a save
    def select(self, setlist, preset):
        """Load preset (0..127 within the setlist): unsaved edits of the current preset are dropped."""
        return self.open().select(preset, setlist=setlist, settle=1.0)

    def get_blob(self):
        return self.open().get_preset_blob()

    def set_blob(self, blob):
        self.open().set_preset_blob(blob, settle=1.0)

    def add_block(self, slot, model):
        """HX Edit's add-block (editor command 39, as Fretwire's edit::add_block) at wire slot `slot`: the unit fills in
        the model's defaults itself, as the picker does. Returns the unit's answer (the new block)."""
        r = self.open().ed.request(39, {98: slot, 99: {19: 6, 20: {24: {23: False, 25: model, 26: -1}, 9: 1, 10: True}}},
                                   timeout=10)
        time.sleep(0.5)
        return r

    def settle(self, seconds):
        """Let the screen catch up (the DSP meter after an add)."""
        time.sleep(seconds)

    def touch_held(self, fs, seconds=1.2):
        """A long footswitch touch with the screen taken while still touched (owner 2026-12-18: Bypass Assign's window
        is very short) and again just after the release: (held frame, after frame)."""
        import floor_input
        if getattr(self, "_input", None) is None:
            self._input = floor_input.Input(ctl=self.open())
        inp, code = self._input, floor_input.TOUCH[fs]
        inp.event(floor_input.KEY, code, floor_input.PRESS)
        inp.wait(seconds)
        inp.event(floor_input.KEY, code, floor_input.HOLD)
        time.sleep(0.15)
        try:
            held = self.frame()
        finally:
            inp.event(floor_input.KEY, code, floor_input.RELEASE)
        time.sleep(0.2)
        return held, self.frame()

    def events(self, steps, force=False):
        """floor_input steps in its `do` form (press:home turn:joy:1 ...); refused controls (save, FS6 mode, the
        preset knob) stay refused unless force (only E/touch_assign forces, for FS6)."""
        import floor_input
        if getattr(self, "_input", None) is None:
            self._input = floor_input.Input(ctl=self.open())
        self._input.force = force
        try:
            floor_input.run_steps(self._input, floor_input.colon_steps(steps))
        finally:
            self._input.force = False
        time.sleep(0.6)                                 # the screen catches up

    def frame(self):
        import floor_mirror
        return floor_mirror.Mirror(self.open()).frame()

    def peek(self, base):
        """One 768,000-byte SDRAM window (floor_peek), then the mirror back to the screen."""
        import floor_peek
        pk = floor_peek.Peek(self.open())
        try:
            return pk.window(base)
        finally:
            pk.screen()

    def current(self):
        return self.open().current()

    def preset_names(self, setlist):
        return list_names(self.open().preset_list(setlist))

    def settings(self, ids):
        """{id: int | text | None} through Fretwire's tool; our own session is closed meanwhile (one USB owner)."""
        if not os.path.exists(self.fretwire):
            raise Skip(f"Fretwire's tool not found at {self.fretwire} (FRETWIRE=...)")
        self.close()
        out = {}
        for sid in ids:
            p = self._run([self.fretwire, "setting-get", str(sid)], capture_output=True, text=True, timeout=30)
            out[sid] = parse_setting(sid, p.stdout + p.stderr)
        return out


def list_names(lst):
    """Librarian 0x01's answer -> [(index, name)], sorted. The Floor answers {index: b'name\\0'} (hx_ctl.preset_names
    expects the Stomp's {index: {0x6d: name, ...}}); the index runs across setlists: setlist n holds 128 n .. 128 n + 127."""
    out = []
    for e in lst or []:
        if isinstance(e, dict):
            for idx, info in e.items():
                if isinstance(info, dict):
                    info = info.get(0x6d)
                if isinstance(info, (bytes, bytearray)):
                    info = info.split(b"\0", 1)[0].decode("utf-8", "replace")
                out.append((idx, info))
    return sorted(out)


def preset_label(idx):
    """A preset index within its setlist (0..127) -> the Floor's bank label: 0 -> 01A, 127 -> 32D."""
    n = idx % 128
    return f"{n // 4 + 1:02d}{'ABCD'[n % 4]}"


def parse_setting(sid, text):
    for m in SETTING_LINE.finditer(text):
        if int(m.group(1)) == sid:
            if m.group(3) == "int" and re.fullmatch(r"-?\d+", m.group(2)):
                return int(m.group(2))
            return f"{m.group(2)} [{m.group(3)}]"
    for m in SETTING_NONE.finditer(text):
        if int(m.group(1)) == sid:
            return None
    raise Fail(f"setting {sid}: unreadable answer: {text.strip().splitlines()[-1] if text.strip() else 'no output'}")


def find_tag(data):
    """The build tag from a memory window holding "<TAG> Firmware 3.80.0": the printable word before the mark.
    '' for the stock (untagged) string, None when the window doesn't hold the mark."""
    i = data.find(TAG_MARK)
    if i < 0:
        return None
    if i == 0 or data[i - 1] != 0x20:
        return ""
    j = i - 1
    while j > 0 and 0x21 <= data[j - 1] < 0x7f and i - j < 16:
        j -= 1
    return data[j:i - 1].decode("ascii")


def screen_stats(a):
    """(height, width, distinct colours in a coarse sample): a blank or stuck frame has one or two."""
    h, w = a.shape[:2]
    sample = a[::16, ::16].reshape(-1, a.shape[2])
    return h, w, len({tuple(int(v) for v in px) for px in sample})


def diff_ratio(a, b, tol=24):
    """The share of pixels whose largest channel difference is over tol."""
    import numpy as np
    if a.shape != b.shape:
        return 1.0
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    return float((d > tol).mean())


def save_png(a, path):
    """(h, w, 3) uint8 -> an 8-bit RGB PNG, filter 0 (as floor_mirror.png, without its USB imports)."""
    import struct
    import zlib
    h, w, _ = a.shape
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    return path


def load_png(path):
    """A PNG written by save_png (floor_mirror.png: 8-bit RGB, filter 0 on every row) -> (h, w, 3) uint8."""
    import struct
    import zlib
    import numpy as np
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Fail(f"{path}: not a PNG")
    pos, idat, w, h = 8, b"", 0, 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if (depth, ctype) != (8, 2):
                raise Fail(f"{path}: not 8-bit RGB (take references with unit_check.py ref)")
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    rows = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, 3 * w + 1)
    if rows[:, 0].any():
        raise Fail(f"{path}: filtered rows (take references with unit_check.py ref)")
    return rows[:, 1:].reshape(h, w, 3).copy()


# --------------------------------------------------------------------------- checks

CHECKS = []


def check(suite, name, doc):
    def wrap(fn):
        CHECKS.append({"suite": suite, "name": name, "doc": doc, "fn": fn})
        return fn
    return wrap


class Ctx:
    def __init__(self, unit, out, expect_tag=None, ref=None, say=print, force=False):
        self.unit, self.out, self.expect_tag, self.ref, self.say, self.force = unit, out, expect_tag, ref, say, force
        self.facts = {}

    def path(self, name):
        return os.path.join(self.out, name)


@check("R", "tag", "the build tag in SDRAM ('<TAG> Firmware 3.80.0', as Global Settings shows it) is the expected one")
def c_tag(ctx):
    for base in TAG_WINDOWS:
        tag = find_tag(ctx.unit.peek(base))
        if tag is not None:
            ctx.facts["tag"] = tag
            shown = tag or "(none: stock string)"
            if ctx.expect_tag is None:
                return PASS, f"tag {shown} (no --expect-tag given)"
            if tag != ctx.expect_tag:
                raise Fail(f"tag {shown}, expected {ctx.expect_tag}")
            return PASS, f"tag {tag}"
    raise Fail("no 'Firmware 3.80.0' string in the searched windows " + ", ".join(hex(b) for b in TAG_WINDOWS))


@check("R", "mirror", "the screen mirror answers with an 800 x 480 frame that isn't blank")
def c_mirror(ctx):
    a = ctx.unit.frame()
    h, w, colours = screen_stats(a)
    save_png(a, ctx.path("home.png"))
    ctx.facts["home"] = a
    if (h, w) != (HEIGHT, WIDTH):
        raise Fail(f"frame {w} x {h}, expected {WIDTH} x {HEIGHT}")
    if colours < 3:
        raise Fail(f"frame looks blank ({colours} colours in the sample); home.png saved")
    return PASS, f"{w} x {h}, {colours} colours in the sample; home.png"


@check("R", "screen_ref", "the screenshot matches the reference (from a known-good build) within 2 % of pixels")
def c_screen_ref(ctx):
    if not ctx.ref:
        raise Skip("no --ref given")
    ref = os.path.join(ctx.ref, "home.png")
    if not os.path.exists(ref):
        raise Skip(f"no {ref}")
    a = ctx.facts.get("home")
    if a is None:
        a = ctx.unit.frame()
        save_png(a, ctx.path("home.png"))
    r = diff_ratio(a, load_png(ref))
    if r > 0.02:
        raise Fail(f"{100 * r:.1f} % of pixels differ from {ref} (a different preset or view also does this)")
    return PASS, f"{100 * r:.2f} % of pixels differ"


@check("R", "current", "the current setlist / preset / name read back")
def c_current(ctx):
    c = ctx.unit.current()
    ctx.facts["current"] = {k: c.get(k) for k in ("setlist", "preset", "name")}
    if c.get("preset") is None:
        raise Fail(f"no preset in the answer: {c!r}")
    return PASS, f"setlist {c.get('setlist')} preset {c.get('preset')} \"{c.get('name')}\""


@check("R", "scratch", "the setlists are readable; the scratch preset (the last of the last setlist) is found")
def c_scratch(ctx):
    for setlist in range(7, -1, -1):
        names = ctx.unit.preset_names(setlist)
        if names:
            idx, name = names[-1]
            ctx.facts["scratch"] = {"setlist": setlist, "index": idx, "label": preset_label(idx), "name": name}
            return PASS, (f"scratch = setlist {setlist} {preset_label(idx)} (index {idx}) \"{name}\""
                          f" ({len(names)} presets in it)")
    raise Fail("no setlist answered with presets")


@check("R", "settings", "settings 158 (Headphones Monitor) and 120 (Key Listen Output) read and are in range")
def c_settings(ctx):
    got = ctx.unit.settings((HPM, KLO))
    ctx.facts["settings"] = got
    bad = [f"{sid} = {got.get(sid)!r}" for sid, rng in ((HPM, HPM_RANGE), (KLO, KLO_RANGE)) if got.get(sid) not in rng]
    if bad:
        raise Fail("out of range: " + ", ".join(bad))
    return PASS, f"158 = {got[HPM]}, 120 = {got[KLO]}"


MANUAL_R = [
    "Boot screen shows the tag (grey label) and the splash.",
    "Audio on phones, 1/4\" and XLR (until suite A has the Wing).",
]


# --------------------------------------------------------------------------- suite E (edit buffer, UI events)
# Learned on CE1 2026-12-18 (UNIT_CHECKS_PLAN.md, step 3): select() takes the preset within its setlist; the edit
# buffer's block list is the Stomp layout (20 entries: path A slots 1..8, path B 11..18); a joystick turn moves one
# row whatever its count; a footswitch isn't assigned to a block added from the picker; the edit buffer always reads
# Key Listen as Off (the save guard): Listen is checked on screen only.

HGK, HGKS = 382, 383                                  # Hard Gate Key, Hard Gate Key Stereo (preset ids)
HGK_KIND = 1
HGK_PARAMS = [-50.0, -60.0, 0.01, 0.01, 0.0, 0, 19.9, 20100.0, 0]   # the picker's defaults on CE1: Open .. Level,
#                                                    Key (int, Self), Low Cut, High Cut (Off), Key Listen (int, Off)
MSG = (0, 352, 400, 394)                              # the line under the paths: block title or a message
KNOB3 = (270, 394, 400, 424)                          # knob 3's value
UPPER = (0, 0, 800, 350)                              # the paths / the picker's columns
PATH_A = list(range(1, 9))


def crop(a, box):
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


def region_diff(a, b, box):
    return diff_ratio(crop(a, box), crop(b, box))


def decode(blob):
    import hx_ctl
    return hx_ctl.decode_preset(blob)


def path_a(blob, dsp=0):
    """{slot 0..7: (model id, enabled, params)} of path dsp+1's A row (dsp 0: key 0 -> 22, dsp 1: key 1 -> 22)."""
    _, sec = decode(blob)
    bl, out = sec[dsp][22], {}
    for slot, i in enumerate(PATH_A):
        body = bl[i].get(20)
        if bl[i].get(19) != 8 and isinstance(body, dict):
            out[slot] = (body.get(24, {}).get(25), body.get(10), list(body.get(11, {}).get(4) or []))
    return out


def wire_slot(dsp, slot):
    """HX Edit's slot number for edit commands (Fretwire, docs/helix-floor.md): dsp * 20 + the block list index; path
    1A slot 1 = 1, path 2A slot 1 = 21."""
    return dsp * 20 + PATH_A[slot]


def test_blob(blob, models=()):
    """The scratch preset's blob with every block slot of both paths (1A/1B, 2A/2B) emptied, then `models` (preset
    ids) on path 1A from slot 0 with Hard Gate Key's parameters (only the simulated unit in the tests uses models:
    on the unit E/load adds blocks with command 39)."""
    import hx_ctl
    magic, sec = decode(blob)
    for dsp in (0, 1):
        if isinstance(sec.get(dsp), dict) and isinstance(sec[dsp].get(22), list):
            bl = sec[dsp][22]
            for i in list(range(1, 9)) + list(range(11, 19)):
                bl[i] = {19: hx_ctl.EMPTY_TYPE, 20: None}
    for slot, mid in enumerate(models):
        hx_ctl.set_model(sec, 0, slot, mid, params=list(HGK_PARAMS), kind=HGK_KIND)
    return hx_ctl.encode_preset(magic, sec, like=blob)


def shot(ctx, name):
    a = ctx.unit.frame()
    save_png(a, ctx.path(name + ".png"))
    return a


def listen_on(ctx, name, tries=8):
    """Key Listen On on the selected block (knob page 2 showing): knob 3 in steps of 2 counts until its value changes on
    screen (CE1 2026-12-18, checks/e8: a fixed +4 was once lost: the encoder keeps part-steps between turns, the Key
    knob's first step took 2 counts, later ones 4). Counts past On do nothing on the two-value list. -> the frame."""
    before = ctx.unit.frame()
    a = before
    for _ in range(tries):
        ctx.unit.events(["turn:knob3:2"])
        a = ctx.unit.frame()
        if region_diff(before, a, KNOB3) > 0.01:
            break
    save_png(a, ctx.path(name + ".png"))
    return a


def need(ctx, key, why):
    if key not in ctx.facts:
        raise Skip(f"needs {why} (an earlier check didn't pass)")
    return ctx.facts[key]


@check("E", "scratch", "the scratch preset (last of the last setlist) loads; the preset that was on is noted to go back")
def e_scratch(ctx):
    if "scratch" not in ctx.facts:
        c_scratch(ctx)
    s = ctx.facts["scratch"]
    c = ctx.unit.current()
    if (c.get("raw") or {}).get("117") and not ctx.force:     # 0x75: the current preset has unsaved edits
        raise Fail(f"setlist {c.get('setlist')} {preset_label(c.get('preset') or 0)} \"{c.get('name')}\" has unsaved "
                   "edits: loading the scratch preset would drop them (save or discard them, or --force)")
    ctx.facts["origin"] = {"setlist": c.get("setlist"), "preset": c.get("preset"), "name": c.get("name")}
    ctx.unit.select(s["setlist"], s["index"] % 128)
    c = ctx.unit.current()
    if (c.get("setlist"), c.get("preset")) != (s["setlist"], s["index"] % 128):
        raise Fail(f"after select: setlist {c.get('setlist')} preset {c.get('preset')}")
    ctx.facts["scratch_ok"] = True
    shot(ctx, "e_scratch")
    return PASS, f"on setlist {s['setlist']} {s['label']}; back to setlist {ctx.facts['origin']['setlist']} " \
                 f"{preset_label(ctx.facts['origin']['preset'] or 0)} at the end"


@check("E", "picker", "model list: Dynamics -> Sidechain -> Hard Gate puts Hard Gate Key (382) in the empty slot")
def e_picker(ctx):
    need(ctx, "scratch_ok", "the scratch preset")
    ctx.unit.set_blob(test_blob(ctx.unit.get_blob(), []))       # paths empty: slot 1 selected, as on a new preset
    steps = ["press:home", "press:joy_press"] + ["turn:joy:-1"] * 12 + ["turn:joy:1"] * 3 + ["press:joy_right"] \
        + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * 3 + ["press:joy_right"] + ["turn:joy:-1"] * 4
    ctx.unit.events(steps)
    shot(ctx, "e_picker")
    ctx.unit.events(["press:joy_press", "press:home"])
    got = path_a(ctx.unit.get_blob())
    models = {s: m[0] for s, m in got.items()}
    if HGK not in models.values():
        raise Fail(f"path A after the picker: {models or 'empty'} (see e_picker.png)")
    params = next(p for m, _, p in got.values() if m == HGK)
    if len(params) != 9:
        raise Fail(f"Hard Gate Key with {len(params)} parameters, expected 9: {params}")
    note = ""
    if ctx.ref and os.path.exists(os.path.join(ctx.ref, "e_picker.png")):
        r = region_diff(load_png(ctx.path("e_picker.png")), load_png(os.path.join(ctx.ref, "e_picker.png")), UPPER)
        if r > 0.02:
            raise Fail(f"picker screen differs from the reference ({100 * r:.1f} %)")
        note = f"; screen {100 * r:.2f} % from the reference"
    return PASS, f"Hard Gate Key in slot {[s for s, m in models.items() if m == HGK][0] + 1}, defaults {params}{note}"


@check("E", "load", "HX Edit's add-block (command 39) puts Hard Gate Key + Hard Gate Key Stereo on path 1A; they read "
                    "back with the picker's defaults")
def e_load(ctx):
    need(ctx, "scratch_ok", "the scratch preset")
    ctx.unit.set_blob(test_blob(ctx.unit.get_blob()))      # both paths empty
    for slot, mid in ((0, HGK), (1, HGKS)):
        ctx.unit.add_block(wire_slot(0, slot), mid)
    ctx.unit.events(["press:home"])
    got = path_a(ctx.unit.get_blob())
    shot(ctx, "e_load")
    want = {0: HGK, 1: HGKS}
    if {s: m[0] for s, m in got.items()} != want:
        raise Fail(f"path 1A reads {({s: m[0] for s, m in got.items()})}, added {want}")
    for s, (mid, on, params) in got.items():
        if len(params) != 9 or not on or any(abs(a - b) > 1e-3 * max(1, abs(b)) for a, b in zip(params, HGK_PARAMS)):
            raise Fail(f"slot {s + 1} ({mid}): on={on} params {params}, the picker's defaults are {HGK_PARAMS}")
    ctx.facts["test_preset"] = True
    return PASS, "path 1A: slot 1 Hard Gate Key, slot 2 Hard Gate Key Stereo, both on, the picker's defaults"


@check("E", "bypass", "the Bypass key turns the selected block off and on again (read back)")
def e_bypass(ctx):
    need(ctx, "test_preset", "the test preset")
    before = path_a(ctx.unit.get_blob())
    ctx.unit.events(["press:bypass"])
    mid = path_a(ctx.unit.get_blob())
    shot(ctx, "e_bypass_off")
    ctx.unit.events(["press:bypass"])
    after = path_a(ctx.unit.get_blob())
    flipped = [s for s in before if before[s][1] != mid[s][1]]
    if len(flipped) != 1:
        raise Fail(f"{len(flipped)} blocks changed on the first press (expected 1)")
    s = flipped[0]
    if after[s][1] != before[s][1]:
        raise Fail(f"slot {s + 1} didn't come back on the second press")
    ctx.facts["selected"] = s
    return PASS, f"slot {s + 1}: {'on' if before[s][1] else 'off'} -> {'on' if mid[s][1] else 'off'} -> back"


@check("E", "knob", "knob 1 turns the selected block's first parameter (Open) and back (read back)")
def e_knob(ctx):
    s = need(ctx, "selected", "the selected block (E/bypass)")
    before = path_a(ctx.unit.get_blob())[s][2][0]
    ctx.unit.events(["turn:knob1:4"])
    mid = path_a(ctx.unit.get_blob())[s][2][0]
    ctx.unit.events(["turn:knob1:-4"])
    after = path_a(ctx.unit.get_blob())[s][2][0]
    if not mid > before:
        raise Fail(f"Open {before} -> {mid} after knob 1 +4 (expected up)")
    if not after < mid:                                  # the steps aren't symmetric (CE1: -50 -> -46.08 -> -49.92)
        raise Fail(f"Open {before} -> {mid} -> {after}: didn't come down after -4")
    return PASS, f"Open {before} -> {mid} -> {after}"


@check("E", "listen_clear", "Key Listen On (knob page 2, knob 3), then ACTION page 2 Clear Listen: Off again (screen)")
def e_listen_clear(ctx):
    need(ctx, "selected", "the selected block (E/bypass)")
    ctx.unit.events(["press:page_right"])
    off = shot(ctx, "e_listen_0_off")
    on = listen_on(ctx, "e_listen_1_on")
    ctx.unit.events(["press:action", "press:page_right"])
    shot(ctx, "e_listen_2_action")
    ctx.unit.events(["press:knob3"])
    cleared = shot(ctx, "e_listen_3_cleared")
    d_on, d_back, d_msg = region_diff(off, on, KNOB3), region_diff(off, cleared, KNOB3), region_diff(off, cleared, MSG)
    detail = f"knob 3 changed {100 * d_on:.0f} % on, {100 * d_back:.1f} % from Off after Clear; message line {100 * d_msg:.0f} %"
    if d_on < 0.01:
        raise Fail("Key Listen didn't change on screen: " + detail)
    if d_back > 0.02:
        raise Fail("not Off after Clear Listen: " + detail)
    if d_msg < 0.01:
        raise Fail("no 'Key Listen Off' message: " + detail)
    ctx.unit.events(["press:home"])
    return PASS, detail


@check("E", "exclusive", "Key Listen On on slot 1, then on slot 2 (the Stereo model): slot 1 reads Off again (screen)")
def e_exclusive(ctx):
    """CE1 2026-12-18 (checks/e4): selecting a block shows knob page 1; Key Listen is knob 3 of page 2."""
    if need(ctx, "selected", "the selected block (E/bypass)") != 0:
        raise Skip(f"the selected block is slot {ctx.facts['selected'] + 1}, the check starts from slot 1")
    ctx.unit.events(["press:home", "press:joy_right", "press:joy_left", "press:page_right"])   # slot 1, page 2
    s1_off = shot(ctx, "e_excl_0_s1_off")
    s1_on = listen_on(ctx, "e_excl_1_s1_on")
    ctx.unit.events(["press:joy_right", "press:page_right"])
    s2_off = shot(ctx, "e_excl_2_s2_off")
    s2_on = listen_on(ctx, "e_excl_3_s2_on")
    ctx.unit.events(["press:joy_left", "press:page_right"])
    s1_after = shot(ctx, "e_excl_4_s1_after")
    d = {"s1 on": region_diff(s1_off, s1_on, KNOB3), "s2 off": region_diff(s1_off, s2_off, KNOB3),
         "s2 on": region_diff(s1_on, s2_on, KNOB3), "s1 after": region_diff(s1_off, s1_after, KNOB3)}
    ctx.unit.events(["press:action", "press:page_right", "press:knob3", "press:home"])   # Clear Listen: all Off
    detail = ", ".join(f"{k} {100 * v:.1f} %" for k, v in d.items())
    if d["s1 on"] < 0.01:
        raise Fail("slot 1's Key Listen didn't turn On: " + detail)
    if d["s2 off"] > 0.02 or d["s2 on"] > 0.02:
        raise Fail("slot 2 didn't read Off, then On (e_excl_2/3): " + detail)
    if d["s1 after"] > 0.02:
        raise Fail("slot 1 still On after slot 2 turned On (not exclusive): " + detail)
    return PASS, "slot 2 On turned slot 1 Off (knob 3 vs slot 1's Off: " + detail + ")"


@check("E", "path2", "command 39 puts Hard Gate Key on path 2A (wire slot 21); joystick down selects it (Bypass "
                     "read back); Key Listen On there turns path 1's Off (screen); Clear Listen")
def e_path2(ctx):
    """CE1 2026-12-18 (checks/e5): path 2 is the preset's key 1 -> 22, wire slot = 20 + index (Fretwire)."""
    if need(ctx, "selected", "the selected block (E/bypass)") != 0:
        raise Skip(f"the selected block is slot {ctx.facts['selected'] + 1}, the check starts from slot 1")
    ctx.unit.add_block(wire_slot(1, 0), HGK)
    got = path_a(ctx.unit.get_blob(), dsp=1)
    if got.get(0, (None,))[0] != HGK:
        raise Fail(f"path 2A slot 1 reads {got.get(0, (None,))[0]} after add-block, expected {HGK}")
    ctx.unit.events(["press:home", "press:joy_right", "press:joy_left", "press:joy_down"])   # path 1 slot 1, then down
    before = path_a(ctx.unit.get_blob(), dsp=1)[0][1]
    ctx.unit.events(["press:bypass"])
    flipped = path_a(ctx.unit.get_blob(), dsp=1)[0][1] != before
    ctx.unit.events(["press:bypass"])
    shot(ctx, "e_path2_0_selected")
    if not flipped:
        raise Fail("joystick down didn't select path 2A's block (the Bypass key didn't toggle it; e_path2_0_selected.png)")
    ctx.unit.events(["press:page_right"])
    p2_off = shot(ctx, "e_path2_1_off")
    p2_on = listen_on(ctx, "e_path2_2_on")
    ctx.unit.events(["press:joy_up", "press:page_right"])               # path 1 slot 1
    p1_on = listen_on(ctx, "e_path2_3_p1_on")
    ctx.unit.events(["press:joy_down", "press:page_right"])             # path 2: must read Off now
    p2_after = shot(ctx, "e_path2_4_after")
    ctx.unit.events(["press:action", "press:page_right", "press:knob3", "press:home", "press:joy_up"])   # Clear
    #                                                     Listen, then path 1 selected again for the next checks
    d = {"p2 on": region_diff(p2_off, p2_on, KNOB3), "p1 on": region_diff(p2_on, p1_on, KNOB3),
         "p2 after": region_diff(p2_off, p2_after, KNOB3)}
    detail = ", ".join(f"{k} {100 * v:.1f} %" for k, v in d.items())
    if d["p2 on"] < 0.01:
        raise Fail("path 2's Key Listen didn't turn On: " + detail)
    if d["p1 on"] > 0.02:
        raise Fail("path 1's Key Listen didn't read On: " + detail)
    if d["p2 after"] > 0.02:
        raise Fail("path 2 still On after path 1 turned On (not exclusive across the DSPs): " + detail)
    return PASS, "path 2A block selected by joystick down; Listen On there, path 1 On turned it Off (" + detail + ")"


AMPS = (44, 35)                     # stock WhoWatt 100 / Soup Pro = real names Hiwatt DR103 / Supro S6616
#                                     (names/real_names.csv); CE1 picker: Amp -> Guitar, first two; type 17
KNOB6 = (675, 394, 800, 424)        # knob 6's value (Hard Gate Key: Key)
LABELS = (0, 428, 400, 478)         # knob names 1..3 (page 2: Low Cut, High Cut, Key Listen)
KEY_COUNTS = 4                      # knob counts per Key list entry (CE1 2026-12-18: 2 for the first, then 4)
KEY_ENTRIES = 20                    # Self, Guitar, Aux, Mic, Return 1..4, Digital L/R, ... Variax, Variax Mags
#                                     (docs/SIDECHAIN.md; a build that adds sources needs a new reference strip)


def selected_slot(ctx, dsp=0):
    """Which path-A slot the Bypass key toggles (the selected block): press it, read back, press again."""
    before = path_a(ctx.unit.get_blob(), dsp)
    ctx.unit.events(["press:bypass"])
    after = path_a(ctx.unit.get_blob(), dsp)
    flipped = [s for s in before if s in after and before[s][1] != after[s][1]]
    if flipped:
        ctx.unit.events(["press:bypass"])
    return flipped[0] if len(flipped) == 1 else None


@check("E", "amp", "two amps added (command 39): the Amp key selects one, then the other, then the first again (read "
                   "back by the Bypass key)")
def e_amp(ctx):
    need(ctx, "test_preset", "the test preset")
    for slot, mid in zip((2, 3), AMPS):
        ctx.unit.add_block(wire_slot(0, slot), mid)
    got = {s: m[0] for s, m in path_a(ctx.unit.get_blob()).items()}
    if (got.get(2), got.get(3)) != AMPS:
        raise Fail(f"path 1A after adding the amps: {got}")
    ctx.unit.events(["press:home"])
    seen = []
    for i in range(3):
        ctx.unit.events(["press:amp"])
        seen.append(selected_slot(ctx))
        shot(ctx, f"e_amp_{i}")
    ctx.facts["amps"] = True
    names = [None if s is None else s + 1 for s in seen]
    if any(s not in (2, 3) for s in seen) or seen[0] == seen[1] or seen[2] != seen[0]:
        raise Fail(f"selected after each Amp press: slots {names} (amps in slots 3, 4)")
    return PASS, f"Amp key selected slots {names[0]} -> {names[1]} -> {names[2]}"


@check("E", "key_labels", "Hard Gate Key's Key list, entry by entry (read back + a strip of knob 6's value), and page "
                          "2's knob names, against the reference strip")
def e_key_labels(ctx):
    need(ctx, "test_preset", "the test preset")
    for _ in range(8):                                  # select slot 1 (Hard Gate Key): left until the Bypass key
        s = selected_slot(ctx)                          # toggles it
        if s == 0:
            break
        ctx.unit.events(["press:joy_left"])
    else:
        raise Fail("couldn't select slot 1 (Hard Gate Key) with joystick left")
    ctx.unit.events(["press:home", "press:joy_right", "press:joy_left"])   # knob page 1
    first = path_a(ctx.unit.get_blob())[0][2][5]
    if first != 0:
        raise Fail(f"Key is {first}, expected Self (0) on a new block")
    strips, values = [crop(shot(ctx, "e_key_00"), KNOB6)], [0]
    for i in range(1, 40):
        ctx.unit.events([f"turn:knob6:{KEY_COUNTS}"])
        v = path_a(ctx.unit.get_blob())[0][2][5]
        if v == values[-1]:
            break                                       # the list's end
        values.append(v)
        strips.append(crop(ctx.unit.frame(), KNOB6))
    ctx.unit.events(["turn:knob6:-200", "press:page_right"])
    page2 = crop(shot(ctx, "e_key_page2"), LABELS)
    ctx.unit.events(["press:home"])
    import numpy as np
    w = max(page2.shape[1], strips[0].shape[1])
    pad = lambda a: np.pad(a, ((0, 0), (0, w - a.shape[1]), (0, 0)))   # noqa: E731
    strip = np.vstack([pad(a) for a in strips] + [pad(page2)])
    save_png(strip, ctx.path("e_key_labels.png"))
    if values != list(range(len(values))):
        raise Fail(f"Key read back {values}: not one entry per step")
    if len(values) != KEY_ENTRIES:
        raise Fail(f"{len(values)} Key entries (0..{values[-1]}), expected {KEY_ENTRIES} (e_key_labels.png)")
    detail = f"{len(values)} Key entries (0..{values[-1]}), e_key_labels.png"
    ref = os.path.join(ctx.ref or "", "e_key_labels.png")
    if not ctx.ref or not os.path.exists(ref):
        return PASS, detail + "; no reference yet: check the strip by eye, then copy it into the reference folder"
    r = load_png(ref)
    if r.shape != strip.shape:
        raise Fail(f"{detail}; the reference has {r.shape[0]} rows, this strip {strip.shape[0]} (a different list?)")
    h = strips[0].shape[0]                              # entry by entry: one wrong label is ~1/20 of the whole strip
    parts = [(f"entry {i}", i * h, (i + 1) * h) for i in range(len(strips))] + [("page 2 names", len(strips) * h,
                                                                                  strip.shape[0])]
    bad = [(n, diff_ratio(strip[a:b], r[a:b])) for n, a, b in parts]
    bad = [(n, d) for n, d in bad if d > 0.02]
    if bad:
        raise Fail(f"{detail}; differs from the reference: " + ", ".join(f"{n} {100 * d:.0f} %" for n, d in bad))
    return PASS, f"{detail}; every entry and the page 2 names as the reference"


METER_Y, METER_X = (25, 33), {1: (601, 649), 2: (687, 735)}   # inside the P1 / P2 boxes (CE1, NAM_DSP_METER;
#                                                             borders at x 600 / 649 and 686 / 735)


def meter_px(a, dsp_n):
    """How many columns of the P1 / P2 meter bar are lit (any colour: the bar may change colour under load)."""
    (y0, y1), (x0, x1) = METER_Y, METER_X[dsp_n]
    lit = a[y0:y1, x0:x1].max(axis=2) > 80
    return int(lit.any(axis=0).sum())


@check("E", "dsp_meter", "the DSP meter (P1 / P2 bars): empty 0 / 0; an amp on path 1 lights P1 only; the same amp on "
                         "path 2 lights P2 about as much; a second amp on path 1 lights more of P1 (screen)")
def e_dsp_meter(ctx):
    need(ctx, "scratch_ok", "the scratch preset")
    ctx.unit.set_blob(test_blob(ctx.unit.get_blob()))
    ctx.unit.events(["press:home"])
    ctx.unit.settle(1.0)

    def meters(name):
        a = shot(ctx, name)
        return meter_px(a, 1), meter_px(a, 2)

    steps = [("empty", meters("e_meter_0_empty"))]
    ctx.unit.add_block(wire_slot(0, 0), AMPS[0])
    ctx.unit.settle(1.0)
    steps.append(("amp on path 1", meters("e_meter_1_p1")))
    ctx.unit.add_block(wire_slot(1, 0), AMPS[0])
    ctx.unit.settle(1.0)
    steps.append(("same amp on path 2", meters("e_meter_2_p2")))
    ctx.unit.add_block(wire_slot(0, 1), AMPS[1])
    ctx.unit.settle(1.0)
    steps.append(("second amp on path 1", meters("e_meter_3_p1b")))
    detail = "; ".join(f"{n}: P1 {p1} px, P2 {p2} px" for n, (p1, p2) in steps)
    (e1, e2), (a1, a2), (b1, b2), (c1, c2) = (m for _, m in steps)
    if (e1, e2) != (0, 0):
        raise Fail("the meters aren't empty on an empty preset: " + detail)
    if not a1 > 0 or a2 != 0:
        raise Fail("an amp on path 1 should light P1 only: " + detail)
    if abs(b2 - a1) > 2 or b1 != a1:
        raise Fail("the same amp on path 2 should light P2 as much as P1 (P1 unchanged): " + detail)
    if not c1 > b1 or c2 != b2:
        raise Fail("a second amp on path 1 should light more of P1 (P2 unchanged): " + detail)
    return PASS, detail


WAH, WAH_PATH = 272, (12, 10)       # stock UK Wah 846 = real name Vox V846 (HD2_WahUKWah846Mono): Wah -> Mono, first;
#                                     the picker gives it EXP 1 -> Position. Checks go by model number, never by name


@check("E", "pedal", "a Wah from the picker (EXP 1 on Position): EXP 1 at 127 / 64 / 0 moves Position (read back)")
def e_pedal(ctx):
    need(ctx, "scratch_ok", "the scratch preset")
    ctx.unit.set_blob(test_blob(ctx.unit.get_blob(), []))
    up, down = WAH_PATH
    ctx.unit.events(["press:home", "press:joy_up", "press:joy_press"] + ["turn:joy:-1"] * up + ["turn:joy:1"] * down
                    + ["press:joy_right", "press:joy_right"])
    shot(ctx, "e_pedal_picker")
    ctx.unit.events(["press:joy_press", "press:home"])
    blob = ctx.unit.get_blob()
    where = [(dsp, slot) for dsp in (0, 1) for slot, m in path_a(blob, dsp).items() if m[0] == WAH]
    if len(where) != 1:
        found = {dsp: {s: m[0] for s, m in path_a(blob, dsp).items()} for dsp in (0, 1)}
        raise Fail(f"after the picker: {found}, expected one Wah {WAH} (e_pedal_picker.png)")
    dsp, slot = where[0]
    ctx.facts["wah"] = (dsp, slot)
    pos = {}
    for v in (127, 64, 0):
        ctx.unit.events([f"exp:exp1:{v}"])
        pos[v] = path_a(ctx.unit.get_blob(), dsp)[slot][2][0]
        shot(ctx, f"e_pedal_{v}")
    detail = f"Wah on path {dsp + 1}A slot {slot + 1}: " + ", ".join(f"EXP 1 {v} -> {p:.3f}" for v, p in pos.items())
    if abs(pos[127] - 1.0) > 0.01 or abs(pos[0]) > 0.01 or abs(pos[64] - 64 / 127) > 0.02:
        raise Fail("Position doesn't follow the pedal: " + detail)
    return PASS, detail


@check("E", "toe", "the toe switch turns E/pedal's Wah on / off (it follows EXP 1 / EXP 2): two presses flip it and "
                   "flip it back, so the pedal selection ends as it began (read back)")
def e_toe(ctx):
    """Owner 2026-12-18: the scribble strip above the pedal shows EXP 1 / EXP 2, but the mirror has only the main
    screen; the Wah the picker adds follows the toe switch (CE1, checks/e7: off -> on -> off -> on), which the edit
    buffer shows. A camera shot of the strip can join this check later."""
    dsp, slot = need(ctx, "wah", "the Wah (E/pedal)")
    states = [path_a(ctx.unit.get_blob(), dsp)[slot][1]]
    for i in (1, 2):
        ctx.unit.events(["press:toe"])
        ctx.unit.settle(0.5)
        states.append(path_a(ctx.unit.get_blob(), dsp)[slot][1])
        shot(ctx, f"e_toe_{i}")
    seq = " -> ".join("on" if x else "off" for x in states)
    if states[1] == states[0]:
        raise Fail(f"the Wah didn't change on the toe switch: {seq}")
    if states[2] != states[0]:
        raise Fail(f"the second press didn't put it back: {seq} (the pedal selection may now differ: check the strip)")
    return PASS, f"Wah {seq} (EXP {2 if not states[0] else 1} -> {1 if not states[0] else 2} -> back)"


@check("E", "touch_assign", "a long touch on FS2 opens Bypass Assign, HOME closes it; FS6 switches to Stomp mode for it "
                            "and back (screen)")
def e_touch_assign(ctx):
    """Owner 2026-12-18: switch to Stomp mode for the check and back. FS6 (MODE) toggles Preset <-> Stomp (CE1, Preset
    Mode Switches = 8 Presets); nothing on screen or in 0x17 tells the mode, so the touch itself does: Bypass Assign
    opens in Stomp mode only."""
    need(ctx, "test_preset", "the test preset")

    def try_touch(tag):
        ctx.unit.events(["press:home"])
        home = shot(ctx, f"e_touch_{tag}_home")
        held, after = ctx.unit.touch_held("fs2")         # screen taken while touched: the window is short
        save_png(held, ctx.path(f"e_touch_{tag}_held.png"))
        save_png(after, ctx.path(f"e_touch_{tag}_after.png"))
        d = max(diff_ratio(home, held), diff_ratio(home, after))
        opened = d > 0.01
        if opened:
            if diff_ratio(home, after) > 0.01:
                ctx.unit.events(["press:home"])              # closes Bypass Assign (Cancel), nothing assigned
            back = shot(ctx, f"e_touch_{tag}_back")
            if diff_ratio(home, back) > 0.02:
                raise Fail(f"Bypass Assign didn't close on HOME ({100 * diff_ratio(home, back):.1f} % differ; "
                           f"e_touch_{tag}_back.png)")
        return opened, d

    opened, d = try_touch("0")
    if opened:
        return PASS, f"already in Stomp mode: Bypass Assign opened ({100 * d:.0f} % of the screen) and closed"
    ctx.facts["mode_switched"] = True                    # before the press: if it breaks there, E/restore probes
    ctx.unit.events(["press:fs6"], force=True)
    opened, d = try_touch("1_stomp")
    ctx.unit.events(["press:fs6"], force=True)
    ctx.facts["mode_switched"] = False
    still, _ = try_touch("2_back")
    if still:
        raise Fail("after FS6 again the touch still opens Bypass Assign: the mode didn't go back (check FS6 MODE "
                   "on the unit)")
    if not opened:
        raise Fail("no Bypass Assign after FS6 either (Stomp mode by FS6 not reached?); mode put back")
    return PASS, f"FS6 -> Stomp mode: Bypass Assign opened ({100 * d:.0f} %) and closed; FS6 -> back (touch inert again)"


def e_restore(ctx):
    """After suite E, always: the footswitch mode if a check left it switched, then the preset that was on before (its
    unsaved edits were already dropped by the select)."""
    if ctx.facts.get("mode_switched"):                   # E/touch_assign broke between its two FS6 presses
        ctx.unit.events(["press:home"])
        home = ctx.unit.frame()
        held, after = ctx.unit.touch_held("fs2")
        if max(diff_ratio(home, held), diff_ratio(home, after)) > 0.01:   # Bypass Assign: Stomp mode, put it back
            ctx.unit.events(["press:home", "press:fs6"], force=True)
            ctx.say("       E/restore: Stomp mode found after a broken E/touch_assign: FS6 pressed to put it back")
        ctx.facts["mode_switched"] = False
    o = ctx.facts.get("origin")
    if not o or o.get("preset") is None:
        return None
    ctx.unit.select(o["setlist"], o["preset"])
    c = ctx.unit.current()
    return (c.get("setlist"), c.get("preset")) == (o["setlist"], o["preset"])


MANUAL_E = [
    "The real expression pedal takes over after E/pedal (move it once); the strip above it shows the same EXP as "
    "before the run.",
    "Audio on path 2 (suite A): set path 1's output to Path 2A, path 2's input stays None (the owner's usual "
    "routing; an empty preset has path 2's input None and nothing routed to it).",
]


# --------------------------------------------------------------------------- services, runner, report

class Services:
    """Stop the Pi services that hold the Floor's USB, start again the ones stopped (pi_run.sh's way)."""

    def __init__(self, names, run=subprocess.run, say=print):
        self.names, self.run, self.say, self.stopped = names, run, say, []

    def __enter__(self):
        for s in self.names:
            if self.run(["systemctl", "is-active", "--quiet", s]).returncode == 0:
                self.stopped.append(s)
        if self.stopped:
            if self.run(["sudo", "-n", "systemctl", "stop", *self.stopped]).returncode != 0:
                raise RuntimeError(f"could not stop {' '.join(self.stopped)} (sudo)")
            self.say(f"stopped {' '.join(self.stopped)} for the run")
            time.sleep(1.0)
        return self

    def __exit__(self, *exc):
        if self.stopped:
            self.run(["sudo", "-n", "systemctl", "start", *self.stopped])
            self.say(f"started {' '.join(self.stopped)} again")


def select(suites, only=None):
    picked = [c for c in CHECKS if c["suite"] in suites]
    if only:
        unknown = set(only) - {c["name"] for c in picked}
        if unknown:
            raise SystemExit(f"unknown check(s) in these suites: {', '.join(sorted(unknown))}")
        picked = [c for c in picked if c["name"] in only]
    return picked


def run_checks(ctx, checks):
    results = []
    for c in checks:
        t0 = time.time()
        try:
            status, detail = c["fn"](ctx)
        except Skip as e:
            status, detail = SKIP, str(e)
        except Fail as e:
            status, detail = FAIL, str(e)
        except Exception as e:  # noqa: BLE001  (a check that crashes is reported, the rest still run)
            status, detail = ERROR, f"{type(e).__name__}: {e}"
            ctx.unit.close()                    # a broken session must not spoil the next check
            with open(ctx.path("errors.txt"), "a") as f:
                f.write(f"== {c['name']}\n{traceback.format_exc()}\n")
        r = {"suite": c["suite"], "name": c["name"], "status": status, "detail": detail,
             "seconds": round(time.time() - t0, 1)}
        ctx.say(f"{status:6} {c['suite']}/{c['name']}: {detail}")
        results.append(r)
    return results


def restore_result(ctx):
    """Suite E's last row: back to the preset that was on (always tried, whatever failed before)."""
    try:
        ok = e_restore(ctx)
        status, detail = (SKIP, "nothing to restore") if ok is None else \
            ((PASS, "back on setlist {setlist} {label}".format(label=preset_label(ctx.facts["origin"]["preset"]),
                                                              **ctx.facts["origin"])) if ok else (FAIL, "not back"))
    except Exception as e:  # noqa: BLE001
        status, detail = ERROR, f"{type(e).__name__}: {e} (load the preset by hand)"
    ctx.say(f"{status:6} E/restore: {detail}")
    return {"suite": "E", "name": "restore", "status": status, "detail": detail, "seconds": 0}


def report(ctx, results, manual, suites):
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    counts = {s: sum(r["status"] == s for r in results) for s in (PASS, FAIL, ERROR, SKIP)}
    lines = [f"# Unit checks {when}", "",
             f"Suites {''.join(suites)}; tag {ctx.facts.get('tag', '?')}"
             + (f" (expected {ctx.expect_tag})" if ctx.expect_tag else ""), "",
             " · ".join(f"{k} {v}" for k, v in counts.items()), "",
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {r['suite']}/{r['name']} | **{r['status']}** | {r['detail'].replace('|', '/')} |" for r in results]
    if manual:
        lines += ["", "## By hand", ""] + [f"- [ ] {m}" for m in manual]
    with open(ctx.path("report.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    facts = {k: v for k, v in ctx.facts.items() if k != "home"}
    with open(ctx.path("results.json"), "w") as f:
        json.dump({"when": when, "suites": suites, "expect_tag": ctx.expect_tag, "facts": facts,
                   "results": results, "manual": manual}, f, indent=1, default=str)
    return counts


def main(argv=None, unit=None, services_run=subprocess.run):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--suite", default="R", help="suite letters: R (read-only), E (edit buffer + UI events), e.g. RE")
    p.add_argument("--expect-tag")
    p.add_argument("--ref", help="folder with reference screenshots (unit_check.py ref)")
    p.add_argument("--out", help="report folder (default captures/checks-<date>-<time>)")
    p.add_argument("--only", nargs="+")
    p.add_argument("--force", action="store_true", help="suite E even when the current preset has unsaved edits")
    sub.add_parser("list")
    p = sub.add_parser("ref")
    p.add_argument("dir")
    a = ap.parse_args(argv)

    if a.cmd == "list":
        for c in CHECKS:
            print(f"{c['suite']}/{c['name']}: {c['doc']}")
        return 0

    names = os.environ.get("UNIT_CHECK_SERVICES", DEFAULT_SERVICES).split()
    unit = unit or Unit()
    with Services(names, run=services_run):
        try:
            if a.cmd == "ref":
                os.makedirs(a.dir, exist_ok=True)
                print(save_png(unit.frame(), os.path.join(a.dir, "home.png")))
                return 0
            suites = sorted(set(a.suite.upper()))
            checks = select(suites, a.only)
            out = a.out or os.path.join("captures", "checks-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
            os.makedirs(out, exist_ok=True)
            ctx = Ctx(unit, out, a.expect_tag, a.ref, force=a.force)
            results = run_checks(ctx, checks)
            if "E" in suites:
                results.append(restore_result(ctx))
            manual = (MANUAL_R if "R" in suites else []) + (MANUAL_E if "E" in suites else [])
            counts = report(ctx, results, manual, suites)
        finally:
            unit.close()
    print(f"report: {os.path.join(out, 'report.md')}")
    if results and all(r["status"] == ERROR for r in results):
        return 2
    return 1 if counts[FAIL] or counts[ERROR] else 0


if __name__ == "__main__":
    raise SystemExit(main())
