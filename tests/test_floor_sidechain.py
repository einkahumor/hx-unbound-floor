"""NAM_SIDECHAIN=1 (helix-floor/floor/stage_sidechain.py, input_tap.py; helix-floor/docs/SIDECHAIN.md): Dynamics ->
Sidechain/Key with Hard Gate Key, whose key comes from any input through InputTap.

The first tests need no firmware. The rest run the stages on the stock Floor 3.80.0 file (not in the repo: point
HX_FLOOR_HXF at Helix_Floor_v3.80.0_0x7d01f5efb.hxf): stage_slots2, stage_model, stage_sidechain, then stage_main with
the flag on, and the --check on the result; and the simulator must catch broken InputTap code. NAM_KEY_FILTERS=1
(step 2): the same with the key Low Cut / High Cut. NAM_KEY_LISTEN=1 (step 3, key_listen.py, key_listen_arm.py):
Key Listen, its system graphs (--graphs) and nam-lite GK30's ARM guards (their capstone tests). NAM_KEY_LISTEN_OUT=1
(step 4, key_listen_out.py, key_listen_settings.py, listen_store_arm.py): Key Listen Output, nam-lite GK33's routing.
"""
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FLOOR = ROOT / "helix-floor" / "floor"
TOOLS = ROOT / "tools"
sys.path.insert(0, str(FLOOR))
import input_tap as it  # noqa: E402
import stage_sidechain as sc  # noqa: E402


def test_key_list_is_fixed():
    """Presets store the Key's index: the list only ever grows at its end (owner, 2026-12-14; Digital L / R, once 8 and
    9, taken out 2026-12-24 before the first release)."""
    assert it.KEYS[:18] == ["Self", "Guitar", "Aux", "Mic", "Return 1", "Return 2", "Return 3", "Return 4",
                            "USB 1", "USB 2", "USB 3", "USB 4", "USB 5", "USB 6", "USB 7",
                            "USB 8", "Variax", "Variax Mags"]
    assert it.MAP[1] == (29, it.GTR, 2) and it.MAP[3] == (28, it.MIC, 0) and it.MAP[17] == (31, it.VDI, 1)


def test_input_tap_fits_its_regions():
    secs, syms, code, (na, nb) = it.assemble()
    assert na <= it.A_HI - it.A_LO and nb <= it.B_HI - it.B_LO and na + nb == len(code)
    assert all(it.A_LO <= a < it.A_HI or it.B_LO <= a < it.B_HI for a in code)


def test_ids_and_names():
    assert sc.MODEL_PID == 382 and sc.MODEL_PID <= 832          # fixed: saved presets name it
    assert sc.MODEL_PID not in (380, 383, 516, 517, 572, 768)  # NAM A2 Lite, Full, Lite 16, Full's engine, Lite 14, Pedal
    assert len(sc.SHORT) <= 16 and len(sc.DISPLAY) <= 25 and len(sc.FOLDER[1]) <= 25
    assert sc.FOLDER == (3, "Sidechain" if sc.KEY_TITLE else "Sidechain/Key") and sc.COST > sc.SRC_COST


def test_key_filter_layout():
    """GK11's member order (passed on the unit): InputTap, high-pass, low-pass, core, Level, output."""
    a, b = sc.Layout(False), sc.Layout(True)
    assert a.types == [0, 0, it.TAP_ID, sc.CORE, sc.LEVEL, 0] and a.n_par == 6 and a.cost == 140
    assert b.types == [0, 0, it.TAP_ID, sc.BIQUAD, sc.BIQUAD, sc.CORE, sc.LEVEL, 0] and b.n_par == 8 and b.cost == 195
    assert b.slot_move == {3: 6, 4: 7, 5: 8} and (b.core_path, b.level_path) == (6, 7)
    assert [(f[0], f[1], f[3]) for f in sc.FILTERS] == [(4, 4, 7), (5, 3, 8)]     # high-pass type 4, low-pass 3
    assert [f[5] for f in sc.FILTERS] == ["LowCut", "HighCut"]                    # the EQ donor's parameters and labels


def test_key_listen_layout():
    """ListenWrite between Level and the output (GK30's order); Key Listen on slot 9, root port 0."""
    import key_listen as kl
    c = sc.Layout(True, True)
    assert c.types == [0, 0, it.TAP_ID, sc.BIQUAD, sc.BIQUAD, sc.CORE, sc.LEVEL, kl.LW_ID, 0]
    assert c.n_par == 9 and c.cost == 205 and c.lw_member == 7 and c.slot_move == {3: 6, 4: 7, 5: 9}
    assert (kl.SLOT, kl.PORT, kl.LBUS, kl.HBUS) == (9, 0, 11, 10) and kl.LABELS == ("Off", "On")
    assert (kl.LW_ID, kl.LR_ID, kl.OLD_ID) == (0x838, 0x105, 0x449)
    code, syms = kl.assemble()                             # in two dead areas, clear of the stock code kept beside them
    assert all(any(lo <= a < hi for lo, hi in kl.AREA_CRC) and not any(lo <= a < hi for lo, hi in kl.KEEP) for a in code)
    assert syms["LW"] == kl.AREA_W[0] and syms["LR"] == kl.AREA_R[0] and kl.WAH_REC not in kl.rows(syms)


def test_key_listen_model_table():
    import key_listen as kl
    import listen_table_arm as lt
    assert lt.MODELS == [(sc.NAME, sc.MODEL_PID, kl.SLOT - 1)] == [(sc.MONO.name, 382, 8)]   # (no NAM_KEY_STEREO here)


# ---- with the stock Floor file ----

def run(*args, env=None):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("NAM_")}
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=ROOT,
                       env={**clean, "PYTHONUTF8": "1", **(env or {})})
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    return r.stdout


@pytest.fixture(scope="module")
def stock():
    p = os.environ.get("HX_FLOOR_HXF")
    if not p:
        pytest.skip("HX_FLOOR_HXF is not set")
    return p


@pytest.fixture(scope="module")
def built(stock, tmp_path_factory):
    d = tmp_path_factory.mktemp("sidechain")
    env = {"NAM_KERNEL": "nam_floor5", "NAM_MAX_BLOCKS": "16"}
    run(TOOLS / "hxf.py", "unpack", stock, d / "s0.l6ia")
    run(FLOOR / "stage_slots2.py", d / "s0.l6ia", d / "s1.l6ia")
    run(FLOOR / "stage_model.py", d / "s1.l6ia", d / "s2.l6ia", env=env)
    log_sc = run(FLOOR / "stage_sidechain.py", d / "s2.l6ia", d / "s3.l6ia", env={**env, "NAM_SIDECHAIN": "1"})
    log_main = run(FLOOR / "stage_main.py", d / "s3.l6ia", d / "s4.l6ia", env={**env, "NAM_SIDECHAIN": "1"})
    return d, log_sc, log_main


def test_stage_and_check(built):
    d, log_sc, log_main = built
    assert "sidechain: simulator PASS" in log_sc and "Hard Gate Key" in log_sc
    assert "new folder 'Sidechain/Key' = subcategory 3 of category 3" in log_main
    assert "Sidechain/Key rows and folder" in log_main
    out = run(FLOOR / "stage_sidechain.py", "--check", d / "s4.l6ia", env={"NAM_SIDECHAIN": "1"})
    assert "InputTap code, row and simulator PASS" in out


def test_only_its_entries_change(built):
    import patch_amp as pa
    d, _, _ = built
    a, _ = pa.load_l6ia_from_any(str(d / "s2.l6ia"))
    b, _ = pa.load_l6ia_from_any(str(d / "s3.l6ia"))
    for k in range(16):
        try:
            same = pa.get_entry_swapped(a, k) == pa.get_entry_swapped(b, k)
        except IndexError:
            break
        assert same == (k not in (2, 4, 5)), f"Entry {k}"


@pytest.mark.parametrize("old,new", [
    ("        R3 = 36;\n", "        R3 = 37;\n"),           # USB on the wrong link channel
    ("gtr:    R2 = 2;", "gtr:    R2 = 1;"),               # Guitar: one ADC half only
    ("        IF LE RTS (LR);", "        IF LT RTS (LR);"),  # Self no longer returns at once
    ("        R1 = 18;\n        COMP", "        R1 = 19;\n        COMP"),   # index 18 not silent
])
def test_simulator_catches(stock, monkeypatch, old, new):
    import l6ia
    import patch_amp as pa
    import graph_lib as gl
    data, _ = pa.load_l6ia_from_any(stock)
    e = l6ia.parse(data)[2]
    pm, dm = gl.ldr_view(gl.e2_words(data[e['payload_off']: e['payload_off'] + e['payload_len']]))
    assert it.SRC.count(old) == 1
    monkeypatch.setattr(it, "SRC", it.SRC.replace(old, new))
    _, _, code, _ = it.assemble()
    fails, _, _ = it.simulate({**pm, **code}, dm)
    assert fails


def test_e0_rows_refuse_a_taken_id(built):
    import patch_amp as pa
    import stage_main as sm
    d, _, _ = built
    data, _ = pa.load_l6ia_from_any(str(d / "s3.l6ia"))
    im = sm.Image(pa.get_entry_swapped(data, 0))
    db = pa.parse_entry3_full(pa.get_entry_swapped(data, 4))
    free = [380, 381, 382, 518]
    assert sc.e0_rows(im, sm, db, free, [380])[0] == struct.pack('<IHHI', pa.find_model(db, sc.NAME)['words'][2],
                                                                  382, 0, sc.COST)
    for f, taken in (([380, 381, 518], [380]), (free, [380, 382])):
        with pytest.raises(AssertionError, match="preset id 382"):
            sc.e0_rows(im, sm, db, f, taken)


# ---- NAM_KEY_FILTERS=1 (step 2) ----

@pytest.fixture(scope="module")
def built_kf(built):
    d = built[0]
    env = {"NAM_KERNEL": "nam_floor5", "NAM_MAX_BLOCKS": "16", "NAM_SIDECHAIN": "1", "NAM_KEY_FILTERS": "1"}
    log_sc = run(FLOOR / "stage_sidechain.py", d / "s2.l6ia", d / "kf3.l6ia", env=env)
    log_main = run(FLOOR / "stage_main.py", d / "kf3.l6ia", d / "kf4.l6ia", env=env)
    return d, log_sc, log_main


def test_key_filters_stage_and_check(built_kf):
    d, log_sc, log_main = built_kf
    assert "key filters (NAM_KEY_FILTERS)" in log_sc and "DSP cost 195" in log_sc
    assert "DSP cost 195" in log_main and "Table 2 row (8 parameters)" in log_main
    env = {"NAM_SIDECHAIN": "1", "NAM_KEY_FILTERS": "1"}
    out = run(FLOOR / "stage_sidechain.py", "--check", d / "kf4.l6ia", env=env)
    assert "simulator PASS" in out and "key filters" in out
    # a KF image is not an SC image, and the other way round
    for path, flags in ((d / "kf4.l6ia", {"NAM_SIDECHAIN": "1"}), (d / "s4.l6ia", env)):
        r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), "--check", str(path)], cwd=ROOT,
                           capture_output=True, text=True,
                           env={**{k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, **flags})
        assert r.returncode != 0


def test_key_filters_only_its_entries_change(built_kf):
    import patch_amp as pa
    d, _, _ = built_kf
    a, _ = pa.load_l6ia_from_any(str(d / "s3.l6ia"))
    b, _ = pa.load_l6ia_from_any(str(d / "kf3.l6ia"))
    assert pa.get_entry_swapped(a, 2) == pa.get_entry_swapped(b, 2), "the key filters change no DSP code"
    db = pa.parse_entry3_full(pa.get_entry_swapped(b, 4))
    k = pa.find_model(db, sc.NAME)
    assert [p['name'] for p in k['params']][5:] == ["Key", "KeyLowCut", "KeyHighCut"]
    assert [p['displayName'] for p in k['params']][6:] == ["Low Cut", "High Cut"]      # the EQ's labels (SCL1)
    assert [p['displayNameShort'] for p in k['params']][6:] == ["", "Hi Cut"]


def test_key_filters_need_sidechain(built):
    d = built[0]
    r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), str(d / "s2.l6ia"), str(d / "x.l6ia")],
                       cwd=ROOT, capture_output=True, text=True,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, "NAM_KEY_FILTERS": "1"})
    assert r.returncode != 0 and "needs NAM_SIDECHAIN=1" in r.stderr


# ---- NAM_KEY_LISTEN=1 (step 3) ----

KL_ENV = {"NAM_KERNEL": "nam_floor5", "NAM_MAX_BLOCKS": "16", "NAM_SIDECHAIN": "1", "NAM_KEY_FILTERS": "1",
          "NAM_KEY_LISTEN": "1"}


@pytest.fixture(scope="module")
def built_kl(built):
    pytest.importorskip("capstone")
    d = built[0]
    log_sc = run(FLOOR / "stage_sidechain.py", d / "s2.l6ia", d / "kl3.l6ia", env=KL_ENV)
    log_main = run(FLOOR / "stage_main.py", d / "kl3.l6ia", d / "kl4.l6ia", env=KL_ENV)
    log_g = run(FLOOR / "stage_sidechain.py", "--graphs", d / "kl4.l6ia", d / "kl5.l6ia", env=KL_ENV)
    return d, log_sc, log_main, log_g


def test_key_listen_stage_and_check(built_kl):
    d, log_sc, log_main, log_g = built_kl
    assert "key listen (NAM_KEY_LISTEN)" in log_sc and "DSP cost 205" in log_sc and "simulator PASS" in log_sc
    assert "Key Listen guards at 0x2807" in log_main
    assert "DSP0 member 85 reads bus 11" in log_g and "ListenRead 0x105" in log_g
    out = run(FLOOR / "stage_sidechain.py", "--check", d / "kl5.l6ia", env=KL_ENV)
    assert "key listen (ListenRead DSP1 member 197, simulator PASS" in out


def test_key_listen_refuses(built_kl):
    """--check needs the system graphs; --graphs runs once; a KL image is not a KF image."""
    d = built_kl[0]
    kf = {k: v for k, v in KL_ENV.items() if k != "NAM_KEY_LISTEN"}
    for args, flags in ((("--check", d / "kl4.l6ia"), KL_ENV), (("--graphs", d / "kl5.l6ia", d / "x.l6ia"), KL_ENV),
                        (("--check", d / "kl5.l6ia"), kf)):
        r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), *map(str, args)], cwd=ROOT,
                           capture_output=True, text=True,
                           env={**{k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, **flags})
        assert r.returncode != 0, args


def test_key_listen_only_its_entries_change(built_kl):
    import patch_amp as pa
    d = built_kl[0]
    a, _ = pa.load_l6ia_from_any(str(d / "kf3.l6ia"))
    b, _ = pa.load_l6ia_from_any(str(d / "kl3.l6ia"))
    for k in range(16):
        try:
            same = pa.get_entry_swapped(a, k) == pa.get_entry_swapped(b, k)
        except IndexError:
            break
        assert same == (k not in (2, 4, 5)), f"Entry {k}"
    a, _ = pa.load_l6ia_from_any(str(d / "kl4.l6ia"))
    b, _ = pa.load_l6ia_from_any(str(d / "kl5.l6ia"))
    for k in range(16):
        try:
            same = pa.get_entry_swapped(a, k) == pa.get_entry_swapped(b, k)
        except IndexError:
            break
        assert same == (k != 5), f"--graphs: Entry {k}"
    db = pa.parse_entry3_full(pa.get_entry_swapped(b, 4))
    k = pa.find_model(db, sc.NAME)
    assert [p['name'] for p in k['params']][5:] == ["Key", "KeyLowCut", "KeyHighCut", "KeyListen"]


@pytest.mark.parametrize("old,new", [
    ("        R15 = 0.5;\n", "        R15 = 0.25;\n"),             # the flag threshold
    ("        IF GE R3 = PASS R0;", "        IF GT R3 = PASS R0;"),  # left: the 0.5 edge
    ("        R3 = 32;\n", "        R3 = 16;\n"),                 # DSP0's feed: link channel 1, not 2
    ("        PM(16, I12) = R2;", "        NOP;"),                  # the flag half of bus 11 not zeroed
    ("        M2 = 1;\n", ""),                                    # M2 left as the executor set it
])
def test_key_listen_simulator_catches(stock, monkeypatch, old, new):
    import key_listen as kl
    import l6ia
    import patch_amp as pa
    import graph_lib as gl
    data, _ = pa.load_l6ia_from_any(stock)
    e = l6ia.parse(data)[2]
    pm, dm = gl.ldr_view(gl.e2_words(data[e['payload_off']: e['payload_off'] + e['payload_len']]))
    assert kl.SRC.count(old) == 1
    monkeypatch.setattr(kl, "SRC", kl.SRC.replace(old, new))
    code, syms = kl.assemble()
    with pytest.raises(AssertionError):
        kl.simulate({**pm, **code}, dm, syms)


@pytest.mark.parametrize("script", __import__("key_listen_arm").TESTS)
def test_key_listen_guards(stock, script):
    """nam-lite GK30's guard tests (capstone's Thumb interpreter on the stock ARM code)."""
    pytest.importorskip("capstone")
    run(FLOOR / script)


# ---- NAM_KEY_LISTEN_OUT=1 (step 4) ----

KLO_ENV = {**KL_ENV, "NAM_KEY_LISTEN_OUT": "1", "BROWSE": "1"}      # (BROWSE: an Unbound page, as every mix has)


def test_key_listen_out_layout():
    """Listen Output adds no member: the same composite as Key Listen. The setting is a field of a settings pack word
    (key_listen_settings.py); the reads of buses 2..5 (1/4", XLR, Digital L / R); slot 55 of HD2_AppDSP1."""
    import key_listen as kl
    import key_listen_out as klo
    import key_listen_settings as kls
    import settings
    import listen_store_arm as ls
    c, o = sc.Layout(True, True), sc.Layout(True, True, True)
    assert o.types == c.types and o.n_par == c.n_par and o.cost == c.cost and o.lx is klo and c.lx is kl
    assert (ls.VID, ls.WORD) == (kls.VID, kls.WORD) == (0xBD, 132) and (ls.MIN, ls.MAX) == (klo.MIN, klo.MAX)
    assert kls.SETTINGS[0].choices == ("Phones", 'Phones+1/4"', "Phones+XLR", "Phones+Digital")
    assert len(kls.SETTINGS[0].choices) == klo.MAX and kls.SETTINGS[0].default == 0
    settings.check(kls.SETTINGS[0])
    assert klo.OUT_BUSES == (2, 3, 4, 5) and klo.BUS_OUT == {2: 2, 3: 3, 4: 4, 5: 4} and klo.SLOT == 55
    assert (klo.MIN, klo.MAX, klo.DEFAULT, klo.LO_ID) == (1, 4, 1, kl.LR_ID)
    code, syms = klo.assemble()                            # ListenWrite as Key Listen's; in the same two areas
    assert all(any(lo <= a < hi for lo, hi in kl.AREA_CRC) for a in code) and syms["LW"] == kl.assemble()[1]["LW"]
    assert set(klo.rows(syms)) == set(kl.rows(kl.assemble()[1])) == {kl.LW_REC, kl.LR_REC, kl.OLD_REC}


@pytest.fixture(scope="module")
def built_klo(built_kl):
    d = built_kl[0]
    log_sc = run(FLOOR / "stage_sidechain.py", d / "s2.l6ia", d / "klo3.l6ia", env=KLO_ENV)
    log_main = run(FLOOR / "stage_main.py", d / "klo3.l6ia", d / "klo4.l6ia", env=KLO_ENV)
    log_g = run(FLOOR / "stage_sidechain.py", "--graphs", d / "klo4.l6ia", d / "klo5.l6ia", env=KLO_ENV)
    return d, log_sc, log_main, log_g


def test_key_listen_out_stage_and_check(built_klo):
    d, log_sc, log_main, log_g = built_klo
    assert "key listen output (NAM_KEY_LISTEN_OUT)" in log_sc and "DSP cost 205" in log_sc
    assert "0xbd key_listen.output at 0x280c3e4c" in log_main and "Key Listen Output routing (hook W + B)" in log_main
    assert "-> ListenOut 0x105" in log_g and "123 (bus 2), 145 (bus 3), 167 (bus 4), 182 (bus 5)" in log_g
    assert "Entry 4 keyListenOutput" in log_g
    out = run(FLOOR / "stage_sidechain.py", "--check", d / "klo5.l6ia", env=KLO_ENV)
    assert "key listen output (ListenOut DSP1 members 197 and 123, 145, 167, 182; HD2_AppDSP1 slot 55" in out


def test_key_listen_out_refuses(built_klo):
    """--check needs --graphs; --graphs runs once; a KLO image is not a KL image, nor the other way round; the flag
    needs NAM_KEY_LISTEN."""
    d = built_klo[0]
    for args, flags in ((("--check", d / "klo4.l6ia"), KLO_ENV), (("--graphs", d / "klo5.l6ia", d / "x.l6ia"), KLO_ENV),
                        (("--check", d / "klo5.l6ia"), KL_ENV), (("--check", d / "kl5.l6ia"), KLO_ENV)):
        r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), *map(str, args)], cwd=ROOT,
                           capture_output=True, text=True,
                           env={**{k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, **flags})
        assert r.returncode != 0, args
    flags = {k: v for k, v in KLO_ENV.items() if k != "NAM_KEY_LISTEN"}
    r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), str(d / "s2.l6ia"), str(d / "x.l6ia")],
                       cwd=ROOT, capture_output=True, text=True,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("NAM_")}, **flags})
    assert r.returncode != 0 and "needs NAM_KEY_LISTEN=1" in r.stderr


def test_key_listen_out_only_its_entries_change(built_klo):
    """Against Key Listen: the DSP code (Entry 2); stage_main adds the hooks (Entry 0); --graphs also writes HD2_AppDSP1's
    parameter (Entry 4), its blob and the output reads (Entry 5), and hook W's string index (Entry 0)."""
    import patch_amp as pa
    d = built_klo[0]

    def changed(x, y):
        a, _ = pa.load_l6ia_from_any(str(d / x))
        b, _ = pa.load_l6ia_from_any(str(d / y))
        out = []
        for k in range(16):
            try:
                if pa.get_entry_swapped(a, k) != pa.get_entry_swapped(b, k):
                    out.append(k)
            except IndexError:
                break
        return out
    assert changed("kl3.l6ia", "klo3.l6ia") == [2]
    assert changed("kl4.l6ia", "klo4.l6ia") == [0, 2, 9]     # (9: the Unbound icon, in every build with settings)
    assert changed("klo4.l6ia", "klo5.l6ia") == [0, 4, 5]
    b, _ = pa.load_l6ia_from_any(str(d / "klo5.l6ia"))
    db = pa.parse_entry3_full(pa.get_entry_swapped(b, 4))
    app = pa.find_model(db, "HD2_AppDSP1")
    assert len(app['params']) == 58
    p = app['params'][-1]
    assert (p['name'], p['type'], p['slot']) == ("keyListenOutput", 2, 55)
    assert struct.unpack('<3i', struct.pack('<3f', p['min'], p['max'], p['default'])) == (1, 4, 1)


@pytest.mark.parametrize("old,new", [
    ("        IF GE R7 = PASS R0;", "        IF GT R7 = PASS R0;"),   # left: the 0.5 edge
    ("        R3 = 32;\n", "        R3 = 16;\n"),                  # DSP0's feed: link channel 1, not 2 (phones hand-over)
    ("        M2 = 1;                 // every", "        //"),       # M2 left as the executor set it
    ("        IF EQ R4 = PASS R3;", "        NOP;"),                  # Digital R (bus 5) not counted as Digital
    ("        COMP(R5, R4);", "        COMP(R5, R3);"),                # the output's own value not compared
    ("lc1:    DM(0xe70c2) = R2;", "lc1:    DM(0xe70c3) = R2;"),       # the control writes the wrong word
    ("        R2 = FIX F2;", "        NOP;"),                         # a float value not made int
])
def test_key_listen_out_simulator_catches(stock, monkeypatch, old, new):
    import key_listen_out as klo
    import l6ia
    import patch_amp as pa
    import graph_lib as gl
    data, _ = pa.load_l6ia_from_any(stock)
    e = l6ia.parse(data)[2]
    pm, dm = gl.ldr_view(gl.e2_words(data[e['payload_off']: e['payload_off'] + e['payload_len']]))
    assert klo.SRC.count(old) == 1
    monkeypatch.setattr(klo, "SRC", klo.SRC.replace(old, new))
    code, syms = klo.assemble()
    with pytest.raises(AssertionError):
        klo.simulate({**pm, **code}, dm, syms)


@pytest.mark.parametrize("script", __import__("key_listen_arm").TESTS_OUT)
def test_key_listen_out_arm(stock, script):
    """nam-lite GK33's hooks W / B (store write, boot), on the stock ARM code."""
    pytest.importorskip("capstone")
    run(FLOOR / script)


# ---- NAM_KEY_STEREO=1: Hard Gate Key Stereo (docs/HGK_STEREO_PLAN.md, HGS1) ----

def test_stereo_layout():
    """Hard Gate Stereo's 10 members with InputTap after the L + R sum (member 1 -> buffer 2), the two filters, and
    ListenWrite before the output; the mono layout as before the per-model refactor."""
    import key_listen as kl
    m = sc.STEREO
    a = sc.Layout(True, True, model=m)
    assert a.types == [0, sc.SUM, it.TAP_ID, sc.BIQUAD, sc.BIQUAD, sc.CORE, sc.LEVEL, 0, 0, sc.CORE, sc.LEVEL, 0,
                       kl.LW_ID, 0]
    assert a.slot_move == {3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 9: 12, 10: 14}
    assert a.member_move == [0, 1, 5, 6, 7, 8, 9, 10, 11, 13] and a.lw_member == 12
    assert (a.core_paths, a.level_paths) == ([6, 10], [7, 11]) and a.cost == 308 and a.n_par == 9
    assert m.key == [2] and m.pid == 518 and m.folder == 1 and m.tree == [2, 3, 4, 7, 8] and m.meter == 7
    assert (m.display, m.short) == ("Hard Gate Key Stereo", "Hard Gate Key St") and len(m.short) == 16
    b = sc.Layout(True, True)
    assert b.model is sc.MONO and b.member_move == [0, 1, 5, 6, 8] and b.lw_member == 7 and b.cost == 205
    assert sc.MONO.key == [1] and sc.MONO.pid == 382 and sc.LAYS == [sc.LAY]          # (no NAM_KEY_STEREO here)


def test_stereo_stock_model(stock):
    import patch_amp as pa
    import graph_lib as gl
    data, _ = pa.load_l6ia_from_any(stock)
    b0 = gl.blob(gl.e2_words(pa.get_entry_swapped(data, 5)), 0)
    for m in (sc.MONO, sc.STEREO):
        sc.check_stock_gate(b0, m)                     # header, types, kinds, every member's buffers


ST_ENV = {**KLO_ENV, "NAM_KEY_STEREO": "1"}


@pytest.fixture(scope="module")
def built_st(built_klo):
    d = built_klo[0]
    log_sc = run(FLOOR / "stage_sidechain.py", d / "s2.l6ia", d / "st3.l6ia", env=ST_ENV)
    log_main = run(FLOOR / "stage_main.py", d / "st3.l6ia", d / "st4.l6ia", env=ST_ENV)
    log_g = run(FLOOR / "stage_sidechain.py", "--graphs", d / "st4.l6ia", d / "st5.l6ia", env=ST_ENV)
    return d, log_sc, log_main, log_g


def test_stereo_stage_and_check(built_st):
    d, log_sc, log_main, log_g = built_st
    assert "'Hard Gate Key Stereo' (HD2_GateHardGateKeyStereo)" in log_sc and "DSP cost 308" in log_sc
    assert "HD2_GateHardGateStereo (0x600035) with InputTap as member 2 (key buffer 2; 14 members" in log_sc
    assert "preset id 518, DSP cost 308" in log_main and \
        "Table 2 row (9 parameters) 'Hard Gate Key St', word 20 0x10500" in log_main
    assert "Table 2 row (9 parameters) 'Hard Gate Key', word 20 0x500" in log_main and "2 items" in log_main
    import patch_amp as pa
    import listen_table_arm as lt
    two = lt.build([(sc.MONO.name, 382, 8), (sc.STEREO.name, 518, 8)])[0]
    one = lt.build([(sc.MONO.name, 382, 8)])[0]
    e0 = {f: pa.get_entry_swapped(pa.load_l6ia_from_any(str(d / f))[0], 0) for f in ("st5.l6ia", "klo5.l6ia")}
    assert e0["st5.l6ia"].count(two) == 1 and two[-8:] == bytes.fromhex("7e01083606020836")   # the guards' table
    assert e0["klo5.l6ia"].count(one) == 1 and two not in e0["klo5.l6ia"]
    out = run(FLOOR / "stage_sidechain.py", "--check", d / "st5.l6ia", env=ST_ENV)
    import re
    c = [int(x, 16) for x in re.findall(r"'Hard Gate Key(?: Stereo)?' on composite (0x[0-9a-f]+)", out)]
    assert len(c) == 2 and c[1] == c[0] + 1 and "preset id 382; 'Hard Gate Key Stereo'" in out and "preset id 518" in out


def test_stereo_refuses(built_st):
    """--check knows which models to expect; the flag needs NAM_SIDECHAIN."""
    d = built_st[0]
    clean = {k: v for k, v in os.environ.items() if not k.startswith("NAM_")}
    for args, flags in ((("--check", d / "st5.l6ia"), KLO_ENV), (("--check", d / "klo5.l6ia"), ST_ENV),
                        ((d / "s2.l6ia", d / "x.l6ia"), {"NAM_KEY_STEREO": "1"})):
        r = subprocess.run([sys.executable, str(FLOOR / "stage_sidechain.py"), *map(str, args)], cwd=ROOT,
                           capture_output=True, text=True, env={**clean, **flags})
        assert r.returncode != 0, args


def test_stereo_only_adds(built_st):
    """Against the mono-only build: no DSP code (Entry 2 the same); the mono model, its composite and blob as they
    were; the stereo model after it."""
    import patch_amp as pa
    import graph_lib as gl
    d = built_st[0]
    a, _ = pa.load_l6ia_from_any(str(d / "klo5.l6ia"))
    b, _ = pa.load_l6ia_from_any(str(d / "st5.l6ia"))
    diff = [k for k in range(16) if pa.get_entry_swapped(a, k) != pa.get_entry_swapped(b, k)]
    assert diff == [0, 4, 5]
    wa, wb = gl.e2_words(pa.get_entry_swapped(a, 5)), gl.e2_words(pa.get_entry_swapped(b, 5))
    da, db_ = pa.parse_entry3_full(pa.get_entry_swapped(a, 4)), pa.parse_entry3_full(pa.get_entry_swapped(b, 4))
    ka, kb = pa.find_model(da, sc.NAME), pa.find_model(db_, sc.NAME)
    assert ka['blob_index'] == kb['blob_index'] and gl.blob(wa, ka['blob_index']) == gl.blob(wb, kb['blob_index'])
    blob = gl.blob(wa, ka['blob_index'])
    comp = blob[blob[2] + 1]
    ba, bb = gl.blob(wa, 0), gl.blob(wb, 0)                # (the mono block sits 7 words later: one more header
    same = lambda b, r: ([r[c] for c in range(20) if c not in (2, 8, 10, 12)],   # slot before it; lists the same)
                         gl.io(b, r, 7), gl.io(b, r, 9), gl.init_list(b, r))
    assert [same(ba, r) for r in gl.table(ba, comp)] == [same(bb, r) for r in gl.table(bb, comp)]
    assert gl.header(ba, comp)[1][:3] == gl.header(bb, comp)[1][:3]
    noff = lambda ps: [{x: q[x] for x in q if x != 'off'} for q in ps]
    assert repr(noff(ka['params'])) == repr(noff(kb['params']))
    ks = pa.find_model(db_, sc.STEREO.name)
    assert ks['blob_index'] == kb['blob_index'] + 1
    assert [p['name'] for p in ks['params']] == [p['name'] for p in kb['params']]   # presets: the same names


def test_stereo_composite_and_blob(built_st):
    """The key reaches both cores: InputTap writes buffer 2 (after the sum), the filters run on it, member 8 copies
    it to buffer 4 for the left core, ListenWrite reads it. Every knob still writes both cores, Level both Levels;
    Key, the cuts and Listen as on mono; the meter reads the left core."""
    import patch_amp as pa
    import graph_lib as gl
    import model_blob as mb
    import key_listen as kl
    d = built_st[0]
    data, _ = pa.load_l6ia_from_any(str(d / "st5.l6ia"))
    w = gl.e2_words(pa.get_entry_swapped(data, 5))
    b0 = gl.blob(w, 0)
    k = pa.find_model(pa.parse_entry3_full(pa.get_entry_swapped(data, 4)), sc.STEREO.name)
    blob = gl.blob(w, k['blob_index'])
    comp = blob[blob[2] + 1]
    t = gl.table(b0, comp)
    io = [(r[6], gl.io(b0, r, 7), gl.io(b0, r, 9)) for r in t]
    assert io == [(0, [], [0, 1]), (sc.SUM, [0, 1], [2]), (it.TAP_ID, [], [2]), (sc.BIQUAD, [2], [2]),
                  (sc.BIQUAD, [2], [2]), (sc.CORE, [1, 2], [1]), (sc.LEVEL, [1], [1]), (0, [0], [3]), (0, [2], [4]),
                  (sc.CORE, [3, 4], [3]), (sc.LEVEL, [3], [3]), (0, [3], [0]), (kl.LW_ID, [2], []), (0, [0, 1], [])]
    assert gl.header(b0, comp)[1][:3] == [1, 5, 14]                 # (word 0: + ListenWrite's enable)
    assert gl.init_list(b0, t[1]) == gl.init_list(b0, gl.table(b0, sc.STEREO.comp)[1])   # the sum's -6 dB gains
    assert gl.init_list(b0, t[3]) == gl.init_list(b0, t[4]) == []
    x = mb.Blob.load(blob)
    assert not mb.stock_rules(x)
    wr = sc.writers_of(x)
    by_slot = {}
    for path, pid, kind, ops, slots in wr:
        for s in slots:
            by_slot.setdefault(s, []).append((path[0], pid))
    assert by_slot == {1: [(6, 1), (10, 1)], 2: [(6, 2), (10, 2)], 3: [(6, 3), (10, 3)], 4: [(6, 4), (10, 4)],
                       5: [(11, 1), (7, 1)], 6: [(3, 1)], 7: [(4, 2)], 8: [(5, 2)], 9: [(0, kl.PORT)]}, by_slot
    rd = [x.value(x.pm[nd[0] + 1]) for nd in gl.map_tables(x.pm)[0] if nd[3] == sc.READ_OP]
    assert rd == [[10]]
    assert x.pm[23] == len(x.sub) == 8


@pytest.mark.parametrize("script", __import__("key_listen_arm").TESTS + __import__("key_listen_arm").TESTS_OUT)
def test_guards_with_stereo(stock, script):
    """Every Key Listen guard test as a NAM_KEY_STEREO build runs them (the table holds 382 and 518)."""
    pytest.importorskip("capstone")
    run(FLOOR / script, env=ST_ENV)


# ---------------------------------------------------------------- DSP code we take is code nothing uses (2026-12-25)
def _stock_dsp(stock):
    import graph_lib as gl
    import patch_amp as pa
    data, _ = pa.load_l6ia_from_any(stock)
    e2 = sc.e2_payload(data)
    return data, e2, *gl.ldr_view(gl.e2_words(e2))


def test_types_we_take_are_unused(stock):
    """No graph and no model blob uses them. Up to 2026-12-25 only the graphs were asked: 0x20f, the ten wahs' filter
    (their blobs swap it in), went to ListenWrite, and every wah was broken in every build with Key Listen."""
    import graph_lib as gl
    import patch_amp as pa
    data, *_ = _stock_dsp(stock)
    sc.check_unused_types(data, True)
    w = gl.e2_words(pa.get_entry_swapped(data, 5))
    swaps = sc.swapped_types(w)
    assert 0x20f in swaps and not gl.users_of(gl.blob(w, 0), (0x20f,))
    names = {m['blob_index']: m['name'] for m in pa.parse_entry3_full(pa.get_entry_swapped(data, 4))['models']}
    assert len(swaps[0x20f]) == 20 and all(names[k].startswith("HD2_Wah") for k in swaps[0x20f])
    assert 0x128 not in swaps                                                                  # (the NAM kernel's)


@pytest.mark.parametrize("name, value", [("LW_ID", 0x20f), ("OLD_ID", 0x412)])
def test_a_used_type_is_refused(stock, monkeypatch, name, value):
    import key_listen as kl
    data, *_ = _stock_dsp(stock)
    monkeypatch.setattr(kl, name, value)
    with pytest.raises(AssertionError):
        sc.check_unused_types(data, True)


def _run_primitive(pm, dm, row):
    """The primitive of a registry row on a sine, with non-zero coefficients: its 16 output words."""
    import math
    import ssim
    s = ssim.Sim()
    s.pm.update(pm)
    s.dm.update(dm)
    for k, v in ((5, 0), (6, 1), (7, 0xffffffff), (13, 0), (14, 1), (15, 0xffffffff)):
        s.set(0x20 + k, v)
    s.set(0x16, 0x9000)
    s.set(0x17, 0x9000)
    for k in range(32):
        s.dm[0x21000 + k] = ssim.f2b(0.1 * (k + 1)) if k < 9 else 0
        s.pm[0x22000 + k] = s.dm[0x22000 + k] = ssim.f2b(0.1 * (k + 1)) if k < 6 else 0
    for k in range(16):
        s.dm[0x24000 + k], s.dm[0x24010 + k] = ssim.f2b(math.sin(k / 3)), ssim.f2b(777.0)
    for reg, v in ((0x40, 0x21000), (0x41, 0x24000), (0x42, 0x24010), (0x48, 0x22000)):
        s.set(reg, v)
    s.call(dm[row + 5], limit=20000)
    return [s.dm[0x24010 + k] for k in range(16)]


@pytest.mark.parametrize("out", [False, True])
def test_only_our_code_changes(stock, out):
    """Entry 2 with InputTap and Key Listen: the wahs' filter runs as in stock, the instruction after our second area (0x46f's
    first, which 16 delays run) is stock's, nothing else than our code and rows changed, and the entry is as long as stock's."""
    import graph_lib as gl
    import key_listen as kl
    _, e2, pm0, dm0 = _stock_dsp(stock)
    lay = sc.Layout(True, True, out=out)
    new = sc.apply_e2(e2, lay)[0]
    assert len(new) == len(e2)
    pm, dm = gl.ldr_view(gl.e2_words(new))
    assert pm[0x8d3d6] == pm0[0x8d3d6] == 0x0f3100000000
    assert _run_primitive(pm, dm, kl.WAH_REC) == _run_primitive(pm0, dm0, kl.WAH_REC)
    import ssim
    assert ssim.f2b(777.0) not in _run_primitive(pm, dm, kl.WAH_REC)
    changed = {a for a in pm0 if pm.get(a) != pm0[a]}
    areas = [*kl.AREA_CRC, (0x8d0a5, 0x8d0cb), (0x8d3c1, 0x8d3d6)]
    assert changed and set(pm) == set(pm0) and all(any(lo <= a < hi for lo, hi in areas) for a in changed)
    # what still enters 0x449 returns at once, and writes nothing
    assert set(_run_primitive(pm, dm, kl.OLD_REC)) == {ssim.f2b(777.0)}


def test_a_word_outside_is_refused(stock):
    _, e2, *_ = _stock_dsp(stock)
    import graph_lib as gl
    import patch_amp as pa
    w = gl.e2_words(e2)
    _, fin = gl.ldr_blocks(w)
    words = [0x0f3100000001] * 21
    for pack, ok in ((sc.pack48, True), (pa.pack_init_l48, False)):
        w2 = w[:fin] + pack(0x8d3c1, words) + w[fin:]
        new = struct.pack('<%dI' % len(w2), *w2)
        code = {0x8d3c1 + k: x for k, x in enumerate(words)}
        if ok:
            sc.check_only_ours(e2, new, code, {})
        else:
            with pytest.raises(AssertionError):
                sc.check_only_ours(e2, new, code, {})
