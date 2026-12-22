"""control_check.py (footswitches, toe, EXP) against a simulated Floor, right and broken. Offline: never USB."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import control_check as cc  # noqa: E402
import unit_check as uc  # noqa: E402


def note(kind, q, **p):
    return {105: kind, 106: {82: 0, 106: q, **p}}


class Floor:
    """Enough of the Floor as seen on CE1 2026-12-20. `fault` breaks one thing."""

    def __init__(self, fault=None, edited=False, name="New Preset", pedal_fw=True, feet=(), ten=True, touch=1):
        self.fault, self.edited, self.name, self.pedal_fw = fault, edited, name, pedal_fw
        self.ten, self.touch = ten, touch
        self.at, self.mode, self.toe, self.b, self.sw, self.exp = (0, 2), 1, 1, {}, {}, {}
        self.select_tempo, self.tempo, self.taps = 1, 120.0, []
        self.q, self.ed, self.nf, self.ctl, self.t = [], self, self, self, 0.0
        self.feet, self.sent, self.asked = list(feet), [], 0           # feet wait for a '>>'

    # unit_check.Unit's side
    def open(self): return self
    def current(self): return {"setlist": self.at[0], "preset": self.at[1], "name": "x", "raw": {"117": self.edited}}
    def preset_names(self, _): return [(1022, "a"), (1023, self.name)]
    def select(self, s, p): self.at, self.b, self.sw, self.exp = (s, p), {}, {}, {}

    def request(self, op, p, timeout=None):
        if op == 24: return {118: p[118], 119: {21: self.mode, 14: self.select_tempo, 16: self.tempo, 19: self.ten, 17: self.touch}[p[118]]}
        if op == 39:
            self.b[p[98]] = [True, 0.0]
            self.sel = min(self.b)                                 # (block 1 is selected after the adds)
        if op == 56: self.sw[p[102]] = p[98]
        if op == 33: return {102: p[102] - 1, 67: [{69: {98: self.sw[p[102] - 1]}}] if p[102] - 1 in self.sw else None}
        if op == 78: self.sel = p[98]
        if op == 37: self.exp[p[74]] = p[98]
        if op == 36: return {0: next((n for n, s in self.exp.items() if s == p[98]), None)}

    def drain(self, seconds):
        self.t += max(seconds, 0.01)
        if not self.q and self.feet and self.asked:
            self.asked -= 1
            self.act(self.feet.pop(0), real=True)
        q, self.q = self.q, []
        return q + [{105: 22, 106: {82: 0, 68: 10, 121: 27, 106: None}}]

    def monotonic(self): return self.t
    def notes(self, seconds=0.05): return [e for e in map(cc.parse, self.drain(seconds)) if e]

    def act(self, step, real=False):
        kind, name, *v = step.split(":")
        if kind == "exp" or kind == "move":
            if not real and not self.pedal_fw: return
            n = self.toe if kind == "move" else int(name[3:])
            if self.fault == "exp swapped": n = 3 - n
            for pos in ((0, 64, 127) if kind == "move" else (int(v[0]),)):
                s = self.exp[n]
                self.b[s][1] = -120 + 132 * pos / 127
                self.q.append(note(30, {98: s, 28: 0, 119: self.b[s][1]}))
        elif name == "toe":
            if self.fault != "toe keeps pedal": self.toe = 3 - self.toe
            self.q.append({105: 41, 106: {70: 12, 63: self.toe == 1, 66: 0}})
            for s in self.exp.values(): self.flip(s)
        elif kind == "wait": self.t += float(name)
        elif name == "fs12" and kind == "press":
            self.t += 0.3
            self.taps = [t for t in self.taps if self.t - t < 10] + [self.t]
            if len(self.taps) > 1 and self.fault != "dead tap":
                self.tempo = 60 / (self.taps[-1] - self.taps[-2]) * (2 if self.fault == "tap doubled" else 1)
                self.q.append(note(22, {118: 16, 119: self.tempo}))
        elif name == "fs6" and kind == "press":
            if self.fault == "dead fs6" and self.mode == 0: return
            self.mode = 1 - self.mode
            self.q.append(note(22, {118: 21, 119: self.mode}))
        elif name.startswith("fs"):
            i = int(name[2:]) - 1
            if self.mode != 0: raise AssertionError("a footswitch in Preset mode loads a preset")
            if not self.ten and i in (0, 6): raise AssertionError("FS1 / FS7 are Up / Down with 8 switches")
            if self.fault == "dead fs2" and i == 1 or i not in self.sw: return
            s = self.sw[i]
            if self.fault == "crossed" and i in (2, 3): s = self.sw[5 - i]
            if (kind == "touch" and self.touch in (1, 3) or real) and s != self.sel:
                self.sel = s
                self.q.append(note(39, {98: s, 26: 0}))
            if kind == "press":
                self.flip(s, i)
                if self.fault == "fs9 also fs10" and i == 8: self.flip(self.sw[9])

    def flip(self, s, i=None):
        self.b[s][0] = not self.b[s][0]
        if i is not None: self.q.append({105: 41, 106: {70: i, 63: self.b[s][0], 66: 0}})
        self.q.append(note(49, {98: s, 59: self.b[s][0]}))


class Rig(cc.Rig):
    def send(self, *steps, force=False):
        for s in steps:
            self.u.sent.append(s)
            self.u.act(s)

    def blocks(self): return {s: tuple(v) for s, v in self.u.b.items()}
    def clear(self): self.u.b, self.u.sw, self.u.exp = {}, {}, {}


def go(floor, mode="emulated", only=None):
    lines = []

    def say(*x):
        lines.append(" ".join(map(str, x)))
        floor.asked += (100 if "twice each" in lines[-1] else 5 if "Tap FS12" in lines[-1] else 1) if ">>" in lines[-1] else 0

    out = cc.run(Rig(floor, say, clock=floor), cc.plan(mode, only, 5), say)
    assert floor.at == (0, 2) and floor.mode == 1                  # always put back
    return out, "\n".join(lines)


def test_emulated_passes():
    f = Floor()
    out, _ = go(f)
    assert out == dict.fromkeys(("switches", "mode", "tap", "pedal", "toe"), "PASS") and f.toe == 1


@pytest.mark.parametrize("fault, name, text", [
    ("dead fs2", "switches", "FS2: touch selected nothing"), ("crossed", "switches", "FS3: touch selected [4]"),
    ("fs9 also fs10", "switches", "FS9: press changed"), ("exp swapped", "pedal", "EXP 1 at 100"),
    ("dead tap", "tap", "0 tempo reports"), ("tap doubled", "tap", "reported")])
def test_emulated_finds_faults(fault, name, text):
    out, log = go(Floor(fault))
    assert out[name] == "FAIL" and text in log
    assert [n for n, s in out.items() if s == "FAIL"] == [name]


def test_no_pedal_command_is_a_skip():
    out, _ = go(Floor(pedal_fw=False))
    assert out == {"switches": "PASS", "mode": "PASS", "tap": "PASS", "pedal": "SKIP", "toe": "PASS"}


@pytest.mark.parametrize("kw, text", [({"edited": True}, "unsaved"), ({"name": "My Song"}, "not empty")])
def test_refuses_without_touching_anything(kw, text):
    f = Floor(**kw)
    with pytest.raises(uc.Fail, match=text):
        go(f)
    assert f.at == (0, 2) and not f.sent and not f.b


FEET = [f"press:fs{n}" for n in (11, 3, 3, 1, 2, 2, 4, 1, 5, 5, 4, 7, 8, 8, 7, 9, 10, 9, 10, 11)]
MOVES = ["move:p", "press:toe", "move:p", "press:toe", "move:p"]


def test_foot_passes():
    assert go(Floor(feet=FEET), "foot", "switches")[0] == {"switches": "PASS"}
    assert go(Floor(feet=MOVES), "foot", "pedal")[0] == {"pedal + toe": "PASS"}


def test_foot_finds_faults():
    out, log = go(Floor("dead fs2", feet=FEET), "foot", "switches")
    assert out == {"switches": "FAIL"} and "FS2: no touch + 2 presses seen" in log and "FS3:" not in log
    out, log = go(Floor("toe keeps pedal", feet=MOVES), "foot", "pedal")
    assert out == {"pedal + toe": "FAIL"} and "did not swap" in log
    f = Floor(feet=MOVES[:2])                                      # stops after one toe press: it is put back
    out, log = go(f, "foot", "pedal")
    assert out == {"pedal + toe": "FAIL"} and f.toe == 1 and f.sent.count("press:toe") == 1


FIXED = ["press:fs6", "press:fs6"] + ["press:fs12"] * 5


def test_foot_mode_and_tap():
    assert go(Floor(feet=FIXED), "foot", "fixed")[0] == {"mode": "PASS", "tap": "PASS"}
    out, log = go(Floor(fault="dead tap", feet=FIXED), "foot", "fixed")
    assert out == {"mode": "PASS", "tap": "FAIL"} and "0 tempo changes" in log
    out, log = go(Floor(feet=FIXED[:1]), "foot", "fixed")          # stops in Preset mode
    assert out["mode"] == "FAIL" and "no mode change" in log


def test_dead_fs6_is_found():
    f = Floor("dead fs6")
    f.mode = 0
    rig = Rig(f, print, clock=f)
    with pytest.raises(uc.Fail, match="FS6: mode 0 -> 0, reported nothing"):
        cc.emulated_mode(rig)


def test_global_tempo_is_never_tapped():
    for mode, feet in (("emulated", ()), ("foot", FIXED[:2])):
        f = Floor(feet=feet)
        f.select_tempo = 2
        assert go(f, mode, "fixed")[0] == {"mode": "PASS", "tap": "SKIP"} and not f.taps


FEET8 = [f"press:fs{n}" for n in (2, 2, 3, 3, 4, 4, 5, 5, 8, 8, 9, 9, 10, 10, 11, 11)]


def test_eight_switches_leave_fs1_and_fs7_alone():
    f = Floor(ten=False)
    out, log = go(f)
    assert out["switches"] == "PASS" and "8 switches" in log and not any(s in ("press:fs1", "press:fs7", "touch:fs1",
                                                                                "touch:fs7") for s in f.sent)
    out, log = go(Floor(ten=False, feet=FEET8), "foot", "switches")
    assert out == {"switches": "PASS"} and "not FS1, FS6, FS7 or FS12" in log


def test_touch_select_off_is_not_required():
    f = Floor(touch=2)
    out, log = go(f)
    assert out["switches"] == "PASS" and "touch not checked" in log and not any(s.startswith("touch") for s in f.sent)


def test_parse_ignores_idle_and_unknown():
    assert cc.parse({105: 22, 106: {82: 0, 68: 10, 121: 27, 106: None}}) is None
    assert cc.parse(b"x") is None and cc.parse({105: 31, 106: {98: 1}}) is None
    assert cc.parse({105: 41, 106: {70: 12, 63: False, 66: 3334}}) == ("switch", 12, False)
