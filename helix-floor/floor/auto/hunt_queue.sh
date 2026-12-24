#!/bin/bash
# hunt_queue.sh PREFIX "NAME ARGS..." ["NAME ARGS..." ...]: runs `usb_hunt.py ARGS` one after the other under watched.sh
# into checks/PREFIX-NAME. Waits for a recorder or another queue that is on; stops if a flash is running.
#   ./hunt_queue.sh stock "digital digital" "slip-wing-busy slip --with-wing --busy" "slip-closed slip --closed"
cd "$(dirname "$0")" || exit 1
pre=${1:?prefix}; shift
exec 9> /tmp/hunt_queue.lock; flock 9
for job; do
  read -r name args <<< "$job"
  while pgrep -x usbwatch > /dev/null; do sleep 2; done
  pgrep -f "[f]lasher/cli.py|[p]i_run.sh" > /dev/null && { echo "a flash is running: stopped"; exit 1; }
  echo "$(date +%T) $name"
  ./watched.sh "checks/$pre-$name" .venv/bin/python -u usb_hunt.py $args --out "checks/$pre-$name" 9>&- || exit 1
done
echo "$(date +%T) done"
