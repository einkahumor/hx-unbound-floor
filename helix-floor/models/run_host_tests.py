#!/usr/bin/env python3
"""Run files of tests/ on a model's program (run_tests.py does floor/test_*.py): build_model.py --run, with the stock addresses that only
those files name looked up here by relink.py, so that the model's table keeps to what a build needs.

  python run_host_tests.py FLOOR.hxf MODEL.hxf [pytest options] tests/test_x.py ..

For the block numbers above 832 (all of the page's letter B), with two finished builds of the model that differ in one switch:
  HX_MORE_IDS_PAIR=<without NAM_KEY_NEW_IDS, _DEFAULTS, _IDS_ALL>:<with them>  tests/test_floor_more_ids.py
  HX_KEY_DEFAULTS_PAIR=<without NAM_KEY_NEW_DEFAULTS>:<with it>                tests/test_floor_key_defaults.py
and NAM_KEY_NEW_IDS, NAM_KEY_NEW_DEFAULTS, NAM_KEY_NEW_IDS_ALL = 1 in the environment. On the LT test_the_code_without_firmware
fails by its own doing: it starts a second Python, which has no table."""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "floor")]
import build_model as bm  # noqa: E402
import relink  # noqa: E402


def main(floor, model, *args):
    places, init = relink.Map(floor, model), bm.Table.__init__
    files = [a.split("::")[0] for a in args if a.split("::")[0].endswith(".py")]
    files += [os.path.join(bm.TOP, "tests", "test_floor_more_ids.py")]                         # (the defaults' tests import it)

    def with_theirs(self, name):
        init(self, name)
        for f in files:
            for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
                v = n.value if isinstance(n, ast.Constant) else None
                if type(v) is not int or not bm.is_addr(v) or v in self.at or v in self.kept:
                    continue
                if bm.AUDIO[0] <= v < bm.AUDIO[1]:                                             # the emulator's scratch memory
                    self.kept.add(v)
                    continue
                to = places(v) or places(v ^ 1)
                assert to, f"{os.path.basename(f)}: no place for {v:#x} on the {name}"
                self.at[v] = to.at
    bm.Table.__init__ = with_theirs
    for k, m in list(sys.modules.items()):                                                     # (relink's imports have the Floor's numbers)
        if bm.ours(str(getattr(m, "__file__", "") or "")):
            del sys.modules[k]
    bm.main(["--run", model, "pytest", *args])


if __name__ == "__main__":
    main(*sys.argv[1:])
