"""Key Listen Output by ear of the rig: Key Listen on, then every value of Global Settings > Ins/Outs, page 3, knob 5, turned
on the unit's own page, and what each output plays (audio_check.py's rig: Pi, WING, S/PDIF loop).

  listen_out_check.py [--out DIR] [--no-output]       --no-output: a build without the setting: Key Listen on the phones only

Path 1: Aux (pink noise) -> the key block (Key = USB 3, opened by a tone there) -> Multi. Path 2: S/PDIF -> USB out 3/4, so
the Digital outputs are heard through the loop. Listen Off: Aux everywhere. Listen On: the key (USB 3) instead of the mix on
the phones and on the output the setting names, Aux on the others. The setting is read back from pack word 132 (bits 25..26),
the page saved as a screenshot per value. Builds with the 14-item Key list (SKP1 on): HX_KEYS=pairs, or the key is another one
and every output stays silent. Ends with the setting on Phones, Key Listen cleared and the preset from before;
nothing is saved. Exit: 0 all as expected, 1 not, 2 stopped."""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import audio_check as ac  # noqa: E402

WORD, SHIFT = 132, 25
VALUES = ("Phones", "Phones + 1/4", "Phones + XLR", "Phones + Digital")
PAIRS = {"Phones": ("Phones L", "Phones R"), "1/4": ("1/4 L", "1/4 R"), "XLR": ("XLR L", "XLR R"),
         "Digital": ("USB out 3", "USB out 4")}
KEYED = ({"Phones"}, {"Phones", "1/4"}, {"Phones", "XLR"}, {"Phones", "Digital"})
KEY, PAIR, COL, PAGE = "USB 3", "USB 3-4", 5, 3     # PAIR: the key in builds with stereo keys (HX_KEYS=pairs)


def expected(keyed):
    """{output: [sources]} with the key on the outputs of `keyed` and Aux on the others."""
    return {o: [KEY] if name in keyed else [ac.AUX] for name, outs in PAIRS.items() for o in outs}


def heard(fl, keyed, name):
    """Play the key, record, judge the four output pairs -> problems (and print the levels)."""
    note = {}
    lv = ac.levels(ac.play_and_record([KEY], fl.keep, None, note))
    judged = {o for outs in PAIRS.values() for o in outs}
    bad = ac.judge(lv, expected(keyed), [o for o in lv if o not in judged])
    print(f"{'PASS' if not bad else 'FAIL'}  {name}: " + "; ".join(
        f"{n} {KEY} {lv[o[0]][KEY]:.0f} / {lv[o[1]][KEY]:.0f}, Aux {lv[o[0]][ac.AUX]:.0f} / {lv[o[1]][ac.AUX]:.0f}"
        for n, o in PAIRS.items()), flush=True)
    for b in bad + [f"xrun {x}" for x in note["xruns"]]:
        print("    PROBLEM", b, flush=True)
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=time.strftime("checks/listen-out-%Y%m%d-%H%M%S"))
    ap.add_argument("--no-output", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    import control_check as cc
    import gs_grab
    import unit_check as uc
    bad = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)
        ctx = uc.Ctx(u, a.out, None, None)
        gs = None

        def value():
            return (rig.setting(WORD) & 0xFFFFFFFF) >> SHIFT & 3

        def turn_to(want):
            """On the settings page: knob 5 down to the end, then up until the word reads `want`."""
            gs.open_global()
            gs.go("ins")
            gs.keys(*["page_right"] * (PAGE - 1))
            if value() > want:
                gs.turn(COL, -40)
            for _ in range(24):
                if value() == want:
                    break
                gs.turn(COL, 1)
            uc.save_png(gs.frame(), os.path.join(a.out, f"output_{want}.png"))
            got = value()
            gs.keys("home")
            if got != want:
                raise uc.Fail(f"the setting reads {got}, wanted {want}: see output_{want}.png")
        try:
            rig.start()
            fl.paths(("Aux", "Multi"), ("S/PDIF", "USB 3/4"))
            for sid, v in ((158, 1), (6, 0), (159, 2)):       # phones Multi, digital out S/PDIF (the loop), USB 1/2 -> 1/4
                fl.setting(sid, v)
            fl.key_gate(1, KEY if KEY in ac.KEYS else PAIR)
            gs = gs_grab.Floor(ctl=u.open())
            bad += heard(fl, set(), "Listen Off")
            uc.pick(ctx, 1)
            u.events(["press:page_right"])
            uc.listen_on(ctx, "listen_on")
            if a.no_output:
                bad += heard(fl, KEYED[0], "Listen On")
            else:
                print(f"the setting starts at {value()} ({VALUES[value()]})")
                for i, v in enumerate(VALUES):
                    turn_to(i)
                    bad += heard(fl, KEYED[i], f"Listen On, {v}")
                turn_to(0)
            uc.clear_listen(ctx)
            bad += heard(fl, set(), "Listen cleared")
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
    print("Key Listen's outputs: " + ("as expected" if not bad else f"{len(bad)} problem(s)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
