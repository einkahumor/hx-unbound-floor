"""Before installing any firmware (owner, 2026-12-23: "Always remember to set settings to non-custom-firmware values and
load a preset that doesn't contain any custom blocks before flashing any firmware"):

  preflash.py check [--out DIR]                 read only: the preset that is on and its blocks, and every setting
                                                our builds use or reuse, against stock values; writes nothing
  preflash.py apply [--preset SETLIST PRESET] [--out DIR]
                                                load that preset (0-based; refused with unsaved edits), check it has
                                                no custom block, then write the stock value of every setting that
                                                differs and read it back. DIR/settings_before.json keeps what was there.

The flasher's pi_settings.py (run by pi_run.sh flash) puts 158 and 120 back too; this covers the rest. Stock values:
upstream's helix-floor/docs/settings_list.json ("default", read from the stock file; upstream main d2aa6b1, fetched
2026-12-23). On stock firmware these IDs are unused (upstream GLOBAL_SETTINGS.md, "Our settings"); our builds keep
pack words (58, 59, 62, 63, 120, 121, 123..125, 129..132), markers (57, 60), older plain values (61, 74, 118, 119,
122), Headphones Monitor 4..11 (158) and Key Listen Output (120) there.

Custom blocks: the preset ids our builds add (build logs, "Table 1: ... preset id"; stock 3.80.0 leaves them free):
NAM 380, Hard Gate Key 382 / 383 (518 since the 2026-12-24 builds), NAM Lite 16 516, NAM Lite 14 572, NAM Pedal 768, Noise Gate Key
381 / 605; the rest of stock's free list (517) and anything past the stock table (833 ids) count as custom too.

Exit: 0 nothing custom left (check: nothing to do); 1 something to change (check) or a write that didn't take
(apply); 2 refused (unsaved edits, custom block in the preset).
"""
import argparse
import functools
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]

STOCK = {57: 0, 58: 1023, 59: 0, 60: 1023, 61: 0, 62: 1023, 63: 100, 74: 1, 118: 1, 119: 1, 120: 1, 121: 0, 122: 1,
         123: 0, 124: 1, 125: 0, 129: 0, 130: 8, 131: 9, 132: 0}
HPM = 158
HPM_STOCK = {4: 1, 5: 2, 6: 3, 7: 1, 8: 1, 9: 2, 10: 3, 11: 1}      # as pi_settings.py: the same main output
CUSTOM_IDS = {380, 381, 382, 383, 516, 517, 518, 572, 605, 768}
STOCK_IDS_END = 833


def stock_value(sid, value):
    """The stock value `sid` should hold, or None when `value` is already one."""
    if sid == HPM:
        return None if value in (1, 2, 3) else HPM_STOCK.get(value, 1)
    want = STOCK[sid]
    if isinstance(value, bool) or isinstance(value, (int, float)):
        return None if value == want else want
    return want


def blocks(blob):
    """[(dsp, index, model id)] of every block in the preset (both paths, every row, the I/O nodes too)."""
    import unit_check as uc
    _, sec = uc.decode(blob)
    out = []
    for dsp in (0, 1):
        bl = sec.get(dsp, {}).get(22) if isinstance(sec.get(dsp), dict) else None
        for i, b in enumerate(bl or []):
            body = b.get(20) if isinstance(b, dict) else None
            if isinstance(body, dict) and isinstance(body.get(24), dict) and body[24].get(25) is not None:
                out.append((dsp, i, body[24][25]))
    return out


def custom(found):
    return [b for b in found if b[2] in CUSTOM_IDS or b[2] >= STOCK_IDS_END]


def write(rig, sid, value):
    import hx_ctl
    packb = hx_ctl.msgpack.packb
    hx_ctl.msgpack.packb = functools.partial(packb, use_single_float=True)   # the Floor refuses float64
    try:
        rig.req(25, {118: sid, 119: value})
    finally:
        hx_ctl.msgpack.packb = packb
    time.sleep(0.2)
    return rig.setting(sid)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("check", "apply"))
    ap.add_argument("--preset", nargs=2, type=int, metavar=("SETLIST", "PRESET"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    import control_check as cc
    import unit_check as uc
    if a.out:
        os.makedirs(a.out, exist_ok=True)
    rc = 0
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        try:
            c = u.current()
            dirty = bool((c.get("raw") or {}).get("117"))
            print(f"preset on: setlist {c['setlist']} preset {c['preset']} \"{c.get('name')}\""
                  f"{', UNSAVED EDITS' if dirty else ''}")
            if a.cmd == "apply" and a.preset and (c["setlist"], c["preset"]) != tuple(a.preset):
                if dirty:
                    print("refused: the preset on has unsaved edits (nothing was changed)")
                    return 2
                u.select(*a.preset)
                c = u.current()
                print(f"loaded: setlist {c['setlist']} preset {c['preset']} \"{c.get('name')}\"")
                if (c["setlist"], c["preset"]) != tuple(a.preset):
                    print("refused: the preset did not load (nothing else was changed)")
                    return 2
            found = blocks(u.get_blob())
            bad = custom(found)
            print(f"blocks: {len(found)} ({', '.join(str(m) for _, _, m in found) or 'none'}); "
                  f"custom: {', '.join(f'{m} (path {d + 1}, list {i})' for d, i, m in bad) or 'none'}")
            if bad:
                rc = 2 if a.cmd == "apply" else 1
                if a.cmd == "apply":
                    print("refused: load a preset without custom blocks first (no setting was changed)")
                    return rc
            before, todo = {}, {}
            for sid in sorted([*STOCK, HPM]):
                v = rig.setting(sid)
                before[sid] = v
                w = stock_value(sid, v)
                if w is not None:
                    todo[sid] = w
                print(f"  {sid:3d} = {v!r:<14}" + (f" -> stock {w!r}" if w is not None else " (stock)"))
            if a.out:
                with open(os.path.join(a.out, f"settings_{'before' if a.cmd == 'apply' else 'check'}.json"), "w") as f:
                    json.dump({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "preset": [c["setlist"], c["preset"],
                               c.get("name")], "blocks": found, "settings": before}, f, indent=1)
            if a.cmd == "check":
                print(f"{len(todo)} setting(s) differ from stock" if todo else "every setting at a stock value")
                return 1 if todo or bad else 0
            for sid, w in todo.items():
                got = write(rig, sid, w)
                ok = got == w
                print(f"  {sid:3d}: wrote {w!r}, reads {got!r} {'ok' if ok else 'DID NOT TAKE'}")
                rc = rc or (0 if ok else 1)
            print("done: stock values" if rc == 0 else "NOT all settings took: don't flash")
            return rc
        finally:
            u.close()


if __name__ == "__main__":
    sys.exit(main())
