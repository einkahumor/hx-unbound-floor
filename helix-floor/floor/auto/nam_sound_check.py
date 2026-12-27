"""Do the NAM blocks sound like their captures? A plucked test signal goes over USB 3 through one NAM block on path 1 and back over USB 3/4
(no analog in between); the capture's own network, computed in numpy (floor/a2_ref.py), says what must come out.

  nam_sound_check.py record OUT.npz [MODEL[:NUMBER] ...]    on the Pi: each block on the empty scratch preset (NUMBER: its Model knob; without:
                                                            the one the IR/NAM filter picks). HX_WITH=listen,phones: Headphones Monitor on
                                                            Return 3/4 and SC Listen on meanwhile (the load on DSP 1)
  nam_sound_check.py judge OUT.npz NAME=FILE.nam:CHANNELS ...    on the Mac (FLOOR_SRC = helix-floor/floor): NAME = MODEL or MODEL:NUMBER as recorded

The error is what is left after the best delay, drive and a short filter (the block's neutral tone stack, USB's converters have none):
energy of the difference / energy of the recording, in percent.

  nam_sound_check.py selftest FILE.nam ...                  on the Mac: the calculation against a2_ref's, and what a wrong capture scores"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
RATE, SECONDS, REC = 48000, 9.0, 6.0


def signal():
    """Plucked strings (Karplus-Strong), chords and single notes, loud and soft; the same every time."""
    rnd, n = np.random.default_rng(7), int(SECONDS * RATE)
    x = np.zeros(n)
    notes = [(82.4, 123.5, 164.8), (110.0,), (146.8, 220.0), (196.0,), (82.4, 123.5, 164.8, 207.7), (329.6,), (98.0, 146.8), (440.0,)]
    for k in range(int(SECONDS / 0.45)):
        at, level = int(k * 0.45 * RATE), (1.0, 0.4, 0.7, 0.15)[k % 4]
        for hz in notes[k % len(notes)]:
            p = int(RATE / hz)
            line, out = rnd.uniform(-1, 1, p), np.zeros(int(0.44 * RATE))
            for i in range(0, len(out), p):
                out[i:i + p] = line[:len(out[i:i + p])]
                line = 0.996 * 0.5 * (line + np.roll(line, 1))
            x[at:at + len(out)] += (level * out * np.linspace(1, 0, len(out)) ** 0.3)[:n - at]
    return 0.25 * x / np.abs(x).max()                      # peak -12 dBFS


def record(out, what):
    import audio_check as ac
    import control_check as cc
    import hx_ctl
    import unit_check as uc
    x, withs, got = signal(), os.environ.get("HX_WITH", "").split(","), {"signal": signal()}
    ac.REC_N, ac.SETTLE_S = int(REC * RATE), 1.0
    a = np.zeros((len(x), 8))
    a[:, 2] = a[:, 3] = x
    ac.tones = lambda play, seconds=None, cards=None: {"HELIX": a}
    bad = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)
        try:
            rig.start()
            for w in what:
                pid, _, number = w.partition(":")
                fl.paths(("USB 3/4", "USB 3/4"), ("None", "None"))
                if "phones" in withs:
                    fl.setting(158, 4)
                u.add_block(uc.wire_slot(0, 0), int(pid))
                if number or "listen" in withs:
                    if "listen" in withs:
                        u.add_block(uc.wire_slot(0, 1), ac.HGK)
                    blob = u.get_blob()
                    magic, sec = hx_ctl.decode_preset(blob)
                    row = sec[0][22]
                    if number:
                        row[uc.PATH_A[0]][20][11][4][0] = int(number)
                    if "listen" in withs:
                        p = row[uc.PATH_A[1]][20][11][4]
                        p[0], p[-1] = -90.0, 1                      # (open all the time; the last knob is SC Listen)
                    u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
                fl.keep(3.0)                                        # (the store's capture goes to the DSP)
                b = uc.path_a(u.get_blob(), 0)[0]
                if b[0] != int(pid):
                    bad.append(f"{w}: the Floor has {b}")
                    print("FAIL", bad[-1], flush=True)
                    continue
                r = ac.play_and_record([], fl.keep, cards=("HELIX",))
                got[w] = r["USB out 3"]
                print(f"{w}: Model {b[2][0]}, knobs {[round(float(v), 3) for v in b[2]]}; out {20 * np.log10(np.std(got[w]) + 1e-9):.1f} dBFS", flush=True)
        finally:
            try:
                fl.put_back()
            finally:
                if rig.origin is not None:
                    print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
                u.close()
    np.savez_compressed(out, **{k: v.astype(np.float32) for k, v in got.items()})
    return 1 if bad else 0


def network(m, K, D, slope, x):
    """a2_ref.A2.run for a whole signal at once."""
    n, x = len(x), x.astype(np.float64)
    lin, hs = np.outer(x, m.rech), np.zeros((len(x), m.c))

    def back(v, d):
        return v if d == 0 else np.vstack([np.zeros((d, v.shape[1])), v[:n - d]])
    for li, (k_n, d) in enumerate(zip(K, D)):
        z = m.conv_b[li] + np.outer(x, m.mixin[li])
        for k in range(k_n):
            z = z + back(lin, (k_n - 1 - k) * d) @ m.conv[li][k].T
        a = np.where(z >= 0, z, z * slope)
        hs, lin = hs + a, lin + a @ m.l1x1[li].T + m.l1x1_b[li]
    y = np.full(n, float(m.head_b))
    for k in range(len(m.head)):
        y += back(hs, len(m.head) - 1 - k) @ m.head[k]
    return y * float(m.scale)


def error(ref, rec, taps=48):
    """(percent left, delay) of rec against ref through the best delay and a `taps` long filter."""
    ref, rec = ref - np.mean(ref), rec - np.mean(rec)          # (a constant would match anything)
    n = 1 << int(np.ceil(np.log2(len(ref) + len(rec))))
    c = np.fft.irfft(np.conj(np.fft.rfft(rec, n)) * np.fft.rfft(ref, n), n)
    at = int(np.argmax(np.abs(c[:len(ref) - len(rec)])))
    lead = taps // 2
    if at < taps:
        return 100.0, at
    cols = np.stack([ref[at + lead - k:at + lead - k + len(rec)] for k in range(taps)], 1)
    w = np.linalg.lstsq(cols, rec, rcond=None)[0]
    return 100 * float(np.sum((rec - cols @ w) ** 2) / np.sum(rec ** 2)), at


def judge(path, specs):
    sys.path.insert(0, os.environ["FLOOR_SRC"])
    import a2_ref as A
    d = np.load(path)
    bad = 0
    for s in specs:
        name, _, rest = s.partition("=")
        nam, _, ch = rest.rpartition(":")
        m = A.A2(A.load(nam, int(ch)), int(ch), np.float64)
        rec = d[name].astype(np.float64)
        if np.std(rec) < 1e-5:
            print(f"FAIL  {name}: silent")
            bad += 1
            continue
        best = min((*error(network(m, A.KERNEL, A.DILATION, A.SLOPE, d["signal"] * 10 ** (g / 20)), rec), g) for g in np.arange(-12, 12.1, 3))
        best = min([best] + [(*error(network(m, A.KERNEL, A.DILATION, A.SLOPE, d["signal"] * 10 ** (g / 20)), rec), g)
                             for g in best[2] + np.array([-2, -1, -0.5, 0.5, 1, 2])])
        print(f"      {name}: {best[0]:.3f} % left against {os.path.basename(nam)} with {ch} channels (drive {best[2]:+.1f} dB, delay {best[1]})")
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["record"] and len(a) > 1:
        sys.exit(record(a[1], a[2:] or ["380", "516", "572", "768"]))
    if a[:1] == ["judge"] and len(a) > 2:
        sys.exit(judge(a[1], a[2:]))
    if a[:1] == ["selftest"]:                              # Mac: the vectorised network == a2_ref's own, sample for sample
        sys.path.insert(0, os.environ["FLOOR_SRC"])
        import a2_ref as A
        for ch in (3, 8):
            w = np.random.default_rng(ch).normal(0, 0.1, A.n_weights(ch))
            m, x = A.A2(list(w), ch, np.float64), signal()[:3000]
            assert np.allclose(m.run(x)[0], network(m, A.KERNEL, A.DILATION, A.SLOPE, x), atol=1e-9), ch
        y = [network(A.A2(A.load(f, ch), ch, np.float64), A.KERNEL, A.DILATION, A.SLOPE, signal()) for f in a[1:] for ch in (3, 8)]
        print("selftest: network OK. Percent left, rows = recorded (filtered, 60,000 samples late), columns = compared with:")
        for r in y:                                        # (each capture with 3 and 8 channels: only the diagonal may be near 0)
            print("  " + " ".join(f"{error(q, np.convolve(r, [0.2, 0.7, 0.1])[60000:348000])[0]:8.3f}" for q in y))
        sys.exit(0)
    sys.exit(__doc__)
