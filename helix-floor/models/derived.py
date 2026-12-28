"""Addresses that a compiled module makes from another one (`add r1, r5, #0x358`, `ldr r0, [r5, #0x40]`).

exchange() in build_model.py replaces the addresses a module holds. The compiler also makes one address from another when both
are near each other on the Floor; that distance may not be the model's. derived() follows the constants through the code, the
Floor's value and the model's side by side, and lists every place where an address is made or used. bits() finds the additions
to an address that the compiler wrote as an OR or a bit insert, which only the Floor's address allows."""
import collections
import struct

import capstone
from capstone import arm

MAX_SET, MAX_STACK = 6, 64
CLOBBER = (arm.ARM_REG_R0, arm.ARM_REG_R1, arm.ARM_REG_R2, arm.ARM_REG_R3, arm.ARM_REG_R12, arm.ARM_REG_LR)
SP, LR, PC = arm.ARM_REG_SP, arm.ARM_REG_LR, arm.ARM_REG_PC
M32 = 0xFFFFFFFF
STOP = ("b", "b.w", "bx", "tbb", "tbh", "udf")
Use = collections.namedtuple("Use", "at size kind op base old new")          # kind: "value" (a register gets it) or "mem"; base: (old, new)


def _md():
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB | capstone.CS_MODE_MCLASS)
    md.detail = True
    return md


def decode(code, words):
    """{offset: instruction} by linear reading, past the words that a literal load reads; it starts again behind bad ones."""
    md, out, at = _md(), {}, 0
    while at < len(code) - 1:
        if at in words:
            at += 4
            continue
        i = next(md.disasm(code[at:at + 4], at, 1), None)
        if i is None:
            at += 2
            continue
        out[at] = i
        at += i.size
    return out


def runs(code, words):
    """The offsets of the halfwords that run: from the start, along jumps, calls and what follows a function's end (`pop {.., pc}`,
    `bx lr`, a jump), as long as it reads as code. The tables behind the code are not among them."""
    ins, seen, todo = decode(code, words), set(), [0]
    while todo:
        at = todo.pop()
        while at in ins and at not in seen:
            i = ins[at]
            seen.add(at)
            m = i.mnemonic.split(".")[0]
            if m in ("tbb", "tbh"):
                o, end, n = at + i.size, len(code), 1 + (m == "tbh")
                while o < end:
                    t = at + i.size + 2 * int.from_bytes(code[o:o + n], "little")
                    todo.append(t)
                    end, o = min(end, t), o + n
                break
            if m[0] == "b" and m not in ("bic", "bics", "bfi", "bfc", "bkpt") or m in ("cbz", "cbnz"):
                todo += [o.imm for o in i.operands if o.type == arm.ARM_OP_IMM]
            ends = m in ("b", "bx") or m in ("pop", "ldr", "mov", "ldm") and any(o.type == arm.ARM_OP_REG and o.reg == PC for o in i.operands)
            at += i.size
            if ends:                                                         # the next function, if one begins there
                while at in words or code[at:at + 2] in (b"\0\0", b"\0\xbf"):
                    at += 4 if at in words else 2
                n = ins.get(at)
                if n is None or n.mnemonic.split(".")[0] not in FIRST or at in seen:
                    break
    return seen


def leaves(code, words):
    """{offset: target} of the branches (b, bl, b<cond>, 4 bytes) that leave the module, both from its start: they reach the
    stock code by the distance from the module's own place, no address stands in the bytes."""
    ins, out = decode(code, words), {}
    for at in runs(code, words):
        i = ins[at]
        if i.mnemonic.split(".")[0] in BRANCH and i.operands and i.operands[-1].type == arm.ARM_OP_IMM:
            to = i.operands[-1].imm
            to -= (to >> 31 & 1) << 32 if to > 0 else 0
            if not 0 <= to < len(code):
                assert i.size == 4, f"{at:#x}: {i.mnemonic} {i.op_str}: a short branch out of the module"
                out[at] = to
    return out


BRANCH = {"b", "bl"} | {"b" + c for c in "eq ne hs lo mi pl vs vc hi ls ge lt gt le".split()}
# How a compiled or written function starts.
FIRST = ("push", "stmdb", "ldr", "ldrb", "ldrh", "movw", "mov", "movs", "sub", "cmp", "cbz", "cbnz", "adds", "subs", "uxtb", "uxth",
         "mrs", "cpsid", "lsls", "lsrs", "bic", "ubfx", "and", "str", "tst", "bl", "b", "add", "vpush", "vldr", "it")


def bits(op, x, y):
    """How an address that lies elsewhere on the model goes through a bit operation. x, y: the operands' [(old, new)], None if not
    known. -> None: nothing to do; "add": an addition that the compiler wrote as an OR, for on the Floor the address has zeros
    where the other number has its bits, and the model's has not; "same": an OR that is none, right on both; "bad"."""
    moved = lambda vals: any(a != b and a >= 0x10000000 for a, b in vals or ())
    if not moved(x) and not moved(y):
        return None
    if op == "orn" or op in ("orr", "eor") and moved(x) and moved(y):
        return "bad"
    if moved(y):
        x, y = y, x
    if not y:
        return {"orr": "add", "eor": "bad"}.get(op)
    f = {"orr": lambda a, b: a | b, "eor": lambda a, b: a ^ b, "and": lambda a, b: a & b, "bic": lambda a, b: a & ~b}[op]
    if op == "orr" and not any(a & c for a, _ in x for c, _ in y):
        return "add" if any(b & d for _, b in x for _, d in y) else None
    for a, b in x:
        for c, d in y:
            old, new = f(a, c), f(b, d)
            if (new - old != b - a) if old >= 0x10000000 else new != old:
                return "bad"
    return "same"


def derived(code, va, changes, words, made={}, roots=(), found=None):
    """-> [Use]. code: the Floor's module, va its place; changes: {offset of the word or the movt: {old: new}} (exchange()'s);
    words: the offsets of its literals; made: {offset: {old: new}} of instructions that make an address and are put right; roots: more offsets where code begins;
    found: gets {offset: {(bits()'s answer, the instruction)}}."""
    found = {} if found is None else found
    ins, uses, seen = decode(code, words), {}, collections.defaultdict(set)
    calls = {i.operands[0].imm for i in ins.values() if i.mnemonic in ("bl", "blx") and i.operands[0].type == arm.ARM_OP_IMM}
    todo = [(at, {}, {}, 0) for at in sorted({0, 4, 8, 12} | calls | set(roots)) if at in ins]
    done_linear = False

    def word_at(o):
        if not 0 <= o <= len(code) - 4:
            return None
        v = struct.unpack_from("<I", code, o)[0]
        return frozenset([(v, changes.get(o, {}).get(v, v))])

    def shifted(vals, op):
        kind, n = op.shift.type, op.shift.value
        if not kind:
            return vals
        f = {arm.ARM_SFT_LSL: lambda x: x << n & M32, arm.ARM_SFT_LSR: lambda x: x >> n}.get(kind)
        return frozenset((f(a), f(b)) for a, b in vals) if f and vals else None

    def both(x, y, f):
        if not x or not y or len(x) * len(y) > MAX_SET:
            return None
        return frozenset((f(a, c) & M32, f(b, d) & M32) for a, b in x for c, d in y)

    ALU = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "orr": lambda a, b: a | b, "and": lambda a, b: a & b,
           "eor": lambda a, b: a ^ b, "bic": lambda a, b: a & ~b, "rsb": lambda a, b: b - a}

    def note(i, kind, base, vals):
        for old, new in vals or ():
            new = made.get(i.address, {}).get(old, new)
            for b in base or [(None, None)]:
                uses.setdefault((i.address, kind, old, new), Use(i.address, i.size, kind, f"{i.mnemonic} {i.op_str}", b, old, new))

    while True:
        if not todo:
            if done_linear:
                break
            done_linear = True
            todo = [(at, {}, {}, 0) for at in ins if not seen[at]]
            continue
        at, regs, stack, sp = todo.pop()
        it = 0
        while at in ins:
            h = hash((sp, frozenset(regs.items()), frozenset(stack.items())))
            if h in seen[at] or len(seen[at]) > 24:
                break
            seen[at].add(h)
            i = ins[at]
            m, ops, after = i.mnemonic.split(".")[0], i.operands, at + i.size
            regs = dict(regs)
            if m.startswith("it") and len(m) <= 4 and all(c in "te" for c in m[2:]):
                it, sides, arms = len(m) - 1, [True] + [c == "t" for c in m[2:]], {True: regs, False: dict(regs)}
                at = after
                continue
            cond = it > 0
            if cond:                                                         # each side of an IT block goes on from its own values
                side = sides[len(sides) - it]
                regs = dict(arms[side])
            it = max(it - 1, 0)
            root = m
            for c in ("eq", "ne", "hs", "lo", "mi", "pl", "vs", "vc", "hi", "ls", "ge", "lt", "gt", "le"):
                if cond and root.endswith(c):
                    root = root[:-2]
                    break
            val = lambda op: (regs.get(op.reg) if op.type == arm.ARM_OP_REG else frozenset([(op.imm & M32, op.imm & M32)])
                              if op.type == arm.ARM_OP_IMM else None)
            jump, falls = [], True
            is_mem = next((o for o in ops if o.type == arm.ARM_OP_MEM), None)
            _, written = i.regs_access()
            result = {r: None for r in written}
            alu = {"addw": "add", "subw": "sub"}.get(root, root[:-1] if root.endswith("s") and root[:-1] in ALU else root)
            if root in ("b", "bx", "cbz", "cbnz", "tbb", "tbh") or i.mnemonic.startswith("b") and ops and ops[0].type == arm.ARM_OP_IMM \
                    and root not in ("bl", "blx", "bic", "bics", "bfi", "bfc"):
                imm = [o.imm for o in ops if o.type == arm.ARM_OP_IMM]
                jump = imm[-1:]
                falls = cond or root not in ("b", "bx", "tbb", "tbh")
                if root in ("tbb", "tbh"):
                    o, end, n = after, len(code), 1 + (root == "tbh")
                    while o < end:
                        t = after + 2 * int.from_bytes(code[o:o + n], "little")
                        jump.append(t)
                        end, o = min(end, t), o + n
                if root == "bx" and ops[0].reg != LR:
                    note(i, "value", None, regs.get(ops[0].reg))
            elif root in ("bl", "blx"):
                if ops[0].type == arm.ARM_OP_REG:
                    note(i, "value", None, regs.get(ops[0].reg))
                for r in CLOBBER:
                    regs.pop(r, None)
                result = {}
            elif root in ("push", "vpush"):
                n = sum(8 if i.reg_name(o.reg).startswith("d") else 4 for o in ops)
                sp -= n
                result = {}
            elif root in ("pop", "vpop"):
                sp += sum(8 if i.reg_name(o.reg).startswith("d") else 4 for o in ops)
                falls = not any(o.reg == PC for o in ops) or cond
                result = {o.reg: None for o in ops}
            elif is_mem is not None:
                mem = is_mem.mem
                if mem.base == PC and root == "ldr":
                    if ops[0].reg == PC:
                        falls = False
                    result[ops[0].reg] = word_at((at + 4 & ~3) + mem.disp)
                elif mem.base == SP:
                    slot = sp + mem.disp
                    if root == "str" and not mem.index and not i.writeback:
                        stack = dict(stack)
                        v = regs.get(ops[0].reg)
                        stack.pop(slot, None)
                        if v and len(stack) < MAX_STACK:
                            stack[slot] = v
                    elif root == "ldr" and not mem.index and not i.writeback:
                        result[ops[0].reg] = stack.get(slot)
                    elif root == "strd" and not i.writeback:
                        stack = {k: v for k, v in stack.items() if k not in (slot, slot + 4)}
                        for k in (0, 1):
                            if regs.get(ops[k].reg):
                                stack[slot + 4 * k] = regs[ops[k].reg]
                    elif root == "ldrd" and not i.writeback:
                        for k in (0, 1):
                            result[ops[k].reg] = stack.get(slot + 4 * k)
                    elif i.writeback:
                        sp += mem.disp or next((o.imm for o in ops if o.type == arm.ARM_OP_IMM), 0)
                    result.pop(SP, None)
                else:
                    base = regs.get(mem.base)
                    post = ops[-1].imm if ops[-1].type == arm.ARM_OP_IMM and i.writeback else 0
                    if base:
                        disp = -mem.disp if is_mem.subtracted and mem.disp > 0 else mem.disp
                        ea = both(base, frozenset([(disp & M32,) * 2]), ALU["add"])
                        if mem.index:
                            idx = regs.get(mem.index)
                            n = is_mem.shift.value if is_mem.shift.type == arm.ARM_SFT_LSL else mem.lshift
                            if idx:
                                ea = both(base, frozenset((a << n & M32, b << n & M32) for a, b in idx), ALU["add"])
                        note(i, "mem", base, ea)
                        if i.writeback:
                            result[mem.base] = both(base, frozenset([((disp + post) & M32,) * 2]), ALU["add"])
                    elif mem.index and regs.get(mem.index):
                        note(i, "mem", regs[mem.index], regs[mem.index])
            elif root[:3] in ("ldm", "stm", "vld", "vst"):
                if ops[0].type == arm.ARM_OP_REG and regs.get(ops[0].reg):
                    note(i, "mem", regs[ops[0].reg], regs[ops[0].reg])
            elif root == "movw":
                result = {ops[0].reg: frozenset([(ops[1].imm, ops[1].imm)])}
            elif root == "movt":
                v = regs.get(ops[0].reg)
                if v:
                    old = [(a & 0xFFFF | ops[1].imm << 16, b & 0xFFFF | ops[1].imm << 16) for a, b in v]
                    result = {ops[0].reg: frozenset((a, changes.get(at, {}).get(a, b)) for a, b in old)}
            elif root in ("mov", "movs"):
                result = {ops[0].reg: shifted(val(ops[1]), ops[1])}
                if ops[0].reg == PC:
                    falls = False
            elif root in ("mvn", "mvns"):
                v = val(ops[1])
                result = {ops[0].reg: v and frozenset((~a & M32, ~b & M32) for a, b in v)}
            elif root == "bfi":                                              # (an addition too, where the field is empty)
                v, src, lsb, wide = regs.get(ops[0].reg), regs.get(ops[1].reg), ops[2].imm, ops[3].imm
                field = ((1 << wide) - 1) << lsb
                say = bits("orr", v, frozenset([(field, field)]))
                if any((a ^ b) & field >> lsb for a, b in src or ()) or say == "same":
                    say = "bad"
                if say:
                    found.setdefault(at, set()).add((say, f"{i.mnemonic} {i.op_str}"))
                if v and not any(a & field for a, _ in v):
                    n = 1 << wide if len(v) << wide <= MAX_SET else 1        # every number in the field, or one for all
                    result = {ops[0].reg: frozenset((a + (k << lsb), b + (k << lsb)) for a, b in v for k in range(n))}
            elif root in ("lsl", "lsls") and len(ops) == 3:
                result = {ops[0].reg: both(val(ops[1]), val(ops[2]), lambda a, b: a << b if b < 32 else 0)}
            elif root in ("orn", "orns"):
                if bits("orn", val(ops[1]), val(ops[-1])):
                    found.setdefault(at, set()).add(("bad", f"{i.mnemonic} {i.op_str}"))
            elif root == "adr":
                result = {ops[0].reg: frozenset([(va + (at + 4 & ~3) + ops[1].imm,) * 2])}
            elif alu in ALU and ops[0].type == arm.ARM_OP_REG:
                x, y = (ops[0], ops[1]) if len(ops) == 2 else (ops[1], ops[2])
                if ops[0].reg == SP:
                    if y.type == arm.ARM_OP_IMM:
                        sp += y.imm if alu == "add" else -y.imm
                    result = {}
                elif x.type == arm.ARM_OP_REG and x.reg == SP:
                    result = {ops[0].reg: None}
                else:
                    a, b = val(x), shifted(val(y), y)
                    v = both(a, b, ALU[alu])
                    say = alu in ("orr", "eor", "and", "bic") and bits(alu, a, b)
                    if say:
                        found.setdefault(at, set()).add((say, f"{i.mnemonic} {i.op_str}"))
                    if say == "add":                                         # (the other number not known: followed as if it were 0)
                        v = a and b and both(a, b, ALU["add"]) or a or b
                    result = {ops[0].reg: v}
                    note(i, "value", a, v)
            fix = made.get(at)
            for r, v in result.items():
                if fix and v:
                    v = frozenset((a, fix.get(a, b)) for a, b in v)
                if v:
                    regs[r] = v
                else:
                    regs.pop(r, None)
            if cond:
                arms[side] = regs
                if not it:
                    x, y = arms[True], arms[False]
                    regs = {r: (x[r] | y[r] if r in x and r in y else x.get(r) or y[r]) for r in {**x, **y}
                            if not (r in x and r in y and len(x[r] | y[r]) > MAX_SET)}
            for t in jump:
                if t in ins:
                    todo.append((t, regs, stack, sp))
            if not falls:
                break
            at = after
    return sorted(set(uses.values()), key=lambda u: (u.at, u.kind, u.old, u.new))
