"""backup_compare.py BEFORE.json NOW.json: a Fretwire backup of the Floor into NOW.json, compared with BEFORE.json (saved defaults,
favorites, IRs, setlists, presets). Read only. Run in ~/floor-ce on the Pi. Used around every flash from NUM2 on (2026-12-27)."""
import json
import subprocess
import sys

sys.path[:0] = [".", "hx"]
import unit_check as uc  # noqa: E402

ref, out = sys.argv[1:3]
with uc.Services(uc.DEFAULT_SERVICES.split()):
    r = subprocess.run([uc.FRETWIRE, "backup-device", "--color", "never", out], capture_output=True, text=True, timeout=240)
print("backup exit", r.returncode)
a, b = (json.load(open(f)) for f in (ref, out))
print({k: a[k] == b[k] for k in ("user_defaults", "favorites", "irs", "setlists")}, "presets", [p["raw_hex"][8:] for p in a["presets"]] == [p["raw_hex"][8:] for p in b["presets"]], len(b["presets"]))
