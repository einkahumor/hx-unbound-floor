"""NAM_PHONES_DIGITAL=1 (helix-floor/docs/PHONES_DIGITAL_PLAN.md): Headphones Monitor values 8..11, Digital In (S/PDIF
in, link channels 34 / 35) in the headphones instead of Return 3/4. Needs NAM_PHONES_MENU=1.

Entry 0: phones_menu_arm's list grows to 12 names and still ends where the Entry 2 copy ends (home 0x2807bcd0).
Entries 4 / 5: stage_phones_menu.py with DIGITAL: DSP1 members 199 / 200 receive channels 34 / 35, bound to a new root
port 49; the map's truth table 1..11 (1..7 as without the flag); phonesSelect max 11.

The first tests need no firmware; the rest need HX_FLOOR_HXF (the stock Floor 3.80.0 file).
"""
import importlib
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FLOOR = ROOT / "helix-floor" / "floor"
sys.path.insert(0, str(FLOOR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_main as sm  # noqa: E402
import phones_menu_arm as pm  # noqa: E402
import test_floor_phones_menu as tpm  # noqa: E402

DIG = {"NAM_PHONES_MENU": "1", "NAM_PHONES_DIGITAL": "1"}


def test_names_list():
    """12 slots of 20 B: 1..7 as before, then the owner's names for 8..11; the list ends at the Entry 2 copy's end."""
    ret, dig = pm.names(False), pm.names(True)
    assert dig[:8] == ret and dig[8:] == ("Multi+Digital In", '1/4"+Digital In', "XLR+Digital In", "Digital In")
    assert pm.home(True) == 0x2807BCD0 and pm.home(True) + 20 * len(dig) == sm.E2_COPY[1] == pm.E2_END
    assert pm.home(False) == 0x2807BD20
    assert all(len(n.encode("ascii")) < pm.SLOT for n in dig)


@pytest.fixture
def pm_digital(monkeypatch):
    """phones_menu_arm reloaded with NAM_PHONES_DIGITAL=1 (put back as it was afterwards)."""
    for k, v in DIG.items():
        monkeypatch.setenv(k, v)
    m = importlib.reload(pm)
    yield m
    for k in DIG:
        monkeypatch.delenv(k, raising=False)
    importlib.reload(pm)


def test_apply_on_a_fake_image(pm_digital, monkeypatch):
    m = pm_digital
    assert m.DIGITAL and m.MAX_VALUE == 11 and m.HOME == 0x2807BCD0
    copy, tail = tpm.fake(monkeypatch)
    im = sm.Image(tpm.fake_e0(copy, tail))
    assert "12 x 20 B at 0x2807bcd0" in m.apply(im, sm.E2_COPY)
    assert m.verify(im) == m.HOME
    assert im.rd(m.HOME, 240) == m.list_bytes() and im.rd(sm.E2_COPY[0], len(copy))[:-240] == copy[:-240]


def test_digital_needs_the_menu(monkeypatch):
    monkeypatch.delenv("NAM_PHONES_MENU", raising=False)
    monkeypatch.setenv("NAM_PHONES_DIGITAL", "1")
    m = importlib.reload(pm)
    try:
        copy, tail = tpm.fake(monkeypatch)
        with pytest.raises(AssertionError, match="needs NAM_PHONES_MENU=1"):
            m.apply(sm.Image(tpm.fake_e0(copy, tail)), sm.E2_COPY)
    finally:
        monkeypatch.delenv("NAM_PHONES_DIGITAL")
        importlib.reload(pm)


@pytest.mark.parametrize("args, env, msg", [
    (("build_floor.py", "x.hxf"), {"NAM_PHONES_DIGITAL": "1"}, "only by build_floor2.py"),
    (("build_staged.py", "x.hxf"), {"NAM_PHONES_DIGITAL": "1"}, "only by build_floor2.py"),
    (("build_floor2.py", "x.hxf"), {"NAM_PHONES_DIGITAL": "1"}, "needs NAM_PHONES_MENU=1"),
])
def test_builds_refuse(args, env, msg):
    r = tpm.run(FLOOR / args[0], *args[1:], env=env, ok=False)
    assert r.returncode != 0 and msg in r.stderr, r.stderr[-2000:]


# ---- with the stock Floor file ----

stock = tpm.stock
staged = tpm.staged


@pytest.mark.firmware
def test_stage_on_stock(stock, tmp_path):
    """The Entry 4 / 5 stage on the stock file and its stock-file checks, as build_floor2.py runs them."""
    out = tpm.run(FLOOR / "stage_phones_menu.py", stock, tmp_path / "d.l6ia", env=DIG).stdout
    assert "root ports 50" in out and "Digital In ch 34 / 35 -> port 49" in out
    assert "truth table 1..11 OK" in out and "phonesSelect max 3 -> 11" in out
    assert "truth table 1..11" in tpm.run(FLOOR / "test_phones_menu.py", stock, env=DIG).stdout
    assert "ALL OK" in tpm.run(ROOT / "tools" / "l6ia_verify.py", tmp_path / "d.l6ia").stdout


@pytest.mark.firmware
def test_verify_catches_mistakes(stock, monkeypatch):
    """stage_phones_menu.verify refuses a wrong channel, buffer, binding, port count, map edge or init record."""
    for k, v in DIG.items():
        monkeypatch.setenv(k, v)
    importlib.reload(pm)
    import stage_phones_menu
    s = importlib.reload(stage_phones_menu)
    import stage_phones_ret34b as t2
    import patch_amp as pa
    try:
        assert s.DIGITAL and s.N_PORTS == 50
        cap = {}
        orig = s.verify
        monkeypatch.setattr(s, "verify", lambda *a: cap.setdefault("a", a))
        s.apply_e5(pa.get_entry_swapped(pa.load_l6ia_from_any(stock)[0], s.E_GL))
        b0, b2, nb0, nb2, ot, heap, N = cap["a"]
        orig(b0, b2, list(nb0), list(nb2), ot, heap, N)
        hdr = b0[0x10] + 7 * (t2.COMP - 0x600000)
        mo = nb0[hdr + 3]

        def chan(x, y, m, ch):
            x[x[mo + 20 * m + 12] + 1] = ch

        def bind(x, y, m, port):
            x[x[x[mo + 20 * m + 2] + 1]] = 2 * port

        def unbind(x, y, m):
            x[mo + 20 * m + 1] = 0

        def ports(x, y):
            x[hdr] = 49

        def buf(x, y, m):
            x[x[mo + 20 * m + 10]] = 6

        def edge(x, y):
            po, (_, edges) = y[6], s.tables(y[y[6]: y[6] + y[7]])
            k = [i for i, e in enumerate(edges) if e[1] == N["W49"]]
            assert len(k) == 1
            y[po + y[po + 4] + 4 * k[0]] = N["v47"]

        def init(x, y):
            y[y[10] + 4 * (y[11] - 1) + 1] = 47

        def shared(x, y):                            # the two new defaults share one value array (stock never does)
            y[y[10] + 4 * (y[11] - 1) + 2] = y[y[10] + 4 * (y[11] - 2) + 2]
        cases = [(chan, 199, 26), (chan, 200, 34), (chan, 197, 34), (bind, 199, 48), (unbind, 200), (ports,),
                 (buf, 199), (edge,), (init,), (shared,)]
        for fn, *args in cases:
            x, y = list(nb0), list(nb2)
            fn(x, y, *args)
            with pytest.raises(AssertionError):
                orig(b0, b2, x, y, ot, heap, N)
    finally:
        for k in DIG:
            monkeypatch.delenv(k, raising=False)
        importlib.reload(pm)
        importlib.reload(stage_phones_menu)


@pytest.fixture(scope="module")
def builds(staged):
    """mix -> (Entry 0 with Headphones Monitor 4..7, with Digital In too)."""
    import patch_amp as pa
    out = {}

    def build(mix):
        if mix not in out:
            e0 = []
            for extra in ({}, {"NAM_PHONES_DIGITAL": "1"}):
                dst = staged / f"{mix}_dig{len(extra)}.l6ia"
                tpm.run(FLOOR / "stage_main.py", staged / "s2.l6ia", dst,
                        env={"NAM_MAX_BLOCKS": "16", **tpm.MIXES[mix][0], "NAM_PHONES_MENU": "1", **extra})
                e0.append(pa.get_entry_swapped(pa.load_l6ia_from_any(str(dst))[0], sm.E_MAIN))
            out[mix] = tuple(e0)
        return out[mix]
    return build


@pytest.mark.firmware
@pytest.mark.parametrize("mix", tpm.MIXES)
def test_entry0_differs_only_where_it_should(builds, mix):
    ret, dig = builds(mix)
    assert len(ret) == len(dig)
    places = set()
    for i in range(len(ret)):
        if ret[i] != dig[i]:
            va = tpm.va_of(ret, i)
            places.add("crc" if 8 <= i < 12 else "list" if va is not None and pm.home(True) <= va < pm.E2_END else
                       "literal" if va is not None and pm.LIT <= va < pm.LIT + 4 else f"{i:#x}")
    assert places == {"crc", "list", "literal"}, places
    assert sm.Image(dig).u32(pm.LIT) == pm.home(True)


@pytest.mark.firmware
@pytest.mark.parametrize("mix", tpm.MIXES)
def test_value_text_in_emulator(builds, mix):
    """The firmware's own value-text code names 1..11 from the new list (behind the DSP meter's trampoline too)."""
    pytest.importorskip("unicorn")
    ret, dig = builds(mix)
    got = [tpm.value_text(dig, 158, v) for v in range(1, 12)]
    assert got == [(0, n) for n in pm.names(True)[1:]], got
    assert [tpm.value_text(ret, 158, v) for v in range(1, 8)] == got[:7]
    if "NAM_DSP_METER" in tpm.MIXES[mix][0]:
        assert tpm.value_text(dig, tpm.settings.vid("dsp_meter.blocks"), 0) == (0, "On")
