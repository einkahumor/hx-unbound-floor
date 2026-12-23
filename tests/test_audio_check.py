"""audio_check.py's signal side, offline: tones in, levels out, judged; the cases are well formed. No sound cards."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import audio_cases  # noqa: E402
import audio_check as ac  # noqa: E402


def outputs(routing, gain_db=-6.0, pink_db=-40.0, seed=0):
    """A fake Floor: {output: [sources]} -> recorded samples; Aux is pink-ish noise, everything else a faint hiss."""
    rnd = np.random.default_rng(seed)
    t = tones = ac.tones(list(ac.SOURCES), seconds=1.0)
    n = t["WING"].shape[0]
    white = rnd.normal(0, 1, n)
    sp = np.fft.rfft(white) / np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / ac.RATE), 1.0))
    pink = np.fft.irfft(sp, n)
    pink *= 10 ** (pink_db / 20) / np.sqrt(np.mean(pink ** 2))
    rec = {}
    for o in ac.OUTS:
        x = rnd.normal(0, 1e-5, n)
        for s in routing.get(o, []):
            if s == ac.AUX:
                x = x + pink
            else:
                c, i, _ = ac.SOURCES[s]
                x = x + tones[c][:, i] * 10 ** (gain_db / 20)
        rec[o] = x
    return rec


def test_bytes_round_trip():
    a = ac.tones(["Guitar", "USB 3"], seconds=0.1)
    for card, (ch, _, nb) in ac.CARDS.items():
        back = ac.from_bytes(ac.to_bytes(a[card], nb), ch, nb)
        assert np.max(np.abs(back - a[card])) < 1e-6


def test_levels_find_each_tone_and_the_pink_noise():
    lv = ac.levels(outputs({"XLR L": ["Guitar", "USB 4"], "Phones R": ["Aux"]}))
    assert abs(lv["XLR L"]["Guitar"] - (-26.0)) < 0.5 and abs(lv["XLR L"]["USB 4"] - (-26.0)) < 0.5
    assert lv["XLR L"]["Mic"] < ac.ABSENT and lv["XLR L"][ac.AUX] < ac.AUX_ABSENT
    assert lv["Phones R"][ac.AUX] > ac.AUX_PRESENT
    assert ac.judge(lv, {"XLR L": ["Guitar", "USB 4"], "Phones R": ["Aux"]}) == []   # the noise is no Guitar tone


def test_a_tone_in_pink_noise_is_found():
    lv = ac.levels(outputs({"XLR L": ["Aux", "Guitar", "Return 1"]}))
    assert ac.judge(lv, {"XLR L": ["Aux", "Guitar", "Return 1"]}) == []


def test_judge_passes_the_right_routing_and_names_wrong_ones():
    want = {"XLR L": ["Guitar"], "XLR R": ["Guitar"]}
    assert ac.judge(ac.levels(outputs(want)), want) == []
    wrong = ac.judge(ac.levels(outputs({"XLR L": ["Guitar"], "XLR R": ["Mic"], "Send 1": ["Aux"]})), want)
    assert any("XLR R: Guitar missing" in w for w in wrong)
    assert any("XLR R: Mic there" in w for w in wrong) and any("Send 1: Aux there" in w for w in wrong)


def test_cases_are_well_formed():
    names = [c["name"] for c in audio_cases.CASES]
    assert len(names) == len(set(names))
    for c in audio_cases.CASES:
        for p in ("path1", "path2"):
            if p in c:
                assert c[p][0] in ac.INPUTS and c[p][1] in ac.OUTPUTS, (c["name"], c[p])
        for ph in c.get("phases", [{"expect": c.get("expect", {})}]):
            for o, srcs in ph["expect"].items():
                assert o in ac.OUTS, (c["name"], o)
                assert all(s in ac.SOURCES or s == ac.AUX for s in srcs), (c["name"], srcs)
            assert all(s in ac.SOURCES for s in ph.get("play", c.get("play", ac.DEFAULT_PLAY)))
        if "gate" in c:
            assert c["gate"][1] in ac.KEYS


def test_select_by_name_and_group():
    cs = audio_cases.CASES
    assert {c["name"] for c in ac.select(cs, ["digital"])} >= {"digital-mono", "digital-lr", "phones-digital-11"}
    assert [c["name"] for c in ac.select(cs, ["gate-usb3"])] == ["gate-usb3"]
    assert len(ac.select(cs, ["all"])) == len(cs)


def test_finish_waits_through_the_callers_wait():
    """While aplay / arecord run, the wait goes through the caller (the unit's heartbeat), never a plain sleep."""
    class P:
        args, returncode, n = ["aplay"], None, 0

        def poll(self):
            self.n += 1
            if self.n >= 4:
                self.returncode = 0
            return self.returncode
    waits = []
    assert ac.finish(P(), waits.append) == 0
    assert waits == [0.2, 0.2, 0.2]

    class Stuck(P):
        def poll(self):
            return None
    try:
        ac.finish(Stuck(), lambda s: None, limit=0.0)
    except RuntimeError as e:
        assert "still running" in str(e)
    else:
        raise AssertionError("no timeout")


def test_every_case_has_its_expectations():
    """A case has `expect`, or phases that each have one (volume-knob and the gate cases have phases only)."""
    for c in audio_cases.CASES:
        assert ("expect" in c) != ("phases" in c), c["name"]
        assert all("expect" in ph for ph in c.get("phases", [])), c["name"]


def test_a_dropped_session_is_reopened_and_the_case_run_again(monkeypatch):
    class ProtocolError(Exception):
        pass

    calls, log = [], []

    def fake_case(fl, case, cards=None):
        calls.append(case["name"])
        if len(calls) == 1:
            raise ProtocolError("timed out after 5.0 s waiting for message header")
        return "PASS", ["    fine"]

    class U:
        def close(self):
            log.append("close")
            raise ProtocolError("dead")              # closing a dead session may fail

        def open(self):
            log.append("open")

    class Fl:
        def put_back(self):
            log.append("put_back")

    monkeypatch.setattr(ac, "run_case", fake_case)
    assert ac.run_one(Fl(), U(), {"name": "in-guitar"}, wait=lambda s: None) == ("PASS", ["    fine"], 2)
    assert log == ["close", "open", "put_back"]

    calls.clear()
    monkeypatch.setattr(ac, "run_case", lambda fl, case: (_ for _ in ()).throw(KeyError("expect")))
    r, lines, tries = ac.run_one(Fl(), U(), {"name": "x"}, wait=lambda s: None)
    assert (r, tries) == ("ERROR", 1)                    # anything else is not retried


def test_one_card_groups():
    cs = audio_cases.CASES
    loop = ac.select(cs, ["usb-loop"])
    for c in loop:                                   # HELIX alone: only USB sources (or Aux) and USB outputs
        assert all(o.startswith("USB out") for o in c["expect"]), c["name"]
        assert all(s.startswith("USB") or s == ac.AUX for v in c["expect"].values() for s in v), c["name"]
    pairs = {(c[p][0], c[p][1]) for c in loop for p in ("path1", "path2") if p in c and c[p][0].startswith("USB")
             and c[p][1].startswith("USB")}
    assert pairs == {(i, o) for i in ("USB 3/4", "USB 5/6", "USB 7/8") for o in ("USB 1/2", "USB 3/4", "USB 5/6")}
    analog = {c["name"] for c in ac.select(cs, ["analog"])}
    assert {"in-guitar", "in-aux", "out-multi", "digital-mono", "volume-knob", "phones-3"} <= analog
    assert not analog & {"in-usb34", "out-usb12", "usb12-direct", "digital-lr", "phones-4", "phones-digital-8"}
    stock = {c["name"] for c in ac.select(cs, ["stock"])}
    assert len(stock) == 36 and not any(n.startswith("gate-") for n in stock) and "phones-7" not in stock


def test_one_card_plays_and_judges_only_its_own(monkeypatch):
    """--only HELIX: only USB sources play, only USB outputs are judged; the WING's are never recorded."""
    case = next(c for c in audio_cases.CASES if c["name"] == "loop-a")
    seen = []

    def fake(play, wait, cards, note):
        seen.append((list(play), cards))
        rec = outputs(case["expect"])
        return {o: x for o, x in rec.items() if ac.OUTS[o][0] in cards}

    class Fl:
        notes, always = [], False

        def paths(self, *a):
            pass

        def keep(self, s):
            pass

        def put_back(self):
            pass

    monkeypatch.setattr(ac, "play_and_record", fake)
    r, lines = ac.run_case(Fl(), case, cards=("HELIX",))
    assert r == "PASS", lines
    assert seen[0][1] == ("HELIX",) and all(ac.SOURCES[s][0] == "HELIX" for s in seen[0][0])
    case2 = {**case, "expect": {"USB out 1": ["USB 5"], "USB out 2": ["USB 6"]}}
    r, lines = ac.run_case(Fl(), case2, cards=("HELIX",))
    assert r == "FAIL" and any("USB out 1: USB 3 there" in x for x in lines)
    vk = next(c for c in audio_cases.CASES if c["name"] == "volume-knob")   # compare on WING outputs only
    assert ac.on_cards(["XLR L", "USB out 1"], ("WING",), ac.OUTS) == ["XLR L"]
    assert vk["compare"][0][2] in ac.OUTS


def test_kernel_log_lines_are_picked_out():
    class P:
        def __init__(self, rc, out):
            self.returncode, self.stdout = rc, out

    calls = []

    def run(cmd, **kw):
        calls.append(cmd[0])
        if cmd[0] == "journalctl":
            return P(1, "")
        return P(0, "x usb 3-2: 3:1: cannot get freq (v2/v3): err -110\nx something else\n")

    assert ac.kernel_since(0, run=run) == ["x usb 3-2: 3:1: cannot get freq (v2/v3): err -110"]
    assert calls == ["journalctl", "sudo"]
    assert ac.kernel_since(0, run=lambda *a, **k: P(1, "")) is None


def test_look_finds_a_click_and_a_foreign_tone():
    x = outputs({"USB out 1": ["USB 3"]})["USB out 1"]
    assert ac.look(x, ["USB 3"]) == []                       # the wanted tone alone: nothing to say
    y = np.concatenate([x[:20000], x[20037:], x[:37]])        # 37 samples lost at 416 ms: the tone jumps
    got = ac.look(y, ["USB 3"])
    assert len(got) == 1 and got[0].startswith("click at 41"), got
    assert any("Aux there" in b for b in ac.judge(ac.levels({"USB out 1": y}), {"USB out 1": ["USB 3"]}))
    n = np.arange(ac.RATE) / ac.RATE
    z = x + 10 ** (-50 / 20) * np.sin(2 * np.pi * 797 * n) + 10 ** (-60 / 20) * np.sin(2 * np.pi * 5000 * n)
    assert ac.look(z, ["USB 3"]) == ["tone 797 Hz, -50.0 dBFS (Return 2's)", "tone 5000 Hz, -60.0 dBFS"]


def test_xruns_are_picked_out():
    err = "underrun!!! (at least 1.250 ms long)\nsomething else\n"
    assert ac.xrun_lines("aplay HELIX", err) == ["aplay HELIX: underrun!!! (at least 1.250 ms long)"]


def fake_blob(path1=(14, 11), path2=(16, 12)):
    """An edit buffer as the Floor sends it (node layout from a CE1 preset, 2026-12-18), paths = (input, output)."""
    import hx_ctl
    sec = {7: 0}
    for dsp, (i, o) in enumerate((path1, path2)):
        bl = [{19: 8, 20: None} for _ in range(20)]
        bl[0] = {19: 0, 20: {5: i, 7: {2: 3, 3: 3, 4: [False, -48.0, 0.1]}}}
        bl[9] = {19: 1, 20: {6: o, 7: {2: 2, 3: 2, 4: [0.5, 0.0]}}}
        bl[10] = {19: 2, 20: {14: {5: 0, 7: {4: []}}, 15: {8: 257, 7: {4: [0.5, 0.5, False]}}, 18: False}}
        bl[19] = {19: 3, 20: {16: {6: 0, 7: {4: []}}, 17: {8: 151, 7: {4: [0.0, 0.5]}}, 18: False}}
        sec[dsp] = {22: bl}
    return hx_ctl.encode_preset("l6-helix", sec)


class FakeFloor:
    """The parts of Floor that run_case and read_floor use, with one lost-sample click in the recordings."""

    def __init__(self, blob):
        self.notes, self.recs, self.state, self.always, self.now = [], {}, {}, False, {6: 0, 158: 1}
        self.u = self.rig = self
        self.blob = blob

    def get_blob(self):
        return self.blob

    def setting(self, sid, value=None):
        if value is None:
            return self.now.get(sid, 0)
        self.now[sid] = value

    def paths(self, *a):
        pass

    def keep(self, s):
        pass

    def put_back(self):
        self.now[158] = 1


def test_a_failed_case_keeps_all_that_is_needed_to_run_it_again(monkeypatch, tmp_path):
    case = {**next(c for c in audio_cases.CASES if c["name"] == "loop-c"), "settings": {158: 3}}

    def fake(play, wait, cards, note):
        note.update({"sources": list(play), "xruns": [], "played": [{"at": "x", "command": "aplay"}]})
        rec = {o: x for o, x in outputs(case["expect"]).items() if ac.OUTS[o][0] in cards}
        return {o: np.concatenate([x[:20000], x[20037:], x[:37]]) for o, x in rec.items()}

    monkeypatch.setattr(ac, "play_and_record", fake)
    fl = FakeFloor(fake_blob((16, 11), (14, 12)))
    r, lines = ac.run_case(fl, case, cards=("HELIX",))
    assert r == "FAIL" and any("LOOK USB out 3: click at 41" in x for x in lines)
    paths = ac.save_case(str(tmp_path), "loop-c #6", case, fl, result=r, cards=["HELIX"])
    ac.add_to(paths[-1], firmware_tag="BT1")
    assert [os.path.basename(p) for p in paths] == ["loop-c-r6.npz", "loop-c-r6.preset", "loop-c-r6.json"]
    import json
    doc = json.load(open(paths[-1]))
    assert doc["signals"]["USB 7"] == {"card": "HELIX", "channel": 7, "hz": 3181, "dbfs": -20.0, "seconds": 5.0,
                                       "rate": 48000}
    assert set(doc["signals"]) == {f"USB {n}" for n in range(3, 9)}          # (1 / 2 don't play by default)
    assert doc["firmware_tag"] == "BT1"
    got = doc["floor"][""]
    assert (got["routing"]["path 1"]["input"], got["routing"]["path 1"]["output"]) == ("USB 7/8", "USB 3/4")
    assert (got["routing"]["path 2"]["input"], got["routing"]["path 2"]["output"]) == ("USB 3/4", "USB 5/6")
    assert got["settings"]["158"] == ["Headphones Monitor", 3]               # read before the case put it back
    assert np.load(paths[0])["USB out 3"].shape == (48000,)
    assert open(paths[1], "rb").read() == fl.blob

    again, cards, then, wing = ac.load_case(paths[-1])
    assert wing is None                                                      # (no WING in this one)
    assert cards == ("HELIX",) and again["settings"] == {158: 3} and again["expect"] == case["expect"]
    assert tuple(again["path1"]) == case["path1"]
    fl.always = True
    ac.run_case(fl, again, cards=cards)
    assert ac.differences(then, fl.state) == []
    fl.blob, fl.now[1] = fake_blob((16, 10), (14, 12)), 7
    ac.run_case(fl, again, cards=cards)
    assert ac.differences(then, fl.state) == ["path 1 output: USB 1/2, then USB 3/4", "setting 1 (XLR Outputs): 7, then 0"]


def test_a_floor_that_cannot_be_read_does_not_hide_the_failure():
    class Dead:
        def get_blob(self):
            raise TimeoutError("gone")

        def setting(self, sid):
            raise TimeoutError("gone")

    class Fl:
        u = rig = Dead()

    st = ac.read_floor(Fl())
    assert "preset: TimeoutError" in st["error"] and "settings: TimeoutError" in st["error"]


def test_open_streams_names_the_program(tmp_path):
    sub = tmp_path / "asound" / "card3" / "pcm0p" / "sub0"
    sub.mkdir(parents=True)
    (tmp_path / "asound" / "card3" / "id").write_text("HELIX\n")
    (tmp_path / "asound" / "card3" / "stream0").write_text("Playback:\n  Status: Running\n    Momentary freq = 48000 Hz\n")
    (sub / "status").write_text("state: RUNNING\nowner_pid   : 77\n")
    (sub / "hw_params").write_text("rate: 48000 (48000/1)\n")
    (tmp_path / "77").mkdir()
    (tmp_path / "77" / "cmdline").write_bytes(b"aplay\0-q\0x.raw\0")
    other = tmp_path / "asound" / "card3" / "pcm0c" / "sub0"
    other.mkdir(parents=True)
    (other / "status").write_text("closed\n")
    (s,) = ac.open_streams(str(tmp_path))
    assert (s["card"], s["pcm"], s["program"]) == ("HELIX", "pcm0p", "aplay -q x.raw")
    assert "Momentary freq = 48000 Hz" in s["usb"]


def test_xruns_reported_by_the_programs_reach_the_caller(monkeypatch):
    """aplay / arecord stand-ins that succeed but report an xrun: the recordings come back and so do the messages."""
    real = ac.subprocess.Popen

    def fake(cmd, stderr):
        n = ac.CARDS["HELIX"][0] * ac.CARDS["HELIX"][2] * ac.REC_N
        code = f"import sys; sys.stderr.write('{'overrun' if cmd[0] == 'arecord' else 'underrun'}!!! (at least 2 ms long)\\n')"
        if cmd[0] == "arecord":
            code += f"; open({cmd[-1]!r}, 'wb').write(bytes({n}))"
        return real([sys.executable, "-c", code], stderr=stderr)

    monkeypatch.setattr(ac.subprocess, "Popen", fake)
    note = {}
    rec = ac.play_and_record(["USB 3"], cards=("HELIX",), note=note)
    assert set(rec) == {f"USB out {n}" for n in range(1, 9)}
    assert note["sources"] == ["USB 3"] and "hw:CARD=HELIX" in note["played"][0]["command"]
    assert note["xruns"] == ["arecord HELIX: overrun!!! (at least 2 ms long)", "aplay HELIX: underrun!!! (at least 2 ms long)"]


class FakeWing:
    def __init__(self, *states):
        self.states = list(states)

    def read(self):
        return dict(self.states.pop(0))


def test_the_wing_is_kept_with_a_failure(tmp_path):
    a = {"/io/out/A/19/grp": "OSC", "/io/out/A/19/in": 1, "/io/in/OSC/1/mute": 0, "/ch/1/fdr": 0.0, "/io/out/A/20/grp": "OFF"}
    b = {**a, "/ch/1/fdr": -10.0}
    log = ac.WingLog(FakeWing(a, b))
    out = str(tmp_path)
    e = log.entry(out)
    assert e["changed_since_start"] == {"/ch/1/fdr": [0.0, -10.0]}
    assert e["routing"] == {"A.19": {"source": "OSC.1", "source_settings": {"mute": 0}}}
    assert ac.wing_then(os.path.join(out, "x.json"), {"wing": e}) == b

    class Gone:
        def read(self):
            raise OSError("no route")
    assert ac.WingLog(Gone()).entry(out) == {"error": "OSError: no route"}


def test_pink_noise_alone_is_never_taken_for_a_tone():
    """2026-12-23: single bins of the Aux noise failed about 4 % of the cases; a weak real tone in it is still found."""
    n = np.arange(ac.RATE) / ac.RATE
    for seed in range(150):
        x = outputs({"USB out 7": ["Aux"]}, pink_db=-24.0, seed=seed)["USB out 7"]
        assert ac.judge(ac.levels({"USB out 7": x}), {"USB out 7": ["Aux"]}) == [], seed
    y = x + 10 ** (-40 / 20) * np.sin(2 * np.pi * 1811 * n)
    assert any("USB 2 there" in b for b in ac.judge(ac.levels({"USB out 7": y}), {"USB out 7": ["Aux"]}))
