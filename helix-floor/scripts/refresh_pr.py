#!/usr/bin/env python3
"""Merge upstream's main into a branch of ours that is open as a PR, and put its firmware map and reference builds right. Commits nothing.

  refresh_pr.py WORKTREE STOCK.hxf [--upstream upstream/main]     (the worktree clean, its remote fetched)

1. git merge --no-commit; the builder page's worker: upstream's side of the reference table (step 3 makes it again)
2. the firmware map: the JSON entry by entry (firmware_map_merge.py), the text hunk by hunk; every file:line reference is carried from the side
   its line comes from to where those lines are now. What really conflicts is listed, and any other file is left to be merged by hand
3. with no conflict left: the reference builds (builder_references.py), "tested" marks only where the file is still that one, the map's measures

Then by hand: the listed conflicts, the paragraph on tested builds in FIRMWARE_MAP_UNKNOWNS.md, the tests, the commit. After a conflict was
merged by hand: refresh_pr.py WORKTREE STOCK.hxf --rest   (step 3 alone)"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS, WORKER = "helix-floor/docs/", "floor-web/floor-worker.js"
MAP = ("firmware_map.json", "line_refs.json", "FIRMWARE_MAP.md", "FIRMWARE_MAP_UNKNOWNS.md")
CITE = re.compile(r"((?:[\w.-]+/)*[\w.-]+\.(?:py|c|s|js|json|md|h|html|txt)):(\d+)(?:-(\d+))?((?:,\d+(?:-\d+)?)*)")


def git(*a, check=True):
    p = subprocess.run(["git", *a], capture_output=True, text=True)
    if check and p.returncode:
        raise SystemExit(f"git {' '.join(a)}: {p.stderr}")
    return p.stdout if p.returncode == 0 else None


def lineless(s):
    return CITE.sub(lambda m: m.group(1) + ":N", s)


class Refs:
    """Carries a file:line reference from a side's version of the file to the working tree's."""

    def __init__(self, sides):
        self.sides, self.files, self.maps, self.odd = sides, sorted(set(git("ls-files").split())), {}, []

    def full(self, f):
        if f in self.files:
            return f
        c = [x for x in self.files if x.endswith("/" + f)]
        return c[0] if len(c) == 1 else None

    def lines(self, side, f):
        k = side, f
        if k not in self.maps:
            t = open(f, encoding="utf-8", errors="replace").read() if side == "." else git("show", f"{side}:{f}", check=False)
            self.maps[k] = None if t is None else t.splitlines()
        return self.maps[k]

    def table(self, side, f):
        """old line number -> new one, for the lines both versions have."""
        k = side, f, "table"
        if k not in self.maps:
            a, b, out = self.lines(side, f), self.lines(".", f), {}
            for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
                out.update({i + x + 1: j + x + 1 for x in range(n)})
            self.maps[k] = out
        return self.maps[k]

    def one(self, side, m, where):
        f = self.full(m.group(1))
        if not f or f in (DOCS + x for x in MAP) or not self.lines(side, f) or not os.path.exists(f):
            return m.group(0)
        if self.lines(side, f) == self.lines(".", f):
            return m.group(0)
        t = self.table(side, f)

        def span(x):
            a, _, b = x.partition("-")
            na, nb = t.get(int(a)), t.get(int(b or a))
            if na is None or nb is None:                       # an end of the range was changed: by its distance to the nearest line kept
                near = lambda n: next(((t[n + d] - d) for k in range(1, 40) for d in (-k, k) if n + d in t), None)
                na, nb = na or near(int(a)), nb or near(int(b or a))
                self.odd.append(f"{where}: {f}:{x} -> {na}-{nb}: the lines themselves changed, look at them")
            return f"{na}-{nb}" if b else str(na)
        out = [span(m.group(2) + ("-" + m.group(3) if m.group(3) else ""))] + [span(x) for x in m.group(4).split(",") if x]
        return m.group(1) + ":" + ",".join(out)

    def carry(self, name):
        """Every reference in one of the map's files."""
        have = {s: set((git("show", f"{s}:{DOCS}{name}", check=False) or "").splitlines()) for s in self.sides}
        out, n = [], 0
        for i, l in enumerate(open(DOCS + name, encoding="utf-8").read().splitlines(), 1):
            if CITE.search(l):
                bare = l.rstrip(",")
                side = next((s for s in self.sides if l in have[s] or bare in have[s] or bare + "," in have[s]), None)
                if side is None:
                    self.odd.append(f"{name}:{i}: on neither side as it stands, references not moved: {l.strip()[:120]}")
                else:
                    new = CITE.sub(lambda m: self.one(side, m, f"{name}:{i}"), l)
                    n += new != l
                    l = new
            out.append(l)
        open(DOCS + name, "w", encoding="utf-8").write("\n".join(out) + "\n")
        print(f"{name}: references carried in {n} lines")


def text(name, real):
    """A Markdown file of the map: the side that changed more than line numbers; tables are written again from the JSON."""
    S = {i: git("show", f":{i}:{DOCS}{name}") for i in (1, 2, 3)}
    tmp = []
    for i in (2, 1, 3):
        p = os.path.join(git("rev-parse", "--absolute-git-dir").strip(), f"refresh_{i}")
        open(p, "w", encoding="utf-8").write(S[i])
        tmp.append(p)
    t = subprocess.run(["git", "merge-file", "-p", "--diff3", *tmp], capture_output=True, text=True).stdout
    for p in tmp:
        os.unlink(p)

    def pick(m):
        o, b, u = m.groups()
        if lineless(o) == lineless(b):
            return u
        if lineless(u) == lineless(b) or all(l.startswith("|") for l in (o + u).splitlines()):
            return o
        real.append(f"{name}: OURS\n{o}  BASE\n{b}  UPSTREAM\n{u}")
        return u
    t = re.sub(r"<<<<<<< [^\n]*\n(.*?)\|\|\|\|\|\|\| [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", pick, t, flags=re.S)
    open(DOCS + name, "w", encoding="utf-8").write(t)


def unmerged():
    return git("diff", "--name-only", "--diff-filter=U").split()


def rest(stock):
    run = lambda *a: subprocess.run([sys.executable, *a], check=True)
    fm = "helix-floor/scripts/firmware_map.py"
    run("helix-floor/scripts/builder_references.py", stock)
    t = open(WORKER, encoding="utf-8").read()
    ref = dict(re.findall(r'"(\w*)": "([0-9a-f]{32})"', re.search(r"var REFERENCE = \{(.*?)\n\};", t, re.S).group(1)))
    m = re.search(r"var TESTED = \{[^\n]*\n(.*?)\};", t, re.S)
    keep = [l for l in m.group(1).splitlines() if (x := re.search(r'"(\w*)": "([0-9a-f]{32})"', l)) and ref.get(x.group(1)) == x.group(2)]
    gone = len(m.group(1).splitlines()) - len(keep)
    if gone:
        last = t[:m.end(1)].count("\n")                        # the page's lines after the list move up: so do the references to them
        t = t[:m.start(1)] + "".join(l + "\n" for l in keep) + t[m.end(1):]
        open(WORKER, "w", encoding="utf-8").write(t)
        up = lambda x: re.sub(r"\d+", lambda n: str(int(n[0]) - gone * (int(n[0]) > last)), x)
        for f in ("firmware_map.json", "FIRMWARE_MAP.md", "FIRMWARE_MAP_UNKNOWNS.md"):
            d = open(DOCS + f, encoding="utf-8").read()
            d = re.sub(r"(floor-worker\.js:)([\d,-]*\d)", lambda x: x[1] + up(x[2]), d)
            open(DOCS + f, "w", encoding="utf-8").write(d)
    print(f"tested marks: {len(keep)} stay, {gone} gone")
    if gone:
        run("helix-floor/scripts/builder_references.py", stock)
    run(fm, "measure", stock, "--update")
    run(fm, "doc")
    run(fm, "refs", "--update")
    run(fm, "check")
    run(fm, "stock", stock)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("worktree")
    ap.add_argument("stock")
    ap.add_argument("--upstream", default="upstream/main")
    ap.add_argument("--rest", action="store_true")
    a = ap.parse_args()
    a.stock = os.path.abspath(a.stock)
    os.chdir(a.worktree)
    if a.rest:
        return rest(a.stock)
    if git("status", "--porcelain").strip():
        raise SystemExit("the worktree is not clean")
    subprocess.run(["git", "merge", "--no-commit", "--no-ff", a.upstream], capture_output=True)
    left, real = unmerged(), []
    print("in conflict:", *left, sep="\n  ")
    if WORKER in left:
        t = open(WORKER, encoding="utf-8").read()

        def pick(m):
            if re.search(r"[0-9a-f]{32}", m.group(1) + m.group(2)) is None:
                real.append(f"{WORKER}: OURS\n{m.group(1)}  UPSTREAM\n{m.group(2)}")
            return m.group(2)
        t = re.sub(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", pick, t, flags=re.S)
        open(WORKER, "w", encoding="utf-8").write(t)
    subprocess.run([sys.executable, os.path.join(HERE, "firmware_map_merge.py"), os.getcwd()], check=True)
    for f in ("FIRMWARE_MAP.md", "FIRMWARE_MAP_UNKNOWNS.md"):
        if DOCS + f in left:
            text(f, real)
    refs = Refs(["HEAD", a.upstream])
    for f in ("firmware_map.json", "FIRMWARE_MAP.md", "FIRMWARE_MAP_UNKNOWNS.md"):
        refs.carry(f)
    subprocess.run([sys.executable, "helix-floor/scripts/firmware_map.py", "doc"], check=True)
    others = [f for f in left if f != WORKER and f not in (DOCS + x for x in MAP)]
    print(f"\n{len(refs.odd)} references to look at", *refs.odd, sep="\n * ")
    print(f"\n{len(real)} texts changed on both sides (upstream's is in)", *real, sep="\n * ")
    print("\nto merge by hand:", *(others or ["nothing"]))
    if not others:
        rest(a.stock)


if __name__ == "__main__":
    main()
