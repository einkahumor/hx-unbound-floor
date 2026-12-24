"""usb_hunt.py finds a playback slip in the recorded tones and names whose samples are there (no hardware)."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "helix-floor", "floor", "auto"))
import usb_hunt as uh  # noqa: E402


def second(place=12345, slip_at=None, n=2, lose=0):
    ref = uh.steady()
    sent = np.roll(ref, -place, axis=0)
    if slip_at is not None:
        k = slice(slip_at, slip_at + n)
        sent[k, 1:] = sent[k, :-1].copy()                 # every channel holds its left neighbour's sample
    if lose:
        sent = np.concatenate([sent[:lose], sent[lose + 1:], sent[:1]])
    x = np.zeros_like(sent)
    for o, i in uh.ROUTES.items():
        x[:, o] = sent[:, i]
    return ref, x


def test_clean_second():
    ref, x = second()
    assert len(uh.wrong(None, x)) == 0 and len(uh.wrong(x[-2:], x)) == 0        # (it repeats without a seam)
    at, err = uh.place(x)
    assert at == 12345 and err < 1e-6


def test_slip_is_found_and_named():
    ref, x = second(slip_at=40000)
    bad = uh.wrong(x[-2:], x)
    assert bad[0] == 40000 and bad[-1] == 40003                                 # two samples, seen for two more
    text = uh.explain(ref, 12345, x, int(bad[0]))
    assert len(text) == 2 and "sample 40000" in text[0] and "sample 40001" in text[1]
    assert "(USB 5 is" in text[0] and "= USB 4;" in text[0] and "= USB 3;" in text[0]


def test_slip_at_the_seam():
    ref, x = second(slip_at=0)
    assert uh.wrong(second()[1][-2:], x)[0] == 0


def test_lost_sample_moves_the_place():
    ref, x = second(lose=100)
    assert uh.wrong(None, x)[0] == 100
    assert uh.place(second(place=12346)[1])[0] == 12346


def test_sine_out():
    n = np.arange(uh.RATE * 2)
    x = .1 * np.sin(2 * np.pi * 2083.01 * n / uh.RATE + 1) + 1e-5 * np.sin(2 * np.pi * 500 * n / uh.RATE)
    f, level, rms, _ = uh.sine_out(x, 2083)
    assert abs(f - 2083.01) < 1e-3 and abs(level + 20) < .01 and abs(rms + 103) < .1


def test_late():
    ref = uh.steady()
    x = np.zeros((uh.RATE, 8))
    for o, i in uh.ROUTES.items():
        x[:, o] = np.roll(ref[:, i], -100 + (o == 3))     # the last one a frame late
    assert uh.late(x, 100) == [0, 0, 0, 1]
