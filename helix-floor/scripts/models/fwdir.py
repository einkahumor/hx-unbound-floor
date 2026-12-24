"""Where the unpacked firmware lives (never in the repo): $HELIX_FW, default ~/.cache/helix-fw.
<dir>/<model>/entryNN.bin (made by unpack.py), <dir>/cache/ for results. Models: floor lt rack stomp xl fx."""
import os,sys
D=os.environ.get('HELIX_FW') or os.path.expanduser('~/.cache/helix-fw')
U=D.rstrip('/')+'/'; C=U+'cache/'; os.makedirs(C,exist_ok=True)
HERE=os.path.dirname(os.path.abspath(__file__)); FLOOR=os.path.dirname(os.path.dirname(HERE)); REPO=os.path.dirname(FLOOR)
sys.path.insert(1,FLOOR+'/floor')      # dsp_opt_port.Ldr
MODELS=('floor','lt','rack','stomp','xl','fx')
