"""Write one global setting on the Floor and read it back. On the Pi:   put_setting.py ID [VALUE]     (without VALUE: only read)"""
import sys

import audio_check as ac
import control_check as cc
import unit_check as uc


def main():
    sid = int(sys.argv[1])
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            fl = ac.Floor(cc.Rig(u))
            print(f"{sid} was {fl.rig.setting(sid)!r}")
            if len(sys.argv) > 2:
                fl.setting(sid, int(sys.argv[2]))
                print(f"{sid} = {fl.rig.setting(sid)!r}")
        finally:
            u.close()


if __name__ == "__main__":
    main()
