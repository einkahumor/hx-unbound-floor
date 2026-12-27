#!/bin/bash
# Step 4 (safe settings): Preferences (not DSP Meter Blocks/Paths), MIDI/Tempo (not MIDI Over USB), EXP Pedals.
cd ~/floor-ce
sudo -n systemctl stop fretwire-serve
trap 'sudo -n systemctl start fretwire-serve; echo "fretwire-serve: $(systemctl is-active fretwire-serve)"' EXIT
sleep 1
for spec in disp:1=1,2,3,4 prefs:1=1,2,3,4,5,6 prefs:2=1,2 midi:1=1,2,3,4,5,6 midi:2=2,3,4,5 exp:1=1,2,3,4,5,6; do
    page=${spec%%=*}; cols=${spec#*=}
    echo "=== $page cols $cols ($(date +%H:%M:%S))"
    .venv/bin/python gs_grab.py step checks/gsg/step4 --page "$page" --cols "$cols" | grep -v '^  [0-9]'
    echo "exit $?"
done
echo "=== restore check ($(date +%H:%M:%S))"
.venv/bin/python gs_grab.py restore checks/gsg/backup_before.json
