"""Clears the EMPTY saved defaults that the first NUM2 (6456c581) left on the owner's Floor, 2026-12-27.

That build made the file of saved defaults longer from record 833 on, without looking where it ended. On this Floor it ended after 811, so
812..832 became zeros, and a record that starts with 0 counts as a saved default. This uses the Floor's own command for "clear user default"
(op 111, next to 109 = read, 110 = save; it writes the blank record of that one number).

  default_gap.py BACKUP.json DIR [FIRST_ONLY]     BACKUP = a Fretwire backup from before

A number is only cleared if BACKUP has no default for it, and its record is exactly the empty one. After the first, and at the end, every
default, preset and favorite is compared with BACKUP. Exit: 0 clean, 1 not. WRITES the unit's saved defaults."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

EMPTY = "8313001c00148205000783020003000490"
GAP, OURS = range(812, 833), (834, 835)


def read_all(out):
    subprocess.run([uc.FRETWIRE, "backup-device", "--color", "never", out], capture_output=True, timeout=240, check=True)
    return json.load(open(out))


def keyed(j):
    return {(r["model"], r["cab_kind"]): r["record_hex"] for r in j["user_defaults"]}


def clear(model):
    r = subprocess.run([uc.FRETWIRE, "probe-browse", "--color", "never", "--op", "111", "--set", f"64={model}", "--set", "106=false"],
                       capture_output=True, text=True, timeout=60)
    print(f"  clear {model}: exit {r.returncode} {(r.stdout + r.stderr).strip()[-160:]!r}", flush=True)
    return r.returncode == 0


def main(argv):
    before, d, one = json.load(open(argv[0])), argv[1], len(argv) > 2
    os.makedirs(d, exist_ok=True)
    want, bad = keyed(before), []

    def check(j, left, name):
        now = {k: r for k, r in keyed(j).items() if k[0] not in OURS}
        good = now == {**want, **{(m, None): EMPTY for m in left}} and j["favorites"] == before["favorites"] and \
            [p["raw_hex"][8:] for p in j["presets"]] == [p["raw_hex"][8:] for p in before["presets"]]
        print(f"  {'ok  ' if good else 'BAD '} {name}: {len(now)} stock defaults, {len(left)} empty ones left; the owner's, presets, favorites as before")
        if not good:
            bad.append(name)
        return good

    with uc.Services(uc.DEFAULT_SERVICES.split()):
        have = keyed(read_all(os.path.join(d, "gap-start.json")))
        todo = [m for m in GAP if (m, None) not in want and have.get((m, None)) == EMPTY]
        print("empty ones:", todo)
        if not todo:
            return 0
        first, rest = todo[0], todo[1:]
        if not clear(first) or not check(read_all(os.path.join(d, "gap-first.json")), rest, f"after {first}") or one:
            return 1 if bad else 0
        for m in rest:
            if not clear(m):
                bad.append(str(m))
                break
        check(read_all(os.path.join(d, "gap-end.json")), [], "at the end")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
