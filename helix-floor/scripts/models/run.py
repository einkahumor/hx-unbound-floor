"""python3 -I run.py <tool> [args]: runs one of the tools here (isolated mode: firmware files can't plant a Python module)."""
import os,sys,runpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv)<2: sys.exit(__doc__)
n=sys.argv[1]; del sys.argv[0]; runpy.run_path(os.path.join(sys.path[0],n+'.py'),run_name='__main__')
