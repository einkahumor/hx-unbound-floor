"""NAM_SIDECHAIN=1 (helix-floor/floor/stage_sidechain.py, input_tap.py; helix-floor/docs/SIDECHAIN.md): Dynamics ->
Sidechain/Key with Hard Gate Key, whose key comes from any input through InputTap.

The first tests need no firmware. The rest run the stages on the stock Floor 3.80.0 file (not in the repo: point
HX_FLOOR_HXF at Helix_Floor_v3.80.0_0x7d01f5efb.hxf): stage_slots2, stage_model, stage_sidechain, then stage_main with
the flag on, and the --check on the result; and the simulator must catch broken InputTap code.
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
                            "S/PDIF L", "S/PDIF R", "USB 1", "USB 2", "USB 3", "USB 4", "USB 5", "USB 6", "USB 7",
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
