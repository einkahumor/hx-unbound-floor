"""Does a block let sound through? Each block alone on path 1 (Aux's pink noise -> block -> XLR), bypassed and then on, and what
the XLR and the phones carry (audio_check.py's rig).

  block_sound_check.py wahs                       the ten wahs that use DSP type 0x20f, and Teardrop Bass Q (which doesn't)
  block_sound_check.py 269 274 ...                blocks by preset id

Made for the wah fault of the builds with Key Listen (KL1, 2026-12-14, to SKP1, 2026-12-25): Key Listen's code sat in
type 0x20f, which no graph uses but ten wah models swap in as their filter. A block fails if the XLR is silent with it on
(40 dB below bypassed), or if it changes nothing (the block doesn't work), or if the phones (Headphones Monitor XLR) and
the XLR don't carry the same. The scratch preset's edit buffer only; nothing is saved. Exit: 0 all pass, 1 not, 2 stopped."""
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
BANDS = ((100, 400), (400, 1600), (1600, 6400), (6400, 16000))


def bands(x):
    """The level (dBFS) in each of BANDS, and over them all."""
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2 / (len(x) ** 2 * 0.1875)
    f = np.fft.rfftfreq(len(x), 1 / ac.RATE)
    s = [float(p[(f >= a) & (f < b)].sum()) for a, b in BANDS]
    return [10 * np.log10(v + 1e-20) for v in s + [sum(s)]]


def judge(off, on):
    """off / on: {output: bands()} -> problems."""
    bad = []
    for o in ("XLR L", "XLR R"):
        if on[o][-1] < off[o][-1] - 40:
            bad.append(f"{o} is silent with the block on ({off[o][-1]:.0f} -> {on[o][-1]:.0f} dBFS)")
        elif max(abs(a - b) for a, b in zip(on[o][:-1], off[o][:-1])) < 1.5:
            bad.append(f"{o}: the block changes nothing")
        ph = "Phones " + ("R" if o.endswith("L") else "L")                 # (the rig's phones arrive swapped)
        gap = [on[ph][k] - on[o][k] - (off[ph][k] - off[o][k]) for k in range(len(BANDS))]
        if max(map(abs, gap)) > 3:
            bad.append(f"{ph} and {o} part when the block goes on: " + ", ".join(f"{g:+.0f}" for g in gap) + " dB")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blocks", nargs="+")
    a = ap.parse_args(argv)
    ids = list(WAHS) if a.blocks == ["wahs"] else [int(b) for b in a.blocks]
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
            u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
            fl.keep(0.5)
            rec = ac.play_and_record([], fl.keep)
            return {o: bands(rec[o]) for o in ("XLR L", "XLR R", "Phones L", "Phones R")}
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
                bad = judge(off, on)
                failed += [pid] if bad else []
                print(f"{'FAIL' if bad else 'PASS'}  {pid} {WAHS.get(pid, '')}: " + "; ".join(
                    f"{o} " + " ".join(f"{off[o][k]:.0f}>{on[o][k]:.0f}" for k in range(len(BANDS)))
                    for o in ("XLR L", "Phones R")), flush=True)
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
    print(f"{len(ids) - len(failed)}/{len(ids)} let the sound through (bands {', '.join(f'{a}-{b}' for a, b in BANDS)} Hz)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
