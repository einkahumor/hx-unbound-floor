#!/usr/bin/env python3
"""The Helix LT's Home button: the stock's way between its two home views, Edit (0) and Play (8), in our builds too. (On the
Floor and the Rack there is one home view, and Focus View takes the button.)

  models/build_model.py --run LT.hxf floor/test_lt_home.py LT.hxf BUILT.hxf .."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import UC_HOOK_CODE  # noqa: E402
from unicorn.arm_const import UC_ARM_REG_R0  # noqa: E402

import browse_emu as be  # noqa: E402
import test_browse_draw_chain as dc  # noqa: E402  (a rig that paints)

HOME, ACTION = 2, 5
POST = 0x2808B668                                   # the UI's event post


class Screen(dc.Screen):
    """Painted before Look A starts and after each key, as on the unit (a paint takes note of Focus View's setting:
    focus_emmc.s fe_focus)."""
    focus_on = False                                # (as after an install)

    def _boot_look_a(self):
        self.render()
        keys = []
        hook = self.mu.hook_add(UC_HOOK_CODE, lambda u, *_: keys.append(bytes(u.mem_read(u.reg_read(UC_ARM_REG_R0), 8))),
                                begin=POST, end=POST + 1)
        self.mu.ctl_flush_tb()
        super()._boot_look_a()
        self.mu.hook_del(hook)
        assert [k[:2] for k in keys] == [bytes((1, HOME))] * 4, keys
        self.home()                                 # its keys again, each with the change of view it asks for: the rig's
        for k in keys:                              # delay does not run the other tasks, Look A waits 0.7 s
            self.post(k[0], k[1], struct.unpack_from("<I", k, 4)[0])
            self.flush()

    def press(self, key):
        super().press(key)
        self.render()


def walk(path, focus=None):
    os.environ["LT_HOME_HXF"], dc.IMAGES["this"] = path, "LT_HOME_HXF"
    r = Screen("this", False)
    if focus is not None:
        r.setting("pictures.focus_view", focus)
        r.mu.mem_write(be.NOTICE_BUF, struct.pack("<I2BHI", 0, 9, 0x19, 0, 62) + bytes(16))
        r.call(be.FAN_OUT, be.NOTICE_BUF, count=80_000_000)
    r.render()
    seen = [r.state()["view"]]
    for key in (HOME, HOME, HOME, ACTION, HOME, HOME):
        r.press(key)
        seen.append(r.state()["view"])
    r.preset_list(0, 0)
    r.press(18)
    return seen + [r.state()["view"]]


if __name__ == "__main__":
    if os.environ.get("HELIX_MODEL") != "lt":
        sys.exit("only on the LT (models/build_model.py --run)")
    stock, *built = sys.argv[1:]
    want = walk(stock)
    assert set(want) == {0, 8}, want
    for path in built:
        got = walk(path)
        assert got == want, (path, got, want)
        assert set(walk(path, 1)) == {0}, "Focus View switched on takes the button"
    print(f"Home goes {want} on the stock and on {len(built)} builds: PASS")
