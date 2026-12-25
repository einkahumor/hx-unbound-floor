"""floor/auto/key_block_check.py and block_sound_check.py: their verdicts, on made-up levels and sound (no hardware)."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "helix-floor" / "floor" / "auto"))
import block_sound_check as bs  # noqa: E402
import key_block_check as kb  # noqa: E402

OPEN, SHUT = [-50.0] * 4 + [-44.0], [-110.0] * 4 + [-104.0]


def both(x, y=None):
    return {"XLR L": x, "XLR R": x if y is None else y}


def test_gate():
    assert not kb.judge_gate(both(OPEN), both(SHUT))
    assert kb.judge_gate(both(SHUT), both(SHUT)) and kb.judge_gate(both(OPEN), both(OPEN))
    assert not kb.judge_gate(both(OPEN, SHUT), both(SHUT), kb.XLR[:1])              # one side's own detector
    assert kb.judge_gate(both(OPEN), both(SHUT), kb.XLR[:1])                        # the other side opened too


def test_filter():
    up = [-50.0, -40.0, -60.0, -70.0, -39.0]
    assert not kb.judge_filter(both(up), both(OPEN), both(OPEN))
    assert "moves nothing" in kb.judge_filter(both(OPEN), both(OPEN), both(OPEN))[0]
    assert "other sources" in kb.judge_filter(both(up), both(OPEN), both([-55.0] * 5))[0]


def test_echo():
    r = np.random.default_rng(1)
    x, d = r.standard_normal(4 * bs.ac.RATE), int(0.375 * bs.ac.RATE)
    dry, wet = bs.echo(x[d:]), bs.echo(x[d:] + 0.4 * x[:-d])
    assert dry[1] < 8 < wet[1] and abs(wet[0] - 375) < 0.1
    on, off = {o: wet for o in ("XLR L", "Phones L")}, {"XLR L": dry}
    assert not bs.judge_echo(off, on, [375.0]) and bs.judge_echo(off, on, [500.0])


def test_comp():
    down = [v - 6 for v in OPEN]
    assert not kb.judge_comp(both(down), both(OPEN), both(OPEN))
    assert "expected -2" in kb.judge_comp(both(OPEN), both(OPEN), both(OPEN))[0]
    assert "other sources" in kb.judge_comp(both(down), both([v - 3 for v in OPEN]), both(OPEN))[0]


def test_flanger_delay_and_rate():
    r, rate = np.random.default_rng(1), kb.ac.RATE

    def flanged(ms, n):
        s = np.fft.rfft(r.standard_normal(n))
        s[1:] /= np.sqrt(np.fft.rfftfreq(n, 1 / rate)[1:])                          # pink, as the noise on Aux
        x, t = np.fft.irfft(s, n), np.arange(n)
        return x - np.interp(t - np.broadcast_to(ms, n) * rate / 1000, t, x)
    for ms in (0.25, 1.0, 5.0, 9.0):
        at, far = kb.comb(flanged(ms, rate))
        assert abs(at - ms) < 0.05 and far > 30
    assert kb.comb(flanged(0.0, rate) + r.standard_normal(rate))[1] < 15             # no flanger: nothing stands out
    n = 8 * rate
    for hz in (0.67, 1.0, 1.5):
        got, clear = kb.rate(flanged(2.1 + 1.7 * np.sin(2 * np.pi * hz * np.arange(n) / rate), n))
        assert abs(got - hz) < 0.03 * hz and clear > 2 * kb.CLEAR
    assert kb.rate(flanged(3.0, n))[1] < kb.CLEAR                                    # no sweep: nothing repeats
