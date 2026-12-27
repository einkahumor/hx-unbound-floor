#!/bin/bash
# NFU3's checks (docs/NFU_TEST3.md on full-with-sidechain): NAM Full with the sidechain blocks and Headphones Monitor. On the Pi, detached:
#   nohup bash nfu3_run.sh first > checks/nfu3a.log 2>&1 < /dev/null &      start, NAM by sound, the suites; then: rest (blocks, audio)
# Needs backups/nfu3/before_nfu3.json, the captures in the store (nam_put.py) and checks/nfu3-db.json (db_look.py --make NFU3.hxf OUT.json 1).
cd ~/floor-ce || exit 1
export HX_KEYS=pairs HX_NEW_IDS=3 HX_LOOK=1 HX_BACKUP=$HOME/floor-ce/backups/nfu3/before_nfu3.json
P=".venv/bin/python -u"
run() { n=$1; shift; echo "== $n $(date -u +%T)"; "$@" > checks/nfu3-$n.log 2>&1; echo "$n exit $?"; }
KEYS=hgk,ngk,dck,swl,hzn,mut,mys,aft,roc,kin,las,rsq,tbc,opt,tsh,ddl,dfk,adr,vin,pairs,exp,meter
case "$1" in
first)
run start $P first_start.py checks/nfu3-start look
run backup $P backup_compare.py "$HX_BACKUP" backups/nfu3/after_flash.json
run store $P nam_put.py list
run nam $P nam_sound_check.py record checks/nfu3-nam.npz 383:3 383:4 380:1 380:2 516:1 572:1 768:2
HX_WITH=phones,listen run namload $P nam_sound_check.py record checks/nfu3-namload.npz 383:3
run filters $P block_sound_check.py 451 452
run RE $P unit_check.py run --look --suite RE --expect $KEYS --expect-tag NFU3 --out checks/nfu3
run listenout $P listen_out_check.py --out checks/nfu3-listen-out
run nam2 $P nam_sound_check.py record checks/nfu3-nam2.npz 383:3 380:1
;;
rest)
run slots $P slot_knob_check.py "$HX_BACKUP" 150 380=1,2 516=1 572=1 768=2 383=3,4
run db $P db_look.py checks/nfu3-db.json
run audio $P audio_check.py run $($P audio_check.py list | grep -oE "^ *[a-z0-9][a-z0-9_-]+" | grep -vE "phones-digital-(8|9|10|11)" | sort -u)
run keyblocks $P key_block_check.py hgk swl hzn mut mys aft roc kin las rsq opt ddl adr vin
run nam3 $P nam_sound_check.py record checks/nfu3-nam3.npz 383:3 380:1
run backup2 $P backup_compare.py "$HX_BACKUP" backups/nfu3/after_tests.json
;;
*) echo "nfu3_run.sh first | rest"; exit 1 ;;
esac
echo "== done $(date -u +%T)"
