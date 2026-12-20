"""Do the footswitches (touch and press), MODE, TAP, the toe switch and the expression pedal do what they are assigned to?

  control_check.py emulated        the controls are sent by floor_input.py (command 0x51); EXP needs NAM_INPUT_EXT=1
  control_check.py foot            the same set-up, then you use the real controls; works with any build that has 0x51
        [--only switches|fixed|pedal] [--services "a b"] [--timeout S]

Set-up goes over USB (HX Edit's commands), the result comes from the unit's own notifications and a read of the edit
buffer: no screenshots. On the empty scratch preset (the last of the last setlist): 10 Gain blocks (5 on path 1A, 5 on
2A), bypass on FS1..5 and FS7..11; then Gain of slot 1 on EXP 1 and of slot 2 on EXP 2. Stomp mode is needed (setting
21: 0 Stomp, 1 Preset); FS6 is sent if it isn't on, and again at the end. Only the edit buffer changes, nothing is saved;
the preset that was on is loaded again. Refuses to start with unsaved edits.

Learned on CE1 2026-12-20 (docs/UNIT_CHECKS_PLAN.md): a touch reports "selected" (39), a press the switch (41: 0-based
number, state) and the block's bypass (49), a pedal the parameter (30), the mode the setting (22). An unassigned switch
reports nothing and changes nothing; nor does a touch when its block is already selected. A parameter put on EXP also puts the block's bypass on the toe switch. Emulated
pedal events name EXP 1 or EXP 2 themselves, so they don't show that the toe switch redirects the real pedal: only `foot`
does.
FS6 (MODE) and FS12 (TAP) keep their fixed jobs, so they carry no block ("fixed"): MODE reports setting 21 at each change,
TAP the tempo (setting 16, float) at each press after the first; their touch reports nothing and is not covered. With Tempo
Select on Global a tap would change the stored global tempo: TAP is then a SKIP.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

GAIN = 260                                           # Volume/Pan > Gain, mono: 0.5 % of a DSP, parameter 0 in dB
SWITCHES = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11]          # FS6 is MODE, FS12 is TAP
SLOTS = {fs: uc.wire_slot(i // 5, i % 5) for i, fs in enumerate(SWITCHES)}      # footswitch -> wire slot
TOE = 12                                             # the toe switch's 0-based number in a 41
MODE_ID, STOMP = 21, 0
TEMPO_SELECT_ID, GLOBAL, TEMPO_ID = 14, 2, 16        # 16: the tempo of the preset or snapshot (edit buffer)
TAPS, TAP_GAP = 5, 0.35                              # emulated: about 90 BPM with the presses' own time
LOW, HIGH = -120.0, 12.0                             # Gain's ends: the assignment's travel
EXP_SLOTS = {1: 1, 2: 2}                             # EXP n -> wire slot (parameter 0)


def parse(m):
    """One notification -> ("selected", slot) | ("switch", 0-based number, state) | ("bypass", slot, on) |
    ("param", slot, index, value) | ("setting", id, value) | None (idle, or nothing this check uses)."""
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


class Rig:
    """The unit with the test preset on it."""

    def __init__(self, unit, say=print, clock=time):
        self.u, self.say, self.clock = unit, say, clock
        self.origin = self.mode0 = None
        self.toe_odd = False

    def req(self, op, params):
        return self.u.open().ed.request(op, params, timeout=5)

    def events(self, seconds=0.05):
        return [e for e in map(parse, self.u.open().nf.drain(seconds)) if e]

    def until(self, done, timeout):
        """Collect events until done(events) or timeout; a last short look catches what came with the awaited one."""
        got, end = [], self.clock.monotonic() + timeout
        while not done(got) and self.clock.monotonic() < end:
            got += self.events()
        return got + self.events(0.1)

    def send(self, *steps, force=False):
        import floor_input
        if getattr(self, "_inp", None) is None:
            self._inp = floor_input.Input(ctl=self.u.open())
        self.events()                                     # what is left from before doesn't count
        self._inp.force = force
        try:
            floor_input.run_steps(self._inp, floor_input.colon_steps(list(steps)))
        finally:
            self._inp.force = False

    def setting(self, i):
        return self.req(24, {118: i}).get(119)

    def mode(self):
        return self.setting(MODE_ID)

    def blocks(self):
        """{wire slot: (on, parameter 0)} of paths 1A and 2A."""
        b = self.u.get_blob()
        return {uc.wire_slot(d, s): (m[1], m[2][0] if m[2] else None)
                for d in (0, 1) for s, m in uc.path_a(b, d).items()}

    # -- set-up and back
    def start(self):
        c = self.u.current()
        if (c.get("raw") or {}).get("117"):
            raise uc.Fail(f'"{c.get("name")}" has unsaved edits: save or discard them first (nothing was changed)')
        names = self.u.preset_names(7)
        last = names[-1] if isinstance(names, list) else max(names.items())
        if last[1] != "New Preset":
            raise uc.Fail(f"the scratch preset is not empty by its name: {last} (nothing was changed)")
        self.origin, self.mode0 = (c["setlist"], c["preset"]), self.mode()
        self.u.select(7, 127)
        c = self.u.current()
        if (c["setlist"], c["preset"]) != (7, 127):
            raise uc.Fail(f"the scratch preset did not load: {c['setlist']}/{c['preset']}")

    def clear(self):
        self.u.set_blob(uc.test_blob(self.u.get_blob()))

    def add(self, slots):
        for s in slots:
            self.req(39, {98: s, 99: {19: 6, 20: {24: {23: False, 25: GAIN, 26: -1}, 9: 1, 10: True}}})

    def set_up_switches(self):
        self.clear()
        self.add(SLOTS.values())
        for fs, slot in SLOTS.items():
            self.req(56, {98: slot, 102: fs - 1})
        for fs, slot in SLOTS.items():                    # (33 takes the number 1-based, answers 0-based)
            bound = [b[69][98] for b in self.req(33, {102: fs}).get(67) or [] if 69 in b]
            if bound != [slot]:
                raise uc.Fail(f"FS{fs} carries slots {bound} after the assignment, expected [{slot}]")
        self.req(78, {98: 0, 26: 0})                      # select path 1's input: a touch on the switch of the block
        #                                                   that is already selected reports nothing (FS1, 2026-12-20)

    def set_up_pedal(self):
        self.clear()
        self.add(EXP_SLOTS.values())
        for n, slot in EXP_SLOTS.items():
            self.req(37, {98: slot, 26: 0, 28: 0, 29: True, 74: n, 71: 4, 129: False})
            if (self.req(36, {98: slot, 26: 0, 28: 0, 29: True}) or {}).get(0) != n:
                raise uc.Fail(f"EXP {n} is not on slot {slot} after the assignment")

    def to_mode(self, want):
        if self.mode() == want:
            return
        self.send("press:home", "press:fs6", force=True)
        self.until(lambda g: ("setting", MODE_ID, want) in g, 2)
        if self.mode() != want:
            raise uc.Fail(f"FS6 did not change the footswitch mode to {want}")

    def back(self):
        """Always: toe switch, footswitch mode, preset as they were."""
        try:
            if self.toe_odd:
                self.send("press:toe")
            if self.mode0 is not None:
                self.to_mode(self.mode0)
        finally:
            if self.origin:
                self.u.select(*self.origin)
        c = self.u.current()
        return (c["setlist"], c["preset"]) == self.origin


# ------------------------------------------------------------------------------------------------ emulated

def switch_problems(rig, fs):
    """Touch, press, press on one switch -> list of problems (empty: right)."""
    slot, bad = SLOTS[fs], []
    rig.send(f"touch:fs{fs}")
    got = rig.until(lambda g: any(e[0] == "selected" for e in g), 1.0)
    chosen = [e[1] for e in got if e[0] == "selected"]
    if chosen != [slot]:
        bad.append(f"touch selected {chosen or 'nothing'}, expected slot {slot}")
    before = rig.blocks()
    for _ in range(2):
        want = not before[slot][0]
        rig.send(f"press:fs{fs}")
        got = rig.until(lambda g: any(e[0] == "bypass" for e in g), 1.0)
        now = rig.blocks()
        changed = {s: on for s, (on, _) in now.items() if on != before[s][0]}
        if changed != {slot: want}:
            bad.append(f"press changed {changed or 'nothing'}, expected {{{slot}: {want}}}")
        if ("switch", fs - 1, want) not in got:
            bad.append(f"press reported {[e for e in got if e[0] == 'switch'] or 'no switch'}")
        before = now
    return bad


def emulated_switches(rig):
    rig.set_up_switches()
    rig.to_mode(STOMP)
    bad = {fs: p for fs in SWITCHES if (p := switch_problems(rig, fs))}
    if bad:
        raise uc.Fail("; ".join(f"FS{fs}: {', '.join(p)}" for fs, p in bad.items()))
    return f"{len(SWITCHES)} switches: touch selects, two presses bypass and restore, only their own block"


def emulated_pedal(rig):
    rig.set_up_pedal()
    for n, pos in ((1, 100), (2, 80), (1, 20), (2, 40)):
        before = rig.blocks()
        rig.send(f"exp:exp{n}:{pos}")
        rig.until(lambda g: any(e[0] == "param" for e in g), 1.0)
        now, slot = rig.blocks(), EXP_SLOTS[n]
        moved = {s: v for s, (_, v) in now.items() if v != before[s][1]}
        want = LOW + (HIGH - LOW) * pos / 127
        if not moved:
            raise uc.Skip(f"EXP {n} at {pos} changed nothing: a build without NAM_INPUT_EXT=1? (use `foot`)")
        if set(moved) != {slot} or abs(moved[slot] - want) > 0.5:
            raise uc.Fail(f"EXP {n} at {pos} gave {moved}, expected {{{slot}: {want:.1f}}}")
    return "EXP 1 and EXP 2 each move only their own parameter, to the right value"


def emulated_toe(rig):
    before = rig.blocks()
    states = []
    for _ in range(2):
        rig.send("press:toe")
        rig.toe_odd = not rig.toe_odd
        got = rig.until(lambda g: sum(e[0] == "bypass" for e in g) >= len(EXP_SLOTS), 1.0)
        states += [e[2] for e in got if e[0] == "switch" and e[1] == TOE]
        now = rig.blocks()
        if any(now[s][0] == before[s][0] for s in EXP_SLOTS.values()):
            raise uc.Fail(f"the toe switch did not change both EXP blocks' bypass: {before} -> {now}")
        before = now
    if len(states) != 2 or states[0] == states[1]:
        raise uc.Fail(f"the toe switch reported {states}, expected two opposite states")
    return "two presses reported; they bypass and restore both EXP blocks"


def tempos(events):
    return [e[2] for e in events if e[:2] == ("setting", TEMPO_ID)]


def no_global_tap(rig):
    if rig.setting(TEMPO_SELECT_ID) == GLOBAL:
        raise uc.Skip("Tempo Select is Global: tapping would change the stored global tempo")


def emulated_mode(rig):
    rig.to_mode(STOMP)
    seen = []
    for _ in range(2):
        before = rig.mode()
        rig.send("press:home", "press:fs6", force=True)
        got = rig.until(lambda g: any(e[:2] == ("setting", MODE_ID) for e in g), 2)
        now = rig.mode()
        if now == before or ("setting", MODE_ID, now) not in got:
            raise uc.Fail(f"FS6: mode {before} -> {now}, reported {[e for e in got if e[0] == 'setting'] or 'nothing'}")
        seen.append(now)
    if seen[1] != STOMP:
        raise uc.Fail(f"two FS6 presses gave modes {seen}, expected to end in Stomp ({STOMP})")
    return "two FS6 presses change the footswitch mode and change it back"


def emulated_tap(rig):
    no_global_tap(rig)
    rig.send("wait:2.5")                                  # (older taps don't count any more)
    t = rig.clock.monotonic()
    rig.send(*["press:fs12", f"wait:{TAP_GAP}"] * TAPS)
    pace = 60 * TAPS / (rig.clock.monotonic() - t)
    got = tempos(rig.until(lambda g: len(tempos(g)) >= TAPS - 1, 1.0))
    now = rig.setting(TEMPO_ID)
    if len(got) != TAPS - 1:
        raise uc.Fail(f"{TAPS} TAP presses gave {len(got)} tempo reports, expected {TAPS - 1}")
    if abs(got[-1] - pace) > 0.1 * pace or abs(now - got[-1]) > 0.1:
        raise uc.Fail(f"TAP at {pace:.0f} BPM reported {got[-1]:.1f}, the Floor has {now:.1f}")
    return f"{TAPS} TAP presses at {pace:.0f} BPM set the tempo to {now:.1f}"


# ------------------------------------------------------------------------------------------------ by foot

class SwitchLog:
    """What the real footswitches have shown so far, in any order. A press includes a touch, so two presses are enough."""

    def __init__(self):
        self.touched, self.states, self.wrong = set(), {fs: set() for fs in SWITCHES}, []
        self.last = None

    def add(self, e):
        by_slot = {s: fs for fs, s in SLOTS.items()}
        if e[0] == "selected" and e[1] in by_slot:
            self.touched.add(by_slot[e[1]])
        elif e[0] == "switch":
            self.last = e[1] + 1
        elif e[0] == "bypass" and e[1] in by_slot:
            fs = by_slot[e[1]]
            if self.last != fs:
                self.wrong.append(f"FS{self.last} changed FS{fs}'s block")
            self.states[fs].add(e[2])

    def missing(self):
        out = {}
        for fs in SWITCHES:
            m = ([] if fs in self.touched else ["touch"]) + ([] if len(self.states[fs]) == 2 else
                                                             ["press"] if self.states[fs] else ["2 presses"])
            if m:
                out[fs] = " + ".join(m)
        return out


def foot_switches(rig, timeout):
    rig.set_up_switches()
    rig.to_mode(STOMP)
    log, shown, quiet = SwitchLog(), None, rig.clock.monotonic()
    rig.events(0.2)
    rig.say("\n>> Press FS1-FS5 and FS7-FS11 twice each, in any order (not FS6 or FS12).")
    while log.missing() and rig.clock.monotonic() - quiet < timeout:
        for e in rig.events(0.1):
            quiet = rig.clock.monotonic()
            log.add(e)
        left = log.missing()
        if left != shown:
            shown = left
            rig.say("   left: " + (", ".join(f"FS{fs} ({w})" for fs, w in left.items()) or "none"))
    if log.wrong or log.missing():
        raise uc.Fail("; ".join(log.wrong + [f"FS{fs}: no {w} seen" for fs, w in log.missing().items()]))
    return f"{len(SWITCHES)} real switches: touch selects, presses bypass and restore their own block"


def foot_mode(rig, timeout):
    """One press at a time: in Preset mode the other switches load presets."""
    rig.to_mode(STOMP)
    rig.events(0.2)
    for i in range(2):
        before = rig.mode()
        rig.say(f">> Press FS6 (MODE) once{' more' if i else ', and no other switch'}.")
        got = rig.until(lambda g: any(e[:2] == ("setting", MODE_ID) for e in g), timeout)
        if not any(e[:2] == ("setting", MODE_ID) for e in got):
            raise uc.Fail(f"no mode change seen in {timeout:.0f} s")
        if rig.mode() == before:
            raise uc.Fail(f"the mode is still {before} after the press (pressed twice?)")
    if rig.mode() != STOMP:
        raise uc.Fail(f"the second press did not bring Stomp mode back (mode {rig.mode()})")
    return "the real FS6 changes the footswitch mode and changes it back"


def foot_tap(rig, timeout):
    no_global_tap(rig)
    rig.events(0.2)
    rig.say(f">> Tap FS12 (TAP) {TAPS} times, at a steady pace.")
    got = tempos(rig.until(lambda g: len(tempos(g)) >= TAPS - 1, timeout))
    if len(got) < TAPS - 1:
        raise uc.Fail(f"{len(got)} tempo changes seen in {timeout:.0f} s, expected {TAPS - 1}")
    now = rig.setting(TEMPO_ID)
    if abs(now - got[-1]) > 0.1:
        raise uc.Fail(f"TAP reported {got[-1]:.1f} BPM, the Floor has {now:.1f}")
    return f"the real FS12 set the tempo to {now:.1f} BPM (is that your pace?)"


def foot_pedal(rig, timeout):
    """Move, toe, move, toe, move: the toe switch must hand the pedal from one EXP to the other each time."""
    rig.set_up_pedal()
    rig.events(0.2)
    by_slot, seen = {s: n for n, s in EXP_SLOTS.items()}, []
    for i in range(3):
        if i:
            rig.say(">> Press the toe switch (push the pedal down hard at the toe end).")
            got = rig.until(lambda g: any(e[:2] == ("switch", TOE) for e in g), timeout)
            if not any(e[:2] == ("switch", TOE) for e in got):
                raise uc.Fail(f"no toe switch press seen in {timeout:.0f} s")
            rig.toe_odd = not rig.toe_odd
        rig.say(">> Move the pedal slowly all the way back and forth once, without pressing the toe switch.")

        def span(g):
            v = {}
            for e in g:
                if e[0] == "param" and e[1] in by_slot:
                    v.setdefault(by_slot[e[1]], []).append(e[3])
            return {n: max(x) - min(x) for n, x in v.items()}

        got = rig.until(lambda g: max(span(g).values(), default=0) > 0.9 * (HIGH - LOW), timeout)
        spans = span(got)
        full = [n for n, x in spans.items() if x > 0.9 * (HIGH - LOW)]
        if any(e[:2] == ("switch", TOE) for e in got):
            rig.toe_odd = not rig.toe_odd
            raise uc.Fail("the toe switch was pressed during the move: run it again")
        if len(full) != 1 or len(spans) != 1:
            raise uc.Fail(f"move {i + 1}: EXP travel {spans or 'none'}, expected one EXP over its whole range")
        seen.append(full[0])
        rig.say(f"   EXP {full[0]} moved over its whole range")
    if seen[0] == seen[1] or seen[0] != seen[2]:
        raise uc.Fail(f"the toe switch did not swap the pedals: moves gave EXP {seen}")
    return "the real pedal moved EXP " + ", EXP ".join(map(str, seen)) + ", swapped by the toe switch"


# ------------------------------------------------------------------------------------------------ run

def plan(mode, only, timeout):
    if mode == "emulated":
        steps = [("switches", "switches", emulated_switches), ("fixed", "mode", emulated_mode),
                 ("fixed", "tap", emulated_tap), ("pedal", "pedal", emulated_pedal),
                 ("pedal", "toe", emulated_toe)]
    else:
        steps = [("switches", "switches", lambda r: foot_switches(r, timeout)),
                 ("fixed", "mode", lambda r: foot_mode(r, timeout)), ("fixed", "tap", lambda r: foot_tap(r, timeout)),
                 ("pedal", "pedal + toe", lambda r: foot_pedal(r, timeout))]
    return [(name, fn) for group, name, fn in steps if only in (None, group)]


def run(rig, steps, say=print):
    """-> {name: status}; the unit is put back whatever happens."""
    out = {}
    try:
        rig.start()                                       # (a Fail here: nothing was changed, or only the preset)
        for name, fn in steps:
            t = time.monotonic()
            try:
                status, text = uc.PASS, fn(rig)
            except uc.Skip as e:
                status, text = "SKIP", str(e)
            except uc.Fail as e:
                status, text = "FAIL", str(e)
            out[name] = status
            say(f"{status}  {name} ({time.monotonic() - t:.1f} s): {text}")
    finally:
        if rig.origin is not None:
            ok = rig.back()
            say("back on the preset and footswitch mode from before" if ok else
                "NOT back on the preset from before: check")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("emulated", "foot"))
    ap.add_argument("--only", choices=("switches", "fixed", "pedal"), help="fixed: MODE and TAP")
    ap.add_argument("--timeout", type=float, default=60.0, help="foot: seconds without anything happening")
    ap.add_argument("--services", default=uc.DEFAULT_SERVICES)
    a = ap.parse_args(argv)
    folder = os.path.join(HERE, "checks")                 # (on the Pi: every run leaves its output there)
    log = os.path.join(folder, time.strftime(f"control-{a.mode}-%Y%m%d-%H%M%S.txt")) if os.path.isdir(folder) else None

    def say(*x):
        print(*x, flush=True)
        if log:
            with open(log, "a") as f:
                print(*x, file=f)

    with uc.Services(a.services.split(), say=say):
        unit = uc.Unit()
        try:
            out = run(Rig(unit, say), plan(a.mode, a.only, a.timeout), say)
        except uc.Fail as e:
            say("STOPPED:", e)
            return 2
        finally:
            unit.close()
    return 0 if out and "FAIL" not in out.values() else 1


if __name__ == "__main__":
    sys.exit(main())
