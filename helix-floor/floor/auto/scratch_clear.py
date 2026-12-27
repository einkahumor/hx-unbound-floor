"""After a check that lost the Floor: drop its test blocks from the scratch preset (7/127, "New Preset") and put USB In 1/2 Destination (159) back.
On the Pi:

  scratch_clear.py [VALUE]     VALUE: what 159 was before the check (a backup's "settings" has it); without it 159 is only shown

Does nothing when another preset is on. The scratch preset is empty by rule (every check asks for it), so its unsaved edits are a check's.
"""
import sys

import audio_check as ac
import control_check as cc
import unit_check as uc


def main():
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            fl, c = ac.Floor(cc.Rig(u)), u.current()
            if (c["setlist"], c["preset"], c.get("name")) != (7, 127, "New Preset"):
                print(f"STOPPED: {c['setlist']}/{c['preset']} {c.get('name')!r} is on, not the scratch preset")
                return 2
            print("held", [b[0] for b in uc.path_a(u.get_blob(), 0).values()], "edited", (c.get("raw") or {}).get("117"), "159 =", fl.rig.setting(159))
            u.select(7, 127)
            if len(sys.argv) > 1 and fl.rig.setting(159) != int(sys.argv[1]):
                fl.setting(159, int(sys.argv[1]))
            left = uc.path_a(u.get_blob(), 0)
            print("now", left, "edited", (u.current().get("raw") or {}).get("117"), "159 =", fl.rig.setting(159))
            return 1 if left else 0
        finally:
            u.close()


if __name__ == "__main__":
    sys.exit(main())
