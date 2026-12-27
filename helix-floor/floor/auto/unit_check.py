"""Scripted unit checks (roadmap #3, docs/UNIT_CHECKS_PLAN.md): run a suite of checks against the Floor after a flash
and write a report (PASS / FAIL / SKIP / MANUAL / ERROR per check, screenshots beside it). Runs on the Pi or a Mac with
the Floor on USB; needs a build with NAM_SCREEN_MIRROR=1 (every HX Unbound build).

  unit_check.py run [--suite R] [--expect-tag CE1] [--expect hgk,exp,meter] [--ref DIR] [--out DIR] [--only NAME ...]
  unit_check.py list                       the checks, by suite
  unit_check.py ref DIR                    save the reference screenshots (home view) from a known-good build

Suites:
  R  read-only: changes nothing on the unit (no presses, no preset or setting writes). Reads the build tag from SDRAM
     (mirror peek), takes screenshots, reads the current preset, the setlists and settings 158 / 120 (120: Key
     Listen Output, or a settings pack word in a build with upstream's settings registry).
  E  interactive, edit buffer only (never a save): loads the scratch preset (the last of the last setlist), sets up
     each check's preset over USB (HX Edit's commands: stock blocks, switch and pedal assignments), drives only the
     control under test (floor_input), reads back the edit buffer and the unit's notifications, the screen where
     nothing else shows it; at the end the toe switch, footswitch mode and the preset that was on before (its unsaved
     edits are lost: the scratch select already dropped them). General checks run on any HX Unbound build; feature
     checks (Hard Gate Key / Key Listen, the pedal command, the DSP meter) find out whether the build has the feature
     and SKIP without it, or FAIL with --expect hgk,exp,meter.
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
PACK_MARK = 0xA                                      # upstream's settings.py: a pack word = bit 31 0, bits 30..27 0xA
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
        self.clock = time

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

    def request(self, op, params=None, timeout=5):
        """An editor command as HX Edit sends it (set-up and reads; nothing here saves)."""
        return self.open().ed.request(op, params, timeout=timeout)

    def notes(self, seconds=0.05):
        """The unit's notifications that arrive within `seconds`, as parse_note's events (idle ones dropped)."""
        nf = self.open().nf
        if nf is None:
            raise Skip("the notify stream is off (HX_NO_NOTIFY)")
        return [e for e in map(parse_note, nf.drain(seconds)) if e]

    def setting(self, sid):
        """A Global Setting's value through the editor (op 24, read only)."""
        return (self.request(24, {118: sid}) or {}).get(119)

    def select_block(self, slot):
        """Select a block as HX Edit does (op 78, wire slot; 0 = path 1's input): the screen follows."""
        self.request(78, {98: slot, 26: 0})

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

    def events(self, steps, force=False, settle=0.6):
        """floor_input steps in its `do` form (press:home turn:joy:1 ...); refused controls (save, FS6 mode, the
        preset knob) stay refused unless force (only FS6, through control_check's Rig.to_mode). `settle`: then let the
        screen catch up."""
        import floor_input
        if getattr(self, "_input", None) is None:
            self._input = floor_input.Input(ctl=self.open())
        self._input.force = force
        try:
            floor_input.run_steps(self._input, floor_input.colon_steps(steps))
        finally:
            self._input.force = False
        if settle:
            time.sleep(settle)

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


def parse_note(m):
    """One notify-stream message -> ("selected", slot) | ("switch", 0-based number, state) | ("bypass", slot, on) |
    ("param", slot, index, value) | ("setting", id, value) | None (idle, or nothing the checks use)."""
    if not isinstance(m, dict) or not isinstance(m.get(106), dict):
        return None
    kind, p = m.get(105), m[106]
    q = p.get(106) if isinstance(p.get(106), dict) else {}
    if kind == 39 and 98 in q:
        return "selected", q[98]
    if kind == 41 and 70 in p:
        return "switch", p[70], bool(p.get(63))
    if kind == 49 and 98 in q and 59 in q:
        return "bypass", q[98], bool(q[59])
    if kind == 30 and 98 in q and 119 in q:
        return "param", q[98], q.get(28), q[119]
    if kind == 22 and 118 in q:
        return "setting", q[118], q.get(119)
    return None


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
    def __init__(self, unit, out, expect_tag=None, ref=None, say=print, force=False, expect=()):
        self.unit, self.out, self.expect_tag, self.ref, self.say, self.force = unit, out, expect_tag, ref, say, force
        self.expect, self.facts, self.rig = set(expect), {}, None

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
    if ctx.expect_tag is None:
        ctx.facts["tag"] = ""
        return PASS, "no tag (an untagged build says 'Firmware Version'; no --expect-tag given)"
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


def pack_word(v):
    return isinstance(v, int) and v >= 0 and v >> 27 == PACK_MARK


@check("R", "settings", "settings 158 (Headphones Monitor) and 120 (Key Listen Output, or upstream's settings pack word) "
                        "read and are in range")
def c_settings(ctx):
    got = ctx.unit.settings((HPM, KLO))
    ctx.facts["settings"] = got
    bad = [f"158 = {got.get(HPM)!r}"] if got.get(HPM) not in HPM_RANGE else []
    klo = got.get(KLO)
    if klo not in KLO_RANGE and not pack_word(klo):
        bad.append(f"120 = {klo!r} (neither Key Listen Output 1..4 nor a settings pack word)")
    if bad:
        raise Fail("out of range: " + ", ".join(bad))
    return PASS, f"158 = {got[HPM]}, 120 = " + (f"{klo}" if klo in KLO_RANGE else f"0x{klo:08x} (a settings pack word: "
                                                "no Key Listen Output on 120 in this build)")


MANUAL_R = [
    "Boot screen shows the tag (grey label) and the splash.",
    "Audio on phones, 1/4\" and XLR (until suite A has the Wing).",
]


# --------------------------------------------------------------------------- suite E (edit buffer, UI events)
# The set-up goes over USB as HX Edit does it (the scratch preset emptied, blocks added with command 39, one selected
# with 78, switches and pedals assigned with 56 / 37); only the control under test is emulated (floor_input), and the
# result is read back from the edit buffer or the unit's own notifications, from the screen only where nothing else
# shows it. General checks use stock blocks and need only the screen mirror and its input command (every HX Unbound
# build); a feature check first finds out whether the build has its feature, and is a SKIP when it hasn't (a FAIL
# with --expect). Learned on CE1 (UNIT_CHECKS_PLAN.md): select() takes the preset within its setlist; the edit buffer's
# block list is the Stomp layout (20 entries: path A slots 1..8, path B 11..18); the edit buffer always reads Key Listen
# as Off (the save guard), so Listen is checked on screen only; op 78, the joystick, the Amp key and a touch report the
# block they select (39), the Bypass key the bypass (49), a knob the parameter (30) (2026-12-20 / 22).

GAIN = 260                                            # Volume/Pan > Gain (mono): parameter 0 = Gain, dB, default 0.0
AMPS = (44, 35)                     # stock WhoWatt 100 / Soup Pro = real names Hiwatt DR103 / Supro S6616
#                                     (names/real_names.csv); CE1 picker: Amp -> Guitar, first two; type 17
WAH, WAH_PATH = 272, (12, 10)       # stock UK Wah 846 = real name Vox V846 (HD2_WahUKWah846Mono): Wah -> Mono, first.
#                                     Checks go by model number, never by name
HGK, HGKS = 382, 518                                  # Hard Gate Key, Hard Gate Key Stereo (preset ids); the stereo
#                                                     block was 383 up to HGT1 / CE1 (--old-keys; NAM Full's now)
NGK, NGKS = 381, 605                                  # Noise Gate Key, mono and stereo (NAM_KEY_NOISE, builds since NGK1)
# The key blocks' numbers: HX_NEW_IDS=1 as in NUM1 and NUM2 (LA Studio above Line 6's 832), 2 as in NUM3 (all that took a Legacy effect's;
# docs/NUM_TEST3.md on hx-unbound-for-all-ngk), 3 as in ALL6 (V Tron and Voice Box are back too). Tables here and in the other checks name the old number, no() gives the build's.
_NEW = [(422, 423), (435, 436), (449, 450), (442, 443), (451, 452), (415, 416), (430, 433), (420, 421), (418, 419), (424, 425), (426, 427), (428, 429),
        (431, 434), (453, 454), (455, 456), (457, 458)][:{"1": 1, "2": 16, "3": 16}.get(os.environ.get("HX_NEW_IDS"), 0)]
_NEW = {old: 834 + 2 * k + s for k, pair in enumerate(_NEW) for s, old in enumerate(pair)}


def no(old):
    return _NEW.get(old, old)


def old_no(new):
    return {v: k for k, v in _NEW.items()}.get(new, new)


DCK, DCKS = no(435), no(436)                             # Deluxe Comp Key, mono and stereo (NAM_KEY_COMP, SKP1; stock's Vetta
#                                                     Comp / Juice elsewhere)
LAS = no(422), no(423)
OTHERS = {   # the later key blocks (2026-12-25): --expect name: (what, mono, stereo, parameters, Key's index, Key Listen's page, knob)
    "swl": ("Autoswell Key (NAM_KEY_SWELL)", no(415), no(416), 10, 6, 2, 4),
    "hzn": ("Horizon Gate Key (NAM_KEY_HORIZON)", no(430), no(433), 8, 4, 2, 2),
    "mut": ("Mutant Filter Key (NAM_KEY_ENVF)", no(449), no(450), 11, 7, 2, 5),
    "mys": ("Mystery Filter Key (NAM_KEY_ENVF)", no(442), no(443), 11, 7, 2, 5),
    "aft": ("Autofilter Key (NAM_KEY_ENVF)", no(451), no(452), 15, 11, 3, 3),
    "roc": ("Rochester Comp Key (NAM_KEY_ROCHESTER)", no(420), no(421), 12, 8, 2, 6),
    "kin": ("Kinky Comp Key (NAM_KEY_KINKY)", no(418), no(419), 9, 5, 2, 3),
    "las": ("LA Studio Comp Key (NAM_KEY_STUDIO)", *LAS, 10, 6, 2, 4),
    "rsq": ("Red Squeeze Key (NAM_KEY_SQUEEZE)", no(424), no(425), 7, 3, 2, 1),
    "tbc": ("3-Band Comp Key (NAM_KEY_3BAND)", no(426), no(427), 16, 12, 3, 4),      # (stock Legacy models have these ids elsewhere)
    "opt": ("Ampeg Opto Comp Key (NAM_KEY_OPTO)", no(428), no(429), 8, 4, 2, 2),
    "tsh": ("Transient Shaper Key (NAM_KEY_TRANSIENT)", no(586), no(587), 10, 6, 2, 4),
    "ddl": ("Ducked Delay Key (NAM_KEY_DELAY)", no(431), no(434), 15, 11, 3, 3),
    "dfk": ("Dynamix Flanger Key (NAM_KEY_FLANGER)", no(453), no(454), 17, 13, 3, 5),
    "adr": ("Adriatic Swell Key (NAM_KEY_SWELL_DELAY)", no(455), no(456), 15, 11, 3, 3),
    "vin": ("Vintage Swell Key (NAM_KEY_SWELL_DELAY)", no(457), no(458), 15, 11, 3, 3)}
MORE = {"tbc": 1, "ddl": 1, "adr": 2, "vin": 1}       # knobs the stereo block has more before Key (Detector; Scale; Scale, Spread; Scale)
HIDDEN = {"ddl": [False, 6, False],                   # values after Key Listen that no knob shows: tempo sync off, 1/4; Trails off
          "dfk": [6, False],                          # 1/4, tempo sync off (stock's order here); a delay's last one is Trails
          "adr": [6, False, False], "vin": [6, False, False]}
HGK_KIND = 1
HGK_PARAMS = [-50.0, -60.0, 0.01, 0.01, 0.0, 0, 19.9, 20100.0, 0]   # the picker's defaults on CE1: Open .. Level,
#                                                    Key (int, Self), Low Cut, High Cut (Off), Key Listen (int, Off)
MSG = (0, 352, 400, 394)                              # the line under the paths: block title or a message
KNOB3 = (270, 394, 400, 424)                          # knob 3's value
KNOB1 = (0, 394, 130, 424)                            # knob 1's value (Noise Gate Key page 2: Key Listen)
KNOB5 = (540, 394, 670, 424)                          # knob 5's value (Deluxe Comp Key page 2: Key Listen)
KNOB6 = (675, 394, 800, 424)                          # knob 6's value (Hard Gate Key: Key)
LABELS = (0, 428, 400, 478)                           # knob names 1..3 (page 2: Low Cut, High Cut, Key Listen)
UPPER = (0, 0, 800, 350)                              # the paths / the picker's columns
PATH_A = list(range(1, 9))
KEY_COUNTS = 4                      # knob counts per Key list entry (CE1 2026-12-18: 2 for the first, then 4)
KEY_ENTRIES = 18                    # Self, Guitar, Aux, Mic, Return 1..4, USB 1..8, Variax, Variax Mags; up to
#                                     HGT1 / CE1 also Digital L/R before USB: 20 (--old-keys)
#                                     (docs/SIDECHAIN.md; a build that adds sources needs a new reference strip)
METER_Y, METER_X = (25, 33), {1: (601, 649), 2: (687, 735)}   # inside the P1 / P2 boxes (CE1, NAM_DSP_METER;
#                                                             borders at x 600 / 649 and 686 / 735)
METER_EDGES = (600, 649, 686, 735)                  # grey (132) over y 24..33 on CE1 (checks/re13, 2026-12-18)
LOOK = False                                        # --look: a build with the new screens (Look A, mix letter L; look_a())
LOOK_BAR_X, LOOK_BAR_Y = (719, 753), {1: (17, 20), 2: (42, 45)}   # its P1 / P2 bars: track 82, fill 198 (ALL3, 2026-12-25)
FEATURES = {"hgk": "Hard Gate Key and Key Listen (NAM_SIDECHAIN)",
            "ngk": "Noise Gate Key (NAM_KEY_NOISE)",
            "dck": "Deluxe Comp Key (NAM_KEY_COMP)",
            "pairs": "the 14-item Key list with stereo keys (NAM_KEY_PAIRS)",
            **{k: v[0] for k, v in OTHERS.items()},
            "exp": "the expression pedal through the input command (NAM_INPUT_EXT)",
            "meter": "the DSP meter (NAM_DSP_METER)"}


def look_a():
    """The new screens (Look A): the knob values and names sit lower, the block's title higher, the meter's bars are in the
    title bar, and the model list is a rail, a bar of tabs and a grid (ALL3, 2026-12-25, checks/look-probe)."""
    global LOOK, MSG, KNOB1, KNOB3, KNOB5, KNOB6, LABELS
    LOOK = True
    MSG = (0, 303, 400, 334)
    KNOB1, KNOB3, KNOB5, KNOB6 = ((x, 408, x + 125, 432) for x in (0, 270, 540, 675))
    LABELS = (0, 441, 400, 473)


def list_steps(rail, tab, stock, item=()):
    """From Home into the model list on path 1's first free place: rail = turns down from its top, tab = the tab (0 = Mono);
    stock = the stock list's steps after the rail (its folder column). item = more steps on the items."""
    steps = ["press:home", "press:joy_up", "press:joy_press"] + ["turn:joy:-1"] * 12 + ["turn:joy:1"] * rail
    if LOOK:                                        # press: into the tabs; turns move along them; press: into the grid
        return steps + ["press:joy_press"] + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * tab + ["press:joy_press", *item]
    return steps + [*stock, *item]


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
    on the unit blocks are added with command 39)."""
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


def need(ctx, key, why):
    if key not in ctx.facts:
        raise Skip(f"needs {why} (an earlier check didn't pass)")
    return ctx.facts[key]


def found(ctx, feature, yes=True):
    ctx.facts.setdefault("features", {})[feature] = yes


def missing(ctx, feature, why):
    """The build hasn't got the feature: SKIP, or FAIL when --expect names it."""
    found(ctx, feature, False)
    if feature in ctx.expect:
        raise Fail(f"{why} (--expect {feature})")
    raise Skip(why)


def need_feature(ctx, feature, finder):
    have = ctx.facts.get("features", {}).get(feature)
    if have is None:
        raise Skip(f"needs {finder} (it finds out whether the build has {FEATURES[feature]})")
    if not have:
        raise Skip(f"the build has no {FEATURES[feature]} ({finder})")


def until(ctx, want, timeout=1.0):
    """The unit's notifications until one is `want` (an event tuple or a test) or the timeout; -> all that came."""
    test = want if callable(want) else (lambda e: e == want)
    clock, got = ctx.unit.clock, []
    end = clock.monotonic() + timeout
    while not any(map(test, got)) and clock.monotonic() < end:
        got += ctx.unit.notes(0.05)
    return got + ctx.unit.notes(0.1)


def act(ctx, steps, force=False):
    """The controls under test (floor_input steps), then what the unit reported meanwhile."""
    ctx.unit.notes()                                     # what is left from before doesn't count
    ctx.unit.events(steps, force=force)
    return ctx.unit.notes(0.2)


def selected(events):
    return [e[1] for e in events if e[0] == "selected"]


def blocks(ctx):
    """{wire slot: (model id, enabled, params)} of paths 1A and 2A."""
    b = ctx.unit.get_blob()
    return {wire_slot(d, s): m for d in (0, 1) for s, m in path_a(b, d).items()}


def fresh(ctx, *adds):
    """The scratch preset emptied (both paths), then blocks added over USB: (wire slot, model) ... -> blocks()."""
    need(ctx, "scratch_ok", "the scratch preset")
    ctx.unit.set_blob(test_blob(ctx.unit.get_blob()))
    for slot, mid in adds:
        ctx.unit.add_block(slot, mid)
    got = blocks(ctx)
    if {s: m[0] for s, m in got.items()} != dict(adds):
        raise Fail(f"set-up: the paths read {({s: m[0] for s, m in got.items()}) or 'empty'}, added {dict(adds)}")
    return got


def pick(ctx, slot):
    """Select a block over USB (op 78), so the screen shows it on knob page 1: path 1's input first, as selecting the
    block that is already selected does nothing (FS1, 2026-12-20)."""
    ctx.unit.select_block(0)
    ctx.unit.notes(0.1)
    ctx.unit.select_block(slot)
    got = until(ctx, ("selected", slot))
    if slot not in selected(got):
        raise Fail(f"set-up: op 78 didn't select slot {slot} (reported {selected(got) or 'nothing'})")


def flips(ctx, steps, want):
    """Press, read back: -> ({slot: enabled} of what changed, what was reported). `want` names the expected change."""
    before = blocks(ctx)
    got = act(ctx, steps)
    now = blocks(ctx)
    changed = {s: m[1] for s, m in now.items() if s in before and m[1] != before[s][1]}
    if changed != want:
        raise Fail(f"{' '.join(steps)}: changed {changed or 'nothing'}, expected {want}")
    for s, on in want.items():
        if ("bypass", s, on) not in got:
            raise Fail(f"{' '.join(steps)}: reported {[e for e in got if e[0] == 'bypass'] or 'no bypass'}")
    return changed


def listen_on(ctx, name, tries=8, knob=3, box=None):
    """Key Listen On on the selected block (knob page 2 showing): knob 3 in steps of 2 counts until its value changes on
    screen (CE1 2026-12-18, checks/e8: a fixed +4 was once lost: the encoder keeps part-steps between turns, the Key
    knob's first step took 2 counts, later ones 4). Counts past On do nothing on the two-value list. -> the frame."""
    before = ctx.unit.frame()
    a = before
    for _ in range(tries):
        ctx.unit.events([f"turn:knob{knob}:2"])
        a = ctx.unit.frame()
        if region_diff(before, a, box or KNOB3) > 0.01:
            break
    save_png(a, ctx.path(name + ".png"))
    return a


def clear_listen(ctx):
    ctx.unit.events(["press:action", "press:page_right", "press:knob3", "press:home"])


def rig(ctx):
    if ctx.rig is None:
        raise Skip("needs the scratch preset (E/scratch didn't pass)")
    return ctx.rig


@check("E", "scratch", "the scratch preset (last of the last setlist) loads; the preset and footswitch mode that were on "
                       "are noted to go back")
def e_scratch(ctx):
    import control_check as cc
    if "scratch" not in ctx.facts:
        c_scratch(ctx)
    s = ctx.facts["scratch"]
    c = ctx.unit.current()
    if (c.get("raw") or {}).get("117") and not ctx.force:     # 0x75: the current preset has unsaved edits
        raise Fail(f"setlist {c.get('setlist')} {preset_label(c.get('preset') or 0)} \"{c.get('name')}\" has unsaved "
                   "edits: loading the scratch preset would drop them (save or discard them, or --force)")
    ctx.facts["origin"] = {"setlist": c.get("setlist"), "preset": c.get("preset"), "name": c.get("name")}
    r = cc.Rig(ctx.unit, say=ctx.say)
    r.origin, r.mode0 = (c.get("setlist"), c.get("preset")), r.mode()
    ctx.rig = r
    ctx.unit.select(s["setlist"], s["index"] % 128)
    c = ctx.unit.current()
    if (c.get("setlist"), c.get("preset")) != (s["setlist"], s["index"] % 128):
        raise Fail(f"after select: setlist {c.get('setlist')} preset {c.get('preset')}")
    ctx.facts["scratch_ok"] = True
    shot(ctx, "e_scratch")
    return PASS, f"on setlist {s['setlist']} {s['label']}; back to setlist {ctx.facts['origin']['setlist']} " \
                 f"{preset_label(ctx.facts['origin']['preset'] or 0)} and footswitch mode {r.mode0} at the end"


# -- general checks: stock blocks, any HX Unbound build

@check("E", "bypass", "two Gain blocks on path 1A (USB set-up), slot 1 selected (op 78): the Bypass key turns only it "
                      "off and on again (read back + reported)")
def e_bypass(ctx):
    fresh(ctx, (1, GAIN), (2, GAIN))
    pick(ctx, 1)
    flips(ctx, ["press:bypass"], {1: False})
    flips(ctx, ["press:bypass"], {1: True})
    ctx.facts["gains"] = True
    return PASS, "slot 1 on -> off -> on, slot 2 untouched; both presses reported"


@check("E", "knob", "knob 1 turns the selected block's first parameter (Gain) up and down again; the other block keeps "
                    "its value (read back + reported)")
def e_knob(ctx):
    need(ctx, "gains", "E/bypass's blocks")
    pick(ctx, 1)
    v0, other = blocks(ctx)[1][2][0], blocks(ctx)[2][2][0]
    got = act(ctx, ["turn:knob1:4"])
    v1 = blocks(ctx)[1][2][0]
    act(ctx, ["turn:knob1:-4"])
    now = blocks(ctx)
    v2 = now[1][2][0]
    if not v1 > v0:
        raise Fail(f"Gain {v0} -> {v1} after knob 1 +4 (expected up)")
    if not v2 < v1:                                      # the steps aren't symmetric (CE1: -50 -> -46.08 -> -49.92)
        raise Fail(f"Gain {v0} -> {v1} -> {v2}: didn't come down after -4")
    if now[2][2][0] != other:
        raise Fail(f"slot 2's Gain moved too: {other} -> {now[2][2][0]}")
    if not any(e[:3] == ("param", 1, 0) for e in got):
        raise Fail(f"knob 1 moved Gain {v0} -> {v1} but the unit reported {got or 'nothing'}")
    return PASS, f"Gain {v0:.2f} -> {v1:.2f} -> {v2:.2f} dB, slot 2 kept {other:.2f}"


@check("E", "path2", "a Gain block on path 2A too (wire slot 21): joystick down selects it, the Bypass key turns it off "
                     "and on, joystick up selects path 1 again (reported + read back)")
def e_path2(ctx):
    """CE1 2026-12-18 (checks/e5): path 2 is the preset's key 1 -> 22, wire slot = 20 + index (Fretwire)."""
    need(ctx, "gains", "E/bypass's blocks")
    ctx.unit.add_block(21, GAIN)
    if blocks(ctx).get(21, (None,))[0] != GAIN:
        raise Fail(f"set-up: path 2A slot 1 reads {blocks(ctx).get(21, (None,))[0]} after add-block, expected {GAIN}")
    pick(ctx, 1)
    ctx.unit.events(["press:home"])
    got = act(ctx, ["press:joy_down"])
    if selected(got) != [21]:
        raise Fail(f"joystick down from path 1A slot 1 selected {selected(got) or 'nothing'}, expected 21")
    flips(ctx, ["press:bypass"], {21: False})
    flips(ctx, ["press:bypass"], {21: True})
    got = act(ctx, ["press:joy_up"])
    if selected(got) != [1]:
        raise Fail(f"joystick up from path 2A slot 1 selected {selected(got) or 'nothing'}, expected 1")
    shot(ctx, "e_path2")
    return PASS, "joystick down -> 21, Bypass key off / on there (path 1 untouched), joystick up -> 1"


@check("E", "amp", "two stock amps added on path 1A slots 3, 4: the Amp key selects one, then the other, then the first "
                   "again (reported)")
def e_amp(ctx):
    need(ctx, "gains", "E/bypass's blocks")
    for slot, mid in zip((3, 4), AMPS):
        ctx.unit.add_block(slot, mid)
    got = {s: m[0] for s, m in blocks(ctx).items()}
    if (got.get(3), got.get(4)) != AMPS:
        raise Fail(f"set-up: path 1A after adding the amps: {got}")
    pick(ctx, 1)
    ctx.unit.events(["press:home"])
    seen = []
    for _ in range(3):
        s = selected(act(ctx, ["press:amp"]))
        seen.append(s[-1] if s else None)
    if any(s not in (3, 4) for s in seen) or seen[0] == seen[1] or seen[2] != seen[0]:
        raise Fail(f"selected after each Amp press: slots {seen} (amps in slots 3, 4)")
    return PASS, f"Amp key selected slots {seen[0]} -> {seen[1]} -> {seen[2]}"


@check("E", "picker", "the model list by joystick: Wah -> Mono, first entry adds the stock UK Wah 846 (272) to an "
                      "empty preset (read back; screen vs the reference)")
def e_picker(ctx):
    fresh(ctx)
    ctx.unit.select_block(1)
    up, down = WAH_PATH
    assert up == 12
    ctx.unit.events(list_steps(down, 0, ["press:joy_right", "press:joy_right"]))
    shot(ctx, "e_picker_wah")
    ctx.unit.events(["press:joy_press", "press:home"])
    got = {s: m[0] for s, m in blocks(ctx).items()}
    where = [s for s, m in got.items() if m == WAH]
    if len(where) != 1 or len(got) != 1:
        raise Fail(f"after the picker: {got or 'empty'}, expected one Wah {WAH} (e_picker_wah.png)")
    ctx.facts["wah"] = where[0]
    note = ""
    ref = os.path.join(ctx.ref or "", "e_picker_wah.png")
    if ctx.ref and os.path.exists(ref):
        r = region_diff(load_png(ctx.path("e_picker_wah.png")), load_png(ref), UPPER)
        if r > 0.02:
            raise Fail(f"picker screen differs from the reference ({100 * r:.1f} %)")
        note = f"; screen {100 * r:.2f} % from the reference"
    s = where[0]
    return PASS, f"Wah on path {s // 20 + 1}A slot {s % 20}{note}"


def meter_px(a, dsp_n):
    """How many columns of the P1 / P2 meter bar are lit (any colour: the bar may change colour under load)."""
    (y0, y1), (x0, x1) = METER_Y, METER_X[dsp_n]
    if LOOK:
        (y0, y1), (x0, x1) = LOOK_BAR_Y[dsp_n], LOOK_BAR_X
    lit = a[y0:y1, x0:x1].max(axis=2) > (120 if LOOK else 80)
    return int(lit.any(axis=0).sum())


def meter_shown(a):
    """The P1 / P2 boxes' four edges are on screen (the new screens: the yellow word DSP)."""
    if LOOK:
        r, _, b = (a[22:40, 654:686, k] for k in range(3))
        return bool(((r > 200) & (b < 120)).any())
    y0, y1 = METER_Y
    return all((a[y0:y1, x].max(axis=1) > 80).all() for x in METER_EDGES)


@check("E", "dsp_meter", "the DSP meter (P1 / P2 bars): empty 0 / 0; an amp on path 1 lights P1 only; the same amp on "
                         "path 2 lights P2 about as much; a second amp on path 1 lights more of P1 (screen). A build "
                         "without the meter: SKIP")
def e_dsp_meter(ctx):
    fresh(ctx)
    ctx.unit.events(["press:home"])
    ctx.unit.settle(1.0)

    def meters(name):
        a = shot(ctx, name)
        return a, (meter_px(a, 1), meter_px(a, 2))

    a, empty = meters("e_meter_0_empty")
    if not meter_shown(a):
        missing(ctx, "meter", f"no DSP meter boxes on screen (edges at x {METER_EDGES}; e_meter_0_empty.png)")
    found(ctx, "meter")
    steps = [("empty", empty)]
    for name, slot, mid, shot_name in (("amp on path 1", 1, AMPS[0], "e_meter_1_p1"),
                                       ("same amp on path 2", 21, AMPS[0], "e_meter_2_p2"),
                                       ("second amp on path 1", 2, AMPS[1], "e_meter_3_p1b")):
        ctx.unit.add_block(slot, mid)
        ctx.unit.settle(1.0)
        steps.append((name, meters(shot_name)[1]))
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


def controls(fn_name, feature=None):
    """One of control_check.py's emulated checks on the unit's Rig (they set up their own preset over USB)."""
    def run(ctx):
        import control_check as cc
        r = rig(ctx)
        try:
            text = getattr(cc, fn_name)(r)
        except Skip as e:
            if feature:
                missing(ctx, feature, str(e))
            raise
        except Fail:
            shot(ctx, f"e_fail_{fn_name}")            # what the screen showed when the control went unheard
            raise
        if feature:
            found(ctx, feature)
        return PASS, text
    return run


check("E", "switches", "10 Gain blocks, FS1..5 / FS7..11 assigned over USB (Stomp mode, FS6 if needed): each switch's "
                       "touch selects its block, two presses bypass and restore only it (reported + read back)")(
    controls("emulated_switches"))
check("E", "mode", "FS6 (MODE) changes the footswitch mode and changes it back (setting 21, reported)")(
    controls("emulated_mode"))
check("E", "tap", "5 TAP presses (FS12) set the tempo to their pace (setting 16, reported); SKIP with Tempo Select "
                  "Global (a tap would change the stored tempo)")(controls("emulated_tap"))
check("E", "pedal", "EXP 1 and EXP 2 assigned over USB to two Gain blocks: each moves only its own Gain, to the right "
                    "value (read back). A build without the pedal command: SKIP")(controls("emulated_pedal", "exp"))
check("E", "toe", "the toe switch reports both presses and bypasses / restores both EXP blocks (they follow it)")(
    controls("emulated_toe"))


@check("E", "touch_assign", "Stomp mode (FS6 if needed): a long touch on FS2 opens Bypass Assign, HOME closes it "
                            "(screen); the mode goes back at the end")
def e_touch_assign(ctx):
    import control_check as cc
    rig(ctx).to_mode(cc.STOMP)
    fresh(ctx, (1, GAIN))
    pick(ctx, 1)
    ctx.unit.events(["press:home"])
    home = shot(ctx, "e_touch_home")
    held, after = ctx.unit.touch_held("fs2")             # screen taken while touched: the window is short
    save_png(held, ctx.path("e_touch_held.png"))
    save_png(after, ctx.path("e_touch_after.png"))
    d = max(diff_ratio(home, held), diff_ratio(home, after))
    if d <= 0.01:
        raise Fail("a long FS2 touch in Stomp mode opened nothing (e_touch_held.png)")
    if diff_ratio(home, after) > 0.01:
        ctx.unit.events(["press:home"])                  # closes Bypass Assign (Cancel), nothing assigned
    back = shot(ctx, "e_touch_back")
    if diff_ratio(home, back) > 0.02:
        raise Fail(f"Bypass Assign didn't close on HOME ({100 * diff_ratio(home, back):.1f} % differ; e_touch_back.png)")
    return PASS, f"Bypass Assign opened ({100 * d:.0f} % of the screen) and closed"


# -- Hard Gate Key and Key Listen (NAM_SIDECHAIN): E/hgk_picker finds out whether the build has them. A model the
# build may not have is never sent with command 39 before that (an odd add-block once crashed a POD Go: Fretwire).

@check("E", "hgk_picker", "Hard Gate Key: Dynamics -> Sidechain -> Hard Gate in the model list puts it (382) in an empty "
                          "preset (read back; screen vs the reference). A build without it: SKIP, and the checks below")
def e_hgk_picker(ctx):
    fresh(ctx)
    ctx.unit.select_block(1)
    ctx.unit.events(list_steps(3, 3, ["press:joy_right"] + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * 3 + ["press:joy_right"],
                               ["turn:joy:-1"] * 4))
    shot(ctx, "e_hgk_picker")
    ctx.unit.events(["press:joy_press", "press:home"])
    got = blocks(ctx)
    models = {s: m[0] for s, m in got.items()}
    if HGK not in models.values():
        missing(ctx, "hgk", f"no Hard Gate Key from Dynamics -> Sidechain (the paths: {models or 'empty'}; "
                            "e_hgk_picker.png)")
    params = next(p for m, _, p in got.values() if m == HGK)
    if len(params) != 9:
        raise Fail(f"Hard Gate Key with {len(params)} parameters, expected 9: {params}")
    found(ctx, "hgk")
    note = ""
    ref = os.path.join(ctx.ref or "", "e_hgk_picker.png")
    if ctx.ref and os.path.exists(ref):
        r = region_diff(load_png(ctx.path("e_hgk_picker.png")), load_png(ref), UPPER)
        if r > 0.02:
            raise Fail(f"picker screen differs from the reference ({100 * r:.1f} %)")
        note = f"; screen {100 * r:.2f} % from the reference"
    s = [s for s, m in models.items() if m == HGK][0]
    return PASS, f"Hard Gate Key on path {s // 20 + 1}A slot {s % 20}, defaults {params}{note}"


@check("E", "legacy_filters", "a build with Key Listen: Filter -> Legacy starts with Q Filter (442: V Tron 452 and Voice Box "
                              "451 are gone up to NUM3, Key Listen had their DSP room; HX_NEW_IDS=3: with Voice Box, as stock) and ends "
                              "with Comet Trails (438); both load")
def e_legacy_filters(ctx):
    need_feature(ctx, "hgk", "E/hgk_picker")
    got = []
    for turns in (["turn:joy:-1"] * 14, ["turn:joy:1"] * 14):           # the list's first item, then its last
        fresh(ctx)
        ctx.unit.select_block(1)
        ctx.unit.events(list_steps(9, 2, ["press:joy_right"] + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * 2 + ["press:joy_right"],
                                   turns))
        shot(ctx, "e_legacy_" + ("last" if got else "first"))
        ctx.unit.events(["press:joy_press", "press:home"])
        got.append([m[0] for m in blocks(ctx).values()])
    first = 440 if "mut" in ctx.expect and no(442) == 442 else 442    # (the filters with a key took Q Filter's number and five more, up to NUM2)
    first = 451 if os.environ.get("HX_NEW_IDS") == "3" else first    # (ALL6: Key Listen's code is elsewhere)
    if got != [[first], [438]]:
        raise Fail(f"Filter -> Legacy: first {got[0]}, last {got[1]}, expected {first} and 438 (e_legacy_*.png)")
    return PASS, f"Filter -> Legacy: first { {440: 'Obi Wah', 442: 'Q Filter', 451: 'Voice Box'}[first]} ({first}), last Comet Trails (438)"


@check("E", "hgk_load", "HX Edit's add-block (command 39) puts Hard Gate Key + Hard Gate Key Stereo on path 1A; they read "
                        "back with the picker's defaults")
def e_hgk_load(ctx):
    need_feature(ctx, "hgk", "E/hgk_picker")
    got = fresh(ctx, (1, HGK), (2, HGKS))
    for s, (mid, on, params) in got.items():
        if len(params) != 9 or not on or any(abs(a - b) > 1e-3 * max(1, abs(b)) for a, b in zip(params, HGK_PARAMS)):
            raise Fail(f"slot {s} ({mid}): on={on} params {params}, the picker's defaults are {HGK_PARAMS}")
    ctx.unit.events(["press:home"])
    shot(ctx, "e_hgk_load")
    ctx.facts["hgk_preset"] = True
    return PASS, "path 1A: slot 1 Hard Gate Key, slot 2 Hard Gate Key Stereo, both on, the picker's defaults"


@check("E", "listen_clear", "Key Listen On (knob page 2, knob 3), then ACTION page 2 Clear Listen: Off again (screen)")
def e_listen_clear(ctx):
    need_feature(ctx, "hgk", "E/hgk_picker")
    need(ctx, "hgk_preset", "E/hgk_load's preset")
    pick(ctx, 1)
    ctx.unit.events(["press:page_right"])
    off = shot(ctx, "e_listen_0_off")
    on = listen_on(ctx, "e_listen_1_on")
    ctx.unit.events(["press:action", "press:page_right"])
    shot(ctx, "e_listen_2_action")
    ctx.unit.events(["press:knob3"])
    cleared = shot(ctx, "e_listen_3_cleared")
    d_on, d_back, d_msg = region_diff(off, on, KNOB3), region_diff(off, cleared, KNOB3), region_diff(off, cleared, MSG)
    detail = f"knob 3 changed {100 * d_on:.0f} % on, {100 * d_back:.1f} % from Off after Clear; message line {100 * d_msg:.0f} %"
    ctx.unit.events(["press:home"])
    if d_on < 0.01:
        raise Fail("Key Listen didn't change on screen: " + detail)
    if d_back > 0.02:
        raise Fail("not Off after Clear Listen: " + detail)
    if d_msg < 0.01:
        raise Fail("no 'Key Listen Off' message: " + detail)
    return PASS, detail


@check("E", "exclusive", "Key Listen On on slot 1, then on slot 2 (the Stereo model): slot 1 reads Off again (screen)")
def e_exclusive(ctx):
    """CE1 2026-12-18 (checks/e4): selecting a block shows knob page 1; Key Listen is knob 3 of page 2."""
    need_feature(ctx, "hgk", "E/hgk_picker")
    need(ctx, "hgk_preset", "E/hgk_load's preset")
    pick(ctx, 1)
    ctx.unit.events(["press:page_right"])
    s1_off = shot(ctx, "e_excl_0_s1_off")
    s1_on = listen_on(ctx, "e_excl_1_s1_on")
    pick(ctx, 2)
    ctx.unit.events(["press:page_right"])
    s2_off = shot(ctx, "e_excl_2_s2_off")
    s2_on = listen_on(ctx, "e_excl_3_s2_on")
    pick(ctx, 1)
    ctx.unit.events(["press:page_right"])
    s1_after = shot(ctx, "e_excl_4_s1_after")
    clear_listen(ctx)
    d = {"s1 on": region_diff(s1_off, s1_on, KNOB3), "s2 off": region_diff(s1_off, s2_off, KNOB3),
         "s2 on": region_diff(s1_on, s2_on, KNOB3), "s1 after": region_diff(s1_off, s1_after, KNOB3)}
    detail = ", ".join(f"{k} {100 * v:.1f} %" for k, v in d.items())
    if d["s1 on"] < 0.01:
        raise Fail("slot 1's Key Listen didn't turn On: " + detail)
    if d["s2 off"] > 0.02 or d["s2 on"] > 0.02:
        raise Fail("slot 2 didn't read Off, then On (e_excl_2/3): " + detail)
    if d["s1 after"] > 0.02:
        raise Fail("slot 1 still On after slot 2 turned On (not exclusive): " + detail)
    return PASS, "slot 2 On turned slot 1 Off (knob 3 vs slot 1's Off: " + detail + ")"


@check("E", "ngk", "Noise Gate Key: with --expect ngk, all four key gates on path 1A (command 39), on, 7 parameters, Key Self and "
                  "Listen Off; Key Listen On on the hard gate, then on the noise gate: the hard gate reads Off; Clear Listen (screen)")
def e_ngk(ctx):
    if "ngk" not in ctx.expect:                          # (never send a build a model number it may not have)
        raise Skip("only with --expect ngk")
    got = fresh(ctx, (1, HGK), (2, HGKS), (3, NGK), (4, NGKS))
    return other_gate(ctx, got, "ngk", "noise", 3, 4, 7, 3, 1, KNOB1)


@check("E", "dck", "Deluxe Comp Key: with --expect dck, on path 1A after the hard gates (command 39), on, 11 parameters, Key Self and "
                   "Key Listen Off; then as E/ngk")
def e_dck(ctx):
    if "dck" not in ctx.expect:                          # (435 / 436 are stock's Vetta Comp / Juice elsewhere)
        raise Skip("only with --expect dck")
    got = fresh(ctx, (1, HGK), (2, HGKS), (3, DCK), (4, DCKS))
    return other_gate(ctx, got, "dck", "comp", 3, 4, 11, 7, 5, KNOB5)


def other_gate(ctx, got, tag, word, mono, stereo, count, key, knob, box, page=2):
    """Another key block beside the hard gate in slot 1: its parameters (`count` of them, Key at `key`, then the cuts and
    Key Listen), the titles (screens), Key Listen (knob `knob` on page `page`, value in `box`) exclusive with the hard gate's."""
    for slot in (mono, stereo):
        mid, on, params = got[slot]
        more, hidden = MORE.get(tag, 0) if slot == stereo else 0, HIDDEN.get(tag, [])
        if hidden:
            if params[-len(hidden):] != hidden:
                raise Fail(f"slot {slot} ({mid}): the hidden values read {params[-len(hidden):]}, expected {hidden}")
            params = params[:-len(hidden)]
        if len(params) != count + more or not on or params[key + more] != 0 or params[-1] != 0 or \
                [round(x, 1) for x in params[key + more + 1:key + more + 3]] != [19.9, 20100.0]:
            raise Fail(f"slot {slot} ({mid}): on={on} params {params}")
    for slot in (1, mono, stereo):
        pick(ctx, slot)
        ctx.unit.settle(0.3)                             # (NGK1's title_3 caught the screen on the way)
        shot(ctx, f"e_{tag}_title_{slot}")

    def page2(slot, name):                               # (the page with Key Listen: the hard gate's is 2)
        pick(ctx, slot)
        ctx.unit.events(["press:page_right"] * (page - 1 if slot == mono else 1))
        return shot(ctx, f"e_{tag}_{name}")
    h_off = page2(1, "0_hard_off")
    h_on = listen_on(ctx, f"e_{tag}_1_hard_on")
    n_off = page2(mono, f"2_{word}_off")
    n_on = listen_on(ctx, f"e_{tag}_3_{word}_on", knob=knob, box=box)
    h_after = page2(1, "4_hard_after")
    clear_listen(ctx)
    n_after = page2(mono, f"5_{word}_cleared")
    ctx.unit.events(["press:home"])
    d = {"hard on": region_diff(h_off, h_on, KNOB3), f"{word} on": region_diff(n_off, n_on, box),
         "hard after": region_diff(h_off, h_after, KNOB3), f"{word} cleared": region_diff(n_off, n_after, box)}
    detail = ", ".join(f"{k} {100 * v:.1f} %" for k, v in d.items())
    if d["hard on"] < 0.01 or d[f"{word} on"] < 0.01:
        raise Fail("Key Listen didn't turn On: " + detail)
    if d["hard after"] > 0.02 or d[f"{word} cleared"] > 0.02:
        raise Fail("Key Listen stayed On: " + detail)
    return PASS, (f"defaults {[round(x, 3) for x in got[mono][2][:key]]} / {[round(x, 3) for x in got[stereo][2][:key]]}; "
                  f"{word} On turned hard Off, Clear Listen cleared it ({detail})")


def _other(tag):
    what, mono, stereo, count, key, page, knob = OTHERS[tag]

    @check("E", tag, f"{what.split(' (')[0]}: with --expect {tag}, on path 1A after the hard gates (command 39), on, {count} parameters, "
                     "Key Self and Key Listen Off; then as E/ngk")
    def run(ctx):
        if tag not in ctx.expect:
            raise Skip(f"only with --expect {tag}")
        got = fresh(ctx, (1, HGK), (2, HGKS), (3, mono), (4, stereo))
        return other_gate(ctx, got, tag, tag, 3, 4, count, key, knob, (135 * (knob - 1), 394, 135 * (knob - 1) + 130, 424), page)
    return run


for _t in OTHERS:
    _other(_t)


@check("E", "listen_path2", "Hard Gate Key on path 2A too (command 39, wire slot 21): Key Listen On there, then On on "
                            "path 1: path 2 reads Off again (screen); Clear Listen")
def e_listen_path2(ctx):
    need_feature(ctx, "hgk", "E/hgk_picker")
    need(ctx, "hgk_preset", "E/hgk_load's preset")
    ctx.unit.add_block(21, HGK)
    if blocks(ctx).get(21, (None,))[0] != HGK:
        raise Fail(f"set-up: path 2A slot 1 reads {blocks(ctx).get(21, (None,))[0]} after add-block, expected {HGK}")
    pick(ctx, 21)
    ctx.unit.events(["press:page_right"])
    p2_off = shot(ctx, "e_path2_1_off")
    p2_on = listen_on(ctx, "e_path2_2_on")
    pick(ctx, 1)
    ctx.unit.events(["press:page_right"])
    p1_on = listen_on(ctx, "e_path2_3_p1_on")
    pick(ctx, 21)
    ctx.unit.events(["press:page_right"])
    p2_after = shot(ctx, "e_path2_4_after")
    clear_listen(ctx)
    d = {"p2 on": region_diff(p2_off, p2_on, KNOB3), "p1 on": region_diff(p2_on, p1_on, KNOB3),
         "p2 after": region_diff(p2_off, p2_after, KNOB3)}
    detail = ", ".join(f"{k} {100 * v:.1f} %" for k, v in d.items())
    if d["p2 on"] < 0.01:
        raise Fail("path 2's Key Listen didn't turn On: " + detail)
    if d["p1 on"] > 0.02:
        raise Fail("path 1's Key Listen didn't read On: " + detail)
    if d["p2 after"] > 0.02:
        raise Fail("path 2 still On after path 1 turned On (not exclusive across the DSPs): " + detail)
    return PASS, "Listen On on path 2A, then on path 1 turned path 2 Off (" + detail + ")"


@check("E", "key_labels", "Hard Gate Key's Key list, entry by entry (read back + a strip of knob 6's value), and page "
                          "2's knob names, against the reference strip")
def e_key_labels(ctx):
    need_feature(ctx, "hgk", "E/hgk_picker")
    need(ctx, "hgk_preset", "E/hgk_load's preset")
    pick(ctx, 1)
    first = blocks(ctx)[1][2][5]
    if first != 0:
        raise Fail(f"Key is {first}, expected Self (0) on a new block")
    strips, values = [crop(shot(ctx, "e_key_00"), KNOB6)], [0]
    for _ in range(1, 40):
        ctx.unit.events([f"turn:knob6:{KEY_COUNTS}"])
        v = blocks(ctx)[1][2][5]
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
    entries = 14 if "pairs" in ctx.expect else KEY_ENTRIES
    if len(values) != entries:
        raise Fail(f"{len(values)} Key entries (0..{values[-1]}), expected {entries} (e_key_labels.png)")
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


def e_restore(ctx):
    """After suite E, always: the toe switch and the footswitch mode as they were (control_check's Rig), then the preset
    that was on before (its unsaved edits were already dropped by the select). -> True / False, None: nothing to do."""
    if ctx.rig is not None and ctx.rig.origin and ctx.rig.origin[1] is not None:
        return ctx.rig.back()
    return None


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
             " · ".join(f"{k} {v}" for k, v in counts.items()), ""]
    feats = ctx.facts.get("features", {})
    if feats:
        lines += ["Features: " + ", ".join(f"{k} {'found' if v else 'not found'}" for k, v in sorted(feats.items())), ""]
    lines += [
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {r['suite']}/{r['name']} | **{r['status']}** | {r['detail'].replace('|', '/')} |" for r in results]
    if manual:
        lines += ["", "## By hand", ""] + [f"- [ ] {m}" for m in manual]
    with open(ctx.path("report.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    facts = {k: v for k, v in ctx.facts.items() if k != "home"}
    with open(ctx.path("results.json"), "w") as f:
        json.dump({"when": when, "suites": suites, "expect_tag": ctx.expect_tag, "expect": sorted(ctx.expect), "facts": facts,
                   "results": results, "manual": manual}, f, indent=1, default=str)
    return counts


def main(argv=None, unit=None, services_run=subprocess.run):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--suite", default="R", help="suite letters: R (read-only), E (edit buffer + UI events), e.g. RE")
    p.add_argument("--expect-tag")
    p.add_argument("--expect", default="", help="features the build must have, else FAIL instead of SKIP: "
                   + ", ".join(f"{k} ({v})" for k, v in FEATURES.items()))
    p.add_argument("--ref", help="folder with reference screenshots (unit_check.py ref)")
    p.add_argument("--out", help="report folder (default captures/checks-<date>-<time>)")
    p.add_argument("--only", nargs="+")
    p.add_argument("--force", action="store_true", help="suite E even when the current preset has unsaved edits")
    p.add_argument("--old-keys", action="store_true", help="a build up to HGT1 / CE1: the stereo block is 383, 20 keys")
    p.add_argument("--look", action="store_true", help="a build with the new screens (Look A, mix letter L)")
    sub.add_parser("list")
    p = sub.add_parser("ref")
    p.add_argument("dir")
    a = ap.parse_args(argv)
    if getattr(a, "old_keys", False):
        global HGKS, KEY_ENTRIES
        HGKS, KEY_ENTRIES = 383, 20
    if getattr(a, "look", False):
        look_a()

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
            expect = {f for f in a.expect.replace(" ", "").split(",") if f}
            if expect - set(FEATURES):
                raise SystemExit(f"--expect: unknown feature(s) {', '.join(sorted(expect - set(FEATURES)))} "
                                 f"(known: {', '.join(FEATURES)})")
            suites = sorted(set(a.suite.upper()))
            checks = select(suites, a.only)
            out = a.out or os.path.join("captures", "checks-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
            os.makedirs(out, exist_ok=True)
            ctx = Ctx(unit, out, a.expect_tag, a.ref, force=a.force, expect=expect)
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
    sys.modules.setdefault("unit_check", sys.modules[__name__])   # control_check imports this module by name: one copy
    raise SystemExit(main())
