#!/usr/bin/env python3
"""Does every choice on the builder page fit beside what is in every build (the sidechain blocks, SC Listen Output, Headphones Monitor)?
Builds each combination of the page's options once and throws the file away: a mix that doesn't fit stops its build.

  standard_mixes.py STOCK.hxf [--model LT.hxf | --model RACK.hxf] [-n 4] [--list]      about 4 s a mix on 4 cores

The boot screen, the stock fixes and the pedal over USB are in every one (they only add); without them a build has more room. Exit 1: some failed."""
import argparse
import concurrent.futures as cf
import itertools
import os
import subprocess
import sys
import tempfile

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(TOP, "helix-floor", "floor"))


def mixes(kind):
    """kind: Floor, LT or Rack (what the page offers there: data-models in floor-web/index.html)."""
    import build_floor2 as B
    out = []
    for p, m, n, l, st, i, v in itertools.product(("", "P"), ("", "M", "D", "W"), ("", "N"), ("", "L"), ("", "C", "F"), ("", "I"), ("", "V")):
        if (l or v) and m != "M" or st == "F" and p or kind != "Floor" and st or kind == "Rack" and (l or v):
            continue
        mix = "S" + p + m + n + l + st + i + v + "UKBO" + ("" if kind == "LT" else "H") + "5"
        if not B.needs_store(mix):
            out.append(B.mix_check(mix))
    return out


def build(a):
    script, stock, mix = a
    with tempfile.TemporaryDirectory() as d:
        env = dict({k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, NAM_STAGE_DIR=os.path.join(d, "st"), PYTHONUTF8="1")
        r = subprocess.run([sys.executable, script, stock, "--mix", mix, "-o", os.path.join(d, "out.hxf")], env=env, capture_output=True, text=True, cwd=d)
        lines = [x for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()]
        return mix, r.returncode, lines[-1][:300] if lines else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stock")
    ap.add_argument("--model")
    ap.add_argument("-n", type=int, default=4)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    kind = "Floor" if not a.model else "LT" if "LT" in os.path.basename(a.model) else "Rack"
    todo = mixes(kind)
    if a.list:
        print(*todo, sep="\n")
        return 0
    script = os.path.join(TOP, "helix-floor", *(("floor", "build_floor2.py") if kind == "Floor" else ("models", "build_model.py")))
    bad = 0
    with cf.ThreadPoolExecutor(a.n) as ex:
        for mix, rc, last in ex.map(build, [(script, os.path.abspath(a.model or a.stock), m) for m in todo]):
            if rc:
                bad += 1
                print(f"FAIL {mix}: {last}", flush=True)
    print(f"{kind}: {len(todo) - bad} of {len(todo)} mixes build")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
