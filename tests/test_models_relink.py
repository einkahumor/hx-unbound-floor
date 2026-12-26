"""relink.py: the Floor's addresses in the Helix LT's and the Rack's programs, against places known otherwise.

Needs HX_STOCK_DIR, a folder with the stock .hxf files (found by their MD5, any name), and HX_FLOOR_HXF or the Floor's file
in that folder; without them everything here is skipped."""
import functools
import hashlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "helix-floor", "models"))
import relink  # noqa: E402

pytestmark = pytest.mark.firmware
# Floor -> LT as in LoyK's LT port (github.com/LoyK/hx-unbound-lt, 3d21abf, GPL-3.0), whose builds ran on an LT with the
# DSP meter, the settings pages, the NAM store and Look A. (Names as in our sources.)
LT_PORT = {
    0x2808B668: 0x2808B4FC,          # the UI's event post
    0x280D6BE9: 0x280D72E5,          # the home view's paint
    0x280941C0: 0x28094784,          # the value-text function
    0x280AD37C: 0x280AD230,          # ir_title.SITE_B
    0x28114A1C: 0x2811B524,          # the current preset
    0x28148CCC: 0x2814F664,          # a block's descriptor
    0x28150828: 0x28157188,          # GET_VALUE
    0x28155F34: 0x2815C894,          # memset
    0x2813E63C: 0x28144FD4,          # the DSP model's lock
    0x284E5758: 0x284EE4E0,          # -> the DSP model
    0x285A3F50: 0x285ACCD8,          # the first framebuffer
    0x28134D70: 0x2813B708,          # stage_main.TAB1_BASE_PTRS[0]
    0x280E027C: 0x280E0824,          # stage_main.TAB2_BASE_PTR
    0x28134220: 0x2813ABB8,          # stage_main.BLIST_PTR_TAB
}


@functools.lru_cache(None)
def files():
    out, folder = {}, os.environ.get("HX_STOCK_DIR", "")
    paths = [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".hxf")] if folder else []
    for p in paths + [os.environ.get("HX_FLOOR_HXF", "")]:
        if os.path.exists(p):
            m = relink.STOCK.get(hashlib.md5(open(p, "rb").read()).hexdigest())
            if m:
                out[m] = p
    return out


def need(model):
    if model not in files() or "Floor" not in files():
        pytest.skip(f"set HX_STOCK_DIR to a folder with the stock files of the Floor and the {model}")
    return files()["Floor"], files()[model]


@functools.lru_cache(None)
def arm(model):
    return relink.Map(*need(model))


@functools.lru_cache(None)
def dsp(model):
    return relink.Dsp(*need(model))


def test_the_lt_port_agrees():
    m = arm("LT")
    assert {hex(a): hex(m(a).at) for a in LT_PORT} == {hex(a): hex(b) for a, b in LT_PORT.items()}


@pytest.mark.parametrize("model, least", [("LT", 290), ("Rack", 310)])
def test_the_places_we_patch_are_found(model, least):
    m = arm(model)
    hooks, _ = relink.floor_places()
    found = [(at, n) for at, n, _ in hooks if relink.is_addr(at) and m(at)]
    assert len(found) >= least
    assert sum(not m.same_shape(at, n) for at, n in found if m.F.rd(at, n) and not m.veneer(at)) <= 2    # (a stub: by its goal)


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_a_function_lands_on_a_function(model):
    """A function found by its references starts as the Floor's does; about 4% do not: those really differ, and same_shape says
    so. (0x28000000..E2_COPY's end is the DSP program's copy: no functions.)"""
    m = arm(model)
    calls = [v for v in m.refs if v & 1 and m.F.rd(v & ~1, 8) and not 0x28000000 <= v < relink.sm.E2_COPY[1]]
    assert len(calls) > 2000
    found = [(v, m(v)) for v in calls]
    good = sum(f is not None and m.same_shape(v, 8) for v, f in found)
    assert good > 0.95 * sum(f is not None for _, f in found)


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_the_dsp_program_moved_in_stretches(model):
    d = dsp(model)
    p = d.F[0]
    inside = [a for a in p if d(a) is not None]
    assert len(inside) > 0.98 * len(p)
    assert all(d(a) in d.M[0] for a in inside)


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_the_primitive_our_kernel_takes_is_there(model):
    floor, there = dsp(model).registry(0x128)
    assert floor == 0x200088 and there is not None          # (stage_kernel.HOOK_REC)


def table(model):
    import json
    d = json.load(open(os.path.join(HERE, "..", "helix-floor", "models", model.lower() + ".json"), encoding="utf-8"))
    return d, {int(k, 16): int(v if isinstance(v, str) else v[0], 16) for part in ("found", "by_hand") for k, v in d[part].items()}


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_code_stays_code_and_a_variable_a_variable(model):
    """(Two literals in another order had put four of the Rack's variables into its code.)"""
    m, (_, at) = arm(model), table(model)
    assert not [f"{a:#x} -> {b:#x}" for a, b in at.items()
                if (m.F.rd(a & ~1, 2) is None) != (m.M.rd(b & ~1, 2) is None) and a < 0x28600000]


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_both_screen_buffers_and_what_lies_behind_them(model):
    """The stock's own things go on up to STOCK_END, past the second screen buffer: no module keeps the Floor's address of one."""
    import build_model
    m, (d, _) = arm(model), table(model)
    first, size = build_model.FRAMES
    there = m(first).at
    seen = 0
    for name, c in d["code"].items():
        for old, new in c["at"].values():
            old, new = int(old, 16), int(new, 16)
            if first <= old < first + 2 * size:
                assert new - old == there - first, (name, hex(old))
                seen += old >= first + size
            assert not first + size <= old < build_model.STOCK_END or new != old, (name, hex(old))
    assert seen >= 10


@pytest.mark.parametrize("model", ["LT", "Rack"])
def test_a_branch_out_of_a_module_reaches_the_same_function(model):
    """title_row.bin's three (the settings notice's way on into the stock), in the bytes the build installs."""
    pytest.importorskip("capstone")
    import build_model
    import derived
    path = os.path.join(HERE, "..", "helix-floor", "floor", "m4", "title_row.bin")
    old = open(path, "rb").read()
    new = build_model.Table(model.lower()).module("title_row.bin", old)
    home, m = build_model.PLACE["title_row.bin"], arm(model)
    was, now = derived.leaves(old, set()), derived.leaves(new[:len(old)], set())
    now = {o: to for o, to in now.items() if not 0 <= to < len(new)}        # (a detour of ours at the end of the module)
    assert len(was) == 3 and set(now) == set(was)
    assert {o: home + to for o, to in now.items()} == {o: m(home + to | 1).at & ~1 for o, to in was.items()}
