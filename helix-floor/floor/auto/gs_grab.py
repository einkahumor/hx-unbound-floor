"""Global Settings evidence (for Fretwire's FLOOR_SETTINGS, PR #41): read every setting's label, options, range and
knob-press default off the Floor's own screen (the screen mirror) and over USB (op 24 / 25), from the Pi. Needs a build
with NAM_SCREEN_MIRROR=1 (every HX Unbound build); the menus and limits are stock code, every record names the build.

  gs_grab.py read OUT.json                 op 24 for ids 0..400 (the backup: 298 ids answer on a Floor)
  gs_grab.py labels OUTDIR                 phase A: every category's pages, screenshots only (changes no setting)
  gs_grab.py step OUTDIR --page CAT:N --cols 1,2,...   phase B: for each column, find its id (one knob count, then
                                           op 24 of every id), then: knob-press default, one step, minimum, maximum and
                                           (discrete settings) every option; each value read over USB beside its
                                           screenshot <id>_<value>[_tag].png; the original written back (op 25) and
                                           checked, on the screen too
  gs_grab.py restore BACKUP.json           write back every id that differs from the backup (op 25), then check

Categories: ins (Ins/Outs), prefs (Preferences), midi (MIDI/Tempo), fs (Footswitches), exp (EXP Pedals), disp (Displays);
also geq, the Global EQ page (Menu, knob 5), for step only.
`step` refuses Ins/Outs and Footswitches, and the ids in RISKY, without --risky (owner's word per setting: they change
what the outputs, footswitches or USB do while the run goes on).

Output: OUTDIR/grabs.jsonl, one line per screenshot {id, value, type, tag, png, cat, page, col, build, when}, and
OUTDIR/ops.jsonl, every op 24 / 25 for the stepped ids ({"op", "msg"} with keys as strings, as Fretwire's
captures/floor_globals_*.jsonl). The unit keeps Fretwire's service out meanwhile: run with fretwire-serve stopped.
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "hx"))

CATS = {"ins": ("Ins/Outs", 0, 0), "prefs": ("Preferences", 0, 1), "midi": ("MIDI/Tempo", 0, 2),
        "fs": ("Footswitches", 1, 0), "exp": ("EXP Pedals", 1, 1), "disp": ("Displays", 1, 2)}
RISKY_CATS = {"ins", "fs"}
PAGES = dict(CATS, geq=("Global EQ (menu, knob 5)", None, None))   # geq: not in Global Settings
# Outputs / levels / digital / sample rate / phantom power, MIDI over USB, footswitch modes, and our build's own settings
RISKY = {0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 17, 18, 19, 20, 117, 120, 156, 158}
COLS = [(0, 134), (134, 268), (268, 402), (402, 536), (536, 670), (670, 800)]
VALUE_Y = (394, 432)            # the value text and its bar
LABEL_Y = (432, 480)
PAGE_Y = (340, 480)             # the page: its indicator, title, values and labels
IDS = range(0, 401)
CHANGED_PX = 12                 # a cell differs when more pixels than this differ
QUIET = 12                      # counts without a change: the end of the range
MAX_OPTIONS = 40                # more distinct values than this: a number, reached in chunks
CHUNK, MAX_CHUNKS = 31, 200          # 6,200 counts: Global BPM in 0.1 steps is ~2,600
OPTION_CHUNKS = 6               # 186 counts: past any choice's bottom (Key knob: 4 counts a value)
TURN_SETTLE, KEY_SETTLE = 0.3, 0.6


def cell(frame, col, ys=VALUE_Y):
    x0, x1 = COLS[col - 1]
    return frame[ys[0]:ys[1], x0:x1]


def differs(a, b):
    import numpy as np
    return int((np.abs(a.astype(int) - b.astype(int)).sum(axis=-1) > 30).sum()) > CHANGED_PX


def jsonable(v):
    if isinstance(v, (bytes, bytearray)):
        return v.decode("latin1")
    if isinstance(v, dict):
        return {str(k): jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    return v


def vname(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


class Floor:
    """The unit: screen, controls and settings, in one USB session."""

    def __init__(self, ctl=None):
        if ctl is None:
            import usb_backend  # noqa: F401
            import hx_ctl
            ctl = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
        import floor_input
        import floor_mirror
        self.ctl, self.fi = ctl, floor_input
        self.inp = floor_input.Input(ctl=ctl)
        self.mirror = floor_mirror.Mirror(ctl)
        self.ops = []

    def close(self):
        self.ctl.close()

    def drain(self):
        if getattr(self.ctl, "nf", None) is not None:
            self.ctl.nf.drain(0.05)

    def frame(self):
        self.drain()
        return self.mirror.frame()

    def keys(self, *names):
        for n in names:
            self.inp.press_name(n)
            time.sleep(0.15)
        time.sleep(KEY_SETTLE)

    def turn(self, col, counts):
        self.inp.turn(col - 1, counts)
        time.sleep(TURN_SETTLE)

    def press_knob(self, col):
        self.keys(f"knob{col}")

    def read(self, sid, log=True):
        r = self.ctl.ed.request(24, {118: sid}, timeout=3)
        if log:
            self.ops.append({"op": 24, "msg": jsonable({118: sid}), "reply": jsonable(r)})
        return r[119]

    def write(self, sid, value):
        """op 25. Floats go as MessagePack float32, as Fretwire sends them: the Floor refuses float64 (status 255,
        error -3; ids 15, 16, 150, 153, 164 on CE1, 2026-12-18) and takes the same value as float32."""
        import functools
        import hx_ctl
        packb = hx_ctl.msgpack.packb
        hx_ctl.msgpack.packb = functools.partial(packb, use_single_float=True)
        try:
            r = self.ctl.ed.request(25, {118: sid, 119: value}, timeout=3)
        finally:
            hx_ctl.msgpack.packb = packb
        self.ops.append({"op": 25, "msg": jsonable({118: sid, 119: value}), "reply": jsonable(r)})
        time.sleep(0.4)
        self.drain()

    def try_write(self, sid, value):
        """op 25; False where the unit refuses it."""
        import hx_ctl
        try:
            self.write(sid, value)
            return True
        except hx_ctl.HxError as e:
            self.ops.append({"op": 25, "msg": jsonable({118: sid, 119: value}), "refused": str(e)})
            return False

    def read_all(self):
        import hx_ctl
        out = {}
        for i in IDS:
            try:
                out[i] = self.read(i, log=False)
            except hx_ctl.HxError:
                pass
        self.drain()
        return out

    def tag(self):
        import floor_peek
        import unit_check
        pk = floor_peek.Peek(self.ctl)
        try:
            for base in unit_check.TAG_WINDOWS:
                t = unit_check.find_tag(pk.window(base))
                if t is not None:
                    return t or "stock"
        finally:
            pk.screen()
        return "?"

    # -- navigation
    def open_global(self):
        self.keys("home", "menu", "knob6")

    def go(self, cat):
        _, r, c = CATS[cat]
        self.keys("joy_left", "joy_left", "joy_up")
        self.keys(*(["joy_right"] * c + ["joy_down"] * r))
        self.keys(*["page_left"] * 5)


class Run:
    def __init__(self, floor, out, build, say=print):
        self.f, self.out, self.build, self.say = floor, out, build, say
        os.makedirs(out, exist_ok=True)
        self.when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.grabs = []
        self.unwritable = False

    def save(self, frame, name):
        import unit_check
        unit_check.save_png(frame, os.path.join(self.out, name))
        return name

    def grab(self, frame, sid, value, tag, where):
        name = f"{sid}_{vname(value)}" + (f"_{tag}" if tag else "") + ".png"
        self.save(frame, name)
        rec = {"id": sid, "value": jsonable(value), "type": type(value).__name__, "tag": tag, "png": name,
               **where, "build": self.build, "when": self.when}
        self.grabs.append(rec)
        with open(os.path.join(self.out, "grabs.jsonl"), "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        self.say(f"  {name}")
        return rec

    def flush_ops(self):
        with open(os.path.join(self.out, "ops.jsonl"), "a") as fh:
            for o in self.f.ops:
                fh.write(json.dumps(o) + "\n")
        self.f.ops = []

    # -- phase A
    def labels(self):
        f = self.f
        before = f.read_all()
        f.open_global()
        for cat, (name, _, _) in CATS.items():
            f.go(cat)
            prev = None
            for page in range(1, 7):
                fr = f.frame()
                bottom = fr[PAGE_Y[0]:PAGE_Y[1]]
                if prev is not None and not differs(bottom, prev):
                    break
                self.save(fr, f"labels_{cat}_p{page}.png")
                self.say(f"{name} page {page}")
                prev = bottom
                f.keys("page_right")
        after = f.read_all()
        changed = {i: (before.get(i), after.get(i)) for i in set(before) | set(after) if before.get(i) != after.get(i)}
        self.say("settings unchanged" if not changed else f"CHANGED: {changed}")
        return changed

    # -- phase B
    def until_change(self, col, ref, direction, limit=QUIET):
        """Turn one count at a time until the value cell differs from ref: (frame, counts) or (None, counts)."""
        for n in range(1, limit + 1):
            self.f.turn(col, direction)
            fr = self.f.frame()
            if differs(cell(fr, col), ref):
                return fr, n
        return None, limit

    def chunks(self, col, direction, limit=MAX_CHUNKS):
        """Turn CHUNK counts at a time until the value cell stops changing: the end. (frame, ended)"""
        fr = self.f.frame()
        for _ in range(limit):
            self.f.turn(col, direction * CHUNK)
            nf = self.f.frame()
            if not differs(cell(nf, col), cell(fr, col)):
                return nf, True
            fr = nf
        return fr, False

    def find_id(self, col, s0):
        """One knob count (or a few) until the cell changes, then op 24 of every id: the one that changed. It is put
        back at once (op 25, or the same counts turned back where the unit refuses the write)."""
        self.unwritable = False
        fr0 = self.f.frame()
        d = +1
        fr, n = self.until_change(col, cell(fr0, col), d)
        if fr is None:
            d = -1
            fr, n = self.until_change(col, cell(fr0, col), d, 2 * QUIET)
        if fr is None:
            return None, fr0, "the value didn't change with the knob"
        s1 = self.f.read_all()
        diff = [i for i in s1 if s1.get(i) != s0.get(i)]
        refused = [i for i in diff if not self.f.try_write(i, s0[i])]
        if refused or not diff:              # unwritable, or no id at all (Preset Spillover shows an OK to confirm)
            self.f.turn(col, -d * n)
        s2 = self.f.read_all()
        back = all(s2.get(i) == s0.get(i) for i in diff) and not differs(cell(self.f.frame(), col), cell(fr0, col))
        if not diff:
            return None, fr0, ("the cell changed but no id did (a confirmation, like Preset Spillover's OK?); turned back"
                               + ("" if back else ": SCREEN NOT BACK"))
        if len(diff) != 1:
            return None, fr0, f"{len(diff)} ids changed with one knob step: {diff}" + ("" if back else ": NOT BACK")
        self.unwritable = bool(refused)
        return diff[0], fr0, None

    def put_back(self, sid, orig, col):
        """op 25; where the unit refuses it: knob press (the default), then single counts toward the original.
        -> 'write' | 'knob' | None (not back)"""
        f = self.f
        if f.try_write(sid, orig):
            return "write" if f.read(sid) == orig else None
        f.press_knob(col)
        for _ in range(60):
            v = f.read(sid)
            if v == orig or (isinstance(v, float) and abs(v - orig) < 1e-4):
                return "knob"
            f.turn(col, +1 if v < orig else -1)
        return None

    def step_col(self, cat, page, col, risky=False):
        f, where = self.f, {"cat": cat, "page": page, "col": col}
        s0 = f.read_all()
        sid, fr0, why = self.find_id(col, s0)
        res = {**where, "id": sid}
        if sid is None:
            res["skipped"] = why
            self.say(f"column {col}: skipped: {why}")
            return res
        orig = s0[sid]
        if sid in RISKY and not risky:
            res["skipped"] = f"id {sid} is in RISKY (written back to {orig!r})"
            self.say(f"column {col}: id {sid}: risky, skipped and written back")
            return res
        self.say(f"column {col}: id {sid} (now {orig!r})")
        self.grab(fr0, sid, orig, "orig", where)
        f.press_knob(col)
        fr = f.frame()
        default = f.read(sid)
        res["default"] = jsonable(default)
        self.grab(fr, sid, default, "default", where)
        discrete = isinstance(default, (bool, int))
        st, _ = self.until_change(col, cell(fr, col), +1)
        if st is None:                                       # the default is the top: step down instead
            st, _ = self.until_change(col, cell(fr, col), -1)
        if st is not None:
            v = f.read(sid)
            res["step"] = jsonable(v)
            self.grab(st, sid, v, "step", where)
        seen = {}
        if discrete:
            res.update(self.options(col, sid, where, seen))
        if not discrete or res.get("number"):
            mx, ok = self.chunks(col, +1)
            res["max"] = jsonable(f.read(sid)); res["max_end_seen"] = ok
            self.grab(mx, sid, res["max"], "max", where)
            mn, ok = self.chunks(col, -1)
            res["min"] = jsonable(f.read(sid)); res["min_end_seen"] = ok
            self.grab(mn, sid, res["min"], "min", where)
        how = self.put_back(sid, orig, col)
        res["writable"] = not self.unwritable and how == "write"
        res["put_back"] = how
        fb = f.frame()
        res["restored"] = how is not None                     # read back equal (put_back checks)
        res["screen_same"] = not differs(cell(fb, col), cell(fr0, col))   # a redraw trace can stay: noted only
        s2 = f.read_all()
        other = [i for i in s2 if s2.get(i) != s0.get(i)]
        for i in other:
            f.try_write(i, s0[i])
        if other:
            res["others_written_back"] = other
        self.say(f"column {col}: id {sid}: default {default!r}, " +
                 (f"options {res.get('options')}" if "options" in res else f"min {res.get('min')!r} max {res.get('max')!r}")
                 + (", restored" if res["restored"] else ", NOT RESTORED"))
        self.flush_ops()
        return res

    def options(self, col, sid, where, seen):
        """A discrete setting: from the bottom (chunks down), one count at a time up to the end or a wrap; each new
        value grabbed. More than MAX_OPTIONS values: a number ({'number': True}, the caller takes min / max)."""
        f = self.f
        fr, ended = self.chunks(col, -1, limit=OPTION_CHUNKS)   # a wrapping choice never ends: don't go round long
        imgs, values = [], []

        def add(frame, v):
            imgs.append(cell(frame, col)); values.append(jsonable(v))
            self.grab(frame, sid, v, "", where)

        add(fr, f.read(sid))                  # no end (a wrap): from here round to the first again
        wrapped = False
        while len(values) <= MAX_OPTIONS:
            nf, _ = self.until_change(col, imgs[-1], +1)
            if nf is None:
                break                         # the top
            v = f.read(sid)                   # the value decides: a shorter text leaves a dotted trace of the longer
            if jsonable(v) == values[-1]:
                imgs[-1] = cell(nf, col)      # the same value, redrawn
                continue
            if jsonable(v) in values:
                wrapped = True
                break
            add(nf, v)
        out = {"options": values, "wraps": wrapped or not ended}
        if len(values) > MAX_OPTIONS:
            out["number"] = True
        else:
            out["min"], out["max"] = values[0], values[-1]
        return out


def restore(floor, backup, say=print):
    want = {int(k): v["v"] for k, v in backup["ids"].items() if "v" in v}
    now = floor.read_all()
    diff = [i for i in want if now.get(i) != want[i] and not isinstance(want[i], dict)]
    for i in diff:
        say(f"  id {i}: {now.get(i)!r} -> {want[i]!r}" + ("" if floor.try_write(i, want[i]) else ": REFUSED (op 25)"))
    again = floor.read_all()
    left = [i for i in want if again.get(i) != want[i] and not isinstance(want[i], dict)]
    say(f"{len(diff)} written back; " + ("every id matches the backup" if not left else f"STILL DIFFERENT: {left}"))
    return left


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("read"); s.add_argument("out")
    s = sub.add_parser("labels"); s.add_argument("out")
    s = sub.add_parser("step"); s.add_argument("out"); s.add_argument("--page", required=True)
    s.add_argument("--cols", required=True); s.add_argument("--risky", action="store_true")
    s = sub.add_parser("restore"); s.add_argument("backup")
    a = p.parse_args(argv)
    f = Floor()
    try:
        if a.cmd == "read":
            got = {i: {"v": jsonable(v), "type": type(v).__name__} for i, v in f.read_all().items()}
            json.dump({"when": datetime.datetime.now().isoformat(timespec="seconds"), "ids": got}, open(a.out, "w"), indent=0)
            print(f"{len(got)} ids -> {a.out}")
            return 0
        if a.cmd == "restore":
            return 1 if restore(f, json.load(open(a.backup))) else 0
        build = f.tag()
        run = Run(f, a.out, build)
        print(f"build {build}")
        if a.cmd == "labels":
            changed = run.labels()
            f.keys("home")
            return 1 if changed else 0
        cat, _, page = a.page.partition(":")
        if cat not in PAGES:
            p.error(f"--page: category one of {', '.join(PAGES)}")
        if cat in RISKY_CATS and not a.risky:
            p.error(f"{CATS[cat][0]}: refused without --risky (owner's word first)")
        page = int(page or 1)
        if cat == "geq":
            f.keys("home", "menu", "knob5", *["page_left"] * 3)    # it reopens on the last page shown
        else:
            f.open_global()
            f.go(cat)
        f.keys(*["page_right"] * (page - 1))
        results = []
        for col in (int(c) for c in a.cols.split(",")):
            r = run.step_col(cat, page, col, risky=a.risky)
            results.append(r)
            with open(os.path.join(a.out, "results.jsonl"), "a") as fh:
                fh.write(json.dumps({**r, "build": build, "when": run.when}) + "\n")
        f.keys("home")
        bad = [r for r in results if r.get("id") is not None and "skipped" not in r and not r.get("restored")]
        return 1 if bad else 0
    finally:
        f.close()


if __name__ == "__main__":
    sys.exit(main())
