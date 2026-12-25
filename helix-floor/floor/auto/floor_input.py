"""Physical-control emulation on the Helix Floor, from a build with NAM_SCREEN_MIRROR=1 (its command 0x51,
m4/floor_mirror.s fm_input). Pairs with floor_mirror.py: act, then look. HX Edit (or Fretwire's service on the Pi)
must not hold the unit's USB interface.

Named controls (v2):
  press NAME ...             a short press as the hardware sends it: 1 press, 2 release, 3 (was not held)
  hold NAME [SECONDS]        1 press, (after SECONDS, default 1.2) 5 hold, 2 release
  touch FSn [long]           a footswitch touch (key 19 + n), short (1, 2, 3) or long (1, 5, 2: Bypass Assign)
  turn NAME COUNTS           an encoder (class 2): knob1..knob6, joy (joystick turn), preset (preset knob)
  exp EXPn POSITION          an expression pedal at 0..127 (class 6; needs a build with the expression pedal over USB)
  sweep EXPn FROM TO [STEP [DELAY]]   move a pedal from FROM to TO (default step 8, 0.05 s apart)
  run SCRIPT                 one step per line (the forms above, plus `wait S`, `shot FILE.png`, `raw C K V`,
                             `# comment`); `-` reads standard input
  do STEP ...                the same steps on the command line, words joined by ':' (press:fs1 turn:knob2:+4)
  names                      list the names
Controls that can lose or change something are refused without --force: preset (turning it drops unsaved edits),
mode (FS6, the footswitch mode in Stomp mode), and save. A blind scan once saved a model's user
default from the Action menu: `scan` needs --force too.

Older forms (kept): tap CODE ..., raw CLASS CODE VALUE, scan FIRST LAST DIR, turn KNOB COUNTS, hold CODE,
do tap:C hold:C turn:K:N wait:S ... --shot out.png. `tap` now sends 1, 2, 3 like the hardware (it sent 1, 2).

The event travels in the request's seq: bit 15 set, class bits 14..12, code bits 11..6, value bits 5..0 (signed).
Key codes 64..255 go as class 0, 3 or 4 (fm_input adds 64, 128 or 192). A pedal (class 6): bits 11..10 the pedal
(0..2 = EXP 1..3), bits 9..7 zero, bits 6..0 the position. A seq without bit 15 only gets the reply: the tool sends
one right after connecting and every 2 s of a wait (a session idle ~5 s before its first request timed out once).
A build without the expression pedal over USB (NAM_INPUT_EXT=1) ignores class 6 silently (the reply is the same).

Key codes seen on a Floor (3.80.0): 0 Save (opens the Save Preset screen: a second Save there writes the preset, so
never tap 0 or scan across it with unsaved work that must stay unsaved), 1 Menu, 2 Home, 3 Amp, 4 Bypass, 5 Action,
6 Page <, 7 Page >, 8..11 joystick up, down, left, right, 12..17 a press of knobs 1..6 (in Menu, 17 is Global
Settings), 19 the joystick's press. A choice knob on a settings page can need more than 4 counts for its first step.
MIDI CC 49..58 are not footswitch presses in the Floor's footswitch mode (CC 50 loaded a preset).
"""
import argparse
import os
import shlex
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hx"))

CMD = 0x51
KEY, KNOB, PEDAL = 1, 2, 6
PRESS, RELEASE, RELEASE_HELD, HOLD = 1, 2, 3, 5     # 3: "released, was not held" (footswitch scan, panel MCU)
NOT_HELD = RELEASE_HELD
PING = 0x0001                                       # no bit 15: fm_input replies and posts nothing
KEEPALIVE = 2.0

# Key codes (class 1), on the unit 2026-11-13 and 2026-12-16/17 (Stomp mode); bypass 4 and page_left 6 on 2026-12-17;
# joystick up 8 / down 9 (were swapped; owner confirmed 2026-12-18, seen in Global Settings); amp 3 from the owner 2026-12-17 (selects the next amp block in the preset, cycling; nothing without an amp), confirmed on the unit. Footswitch n: press 0x1f + n, touch 19 + n.
KEYS = {"save": 0, "menu": 1, "home": 2, "amp": 3, "bypass": 4, "action": 5, "page_left": 6, "page_right": 7, "joy_up": 8, "joy_down": 9, "joy_left": 10,
        "joy_right": 11, "preset_press": 18, "joy_press": 19, "toe": 0x2c}
KEYS.update({f"knob{n}": 11 + n for n in range(1, 7)})          # knob presses 12..17 (press knob3 = knob 3's press)
KEYS.update({f"fs{n}": 0x1f + n for n in range(1, 13)})
KEYS.update({"tap": KEYS["fs12"], "mode": KEYS["fs6"]})
TOUCH = {f"fs{n}": 19 + n for n in range(1, 13)}
TOUCH["tap"] = TOUCH["fs12"]
ENCODERS = {f"knob{n}": n - 1 for n in range(1, 7)}
ENCODERS.update({"preset": 6, "joy": 7})
PEDALS = {"exp1": 0, "exp2": 1, "exp3": 2}
DANGER = {("key", 0): "save opens Save Preset", ("key", KEYS["fs6"]): "FS6 is MODE in Stomp mode (changes the mode)",
          ("turn", 6): "the preset knob loads another preset: unsaved edits are lost"}


class Refused(Exception):
    pass


def seq_of(cls, code, value):
    """The 16-bit seq for one UI event (keys 64..255 ride in classes 0, 3, 4)."""
    if cls == KEY and code >= 64:
        assert code < 256, code
        cls, code = {1: 0, 2: 3, 3: 4}[code // 64], code % 64
    assert 0 <= cls < 7 and cls != PEDAL and 0 <= code < 64 and -32 <= value < 32, (cls, code, value)
    return 0x8000 | cls << 12 | code << 6 | (value & 0x3F)


def pedal_seq(pedal, position):
    """The seq for an expression pedal: bits 11..10 the pedal, 6..0 the position."""
    assert 0 <= pedal <= 2 and 0 <= position <= 127, (pedal, position)
    return 0x8000 | PEDAL << 12 | pedal << 10 | position


class Input:
    def __init__(self, ctl=None, force=False, clock=time):
        if ctl is None:
            import usb_backend  # noqa: F401  (libusb on Windows: libusb-package)
            import hx_ctl
            ctl = hx_ctl.HxCtl(pid=0x4248, timeout=10.0)
        self.ctl, self.force, self.clock = ctl, force, clock
        self.ping()

    def send(self, seq):
        ed = self.ctl.ed
        keep = ed.seq                               # the mirror's own seq sequence is left as it was
        ed.seq = (seq - 1) & 0xFFFF
        try:
            r = ed.request(CMD, timeout=5)
        finally:
            ed.seq = keep
        if r != 0:
            raise RuntimeError(f"input: unexpected reply {r!r} (a build without the 0x51 command?)")

    def ping(self):
        self.send(PING)

    def event(self, cls, code, value):
        self.send(seq_of(cls, code, value))

    def guard(self, kind, code):
        why = DANGER.get((kind, code))
        if why and not self.force:
            raise Refused(f"refused: {why} (use --force)")

    def wait(self, seconds):
        """Sleep, keeping the session alive with a reply-only request every KEEPALIVE seconds."""
        end = self.clock.time() + seconds
        while True:
            left = end - self.clock.time()
            if left <= 0:
                return
            self.clock.sleep(min(left, KEEPALIVE))
            if end - self.clock.time() > 0:
                self.ping()

    # -- by code (the older interface, kept for floor_art.py and step1_session.py)
    def tap(self, code, dwell=0.05):
        self.guard("key", code)
        for v in (PRESS, RELEASE, NOT_HELD):
            self.event(KEY, code, v)
            self.clock.sleep(dwell)

    def hold(self, code, seconds=1.2):
        self.guard("key", code)
        self.event(KEY, code, PRESS)
        self.wait(seconds)
        self.event(KEY, code, HOLD)
        self.clock.sleep(0.3)
        self.event(KEY, code, RELEASE)

    def turn(self, knob, counts):
        self.guard("turn", knob)
        while counts:
            n = max(-32, min(31, counts))
            self.event(KNOB, knob, n)
            counts -= n
            self.clock.sleep(0.02)

    def pedal(self, pedal, position):
        self.send(pedal_seq(pedal, position))

    # -- by name
    def press_name(self, name):
        self.tap(key_code(name))

    def hold_name(self, name, seconds=1.2):
        self.hold(key_code(name), seconds)

    def touch(self, name, long=False):
        code = TOUCH.get(name.lower())
        if code is None:
            raise ValueError(f"touch: {name!r} is not a footswitch (fs1..fs12, tap)")
        if long:
            self.hold(code)
        else:
            self.tap(code)

    def turn_name(self, name, counts):
        e = ENCODERS.get(name.lower())
        if e is None:
            raise ValueError(f"turn: {name!r} is not an encoder ({', '.join(ENCODERS)})")
        self.turn(e, counts)

    def exp(self, name, position):
        p = PEDALS.get(name.lower())
        if p is None:
            raise ValueError(f"exp: {name!r} is not a pedal (exp1..exp3)")
        self.pedal(p, position)

    def sweep(self, name, a, b, step=8, delay=0.05):
        d = (abs(step) or 1) * (1 if b >= a else -1)
        pos = a
        while (d > 0 and pos < b) or (d < 0 and pos > b):
            self.exp(name, pos)
            self.clock.sleep(delay)
            pos += d
        self.exp(name, b)

    def close(self):
        self.ctl.close()


def key_code(name):
    n = name.lower()
    if n in KEYS:
        return KEYS[n]
    try:
        return int(n, 0)
    except ValueError:
        raise ValueError(f"{name!r} is not a key name ({', '.join(sorted(KEYS))}) or code") from None


def parse_steps(lines):
    """Script lines -> [(verb, [args])]; blank lines and # comments dropped."""
    steps = []
    for ln in lines:
        ln = ln.split("#", 1)[0].strip()
        if ln:
            w = shlex.split(ln)
            steps.append((w[0].lower(), w[1:]))
    return steps


def colon_steps(words):
    """`do` form: press:fs1 turn:knob2:+4 -> the same steps as script lines."""
    return parse_steps(" ".join(s.split(":")) for s in words)


def run_steps(inp, steps, shot=None, say=print):
    for verb, a in steps:
        if verb in ("press", "tap"):
            for x in a:
                inp.press_name(x)
        elif verb == "hold":
            inp.hold_name(a[0], float(a[1]) if len(a) > 1 else 1.2)
        elif verb == "touch":
            inp.touch(a[0], long=len(a) > 1 and a[1].lower() == "long")
        elif verb == "turn":
            if a[0].lower() in ENCODERS:
                inp.turn_name(a[0], int(a[1], 0))
            else:
                inp.turn(int(a[0], 0), int(a[1], 0))
        elif verb == "exp":
            inp.exp(a[0], int(a[1], 0))
        elif verb == "sweep":
            extra = [int(a[3], 0)] if len(a) > 3 else []
            extra += [float(a[4])] if len(a) > 4 else []
            inp.sweep(a[0], int(a[1], 0), int(a[2], 0), *extra)
        elif verb == "wait":
            inp.wait(float(a[0]))
            continue
        elif verb == "raw":
            c, k, v = (int(x, 0) for x in a)
            if c == KEY:
                inp.guard("key", k)
            if c == KNOB:
                inp.guard("turn", k)
            inp.event(c, k, v)
        elif verb == "shot":
            if shot is None:
                raise ValueError("shot: no screen here")
            say(shot(inp, a[0]))
            continue
        else:
            raise ValueError(f"unknown step {verb!r}")
        inp.clock.sleep(0.15)


def shot_png(inp, path):
    import floor_mirror
    a = floor_mirror.Mirror(inp.ctl).frame()
    open(path, "wb").write(floor_mirror.png(a))
    return path


def names():
    return "\n".join(["press / hold: " + ", ".join(sorted(KEYS)), "touch: " + ", ".join(TOUCH),
                      "turn: " + ", ".join(ENCODERS), "exp / sweep: " + ", ".join(PEDALS),
                      "refused without --force: " + "; ".join(sorted(set(DANGER.values())))])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--force", action="store_true", help="allow the controls that can lose or change something")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("press"); sp.add_argument("names", nargs="+")
    sp = sub.add_parser("tap"); sp.add_argument("names", nargs="+")
    sp = sub.add_parser("hold"); sp.add_argument("name"); sp.add_argument("seconds", type=float, nargs="?", default=1.2)
    sp = sub.add_parser("touch"); sp.add_argument("name"); sp.add_argument("long", nargs="?", default="")
    sp = sub.add_parser("turn"); sp.add_argument("name"); sp.add_argument("counts", type=lambda s: int(s, 0))
    sp = sub.add_parser("exp"); sp.add_argument("name"); sp.add_argument("position", type=lambda s: int(s, 0))
    sp = sub.add_parser("sweep"); sp.add_argument("name")
    sp.add_argument("a", type=lambda s: int(s, 0)); sp.add_argument("b", type=lambda s: int(s, 0))
    sp.add_argument("step", type=int, nargs="?", default=8); sp.add_argument("delay", type=float, nargs="?", default=0.05)
    sp = sub.add_parser("run"); sp.add_argument("script")
    sub.add_parser("names")
    sp = sub.add_parser("raw")
    for a in ("cls", "code", "value"):
        sp.add_argument(a, type=lambda s: int(s, 0))
    sp = sub.add_parser("scan")
    sp.add_argument("first", type=lambda s: int(s, 0)); sp.add_argument("last", type=lambda s: int(s, 0))
    sp.add_argument("dir")
    sp = sub.add_parser("do"); sp.add_argument("steps", nargs="+"); sp.add_argument("--shot")
    args = ap.parse_args(argv)
    if args.cmd == "names":
        print(names())
        return 0
    if args.cmd == "scan" and not args.force:
        sys.exit("scan presses codes blind: it once saved a user default from the Action menu. Use --force, from the "
                 "home view only.")
    steps = {"press": lambda: [("press", args.names)], "tap": lambda: [("press", args.names)],
             "hold": lambda: [("hold", [args.name, str(args.seconds)])],
             "touch": lambda: [("touch", [args.name, args.long])],
             "turn": lambda: [("turn", [args.name, str(args.counts)])],
             "exp": lambda: [("exp", [args.name, str(args.position)])],
             "sweep": lambda: [("sweep", [args.name, str(args.a), str(args.b), str(args.step), str(args.delay)])],
             "raw": lambda: [("raw", [str(args.cls), str(args.code), str(args.value)])],
             "run": lambda: parse_steps((sys.stdin.read() if args.script == "-" else open(args.script).read())
                                        .splitlines()),
             "do": lambda: colon_steps(args.steps)}.get(args.cmd, lambda: None)()
    inp = Input(force=args.force)
    try:
        if steps is not None:
            run_steps(inp, steps, shot=shot_png)
            if args.cmd == "do" and args.shot:
                inp.wait(0.4)
                print(shot_png(inp, args.shot))
        elif args.cmd == "scan":
            os.makedirs(args.dir, exist_ok=True)
            for c in range(args.first, args.last + 1):
                inp.tap(c)
                inp.wait(0.6)
                print(c, shot_png(inp, os.path.join(args.dir, f"key_{c:02d}.png")), flush=True)
    except Refused as e:
        sys.exit(str(e))
    finally:
        inp.close()
    return 0


if __name__ == "__main__":
    main()
