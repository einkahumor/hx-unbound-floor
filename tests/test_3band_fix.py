"""The fix of Line 6's fault in the stock stereo 3-Band Comp (helix-floor/floor/stage_3band_fix.py, docs/TBC_TEST1.md)."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "helix-floor" / "floor"), str(ROOT / "tools")]


@pytest.fixture(scope="module")
def stock():
    path = os.environ.get("HX_FLOOR_HXF")
    if not path:
        pytest.skip("HX_FLOOR_HXF is not set")
    import patch_amp as pa
    return pa.load_l6ia_from_any(path)[0]


@pytest.mark.firmware
def test_fix_is_one_word_of_one_blob(stock):
    """Entry 5 changes by one word, in the stereo block's own blob; what is fixed already is refused."""
    import stage_3band_fix as fx
    import graph_lib as gl
    import patch_amp as pa
    new, k, at = fx.apply(stock)
    old = pa.get_entry_swapped(stock, fx.E_GL)
    assert len(new) == len(old) and sum(a != b for a, b in zip(old, new)) == 1
    a, b = gl.blob(gl.e2_words(old), k), gl.blob(gl.e2_words(new), k)
    assert [i for i, (x, y) in enumerate(zip(a, b)) if x != y] == [at]
    with pytest.raises(AssertionError):
        fx.fix(b)


@pytest.mark.firmware
def test_stock_has_the_fault_and_the_fix_removes_it(stock):
    """Lo X Freq reaches seven of the stereo block's eight low-crossover filters in stock, and all eight after the fix."""
    import stage_3band_fix as fx
    import graph_lib as gl
    import patch_amp as pa
    new, k, _ = fx.apply(stock)
    with pytest.raises(AssertionError):
        fx.check_blob(gl.blob(gl.e2_words(pa.get_entry_swapped(stock, fx.E_GL)), k))
    fx.check_blob(gl.blob(gl.e2_words(new), k))


def test_page_says_what_changes():
    """The page tells, at the option with the fixes, that presets with the two blocks sound a little different."""
    page = (ROOT / "floor-web" / "index.html").read_text(encoding="utf-8")
    text = page.split('data-opt="fixes"')[1].split("</label>")[0]
    assert "3-Band Comp, stereo: " in text and "With the fix, presets where it is not at 1 kHz sound a little different on the left." in text
    assert "Horizon Drive, stereo: " in text and "With the fix, presets on Extended gate harder on the left." in text
