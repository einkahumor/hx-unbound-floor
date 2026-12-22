"""Exploration 5 (2026-12-22, the empty scratch preset's edit buffer only, never a save): E/switches lost FS2's block in
suite E (checks/re14, re15) after E/dsp_meter, starting from Preset mode. Replays that order and logs the paths, the
current preset, the mode and the reports after every step of FS1 and FS2. Run from ~/floor-ce on the Pi."""
import os
import sys
import time

H = os.path.expanduser("~/floor-ce")
sys.path[:0] = [H, H + "/hx"]
import control_check as cc  # noqa: E402
import unit_check as uc  # noqa: E402

t0 = time.time()


def say(*a):
    print(f"{time.time() - t0:6.1f}", *a, flush=True)


with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()
    rig = cc.Rig(u, say=say)
    try:
        c = u.current()
        if (c.get("raw") or {}).get("117"):
            sys.exit("unsaved edits: stopping")
        rig.origin, rig.mode0 = (c["setlist"], c["preset"]), rig.mode()
        say("origin", rig.origin, "mode", rig.mode0)
        u.select(7, 127)
        u.set_blob(uc.test_blob(u.get_blob()))
        for slot, mid in ((1, uc.AMPS[0]), (21, uc.AMPS[0]), (2, uc.AMPS[1])):      # E/dsp_meter's last preset
            u.add_block(slot, mid)
        say("meter preset", sorted(rig.blocks()))
        rig.set_up_switches()
        say("switch preset", sorted(rig.blocks()), "notes", rig.events(0.3)[:6])
        rig.to_mode(cc.STOMP)
        say("mode now", rig.mode(), "current", u.current()["preset"])
        for fs in (1, 2):
            for st in (f"touch:fs{fs}", f"press:fs{fs}", f"press:fs{fs}"):
                rig.send(st)
                got = rig.until(lambda g: False, 0.8)
                b = rig.blocks()
                c = u.current()
                say(st, "->", got, "| paths", {s: v[0] for s, v in sorted(b.items())}, "| preset", c["setlist"],
                    c["preset"], "edited", (c.get("raw") or {}).get("117"), "mode", rig.mode())
    finally:
        say("back:", rig.back(), "mode", rig.mode())
        u.close()
