"""NAM_PHONES_MENU=1 (helix-floor/docs/PHONES_MONITOR.md): Headphones Monitor gets values 4..7 (FX Return 3/4 in the
headphones). Entry 0: phones_menu_arm writes the 8 value names into the last 160 B of seg2's unused Entry 2 copy and
repoints one literal. Entries 4 / 5: stage_phones_menu.py (DSP1's graph, HD2_AppDSP1's map, phonesSelect's range).

The first tests need no firmware. The rest build from the stock Floor 3.80.0 file (not in the repo: point HX_FLOOR_HXF
at Helix_Floor_v3.80.0_0x7d01f5efb.hxf) and check:
  (a) flag off: stage_main's Entry 0 is main's (the MD5s test_floor_tables_sdram.py pins)
  (b) flag on: Entry 0 differs from flag off only in the image CRC, the literal and the 160 B list
  (c) the Entry 4 / 5 stage passes on a NAM Pedal / Lite 16 / 14 (P) input, l6ia_verify ALL OK; the stock-file tests pass
"""
import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FLOOR = ROOT / "helix-floor" / "floor"
sys.path.insert(0, str(FLOOR))
import stage_main as sm  # noqa: E402
import phones_menu_arm as pm  # noqa: E402

TOOLS = ROOT / "tools"
NAMES = ROOT / "helix-floor" / "names" / "real_names.csv"
# stage_main's environment and Entry 0's MD5 with the flag off: the same pins as test_floor_tables_sdram.MIXES
MIXES = {
    "plain": ({}, "1d3afb57e71521d87463af70b1f06449"),
    "web_MN": ({"NAM_PAIR": "1", "NAM_NOSENT": "1", "NAM_LB_B0": "2", "NAM_SCREEN_MIRROR": "1", "NAM_CLK_STOP": "1",
                "NAM_DSP_COST": "3250", "NAM_DSP_METER": "1",
                "NAM_FOCUS_VIEW": "1", "NAM_EMMC_ART": "1", "NAM_NAMES": str(NAMES)}, "72ae5b85892147e9a184b17a909dd764"),
}
TAIL = (sm.E2_COPY[1], 0x280A0000)      # a fake seg2 tail holding the literal and the stock list


def fake_e0(copy, tail):
    """A minimal Entry 0: seg0 at its stock place and size, the Entry 2 copy at 0x28000000, then `tail` after it."""
    segs = [(sm.SEG0[0], bytes(sm.SEG0[1])), (sm.E2_COPY[0], copy), (TAIL[0], tail)]
    body, off = b"", 0x34
    for dst, data in segs:
        off += 12 + len(data)
        body += struct.pack("<3I", len(data), dst, off) + data
    head = struct.pack("<5I", 0x230B0C5E, 0x34 + len(body), 0, 2, len(segs))
    return head + bytes(0x34 - len(head)) + body


def fake(monkeypatch):
    copy = bytes((i * 7 + (i >> 9)) & 0xFF for i in range(sm.E2_COPY[1] - sm.E2_COPY[0]))
    tail = bytearray(TAIL[1] - TAIL[0])
    struct.pack_into("<I", tail, pm.LIT - TAIL[0], pm.STOCK_LIST)
    tail[pm.STOCK_LIST - TAIL[0]: pm.STOCK_LIST - TAIL[0] + len(pm.STOCK_BYTES)] = pm.STOCK_BYTES
    monkeypatch.delenv("NAM_TABLES_SDRAM", raising=False)
    return copy, bytes(tail), hashlib.md5(copy).hexdigest()


def test_names_list():
    """8 slots of 20 B, the first 4 the stock ones; the home is the Entry 2 copy's last 160 B."""
    b = pm.list_bytes()
    assert len(b) == 160 and b[:80] == pm.STOCK_BYTES and pm.MAX_VALUE == 7
    assert pm.HOME + len(b) == sm.E2_COPY[1]
    assert [b[20 * k:20 * k + 20].rstrip(b"\0").decode() for k in range(8)] == list(pm.NAMES)


def test_apply_on_a_fake_image(monkeypatch):
    """Writes the list and the literal, nothing else; refuses a copy that is not stock, a second run, and TABLES_SDRAM."""
    copy, tail, md5 = fake(monkeypatch)
    im = sm.Image(fake_e0(copy, tail))
    assert "0x2807bd20" in pm.apply(im, sm.E2_COPY, md5)
    assert pm.verify(im) == pm.HOME
    assert im.u32(pm.LIT) == pm.HOME and im.rd(pm.HOME, 160) == pm.list_bytes()
    built = im.rd(sm.E2_COPY[0], len(copy))
    assert built[:-160] == copy[:-160]
    assert im.rd(pm.STOCK_LIST, 80) == pm.STOCK_BYTES
    with pytest.raises(AssertionError, match="unused copy of Entry 2"):
        pm.apply(im, sm.E2_COPY, md5)                                  # (the copy is no longer stock)
    bad = bytearray(copy)
    bad[0x1000] ^= 1
    with pytest.raises(AssertionError, match="unused copy of Entry 2"):
        pm.apply(sm.Image(fake_e0(bytes(bad), tail)), sm.E2_COPY, md5)
    monkeypatch.setenv("NAM_TABLES_SDRAM", "1")
    with pytest.raises(AssertionError, match="excludes NAM_TABLES_SDRAM"):
        pm.apply(sm.Image(fake_e0(copy, tail)), sm.E2_COPY, md5)


def run(*args, env=None, ok=True):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("NAM_")}
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=ROOT,
                       env={**clean, "PYTHONUTF8": "1", **(env or {})})
    if ok:
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    return r


@pytest.mark.parametrize("args, env, msg", [
    (("build_floor.py", "x.hxf"), {"NAM_PHONES_MENU": "1"}, "only by build_floor2.py"),
    (("build_staged.py", "x.hxf"), {"NAM_PHONES_MENU": "1"}, "only by build_floor2.py"),
    (("build_floor2.py", "x.hxf"), {"NAM_PHONES_MENU": "1", "NAM_TABLES_SDRAM": "1"}, "excludes NAM_TABLES_SDRAM"),
])
def test_builds_refuse(args, env, msg):
    """Only build_floor2.py runs the Entry 4 / 5 stage; the flag and NAM_TABLES_SDRAM exclude each other."""
    r = run(FLOOR / args[0], *args[1:], env=env, ok=False)
    assert r.returncode != 0 and msg in r.stderr, r.stderr[-2000:]


# ---- with the stock Floor file ----

@pytest.fixture(scope="module")
def stock():
    s = os.environ.get("HX_FLOOR_HXF")
    if not s:
        pytest.skip("HX_FLOOR_HXF is not set")
    return s


@pytest.fixture(scope="module")
def staged(stock, tmp_path_factory):
    """The stock file through stage_slots2 and stage_model: stage_main's input."""
    d = tmp_path_factory.mktemp("phones_menu")
    run(TOOLS / "hxf.py", "unpack", stock, d / "s0.l6ia")
    run(FLOOR / "stage_slots2.py", d / "s0.l6ia", d / "s1.l6ia")
    run(FLOOR / "stage_model.py", d / "s1.l6ia", d / "s2.l6ia", env={"NAM_KERNEL": "nam_floor5", "NAM_MAX_BLOCKS": "16"})
    return d


@pytest.fixture(scope="module")
def builds(staged):
    """mix -> (Entry 0 with the flag off, with it on, the flag-on build's stdout)."""
    import patch_amp as pa
    out = {}

    def build(mix):
        if mix not in out:
            e0, log = [], ""
            for flag in ("0", "1"):
                dst = staged / f"{mix}_{flag}.l6ia"
                log = run(FLOOR / "stage_main.py", staged / "s2.l6ia", dst,
                          env={"NAM_MAX_BLOCKS": "16", **MIXES[mix][0], "NAM_PHONES_MENU": flag}).stdout
                e0.append(pa.get_entry_swapped(pa.load_l6ia_from_any(str(dst))[0], sm.E_MAIN))
            out[mix] = (e0[0], e0[1], log)
        return out[mix]
    return build


def va_of(e0, off):
    for _, p, n, d, _ in sm.segments(e0):
        if p <= off < p + n:
            return d + off - p
    return None


@pytest.mark.firmware
@pytest.mark.parametrize("mix", MIXES)
def test_flag_off_is_main(builds, mix):
    off, _, _ = builds(mix)
    assert hashlib.md5(off).hexdigest() == MIXES[mix][1]


@pytest.mark.firmware
@pytest.mark.parametrize("mix", MIXES)
def test_flag_on_differs_only_where_it_should(builds, mix):
    off, on, log = builds(mix)
    assert len(on) == len(off) and [s[2:4] for s in sm.segments(on)] == [s[2:4] for s in sm.segments(off)]
    places = set()
    for i in range(len(off)):
        if off[i] != on[i]:
            va = va_of(off, i)
            places.add("crc" if 8 <= i < 12 else "list" if va is not None and pm.HOME <= va < sm.E2_COPY[1] else
                       "literal" if va is not None and pm.LIT <= va < pm.LIT + 4 else f"{i:#x}")
    assert places == {"crc", "list", "literal"}, places
    im_off, im_on = sm.Image(off), sm.Image(on)
    assert im_off.u32(pm.LIT) == pm.STOCK_LIST and im_on.u32(pm.LIT) == pm.HOME
    assert im_on.rd(pm.HOME, 160) == pm.list_bytes()
    assert hashlib.md5(im_off.rd(sm.E2_COPY[0], sm.E2_COPY[1] - sm.E2_COPY[0])).hexdigest() == sm.E2_COPY_MD5
    assert "Headphones Monitor names: 8 x 20 B at 0x2807bd20" in log and "read back:" in log


@pytest.mark.firmware
def test_stage_on_a_pedal_input(stock, tmp_path):
    """(c) The builder page's P mix (NAM Pedal, NAM Lite 16 / 14: more models and blobs, a bigger Blob 0) through
    stage_main with the flag, then the Entry 4 / 5 stage; the stock-file tests as the build runs them."""
    env = {"NAM_KERNEL": "nam_floor5", "NAM_MAX_BLOCKS": "16", "NAM_DIAG": "1", "NAM_PAIR": "1", "NAM_NOSENT": "1",
           "NAM_LB_B0": "2", "NAM_DSP_COST": "3250", "NAM_PEDAL": "1", "NAM_LAYERS": "1", "NAM_PHONES_MENU": "1"}
    s = [tmp_path / f"s{k}.l6ia" for k in range(6)]
    run(TOOLS / "hxf.py", "unpack", stock, s[0])
    for k, stage in enumerate(("stage_slots2", "stage_model", "stage_kernel", "stage_main"), 1):
        run(FLOOR / f"{stage}.py", s[k - 1], s[k], env=env)
    out = run(FLOOR / "stage_phones_menu.py", s[4], s[5], env=env).stdout
    assert "truth table 1..7 OK" in out and "phonesSelect max 3 -> 7" in out
    assert "ALL OK" in run(TOOLS / "l6ia_verify.py", s[5]).stdout
    assert "PASS" in run(FLOOR / "test_phones_ret34b.py", stock).stdout
    assert "PASS" in run(FLOOR / "test_phones_menu.py", stock).stdout


def value_text(e0, sid, value, size=32):
    """The main program's value-text function (0x280941c0, where the DSP meter's trampoline sits in meter mixes) run in
    unicorn on this image -> (r0, the string). Stock case 158 reads its name through the literal at pm.LIT."""
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    for base, size_ in ((0x10000000, 0x100000), (0x20000000, 0x10000), (0x28000000, 0x2000000)):
        mu.mem_map(base, size_)
    for _, p, n, d, _ in sm.segments(e0):
        mu.mem_write(d, e0[p:p + n])
    ret, val, out = 0x20008000, 0x20009000, 0x20009100
    mu.mem_write(ret, b"\x00\xbf\x00\xbf")
    mu.mem_write(val, struct.pack("<Bxxxi", 2, value))                # {type, value at +4}
    mu.mem_write(out, b"\xee" * 64)
    for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), (sid, val, out, size)):
        mu.reg_write(reg, v)
    mu.reg_write(UC_ARM_REG_SP, 0x2000F000)
    mu.reg_write(UC_ARM_REG_LR, ret | 1)
    mu.emu_start(0x280941C0 | 1, ret, count=1_000_000)
    assert mu.reg_read(UC_ARM_REG_SP) == 0x2000F000
    b = bytes(mu.mem_read(out, 64))
    assert b"\0" in b, b[:24]
    return mu.reg_read(UC_ARM_REG_R0), b[:b.index(b"\0")].decode()


@pytest.mark.firmware
@pytest.mark.parametrize("mix", MIXES)
def test_value_text_in_emulator(builds, mix):
    """Port plan §5: the firmware's own value-text code, run on the built image, names Headphones Monitor (ID 158)
    1..7 with the new list; 1..3 as with the flag off. In the meter mix the DSP meter's trampoline still answers its
    own ID (74) and passes 158 on to the stock case."""
    pytest.importorskip("unicorn")
    off, on, _ = builds(mix)
    got = [value_text(on, 158, v) for v in range(1, 8)]
    assert got == [(0, name) for name in pm.NAMES[1:]], got
    assert [value_text(off, 158, v) for v in (1, 2, 3)] == got[:3]
    if "NAM_DSP_METER" in MIXES[mix][0]:
        assert value_text(on, 74, 0) == (0, "On")
