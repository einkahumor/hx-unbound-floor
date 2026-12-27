"""The IR/NAM slot filter by hand's way: a new IR block and each NAM block on the empty scratch preset, knob 1 turned on the panel.
On the Pi:   slot_knob_check.py BACKUP.json [MODEL[=N,N...] ...]     (BACKUP: backup_compare.py's, for which slots hold an IR;
=N,N: the numbers a NAM block must visit, as nam_put.py list shows them: 380=1,2)

- a new block starts on the first number of its kind; far down and far up end on the first and the last one and stay there;
- one click at a time: up visits every number of the kind once, in order, and down the same ones back;
- a fast turn ends on a number of the kind.
For an IR block the numbers are the backup's IR slots (not the NAM captures', not the empty ones); a NAM block's come from its own walk up,
which must read the same down. Nothing is saved. Exit 0 all as it should be."""
import json
import struct
import sys

import control_check as cc
import unit_check as uc

IR, NAM = (150,), (380, 516, 572, 768)
CLICK, FAR = 4, 200                      # the encoder's counts: one click; past any end of 128


def ir_slots(path):
    """The 1-based User IR slots that hold an IR (ir_filter.s's rule: a NAM capture starts 0.5, -0.5, 3.0)."""
    out = []
    for x in json.load(open(path))["irs"]:
        if struct.unpack_from("<3f", bytes.fromhex(x["raw_hex"])) != (0.5, -0.5, 3.0):
            out.append(x["slot"] + 1)
    return sorted(out)


def check(rig, model, want, bad):
    u = rig.u if hasattr(rig, "u") else rig.unit
    rig.clear()
    u.add_block(uc.wire_slot(0, 0), model)
    u.settle(0.6)

    def value():
        return int(uc.path_a(u.get_blob(), 0)[0][2][0])

    def turn(n):
        u.events([f"turn:knob1:{n}"], settle=0.35)
        return value()

    def ok(good, text):
        print(f"  {'ok  ' if good else 'BAD '} {model} {text}", flush=True)
        if not good:
            bad.append(f"{model} {text}")
    start = value()
    u.select_block(0)
    u.settle(0.3)
    u.select_block(uc.wire_slot(0, 0))
    u.settle(0.6)
    for _ in range(4):
        low = turn(-FAR)
    ok(start == low == turn(-CLICK) == turn(-3 * CLICK), f"starts on {start}, far down: {low}, and stays")
    up = [low]
    for _ in range(140):
        v = turn(CLICK)
        if v == up[-1]:
            break
        up.append(v)
    seen = sorted(set(up))
    if want:
        ok(up == want, f"up, click by click: {len(seen)} numbers {seen[0]}..{seen[-1]}, {len(want)} asked for ({want[0]}..{want[-1]})")
    else:
        ok(up == seen, f"up, click by click: {seen}")
    top = turn(FAR)
    ok(top == up[-1] == turn(3 * CLICK), f"far up: {top}, and stays")
    down = [top]
    for _ in range(140):
        v = turn(-CLICK)
        if v == down[-1]:
            break
        down.append(v)
    ok(down == up[::-1], f"down again: {len(down)} numbers to {down[-1]}")
    fast = [turn(n) for n in (36, 57, -21, 80, -68, -120, 33, 90, 90, -45)]
    ok(set(fast) <= set(seen), f"fast turns end on {fast}")


def main():
    want = ir_slots(sys.argv[1])
    models = {int(m): [int(n) for n in v.split(",")] if v else None for m, _, v in (x.partition("=") for x in sys.argv[2:])}
    models = models or dict.fromkeys((*IR, *NAM))
    bad = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        try:
            rig.start()
            for m, numbers in models.items():
                check(rig, m, want if m in IR else numbers, bad)
        finally:
            try:
                print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
            finally:
                u.close()
    print(f"slot knob: {'PASS' if not bad else 'FAIL: ' + '; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
