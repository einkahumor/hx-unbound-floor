"""A model's saved user default on the Floor: read it, and delete it with the Floor's own Factory Default (Action menu, page 2,
knob 1). Stock 3.80.0's code for that press: 0x280b0570 (refused if no default is saved), 0x28127180 writes the empty record over the
model's; it never looks at how many values were saved, so a default from an old build goes too. Needs a build with
NAM_SCREEN_MIRROR=1 (the keys over USB).

  user_default.py read MODEL ...                 the record, or "none" (editor command 109, read only)
  user_default.py look MODEL PARAMS DIR          the block with PARAMS (comma list, the current firmware's count) in the scratch
                                                 preset's edit buffer (32D, not saved), the Action menu's page 2 on DIR/look.png
  user_default.py delete MODEL PARAMS DIR        the same, then the press; the record is kept in DIR/record.txt first, read again after,
                                                 and the block is added over USB as a last check

Made for the stock Hard Gate (122): its default of 9 values, from a nam-lite build, made the Floor refuse to add the block (error
-3, 2026-12-25). Exit: 0 done, 1 not, 2 stopped."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

SETLIST, PRESET, EMPTY = 7, 127, "New Preset"


def read(model):
    """The saved default as Fretwire prints it, or "none". The unit must not be open here."""
    r = subprocess.run([uc.FRETWIRE, "probe-browse", "--op", "109", "--set", f"64={model}", "--set", "106=false"],
                       capture_output=True, text=True, timeout=40)
    got = [ln.split("reply:", 1)[1].strip() for ln in (r.stdout + r.stderr).splitlines() if "reply:" in ln]
    if len(got) != 1:
        raise uc.Fail(f"command 109 gave no single reply (exit {r.returncode})")
    return "none" if got[0] == "nil" else got[0]


def block(u, model, params):
    """The scratch preset with only this block, selected. Written into the edit buffer: adding it is what the Floor may refuse."""
    import hx_ctl
    u.select(SETLIST, PRESET)
    u.settle(1)
    c = u.current()
    if (c["setlist"], c["preset"], c["name"]) != (SETLIST, PRESET, EMPTY):
        raise uc.Fail(f"not the empty scratch preset: {c['setlist']}/{c['preset']} {c['name']}")
    blob = uc.test_blob(u.get_blob())
    magic, sec = hx_ctl.decode_preset(blob)
    hx_ctl.set_model(sec, 0, 0, model, params=params, kind=uc.HGK_KIND)
    u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
    got = uc.path_a(u.get_blob(), 0)
    if set(got) != {0} or got[0][0] != model or len(got[0][2]) != len(params):
        raise uc.Fail(f"the scratch preset reads {got}")
    u.select_block(0)
    u.settle(0.3)
    u.select_block(uc.wire_slot(0, 0))
    u.settle(0.5)


def main(argv=None):
    what, *rest = argv or sys.argv[1:]
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        if what == "read":
            for m in rest:
                print(m, read(int(m)))
            return 0
        model, params, d = int(rest[0]), [float(x) for x in rest[1].split(",")], rest[2]
        os.makedirs(d, exist_ok=True)
        before = read(model)
        print("before:", before)
        if what == "delete":
            if before == "none":
                print("nothing to delete")
                return 0
            with open(os.path.join(d, "record.txt"), "x") as f:
                f.write(f"model {model}: {before}\n")
        u = uc.Unit()
        try:
            c = u.current()
            if (c.get("raw") or {}).get("117"):
                raise uc.Fail("the preset that is on has unsaved edits: nothing was changed")
            try:
                block(u, model, params)
                u.events(["press:action", "press:page_right"])
                uc.save_png(u.frame(), os.path.join(d, "look.png"))
                if what == "delete":
                    u.events(["press:knob1"], settle=0.3)
                    uc.save_png(u.frame(), os.path.join(d, "pressed.png"))
                    u.settle(1.5)
                u.events(["press:home"])
            finally:
                u.select(c["setlist"], c["preset"])
        finally:
            u.close()
        if what != "delete":
            return 0
        after = read(model)
        print("after:", after)
        u = uc.Unit()
        try:
            u.select(SETLIST, PRESET)
            u.settle(1)
            u.set_blob(uc.test_blob(u.get_blob()))
            u.add_block(uc.wire_slot(0, 0), model)
            print("added over USB:", uc.path_a(u.get_blob(), 0))
        finally:
            u.select(c["setlist"], c["preset"])
            u.close()
        return 0 if after == "none" else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (uc.Fail, RuntimeError, subprocess.TimeoutExpired) as e:
        print("STOPPED:", e)
        sys.exit(2)
