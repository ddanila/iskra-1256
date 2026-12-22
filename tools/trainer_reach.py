"""May-reach analysis over the complete image, independent of disassembly labels.

Every set bit is a *possibility*. Dropping register/return correlations
enlarges the sets. Only absence in a checked post-fixpoint excludes a role.
"""

import hashlib
import subprocess
from collections import deque
from functools import lru_cache
from pathlib import Path

from .trainer_rom import OUT, SIZE, digest, load, next_byte, require, rom, save

ALL = (1 << 256) - 1
FLAGS = 15
CORE = Path("third_party/dac-emulation/machines/iskra1256")
INPUTS = [
    CORE / name
    for name in ("functional.c", "functional.h", "isa.h", "keyboard.c", "keyboard.h")
]
INPUTS += [
    Path(name)
    for name in (
        "cosim/trainer.h",
        "cosim/terminal.c",
        "cosim/trainer_certificate.c",
        "tools/trainer_reach.py",
        "tools/trainer_rom.py",
        "tools/trainer_coverage.py",
        "tools/decision-proofs.mjs",
    )
]
ASSUMPTIONS = [
    "Trainer power and S108 reset entries",
    "Arbitrary RAM reads, including indirect and absent memory",
    "Any I/O reply and keyboard timing",
    "Any written return slot from any reachable CALL",
    "Functional opcode and alias guards, including attempted reads",
]


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


@lru_cache(maxsize=16384)
def alu(op, operand, acc):
    results = flags = 0
    for v in bits(acc):
        if op in (32, 33, 34):
            x = (v ^ operand, v & operand, v | operand)[op - 32]
            w1 = x == 0
            w2 = (
                v + operand > 255 if op == 32 else op == 33 and v + (v & ~operand) > 255
            )
        else:
            sub = op != 35 and not op & 4
            x = (v - operand if sub else v + operand) & 255
            w1 = (v & 15) >= (operand & 15) if sub else (v & 15) + (operand & 15) > 15
            w2 = v >= operand if sub else v + operand > 255
        results |= 1 << x
        flags |= 1 << (int(w1) + 2 * int(w2))
    return results, flags


def transitions(image, pc, bank, acc, flags, roles):
    raw = image[pc]
    op = raw ^ 8 if raw in (0x33, 0x37, 0x38, 0x39, 0x3D, 0x3E) else raw
    roles[pc] |= 1
    fall = next_byte(pc, 1)
    if op <= 0x25 or 0x2C <= op <= 0x30:
        roles[fall] |= 2
        arg = image[fall]
        fall = next_byte(pc, 2)
    if op < 32:
        yield bank | op << 8 | arg, bank, acc, flags
        # A RET can only restore one of these continuations, including
        # circular stack overwrite. Forget the returning callee's registers.
        yield fall, pc & 8192, ALL, FLAGS
        return
    if op <= 35:
        acc, flags = alu(op, arg, acc)
    elif op == 0x26:
        new = 0
        for v in bits(acc):
            slot = (pc & ~255) | v
            roles[slot] |= 4
            new |= 1 << image[slot]
        acc = new
    elif op == 0x27:
        acc = ALL
    elif op == 0x28:
        acc, flags = 1, 10
    elif op == 0x29:
        acc, flags = ALL, FLAGS
    elif 0x2C <= op <= 0x2F:
        taken = (5, 10, 12, 15)[op - 0x2C]
        if op != 0x2F:
            acc = 1
        if flags & taken:
            yield (pc & ~255) | arg, bank, acc, flags & taken
        flags &= ~taken
        if not flags:
            return
    elif op == 0x30:
        for v in bits(acc):
            slot = next_byte(pc, v + 2)
            roles[slot] |= 4
            # A canonical page above 63 can only fail the next fetch.
            if arg < 64:
                yield arg << 8 | image[slot], (arg & 32) << 8, 1, flags
        return
    elif op == 0x31:
        bank = (pc & 8192) ^ 8192
    elif op in (0x35, 0x36):
        acc, flags = 1, FLAGS
    elif op in (0x25, 0x3F) or op >= 0xC0:
        acc = 1
    elif (op & 0xF8) in (0x58, 0x68):
        acc, flags = alu(op, 1 + (op & 3), acc)
        if op < 0x60:
            acc = 1
    elif op == 0x24 or op >= 0x40:
        # Project an unconstrained indirect read onto its selected field.
        if op >> 4 in (5, 6, 9, 10):
            delta = 0
            for n in range(16):
                shift = n if op >= 128 else (-n) & 255
                delta |= ((acc << shift) | (acc >> (256 - shift))) & ALL
            acc = delta
        else:
            acc = ALL
        flags = FLAGS
    else:
        # Unlisted opcodes stop. RET is accounted for at CALL.
        require(op in (0x2A, 0x2B, 0x32, 0x34, 0x3A, 0x3B, 0x3C), op)
        return
    yield fall, bank, acc, flags


def solve(image):
    states = {}
    todo = deque()
    queued = set()
    roles = bytearray(SIZE)

    def add(pc, bank, acc, flags):
        key = pc, bank
        x, y = states.get(key, (0, 0))
        if (acc & ~x) or (flags & ~y):
            states[key] = (acc | x, flags | y)
            if key not in queued:
                todo.append(key)
                queued.add(key)

    for entry in (0, 256):
        add(entry, 0, 1, 1)
    while todo:
        key = todo.popleft()
        queued.remove(key)
        for target in transitions(image, *key, *states[key], roles):
            add(*target)
    return states, roles


def check(image, states, roles, observed):
    computed = bytearray(SIZE)

    def contains(pc, bank, acc, flags):
        x, y = states.get((pc, bank), (0, 0))
        require(not (acc & ~x or flags & ~y), ("missing successor", pc, bank))

    for root in (0, 256):
        contains(root, 0, 1, 1)
    for key, state in states.items():
        for edge in transitions(image, *key, *state, computed):
            contains(*edge)
    require(computed == roles, "unaccounted ROM role")
    require(
        len(observed) == SIZE and all(not o & ~r for o, r in zip(observed, roles)),
        "trace contradicts proof",
    )


def certificate(image, states, roles):
    data = bytearray(33 * SIZE * 2)
    for (pc, bank), (acc, flags) in states.items():
        offset = (pc + 2 * bank) * 33
        data[offset : offset + 33] = acc.to_bytes(32, "little") + bytes([flags])
    subprocess.run([OUT / "certificate"], input=image + roles + data, check=True)


def dependencies():
    return {str(path): digest(path) for path in INPUTS}


def prove():
    image = rom()
    a = load("audit.json")
    require(a["rom"] == hashlib.sha256(image).hexdigest(), "different ROM")
    states, roles = solve(image)
    observed = bytearray(m | n for m, n in zip(a["roles"], a["bounded"]))
    for tag, _, addr, _ in a["attempts"]:
        observed[addr] |= 1 << "oal".index(tag)
    check(image, states, roles, observed)
    certificate(image, states, roles)
    codes = {i | shift for shift in (0, 128) for i in range(107)}
    values = {image[0xE00 + i] for i in codes}
    require(
        0x6B not in codes and 0xEB not in codes and 0 not in values, "contact mapping"
    )
    record = {
        "rom": a["rom"],
        "dependencies": dependencies(),
        "assumptions": ASSUMPTIONS,
        "states": [
            [pc, bank, hex(x), flags]
            for (pc, bank), (x, flags) in sorted(states.items())
        ],
        "roles": roles.hex(),
        "excluded": [i for i, m in enumerate(roles) if not m],
        "conditional": {
            "ordinaryContactCodes": sorted(codes),
            "translatedValues": sorted(values),
        },
    }
    save("proof.json", record)
    print(
        "Fixed point",
        len(states),
        "states",
        len(record["excluded"]),
        "excluded bytes",
        "role exclusions",
        [sum(not r & b for r in roles) for b in (1, 2, 4)],
    )


def verify(a):
    proof = load("proof.json")
    require(
        proof["rom"] == hashlib.sha256(rom()).hexdigest() == a["rom"]
        and proof["dependencies"] == dependencies()
        and proof["assumptions"] == ASSUMPTIONS,
        "proof dependencies changed",
    )
    states = {
        (pc, bank): (int(acc, 16), flags) for pc, bank, acc, flags in proof["states"]
    }
    roles = bytes.fromhex(proof["roles"])
    check(rom(), states, roles, [m | n for m, n in zip(a["roles"], a["bounded"])])
    require(
        proof["excluded"] == [i for i, m in enumerate(roles) if not m],
        "invalid exclusion list",
    )
    certificate(rom(), states, roles)
    return roles


if __name__ == "__main__":
    prove()
