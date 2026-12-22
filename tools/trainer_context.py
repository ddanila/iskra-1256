"""Balanced CALL summaries and ACC/flag partitions for the trainer.

Each PC has an entry invariant and an upper bound on the state at any
matching RET. The two mutually recursive maps are solved to a fixed point.
"""

import hashlib
import subprocess
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path

from .trainer_reach import ALL, alu, bits, dependencies
from .trainer_rom import OUT, SIZE, digest, load, next_byte, require, rom, save

CELLS = (*range(24, 48), 0x31, 0x34, 0x47, 0x4D, 0x52, 0x60, 0x5E, 0x70, 0x80, 0x82)
TOP = (1 << (32 * len(CELLS))) - 1
ZERO = (0, 0, 0, 0, 0)
START = (1, 0, 0, 0, TOP)
CHECK = OUT / "context-check"


def merge(x, y):
    return (x[0] | y[0], x[1] | y[1], x[2] | y[2], x[3] | y[3], x[4] | y[4])


@lru_cache(maxsize=16384)
def write(mem, addr, field, acc):
    if addr is None:
        return TOP
    if addr not in CELLS:
        return mem
    shift = 32 * CELLS.index(addr)
    lo = hi = 0
    for v in bits(acc):
        lo |= 1 << (v & 15)
        hi |= 1 << (v >> 4)
    if field == 2:
        return (mem & ~(65535 << (shift + 16))) | (lo << (shift + 16))
    if field == 1:
        return (mem & ~(65535 << shift)) | (lo << shift)
    return (mem & ~(0xFFFFFFFF << shift)) | ((lo | hi << 16) << shift)


def read(mem, addr, field):
    v = (mem >> (32 * CELLS.index(addr))) & 0xFFFFFFFF if addr in CELLS else 0xFFFFFFFF
    if field:
        return (v >> (16 * (field - 1))) & 65535
    if v == 0xFFFFFFFF:
        return ALL
    return sum((v & 65535) << (16 * n) for n in bits(v >> 16))


@lru_cache(maxsize=8192)
def indirect_store(mem, pointer, field, acc):
    # Unknown page. Retain the old value as well as a possible page-zero
    # write, using the pre-write pointer even if it aliases the target.
    offsets = read(mem, pointer, 0)
    result = mem
    for cell in CELLS:
        if offsets >> cell & 1:
            result |= write(0, cell, field, acc)
    return result


@lru_cache(maxsize=16384)
def arithmetic(acc, values, minus):
    if acc.bit_count() > 1 and acc.bit_count() * values.bit_count() > 4096:
        union = [0] * 4
        for v in bits(acc):
            for f, m in enumerate(arithmetic(1 << v, values, minus)):
                union[f] |= m
        return tuple(union)
    out = [0] * 4
    for v in bits(acc):
        for n in bits(values):
            w1 = (v & 15) >= (n & 15) if minus else (v & 15) + (n & 15) > 15
            w2 = v >= n if minus else v + n > 255
            out[w1 + 2 * w2] |= 1 << ((v - n if minus else v + n) & 255)
    return tuple(out)


@lru_cache(maxsize=8192)
def immediate(acc, op, arg):
    out = [0] * 4
    for v in bits(acc):
        result, flags = alu(op, arg, 1 << v)
        out[flags.bit_length() - 1] |= result
    return tuple(out)


def transfer(image, pc, bank, state, roles):
    raw = image[pc]
    op = raw ^ 8 if raw in (0x33, 0x37, 0x38, 0x39, 0x3D, 0x3E) else raw
    roles[pc] |= 1
    fall = next_byte(pc, 1)
    if op <= 0x25 or 0x2C <= op <= 0x30:
        roles[fall] |= 2
        arg = image[fall]
        fall = next_byte(pc, 2)
    a = state[:4]
    mem = state[4]
    acc = a[0] | a[1] | a[2] | a[3]
    empty = tuple(int(bool(v)) for v in a)
    if op < 32:
        yield (bank | (op << 8) | arg, bank), state
        return
    if op <= 35:
        a = immediate(acc, op, arg)
    elif op == 0x26:
        out = [0] * 4
        for f, values in enumerate(a):
            for v in bits(values):
                slot = (pc & ~255) | v
                roles[slot] |= 4
                out[f] |= 1 << image[slot]
        a = out
    elif op == 0x27:
        a = tuple(ALL if v else 0 for v in a)
    elif op == 0x28:
        a = (0, 1, 0, 1)
    elif op == 0x29:
        a = (ALL,) * 4
    elif 0x2C <= op <= 0x2F:
        if op == 0x2F:
            fall = (pc & ~255) | arg
        else:
            taken = (5, 10, 12)[op - 0x2C]
            for mask, dest in [(taken, (pc & ~255) | arg), (15 ^ taken, fall)]:
                subset = tuple(v if mask & (1 << f) else 0 for f, v in enumerate(empty))
                if any(subset):
                    yield (dest, bank), (*subset, mem)
            return
    elif op == 0x30:
        for v in bits(acc):
            slot = next_byte(pc, v + 2)
            roles[slot] |= 4
            if arg < 64:
                dest = arg << 8 | image[slot]
                yield (dest, dest & 8192), (*(values >> v & 1 for values in a), mem)
        return
    elif op == 0x31:
        bank = (pc & 8192) ^ 8192
    elif op in (0x35, 0x36):
        a = (1,) * 4
    elif op == 0x3F:
        a = empty
    elif op & 0xF8 in (0x58, 0x68):
        a = immediate(acc, op, 1 + (op & 3))
        if op < 0x60:
            mem = TOP
            a = tuple(int(bool(v)) for v in a)
    elif op in (0x24, 0x25) or op >= 64:
        group = op >> 4
        if op < 64:
            addr = arg
        elif group in (4, 8, 12):
            addr = 32 + (op & 15)
        else:
            addr = None if op & 8 else 24 + (op & 7)
        field = 1 if group in (5, 9, 13) else 2 if group in (6, 10, 14) else 0
        if op == 0x25 or op >= 192:
            mem = (
                indirect_store(mem, 24 + (op & 7), field, acc)
                if addr is None
                else write(mem, addr, field, acc)
            )
            a = empty
        else:
            a = arithmetic(acc, read(mem, addr, field), 64 <= op < 128)
    else:
        return
    yield (fall, bank), (*a, mem)


def solve(image):
    states, exits = {}, {}
    uses = defaultdict(set)
    queue = deque()
    pending = set()
    roles = bytearray(SIZE)

    def schedule(key):
        if key not in pending:
            queue.append(key)
            pending.add(key)

    def join(key, state):
        old = states.get(key, ZERO)
        value = merge(old, state)
        if value != old:
            states[key] = value
            schedule(key)

    for entry in (0, 256):
        join((entry, 0), START)
    while queue:
        key = queue.popleft()
        pending.remove(key)
        pc, bank = key
        s = states[key]
        old = exits.get(key, ZERO)
        out = old
        if image[pc] in (0x3B, 0x33):
            out = merge(out, s)
        for dest, value in transfer(image, pc, bank, s, roles):
            join(dest, value)
            uses[dest].add(key)
            if image[pc] < 32:
                # A shared RET returns the state on this edge. Merging
                # unrelated incoming states here invents return values.
                returned = value if image[dest[0]] in (0x33, 0x3B) else exits.get(dest)
                if not returned:
                    continue
                dest = (next_byte(pc, 2), pc & 8192)
                value = returned
                join(dest, returned)
                uses[dest].add(key)
            out = merge(
                out, value if image[dest[0]] in (0x33, 0x3B) else exits.get(dest, ZERO)
            )
        if old != out:
            exits[key] = out
            for src in uses[key]:
                schedule(src)
    return states, exits, roles


def encode(states, exits, roles):
    size = 128 + 4 * len(CELLS)
    raw = bytearray(4 * SIZE * size)
    for index, mapping in enumerate((states, exits)):
        for (pc, bank), s in mapping.items():
            offset = (index * 2 * SIZE + pc + 2 * bank) * size
            raw[offset : offset + size] = b"".join(
                v.to_bytes(32, "little") for v in s[:4]
            ) + s[4].to_bytes(size - 128, "little")
    return bytes(roles) + raw


def prove():
    states, exits, roles = solve(rom())
    print(
        len(states),
        len(exits),
        roles.count(0),
        [hex(i) for i, v in enumerate(roles) if not v],
        flush=True,
    )
    data = encode(states, exits, roles)
    (OUT / "context.bin").write_bytes(data)
    subprocess.run([CHECK], input=rom() + data, check=True)
    save(
        "context.json",
        {
            "rom": hashlib.sha256(rom()).hexdigest(),
            "dependencies": inputs(),
            "certificate": digest(OUT / "context.bin"),
            "roles": roles.hex(),
        },
    )


def inputs():
    return dependencies() | {
        str(p): digest(p)
        for p in (
            Path(__file__).relative_to(Path.cwd()),
            Path("cosim/trainer_context.c"),
        )
    }


def verify():
    meta = load("context.json")
    data = (OUT / "context.bin").read_bytes()
    require(
        meta["dependencies"] == inputs()
        and meta["certificate"] == digest(OUT / "context.bin")
        and meta["rom"] == hashlib.sha256(rom()).hexdigest()
        and data[:SIZE].hex() == meta["roles"],
        "stale context",
    )
    subprocess.run([CHECK], input=rom() + data, check=True)
    return data[:SIZE]


def entries():
    data = (OUT / "context.bin").read_bytes()
    stride = 128 + 4 * len(CELLS)
    for n in range(2 * SIZE):
        start = SIZE + n * stride
        for f in range(4):
            pos = start + 32 * f
            mask = int.from_bytes(data[pos : pos + 32], "little")
            if mask:
                yield n % SIZE, (n // SIZE) << 13, hex(mask), 1 << f


if __name__ == "__main__":
    prove()
