"""preflash.py offline: which values and blocks count as custom."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import preflash as pf  # noqa: E402


def test_stock_values():
    assert pf.stock_value(58, 0x50000000) == 1023 and pf.stock_value(58, 1023) is None
    assert pf.stock_value(120, True) is None and pf.stock_value(120, 1) is None and pf.stock_value(120, 3) == 1
    assert pf.stock_value(123, 0.0) is None and pf.stock_value(123, 0x50000000) == 0
    assert pf.stock_value(158, 2) is None and pf.stock_value(158, 10) == 3 and pf.stock_value(158, 7) == 1
    assert pf.stock_value(57, None) == 0


def test_custom_blocks():
    assert pf.custom([(0, 1, 44), (0, 2, 382), (1, 3, 768), (1, 4, 900), (0, 5, 555)]) == \
        [(0, 2, 382), (1, 3, 768), (1, 4, 900)]
