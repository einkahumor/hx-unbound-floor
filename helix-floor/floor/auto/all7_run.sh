#!/bin/bash
# ALL7's checks (docs/ALL_TEST7.md on hx-unbound-for-all): ALL6 with the IR/NAM filter's fix. On the Pi, detached:
#   nohup bash all7_run.sh > checks/all7.log 2>&1 < /dev/null &
# Needs backups/all7/before_all7.json and checks/all6-db.json (the same model database).
cd ~/floor-ce || exit 1
export HX_KEYS=pairs HX_NEW_IDS=3 HX_LOOK=1 HX_BACKUP=$HOME/floor-ce/backups/all7/before_all7.json
P=".venv/bin/python -u"
ONLY=" $* "                                  # names: only these checks
run() { [ "$ONLY" = "  " ] || [[ "$ONLY" = *" $1 "* ]] || return 0; n=$1; shift; echo "== $n $(date -u +%T)"; "$@" > checks/${RUN:-all7}-$n.log 2>&1; echo "$n exit $?"; }
KEYS=hgk,ngk,dck,swl,hzn,mut,mys,aft,roc,kin,las,rsq,tbc,opt,tsh,ddl,dfk,adr,vin,pairs,exp,meter
# "Choose your screens" comes at the first start only; unanswered, the E checks look for Look A on Line 6's screens (2026-12-27)
run start $P first_start.py checks/all7-start look
run backup $P backup_compare.py "$HX_BACKUP" backups/all7/after_flash.json
run filters $P block_sound_check.py 451 452
run slots $P slot_knob_check.py "$HX_BACKUP"
run db $P db_look.py checks/all6-db.json
run RE $P unit_check.py run --look --suite RE --expect $KEYS --expect-tag ALL7 --out checks/${RUN:-all7}
run listenout $P listen_out_check.py --out checks/all7-listen-out
run filters2 $P block_sound_check.py 451 452
run backup2 $P backup_compare.py "$HX_BACKUP" backups/all7/after_tests.json
echo "== done $(date -u +%T)"
