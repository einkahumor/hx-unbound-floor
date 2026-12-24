#!/bin/bash
# build_snapshot.sh <commit> <MIX:NAME[:TAG]> ...: build Floor mixes from a git snapshot of <commit> (the worktree can
# change meanwhile), up to 4 at a time. NAME goes into the file name; with TAG the build shows it (--tag).
# HX_FLOOR_HXF: the stock file; HX_BUILDS: where the builds go. Out: Helix_Floor_ALL_<NAME>.hxf and build_<name>.log.
set -eu
R=$(cd "$(dirname "$0")/../.." && pwd); L=${HX_BUILDS:-$HOME/Code/floor-builds}
STOCK=${HX_FLOOR_HXF:?set HX_FLOOR_HXF to the stock Helix_Floor_v3.80.0 file}
PY=$R/.venv/bin/python; [ -x "$PY" ] || PY=python3
c=$(git -C "$R" rev-parse "$1"); shift
S=$(mktemp -d "${TMPDIR:-/tmp}/hxbuild.XXXXXX"); trap 'rm -rf "$S"' EXIT
one() {
    IFS=: read -r mix name tag <<< "$1"
    low=$(echo "$name" | tr A-Z a-z); d=$S/$name; out=$L/Helix_Floor_ALL_$name.hxf
    mkdir -p "$d"; git -C "$R" archive "$c" | tar x -C "$d"
    { echo "commit $c mix $mix name $name tag ${tag:-none}"
      cd "$d"; NAM_STAGE_DIR=$d/stage "$PY" helix-floor/floor/build_floor2.py "$STOCK" --mix "$mix" -o "$out" ${tag:+--tag "$tag"}
    } > "$L/build_$low.log" 2>&1 && echo "$name $mix ${tag:-no tag}: $("$PY" -c 'import hashlib,sys;print(hashlib.md5(open(sys.argv[1],"rb").read()).hexdigest())' "$out")" ||
        { echo "$name $mix: FAILED: $(grep -v '^ *$' "$L/build_$low.log" | tail -1)"; return 1; }
}
n=0; rc=0
for m in "$@"; do
    one "$m" & n=$((n + 1))
    [ $((n % 4)) = 0 ] && { wait || rc=1; }
done
wait || rc=1
exit $rc
