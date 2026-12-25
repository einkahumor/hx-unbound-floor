#!/usr/bin/env python3
"""switch_hunt.py [rounds]: the emulated footswitch check in a loop, and what brings the switches back when they go quiet.

HGK1 (2026-12-24): in about one run in three, from one switch on, every later touch and press did nothing. Each round
sets the scratch preset up as control_check's emulated_switches; at the first bad switch it tries, one after the other: the
same press again, a wait, a touch on another switch, Home; and says after which one a press works again. The preset and
the footswitch mode go back at the end. Run on the Pi in ~/floor-ce."""
import sys
import time

import control_check as cc
import unit_check as uc


def works(rig, fs):
    """One press on fs: does it bypass or restore its own block?"""
    slot = rig.slots[fs]
    before = rig.blocks()
    rig.send(f"press:fs{fs}")
    got = rig.until(lambda g: any(e[0] == "bypass" for e in g), 1.0)
    return rig.blocks()[slot][0] != before[slot][0], got


def one(rig, n, t0):
    rig.u.select(7, 127)
    rig.set_up_switches()
    rig.to_mode(cc.STOMP)
    rig.events(1.0)                                       # (the set-up's own events)
    start = time.monotonic()
    for fs in rig.switches:
        bad = cc.switch_problems(rig, fs)
        if not bad:
            continue
        print(f"round {n} at {time.monotonic() - t0:.0f} s: FS{fs} quiet {time.monotonic() - start:.1f} s after the set-up "
              f"(mode {rig.mode()}): {bad[0]}", flush=True)
        print("   events since:", rig.events(1.0), flush=True)
        for what, do in (("the press again", lambda: None), ("5 s wait", lambda: rig.events(5)),
                         ("touch:fs2", lambda: rig.send("touch:fs2")), ("press:fs2", lambda: rig.send("press:fs2")),
                         ("press:home", lambda: rig.send("press:home", force=True)),
                         ("preset loaded again", lambda: rig.u.select(7, 127))):
            do()
            rig.events(0.5)                               # (never a bare sleep: without pings the unit drops the session)
            if what.startswith("preset"):
                rig.set_up_switches()
            ok, got = works(rig, fs)
            print(f"   after {what}: {'WORKS' if ok else 'quiet'} {got}", flush=True)
            if ok:
                return False
        return False
    print(f"round {n} at {time.monotonic() - t0:.0f} s: all right in {time.monotonic() - start:.1f} s", flush=True)
    return True


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    with uc.Services(uc.DEFAULT_SERVICES.split(), say=print):
        unit = uc.Unit()
        rig = cc.Rig(unit)
        try:
            rig.start()
            t0, good = time.monotonic(), 0
            for n in range(1, rounds + 1):
                try:
                    good += one(rig, n, t0)
                except Exception as e:                    # (a request nobody answered: how long does it last?)
                    t = time.monotonic()
                    print(f"round {n} at {t - t0:.0f} s: NO ANSWER ({type(e).__name__}: {str(e)[:90]})", flush=True)
                    while True:
                        try:
                            unit.close()
                            time.sleep(1)
                            rig.u.current()
                            break
                        except Exception as e2:
                            if time.monotonic() - t > 90:
                                raise
                            print(f"   {time.monotonic() - t:.0f} s: still none ({str(e2)[:70]})", flush=True)
                    print(f"   answers again after {time.monotonic() - t:.0f} s", flush=True)
            print(f"{good} of {rounds} rounds all right")
        finally:
            print("back:", rig.back())
            unit.close()


if __name__ == "__main__":
    main()
