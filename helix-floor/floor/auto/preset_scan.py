"""Which presets on the unit use given model ids: loads every preset once and reads its blocks. Nothing is saved, but
unsaved edits of the preset that is on are lost (refused with some, --force to go on).

  preset_scan.py 435 436 [--setlists 0-7] [--skip-empty]

Made for SKP1, whose Deluxe Comp Key takes the preset ids of Vetta Comp / Vetta Juice: a preset with one of those would
show the new block instead. --skip-empty: presets named "New Preset" are not loaded. About 1.2 s a preset. Ends on the
preset that was on. Exit: 0 none found; 1 some found; 2 refused."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]


def scan(u, ids, setlists, skip_empty=False, log=print):
    """[(setlist, preset, name, [(dsp, index, id)])] of the presets that hold one of `ids`; and how many were read."""
    import preflash
    import unit_check as uc
    hits, read, failed = [], 0, []
    for s in setlists:
        for idx, name in u.preset_names(s):
            p = idx % 128
            if skip_empty and name == "New Preset":
                continue
            try:
                u.select(s, p)
                found = [b for b in preflash.blocks(u.get_blob()) if b[2] in ids]
            except Exception as e:  # noqa: BLE001  (say it and go on: one unreadable preset is not the scan's end)
                failed.append((s, p, name, repr(e)))
                log(f"setlist {s} {uc.preset_label(p)} {name!r}: not read ({e!r})")
                continue
            read += 1
            if found:
                hits.append((s, p, name, found))
                log(f"setlist {s} {uc.preset_label(p)} {name!r}: {found}")
        log(f"setlist {s}: done, {read} presets read so far")
    return hits, read, failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", type=int, nargs="+")
    ap.add_argument("--setlists", default="0-7")
    ap.add_argument("--skip-empty", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    lo, _, hi = a.setlists.partition("-")
    import unit_check as uc
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            cur = u.current()
            if (cur.get("raw") or {}).get("117") and not a.force:
                print("refused: the preset on has unsaved edits (--force drops them)")
                return 2
            hits, read, failed = scan(u, set(a.ids), range(int(lo), int(hi or lo) + 1), a.skip_empty)
            u.select(cur["setlist"], cur["preset"] % 128)
        finally:
            u.close()
    print(f"{read} presets read, {len(failed)} not read, {len(hits)} with {a.ids}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
