"""Blocks with numbers above Line 6's 832 (NUM1: LA Studio Comp Key 834, Stereo 835) in the Floor's own edit commands. The scratch
preset's edit buffer, nothing is saved.

  num_check.py edits DIR      bypass, move, change to the stock block and back, bypass by snapshot; the block reads the same after each
  num_check.py look DIR       the Action menu's pages with the block selected (pictures)
  num_check.py paste DIR K1 K2    Action menu: knob K1 (Copy Block), the next empty place, knob K2 (Paste Block); the copy reads the same

Exit: 0 passed, 1 not, 2 stopped."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

KNOBS = {0: 0.7, 1: 0.4, 6: 11, 7: 200.0, 8: 5000.0}                             # Key = USB 3-4, Low Cut 200, High Cut 5 k


def setup(u, model):
    """The empty scratch preset with only `model`, KNOBS set, in slot 1 -> its parameters as read."""
    import hx_ctl
    u.select(7, 127)
    u.settle(1)
    c = u.current()
    if (c["setlist"], c["preset"] % 128, c["name"]) != (7, 127, "New Preset"):
        raise uc.Fail(f"not the empty scratch preset: {c['setlist']}/{c['preset']} {c['name']}")
    u.set_blob(uc.test_blob(u.get_blob()))
    u.add_block(uc.wire_slot(0, 0), model)
    blob = u.get_blob()
    magic, sec = hx_ctl.decode_preset(blob)
    for k, v in KNOBS.items():
        sec[0][22][uc.PATH_A[0]][20][11][4][k] = v
    u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
    got = uc.path_a(u.get_blob(), 0)
    if set(got) != {0} or got[0][0] != model:
        raise uc.Fail(f"the scratch preset reads {got}")
    return got[0][2]


def near(a, b):
    return len(a) == len(b) and all(abs(float(x) - float(y)) < 1e-3 for x, y in zip(a, b))


def edits(u, model, twin):
    bad = []

    def do(*args):
        u.close()
        r = subprocess.run([uc.FRETWIRE, *map(str, args)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            bad.append(f"{' '.join(map(str, args))}: exit {r.returncode} {(r.stderr or r.stdout).strip().splitlines()[-1:]}")
        time.sleep(0.7)
        return uc.path_a(u.get_blob(), 0)

    def want(what, got, slot, pid, on, params):
        ok = set(got) == {slot} and got[slot][0] == pid and got[slot][1] is on and (params is None or near(got[slot][2], params))
        print(f"  {'ok  ' if ok else 'BAD '} {what}: {got}")
        if not ok:
            bad.append(what)
    params, at, to = setup(u, model), uc.wire_slot(0, 0), uc.wire_slot(0, 3)
    want("bypassed", do("bypass", at, "on"), 0, model, False, params)
    want("on again", do("bypass", at, "off"), 0, model, True, params)
    want("moved to slot 4", do("move", at, to), 3, model, True, params)
    want(f"changed to the stock block {twin}", do("swap", to, twin), 3, twin, True, None)
    got = do("swap", to, model)
    want("and back", got, 3, model, True, None)
    if len(got.get(3, (0, 0, ()))[2]) != len(params):
        bad.append("and back: another number of values")
    do("snapshot", 1)
    want("snapshot 2, bypassed there", do("bypass", to, "on"), 3, model, False, None)
    want("snapshot 1: on", do("snapshot", 0), 3, model, True, None)
    want("snapshot 2: bypassed", do("snapshot", 1), 3, model, False, None)
    do("snapshot", 0)
    return bad


def main(argv=None):
    what, d, *rest = argv or sys.argv[1:]
    os.makedirs(d, exist_ok=True)
    bad = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            c = u.current()
            if (c.get("raw") or {}).get("117"):
                raise uc.Fail("the preset that is on has unsaved edits: nothing was changed")
            try:
                for model, twin in ((834, 120), (835, 125)):
                    if what == "edits":
                        bad += [f"{model} {b}" for b in edits(u, model, twin)]
                        continue
                    params = setup(u, model)
                    u.select_block(0)
                    u.settle(0.3)
                    u.select_block(uc.wire_slot(0, 0))
                    u.settle(0.5)
                    u.events(["press:action"])
                    uc.save_png(u.frame(), os.path.join(d, f"action_{model}_1.png"))
                    if what == "look":
                        u.events(["press:page_right"])
                        uc.save_png(u.frame(), os.path.join(d, f"action_{model}_2.png"))
                        u.events(["press:home"])
                        continue
                    u.events([f"press:knob{rest[0]}"], settle=1)
                    u.events(["press:home"])
                    u.select_block(uc.wire_slot(0, 3))
                    u.settle(0.5)
                    u.events(["press:action"])
                    uc.save_png(u.frame(), os.path.join(d, f"paste_{model}.png"))
                    u.events([f"press:knob{rest[1]}"], settle=1.5)
                    u.events(["press:home"])
                    got = uc.path_a(u.get_blob(), 0)
                    ok = set(got) == {0, 3} and all(got[s][0] == model and near(got[s][2], params) for s in got)
                    print(f"  {'ok  ' if ok else 'BAD '} {model} copied and pasted: {got}")
                    bad += [] if ok else [f"{model} paste"]
            finally:
                u.select(c["setlist"], c["preset"] % 128)
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            u.close()
    print("FAIL " + "; ".join(bad) if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
