#!/bin/bash
# watched.sh OUTDIR COMMAND...: runs COMMAND with the USB recorder on; saves the traffic at a stall (the recorder does) and
# at a click (a LOOK ... click line in the output). OUTDIR gets run.txt, usb.txt and the .pcap files. SAVE=1: also saves
# what the recorder still holds when COMMAND ends (without audio that is the whole run). RING=MB: how much it holds (200 MB
# = about 47 s with audio).
out=$1; shift; mkdir -p "$out"
dev=$(cat /sys/bus/usb/devices/3-2/devnum); [ "$(cat /sys/bus/usb/devices/3-2/idVendor)" = 0e41 ] || { echo "the Floor is not at 3-2"; exit 1; }
sudo modprobe usbmon
sudo ./usbwatch 3 "$dev" "$out" "${RING:-200}" > "$out/usb.txt" 2>&1 &
sleep 1
"$@" > "$out/run.txt" 2>&1 &
job=$!; seen=0
while kill -0 $job 2>/dev/null; do
  n=$(grep -cE "LOOK.*click|SLIP" "$out/run.txt"); [ "$n" -gt "$seen" ] && { seen=$n; sudo pkill -USR1 -x usbwatch; }
  sleep 1
done
wait $job; rc=$?; [ -n "$SAVE" ] && sudo pkill -USR1 -x usbwatch; sleep 6; sudo pkill -TERM -x usbwatch; exit $rc
