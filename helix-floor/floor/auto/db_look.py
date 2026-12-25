"""Does the Floor read the model database as the firmware file has it? Each block is added on path 1 of the scratch preset (edit buffer
only, nothing is saved): the unit fills in the values itself, from the database, and they must be the file's defaults. One value more at the
end is the unit's own (Trails, a cab's microphone); a block that can't stand alone (a dual cab's part) is refused and not counted.

  db_look.py EXPECTED.json      {"preset id": [name, [default, ..]]}, made on the Mac by `db_look.py --make FILE.hxf OUT.json [STEP]`: every
                                model past stock's 863 and every STEP-th (12) of the menus' stock ones. It holds Line 6 data: never commit it.

Made for NAM_DB_PACK (SDK1, 2026-12-25), which moves the names and the records of the added models. Exit: 0 all the same, 1 not, 2 stopped."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]


def make(image, out, step=12):
    sys.path.insert(0, os.environ.get("HX_FLOOR_CODE", os.path.dirname(HERE)))       # (the branch that built the file)
    from upstream import TOOLS
    sys.path.insert(0, TOOLS)
    import patch_amp as pa
    import stage_main as sm
    data = pa.load_l6ia_from_any(image)[0]
    im = sm.Image(pa.get_entry_swapped(data, 0))

    def whole(p):                                      # (types 1 and 2, switches and lists, hold a whole number; the reader gives a float)
        return struct.unpack("<i", struct.pack("<f", p["default"]))[0] if p["type"] in (1, 2) else p["default"]
    models = {m["words"][2]: (k, m) for k, m in enumerate(pa.parse_entry3_full(pa.get_entry_swapped(data, 4))["models"])}
    rows = im.u32(sm.TAB2_BASE_PTR)
    count = {im.u32(rows + 44 * i): im.u32(rows + 44 * i + 28) for i in range(pa._decode_thumb_movw(im.rd(sm.TAB2_CNT_INSN, 4))[1])}
    stock, ours = {}, {}
    for i in range(pa.E0_BLIST_SLOTS):
        lp, lc = im.u32(sm.BLIST_PTR_TAB + 4 * i), im.u32(sm.BLIST_CNT_TAB + 4 * i)
        for j in range(lc if lp and i // 4 != 11 else 0):          # (11, Amp+Cab: the amp's name record under its cab's number)
            ni, _, pid = struct.unpack_from("<IiH", im.rd(lp + 48 * j, 48), 4)
            if ni in models:                          # (count: how many of its values a block has; the rest no block shows)
                k, m = models[ni]
                (ours if k >= 863 else stock)[pid] = [m["name"], [whole(p) for p in m["params"]][:count[ni]]]
    pick = {**ours, **{p: stock[p] for p in sorted(stock)[::step]}}
    json.dump({str(p): v for p, v in pick.items()}, open(out, "w"))
    print(f"{len(ours)} added models, {len(pick) - len(ours)} of {len(stock)} stock ones -> {out}")


def main(argv):
    if argv[0] == "--make":
        return make(argv[1], argv[2], *map(int, argv[3:4]))
    import control_check as cc
    import unit_check as uc
    import hx_ctl
    want, bad, read, refused = json.load(open(argv[0])), 0, 0, []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        try:
            rig.start()
            for pid, (name, values) in want.items():
                rig.clear()
                try:
                    u.add_block(uc.wire_slot(0, 0), int(pid))
                except hx_ctl.HxError as e:
                    refused.append(f"{pid} {name} ({str(e).split(',')[-1].strip()})")
                    continue
                got = uc.path_a(u.get_blob(), 0).get(0)
                read += 1
                if got is None or got[0] != int(pid) or len(got[2]) - len(values) not in (0, 1) or any(
                        abs(float(x) - float(y)) > 1e-3 * max(1, abs(float(y))) for x, y in zip(got[2], values)):
                    bad += 1
                    print(f"DIFFERS  {pid} {name}: reads {got}, the file has {len(values)}: {values}", flush=True)
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            try:
                print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
            finally:
                u.close()
    print(f"{read - bad}/{read} blocks have the file's knobs and defaults; refused: {', '.join(refused) or 'none'}")
    return 1 if bad or read + len(refused) < len(want) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
