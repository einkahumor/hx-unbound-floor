"""Scripted unit checks (roadmap #3, docs/UNIT_CHECKS_PLAN.md): run a suite of checks against the Floor after a flash
and write a report (PASS / FAIL / SKIP / MANUAL / ERROR per check, screenshots beside it). Runs on the Pi or a Mac with
the Floor on USB; needs a build with NAM_SCREEN_MIRROR=1 (every HX Unbound build).

  unit_check.py run [--suite R] [--expect-tag CE1] [--ref DIR] [--out DIR] [--only NAME ...]
  unit_check.py list                       the checks, by suite
  unit_check.py ref DIR                    save the reference screenshots (home view) from a known-good build

Suites:
  R  read-only: changes nothing on the unit (no presses, no preset or setting writes). Reads the build tag from SDRAM
     (mirror peek), takes screenshots, reads the current preset, the setlists and settings 158 / 120.
  E, A, P (planned, see the plan): interactive (edit buffer only), audio (Behringer Wing), power-cycle (Shelly 1).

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
        if self.ctl is not None:
            try:
                self.ctl.close()
            finally:
                self.ctl = None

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
    def __init__(self, unit, out, expect_tag=None, ref=None, say=print):
        self.unit, self.out, self.expect_tag, self.ref, self.say = unit, out, expect_tag, ref, say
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
    p.add_argument("--suite", default="R", help="suite letters, e.g. R (only R exists so far)")
    p.add_argument("--expect-tag")
    p.add_argument("--ref", help="folder with reference screenshots (unit_check.py ref)")
    p.add_argument("--out", help="report folder (default captures/checks-<date>-<time>)")
    p.add_argument("--only", nargs="+")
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
            ctx = Ctx(unit, out, a.expect_tag, a.ref)
            results = run_checks(ctx, checks)
            manual = MANUAL_R if "R" in suites else []
            counts = report(ctx, results, manual, suites)
        finally:
            unit.close()
    print(f"report: {os.path.join(out, 'report.md')}")
    if results and all(r["status"] == ERROR for r in results):
        return 2
    return 1 if counts[FAIL] or counts[ERROR] else 0


if __name__ == "__main__":
    raise SystemExit(main())
