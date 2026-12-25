"""The later key blocks by sound (audio_check.py's rig): does the block answer its key, only its key, and is it the stock block
otherwise?

  HX_KEYS=pairs key_block_check.py swl|hzn|mut|mys|aft ... [--sides]

--sides: only this: one side of USB 3-4 alone on the mono block against the stereo one, at the tones' usual level and 6 dB up
(mono) or down (stereo). The mono block hears the mean of the two sides, so one side alone counts 6 dB less.

Path 1: Aux (pink noise) -> the block -> XLR. For the mono and the stereo model:
  key      Key = Guitar, then USB 3-4 one side at a time, against "no key" (every other source plays).
           Gates (Autoswell, Horizon Gate): the noise comes through with the key, 15 dB down without. Horizon Gate stereo has
           a detector per side: USB 3 opens the left, USB 4 the right only; the mono one hears their mean and opens gradually, so
           one side alone opens it part of the way (6 dB asked; --sides shows why, HZK2 2026-12-25).
           Filters: a band moves by 3 dB or more with the key; the other sources move nothing (1.5 dB) against silence.
  twin     Key = Self against the stock block at the same knobs: each band within 2 dB.
The scratch preset's edit buffer only; nothing is saved. Exit: 0 all pass, 1 not, 2 stopped."""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import audio_check as ac  # noqa: E402
import block_sound_check as bs  # noqa: E402

BLOCKS = {   # name: (kind, Key's index, ((preset id, stock twin's id, stereo), ...)); the twins: stage_sidechain's src_pid
    "swl": ("gate", 6, ((415, 361, False), (416, 362, True))),
    "hzn": ("gate", 4, ((430, 597, False), (433, 598, True))),
    "mut": ("filter", 7, ((449, 137, False), (450, 139, True))),
    "mys": ("filter", 7, ((442, 138, False), (443, 140, True))),
    "aft": ("filter", 11, ((451, 300, False), (452, 301, True)))}
PAIR, LEFT, RIGHT = "USB 3-4", "USB 3", "USB 4"
XLR = ("XLR L", "XLR R")


def moved(a, b):
    """The most any band differs."""
    return max(abs(x - y) for x, y in zip(a[:-1], b[:-1]))


def judge_gate(with_key, without, sides=XLR, least=15):
    """sides: the outputs this key opens; the others stay as closed as without it."""
    bad = []
    for o in XLR:
        up = with_key[o][-1] - without[o][-1]
        if (o in sides) != (up >= least):
            bad.append(f"{o} {up:+.0f} dB with the key, expected {f'{least} or more' if o in sides else 'no change'}")
    return bad


def judge_filter(with_key, without, silence):
    bad = []
    for o in XLR:
        if moved(with_key[o], without[o]) < 3:
            bad.append(f"{o}: the key moves nothing ({moved(with_key[o], without[o]):.1f} dB)")
        if moved(without[o], silence[o]) > 1.5:
            bad.append(f"{o}: other sources move it ({moved(without[o], silence[o]):.1f} dB)")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blocks", nargs="+", choices=list(BLOCKS))
    ap.add_argument("--sides", action="store_true")
    a = ap.parse_args(argv)
    if PAIR not in ac.KEYS:
        ap.error("set HX_KEYS=pairs: these blocks have the 14-item Key list")
    import control_check as cc
    import hx_ctl
    import unit_check as uc
    failed = n = 0
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)

        def put(pid, params=None, key=None, at=None):
            """The block alone on path 1, its knobs as given, Key = key (parameter `at`). -> its knobs as they read back."""
            fl.paths(("Aux", "XLR"), ("None", "None"))
            u.add_block(uc.wire_slot(0, 0), pid)
            blob = u.get_blob()
            magic, sec = hx_ctl.decode_preset(blob)
            p = sec[0][22][uc.PATH_A[0]][20][11][4]
            for k, v in enumerate(params or []):
                p[k] = v
            if at is not None:
                p[at] = ac.KEYS.index(key)
            u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
            fl.keep(0.5)
            got = uc.path_a(u.get_blob(), 0)[0]
            if got[0] != pid or (at is not None and got[2][at] != ac.KEYS.index(key)):
                raise uc.Fail(f"block {pid}: reads {got}")
            return got[2]

        def heard(play):
            rec = ac.play_and_record(play, fl.keep)
            return {o: bs.bands(rec[o]) for o in XLR}

        def say(name, bad, *phases):
            nonlocal failed, n
            n, failed = n + 1, failed + bool(bad)
            print(f"{'FAIL' if bad else 'PASS'}  {name}: " + "; ".join(
                f"{w} " + " / ".join(" ".join(f"{v:.0f}" for v in x[o]) for o in XLR) for w, x in phases), flush=True)
            for b in bad:
                print("    PROBLEM", b, flush=True)
        try:
            rig.start()
            fl.setting(159, 2)                                 # USB 1/2 direct to 1/4", not XLR
            for tag in a.blocks:
                kind, at, models = BLOCKS[tag]
                if a.sides:
                    usual, got = ac.LEVEL, {}
                    try:
                        for pid, _, stereo in models:
                            put(pid, key=PAIR, at=at)
                            for by in (1.0, 0.5 if stereo else 2.0):
                                ac.LEVEL = usual * by
                                for tone, o in ((LEFT, XLR[0]), (RIGHT, XLR[1])):
                                    got[stereo, by, tone] = heard([tone])[o][-1]
                    finally:
                        ac.LEVEL = usual
                    for tone in (LEFT, RIGHT):
                        for by, half in ((1.0, 0.5), (2.0, 1.0)):
                            m, st = got[False, by, tone], got[True, half, tone]
                            n, bad = n + 1, abs(m - st) > 1.5
                            failed += bad
                            print(f"{'FAIL' if bad else 'PASS'}  {tag} {tone}: mono with the key at {20 * np.log10(by):+.0f} dB "
                                  f"{m:.1f}, stereo at {20 * np.log10(half):+.0f} dB {st:.1f} dBFS", flush=True)
                    continue
                for pid, twin, stereo in models:
                    for key, sides in (("Guitar", {"Guitar": XLR}), (PAIR, {LEFT: XLR, RIGHT: XLR})):
                        if pid == 433 and key == PAIR:
                            sides = {LEFT: XLR[:1], RIGHT: XLR[1:]}
                        put(pid, key=key, at=at)
                        without = heard([s for s in ac.SOURCES if s not in sides and s != "Aux"])
                        silence = heard([]) if kind == "filter" else None
                        for tone, outs in sides.items():
                            x = heard([tone])
                            bad = judge_gate(x, without, outs, 6 if pid == 430 and key == PAIR else 15) if kind == "gate" else judge_filter(x, without, silence)
                            say(f"{pid} {tag}{' stereo' if stereo else ''}, Key {key}, {tone}", bad, ("key", x), ("no key", without))
                    ours = put(pid, key="Self", at=at)
                    x = heard([])
                    put(twin, params=ours[:at])
                    y = heard([])
                    worst = max(moved(x[o], y[o]) for o in XLR)
                    say(f"{pid} {tag}{' stereo' if stereo else ''}, Key Self against stock's {twin}",
                        [f"a band is {worst:.1f} dB off"] if worst > 2 else [], ("ours", x), ("stock", y))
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
    print(f"{n - failed}/{n} PASS (levels in dBFS: {', '.join(f'{a}-{b}' for a, b in bs.BANDS)} Hz, all; XLR L / R)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
