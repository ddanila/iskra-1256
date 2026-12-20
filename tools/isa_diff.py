"""Conformance for the Lean machine. Failed inputs are retained as 48-byte records."""

import json
import subprocess
from collections import Counter

from tools.isa_entries import entries
from tools.isa_manual import CAT, ISA, LONG, OUT, ROOT, inventory

CORE = ROOT / "third_party/dac-emulation/machines/iskra1256"
BIN = ISA / "lean/.lake/build/bin/isa-batch"
TABLE = inventory()
ALIASES = {int(k, 16): int(v, 16) for k, v in CAT["aliases"].items()}


def fixture(
    op,
    arg=42,
    a=18,
    pc=0,
    bank=0,
    page=1,
    sp=1,
    mask=2,
    fill=1,
    valid=7,
    flags=2,
    reply=0,
    profile=2,
    request=1,
    polled=0,
    ram=None,
    data=42,
    ea=67,
    kib=4,
):
    return (
        bytes(
            [
                op,
                arg,
                a,
                pc & 255,
                pc >> 8,
                flags & 1,
                flags >> 1,
                bank,
                page,
                ea & 255,
                ea >> 8,
                sp,
                mask & 255,
                mask >> 8,
                52,
                0,
                request,
                data,
                valid,
                polled,
                fill,
            ]
        )
        + (bytes([fill]) * 24 if ram is None else ram)
        + bytes([reply, kib, profile])
    )


def lean(rows):
    path = OUT / "inputs.bin"
    path.write_bytes(b"".join(rows))
    subprocess.run([BIN, path, OUT / "results.bin"], check=True, timeout=100)
    output = (OUT / "results.bin").read_bytes()
    if len(output) != 39 * len(rows):
        raise ValueError("Lean framing")
    return [output[i : i + 39] for i in range(0, len(output), 39)]


def require(ok, row, detail):
    if not ok:
        (OUT / "failure.bin").write_bytes(row)
        raise ValueError(f"{row.hex()} {detail}")


def compare(rows):
    results = lean(rows)
    native = subprocess.check_output([OUT / "functional"], input=b"".join(rows), timeout=100)
    if len(native) != 35 * len(rows):
        raise ValueError("C framing")
    for j, (r, v) in enumerate(zip(rows, results, strict=True)):
        c = native[35 * j : 35 * j + 35]
        require(c == v[:35], r, (c.hex(), v.hex()))
        op = ALIASES.get(r[0], r[0])
        if op in TABLE:
            long = TABLE[op]["form"] in LONG
            expected = bytes([int(r[0] != op), op, r[1] if long else 0, 1 + long])
        else:
            expected = bytes([2, 0, 0, 0])
        require(v[35:] == expected, r, "encoding")
    return results


def examples():
    docs = list(entries())
    rows = [fixture(*bytes.fromhex(x["hex"])) for x in docs]
    for x, r, v in zip(docs, rows, compare(rows), strict=True):
        values = {
            "PC": v[1] + 256 * v[2],
            "ACC": v[3],
            "W": 16 * v[4] + v[5],
            "BANK": v[6],
            "PAGE": v[7],
            "SP": v[10],
            "TOP": v[13] + 256 * v[14],
            "IN": v[15],
            "OUT": v[16],
            "M": v[19],
            "D0": v[20],
        }
        require(v[0] == 0, r, "example failed")
        for field in x["result"].split():
            key, n = field.split("=")
            require(values[key] == int(n, 16), r, (field, values))


def corpus():
    for op in range(256):
        for arg in range(256):
            if op in (48, 56) and arg >= 64:
                continue
            yield fixture(op, arg, a=arg, pc=0x1FFE + arg % 2, flags=arg % 4, bank=arg % 2)
    for op in (32, 33, 34, 35, 36, 64):
        for a in range(256):
            for b in range(256):
                yield fixture(op, b, a, fill=b)
    for op in (38, 48, 56):
        for a in range(256):
            yield fixture(op, 63, a, pc=0x3FFF)
    for op in (0, 38, 48, 56, 59):
        for valid in range(8):
            yield fixture(op, 3, 7, valid=valid)
    for op in (51, 59):
        for sp in range(16):
            yield fixture(op, sp=sp, mask=0)
    for op in (0x78, 0xB8, 0xA8, 0xF8, 0xE8):
        for page in (0, 15, 16, 255):
            for kib in (4, 8, 16, 32, 48, 64):
                yield fixture(op, page=page, kib=kib, fill=24)
    for op in (53, 54, 61, 62):
        for a in range(256):
            for b in (0, 1, 0x99):
                yield fixture(op, a=a, fill=b)
    for op in (61, 62):
        yield fixture(op, fill=0xFF)
    yield fixture(40, request=0, polled=1)


def boundaries():
    # Unsupported domains have their own checks. Never require agreement on
    # a fabricated hardware result for an unassigned input.
    rows = [(fixture(op, profile=p), 3) for op in ALIASES for p in (0, 1)]
    rows += [
        (fixture(48, 64), 5),
        (fixture(56, 64), 5),
        (fixture(56, 64, valid=3), 2),
        (fixture(53, fill=255), 6),
        (fixture(54, fill=255), 6),
        (fixture(0xB8, page=16, profile=0), 7),
        (fixture(0, mask=65535, profile=0), 3),
    ]
    rows += [(fixture(41, reply=i), s) for i, s in enumerate([0, 0, 0, 1])]
    for (r, status), v in zip(rows, lean([r for r, _ in rows]), strict=True):
        require(v[0] == status, r, "outcome")
        if r[0] == 41 and status == 0:
            require((v[4], v[3], v[15]) == [(0, 0, 52), (1, 0, 52), (1, 3, 103)][r[45]], r, "bus")
    return len(rows)


def compile_peer(path, target):
    subprocess.run(
        [
            "cc",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            f"-I{CORE}",
            "cosim/isa_step.c",
            path,
            CORE / "keyboard.c",
            CORE / "alu.c",
            "-o",
            target,
        ],
        check=True,
    )


def mutations():
    original = (CORE / "functional.c").read_text()
    detected = []
    for name, old, new, row, field in [
        ("decoder", "op == I_XOR) m->acc ^=", "op == I_XOR) m->acc |=", fixture(32, 18), 3),
        ("flag", "a + b >= 256", "a + b > 256", fixture(35, 238), 5),
        ("address", "(m->page << 8) | m->ram[short_addr]", "m->ram[short_addr]", fixture(187), 9),
        ("stack", "stack[m->sp] = (uint16_t)next", "stack[m->sp] = pc+2", fixture(0, 1, pc=255), 14),
        ("decimal", ": value / 10;", ": value / 11;", fixture(53, a=0, fill=5), 20),
    ]:
        if original.count(old) != 1:
            raise ValueError(f"review mutation {name}")
        src = OUT / f"bad-{name}.c"
        src.write_text(original.replace(old, new))
        compile_peer(src, OUT / "mutant")
        wrong = subprocess.check_output([OUT / "mutant"], input=row)
        require(len(wrong) == 35 and wrong[field] != lean([row])[0][field], row, name)
        detected.append(name)
    return detected


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    compile_peer(CORE / "functional.c", OUT / "functional")
    examples()
    counts = Counter()
    batch = []
    for r in corpus():
        counts[f"{r[0]:02X}"] += 1
        batch.append(r)
        if len(batch) == 8192:
            compare(batch)
            batch.clear()
    if batch:
        compare(batch)
    report = {
        "examples": len(list(entries())),
        "comparisons": counts.total(),
        "encodings": dict(counts),
        "separate": boundaries(),
        "mutations": mutations(),
    }
    (OUT / "conformance.json").write_text(json.dumps(report, indent=2) + "\n")
    print("ISA conformance", report["comparisons"], "C comparisons", len(counts), "raw opcodes")


if __name__ == "__main__":
    main()
