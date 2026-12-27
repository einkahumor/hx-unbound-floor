#!/bin/bash
# Ins/Outs (owner's word 2026-12-18): all but Mic In 48V Phantom (p1 knob 2) and Key Listen Output (p3 knob 5, ours).
cd ~/floor-ce
was=""; for s in fretwire-serve pipedald hxbridge-usb; do systemctl is-active --quiet $s && was="$was $s"; done
echo "stopping:$was"; [ -n "$was" ] && sudo -n systemctl stop $was
trap 'sleep 2; [ -n "$was" ] && sudo -n systemctl start $was; for s in $was; do echo "$s: $(systemctl is-active $s)"; done' EXIT
sleep 1
for spec in ins:1=1,3,4,5,6 ins:2=1,2,3,4,5,6 ins:3=1,2,3,4,6 ins:4=1,2; do
    page=${spec%%=*}; cols=${spec#*=}
    echo "=== $page cols $cols ($(date +%H:%M:%S))"
    .venv/bin/python gs_grab.py step checks/gsg/step4 --page "$page" --cols "$cols" --risky | grep -v '^  [0-9]'
    echo "exit ${PIPESTATUS[0]}"
done
echo "=== restore check ($(date +%H:%M:%S))"
.venv/bin/python gs_grab.py restore checks/gsg/backup_before.json
