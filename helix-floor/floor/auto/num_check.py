"""Blocks with numbers above Line 6's 832 (NUM1: LA Studio Comp Key 834, Stereo 835) in the Floor's own edit commands. The scratch
preset's edit buffer, no preset is saved.

  num_check.py edits DIR      bypass, move, change to the stock block and back, bypass by snapshot; the block reads the same after each
  num_check.py add DIR        both blocks over USB on paths 1 and 2, and from the model list (Dynamics, Sidechain) with the joystick
  num_check.py favorite DIR   834 as a new favorite, loaded from the list, cleared again; the others must be as before. WRITES the favorites
  num_check.py look DIR       the Action menu's pages with the block selected (pictures)
  num_check.py defaults DIR   Action menu, page 2: User Default on 834 and 835 must save nothing and change no other block's default; on
                              stock's 120 (which must have none) it saves one, and Factory Default clears it again. WRITES 120's default
  num_check.py newdef-save | newdef-read | newdef-clear DIR    NUM2: the two blocks' own defaults saved with Key Listen on, read again (after
                              a power cycle), cleared; HX_BACKUP = a Fretwire backup from before, every stock default is compared with it
  num_check.py paste DIR K1 K2    Action menu: knob K1 (Copy Block), the next empty place, knob K2 (Paste Block); the copy reads the same

  num_check.py savedef DIR MODEL...    a default saved, used and cleared for each block; every default is compared after each press (NUM2C)
  num_check.py pages DIR MODEL...      each block's knob pages as pictures; hard gate first: Key Listen's messages too (NUM3)

Exit: 0 passed, 1 not, 2 stopped."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

PAIRS = {"edits": ((834, 120), (835, 125), (120, 125)), "defaults": (), "add": (), "favorite": (), "newdef-save": (), "newdef-read": (), "newdef-clear": (), "savedef": (), "pages": ()}         # (block, a stock block to change to); 120 = the control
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
        if k > 5 and model <= 832:                                               # (stock's block has no Key and no cuts)
            continue
        sec[0][22][uc.PATH_A[0]][20][11][4][k] = v
    u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
    got = uc.path_a(u.get_blob(), 0)
    if set(got) != {0} or got[0][0] != model:
        raise uc.Fail(f"the scratch preset reads {got}")
    return got[0][2]


def let_go():
    """An open that fails half way leaves its USB link claimed (HxCtl has no clean-up of its own): release it, or every retry here
    finds the interface busy (NUM1, 2026-12-26)."""
    import hx_ctl
    for st in list(hx_ctl._STREAMS):
        hx_ctl._STREAMS.remove(st)
        try:
            st.link.close()
        except Exception:  # noqa: BLE001
            pass


def wake(u):
    """Open the Floor again after another program had it: the first try may fail."""
    for wait in (0.5, 1, 2, 4, 0):
        time.sleep(wait)
        try:
            return u.current()
        except (Exception, SystemExit) as e:  # noqa: BLE001
            u.close()
            let_go()
            if not wait:
                raise uc.Fail(f"the Floor can't be opened again: {e}") from e


def near(a, b):
    return len(a) == len(b) and all(abs(float(x) - float(y)) < 1e-3 for x, y in zip(a, b))


def edits(u, model, twin):
    bad = []

    def do(*args):
        u.close()
        r = subprocess.run([uc.FRETWIRE, *map(str, args)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            bad.append(f"{' '.join(map(str, args))}: exit {r.returncode} {(r.stderr or r.stdout).strip().splitlines()[-1:]}")
        for wait in (2, 3, 5, 0):                    # (the USB interface is free again a moment after Fretwire's end)
            time.sleep(wait or 0.5)
            try:
                return uc.path_a(u.get_blob(), 0)
            except (Exception, SystemExit) as e:  # noqa: BLE001
                print(f"  note: reading after {' '.join(map(str, args))}: {type(e).__name__}: {str(e)[:120]}")
                u.close()
                let_go()
                if not wait:
                    raise uc.Fail(f"the Floor could not be read after {args}: {e}") from e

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


def press(u, d, model, knob, name):
    """The selected block's Action menu, page 2: knob 1 Factory Default, knob 2 User Default."""
    u.select_block(0)
    u.settle(0.3)
    u.select_block(uc.wire_slot(0, 0))
    u.settle(0.5)
    u.events(["press:action", "press:page_right"])
    u.events([f"press:knob{knob}"], settle=0.4)
    uc.save_png(u.frame(), os.path.join(d, f"default_{model}_{name}.png"))
    u.settle(1.5)
    u.events(["press:home"])


def fresh(u, model):
    """The values a newly added block starts with."""
    u.set_blob(uc.test_blob(u.get_blob()))
    u.add_block(uc.wire_slot(0, 0), model)
    return uc.path_a(u.get_blob(), 0)[0][2]


def defaults(u, d):
    """-> what is wrong. The others: stock's LA Studio pair, the two Legacy blocks, the ends of the list, those saved on the owner's unit."""
    import user_default as ud
    watch, bad = [0, 1, 120, 125, 422, 423, 584, 803, 811, 831, 832, 834, 835], []

    def read_all():
        u.close()
        return {m: ud.read(m) for m in watch}

    before = read_all()
    print("  before:", {m: r[:60] for m, r in before.items()})
    if before[120] != "none":
        raise uc.Fail("120 has a saved default: not touched")
    for model in (120,) if os.environ.get("HX_NEW_DEFAULTS") == "1" else (834, 835, 120):            # (NUM2: newdef-* for ours)
        setup(u, model)
        factory = fresh(u, model)
        want = setup(u, model)
        if near(want, factory):
            raise uc.Fail(f"{model}: the knobs did not move")
        press(u, d, model, 2, "saved")
        after = read_all()
        moved = [m for m in watch if after[m] != before[m]]
        got = fresh(u, model)
        ok = (moved == [] and near(got, factory)) if model > 832 else (moved == [120] and near(got, want))
        print(f"  {'ok  ' if ok else 'BAD '} {model} User Default: records changed {moved}; a new one has {[round(float(x), 3) for x in got]}")
        bad += [] if ok else [f"{model} User Default"]
    if after[120] != "none":
        press(u, d, 120, 1, "factory")
        after, got = read_all(), fresh(u, 120)
        ok = after == before and near(got, factory)
        print(f"  {'ok  ' if ok else 'BAD '} 120 Factory Default: all records as before {after == before}; a new one has "
              f"{[round(float(x), 3) for x in got]}")
        bad += [] if ok else ["120 Factory Default"]
    return bad


OURS = {834: {0: 0.7, 1: 0.4, 6: 11, 7: 200.0, 8: 5000.0}, 835: {0: 0.3, 1: 0.6, 6: 1, 7: 150.0, 8: 4000.0}}
LISTEN, FAR = 9, (833, 836, 868, 869)


def new_defaults(what):
    """NUM2 (NAM_KEY_NEW_DEFAULTS=1): newdef-save, (a power cycle,) newdef-read, newdef-clear."""
    def run(u, d):
        import json

        import user_default as ud
        bad = []

        def ok(good, text):
            print(f"  {'ok  ' if good else 'BAD '} {text}")
            bad.extend([] if good else [text[:60]])

        def ours():
            u.close()
            got = {m: ud.read(m) for m in (834, 835, *FAR)}
            wake(u)
            return got

        def stock(name):
            """Every stock number's default, amp and cab forms too, from Fretwire's backup, against HX_BACKUP's."""
            u.close()
            out = os.path.abspath(os.path.join(d, f"{name}.json"))
            for turn in (1, 2):                            # (once in a while the unit isn't ready right after our own session ends)
                r = subprocess.run([uc.FRETWIRE, "backup-device", "--color", "never", out], capture_output=True, text=True, timeout=240)
                if r.returncode == 0:
                    break
                print(f"  backup {turn} failed: {(r.stdout + r.stderr).strip()[-200:]}")
                u.settle(5)
            else:
                raise uc.Fail("no backup")
            wake(u)
            a, b = (json.load(open(f)) for f in (os.environ["HX_BACKUP"], out))
            ok(a["user_defaults"] == b["user_defaults"], f"{name}: all stock defaults as in the backup ({len(b['user_defaults'])} saved)")
            ok([p["raw_hex"][8:] for p in a["presets"]] == [p["raw_hex"][8:] for p in b["presets"]] and a["favorites"] == b["favorites"],
               f"{name}: presets and favorites as in the backup")

        def values(model):
            global KNOBS
            KNOBS = OURS[model]
            return setup(u, model)
        got = ours()
        if what == "save":
            if any(r != "none" for r in got.values()):
                raise uc.Fail(f"not a clean start: {got}")
            factory = {m: fresh(u, m) for m in OURS}
            for model in OURS:
                want = values(model)
                u.select_block(0)
                u.settle(0.3)
                u.select_block(uc.wire_slot(0, 0))
                u.settle(0.5)
                u.events(["press:page_right", "turn:knob4:4"])                    # Key Listen on
                uc.save_png(u.frame(), os.path.join(d, f"newdef_{model}_listen.png"))
                press(u, d, model, 2, "saved")
                was, got = got, ours()
                ok(got[model] != "none" and {m: r for m, r in got.items() if m != model} == {m: r for m, r in was.items() if m != model},
                   f"{model} saved, the others as before: {got}")
                new = fresh(u, model)
                ok(near(new, want) and not new[LISTEN], f"{model}: a new one has the saved values, Key Listen off: {new}")
                if model == 834:
                    ok(near(fresh(u, 835), factory[835]), "835 still starts with factory settings")
                stock(f"after-{model}")
            json.dump({str(m): r for m, r in got.items()}, open(os.path.join(d, "newdef.json"), "w"))
            json.dump({str(m): f for m, f in factory.items()}, open(os.path.join(d, "factory.json"), "w"))
            return bad
        saved = {int(m): r for m, r in json.load(open(os.path.join(d, "newdef.json"))).items()}
        factory = {int(m): f for m, f in json.load(open(os.path.join(d, "factory.json"))).items()}
        ok(got == saved, "the records read as saved")
        if what == "read":
            for model in OURS:
                want, new = values(model), fresh(u, model)
                ok(near(new, want), f"{model}: a new one has the saved values: {new}")
                u.select_block(uc.wire_slot(0, 0))
                u.settle(0.5)
                u.events(["press:page_right"])
                uc.save_png(u.frame(), os.path.join(d, f"newdef_{model}_page2.png"))
            stock("after-power-cycle")
            return bad
        for model, left in ((834, [835]), (835, [])):
            values(model)
            press(u, d, model, 1, "cleared")
            got = ours()
            ok([m for m in got if got[m] != "none"] == left and all(got[m] == saved[m] for m in left), f"{model} cleared, saved now: {left}")
            ok(near(fresh(u, model), factory[model]), f"{model}: a new one has factory settings")
        stock("after-clearing")
        return bad
    return run


def one_default(models):
    """savedef: for each block a default saved, used by a new block, cleared; after each press every default is read (stock's from a Fretwire
    backup, amp and cab forms too; NEAR over command 109) and only the one in question may differ. WRITES these blocks' defaults."""
    def run(u, d):
        import json

        import user_default as ud
        near_ones, bad, n = sorted({833, 834, 835, 836, 865, 866, 868, 869, *models}), [], [0]

        def every():
            u.close()
            n[0] += 1
            out = os.path.abspath(os.path.join(d, f"all-{n[0]}.json"))
            for turn in (1, 2):
                r = subprocess.run([uc.FRETWIRE, "backup-device", "--color", "never", out], capture_output=True, text=True, timeout=240)
                if r.returncode == 0:
                    break
                time.sleep(5)
            else:
                raise uc.Fail("no backup")
            j = json.load(open(out))
            got = {f"{x['model']}/{x['cab_kind']}": x["record_hex"] for x in j["user_defaults"]}
            for m in near_ones:
                if f"{m}/None" not in got and (r := ud.read(m)) != "none":
                    got[f"{m}/None"] = r
            wake(u)
            return got, [p["raw_hex"][8:] for p in j["presets"]], j["favorites"]

        def ok(good, text):
            print(f"  {'ok  ' if good else 'BAD '} {text}", flush=True)
            bad.extend([] if good else [text[:60]])
        start = every()
        print("  saved at the start:", sorted(start[0]))
        for model in models:
            if f"{model}/None" in start[0]:
                raise uc.Fail(f"{model} has a saved default: not touched")
            global KNOBS
            KNOBS = knobs(model)
            u.select(7, 127)
            u.settle(1)
            factory = fresh(u, model)
            want = setup(u, model)
            if near(want, factory):
                raise uc.Fail(f"{model}: the knobs did not move")
            press(u, d, model, 2, "saved")
            now = every()
            ok(set(now[0]) - set(start[0]) == {f"{model}/None"} and all(now[0][k] == v for k, v in start[0].items()) and now[1:] == start[1:],
               f"{model} saved: new {sorted(set(now[0]) - set(start[0]))}, all others, presets and favorites as before")
            got = fresh(u, model)
            ok(near(got, want), f"{model}: a new one has the saved values: {[round(float(x), 3) for x in got]}")
            press(u, d, model, 1, "cleared")
            ok(every() == start, f"{model} cleared: everything as at the start")
            ok(near(fresh(u, model), factory), f"{model}: a new one has factory settings")
        return bad
    return run


OTHER = {831: {1: 0.5, 2: 5.0}, 120: {0: 0.7, 1: 0.4}, 125: {0: 0.7, 1: 0.4}}     # (a cab: position, distance)


def knobs(model):
    """Values that differ from a key block's factory ones: Key USB 3-4, Low Cut 200, High Cut 5 k."""
    if model in OTHER or model in OURS:
        return OTHER.get(model) or OURS[model]
    at = {uc.HGK: 5, uc.HGKS: 5, uc.NGK: 3, uc.NGKS: 3, uc.DCK: 7, uc.DCKS: 7}
    for tag, (_, mono, stereo, _, key, *_) in uc.OTHERS.items():
        at.update({mono: key, stereo: key + uc.MORE.get(tag, 0)})
    return {at[model]: 11, at[model] + 1: 200.0, at[model] + 2: 5000.0}


def pages(models):
    """pages: each block's knob pages as pictures, and for the first one the messages of Key Listen (on; off when the preset is left)."""
    def run(u, d):
        def message(name, seconds=7):
            shots, t = [], time.time() + seconds
            while time.time() < t:
                shots.append(u.frame())
                u.settle(0.3)
            kinds = []
            for f in shots:                                        # (a frame: an RGB array)
                if not any((f != k).any() for k in kinds[-1:]) and kinds:
                    continue
                kinds.append(f)
            for k, f in enumerate(kinds[:5]):
                uc.save_png(f, os.path.join(d, f"{name}_{k}.png"))
            print(f"  {name}: {len(shots)} pictures, {len(kinds)} different")
        u.select(7, 127)                                                          # (the scratch preset, as setup() does)
        u.settle(1)
        for n, model in enumerate(models):
            fresh(u, model)
            u.select_block(0)
            u.settle(0.3)
            u.select_block(uc.wire_slot(0, 0))
            u.settle(0.7)
            count = 3 if len(uc.path_a(u.get_blob(), 0)[0][2]) > 12 else 2
            for page in range(1, count + 1):
                uc.save_png(u.frame(), os.path.join(d, f"page_{model}_{page}.png"))
                if page < count:
                    u.events(["press:page_right"], settle=0.6)
            if n == 0 and model == uc.HGK:
                u.events(["turn:knob3:4"], settle=0.2)
                message("listen_on")
                u.select(0, 0)
                message("listen_left", 3)
                u.select(7, 127)
                u.settle(1)
        return []
    return run


def everywhere(u):
    """{(path, index): (model, values)} of every block on both paths."""
    _, sec = uc.decode(u.get_blob())
    return {(p + 1, i): (b[20][24][25], list(b[20][11][4])) for p in (0, 1) for i, b in enumerate(sec[p][22])
            if i not in (0, 9, 10, 19) and b.get(19) != 8}


def empty(u):
    u.select(7, 127)
    u.settle(1)
    u.set_blob(uc.test_blob(u.get_blob()))
    u.select_block(1)
    u.settle(0.5)


def add(u, d):
    import numpy as np
    bad, factory = [], [0.78, 0.62, 0, 0.09, 1.0, 0.0, 0, 19.9, 20100.0, 0]
    for model, item in ((834, 14), (835, 15)):                                   # item: its place in the Sidechain folder (NUM1's list)
        for path in (1, 2):
            empty(u)
            u.add_block(uc.wire_slot(path - 1, 0), model)
            got = everywhere(u)
            ok = list(got) == [(path, 1)] and got[path, 1][0] == model and np.allclose(np.array(got[path, 1][1], float), factory, atol=1e-2)
            u.select_block(uc.wire_slot(path - 1, 0))
            u.settle(0.5)
            uc.save_png(u.frame(), os.path.join(d, f"add_{model}_path{path}.png"))
            print(f"  {'ok  ' if ok else 'BAD '} {model} over USB on path {path}: {got if not ok else 'factory settings'}")
            bad += [] if ok else [f"{model} path {path}"]
        empty(u)
        u.events(uc.list_steps(3, 3, ["press:joy_right"] + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * 3 + ["press:joy_right"],
                               ["turn:joy:-1"] * 40 + ["turn:joy:1"] * item + ["press:joy_press"]), settle=1)
        got = everywhere(u)
        ok = [m for m, _ in got.values()] == [model]
        print(f"  {'ok  ' if ok else 'BAD '} {model} with the joystick: {got}")
        bad += [] if ok else [f"{model} joystick"]
        u.events(["press:home"])
    return bad


def favorite(u, d):
    def names():
        u.close()
        r = subprocess.run([uc.FRETWIRE, "favorites", "--color", "never"], capture_output=True, text=True, timeout=60)
        return [ln.split("] ", 1)[1] for ln in r.stdout.splitlines() if ln.startswith("[")]
    global KNOBS
    mine = int(os.environ.get("HX_FAVORITE", "834"))
    KNOBS = knobs(mine)
    before, want = names(), setup(u, mine)
    u.select_block(0)
    u.settle(0.3)
    u.select_block(uc.wire_slot(0, 0))
    u.settle(0.5)
    u.events(["press:action"])
    u.events(["press:knob6"], settle=1)
    u.events(["press:knob6"], settle=1)                                          # Add New Favorite (knob 5 would replace one)
    now = names()
    new = next((i for i, n in enumerate(now) if n != (before + [None])[i]), None)
    if len(now) != len(before) + 1 or new is None or now[:new] + now[new + 1:] != before:
        raise uc.Fail(f"after Add New Favorite: {now}, before {before}")
    empty(u)
    u.events(["press:home", "press:joy_up", "press:joy_press"] + ["turn:joy:-1"] * 12 + ["turn:joy:1", "press:joy_right"]
             + ["turn:joy:-1"] * 16 + ["turn:joy:1"] * new, settle=1.5)
    got = everywhere(u)
    if [m for m, _ in got.values()] != [mine]:                                    # the list's marked favorite is what is loaded: only ours may go
        raise uc.Fail(f"favorite {new} loads {got}: nothing cleared, the new favorite is still there")
    loaded = near(next(iter(got.values()))[1], want)
    u.events(["press:action"], settle=1)
    uc.save_png(u.frame(), os.path.join(d, "favorite_clear.png"))
    u.events(["press:knob1"], settle=1)                                          # Clear Favorite (knob 2 is Clear All)
    u.events(["press:home"])
    after = names()
    print(f"  {'ok  ' if loaded else 'BAD '} loaded from favorite {new}: {got}")
    print(f"  {'ok  ' if after == before else 'BAD '} cleared: {len(before)} favorites before, {len(now)} with ours, {len(after)} now")
    return ([] if loaded else ["favorite's values"]) + ([] if after == before else ["favorites changed"])


def main(argv=None):
    what, d, *rest = argv or sys.argv[1:]
    os.makedirs(d, exist_ok=True)
    bad = []
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            c = u.current()
            left = {b[0] for b in uc.path_a(u.get_blob(), 0).values()}       # (a stopped run's own block may stand there)
            ours = (c["setlist"], c["preset"] % 128, c["name"]) == (7, 127, "New Preset") and left and all(m > 833 or m in (120, 125, 831, *range(381, 383), 518, 586, 587, 605) for m in left)
            if (c.get("raw") or {}).get("117") and not ours:
                raise uc.Fail("the preset that is on has unsaved edits: nothing was changed")
            try:
                if what in WHOLE:
                    bad = WHOLE[what](u, d)
                if what == "savedef":
                    bad = one_default([int(m) for m in rest])(u, d)
                if what == "pages":
                    bad = pages([int(m) for m in rest])(u, d)
                for model, twin in PAIRS.get(what, PAIRS["edits"][:2]):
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
                u.select(*((0, 0) if ours else (c["setlist"], c["preset"] % 128)))
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            u.close()
    print("FAIL " + "; ".join(bad) if bad else "PASS")
    return 1 if bad else 0


WHOLE = {"defaults": defaults, "add": add, "favorite": favorite, **{f"newdef-{w}": new_defaults(w) for w in ("save", "read", "clear")}}


if __name__ == "__main__":
    sys.exit(main())
