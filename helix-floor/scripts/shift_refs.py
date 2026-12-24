#!/usr/bin/env python3
"""Move the docs' file:line references along with the lines they name, after the cited files changed.

    shift_refs.py BASE            (BASE: a commit where `firmware_map.py check` passed, for example origin/main)

A reference whose lines read as recorded in line_refs.json is left alone. For the others the cited file at BASE is
compared with the file now, and the reference gets the lines its first and last line moved to. A cited line that was
itself changed or removed is listed: read those by hand. Then run `firmware_map.py refs --update`."""
import difflib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import firmware_map as fm  # noqa: E402


def line_map(old, new):
    """{line number in old: line number in new} for the lines that are in both."""
    out = {}
    for a, b, n in difflib.SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks():
        out.update({a + i + 1: b + i + 1 for i in range(n)})
    return out


def main(base):
    record = json.load(open(fm.REFS, encoding="utf-8"))["cites"]
    files, cache, maps, byhand, moved = fm.repo_files(), {}, {}, [], 0

    def old_lines(rel):
        r = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=fm.ROOT, capture_output=True)
        return r.stdout.decode("utf-8", "replace").replace("\r\n", "\n").split("\n") if r.returncode == 0 else None

    for doc, text in fm.ref_sources().items():
        def one(mo, doc=doc):
            nonlocal moved
            path = mo["path"]
            hit = [f for f in files if f == path or f.endswith("/" + path)]
            hit = [path] if path in hit else hit
            if len(hit) != 1:
                return mo[0]
            rel, parts = hit[0], []
            now = fm.ref_lines(fm.ROOT, rel, cache)
            for part in re.split(r"(,\s*)", mo["lines"]):
                if not part[:1].isdigit():
                    parts.append(part)
                    continue
                a, _, b = part.partition("-")
                a, b = int(a), int(b or a)
                want = record.get(f"{rel}:{a}" if a == b else f"{rel}:{a}-{b}")
                if want is None or (b <= len(now) and fm.ref_print(now, a, b)[0] == want[0]):
                    parts.append(part)
                    continue
                if rel not in maps:
                    old = old_lines(rel)
                    maps[rel] = line_map(old, now) if old else {}
                na, nb = maps[rel].get(a), maps[rel].get(b)
                if na is None or nb is None:
                    byhand.append(f"{doc}: {rel}:{part} ({want[1]})")
                    parts.append(part)
                    continue
                moved += 1
                new = f"{na}" if a == b else f"{na}-{nb}"
                if fm.ref_print(now, na, nb)[0] != want[0]:
                    byhand.append(f"{doc}: {rel}:{part} -> {new}, the lines between changed ({want[1]})")
                parts.append(new)
            return f"{path}:{''.join(parts)}"

        got = fm.CITE_RE.sub(one, text)
        if got != text:
            with open(os.path.join(fm.ROOT, doc), "w", encoding="utf-8", newline="\n") as f:
                f.write(got)
    print(f"{moved} references moved; {len(byhand)} to read by hand")
    for x in byhand:
        print("  " + x)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
