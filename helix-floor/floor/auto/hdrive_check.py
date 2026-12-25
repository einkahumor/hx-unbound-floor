"""Does Gate Range reach both sides of the stock stereo Horizon Drive? Preset id 583 (blob 474), the mono one 582 (blob 184).

  hdrive_check.py [--gate G] [--switch] [--reload]

In Line 6's file the knob is linked to the right side's gate only (docs/HDF_TEST1.md of the sidechain work, NAM_HDRIVE_FIX). Path 1:
USB 3/4 -> the block -> XLR, the same pink noise on USB 3 and USB 4, at levels falling into the gate; Gate Range Authentic, then
Extended. Prints the level on XLR left and right for each, and how far Extended is below Authentic. PASS: left and right within 1 dB on both
settings, and Extended at least 6 dB lower on both sides at some level (else the knob did nothing here). --switch: also turns Gate
Range on the panel (knob 5) while the noise plays. The scratch preset's edit buffer only; --reload SAVES the stereo block on Extended
to it (32D, which must be the empty "New Preset"), loads another preset and it again, listens, and saves it empty again.
Exit: 0 pass, 1 not, 2 stopped."""
import argparse
import os
import signal
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import numpy as np  # noqa: E402

import audio_check as ac  # noqa: E402
import block_sound_check as bs  # noqa: E402
from key_block_check import XLR, pink  # noqa: E402

AUTHENTIC, EXTENDED = 0, 1
LEVELS = (-20, -35, -45, -55, -65, -75)
SAME, LOWER = 1.0, 6.0


def judge(got):
    """{(pid, range): {level: (left, right)}} of one stereo block -> problems."""
    bad = []
    for rng, name in ((AUTHENTIC, "Authentic"), (EXTENDED, "Extended")):
        bad += [f"{name}, noise at {lv} dBFS: left - right {a - b:+.1f} dB" for lv, (a, b) in got[rng].items() if abs(a - b) > SAME]
    for i, side in enumerate(("left", "right")):
        most = max(got[AUTHENTIC][lv][i] - got[EXTENDED][lv][i] for lv in got[AUTHENTIC])
        if most < LOWER:
            bad.append(f"{side}: Extended at most {most:.1f} dB below Authentic")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gate", type=float, default=1.0, help="the Gate knob, 0 to 1 (stock starts at 0.5, the mono block at 1)")
    ap.add_argument("--switch", action="store_true")
    ap.add_argument("--reload", action="store_true")
    ap.add_argument("--only", action="store_true", help="only what --switch and --reload ask for, not the levels")
    a = ap.parse_args(argv)
    import control_check as cc
    import hx_ctl
    import saved_key_check as sk
    import unit_check as uc
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(2))
    level, made, failed = [-20.0], ac.tones, 0

    def noise(play, seconds=ac.PLAY_S, cards=None):
        out = made([], seconds, cards)
        if "HELIX" in out:
            x = pink(100, len(out["HELIX"]), level[0])
            out["HELIX"][:, 2] = out["HELIX"][:, 3] = x
        return out
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)

        def put(pid, rng, to_save=False):
            if to_save:          # path 2 stays as it is: with its output on None a saved preset loads without path 1's blocks,
                rig.clear()      # a stock Gain block too (HDF1, 2026-12-25; whether stock 3.80.0 does it is not known)
                fl.io(1, "USB 3/4", "XLR")
                fl.keep(0.3)
            else:
                fl.paths(("USB 3/4", "XLR"), ("None", "None"))
            u.add_block(uc.wire_slot(0, 0), pid)
            blob = u.get_blob()
            magic, sec = hx_ctl.decode_preset(blob)
            p = sec[0][22][uc.PATH_A[0]][20][11][4]
            p[3], p[4] = a.gate, type(p[4])(rng)
            u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
            fl.keep(0.5)
            got = uc.path_a(u.get_blob(), 0)[0]
            if got[0] != pid or got[2][4] != rng or abs(got[2][3] - a.gate) > 1e-3:
                raise uc.Fail(f"block {pid} reads {got}")

        def heard(lv):
            level[0] = lv
            rec = ac.play_and_record([], fl.keep)
            return tuple(bs.bands(rec[o])[-1] for o in XLR)
        ac.tones = noise
        try:
            rig.start()
            fl.setting(159, 2)                                     # USB 1/2 direct to 1/4", not XLR
            for pid in () if a.only else (583, 582):
                got = {}
                for rng, name in ((AUTHENTIC, "Authentic"), (EXTENDED, "Extended")):
                    put(pid, rng)
                    got[rng] = {lv: heard(lv) for lv in LEVELS}
                    print(f"{pid}, Gate {a.gate:g}, {name}: " + "; ".join(f"{lv}: {x:.1f} / {y:.1f}" for lv, (x, y) in got[rng].items()), flush=True)
                bad = judge(got)
                failed += bool(bad)
                print(f"{'FAIL' if bad else 'PASS'}  {pid} {'stereo' if pid == 583 else 'mono'}: Gate Range, left and right", flush=True)
                for b in bad:
                    print("    PROBLEM", b, flush=True)
            if a.switch:
                put(583, AUTHENTIC)
                u.select_block(0)
                u.select_block(uc.wire_slot(0, 0))
                x = heard(-55)
                rig.send("turn:knob5:4")
                on = uc.path_a(u.get_blob(), 0)[0][2][4]
                y = heard(-55)
                print(f"583, Gate Range turned on the panel (reads {on}): {x[0]:.1f} / {x[1]:.1f} -> {y[0]:.1f} / {y[1]:.1f}", flush=True)
            if a.reload:
                if sk.load(u) != sk.EMPTY or sk.blocks(u):
                    raise uc.Fail("the scratch preset is not the empty one: nothing saved")
                empty = u.get_blob()
                put(583, EXTENDED, to_save=True)
                x = heard(-55)
                sk.save(u, sk.NAME)
                try:
                    name, got = sk.load(u), sk.blocks(u)
                    y = heard(-55)
                finally:
                    u.set_blob(empty)
                    sk.save(u, sk.EMPTY)
                    print(f"the scratch preset again: {sk.load(u)!r}, {sk.blocks(u) or 'empty'}", flush=True)
                    u.select(sk.SETLIST, sk.PRESET)
                print(f"loaded: {name!r}, {got}", flush=True)
                ok = name == sk.NAME and 0 in got and got[0][0] == 583 and got[0][2][4] == EXTENDED and abs(y[0] - y[1]) <= SAME and abs(x[0] - y[0]) <= SAME
                failed += not ok
                print(f"{'PASS' if ok else 'FAIL'}  583 saved on Extended and loaded again: {x[0]:.1f} / {x[1]:.1f} -> {y[0]:.1f} / {y[1]:.1f}", flush=True)
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            ac.tones = made
            try:
                fl.put_back()
            finally:
                try:
                    if rig.origin is not None:
                        print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
                finally:
                    u.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
