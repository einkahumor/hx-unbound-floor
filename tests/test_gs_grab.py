"""gs_grab.py against a simulated Global Settings page (no unit): finding ids, defaults, options, ranges, restore."""
import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "helix-floor", "floor", "auto"))
import gs_grab  # noqa: E402


class Setting:
    def __init__(self, sid, value, default, values=None, lo=None, hi=None, step=None, counts=1, wraps=False):
        self.sid, self.value, self.default = sid, value, default
        self.values, self.lo, self.hi, self.step = values, lo, hi, step
        self.counts, self.wraps, self.part = counts, wraps, 0

    def turn(self, n):
        if self.values is not None:
            self.part += n
            moves, self.part = int(self.part / self.counts), self.part - int(self.part / self.counts) * self.counts
            i = self.values.index(self.value) + moves
            i = i % len(self.values) if self.wraps else max(0, min(len(self.values) - 1, i))
            self.value = self.values[i]
        else:
            self.value = round(max(self.lo, min(self.hi, self.value + n * self.step)), 6)


class SimFloor:
    def __init__(self, cols, extra=None, refuse=(), confirm=(), trace=False):
        self.cols = cols                    # col -> Setting
        self.other = dict(extra or {})      # ids not on the page
        self.ops, self.turns = [], 0
        self.refuse, self.trace = set(refuse), trace     # ids op 25 refuses; draw a trace after a shorter text
        self.confirm = {c: 0 for c in confirm}           # columns that show an OK box when turned (no id changes)
        self.drawn = {}

    def all(self):
        d = dict(self.other)
        d.update({s.sid: s.value for s in self.cols.values()})
        return d

    def frame(self):
        fr = np.zeros((480, 800, 3), dtype=np.uint8)
        for col, s in self.cols.items():
            x0, x1 = gs_grab.COLS[col - 1]
            if col in self.confirm and self.confirm[col]:
                fr[gs_grab.VALUE_Y[0]:gs_grab.VALUE_Y[1], x0:x1] = 99
                continue
            text = repr(s.value).encode()[:12]
            if self.trace and len(self.drawn.get(col, b"")) > len(text):
                fr[gs_grab.VALUE_Y[0] + 20:gs_grab.VALUE_Y[0] + 22, x0:x1] = 77   # the dotted trace
            self.drawn[col] = text
            for i, ch in enumerate(text):   # the value's text, one 8 x 16 block a character
                fr[gs_grab.VALUE_Y[0]:gs_grab.VALUE_Y[0] + 16, x0 + 8 * i:x0 + 8 * i + 8] = (ch * 37) % 200 + 40
        return fr

    def turn(self, col, n):
        self.turns += 1
        if col in self.confirm:
            self.confirm[col] += n
            return
        if col in self.cols:
            self.cols[col].turn(n)

    def press_knob(self, col):
        if col in self.cols:
            self.cols[col].value = self.cols[col].default

    def keys(self, *names):
        pass

    def drain(self):
        pass

    def read(self, sid, log=True):
        return self.all()[sid]

    def write(self, sid, v):
        self.ops.append({"op": 25, "msg": {"118": sid, "119": v}})
        for s in self.cols.values():
            if s.sid == sid:
                s.value = v
                return
        self.other[sid] = v

    def read_all(self):
        return self.all()

    def try_write(self, sid, v):
        if sid in self.refuse:
            return False
        self.write(sid, v)
        return True


def run(tmp_path, cols, extra=None, **kw):
    f = SimFloor(cols, extra, **kw)
    r = gs_grab.Run(f, str(tmp_path), "SIM", say=lambda *a: None)
    return f, r


def test_flag(tmp_path):
    f, r = run(tmp_path, {2: Setting(26, True, True, values=[False, True])}, {25: True})
    res = r.step_col("disp", 1, 2)
    assert res["id"] == 26 and res["default"] is True and res["options"] == [False, True]
    assert res["restored"] and f.cols[2].value is True and not res.get("wraps")
    pngs = sorted(x["png"] for x in r.grabs)
    assert "26_true_default.png" in pngs and "26_false.png" in pngs and "26_true_orig.png" in pngs
    assert all(os.path.exists(tmp_path / p) for p in pngs)
    lines = [json.loads(x) for x in open(tmp_path / "grabs.jsonl")]
    assert {x["build"] for x in lines} == {"SIM"}


def test_choice_four_counts_a_value(tmp_path):
    vals = list(range(17))
    f, r = run(tmp_path, {1: Setting(9, 5, 0, values=vals, counts=4)})
    res = r.step_col("midi", 1, 1)
    assert res["options"] == vals and res["min"] == 0 and res["max"] == 16 and res["default"] == 0
    assert res["restored"] and f.cols[1].value == 5


def test_wrapping_choice(tmp_path):
    f, r = run(tmp_path, {3: Setting(73, 1, 0, values=[0, 1, 2], wraps=True)})
    res = r.step_col("prefs", 1, 3)
    assert sorted(res["options"]) == [0, 1, 2] and res["wraps"] and res["restored"]


def test_number_float(tmp_path):
    f, r = run(tmp_path, {4: Setting(153, 0.0, 0.0, lo=-20.0, hi=20.0, step=0.1)})
    res = r.step_col("ins", 1, 4, risky=True)
    assert res["min"] == -20.0 and res["max"] == 20.0 and res["step"] == 0.1 and res["default"] == 0.0
    assert res["min_end_seen"] and res["max_end_seen"] and res["restored"] and f.cols[4].value == 0.0
    assert len(r.grabs) == 5                         # orig, default, step, max, min: no per-value grabs


def test_number_int_many_values(tmp_path):
    f, r = run(tmp_path, {1: Setting(15, 120, 120, lo=30, hi=240, step=1)})
    res = r.step_col("midi", 1, 1)
    assert res.get("number") and res["min"] == 30 and res["max"] == 240 and res["restored"]


def test_risky_id_written_back_and_skipped(tmp_path):
    f, r = run(tmp_path, {1: Setting(11, True, True, values=[False, True])})
    res = r.step_col("midi", 1, 1)
    assert "RISKY" in res["skipped"] and f.cols[1].value is True and r.grabs == []


def test_empty_column_skipped(tmp_path):
    f, r = run(tmp_path, {1: Setting(26, True, True, values=[False, True])})
    res = r.step_col("disp", 1, 5)
    assert res["id"] is None and "didn't change" in res["skipped"]


def test_restore_from_backup(tmp_path):
    f, _ = run(tmp_path, {1: Setting(26, False, True, values=[False, True])}, {27: 1})
    backup = {"ids": {"26": {"v": True}, "27": {"v": 0}, "99": {"err": "refused"}}}
    left = gs_grab.restore(f, backup, say=lambda *a: None)
    assert left == [] and f.cols[1].value is True and f.other[27] == 0


def test_unwritable_number_put_back_by_knob(tmp_path):
    f, r = run(tmp_path, {6: Setting(16, 120.0, 120.0, lo=20.0, hi=240.0, step=0.1)}, refuse={16})
    res = r.step_col("midi", 1, 6)
    assert res["id"] == 16 and res["put_back"] == "knob" and res["writable"] is False and res["restored"]
    assert abs(f.cols[6].value - 120.0) < 1e-6 and res["min"] == 20.0 and res["max"] == 240.0


def test_unwritable_not_default_put_back_by_counts(tmp_path):
    f, r = run(tmp_path, {6: Setting(16, 121.5, 120.0, lo=20.0, hi=240.0, step=0.1)}, refuse={16})
    res = r.step_col("midi", 1, 6)
    assert res["put_back"] == "knob" and res["restored"] and abs(f.cols[6].value - 121.5) < 1e-6


def test_confirm_box_skipped_and_turned_back(tmp_path):
    f, r = run(tmp_path, {6: Setting(128, 0, 0, values=[0, 1])}, confirm={6})
    res = r.step_col("prefs", 1, 6)
    assert res["id"] is None and "confirmation" in res["skipped"] and "NOT" not in res["skipped"]
    assert f.confirm[6] == 0 and f.cols[6].value == 0


def test_trace_after_shorter_text_is_not_a_new_option(tmp_path):
    f, r = run(tmp_path, {4: Setting(66, 5, 5, values=[100, 5, 20], counts=4)}, trace=True)
    res = r.step_col("exp", 1, 4)
    assert res["options"] == [100, 5, 20] and res["restored"]
