#!/bin/bash
# slip_ab.sh PREFIX [BLOCKS, default 10]: what the channel slip needs. Blocks of three 1-minute `usb_hunt.py slip` runs in
# changing order (slips come mostly in the first 40 s, so many short runs tell more than a long one), into checks/PREFIX-abNN-*:
#   open    editor session open, a message about every 4 ms, S/PDIF output on (the rig's cable to S/PDIF in)
#   aes     the same with the S/PDIF output off
#   closed  editor session closed, S/PDIF output on
# About 1.5 minutes a run. Then: slip_ab.sh PREFIX count
cd "$(dirname "$0")" || exit 1
pre=${1:?prefix}; blocks=${2:-10}
if [ "$blocks" = count ]; then
  echo "| Runs | Finished | With a slip | Slips | Behind at the start |"; echo "|---|---|---|---|---|"
  for k in open aes closed; do
    f=(checks/"$pre"-ab[0-9][0-9]-"$k"/run.txt)
    echo "| $k | $(grep -lE '^slip: ' "${f[@]}" | wc -l) of ${#f[@]} | $(grep -lE '^slip: [1-9]' "${f[@]}" | wc -l) |" \
         "$(grep -hE '^slip: ' "${f[@]}" | awk '{n += $2} END {print n + 0}') | $(grep -l 'during the start' "${f[@]}" | wc -l) |"
  done
  exit
fi
A="slip --every 4 --minutes 1 --digital-out spdif"
B="slip --every 4 --minutes 1 --digital-out aes"
C="slip --closed --minutes 1 --digital-out spdif"
jobs=()
for n in $(seq "$blocks"); do
  i=$(printf %02d "$n"); a="ab$i-open $A"; b="ab$i-aes $B"; c="ab$i-closed $C"
  case $((n % 3)) in
    1) jobs+=("$a" "$b" "$c");;
    2) jobs+=("$b" "$c" "$a");;
    0) jobs+=("$c" "$a" "$b");;
  esac
done
RING=${RING:-40} ./hunt_queue.sh "$pre" "${jobs[@]}"
