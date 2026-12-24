#!/bin/sh
# After unpack: match every model to the Floor, then write docs/model_addresses.json. About two minutes, needs capstone.
cd "$(dirname "$0")" || exit 1
r() { python3 -I run.py "$@"; }
r arm_match floor lt rack stomp fx || exit 1
for m in lt rack stomp fx; do r dsp_match floor $m & done; wait
r port_map
