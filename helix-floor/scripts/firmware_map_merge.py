#!/usr/bin/env python3
"""Merge conflicts in the firmware map (docs/firmware_map.json, line_refs.json, FIRMWARE_MAP.md, FIRMWARE_MAP_UNKNOWNS.md), in the middle of a git merge.

  firmware_map_merge.py [REPO]   (REPO: the worktree in the middle of the merge; default this one)   the two JSON files entry by entry from git's three versions; in the .md files this branch's side of what is left
                               (their tables are written from the JSON afterwards); lists what really conflicts (this branch's is taken)

Then: firmware_map.py doc; refs --move; refs --update once the rest is checked by hand; check. The reference MD5s always conflict when both sides
changed a build: builder_references.py makes them again."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = "helix-floor/docs/"
real = []


def lineless(s):
    return re.sub(r"(\.\w+):[\d,\- ]+\d", r"\1:N", s) if isinstance(s, str) else s


def key(x):
    """What an entry of a list is known by; not its number in the list (stages: the script)."""
    if not isinstance(x, dict):
        return None
    if "partition" in x:
        return "entry", str(x["entry"])
    if "whose_floor" in x:
        return "build", f"{x['name']}|{x.get('md5')}|{x.get('date')}"
    if "script" in x:
        return "script", str(x["script"]) + "|" + str(x.get("entry_changed"))
    for k in ("id", "name", "mix"):
        if isinstance(x.get(k), str):
            return k, x[k]
    return None


def keyed(items):
    ks = [key(x) for x in items]
    return bool(ks) and None not in ks and len(set(ks)) == len(ks)


def merge(b, o, t, path=()):
    if o == t or t == b:
        return o
    if o == b:
        return t
    if isinstance(o, dict) and isinstance(t, dict) and (b is None or isinstance(b, dict)):
        b, out = b or {}, {}
        for k in [*o, *(k for k in t if k not in o)]:
            if k in o and k in t:
                out[k] = merge(b.get(k), o[k], t[k], (*path, k))
            else:
                x = o[k] if k in o else t[k]
                if k in b and x == b[k]:
                    continue                               # the other side took it out
                if k in b:
                    real.append(((*path, k), "changed on one side, gone on the other: kept"))
                out[k] = x
        return out
    if isinstance(o, list) and isinstance(t, list):
        bl = b if isinstance(b, list) else []
        if keyed(o) and keyed(t) and (not bl or keyed(bl)):
            B, O, T = ({key(x): x for x in v} for v in (bl, o, t))
            out = []
            for k, x in O.items():
                if k in T:
                    out.append(merge(B.get(k), x, T[k], (*path, k[1])))
                elif not (k in B and x == B[k]):
                    out.append(x)
            order = list(T)
            for i, k in enumerate(order):                  # new on the other side: after its neighbour there
                if k in O or (k in B and T[k] == B[k]):
                    continue
                have = [key(x) for x in out]
                before = next((p for p in reversed(order[:i]) if p in have), None)
                out.insert(have.index(before) + 1 if before else len(out), T[k])
            return out
        if [lineless(x) if isinstance(x, str) else x for x in o] == [lineless(x) if isinstance(x, str) else x for x in t]:
            return o
        real.append((path, b, o, t))
        return o
    if lineless(o) == lineless(t) or lineless(t) == lineless(b):
        return o
    if lineless(o) == lineless(b):
        return t
    real.append((path, b, o, t))
    return o


def main():
    os.chdir(sys.argv[1] if len(sys.argv) > 1 else ROOT)
    stage = lambda i, f: json.loads(subprocess.check_output(["git", "show", f":{i}:{DOCS}{f}"]))
    left = subprocess.check_output(["git", "diff", "--name-only", "--diff-filter=U"], text=True).split()
    for f in ("firmware_map.json", "line_refs.json"):
        if DOCS + f in left:
            m = merge(*(stage(i, f) for i in (1, 2, 3)))
            if "stages" in m:
                for n, x in enumerate(m["stages"]):        # their order is a running number
                    if "order" in x:
                        x["order"] = n
            with open(DOCS + f, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
            print("merged", f)
    for f in ("FIRMWARE_MAP.md", "FIRMWARE_MAP_UNKNOWNS.md"):
        if DOCS + f in left:
            t = open(DOCS + f, encoding="utf-8").read()
            t, n = re.subn(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", r"\1", t, flags=re.S)
            open(DOCS + f, "w", encoding="utf-8").write(t)
            print(f"{f}: this branch's side of {n} places")
    print(len(real), "real conflicts")
    for x in real:
        print(" *", json.dumps(x, ensure_ascii=False, default=str)[:400])


if __name__ == "__main__":
    main()
