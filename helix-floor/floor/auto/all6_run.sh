#!/bin/bash
# ALL6's checks (docs/ALL_TEST6.md on hx-unbound-for-all), a build with the new screens. On the Pi, detached:
#   nohup bash all6_run.sh first > checks/all6a.log 2>&1 < /dev/null &      the Listen move and the suites, about 45 minutes; then: rest (2 h)
# Needs a backup from before the flash (HX_BACKUP) and checks/all6-db.json: db_look.py --make BUILD.hxf OUT.json 1, on the Mac (every block).
cd ~/floor-ce || exit 1
export HX_KEYS=pairs HX_NEW_IDS=3 HX_LOOK=1 HX_BACKUP=${HX_BACKUP:-$HOME/floor-ce/backups/all6/before_all6.json}
P=".venv/bin/python -u"
run() { n=$1; shift; echo "== $n $(date -u +%T)"; "$@" > checks/all6-$n.log 2>&1; echo "$n exit $?"; }
KEYS=hgk,ngk,dck,swl,hzn,mut,mys,aft,roc,kin,las,rsq,tbc,opt,tsh,ddl,dfk,adr,vin,pairs,exp,meter
case "$1" in
first)
run backup $P backup_compare.py "$HX_BACKUP" backups/all6/after_flash.json
run filters $P block_sound_check.py 451 452 442 443 450 449
run RE $P unit_check.py run --look --suite RE --expect $KEYS --expect-tag ALL6 --out checks/all6
run listenout $P listen_out_check.py --out checks/all6-listen-out
run filters2 $P block_sound_check.py 451 452
run wahs $P block_sound_check.py wahs
run delays $P block_sound_check.py delays
;;
rest)
run audio $P audio_check.py run $($P audio_check.py list | grep -oE "^ *[a-z0-9][a-z0-9_-]+" | grep -vE "phones-digital-(8|9|10|11)" | sort -u)
run db $P db_look.py checks/all6-db.json
for m in "3 2" "3 3" "9 2" "9 3" "5 3" "6 3" "2 2"; do run "menu${m/ /-}" $P menu_look.py checks/all6-menu $m; done
run pages $P num_check.py pages checks/all6-pages 382 518 836 858 859 842
run edits $P num_check.py edits checks/all6-edits
run saved env HX_SAVED=num3 $P saved_key_check.py save checks/all6-saved
run restore env HX_SAVED=num3 $P saved_key_check.py restore checks/all6-saved
run keyblocks $P key_block_check.py hgk swl hzn mut mys aft roc kin las rsq opt ddl adr vin
run tbc $P key_block_check.py tbc --split
run cutknobs $P key_block_check.py hgk --cutknobs
run flanger $P key_block_check.py dfk --flanger
run shaper $P key_block_check.py tsh --shaper
run hdrive $P hdrive_check.py
run filters3 $P block_sound_check.py 451 452
run backup2 $P backup_compare.py "$HX_BACKUP" backups/all6/after_tests.json
;;
again)                                          # after the flanger check lost the unit (2026-12-27): what it kept from running, then
for i in 1 2 3; do run edits-$i $P num_check.py edits checks/all6-edits-$i; done    # the read timeouts, counted ("note: reading")
run flanger2 $P key_block_check.py dfk --flanger
run shaper $P key_block_check.py tsh --shaper
run hdrive $P hdrive_check.py
run filters3 $P block_sound_check.py 451 452
run edits-4 $P num_check.py edits checks/all6-edits-4
run backup2 $P backup_compare.py "$HX_BACKUP" backups/all6/after_tests.json
;;
again2)                                         # again's edits stopped half way (2026-12-27): the preset cleared before each check
clear() { $P scratch_clear.py 1 2>&1 | grep -E "held|now|STOPPED|rror"; }
clear; run flanger2 $P key_block_check.py dfk --flanger
clear; run shaper $P key_block_check.py tsh --shaper
clear; run hdrive $P hdrive_check.py
clear; run filters3 $P block_sound_check.py 451 452
clear; run twins $P key_block_check.py mut aft --twins
clear; run reopen $P reopen_check.py 40
clear; run backup2 $P backup_compare.py "$HX_BACKUP" backups/all6/after_tests.json
;;
*) echo "all6_run.sh first | rest | again | again2"; exit 1 ;;
esac
echo "== done $(date -u +%T)"
