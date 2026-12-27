"""Do the key blocks' values survive a save, a reload and a power cycle? Uses the scratch preset (the last of the last setlist,
32D, which must be empty and called "New Preset") and SAVES to it; `restore` puts the empty preset back.

  saved_key_check.py save DIR       keeps the empty preset in DIR, saves four blocks with Key, cuts and a note value as "KEY TEST",
                                    loads another preset and this one again, and compares
  (switch the Floor off and on)
  saved_key_check.py read DIR       loads it again and compares
  saved_key_check.py restore DIR    writes the empty preset back under its old name, and compares

The save is HX Edit's own (editor command 71). Key Listen is turned On on the screen before the save: it must read Off
after a reload. Made for ODT1 (2026-12-25); HX_SAVED=dfk / hdf / sdk: DFK2's / HDF1's / SDK1's / num: NUM1's blocks instead. Exit: 0 as saved, 1 not, 2 stopped."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

SETLIST, PRESET, EMPTY, NAME = 7, 127, "New Preset", "KEY TEST"
# slot on path 1: (preset id, {parameter: value}); Key by its index in the 14-item list: 11 = USB 3-4, 1 = Guitar, 6 = Return 3
BLOCKS = {1: (uc.no(431), {0: 0.25, 11: 11, 12: 200.0, 13: 5000.0, 15: True, 16: 9}),     # Ducked Delay Key, Time = 1/8
          2: (uc.no(428), {0: 0.7, 4: 1, 5: 150.0, 6: 4000.0}),                         # Ampeg Opto Comp Key
          3: (586, {0: 12.0, 6: 6, 7: 100.0, 8: 8000.0}),                        # Transient Shaper Key
          4: (382, {5: 11, 6: 300.0, 7: 3000.0})}                                # Hard Gate Key
if os.environ.get("HX_SAVED") == "dfk":                                          # DFK2's
    BLOCKS = {1: (uc.no(453), {1: 1, 13: 11, 14: 200.0, 15: 5000.0, 17: 9, 18: True}),   # Dynamix Flanger Key, Envelope, Speed = 1/8
              2: (587, {0: 12.0, 6: 6, 7: 100.0, 8: 8000.0}),                    # Transient Shaper Key Stereo
              4: BLOCKS[4]}
if os.environ.get("HX_SAVED") == "sdk":                                          # SDK1's: the stereo Adriatic Swell Key, Time = 1/8
    BLOCKS = {1: (uc.no(456), {13: 11, 14: 200.0, 15: 5000.0, 17: 9, 18: True}), 2: (uc.no(457), {11: 1, 12: 150.0, 13: 4000.0}), 4: BLOCKS[4]}
if os.environ.get("HX_SAVED") == "num":                                          # NUM1's: LA Studio Comp Key on 834 and 835
    BLOCKS = {1: (834, {0: 0.7, 1: 0.4, 6: 11, 7: 200.0, 8: 5000.0}), 2: (835, {0: 0.3, 1: 0.6, 6: 1, 7: 150.0, 8: 4000.0}),
              4: BLOCKS[4]}
if os.environ.get("HX_SAVED") == "num3":                                         # NUM3's: 837, 858, 838
    BLOCKS = {1: (uc.no(436), {7: 11, 8: 200.0, 9: 5000.0}), 2: (uc.no(431), {0: 0.25, 11: 11, 12: 200.0}),
              3: (uc.no(449), {7: 1, 8: 150.0, 9: 4000.0}), 4: BLOCKS[4]}
if os.environ.get("HX_SAVED") == "hdf":                                          # HDF1's: Gate Range on Extended, stock block
    BLOCKS = {1: (583, {3: 1.0, 4: True}), 2: (uc.no(431), {0: 0.25, 11: 11, 12: 200.0}), 3: (uc.no(453), {1: 1, 13: 11, 14: 200.0}), 4: BLOCKS[4]}


def blocks(u):
    return {s: b for s, b in uc.path_a(u.get_blob(), 0).items()}


def same(got, want):
    bad = []
    for s, (pid, _, params) in want.items():
        g = got.get(s)
        if g is None or g[0] != pid or len(g[2]) != len(params) or any(abs(float(a) - float(b)) > 1e-3 for a, b in zip(g[2], params)):
            bad.append(f"slot {s}: {g}, saved {pid} {params}")
    return bad + [f"slot {s} should be empty: {got[s]}" for s in got if s not in want]


def load(u):
    u.select(0, 0)
    u.settle(1)
    u.select(SETLIST, PRESET)
    u.settle(1)
    c = u.current()
    if (c["setlist"], c["preset"]) != (SETLIST, PRESET):
        raise uc.Fail(f"loaded {c['setlist']}/{c['preset']}, not the scratch preset")
    return c["name"]


def save(u, name):
    u.request(71, {107: SETLIST, 108: PRESET, 109: name + "\0"}, timeout=15)
    u.settle(2)


def main(argv=None):
    import json

    import control_check as cc
    import hx_ctl
    what, d = argv or sys.argv[1:]
    empty, saved = os.path.join(d, "scratch-empty.preset"), os.path.join(d, "saved.json")
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            if (u.current().get("raw") or {}).get("117"):
                raise uc.Fail("the preset that is on has unsaved edits: nothing was changed")
            name = load(u)
            if what == "save":
                if name != EMPTY or blocks(u):
                    raise uc.Fail(f"the scratch preset is not empty: {name} {blocks(u)} (nothing was changed)")
                os.makedirs(d, exist_ok=True)
                with open(empty, "xb") as f:
                    f.write(u.get_blob())
                rig = cc.Rig(u)
                for s, (pid, _) in BLOCKS.items():
                    u.add_block(uc.wire_slot(0, s - 1), pid)
                blob = u.get_blob()
                magic, sec = hx_ctl.decode_preset(blob)
                for s, (_, knobs) in BLOCKS.items():
                    for k, v in knobs.items():
                        sec[0][22][uc.PATH_A[s - 1]][20][11][4][k] = v
                u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
                want = blocks(u)
                bad = [f"slot {s}: {k} reads {want[s - 1][2][k]}, set {v}" for s, (_, knobs) in BLOCKS.items() for k, v in knobs.items()
                       if abs(float(want[s - 1][2][k]) - float(v)) > 1e-3]
                if bad:
                    raise uc.Fail("; ".join(bad))
                u.select_block(uc.wire_slot(0, 3))
                rig.send("press:page_right", "turn:knob3:4")                # the hard gate's Key Listen On
                uc.save_png(u.frame(), os.path.join(d, "1-listen-on.png"))
                save(u, NAME)
                json.dump({str(s): b for s, b in want.items()}, open(saved, "w"))
                name = load(u)
            if what in ("save", "read"):
                want = {int(s): b for s, b in json.load(open(saved)).items()}
                bad = same(blocks(u), want) + ([] if name == NAME else [f"the name reads {name}"])
                u.select_block(uc.wire_slot(0, 3))
                cc.Rig(u).send("press:page_right")
                u.settle(0.5)
                uc.save_png(u.frame(), os.path.join(d, f"2-listen-after-{what}.png"))
                print("\n".join(["FAIL"] + bad) if bad else f"PASS  {len(want)} blocks read as saved: " + "; ".join(
                    f"{b[0]} {[round(float(x), 3) for x in b[2]]}" for b in want.values()))
                u.select(0, 0)
                return 1 if bad else 0
            if what == "restore":
                blob = open(empty, "rb").read()
                u.set_blob(blob)
                save(u, EMPTY)
                name = load(u)
                left = blocks(u)
                ok = name == EMPTY and not left
                print(f"{'PASS' if ok else 'FAIL'}  the scratch preset: {name!r}, {left or 'empty'}")
                u.select(0, 0)
                return 0 if ok else 1
            raise uc.Fail(f"what is {what!r}? save, read or restore")
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            u.close()


if __name__ == "__main__":
    sys.exit(main())
