#!/bin/bash
# NUM3's checks as run on 2026-12-27 (docs/NUM_TEST3.md), about 35 minutes before and 75 after the power cycle. On the Pi, detached:
#   nohup bash num3_run.sh before > checks/num3a.log 2>&1 < /dev/null &      then switch the Floor off and on (the owner's word), then: after
# Needs a backup from before the flash (HX_BACKUP) and checks/num3-db.json: db_look.py --make BUILD.hxf OUT.json, on the Mac.
cd ~/floor-ce || exit 1
export HX_KEYS=pairs HX_NEW_IDS=2 HX_BACKUP=${HX_BACKUP:-$HOME/floor-ce/backups/num2/before_num2.json}
P=".venv/bin/python -u"
t() { echo "== $1 $(date -u +%T)"; }
case "$1" in
before)
t backup; $P backup_compare.py backups/num2/before_num2.json backups/num3/after_flash.json 2>&1
t db; $P db_look.py checks/num3-db.json 2>&1
t menus; for m in "3 3" "3 2" "9 3" "9 2" "5 3" "6 3" "2 2" "5 2"; do $P menu_look.py checks/num3-menu $m 2>&1; done
t pages; $P num_check.py pages checks/num3-pages 382 518 836 858 859 855 586 2>&1
t savedef; $P num_check.py savedef checks/num3-def 836 845 859 865 2>&1
t favorite; HX_FAVORITE=859 $P num_check.py favorite checks/num3-fav 2>&1
t edits; $P num_check.py edits checks/num3-edits 2>&1
t newdef; HX_NEW_DEFAULTS=1 $P num_check.py newdef-save checks/num3-newdef 2>&1
t saved; HX_SAVED=num3 $P saved_key_check.py save checks/num3-saved 2>&1
;;
after)
t saved; HX_SAVED=num3 $P saved_key_check.py read checks/num3-saved 2>&1; HX_SAVED=num3 $P saved_key_check.py restore checks/num3-saved 2>&1
t newdef; $P num_check.py newdef-read checks/num3-newdef 2>&1; $P num_check.py newdef-clear checks/num3-newdef 2>&1
t RE; $P unit_check.py run --suite RE --expect hgk,ngk,dck,swl,hzn,mut,mys,aft,roc,kin,las,rsq,tbc,opt,tsh,ddl,dfk,adr,vin,pairs,meter --expect-tag NUM3 --out checks/num3 2>&1
t sound; $P key_block_check.py hgk swl hzn mut mys aft roc kin las rsq tbc opt ddl adr vin 2>&1
t flanger; $P key_block_check.py dfk --flanger 2>&1; t shaper; $P key_block_check.py tsh --shaper 2>&1
t legacy; $P block_sound_check.py 415 428 449 455 2>&1
t backup; $P backup_compare.py backups/num2/before_num2.json backups/num3/after_tests.json 2>&1
t twins; $P key_block_check.py aft --twins 2>&1
;;
*) echo "num3_run.sh before | after"; exit 1 ;;
esac
t done
