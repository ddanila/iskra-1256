"""Replay sampled architectural transitions and emit independent P3/P4 checks."""

import csv
import json
import subprocess
from collections import Counter
from pathlib import Path

from cpu_diff import OUT, Access, sample
from undocumented import PAIRS

PROFILE = Path("build/isa-profile")
with Path("build/asm/isa.tsv").open() as f:
    ISA = list(csv.DictReader(f, delimiter="\t"))
alu = set()
decimal = Counter()
exceptions = []


def check(line, group, session):
    b, end, result, old, events = sample(line)
    raw = events[0].value
    op = PAIRS.get(raw,raw)
    if ISA[op]["form"] == "unknown":
        assert result == 4 and b == end and len(events) == 1
        return raw
    assert result in (0, 2, 7)
    page = b.pc & 0x3F00

    def advance(i):
        return page | ((b.pc + i) % 256)

    def read(kind, addr, mask=255):
        e = events.pop(0)
        assert e == Access(kind, addr, e.value, mask, int(kind < 3 or addr < b.size))
        assert e.present or not e.value
        return e.value

    def write(addr, value, mask=255):
        assert events.pop(0) == Access(4, addr, value, mask, int(addr < b.size))

    def vector(kind, value, y, w1, w2):
        alu.add((kind, op, b.a, value, b.w1, b.w2, y, int(w1), int(w2)))

    read(0, b.pc)
    width = int(ISA[op]["size"])
    arg = read(1, advance(1)) if width == 2 else 0
    d = {"pc": advance(width)}
    a = b.a
    if op < 32:
        sp = (b.sp + 1) % 16
        d.update(
            pc=b.bank + op * 256 + arg, sp=sp, used=b.used | 1 << sp, top=advance(2)
        )
    elif op <= 34:
        y = (a ^ arg, a & arg, a | arg)[op - 32]
        # Propagate the active-low carry through eight IP3 bit cells.
        carry = 1
        for bit in range(8):
            x, z = (~a >> bit) & 1, (~arg >> bit) & 1
            g, p = ((x & z, x | z), (x, x | (1-z)), (x & z, 1))[op - 32]
            carry = g | (p & carry)
        vector(2, arg, y, y == 0, 1 - carry)
        d.update(a=y, w1=y == 0, w2=1 - carry)
    elif op == 0x26:
        d.update(a=read(2, page + a))
    elif op == 0x27:
        d.update(a=b.inp, inp=0, out=a)
    elif op == 0x28:
        d.update(a=0, w1=1, w2=b.request)
    elif op == 0x29:
        # External device reply is outside this CPU model.
        # Status zero can be an answered fault or a timeout. Only the
        # external bus trace distinguishes these two for the boot comparison.
        assert end.w1 or end.a == 0
        d.update(a=end.a, inp=end.inp, w1=end.w1, w2=0, request=end.request, armed=end.armed)
    elif 44 <= op <= 47:
        take = (not b.w1, b.w1, b.w2, True)[op - 44]
        vector(3, 0, 0, take, 0)
        if take:
            d.update(pc=page + arg)
        if op != 47:
            d.update(a=0)
    elif op == 48:
        target = arg * 256 + read(2, advance(a + 2))
        d.update(pc=target, bank=target & 8192, a=0)
    elif op in (49, 57):
        d.update(bank=8192 - (b.pc & 8192))
    elif op == 59:
        assert b.used & (1 << b.sp)
        d.update(
            pc=b.top,
            bank=b.top & 8192,
            sp=(b.sp - 1) % 16,
            used=b.used ^ (1 << b.sp),
            top=end.top,
        )
    elif op == 63:
        d.update(a=0, page=a)
    elif op in (53, 54):
        # Polynomial representation also handles unnormalised input digits.
        off = a % 8
        base = 8 if a & 8 else 16
        sign = 1 if op == 53 else -1
        total = sign * (a >> 7)
        for i in range(8 - off):
            src = read(3, base + off + i)
            dst = read(3, i)
            for shift in (0, 4):
                unit = 10 ** (2 * i + shift // 4)
                # Exercise the raw P3 binary slice before decimal correction.
                x, z = (dst >> shift) & 15, (src >> shift) & 15
                alu.add(
                    (
                        int(sign < 0),
                        op,
                        x,
                        z,
                        0,
                        0,
                        (x + sign * z) % 256,
                        int(x >= z if sign < 0 else x + z >= 16),
                        int(sign < 0 and x >= z),
                    )
                )
                total += unit * (((dst >> shift) & 15) + sign * ((src >> shift) & 15))
                carry = total // (10 * unit)
                flag = carry >= 0 if sign < 0 else carry > 0
                d["w2" if shift else "w1"] = flag
            byte = total // (unit // 10) % 100
            write(i, 16 * (byte // 10) + byte % 10)
        # СчАО is the operand counter. It stops at RgCM's half and digit 7-offset.
        d.update(a=0, addr=(0xF0 if a & 8 else 0x70) + 7 - off)
        decimal[group + " tested"] += 1
        # §1.10 mandates transferring W1 to W2 for РгО2 subtraction.
        # Always check that rule, even when full-width no-borrow agrees.
        full_width = d["w2"]
        if op == 54 and base == 16:
            d["w2"] = d["w1"]
        if full_width != d["w2"]:
            decimal[group + " W2 alternative"] += 1
            exceptions.append([session, line])
    else:
        k = op in range(88, 96) or op in range(104, 112)
        if k:
            value = 1 + op % 4
        elif op == 35:
            value = arg
        else:
            addr = arg
            mask = 255
            if op >= 64:
                if op // 16 % 4 == 0:
                    addr = 32 + op % 16
                else:
                    addr = 24 + op % 8
                    if op & 8:
                        addr = 256 * b.page + read(3, addr)
                    mask = (255, 15, 240, 255)[op // 16 % 4]
            d.update(addr=addr)
            if op == 37 or op >= 192:
                write(
                    addr,
                    ((old if addr < b.size else 0) & ~mask)
                    | ((a * (16 if mask == 240 else 1)) & mask),
                    mask,
                )
                d.update(a=0)
            else:
                value = (read(3, addr, mask) & mask) // (16 if mask == 240 else 1)
        if "a" not in d:
            sub = not op & 4 if k else 64 <= op < 128
            vector(
                4 if k else int(sub),
                value - int(k),
                end.a if not (k and op < 96) else events[0].value,
                end.w1,
                end.w2,
            )
            y = (a - value if sub else a + value) % 256
            d.update(
                a=y,
                w1=a % 16 >= value % 16 if sub else a % 16 + value % 16 >= 16,
                w2=a >= value if sub else a + value >= 256,
            )
            if k and op < 96:
                write(b.addr % 256, y)
                d.update(addr=b.addr % 256, a=0)
    assert not events and b._replace(**d) == end, (events, b._replace(**d), end)
    return raw


def main():
    report = {}
    sessions = json.loads((PROFILE / "sessions.json").read_text())
    for name in [*sessions, "trainer boot", "p7 boot", "directed"]:
        if name == "directed":
            lines = subprocess.check_output([OUT / "boundary"]).decode().splitlines()
            group = name
        else:
            group = (
                "p7"
                if name == "p7 boot" or sessions.get(name, {}).get("group") == "П7"
                else "trainer"
            )
            lines = (PROFILE / (name + ".samples")).read_text().splitlines()[:-1]
        entry = report.setdefault(group, {"samples": 0, "opcodes": set()})
        for line in lines:
            try:
                entry["opcodes"].add(check(line, group, name))
            except Exception:
                print(name, line)
                raise
            entry["samples"] += 1
    for entry in report.values():
        entry["opcodes"] = sorted(entry["opcodes"])
    assert len(report["directed"]["opcodes"]) == 256
    with (OUT / "alu.vec").open("w") as f:
        for v in sorted(alu):
            print(*(f"{i:x}" for i in v), file=f)
    pins = {}
    for row in Path("build/vectors.txt").read_text().splitlines():
        fields = row.split()
        pins[int(fields[4], 16)] = fields[8:]
    assert len(pins) == 256 and pins[0x39] == pins[0x31]
    report["unlisted"] = {
        row["opcode"]: pins[i] for i, row in enumerate(ISA) if row["form"] == "unknown"
    }
    assert len(report["unlisted"]) == 12
    report.update(decimal=decimal, hdl=len(alu))
    (OUT / "decimal.json").write_text(json.dumps(exceptions, ensure_ascii=False))
    (OUT / "vectors.json").write_text(json.dumps(report, indent=2))
    print(decimal, len(alu))


if __name__ == "__main__":
    main()
