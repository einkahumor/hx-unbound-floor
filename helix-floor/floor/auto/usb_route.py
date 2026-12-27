"""On the Pi, before mac_usb_check.py: path 1 USB 3/4 -> USB 1/2, path 2 USB 5/6 -> USB 3/4 in the empty scratch preset's edit
buffer, and leaves it there (never saved; choosing any preset on the Floor drops it).   usb_route.py [LISTEN]
LISTEN: then the Floor plays its paths back to this Pi once and the tones' levels are printed."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import audio_check as ac                                   # noqa: E402
import control_check as cc                                 # noqa: E402
import unit_check as uc                                    # noqa: E402

with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()
    try:
        rig = cc.Rig(u)
        rig.start()
        fl = ac.Floor(rig)
        fl.paths(("USB 3/4", "USB 1/2"), ("USB 5/6", "USB 3/4"))
        fl.keep(1.0)
        if len(sys.argv) > 1:
            import usb_hunt as uh
            ac.tones = lambda play, seconds=None, cards=None: {"HELIX": uh.np.tile(uh.steady(), (9, 1))}
            r = ac.play_and_record([], fl.keep, cards=("HELIX",))
            x = uh.np.stack([r[f"USB out {n}"] for n in range(1, 5)], 1)[:uh.RATE]
            print("place, phase error:", uh.place(x), "wrong samples:", len(uh.wrong(None, x)))
        print("the paths are set; preset", rig.scratch if hasattr(rig, "scratch") else "", "(edit buffer only)")
    finally:
        u.close()
