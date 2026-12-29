#!/usr/bin/env python3
"""Run floor/test_*.py on the Floor, then those that pass there on a model through its table (build_model.py --run).

  python run_tests.py FLOOR.hxf MODEL.hxf [MODEL.hxf] [--builds DIR] [part of a name ..]   -> one line a file that does not pass, and the
                                                                                   count (the Floor's side runs once for both)

A file with a main runs as a script, the others by pytest, where every test counts. --builds: tests that take a finished build get
DIR/<floor|lt|rack>_look.hxf (a mix with Look A and N, built with BROWSE=0) and _meter.hxf (one with the meter and Focus View, no
Look A), each with its .live.json beside it."""
import collections
import concurrent.futures
import glob
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = os.path.join(os.path.dirname(HERE), "floor")
BUILD = os.path.join(HERE, "build_model.py")
Got = collections.namedtuple("Got", "passed text")                           # passed: the names of the tests


def one(job):
    stock, test, model, builds = job
    name = "lt" if model and "_LT_" in os.path.basename(stock) else "rack" if model else "floor"
    temp = os.path.join(tempfile.gettempdir(), f"run_tests_{name}")          # (tests keep compiled code there, by their sources alone)
    os.makedirs(temp, exist_ok=True)
    env = dict(os.environ, HX_FLOOR_HXF=stock, PYTHONDONTWRITEBYTECODE="1", TMPDIR=temp, TEMP=temp, TMP=temp)
    for var, kind in (("BROWSE_IMAGE_HXF", "look"), ("BROWSE_METER_HXF", "meter")):
        path = os.path.join(builds or "", f"{name}_{kind}.hxf")
        if builds and os.path.exists(path):
            env[var] = path
    text = open(test, encoding="utf-8").read()
    script = "__main__" in text and "pytest.main(" not in text                # (that main would load the file again, past the model's table)
    how = [test, stock] if script else ["pytest", "-q", "--tb=line", "-rp", test]
    argv = [BUILD, "--run", stock] + how if model else how if script else ["-m"] + how
    try:
        r = subprocess.run([sys.executable] + argv, cwd=FLOOR, env=env, capture_output=True, text=True, timeout=3000)
    except subprocess.TimeoutExpired:
        return Got(set(), "too long")
    lines = [x for x in (r.stdout + "\n" + r.stderr).strip().splitlines() if x.strip()] or ["?"]
    if script:
        return Got(set() if r.returncode else {"main"}, lines[-1][:170])
    done = set(re.findall(r"^PASSED \S*?::(.*)$", r.stdout, re.M))
    tail = next((x for x in reversed(lines) if re.search(r"\d (passed|failed|error|skipped)", x)), lines[-1])
    return Got(done, tail[:80])


def main(floor, *parts):
    models = [os.path.abspath(p) for p in parts if p.endswith(".hxf")]
    floor, parts, builds = os.path.abspath(floor), [p for p in parts if not p.endswith(".hxf")], None
    if "--builds" in parts:
        k = parts.index("--builds")
        builds = os.path.abspath(parts[k + 1])
        del parts[k:k + 2]
    tests = [t for t in sorted(glob.glob(os.path.join(FLOOR, "test_*.py"))) if not parts or any(p in os.path.basename(t) for p in parts)]
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() - 2) as pool:
        base = dict(zip(tests, pool.map(one, [(floor, t, False, builds) for t in tests])))
        good = [t for t in tests if base[t].passed]
        done = [dict(zip(good, pool.map(one, [(model, t, True, builds) for t in good]))) for model in models]
    for t in tests:
        if t not in good and parts:
            print(f"(Floor) {os.path.basename(t)}: {base[t].text}")
    for model, its in zip(models, done):
        print(f"== {os.path.basename(model)}")
        report(tests, good, base, its)


def report(tests, good, base, its):
    same = [t for t in good if base[t].passed <= its[t].passed]
    for t in good:
        if t not in same:
            print(f"{os.path.basename(t)}: {len(base[t].passed & its[t].passed)} of {len(base[t].passed)}; {its[t].text}")
            for x in sorted(base[t].passed - its[t].passed)[:60] if base[t].passed != {"main"} else ():
                print(f"    {x[:150]}")
    print(f"{len(tests)} files; {len(good)} run on the Floor here, {len(same)} of those do as well on the model; single tests: Floor "
          f"{sum(len(base[t].passed) for t in good)}, model {sum(len(base[t].passed & its[t].passed) for t in good)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
