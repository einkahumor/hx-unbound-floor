#!/bin/bash
# hunt_queue.sh PREFIX: usb_hunt.py's slip tests one after the other under watched.sh, 10 minutes each, into
# checks/PREFIX-<name>. Waits for a run that is on; stops if a flash is running.
cd "$(dirname "$0")" || exit 1
run() {
  while pgrep -x usbwatch > /dev/null; do sleep 2; done
  pgrep -f "[f]lasher/cli.py|[p]i_run.sh" > /dev/null && { echo "a flash is running: stopped"; exit 1; }
  echo "$(date +%T) $1"
  ./watched.sh "checks/$pre-$1" .venv/bin/python -u usb_hunt.py "${@:2}" --out "checks/$pre-$1" || exit 1
}
pre=${1:?prefix}
run digital digital
run slip-wing-busy slip --with-wing --busy
run slip-wing-aes slip --with-wing --digital-out aes
run slip-alone slip
echo "$(date +%T) done"
