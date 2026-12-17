"""floor_input.py v2 (control emulation, CONTROL_EMU_PLAN.md): event encoding, the hardware's press / hold / touch
sequences, pedal (CE1), guards, keep-alive and the script format. Offline: a fake editor channel, never USB."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import floor_input as fi  # noqa: E402


class Ed:
    def __init__(self):
        self.seq, self.sent = 0x1234, []

    def request(self, cmd, timeout=None):
        assert cmd == 0x51
        self.sent.append((self.seq + 1) & 0xFFFF)          # the channel sends seq + 1
        return 0


class Ctl:
    def __init__(self):
        self.ed, self.closed = Ed(), False

    def close(self):
        self.closed = True


class Clock:
    def __init__(self):
        self.t = 0.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s


def events(seqs):
    """seqs -> [(class, code, value)] for bit-15 seqs, 'ping' for the reply-only ones."""
    out = []
    for s in seqs:
        if not s & 0x8000:
            out.append("ping")
            continue
        cls, code, v = s >> 12 & 7, s >> 6 & 63, s & 63
        if cls == 6:
            out.append(("pedal", s >> 10 & 3, s & 0x7F))
        else:
            out.append((cls, code, v - 64 if v & 32 else v))
    return out


@pytest.fixture
def inp():
    i = fi.Input(ctl=Ctl(), clock=Clock())
    i.ctl.ed.sent.clear()
    return i


def test_connect_pings_and_keeps_mirror_seq():
    i = fi.Input(ctl=Ctl(), clock=Clock())
    assert events(i.ctl.ed.sent) == ["ping"] and i.ctl.ed.seq == 0x1234


def test_footswitch_press_is_the_hardware_sequence(inp):
    inp.press_name("fs1")
    assert events(inp.ctl.ed.sent) == [(1, 0x20, 1), (1, 0x20, 2), (1, 0x20, 3)]
    assert inp.ctl.ed.seq == 0x1234


def test_names_map(inp):
    assert fi.KEYS["fs7"] == 0x26 and fi.KEYS["fs12"] == 0x2b == fi.KEYS["tap"] and fi.KEYS["toe"] == 0x2c
    assert fi.TOUCH["fs1"] == 20 and fi.TOUCH["fs12"] == 31 and fi.KEYS["knob6"] == 17
    assert fi.ENCODERS["knob1"] == 0 and fi.ENCODERS["preset"] == 6 and fi.ENCODERS["joy"] == 7


def test_touch_short_and_long(inp):
    inp.touch("fs2")
    inp.touch("FS3", long=True)
    assert events(inp.ctl.ed.sent) == [(1, 21, 1), (1, 21, 2), (1, 21, 3), (1, 22, 1), (1, 22, 5), (1, 22, 2)]
    with pytest.raises(ValueError):
        inp.touch("knob1")


def test_hold_keeps_the_session_alive(inp):
    inp.hold_name("fs1", 5.0)
    ev = events(inp.ctl.ed.sent)
    assert ev[0] == (1, 0x20, 1) and ev[-2:] == [(1, 0x20, 5), (1, 0x20, 2)] and ev.count("ping") == 2


def test_turns_split_and_keys_above_63(inp):
    inp.turn_name("knob2", 40)
    inp.turn_name("joy", -4)
    inp.event(1, 130, 1)
    assert events(inp.ctl.ed.sent) == [(2, 1, 31), (2, 1, 9), (2, 7, -4), (3, 2, 1)]


def test_pedal_encoding(inp):
    inp.exp("exp1", 0)
    inp.exp("exp2", 127)
    inp.exp("exp3", 64)
    assert inp.ctl.ed.sent == [0xE000, 0xE400 | 127, 0xE800 | 64]
    assert events(inp.ctl.ed.sent) == [("pedal", 0, 0), ("pedal", 1, 127), ("pedal", 2, 64)]
    with pytest.raises(AssertionError):
        inp.exp("exp1", 128)
    with pytest.raises(ValueError):
        inp.exp("exp4", 1)
    with pytest.raises(AssertionError):
        fi.seq_of(6, 0, 1)                                  # class 6 only through pedal_seq


def test_sweep_ends_on_target(inp):
    inp.sweep("exp1", 0, 20, 8)
    assert [e[2] for e in events(inp.ctl.ed.sent)] == [0, 8, 16, 20]
    inp.ctl.ed.sent.clear()
    inp.sweep("exp1", 20, 0, 8)
    assert [e[2] for e in events(inp.ctl.ed.sent)] == [20, 12, 4, 0]


@pytest.mark.parametrize("call", [lambda i: i.turn_name("preset", 1), lambda i: i.press_name("mode"),
                                  lambda i: i.press_name("fs6"), lambda i: i.press_name("save"),
                                  lambda i: i.tap(0), lambda i: fi.run_steps(i, [("raw", ["1", "0", "1"])]),
                                  lambda i: fi.run_steps(i, [("raw", ["2", "6", "1"])])])
def test_dangerous_controls_need_force(inp, call):
    with pytest.raises(fi.Refused):
        call(inp)
    assert inp.ctl.ed.sent == []
    inp.force = True
    call(inp)
    assert inp.ctl.ed.sent


def test_script_and_do_forms(inp):
    steps = fi.parse_steps(["# warm-up", "press fs1 fs2", "touch fs7 long  # assign", "turn knob2 +4", "turn 3 -4",
                            "exp exp1 64", "wait 3", "", "raw 1 2 1"])
    assert steps[0] == ("press", ["fs1", "fs2"]) and steps[1] == ("touch", ["fs7", "long"])
    assert fi.colon_steps(["press:fs1", "turn:knob2:+4", "wait:0.5"]) == [("press", ["fs1"]), ("turn", ["knob2", "+4"]),
                                                                          ("wait", ["0.5"])]
    fi.run_steps(inp, steps)
    ev = events(inp.ctl.ed.sent)
    assert ev[:6] == [(1, 0x20, 1), (1, 0x20, 2), (1, 0x20, 3), (1, 0x21, 1), (1, 0x21, 2), (1, 0x21, 3)]
    assert (2, 1, 4) in ev and (2, 3, -4) in ev and ("pedal", 0, 64) in ev and ev[-1] == (1, 2, 1) and "ping" in ev
    with pytest.raises(ValueError):
        fi.run_steps(inp, [("fly", [])])
    with pytest.raises(ValueError):
        fi.run_steps(inp, [("shot", ["x.png"])])


def test_scan_needs_force():
    with pytest.raises(SystemExit):
        fi.main(["scan", "0", "3", "/nonexistent"])


def test_names_lists_everything():
    text = fi.names()
    assert "fs12" in text and "exp1" in text and "joy" in text and "unsaved edits" in text


def test_bypass_page_left_amp_are_plain_keys(inp):
    inp.press_name("bypass")
    inp.press_name("page_left")
    inp.press_name("amp")
    assert events(inp.ctl.ed.sent) == [(1, 4, 1), (1, 4, 2), (1, 4, 3), (1, 6, 1), (1, 6, 2), (1, 6, 3),
                                       (1, 3, 1), (1, 3, 2), (1, 3, 3)]
