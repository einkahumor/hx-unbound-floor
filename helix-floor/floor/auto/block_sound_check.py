"""Does a block let sound through? Each block alone on path 1 (Aux's pink noise -> block -> XLR), bypassed and then on, and what
the XLR and the phones carry (audio_check.py's rig).

  block_sound_check.py wahs                       the ten wahs that use DSP type 0x20f, and Teardrop Bass Q (which doesn't)
  block_sound_check.py 269 274 ...                blocks by preset id
  block_sound_check.py delays                     the delays that run DSP type 0x46f: is there an echo, and at what time?

Made for the wah fault of the builds with Key Listen (KL1, 2026-12-14, to SKP1, 2026-12-25): Key Listen's code sat in
type 0x20f, which no graph uses but ten wah models swap in as their filter. A block fails if the XLR is silent with it on
(40 dB below bypassed), or if it changes nothing (the block doesn't work), or if the phones (Headphones Monitor XLR) and
the XLR don't carry the same. The delays (SKP1's KeyTap had zeroed the first instruction of their 0x46f) fail if no echo
stands out of the sound (the cepstrum's highest peak, 60 ms to 1.5 s) or it is not at the Time knob's, or the phones have it at another time. The scratch preset's edit buffer only; nothing is saved. Exit: 0 all pass, 1 not, 2 stopped."""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import audio_check as ac  # noqa: E402

WAHS = {265: "Chrome Custom", 266: "Chrome", 267: "Colorful", 268: "Conductor", 269: "Fassel", 270: "Teardrop 310",
        271: "Throaty", 272: "UK Wah 846", 273: "Vetta Wah", 274: "Weeper", 279: "Fassel stereo", 284: "Weeper stereo",
        813: "Teardrop Bass Q (control)"}
DELAYS = {75: ("Adriatic", {7: 0.0, 2: 0.0}), 76: ("Bucket Brigade", {}), 78: ("Elephant Man", {3: 0.0, 6: 0.0}),
          331: ("Vintage Digital V2", {7: 0.0}), 345: ("Swell Adriatic", {7: 0.0, 2: 0.0}),
          347: ("Swell Vintage Digital", {7: 0.0}), 631: ("Criss Cross", {9: 0.0})}
#          name, {knob: value}: the modulation's depth (and the noise) off, or the wobbling echo doesn't stand out
BANDS = ((100, 400), (400, 1600), (1600, 6400), (6400, 16000))


def bands(x):
    """The level (dBFS) in each of BANDS, and over them all."""
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2 / (len(x) ** 2 * 0.1875)
    f = np.fft.rfftfreq(len(x), 1 / ac.RATE)
    s = [float(p[(f >= a) & (f < b)].sum()) for a, b in BANDS]
    return [10 * np.log10(v + 1e-20) for v in s + [sum(s)]]


def echo(x):
    """(the time in ms of the strongest echo, how far it stands out, in deviations) from the cepstrum, 100 Hz to 8 kHz."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / ac.RATE)
    s = np.log(np.abs(np.fft.rfft(x * np.hanning(n))) ** 2 + 1e-20)
    band = (f >= 100) & (f <= 8000)
    k = max(3, int(40 / (f[1] - f[0])))                            # the sound's own colour: a 40 Hz mean, taken off
    s = np.where(band, s - np.convolve(s, np.ones(k) / k, "same"), 0.0)
    c = np.fft.irfft(s, n)
    a, b = int(0.06 * ac.RATE), min(int(1.5 * ac.RATE), n // 2)
    i = a + int(np.argmax(c[a:b]))
    return 1000 * i / ac.RATE, float(c[i] / np.std(c[a:b]))


def judge_echo(off, on, times):
    """times: the Time knobs, in ms (Criss Cross has two)."""
    bad, (t, z) = [], on["XLR L"]
    if z >= 8 and min(abs(t - x) for x in times) > 5:
        bad.append(f"the echo is at {t:.1f} ms, the knob says {' / '.join(f'{x:.0f}' for x in times)} ms")
    if z < 8:
        bad.append(f"no echo stands out on XLR L ({z:.1f} deviations at {t:.1f} ms)")
    if off["XLR L"][1] >= 8:
        bad.append(f"an echo with the block bypassed too ({off['XLR L'][0]:.1f} ms)")
    if abs(on["Phones L"][0] - t) > 2:
        bad.append(f"the phones have it at {on['Phones L'][0]:.1f} ms, XLR L at {t:.1f} ms")
    return bad


def judge(off, on):
    """off / on: {output: bands()} -> problems."""
    bad = []
    for o in ("XLR L", "XLR R"):
        if on[o][-1] < off[o][-1] - 40:
            bad.append(f"{o} is silent with the block on ({off[o][-1]:.0f} -> {on[o][-1]:.0f} dBFS)")
        elif max(abs(a - b) for a, b in zip(on[o][:-1], off[o][:-1])) < 1.5:
            bad.append(f"{o}: the block changes nothing")
        ph = "Phones " + o[-1]                     # (audio_check's map already undoes the rig's swapped phones pair)
        gap = [on[ph][k] - on[o][k] - (off[ph][k] - off[o][k]) for k in range(len(BANDS))]
        if max(map(abs, gap)) > 3:
            bad.append(f"{ph} and {o} part when the block goes on: " + ", ".join(f"{g:+.0f}" for g in gap) + " dB")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blocks", nargs="+")
    a = ap.parse_args(argv)
    late = a.blocks == ["delays"]
    ids = list(WAHS) if a.blocks == ["wahs"] else list(DELAYS) if late else [int(b) for b in a.blocks]
    measure = echo if late else bands
    if late:
        ac.REC_N = 3 * ac.RATE                                     # (an echo of up to 1.5 s, twice)
    import control_check as cc
    import hx_ctl
    import unit_check as uc
    failed = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)

        def heard(on):
            blob = u.get_blob()
            magic, sec = hx_ctl.decode_preset(blob)
            sec[0][22][uc.PATH_A[0]][20][10] = on
            for k, v in (DELAYS[pid][1] if late else {}).items():
                sec[0][22][uc.PATH_A[0]][20][11][4][k] = v
            u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
            fl.keep(0.5)
            rec = ac.play_and_record([], fl.keep)
            return {o: measure(rec[o]) for o in ("XLR L", "XLR R", "Phones L", "Phones R")}
        try:
            rig.start()
            for pid in ids:
                fl.paths(("Aux", "XLR"), ("None", "None"))
                fl.setting(158, 3)
                u.add_block(uc.wire_slot(0, 0), pid)
                got = uc.path_a(u.get_blob(), 0)[0]
                if got[0] != pid:
                    raise uc.Fail(f"block {pid}: reads {got}")
                off, on = heard(False), heard(True)
                bad = judge_echo(off, on, [1000 * float(v) for v in got[2][:2 if pid == 631 else 1]]) if late else judge(off, on)
                failed += [pid] if bad else []
                if late:
                    print(f"{'FAIL' if bad else 'PASS'}  {pid} {DELAYS[pid][0]}: echo at " + ", ".join(
                        f"{on[o][0]:.1f} ms ({on[o][1]:.0f}) on {o}" for o in ("XLR L", "XLR R", "Phones L"))
                        + f"; bypassed {off['XLR L'][1]:.0f}; Time {1000 * float(got[2][0]):.0f} ms", flush=True)
                    for b in bad:
                        print("    PROBLEM", b, flush=True)
                    continue
                print(f"{'FAIL' if bad else 'PASS'}  {pid} {WAHS.get(pid, '')}: " + "; ".join(
                    f"{o} " + " ".join(f"{off[o][k]:.0f}>{on[o][k]:.0f}" for k in range(len(BANDS)))
                    for o in ("XLR L", "Phones L")), flush=True)
                for b in bad:
                    print("    PROBLEM", b, flush=True)
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            try:
                fl.put_back()
            finally:
                try:
                    if rig.origin is not None:
                        print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
                finally:
                    u.close()
    print(f"{len(ids) - len(failed)}/{len(ids)} " + (
        "have their echo (in brackets: how far it stands out, 8 or more)" if late else
        f"let the sound through (bands {', '.join(f'{a}-{b}' for a, b in BANDS)} Hz)"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
