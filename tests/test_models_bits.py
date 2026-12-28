"""An address on the LT or the Rack in code that a compiler made for the Floor's: where it adds with an OR or a bit insert, because
the Floor's address has zeros there (the inputs' and outputs' pictures of the home view, look_header.c and io_meter.c).
No stock file needed."""
import glob
import os
import struct
import sys

import pytest

pytest.importorskip("capstone")
unicorn = pytest.importorskip("unicorn")
from unicorn import arm_const as reg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = os.path.join(HERE, "..", "helix-floor", "floor", "m4")
sys.path.insert(0, os.path.join(HERE, "..", "helix-floor", "models"))
import build_model  # noqa: E402
import derived  # noqa: E402

OLD, NEW = 0x2818CC00, 0x28193FA4                       # the first input's picture widget, Floor and LT
MOV = "40f60040c2f61840"                                # movw r0, #0xcc00; movt r0, #0x2818
CASES = [("40ea0100", lambda k: k & 0x3FF),              # orr.w r0, r0, r1
         ("40ea4100", lambda k: (k & 0x1FF) << 1),       # orr.w r0, r0, r1, lsl #1
         ("0843", lambda k: k & 0x3FF),                  # orrs r0, r1
         ("40f02400", lambda k: 0x24),                   # orr r0, r0, #0x24
         ("61f38200", lambda k: (k & 1) << 2),           # bfi r0, r1, #2, #1
         ("61f38200" "61f34510", lambda k: (k & 1) * 0x24),      # ... and bfi r0, r1, #5, #1
         ("61f3c710", lambda k: (k & 1) << 7)]           # bfi r0, r1, #7, #1


def mov(v):
    return struct.pack("<4H", *[x for op, w in ((0xF240, v & 0xFFFF), (0xF2C0, v >> 16))
                                            for x in (op | w >> 12 | (w >> 11 & 1) << 10, (w >> 8 & 7) << 12 | w & 255)])


def run(code, end, r1):
    mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_THUMB | unicorn.UC_MODE_MCLASS)
    mu.mem_map(0, 0x3000)
    mu.mem_write(0, code)
    mu.reg_write(reg.UC_ARM_REG_SP, 0x2800)
    mu.reg_write(reg.UC_ARM_REG_R1, r1)
    for n, r in enumerate((reg.UC_ARM_REG_R2, reg.UC_ARM_REG_R3, reg.UC_ARM_REG_R4)):
        mu.reg_write(r, 0x55550000 + n)
    mu.emu_start(1, end)
    assert [mu.reg_read(r) for r in (reg.UC_ARM_REG_R2, reg.UC_ARM_REG_R3, reg.UC_ARM_REG_R4)] == [0x55550000, 0x55550001, 0x55550002]
    assert mu.reg_read(reg.UC_ARM_REG_SP) == 0x2800 and mu.reg_read(reg.UC_ARM_REG_R1) == r1
    return mu.reg_read(reg.UC_ARM_REG_R0)


@pytest.mark.parametrize("body, plus", CASES, ids=[c[0] for c in CASES])
def test_an_or_that_adds_to_an_address_adds_on_the_model_too(body, plus):
    code = mov(OLD) + bytes.fromhex(body)
    end = len(code)
    code += bytes.fromhex("0068") + bytes.fromhex("7047")               # ldr r0, [r0]; bx lr
    code += bytes(-len(code) % 4)
    changes, found = {"0x0/0x4": [f"{OLD:#x}", f"{NEW:#x}"]}, {}
    derived.derived(code, 0, {4: {OLD: NEW}}, set(), found=found)
    assert found and all({how for how, _ in says} == {"add"} for says in found.values())
    new = build_model.exchange(code, changes, adds={f"{o:#x}": "" for o in found})
    for k in range(4):
        assert run(code, end, k) == OLD + plus(k)
        assert run(new, end, k) == NEW + plus(k), (body, k)


def test_a_bit_operation_that_is_no_addition_is_told():
    for body, how in (("20f00f00", "bad"),                              # bic r0, r0, #15: rounds the LT's address down, not the Floor's
                      ("80f00100", None),                               # eor r0, r0, #1: the same on both
                      ("40f48040", "bad")):                             # orr r0, r0, #0x4000: a bit that only the Floor's address has set
        code, found = mov(OLD) + bytes.fromhex(body) + bytes.fromhex("0068704700bf"), {}
        derived.derived(code, 0, {4: {OLD: NEW}}, set(), found=found)
        assert {h for says in found.values() for h, _ in says} - {"same"} == ({how} if how else set()), body


@pytest.mark.parametrize("model", ["lt", "rack"])
def test_no_module_of_the_repo_adds_to_an_address_with_bits(model):
    """Every prebuilt module as the model gets it: what is left there of such places is none."""
    t, seen = build_model.Table(model), 0
    for path in sorted(glob.glob(os.path.join(FLOOR, "*.bin"))):
        name, code = os.path.basename(path), open(path, "rb").read()
        c = t.code.get(name)
        if c is None:
            continue
        changes = {}
        for k, (old, new) in c["at"].items():
            changes.setdefault(int(k.split("/")[-1], 16), {})[int(old, 16)] = int(new, 16)
        made = {int(k, 16): {int(old, 16): int(new, 16)} for k, (old, new, _) in c.get("made", {}).items()}
        found, words = {}, {o for kind, o, _, _ in build_model.places(code) if kind == "word"}
        derived.derived(code, 0, changes, words, made, found=found)
        left = {f"{o:#x}": says for o, says in found.items() if {how for how, _ in says} != {"same"}}
        assert set(left) == set(c.get("adds", {})), name
        seen += len(left)
        new = t.module(name, code, False)
        for o in left:
            assert new[int(o, 16):int(o, 16) + 2] != code[int(o, 16):int(o, 16) + 2], (name, o)
    assert seen >= 2
