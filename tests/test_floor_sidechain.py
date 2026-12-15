"""NAM_SIDECHAIN=1 (helix-floor/floor/stage_sidechain.py, input_tap.py; helix-floor/docs/SIDECHAIN.md): Dynamics ->
Sidechain/Key with Hard Gate Key, whose key comes from any input through InputTap.

The first tests need no firmware. The rest run the stages on the stock Floor 3.80.0 file (not in the repo: point
HX_FLOOR_HXF at Helix_Floor_v3.80.0_0x7d01f5efb.hxf): stage_slots2, stage_model, stage_sidechain, then stage_main with
the flag on, and the --check on the result; and the simulator must catch broken InputTap code. NAM_KEY_FILTERS=1
(step 2): the same with the key Low Cut / High Cut. NAM_KEY_LISTEN=1 (step 3, key_listen.py, key_listen_arm.py):
Key Listen, its system graphs (--graphs) and nam-lite GK30's ARM guards (their capstone tests). NAM_KEY_LISTEN_OUT=1
(step 4, key_listen_out.py, listen_out_arm.py, listen_store_arm.py): Key Listen Output, nam-lite GK33's routing.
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
    """Presets store the Key's index: the list only ever grows at its end (owner, 2026-12-14)."""
    assert it.KEYS[:20] == ["Self", "Guitar", "Aux", "Mic", "Return 1", "Return 2", "Return 3", "Return 4",
                            "Digital L", "Digital R", "USB 1", "USB 2", "USB 3", "USB 4", "USB 5", "USB 6", "USB 7",
                            "USB 8", "Variax", "Variax Mags"]
    assert it.MAP[1] == (29, it.GTR, 2) and it.MAP[3] == (28, it.MIC, 0) and it.MAP[19] == (31, it.VDI, 1)


def test_input_tap_fits_its_regions():
    secs, syms, code, (na, nb) = it.assemble()
    assert na <= it.A_HI - it.A_LO and nb <= it.B_HI - it.B_LO and na + nb == len(code)
    assert all(it.A_LO <= a < it.A_HI or it.B_LO <= a < it.B_HI for a in code)


def test_ids_and_names():
    assert sc.MODEL_PID == 382 and sc.MODEL_PID <= 832          # fixed: saved presets name it
    assert sc.MODEL_PID not in (380, 516, 572, 768)            # NAM A2 Lite (first free), Lite 16 / 14, Pedal
    assert len(sc.SHORT) <= 16 and len(sc.DISPLAY) <= 25 and len(sc.FOLDER[1]) <= 25
    assert sc.FOLDER == (3, "Sidechain/Key") and sc.COST > sc.SRC_COST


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
    assert (kl.LW_ID, kl.LR_ID) == (0x20f, 0x105) and kl.DEAD_LO < kl.KEEP_104 < kl.DEAD_HI
    s, _ = kl.assemble()                                   # stops before 0x104's code (kept stock)
    assert s.addr == kl.DEAD_LO and s.addr + len(s.words) <= kl.KEEP_104


def test_key_listen_model_table():
    import key_listen as kl
    import listen_table_arm as lt
    assert lt.MODELS == [(sc.NAME, sc.MODEL_PID, kl.SLOT - 1)]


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
    ("        R1 = 20;\n        COMP", "        R1 = 21;\n        COMP"),   # index 20 not silent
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
    free = [380, 381, 382, 383]
    assert sc.e0_rows(im, sm, db, free, [380])[0] == struct.pack('<IHHI', pa.find_model(db, sc.NAME)['words'][2],
                                                                  382, 0, sc.COST)
    for f, taken in (([380, 381, 383], [380]), (free, [380, 382])):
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
    assert "Key Listen guards appended after segment 1" in log_main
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
    s, syms = kl.assemble()
    with pytest.raises(AssertionError):
        kl.simulate({**pm, **{s.addr + k: w for k, w in enumerate(s.words)}}, dm, syms)


@pytest.mark.parametrize("script", __import__("key_listen_arm").TESTS)
def test_key_listen_guards(stock, script):
    """nam-lite GK30's guard tests (capstone's Thumb interpreter on the stock ARM code)."""
    pytest.importorskip("capstone")
    run(FLOOR / script)


# ---- NAM_KEY_LISTEN_OUT=1 (step 4) ----

KLO_ENV = {**KL_ENV, "NAM_KEY_LISTEN_OUT": "1"}


def test_key_listen_out_layout():
    """Listen Output adds no member: the same composite as Key Listen. Setting ID 120 (118 / 119 are Look A's on main,
    74 / 122 the DSP meter's); the reads of buses 2..5 (1/4", XLR, Digital L / R); slot 55 of HD2_AppDSP1."""
    import key_listen as kl
    import key_listen_out as klo
    import listen_out_arm as lo
    import listen_store_arm as ls
    c, o = sc.Layout(True, True), sc.Layout(True, True, True)
    assert o.types == c.types and o.n_par == c.n_par and o.cost == c.cost and o.lx is klo and c.lx is kl
    assert ls.ID == lo.ID == 120 and ls.ID not in (74, 118, 119, 122) and (ls.MIN, ls.MAX) == (klo.MIN, klo.MAX)
    assert lo.NAMES == ("Phones", 'Phones + 1/4"', "Phones + XLR", "Phones + Digital")
    assert klo.OUT_BUSES == (2, 3, 4, 5) and klo.BUS_OUT == {2: 2, 3: 3, 4: 4, 5: 4} and klo.SLOT == 55
    assert (klo.MIN, klo.MAX, klo.DEFAULT, klo.LO_ID) == (1, 4, 1, kl.LR_ID)
    s, syms = klo.assemble()                               # ListenWrite as Key Listen's; stops before 0x104's code
    assert s.addr == kl.DEAD_LO and s.addr + len(s.words) <= kl.KEEP_104 and syms["LW"] == kl.assemble()[1]["LW"]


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
    assert "Key Listen Output (ID 120)" in log_main and "Key Listen Output routing (hook W + B)" in log_main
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
    assert changed("kl4.l6ia", "klo4.l6ia") == [0, 2]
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
    s, syms = klo.assemble()
    with pytest.raises(AssertionError):
        klo.simulate({**pm, **{s.addr + k: w for k, w in enumerate(s.words)}}, dm, syms)


@pytest.mark.parametrize("script", __import__("key_listen_arm").TESTS_OUT)
def test_key_listen_out_arm(stock, script):
    """nam-lite GK33's hooks L / F (limits, value names) and W / B (store write, boot), on the stock ARM code."""
    pytest.importorskip("capstone")
    run(FLOOR / script)
