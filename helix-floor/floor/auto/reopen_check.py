"""How often does the Floor answer wrongly on a new USB session? (ALL6, 2026-12-27: num_check.py edits had to read again after 5 of 24 Fretwire
commands, NUM3 after 0 of 47.) On the Pi, read only except for snapshots of the scratch preset, which it loads again at the end:

  reopen_check.py [N]      N rounds (default 40) of each way: ours = close and open our own session; after = Fretwire's `snapshot`, then ours;
                           read = Fretwire's read-only `connect`, then ours

Per way: the number of failed first opens and what they said. A failed open is tried again after 2 s.
"""
import collections
import subprocess
import sys
import time

import num_check as nc
import unit_check as uc


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            c = u.current()
            if (c.get("raw") or {}).get("117") or (c["setlist"], c["preset"], c.get("name")) != (7, 127, "New Preset"):
                print("STOPPED: the scratch preset is not on, or has unsaved edits", c.get("name"))
                return 2
            for way, cmd in (("ours", None), ("read", ["connect"]), ("after", ["snapshot"])):
                bad, rc = collections.Counter(), collections.Counter()
                for i in range(n):
                    u.close()
                    if cmd:
                        r = subprocess.run([uc.FRETWIRE, *cmd, *([str(i % 2)] if way == "after" else [])], capture_output=True, text=True, timeout=60)
                        rc[r.returncode] += 1
                    time.sleep(2)
                    for again in range(4):
                        try:
                            u.get_blob()
                            break
                        except (Exception, SystemExit) as e:  # noqa: BLE001
                            bad[("again: " if again else "") + f"{type(e).__name__}: {str(e)[:90]}"] += 1
                            u.close()
                            nc.let_go()
                            time.sleep(2)
                print(f"{way}: {sum(v for k, v in bad.items() if not k.startswith('again'))} of {n} first opens failed; Fretwire's exits {dict(rc)}", flush=True)
                for k, v in bad.items():
                    print(f"    {v} x {k}", flush=True)
            u.select(7, 127)
        finally:
            u.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
