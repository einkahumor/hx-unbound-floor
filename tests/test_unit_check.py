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
    assert rc == 1 and r["tag"]["status"] == "FAIL" and u.peeked == list(uc.TAG_WINDOWS)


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


class SimE(FakeUnit):
    """Edit buffer + the few UI behaviours suite E relies on (as seen on CE1 2026-12-18). `broken` turns one off."""

    def __init__(self, broken=None, modified=False):
        super().__init__()
        self.blob, self.broken, self.modified = open(EMPTY, "rb").read(), broken, modified
        self.cur = (0, 0)
        self.view, self.page, self.sel, self.dsp, self.listen, self.msg = "home", 1, 0, 0, {}, False
        self.row, self.col, self.stomp, self.fs6, self.key_counts = 0, 1, False, 0, 0

    def current(self):
        return {"setlist": self.cur[0], "preset": self.cur[1], "name": "New Preset", "raw": {"117": self.modified}}

    def select(self, setlist, preset):
        self.cur, self.blob = (setlist, preset), open(EMPTY, "rb").read()
        self.modified, self.listen, self.sel, self.dsp = False, {}, 0, 0

    def get_blob(self):
        return self.blob

    def settle(self, seconds):
        pass

    def set_blob(self, blob):
        self.blob, self.listen, self.sel, self.page = blob, {}, 0, 1      # the path selection stays (CE1, re5)
        if getattr(self, "force_dsp", None) is not None:
            self.dsp = self.force_dsp

    def _block(self, slot, dsp=0):
        import hx_ctl
        _, sec = hx_ctl.decode_preset(self.blob)
        return sec, sec[dsp][22][uc.PATH_A[slot]].get(20)

    def add_block(self, slot, model):
        import hx_ctl
        if self.broken == "add" or (self.broken == "path2" and slot > 20):
            return None
        magic, sec = hx_ctl.decode_preset(self.blob)
        sec[slot // 20][22][slot % 20] = {19: 6, 20: {24: {23: False, 25: model, 26: -1}, 9: 1, 10: True,
                                                      11: {2: 9, 3: 9, 4: list(uc.HGK_PARAMS)}, 12: {2: 0, 3: 0, 4: []}}}
        self.blob = hx_ctl.encode_preset(magic, sec)
        return {}

    def _put(self, sec):
        import hx_ctl
        magic, _ = hx_ctl.decode_preset(self.blob)
        self.blob = hx_ctl.encode_preset(magic, sec)

    def touch_held(self, fs, seconds=1.2):
        self.events([f"touch:{fs}:long"])
        held = self.frame()
        if self.broken == "touch_short":                 # the dialog is gone by the release
            self.view = "home"
        return held, self.frame()

    def events(self, steps, force=False):
        for st in steps:
            w = st.split(":")
            k = w[1] if len(w) > 1 else None
            if w[0] == "press" and k == "home":
                self.view = "home"
            elif w[0] == "press" and k == "joy_press" and self.view == "home":
                self.view, self.row, self.col = "picker", 0, 1
            elif w[0] == "turn" and k == "joy" and self.view == "picker":
                self.row = max(0, self.row + int(w[2])) if self.col == 1 else self.row
            elif w[0] == "press" and k == "joy_right" and self.view == "picker":
                self.col += 1
            elif w[0] == "press" and k == "joy_press" and self.view == "picker":
                model = {3: uc.HGK, 10: uc.WAH}.get(self.row)
                if model and self.broken != "picker":
                    self.add_block(uc.wire_slot(self.dsp, self.sel), model)
                    if model == uc.WAH:
                        sec, b = self._block(self.sel, self.dsp)
                        b[11] = {2: 3, 3: 3, 4: [0.0, 1.0, 4.0]}
                        self._put(sec)
                self.view = "home"
            elif w[0] == "press" and k in ("joy_right", "joy_left") and self.view == "home":
                self.sel = max(0, self.sel + (1 if k == "joy_right" else -1))
                self.page = 1
            elif w[0] == "press" and k in ("joy_up", "joy_down") and self.view == "home" and \
                    not (self.broken == "stuck_p2" and k == "joy_up"):
                self.dsp, self.page = (1 if k == "joy_down" else 0), 1
            elif w[0] == "press" and k == "bypass" and self.broken != "bypass":
                sec, b = self._block(self.sel, self.dsp)
                if b:
                    b[10] = not b[10]
                    self._put(sec)
            elif w[0] == "press" and k == "amp" and self.view == "home":
                amps = [sl for sl in range(8) if (self._block(sl)[1] or {}).get(24, {}).get(25) in uc.AMPS]
                if amps and self.broken != "amp":
                    self.sel = amps[(amps.index(self.sel) + 1) % len(amps)] if self.sel in amps else amps[0]
                    self.dsp = 0
            elif w[0] == "turn" and k == "knob6" and self.page == 1:
                sec, b = self._block(self.sel, self.dsp)
                if b and b[24][25] == uc.HGK:
                    self.key_counts = max(0, min(19 * 4, b[11][4][5] * 4 + int(w[2])))
                    b[11][4][5] = self.key_counts // 4 if self.broken != "key" else 0
                    self._put(sec)
            elif w[0] == "turn" and k == "knob1" and self.broken != "knob":
                sec, b = self._block(self.sel)
                b[11][4][0] += float(w[2])
                self._put(sec)
            elif w[0] == "press" and k == "page_right" and self.view == "home":
                self.page = 2
            elif w[0] == "press" and k == "page_right" and self.view == "action":
                pass
            elif w[0] == "turn" and k == "knob3" and self.page == 2 and self.view == "home" and \
                    self.broken == "lose_turn" and not getattr(self, "lost", False):
                self.lost = True                              # the encoder's part-step: this turn does nothing
            elif w[0] == "turn" and k == "knob3" and self.page == 2 and self.view == "home":
                if self.broken != "exclusive" and not (self.broken == "excl_dsp" and self.dsp == 0):
                    self.listen = {}
                self.listen[(self.dsp, self.sel)] = True
            elif w[0] == "press" and k == "action":
                self.view = "action"
            elif w[0] == "press" and k == "knob3" and self.view == "action" and self.broken != "clear":
                self.listen, self.msg, self.view = {}, True, "home"
            elif w[0] == "press" and k == "toe":
                for dsp in (0, 1):
                    for sl in range(8):
                        sec, b = self._block(sl, dsp)
                        if b and b[24][25] == uc.WAH and self.broken != "toe" and \
                                not (self.broken == "toe_once" and getattr(self, "toes", 0) >= 1):
                            b[10] = not b[10]
                            self._put(sec)
                self.toes = getattr(self, "toes", 0) + 1
            elif w[0] == "exp" and self.broken != "pedal":
                for dsp in (0, 1):
                    sec, b = self._block(0, dsp)
                    if b and b[24][25] == uc.WAH:
                        b[11][4][0] = int(w[2]) / 127
                        self._put(sec)
            elif w[0] == "press" and k == "fs6":
                assert force, "FS6 without force"
                self.fs6 += 1
                if self.broken != "fs6":
                    self.stomp = not self.stomp
                if self.broken == "fs6_once" and self.fs6 == 2:
                    self.stomp = True
                if self.broken == "crash_after_fs6" and self.fs6 == 1:
                    raise RuntimeError("usb gone")
            elif w[0] == "touch" and k == "fs2" and self.broken != "touch" and self.stomp:
                self.view = "assign"

    def frame(self):
        a = np.zeros((480, 800, 3), np.uint8)
        a[::7, ::5] = 200                                           # not blank
        y0, y1 = uc.METER_Y
        for x0, x1 in uc.METER_X.values():
            a[y0:y1, x0:x1] = 0                                     # the meters' insides: dark unless lit
        if self.view in ("picker", "assign", "action"):
            a[0:350, :, 1] = {"picker": 90, "assign": 140, "action": 30}[self.view]
        x0, y0, x1, y1 = uc.KNOB3
        _, b = self._block(self.sel, self.dsp)
        if self.page == 1 and b and b[24][25] == uc.HGK:
            x0, y0, x1, y1 = uc.KNOB6
            a[y0:y1, x0:x1, 1] = 10 * b[11][4][5] + (80 if self.broken == "label" and b[11][4][5] == 8 else 0)
        for dsp, (x0, x1) in uc.METER_X.items():                  # the DSP meter: 16 px an amp, 1 px a gate
            cost = 0
            for sl in range(8):
                blk = self._block(sl, dsp - 1)[1]
                if blk:
                    cost += 16 if blk[24][25] in uc.AMPS else 1
            if self.broken == "meter" and dsp == 2:
                cost = 0
            y0, y1 = uc.METER_Y
            a[y0:y1, x0:x0 + min(cost, x1 - x0), 1] = 200
        if self.page == 2 and self.listen.get((self.dsp, self.sel)):
            x0, y0, x1, y1 = uc.KNOB3
            a[y0:y1, x0:x1, 0] = 255
        if self.msg:
            x0, y0, x1, y1 = uc.MSG
            a[y0:y1, x0:x1, 2] = 255
            self.msg = False                                        # the message shows for a moment
        return a


E_NAMES = ["scratch", "picker", "load", "bypass", "knob", "listen_clear", "exclusive", "path2", "amp", "key_labels",
           "dsp_meter", "pedal", "toe", "touch_assign", "restore"]


def run_e(tmp_path, unit, *args):
    out = tmp_path / "out"
    rc = uc.main(["run", "--suite", "E", "--out", str(out), *args], unit=unit,
                 services_run=lambda *a, **k: subprocess.CompletedProcess(a, 3))
    data = json.loads((out / "results.json").read_text())
    return rc, {r["name"]: r for r in data["results"]}


def test_suite_e_passes_and_restores(tmp_path):
    u = SimE()
    u.cur = (0, 2)
    rc, r = run_e(tmp_path, u)
    assert [k for k in r] == E_NAMES
    assert {k: v["status"] for k, v in r.items()} == {k: "PASS" for k in E_NAMES}, r
    assert u.cur == (0, 2) and "01C" in r["restore"]["detail"]


@pytest.mark.parametrize("broken,check", [("picker", "picker"), ("bypass", "bypass"), ("clear", "listen_clear"),
                                          ("knob", "knob"), ("exclusive", "exclusive"), ("pedal", "pedal"),
                                          ("add", "load"), ("path2", "path2"), ("excl_dsp", "path2"),
                                          ("amp", "amp"), ("key", "key_labels"),
                                          ("meter", "dsp_meter"), ("toe", "toe"), ("toe_once", "toe")])
def test_suite_e_catches(tmp_path, broken, check):
    u = SimE(broken=broken)
    rc, r = run_e(tmp_path, u)
    assert rc == 1 and r[check]["status"] == "FAIL", r[check]
    assert r["restore"]["status"] == "PASS"


def test_suite_e_knob_needs_bypass(tmp_path):
    rc, r = run_e(tmp_path, SimE(broken="bypass"))
    assert r["knob"]["status"] == "SKIP" and r["listen_clear"]["status"] == "SKIP"


def test_suite_e_refuses_unsaved_edits(tmp_path):
    u = SimE(modified=True)
    rc, r = run_e(tmp_path, u)
    assert r["scratch"]["status"] == "FAIL" and "unsaved" in r["scratch"]["detail"]
    assert u.cur == (0, 0) and r["load"]["status"] == "SKIP" and r["restore"]["status"] == "SKIP"
    rc, r = run_e(tmp_path, SimE(modified=True), "--force")
    assert r["scratch"]["status"] == "PASS"


def test_test_blob_round_trip():
    import hx_ctl
    blob = uc.test_blob(open(EMPTY, "rb").read(), [uc.HGK, uc.HGKS])
    got = uc.path_a(blob)
    assert {s: m[0] for s, m in got.items()} == {0: 382, 1: 383}
    assert got[0][2][5] == 0 and isinstance(got[0][2][5], int) and isinstance(got[0][2][0], float)
    assert hx_ctl.decode_preset(blob)[0].startswith("l6-helix")


def test_touch_switches_mode_and_back(tmp_path):
    u = SimE()
    rc, r = run_e(tmp_path, u)
    assert r["touch_assign"]["status"] == "PASS" and "FS6" in r["touch_assign"]["detail"]
    assert u.fs6 == 2 and not u.stomp


def test_touch_already_stomp_mode_no_fs6(tmp_path):
    u = SimE()
    u.stomp = True
    rc, r = run_e(tmp_path, u)
    assert r["touch_assign"]["status"] == "PASS" and "already" in r["touch_assign"]["detail"] and u.fs6 == 0


@pytest.mark.parametrize("broken,word", [("touch", "either"), ("fs6", "either"), ("fs6_once", "didn't go back")])
def test_touch_failures(tmp_path, broken, word):
    rc, r = run_e(tmp_path, SimE(broken=broken))
    assert r["touch_assign"]["status"] == "FAIL" and word in r["touch_assign"]["detail"]


def test_restore_puts_mode_back_after_a_crash(tmp_path):
    u = SimE(broken="crash_after_fs6")
    rc, r = run_e(tmp_path, u)
    assert r["touch_assign"]["status"] == "ERROR" and r["restore"]["status"] == "PASS"
    assert u.fs6 == 2 and u.stomp is False


def test_restore_leaves_mode_when_fs6_never_arrived(tmp_path):
    u = SimE(broken="crash_after_fs6")
    real = u.events

    def lost(steps, force=False):                    # the FS6 press is lost before it reaches the unit
        if steps == ["press:fs6"] and u.fs6 == 0:
            u.fs6 = -1
            raise RuntimeError("usb gone")
        return real(steps, force)
    u.events = lost
    rc, r = run_e(tmp_path, u)
    assert r["restore"]["status"] == "PASS" and u.stomp is False and u.fs6 == -1


def test_touch_caught_while_held(tmp_path):
    rc, r = run_e(tmp_path, SimE(broken="touch_short"))
    assert r["touch_assign"]["status"] == "PASS", r["touch_assign"]


def test_pedal_finds_the_wah_on_path_2(tmp_path):
    u = SimE(broken="stuck_p2")
    u.force_dsp = 1                                   # path 2 still selected when the pedal check empties the preset
    rc, r = run_e(tmp_path, u, "--only", "scratch", "pedal")
    assert r["pedal"]["status"] == "PASS" and "path 2A" in r["pedal"]["detail"]


def test_key_labels_reference(tmp_path):
    rc, r = run_e(tmp_path, SimE())
    assert r["key_labels"]["status"] == "PASS" and "20 Key entries (0..19)" in r["key_labels"]["detail"]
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
