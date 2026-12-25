"""unit_check.py (scripted unit checks, UNIT_CHECKS_PLAN.md): suite R against a fake unit, the tag finder, settings
parsing, the reference compare, the report and the Pi service handling. Offline: never USB."""
import json
import os
import subprocess
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import unit_check as uc  # noqa: E402


def screen(seed=1):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 255, (480, 800, 3), dtype=np.uint8)


def window(tag=b"CE1"):
    d = bytearray(768000)
    s = tag + b" Firmware 3.80.0-abc"
    d[0x422c:0x422c + len(s)] = s
    return bytes(d)


class FakeUnit:
    def __init__(self, tag=b"CE1", frame=None, settings=None, setlists=None):
        self.tag, self._frame = tag, frame if frame is not None else screen()
        self._settings = settings if settings is not None else {158: 1, 120: 1}
        self.setlists = setlists if setlists is not None else {7: [(896, "A"), (1023, "New Preset")]}
        self.closed, self.peeked, self.writes = 0, [], []

    def peek(self, base):
        self.peeked.append(base)
        return window(self.tag) if base == 0x280c0000 and self.tag is not None else bytes(768000)

    def frame(self):
        return self._frame

    def current(self):
        return {"setlist": 0, "preset": 2, "name": "01C"}

    def preset_names(self, setlist):
        return self.setlists.get(setlist, [])

    def settings(self, ids):
        return {i: self._settings.get(i) for i in ids}

    def close(self):
        self.closed += 1


def run(tmp_path, unit, *args):
    out = tmp_path / "out"
    rc = uc.main(["run", "--out", str(out), *args], unit=unit, services_run=lambda *a, **k: subprocess.CompletedProcess(a, 3))
    data = json.loads((out / "results.json").read_text())
    return rc, {r["name"]: r for r in data["results"]}, out


def test_find_tag():
    assert uc.find_tag(window(b"CE1")) == "CE1"
    assert uc.find_tag(window(b"HGT1")) == "HGT1"
    d = bytearray(1000); d[100:100 + 20] = b"\0Firmware 3.80.0-x\0\0"
    assert uc.find_tag(bytes(d)) == ""
    assert uc.find_tag(bytes(1000)) is None


def test_parse_setting():
    assert uc.parse_setting(158, "158 = 4 [int]\n") == 4
    assert uc.parse_setting(120, "120 = true [bool]\n") == "true [bool]"
    assert uc.parse_setting(120, "120: no value\n") is None
    with pytest.raises(uc.Fail):
        uc.parse_setting(158, "error: no device\n")


def test_suite_r_passes(tmp_path):
    rc, r, out = run(tmp_path, FakeUnit(), "--expect-tag", "CE1")
    assert rc == 0
    assert {k: v["status"] for k, v in r.items()} == {"tag": "PASS", "mirror": "PASS", "screen_ref": "SKIP",
                                                     "current": "PASS", "scratch": "PASS", "settings": "PASS"}
    assert "setlist 7 32D (index 1023) \"New Preset\"" in r["scratch"]["detail"]
    assert (out / "home.png").exists() and "**PASS**" in (out / "report.md").read_text()


def test_wrong_tag_fails(tmp_path):
    rc, r, _ = run(tmp_path, FakeUnit(tag=b"HGT1"), "--expect-tag", "CE1")
    assert rc == 1 and r["tag"]["status"] == "FAIL" and "HGT1" in r["tag"]["detail"]


def test_no_tag_string(tmp_path):
    u = FakeUnit(tag=None)
    rc, r, _ = run(tmp_path, u, "--only", "tag")
    assert rc == 0 and r["tag"]["status"] == "PASS" and "no tag" in r["tag"]["detail"] and u.peeked == list(uc.TAG_WINDOWS)
    rc, r, _ = run(tmp_path, FakeUnit(tag=None), "--only", "tag", "--expect-tag", "CE1")
    assert rc == 1 and r["tag"]["status"] == "FAIL"


def test_blank_screen_fails(tmp_path):
    rc, r, _ = run(tmp_path, FakeUnit(frame=np.zeros((480, 800, 3), np.uint8)), "--only", "mirror")
    assert r["mirror"]["status"] == "FAIL" and "blank" in r["mirror"]["detail"]


def test_settings_out_of_range(tmp_path):
    rc, r, _ = run(tmp_path, FakeUnit(settings={158: 12, 120: 1}), "--only", "settings")
    assert r["settings"]["status"] == "FAIL" and "158 = 12" in r["settings"]["detail"]


def test_last_setlist_with_presets(tmp_path):
    rc, r, _ = run(tmp_path, FakeUnit(setlists={3: [(384, "x"), (389, "y")]}), "--only", "scratch")
    assert "setlist 3 02B (index 389)" in r["scratch"]["detail"]


def test_crash_is_error_and_rest_runs(tmp_path):
    u = FakeUnit()
    u.current = lambda: 1 / 0
    rc, r, out = run(tmp_path, u, "--only", "current", "scratch")
    assert rc == 1 and r["current"]["status"] == "ERROR" and r["scratch"]["status"] == "PASS"
    assert "ZeroDivisionError" in (out / "errors.txt").read_text()


def test_all_errors_exit_2(tmp_path):
    u = FakeUnit()
    u.current = lambda: (_ for _ in ()).throw(OSError("no device"))
    rc, r, _ = run(tmp_path, u, "--only", "current")
    assert rc == 2


def test_reference_compare(tmp_path):
    ref = tmp_path / "ref"
    ref.mkdir()
    a = screen(1)
    uc.save_png(a, str(ref / "home.png"))
    assert (uc.load_png(str(ref / "home.png")) == a).all()
    rc, r, _ = run(tmp_path, FakeUnit(frame=a), "--ref", str(ref), "--only", "mirror", "screen_ref")
    assert r["screen_ref"]["status"] == "PASS"
    rc, r, _ = run(tmp_path, FakeUnit(frame=screen(2)), "--ref", str(ref), "--only", "mirror", "screen_ref")
    assert r["screen_ref"]["status"] == "FAIL"


def test_services_stop_and_start_only_active():
    calls = []

    def fake(cmd, **k):
        calls.append(cmd)
        active = cmd[:2] == ["systemctl", "is-active"] and cmd[-1] == "fretwire-serve"
        return subprocess.CompletedProcess(cmd, 0 if active or cmd[0] == "sudo" else 3)
    uc.time.sleep, keep = (lambda s: None), uc.time.sleep
    try:
        with uc.Services(["hxbridge-usb", "fretwire-serve"], run=fake, say=lambda s: None):
            pass
    finally:
        uc.time.sleep = keep
    assert ["sudo", "-n", "systemctl", "stop", "fretwire-serve"] in calls
    assert calls[-1] == ["sudo", "-n", "systemctl", "start", "fretwire-serve"]


def test_unit_settings_closes_session_and_skips_without_tool(tmp_path):
    u = uc.Unit(ctl_factory=lambda: None, fretwire=str(tmp_path / "nope"))
    with pytest.raises(uc.Skip):
        u.settings((158,))
    tool = tmp_path / "fretwire"
    tool.write_text("")

    class Ctl:
        closed = False

        def close(self):
            Ctl.closed = True
    u = uc.Unit(ctl_factory=Ctl, fretwire=str(tool),
                run=lambda cmd, **k: subprocess.CompletedProcess(cmd, 0, f"{cmd[2]} = 2 [int]\n", ""))
    u.open()
    assert u.settings((158, 120)) == {158: 2, 120: 2} and Ctl.closed and u.ctl is None


def test_list_names_every_check(capsys):
    assert uc.main(["list"]) == 0
    out = capsys.readouterr().out
    for n in ("tag", "mirror", "screen_ref", "current", "scratch", "settings"):
        assert f"R/{n}:" in out


def test_list_names_floor_and_stomp_forms():
    assert uc.list_names([{897: b"New Preset\0"}, {896: b"A\0junk"}]) == [(896, "A"), (897, "New Preset")]
    assert uc.list_names([{3: {0x6d: b"Clean\0"}}]) == [(3, "Clean")]
    assert [uc.preset_label(i) for i in (0, 3, 4, 127, 1023)] == ["01A", "01D", "02A", "32D", "32D"]


# --------------------------------------------------------------------------- suite E against a simulated unit

EMPTY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "floor_ce1_empty_editbuf.bin")
DEFAULTS = {uc.GAIN: [0.0], uc.WAH: [0.0, 1.0, 4.0], uc.HGK: uc.HGK_PARAMS, uc.HGKS: uc.HGK_PARAMS,
            uc.AMPS[0]: [5.0, 5.0], uc.AMPS[1]: [5.0, 5.0], 99: [0.5],        # 99: a stock compressor (no Sidechain)
            438: [0.5], 442: [0.5], 451: [0.5]}                                 # Legacy filters
LOW, HIGH = -120.0, 12.0                                                       # Gain's ends (control_check)


class SimE(FakeUnit):
    """The Floor as suite E sees it (CE1 2026-12-18 .. 22): the edit buffer, the editor commands the checks use (24, 33,
    36, 37, 39, 56, 78), the notifications and the UI. `broken` turns one thing off; `has` is what the build has."""

    def __init__(self, broken=None, modified=False, has=("hgk", "exp", "meter")):
        super().__init__()
        self.blob, self.broken, self.modified, self.has = open(EMPTY, "rb").read(), broken, modified, set(has)
        self.cur, self.t, self.q, self.clock = (0, 0), 0.0, [], self
        self.view, self.page, self.sel, self.listen, self.msg = "home", 1, 1, {}, False
        self.row, self.col, self.mode, self.fs6, self.toes = 0, 1, 1, 0, 0       # mode 1: Preset (the owner's)
        self.toe, self.sw, self.exp, self.taps, self.tempo, self.tempo_select = 1, {}, {}, [], 120.0, 1
        self.added, self.ten = [], True

    def monotonic(self):
        return self.t

    def current(self):
        return {"setlist": self.cur[0], "preset": self.cur[1], "name": "New Preset", "raw": {"117": self.modified}}

    def select(self, setlist, preset):
        self.cur, self.blob = (setlist, preset), open(EMPTY, "rb").read()
        self.modified, self.listen, self.sw, self.exp, self.tempo = False, {}, {}, {}, 120.0

    def get_blob(self):
        return self.blob

    def set_blob(self, blob):
        self.blob, self.listen, self.page, self.sw, self.exp = blob, {}, 1, {}, {}   # the selection stays (CE1, re5)

    def settle(self, seconds):
        self.t += seconds

    # -- the edit buffer
    def _edit(self, wire, fn=None):
        import hx_ctl
        magic, sec = hx_ctl.decode_preset(self.blob)
        dsp, i = divmod(wire, 20)
        if not 1 <= i <= 8 or sec[dsp][22][i].get(19) == hx_ctl.EMPTY_TYPE:
            return None
        b = sec[dsp][22][i][20]
        if fn:
            fn(b)
            self.blob = hx_ctl.encode_preset(magic, sec)
        return b

    def model(self, wire):
        return (self._edit(wire) or {}).get(24, {}).get(25)

    def add_block(self, slot, model):
        import hx_ctl
        if self.broken == "add" or (self.broken == "path2" and slot > 20):
            return None
        assert model not in (uc.HGK, uc.HGKS) or "hgk" in self.has, "a model the build hasn't got was sent"
        magic, sec = hx_ctl.decode_preset(self.blob)
        p = list(DEFAULTS[model])
        sec[slot // 20][22][slot % 20] = {19: 6, 20: {24: {23: False, 25: model, 26: -1}, 9: 1, 10: True,
                                                      11: {2: len(p), 3: len(p), 4: p}, 12: {2: 0, 3: 0, 4: []}}}
        self.blob = hx_ctl.encode_preset(magic, sec)
        self.added.append(model)
        return {}

    def _choose(self, wire):
        if wire != self.sel:
            self.sel, self.page = wire, 1
            self.q.append(("selected", wire))

    def _flip(self, wire, fs=None):
        def f(b):
            b[10] = not b[10]
        b = self._edit(wire, f)
        if b is not None:
            if fs is not None:
                self.q.append(("switch", fs, b[10]))
            self.q.append(("bypass", wire, b[10]))

    def _param(self, wire, value=None, add=0.0):
        def f(b):
            b[11][4][0] = value if value is not None else b[11][4][0] + add
        b = self._edit(wire, f)
        if b is not None:
            self.q.append(("param", wire, 0, b[11][4][0]))

    # -- the USB side
    def request(self, op, p=None, timeout=5):
        if op == 24:
            return {118: p[118], 119: {21: self.mode, 14: self.tempo_select, 16: self.tempo, 19: self.ten, 17: 1}.get(p[118])}
        if op == 39:
            return self.add_block(p[98], p[99][20][24][25])
        if op == 56:
            self.sw[p[102]] = p[98]
        if op == 33:
            i = p[102] - 1
            return {102: i, 67: [{69: {98: self.sw[i]}}] if i in self.sw else None}
        if op == 78 and (p[98] == 0 or self.model(p[98])):           # (an empty slot: left as it is)
            self._choose(p[98])
        if op == 37:
            self.exp[p[74]] = p[98]
        if op == 36:
            return {0: next((n for n, s in self.exp.items() if s == p[98]), None)}

    def select_block(self, slot):
        self.request(78, {98: slot, 26: 0})

    def notes(self, seconds=0.05):
        self.t += max(seconds, 0.01)
        q, self.q = self.q, []
        return q

    def touch_held(self, fs, seconds=1.2):
        self.events([f"touch:{fs}:long"])
        held = self.frame()
        if self.broken == "touch_short":                 # the dialog is gone by the release
            self.view = "home"
        return held, self.frame()

    # -- the controls
    def events(self, steps, force=False, settle=0.6):
        self.t += settle
        for st in steps:
            self.step(st.split(":"), force)

    def step(self, w, force):
        verb, k = w[0], (w[1] if len(w) > 1 else None)
        home = self.view == "home"
        if verb == "wait":
            self.t += float(k)
        elif verb == "press" and k == "home":
            self.view = "home"
        elif verb == "press" and k == "joy_press" and home:
            self.view, self.row, self.item, self.col = "picker", 0, 0, 1
        elif verb == "turn" and k == "joy" and self.view == "picker":
            self.row = max(0, self.row + int(w[2])) if self.col == 1 else self.row
            self.item = max(0, self.item + int(w[2])) if self.col == 3 else self.item
        elif verb == "press" and k == "joy_right" and self.view == "picker":
            self.col += 1
        elif verb == "press" and k == "joy_press" and self.view == "picker":
            model = {3: uc.HGK if "hgk" in self.has else 99, 10: uc.WAH,
                     9: 438 if self.item else 451 if self.broken == "legacy" else 442}.get(self.row)
            if model and self.broken != "picker":
                self.add_block(self.sel, model)
            self.view = "home"
        elif verb == "press" and k in ("joy_right", "joy_left") and home:
            dsp, i = divmod(self.sel, 20)
            self._choose(dsp * 20 + max(1, min(8, i + (1 if k == "joy_right" else -1))))
        elif verb == "press" and k in ("joy_up", "joy_down") and home and \
                not (self.broken == "stuck_p2" and k == "joy_up"):
            self._choose((20 if k == "joy_down" else 0) + max(1, self.sel % 20))
        elif verb == "press" and k == "bypass" and self.broken != "bypass":
            self._flip(self.sel)
        elif verb == "press" and k == "amp" and home and self.broken != "amp":
            amps = [s for s in range(1, 9) if self.model(s) in uc.AMPS]
            if amps:
                self._choose(amps[(amps.index(self.sel) + 1) % len(amps)] if self.sel in amps else amps[0])
        elif verb == "turn" and k == "knob6" and self.page == 1 and self.model(self.sel) == uc.HGK:
            def f(b):
                b[11][4][5] = max(0, min((uc.KEY_ENTRIES - 1) * 4, b[11][4][5] * 4 + int(w[2]))) // 4 if self.broken != "key" else 0
            self._edit(self.sel, f)
        elif verb == "turn" and k == "knob1" and self.broken != "knob":
            self._param(self.sel, add=1.35 * int(w[2]))
        elif verb == "press" and k == "page_right" and home:
            self.page = 2
        elif verb == "turn" and k == "knob3" and self.page == 2 and home and \
                self.broken == "lose_turn" and not getattr(self, "lost", False):
            self.lost = True                              # the encoder's part-step: this turn does nothing
        elif verb == "turn" and k == "knob3" and self.page == 2 and home and self.model(self.sel) in (uc.HGK, uc.HGKS):
            if self.broken != "exclusive" and not (self.broken == "excl_dsp" and self.sel < 20):
                self.listen = {}
            self.listen[self.sel] = True
        elif verb == "press" and k == "action":
            self.view = "action"
        elif verb == "press" and k == "knob3" and self.view == "action" and self.broken != "clear":
            self.listen, self.msg, self.view = {}, True, "home"
        elif verb == "press" and k == "toe":
            self.toe = 3 - self.toe
            self.q.append(("switch", 12, self.toe == 1))
            if self.broken != "toe" and not (self.broken == "toe_once" and self.toes >= 1):
                for s in self.exp.values():
                    self._flip(s)
            self.toes += 1
        elif verb == "exp" and "exp" in self.has and self.broken != "pedal":
            slot = self.exp.get(int(k[3:]))
            if slot:
                self._param(slot, value=LOW + (HIGH - LOW) * int(w[2]) / 127)
        elif verb == "press" and k == "fs6":
            assert force, "FS6 without force"
            self.fs6 += 1
            if self.broken == "crash_after_fs6" and self.fs6 == 1:
                self.mode = 1 - self.mode
                raise RuntimeError("usb gone")
            if self.broken != "fs6":
                self.mode = 1 - self.mode
                self.q.append(("setting", 21, self.mode))
        elif verb == "press" and k == "fs12":
            self.t += 0.3
            self.taps = [t for t in self.taps if self.t - t < 10] + [self.t]
            if len(self.taps) > 1:
                self.tempo = 60 / (self.taps[-1] - self.taps[-2])
                self.q.append(("setting", 16, self.tempo))
        elif verb in ("press", "touch") and k.startswith("fs"):
            fs = int(k[2:])
            if self.mode != 0:
                assert verb == "touch", "a footswitch pressed in Preset mode (it loads a preset)"
                return
            assert self.ten or fs not in (1, 7), "FS1 / FS7 are Up / Down with 8 switches (a bank change)"
            if verb == "touch" and len(w) > 2 and w[2] == "long":
                if self.broken != "touch":
                    self.view = "assign"
                return
            slot = self.sw.get(fs - 1)
            if slot is None or (self.broken == "dead fs2" and fs == 2):
                return
            self._choose(slot)
            if verb == "press":
                self._flip(slot, fs - 1)

    def frame(self):
        a = np.zeros((480, 800, 3), np.uint8)
        a[::7, ::5] = 200                                           # not blank
        y0, y1 = uc.METER_Y
        for x0, x1 in uc.METER_X.values():
            a[y0:y1, x0:x1] = 0                                     # the meters' insides: dark unless lit
        if "meter" in self.has:
            for x in uc.METER_EDGES:
                a[y0 - 1:y1 + 1, x] = 132
        else:
            a[y0:y1, uc.METER_EDGES[0]] = 0
        if self.view in ("picker", "assign", "action"):
            a[0:350, :, 1] = {"picker": 90, "assign": 140, "action": 30}[self.view]
        if self.page == 1 and self.model(self.sel) == uc.HGK:
            x0, y0, x1, y1 = uc.KNOB6
            key = self._edit(self.sel)[11][4][5]
            a[y0:y1, x0:x1, 1] = 10 * key + (80 if self.broken == "label" and key == 8 else 0)
        if "meter" in self.has:
            for dsp, (x0, x1) in uc.METER_X.items():                  # 16 px an amp, 1 px another block
                cost = sum(16 if self.model(s) in uc.AMPS else 1 for s in range((dsp - 1) * 20 + 1, (dsp - 1) * 20 + 9)
                           if self.model(s))
                if self.broken == "meter" and dsp == 2:
                    cost = 0
                y0, y1 = uc.METER_Y
                a[y0:y1, x0:x0 + min(cost, x1 - x0), 1] = 200
        if self.page == 2 and self.listen.get(self.sel):
            x0, y0, x1, y1 = uc.KNOB3
            a[y0:y1, x0:x1, 0] = 255
        if self.msg:
            x0, y0, x1, y1 = uc.MSG
            a[y0:y1, x0:x1, 2] = 255
            self.msg = False                                        # the message shows for a moment
        return a


E_NAMES = ["scratch", "bypass", "knob", "path2", "amp", "picker", "dsp_meter", "switches", "mode", "tap", "pedal", "toe",
           "touch_assign", "hgk_picker", "legacy_filters", "hgk_load", "listen_clear", "exclusive", "ngk",
           "dck", *uc.OTHERS, "listen_path2", "key_labels",
           "restore"]
HGK_NAMES = ["legacy_filters", "hgk_load", "listen_clear", "exclusive", "listen_path2", "key_labels"]


def run_e(tmp_path, unit, *args):
    out = tmp_path / "out"
    rc = uc.main(["run", "--suite", "E", "--out", str(out), *args], unit=unit,
                 services_run=lambda *a, **k: subprocess.CompletedProcess(a, 3))
    data = json.loads((out / "results.json").read_text())
    return rc, {r["name"]: r for r in data["results"]}


def statuses(r):
    return {k: v["status"] for k, v in r.items()}


def test_suite_e_passes_and_restores(tmp_path):
    u = SimE()
    u.cur = (0, 2)
    rc, r = run_e(tmp_path, u)
    assert [k for k in r] == E_NAMES
    assert statuses(r) == {k: "SKIP" if k in ("ngk", "dck", *uc.OTHERS) else "PASS" for k in E_NAMES}, r       # (ngk: only with --expect ngk)
    assert rc == 0 and u.cur == (0, 2) and "01C" in r["restore"]["detail"]
    assert u.mode == 1 and u.toe == 1                       # Preset mode and the toe switch as before
    assert "Features: exp found, hgk found, meter found" in (tmp_path / "out" / "report.md").read_text()


def test_other_build_runs_the_general_checks_and_skips_the_rest(tmp_path):
    u = SimE(has=())
    rc, r = run_e(tmp_path, u)
    want = {k: "PASS" for k in E_NAMES}
    want.update({k: "SKIP" for k in ["dsp_meter", "pedal", "hgk_picker", "ngk", "dck", *uc.OTHERS] + HGK_NAMES})
    assert statuses(r) == want, r
    assert rc == 0 and uc.HGK not in u.added                # never sent a model the build may not have
    assert "the build has no Hard Gate Key" in r["hgk_load"]["detail"]
    assert "Features: exp not found, hgk not found, meter not found" in (tmp_path / "out" / "report.md").read_text()


def test_expect_turns_a_missing_feature_into_a_fail(tmp_path):
    rc, r = run_e(tmp_path, SimE(has=("meter",)), "--expect", "hgk,exp")
    assert rc == 1 and r["hgk_picker"]["status"] == "FAIL" and r["pedal"]["status"] == "FAIL"
    assert "--expect hgk" in r["hgk_picker"]["detail"] and r["dsp_meter"]["status"] == "PASS"
    assert r["hgk_load"]["status"] == "SKIP"


def test_expect_refuses_unknown_features(tmp_path):
    with pytest.raises(SystemExit, match="unknown feature"):
        run_e(tmp_path, SimE(), "--expect", "hgk,wing")


@pytest.mark.parametrize("broken,check", [
    ("bypass", "bypass"), ("knob", "knob"), ("path2", "path2"), ("stuck_p2", "path2"), ("amp", "amp"),
    ("picker", "picker"), ("meter", "dsp_meter"), ("dead fs2", "switches"), ("toe", "toe"), ("toe_once", "toe"),
    ("touch", "touch_assign"), ("clear", "listen_clear"), ("exclusive", "exclusive"), ("excl_dsp", "listen_path2"),
    ("key", "key_labels"), ("legacy", "legacy_filters")])
def test_suite_e_catches(tmp_path, broken, check):
    u = SimE(broken=broken)
    rc, r = run_e(tmp_path, u)
    assert rc == 1 and r[check]["status"] == "FAIL", r[check]
    assert r["restore"]["status"] == "PASS" and u.mode == 1


def test_bypass_failure_skips_what_needs_its_blocks(tmp_path):
    rc, r = run_e(tmp_path, SimE(broken="bypass"))
    assert r["knob"]["status"] == "SKIP" and r["amp"]["status"] == "SKIP" and r["switches"]["status"] == "PASS"


def test_suite_e_refuses_unsaved_edits(tmp_path):
    u = SimE(modified=True)
    rc, r = run_e(tmp_path, u)
    assert r["scratch"]["status"] == "FAIL" and "unsaved" in r["scratch"]["detail"]
    assert u.cur == (0, 0) and r["bypass"]["status"] == "SKIP" and r["switches"]["status"] == "SKIP"
    assert r["restore"]["status"] == "SKIP" and not u.added
    rc, r = run_e(tmp_path, SimE(modified=True), "--force")
    assert r["scratch"]["status"] == "PASS"


def test_test_blob_round_trip():
    import hx_ctl
    blob = uc.test_blob(open(EMPTY, "rb").read(), [uc.HGK, uc.HGKS])
    got = uc.path_a(blob)
    assert {s: m[0] for s, m in got.items()} == {0: 382, 1: 518}
    assert got[0][2][5] == 0 and isinstance(got[0][2][5], int) and isinstance(got[0][2][0], float)
    assert hx_ctl.decode_preset(blob)[0].startswith("l6-helix")


def test_stomp_mode_for_the_run_and_back(tmp_path):
    u = SimE()
    rc, r = run_e(tmp_path, u)
    assert u.fs6 == 4 and u.mode == 1                       # to Stomp, E/mode's two, back to Preset at the end
    u = SimE()
    u.mode = 0
    run_e(tmp_path, u)
    assert u.fs6 == 2 and u.mode == 0                       # already Stomp: only E/mode's two


def test_restore_puts_mode_back_after_a_crash(tmp_path):
    u = SimE(broken="crash_after_fs6")
    rc, r = run_e(tmp_path, u)
    assert r["switches"]["status"] == "ERROR" and r["restore"]["status"] == "PASS"
    assert u.mode == 1 and u.cur == (0, 0)


def test_eight_stomp_switches(tmp_path):
    u = SimE()
    u.ten = False
    rc, r = run_e(tmp_path, u)
    assert r["switches"]["status"] == "PASS" and "8 switches" in r["switches"]["detail"] and rc == 0


def test_touch_caught_while_held(tmp_path):
    rc, r = run_e(tmp_path, SimE(broken="touch_short"))
    assert r["touch_assign"]["status"] == "PASS", r["touch_assign"]


def test_picker_finds_the_wah_on_path_2(tmp_path):
    u = SimE(broken="stuck_p2")
    u.sel = 21                                              # path 2 still selected when the preset is emptied
    rc, r = run_e(tmp_path, u, "--only", "scratch", "picker")
    assert r["picker"]["status"] == "PASS" and "path 2A" in r["picker"]["detail"]


def test_key_labels_reference(tmp_path):
    rc, r = run_e(tmp_path, SimE())
    assert r["key_labels"]["status"] == "PASS" and "18 Key entries (0..17)" in r["key_labels"]["detail"]
    ref = tmp_path / "ref"
    ref.mkdir()
    (ref / "e_key_labels.png").write_bytes((tmp_path / "out" / "e_key_labels.png").read_bytes())
    rc, r = run_e(tmp_path, SimE(), "--ref", str(ref))
    assert r["key_labels"]["status"] == "PASS" and "as the reference" in r["key_labels"]["detail"]
    rc, r = run_e(tmp_path, SimE(broken="label"), "--ref", str(ref))
    assert r["key_labels"]["status"] == "FAIL" and "entry 8" in r["key_labels"]["detail"]


def test_listen_turn_retried_when_lost(tmp_path):
    rc, r = run_e(tmp_path, SimE(broken="lose_turn"))
    assert r["listen_clear"]["status"] == "PASS" and rc == 0


def test_settings_pack_word_is_no_key_listen_output(tmp_path):
    rc, r, _ = run(tmp_path, FakeUnit(settings={158: 2, 120: 0x50000123}), "--only", "settings")
    assert r["settings"]["status"] == "PASS" and "pack word" in r["settings"]["detail"]
    rc, r, _ = run(tmp_path, FakeUnit(settings={158: 2, 120: 0}), "--only", "settings")
    assert r["settings"]["status"] == "FAIL" and "120 = 0" in r["settings"]["detail"]


def test_parse_note_forms():
    assert uc.parse_note({105: 39, 106: {82: 0, 106: {98: 21, 26: 0}}}) == ("selected", 21)
    assert uc.parse_note({105: 49, 106: {82: 0, 106: {98: 1, 59: False}}}) == ("bypass", 1, False)
    assert uc.parse_note({105: 30, 106: {82: 0, 106: {98: 1, 29: True, 26: 0, 28: 0, 119: 5.4}}}) == ("param", 1, 0, 5.4)
    assert uc.parse_note({105: 22, 106: {82: 0, 68: 10, 121: 27, 106: None}}) is None


# ---- --look: builds with the new screens (Look A)
@pytest.fixture
def look():
    names = ("LOOK", "MSG", "KNOB1", "KNOB3", "KNOB5", "KNOB6", "LABELS")
    old = {n: getattr(uc, n) for n in names}
    uc.look_a()
    yield
    for n, v in old.items():
        setattr(uc, n, v)


def test_list_steps_stock_layout_as_before():
    right = "press:joy_right"
    assert uc.list_steps(10, 0, [right, right]) == ["press:home", "press:joy_up", "press:joy_press"] + ["turn:joy:-1"] * 12 \
        + ["turn:joy:1"] * 10 + [right, right]


def test_list_steps_new_screens(look):
    """The tabs by press, turn, press; never the stock list's joystick right (it moves in the grid there)."""
    s = uc.list_steps(3, 3, ["press:joy_right"], ["turn:joy:1"])
    assert "press:joy_right" not in s and s[-5:] == ["turn:joy:1"] * 3 + ["press:joy_press", "turn:joy:1"]
    assert s.count("press:joy_press") == 3


def test_meter_new_screens(look):
    """The bar's empty track (82) isn't a lit bar; the fill (198) is; without the word DSP there is no meter."""
    a = np.zeros((480, 800, 3), np.uint8)
    assert not uc.meter_shown(a)
    a[24:36, 656:682] = (247, 206, 74)
    a[14:23, 718:754] = a[39:48, 718:754] = 82
    assert uc.meter_shown(a) and (uc.meter_px(a, 1), uc.meter_px(a, 2)) == (0, 0)
    a[14:23, 718:730, 1] = 198
    assert uc.meter_px(a, 1) == 11 and uc.meter_px(a, 2) == 0
