#!/bin/bash
# Sidechain test builds side by side, each from its own copy of the working tree (committed or not).
#
#   build_many.sh STOCK.hxf OUTDIR NAME[:FLAG=1,FLAG=1,...] ...
#
# NAME "NUM3" etc. (docs/NUM_TEST*.md): the flags of the last builds are known by name, see below; anything after ":" is added.
# -> OUTDIR/NAME.hxf, OUTDIR/NAME.log and one line a build with its MD5. PYTHON = the Python to use (needs what tests/README or
# requirements list). About a minute for three builds on four cores. Never commit an .hxf.
set -u
[ $# -ge 3 ] || { sed -n 2,10p "$0"; exit 2; }
STOCK=$(realpath "$1"); mkdir -p "$2"; OUT=$(realpath "$2"); shift 2
cd "$(dirname "$0")/../.." || exit 1
PY=${PYTHON:-python3}
MIX="NAM_KERNEL=nam_floor5 NAM_MAX_BLOCKS=16 NAM_DIAG=1 NAM_PAIR=1 NAM_NOSENT=1 NAM_LB_B0=2 NAM_DSP_COST=3250 NAM_SCREEN_MIRROR=1 NAM_CLK_STOP=1
 NAM_PEDAL=1 NAM_LAYERS=1 NAM_DSP_METER=1 NAM_DSP_OPT=1 NAM_SIDECHAIN=1 NAM_KEY_FILTERS=1 NAM_KEY_LISTEN=1 NAM_KEY_LISTEN_OUT=1 NAM_KEY_STEREO=1
 NAM_KEY_TITLE=1"
SDK1="NAM_KEY_NOISE=1 NAM_KEY_COMP=1 NAM_KEY_PAIRS=1 NAM_KEY_ENVF=1 NAM_KEY_SWELL=1 NAM_KEY_HORIZON=1 NAM_KEY_ROCHESTER=1 NAM_KEY_KINKY=1 NAM_KEY_STUDIO=1
 NAM_KEY_SQUEEZE=1 NAM_KEY_3BAND=1 NAM_KEY_OPTO=1 NAM_KEY_DELAY=1 NAM_KEY_TRANSIENT=1 NAM_KEY_FLANGER=1 NAM_KEY_SWELL_DELAY=1 NAM_DB_PACK=1
 NAM_KEY_CUT_OFF=1 NAM_3BAND_FIX=1 NAM_HDRIVE_FIX=1 NAM_TABLES_SDRAM=1"
NUM1="$SDK1 NAM_KEY_NEW_IDS=1"
NUM2C="$NUM1 NAM_KEY_NEW_DEFAULTS=1"
NUM3="$NUM2C NAM_KEY_NEW_IDS_ALL=1 NAM_KEY_SC_NAMES=1"
for a in "$@"; do
  n=${a%%:*}; e=${a#"$n"}; e=${e#:}
  case $n in SDK1) k=$SDK1;; NUM1) k=$NUM1;; NUM2C) k=$NUM2C;; NUM3) k=$NUM3;; *) k="";; esac
  t=$OUT/tree/$n; rm -rf "$t" "$OUT/$n.hxf"; mkdir -p "$t"
  { git ls-files -z; git ls-files -zo --exclude-standard; } | xargs -0 cp --parents -t "$t"
  ( cd "$t" && env $MIX $k ${e//,/ } NAM_NAMES="$t/helix-floor/names/real_names.csv" NAM_SPLASH="$t/helix-floor/floor/splash/unbound_boot.png" \
      "$PY" helix-floor/floor/build_floor2.py "$STOCK" -o "$OUT/$n.hxf" > "$OUT/$n.log" 2>&1; echo "exit $?" >> "$OUT/$n.log" ) &
done
wait
for a in "$@"; do n=${a%%:*}; echo "$n $(tail -n 1 "$OUT/$n.log") $( [ -f "$OUT/$n.hxf" ] && md5sum < "$OUT/$n.hxf" | cut -c1-32)"; done
