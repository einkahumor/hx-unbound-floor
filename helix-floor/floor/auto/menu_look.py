"""Pictures of the model list's folders: menu_look.py DIR RAIL TAB [TAB ...]  (RAIL: 3 Dynamics, 5 Modulation, 6 Delay, 9 Filter;
TAB: 0 Mono, 1 Stereo, 2 Legacy, 3 Sidechain). The scratch preset's edit buffer, nothing is chosen or saved. HX_LOOK=1: a build with
the new screens. Each folder's first and last page, DIR/menu_RAIL_TAB_first.png and _last.png. Stock lists only so far (DFK2)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402


def main(argv=None):
    d, rail, *tabs = argv or sys.argv[1:]
    uc.LOOK = os.environ.get("HX_LOOK") == "1"
    os.makedirs(d, exist_ok=True)
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        try:
            c = u.current()
            if (c.get("raw") or {}).get("117"):
                raise uc.Fail("the preset that is on has unsaved edits: nothing was changed")
            u.select(7, 127)
            u.settle(1)
            try:
                for tab in map(int, tabs):
                    for word, turns in (("first", ["turn:joy:-1"] * 16), ("last", ["turn:joy:1"] * 40)):
                        u.set_blob(uc.test_blob(u.get_blob()))
                        u.select_block(1)
                        u.events(uc.list_steps(int(rail), tab, ["press:joy_right"] + ["turn:joy:-1"] * 6 + ["turn:joy:1"] * tab
                                               + ["press:joy_right"], turns))
                        uc.save_png(u.frame(), os.path.join(d, f"menu_{rail}_{tab}_{word}.png"))
                        u.events(["press:home"])
            finally:
                u.select(c["setlist"], c["preset"])
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            u.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
