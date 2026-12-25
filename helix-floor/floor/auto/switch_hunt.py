#!/usr/bin/env python3
"""switch_hunt.py [rounds]: the emulated footswitch check in a loop, and what brings the switches back when they go quiet.

HGK1 (2026-12-24): in about one run in three, from one switch on, every later touch and press did nothing. Each round
sets the scratch preset up as control_check's emulated_switches; at the first bad switch it tries, one after the other: the
same press again, a wait, a touch on another switch, Home; and says after which one a press works again. The preset and
the footswitch mode go back at the end. Run on the Pi in ~/floor-ce."""
import struct
import sys
import time

import control_check as cc
import unit_check as uc


def words(rig, addrs):
    """{address: 32-bit word} read from SDRAM (floor_peek: read only, about 2 s a window)."""
    out = {}
    for a in addrs:
        base = a & ~((1 << 17) - 1)
        if base not in rig.windows:
            rig.windows[base] = bytes(rig.u.peek(base))
        out[a] = struct.unpack_from("<I", rig.windows[base], a - base)[0]
    return out


def state(rig, label):
    """The UI's input state: the input-off flag (0x28177adc: keys and knobs dropped while it is set), the event lock's owner
    and count, HelixCore's lock, the message box's tick (stock 0x280cc74d; Key Listen's with the hard gate) and count."""
    rig.windows = {}
    w = words(rig, (0x28177ADC, 0x28175A08, 0x28175A0C, 0x281B97C8, 0x281B97DC, 0x284E5758))
    core = w[0x284E5758]
    lock = words(rig, (core + 8, core + 12)).values() if 0x28000000 <= core < 0x29F00000 else ()
    print(f"   {label}: input off {w[0x28177ADC] & 0xFF}; event lock {w[0x28175A08]:#x} {w[0x28175A0C]:#x}; core {core:#x} lock "
          f"{[hex(x) for x in lock]}; tick {w[0x281B97C8]:#x}, message {w[0x281B97DC]}", flush=True)


def assigned(rig):
    """{footswitch: the slots it carries} as the unit answers now."""
    return {f: [b[69][98] for b in rig.req(33, {102: f}).get(67) or [] if 69 in b] for f in rig.switches}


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
    first = assigned(rig)
    start = time.monotonic()
    for fs in rig.switches:
        bad = cc.switch_problems(rig, fs)
        if not bad:
            continue
        print(f"round {n} at {time.monotonic() - t0:.0f} s: FS{fs} quiet {time.monotonic() - start:.1f} s after the set-up "
              f"(mode {rig.mode()}): {bad[0]}", flush=True)
        print("   events since:", rig.events(1.0), flush=True)
        state(rig, "at the fault")
        state(rig, "read again  ")
        print("   assigned at the start:", first, "now:", assigned(rig), flush=True)
        print("   a press works on:", [f for f in rig.switches if works(rig, f)[0]], flush=True)
        print("   raw answers:", {f: rig.req(33, {102: f}) for f in (rig.switches[0], fs)}, flush=True)
        for step in ("press:bypass", "turn:knob1:8", "press:joy_left", "press:joy_right", "press:fs6"):   # what still works?
            rig.send(step, force=True)
            print(f"   {step}: {rig.events(1.2)}", flush=True)
        if rig.mode() != cc.STOMP:
            print("   (FS6 changed the mode)", flush=True)
            rig.to_mode(cc.STOMP)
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


def race(rig, wait, n):
    """n set-ups with `wait` seconds between the preset written over USB and the blocks and assignments: how many lose
    assignments within 1.5 s? (All read back right inside set_up_switches.)"""
    lost = []
    clear = type(rig).clear
    rig.clear = lambda: (clear(rig), rig.events(wait) if wait else None)
    try:
        for _ in range(n):
            rig.u.select(7, 127)
            rig.set_up_switches()
            rig.events(1.5)
            gone = [f for f, s in assigned(rig).items() if s != [rig.slots[f]]]
            if gone:
                lost.append(gone)
    finally:
        del rig.clear
    print(f"wait {wait} s after the preset is written: {len(lost)} of {n} set-ups lost assignments {lost}", flush=True)


def trace(rig, gap, select):
    """One set-up by hand, `gap` seconds between the assignments: which are there right after, 0.5 s and 1.5 s later, and
    after the block selection that follows them in set_up_switches."""
    rig.u.select(7, 127)
    rig.switches = cc.SWITCHES if rig.setting(cc.LAYOUT_ID) is True else cc.SWITCHES_8
    rig.slots = cc.layout(rig.switches)
    rig.clear()
    rig.add(rig.slots.values())
    t0, times = time.monotonic(), []
    for fs, slot in rig.slots.items():
        times.append((fs, round(time.monotonic() - t0, 2), rig.req(56, {98: slot, 102: fs - 1})))
        rig.events(gap) if gap else None
    left = lambda: [f for f, s in assigned(rig).items() if s == [rig.slots[f]]]
    out = [("right after", left())]
    for w in (0.5, 1.0):
        rig.events(w)
        out.append((f"+{w}", left()))
    if select:
        rig.req(78, {98: 0, 26: 0})
        out.append(("selected", left()))
    rig.events(1.5)
    out.append(("+1.5", left()))
    print(f"gap {gap}, select {select}: assigned at {[t for _, t, _ in times]} s; there: "
          + "; ".join(f"{k} {len(v)}/{len(rig.switches)}" for k, v in out)
          + f"; missing {[f for f in rig.switches if f not in out[-1][1]]}; answers {[r for *_, r in times][-2:]}", flush=True)


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    with uc.Services(uc.DEFAULT_SERVICES.split(), say=print):
        unit = uc.Unit()
        rig = cc.Rig(unit)
        try:
            rig.start()
            t0, good = time.monotonic(), 0
            state(rig, "before      ")
            if rounds == 0:                               # `switch_hunt.py 0`: only the set-up, with and without a pause
                for gap, select in ((0, True), (0, False), (0.3, True), (0.3, False)) * 3:
                    trace(rig, gap, select)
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
