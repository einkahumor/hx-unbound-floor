"""Emulator: does the model list show a category's subcategories while the joystick is still on the category?

  python category_scroll.py stock | look-0 | look-1 | default-1        (look-0: Look A with Model List View: List)

HX_FLOOR_HXF: the stock file; for the others BROWSE_IMAGE_HXF, a build with Look A, and BROWSE_METER_HXF, one without
(look_interface_emu.py). Prints the cursor (column, category, type, model) and how many pixels are lit in the
subcategories' and the models' columns.

2026-12-28: stock 3.80.0 leaves both columns empty until the joystick is pressed or moved right, with waiting and after a turn
of every knob too; so does Look A's List view. Look A's Grid shows the subcategories at once."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import look_interface_emu as lie  # noqa: E402
import test_browse_copy as copy_  # noqa: E402

VIEW, LEFT, PRESS, JOYSTICK = 0x28188EB8, 10, 19, 7


def lit(frame):
    p = struct.unpack("<384000H", bytes(frame)[:768000])
    return tuple(sum(p[y * 800 + x] != 0 for y in range(20, 340) for x in range(*columns)) for columns in ((255, 455), (475, 790)))


def main(which):
    if which == "stock":
        v = copy_.Screen("stock", False)
        done = lambda: [v.render() for _ in range(3)][-1]
    else:
        kind, grid = which.split("-")
        v = lie.rig(kind, int(grid))
        done = v.done
    say = lambda what: print(f"{which:10} {what:22}", tuple(v.byte(VIEW + o) for o in (0x43, 0x4F, 0x51, 0x54)), lit(done()), flush=True)
    v.picker(1, (2, 0, 1))
    say("open")
    v.press(LEFT)
    v.press(LEFT)
    say("on the categories")
    v.knob(JOYSTICK, 1)
    say("turned to the next")
    v.tick(450)
    say("4.5 s later")
    for k in range(1, 7):
        v.knob(k, 1)
    say("knobs 1 to 6 turned")
    v.press(PRESS)
    say("joystick pressed")


if __name__ == "__main__":
    main(sys.argv[1])
