#!/usr/bin/env python3
"""Build a mix with the new screens (L) and run floor/test_look_boot.py on it: the image's own reset code and the screens' boot code
in an emulator. With the prebuilt parts (m4/look_a.json), as a build has them, and no compiler.

  python look_test.py STOCK.hxf SPMNL [WORKDIR]                                   the Floor's
  python build_model.py --run MODEL.hxf look_test.py MODEL.hxf SPMNL [WORKDIR]    a model's, through its table"""
import hashlib
import json
import os
import runpy
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = os.path.join(os.path.dirname(HERE), "floor")
sys.path[:0] = [FLOOR, os.path.join(FLOOR, "auto"), os.path.join(FLOOR, "auto", "hx")]


def build(stock, mix, d):
    """-> (the image right before the new screens go in, the finished one), each with its .live.json."""
    base, out, run = os.path.join(d, "base.l6ia"), os.path.join(d, "built.hxf"), runpy.run_path

    def spy(path, *a, **k):
        if os.path.basename(path) == "stage_look.py":
            args = sys.argv[1:]
            shutil.copy(args[1], base)
            live = json.load(open(args[4]))
            live["hxf_md5"] = hashlib.md5(open(base, "rb").read()).hexdigest()
            json.dump(live, open(base + ".live.json", "w"))
        return run(path, *a, **k)
    runpy.run_path = spy
    os.environ["NAM_STAGE_DIR"] = os.path.join(d, "stages")
    sys.argv = [os.path.join(FLOOR, "build_floor2.py"), stock, "--mix", mix, "-o", out]
    with open(os.path.join(d, "build.log"), "w") as log:
        held, sys.stdout = sys.stdout, log
        try:
            run(sys.argv[0], run_name="__main__")
        finally:
            sys.stdout, runpy.run_path = held, run
    return base, out


def main(stock, mix, d):
    os.environ.update(BROWSE="0", METRONOME="0")                             # (they go in after the new screens)
    base, built = build(stock, mix, d)
    os.environ["HX_LIVE_JSON"] = base + ".live.json"
    import look_boot as lb
    import look_layout
    import stage_look
    lay, live = look_layout.of_build(base)
    parts = stage_look.prebuilt(int(live["dm_cfg"], 16), lay)
    lb.parts = lambda: parts["built"]
    lb.boot = lambda *a: (parts["boot"], parts["symbols"])
    lb.audio = lambda: (parts["m0"], parts["m0_symbols"])
    lb.reset = lambda: parts["reset"]
    sys.argv = [os.path.join(FLOOR, "test_look_boot.py"), base, built]
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    a = [os.path.abspath(sys.argv[1]), sys.argv[2]]
    if sys.argv[3:]:
        os.makedirs(sys.argv[3], exist_ok=True)
        main(*a, os.path.abspath(sys.argv[3]))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(*a, tmp)
