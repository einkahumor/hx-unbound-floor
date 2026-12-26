#!/usr/bin/env python3
"""Run floor/test_*.py that need only the stock file: on the Floor, then those that pass there on a model through its table.

  python run_tests.py FLOOR.hxf MODEL.hxf [part of a name ..]        -> one line a test that does not pass, and the count"""
import concurrent.futures
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = os.path.join(os.path.dirname(HERE), "floor")


def one(args):
    env = dict(os.environ, HX_FLOOR_HXF=args[0], PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable] + args[1], cwd=FLOOR, env=env, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return "too long"
    lines = (r.stderr.strip() or r.stdout.strip() or "?").splitlines()
    return None if not r.returncode else lines[-1][:170]


def main(floor, model, *parts):
    floor, model = os.path.abspath(floor), os.path.abspath(model)
    tests = [t for t in sorted(glob.glob(os.path.join(FLOOR, "test_*.py"))) if not parts or any(p in os.path.basename(t) for p in parts)]
    build = os.path.join(HERE, "build_model.py")
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() - 2) as pool:
        base = dict(zip(tests, pool.map(one, [(floor, [t, floor]) for t in tests])))
        good = [t for t in tests if base[t] is None]
        its = dict(zip(good, pool.map(one, [(model, [build, "--run", model, t, model]) for t in good])))
    for t in tests:
        if base[t] is not None and parts:
            print(f"(Floor) {os.path.basename(t)}: {base[t]}")
    for t in good:
        if its[t] is not None:
            print(f"{os.path.basename(t)}: {its[t]}")
    print(f"{len(tests)} tests, {len(good)} pass on the Floor here, {sum(v is None for v in its.values())} of those on the model")


if __name__ == "__main__":
    main(*sys.argv[1:])
