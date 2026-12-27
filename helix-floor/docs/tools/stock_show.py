import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stock_callers as c
for a in sys.argv[1:]:
    x, n = a.split(":"); print("==", x); c.dis(int(x, 16), int(n, 0))
