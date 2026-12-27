"""Reproduce the native and stored-program comparisons on the same core."""

from pathlib import Path
import hashlib
import json
import math
import random
import re
import subprocess
import sys
from .. import assembler
from ..console import encode, display
from .compiler import Compiler
from .runtime import ROOT, execute, read, run, store, write

EX = Path("examples/fast")
FW = Path("build/functional")
CASES = {
    "sum": [(5,), (20,)],
    "fibonacci": [(6,), (12,)],
    "gcd": [(21, 15), (119, 34)],
    "primes": [(7,), (16,)],
    "bubble": [(4,), (8,)],
    "multiply": [(7, 9), (15, 16)],
    "checksum": [()],
    "copy": [()],
    "sieve": [(32,), (127,)],
}
RESULT = {
    "sum": "B1",
    "fibonacci": "B1",
    "gcd": "B0",
    "primes": "B1",
    "multiply": "B2",
    "checksum": "B0",
    "sieve": "B1",
}
# Input variables И00 and И01. The results are printed after timing.
PROGRAMS = {
    "sum": (
        "И01",
        """0=>И01
ЦИКЛ(И02,1,И00)
И01+И02=>И01
ЦИКЛ*""",
    ),
    "fibonacci": (
        "И01",
        """0=>И01
1=>И02
М01
И01+И02=>И04
И02=>И01
И04=>И02
И00-1=>И00
И00>0ПЕРЕХ М01""",
    ),
    "gcd": (
        "И00",
        """М01
И00=И01ПЕРЕХ М03
И00>И01ПЕРЕХ М02
И01-И00=>И01
ПЕРЕХ М01
М02
И00-И01=>И00
ПЕРЕХ М01
М03""",
    ),
    "multiply": ("И02", "И00*И01=>И02"),
    "primes": (
        "И01",
        """0=>И01
М01
И00<2ПЕРЕХ М07
И00-1=>И02
М02
И02<2ПЕРЕХ М06
И00=>И03
М03
И03<И02ПЕРЕХ М04
И03-И02=>И03
ПЕРЕХ М03
М04
И03=0ПЕРЕХ М05
И02-1=>И02
ПЕРЕХ М02
М05
0=>И02
М06
И01+И02=>И01
И00-1=>И00
ПЕРЕХ М01
М07""",
    ),
    "bubble": (
        "",
        """М01
И00<2ПЕРЕХ М04
1=>И01
М02
И01-1=>И02
АИ01<АИ02ПЕРЕХ М05
ПЕРЕХ М03
М05
АИ01=>А10
АИ02=>АИ01
А10=>АИ02
М03
И01+1=>И01
И01<И00ПЕРЕХ М02
И00-1=>И00
ПЕРЕХ М01
М04""",
    ),
}


def oracle(name, args, data):
    if name == "checksum":
        return sum(data) % 256
    if name == "copy":
        return list(data)
    n = args[0]
    if name == "bubble":
        return sorted(data[:n])
    if name == "sum":
        return n * (n + 1) // 2
    if name == "multiply":
        return math.prod(args)
    if name == "gcd":
        return math.gcd(*args)
    if name == "fibonacci":
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        return a
    return sum(all(i % j for j in range(2, math.isqrt(i) + 1)) for i in range(2, n + 1))


def control(name, args, data, out):
    result, body = PROGRAMS[name]
    setup = [f"{x}=>И{i:02}" for i, x in enumerate(args)]
    if name == "bubble":
        setup.extend(f"{x}=>А{i:02}" for i, x in enumerate(data[: args[0]]))
        result = '," ",'.join(f"А{i:02}(3.0)" for i in range(args[0]))
    lines = [
        *setup,
        'ПЕЧАТЬ("!",)',
        *body.splitlines(),
        f'ПЕЧАТЬ("!",{result},)',
        "СТОП",
    ]
    lines = ["#" + x for x in lines] + ["СЧЕТ"]
    out.with_suffix(".p7.txt").write_text("\n".join(lines) + "\n")
    keys = b"".join(map(encode, lines))
    stats, _, crt = execute(
        (FW / "p7.bin").read_bytes(),
        (FW / "valid.bin").read_bytes(),
        bytes(4096),
        0x21E5,
        0x20ED,
        keys=keys,
    )
    text = display(crt).split("CЧET")[-1].replace("\r", "")
    match = re.search(r"!\s*!([ \d]+)\n", text)
    if not match or not stats["ticks"] or "CTOП" not in text:
        raise ValueError(f"{name} П7 output {text!r}")
    nums = list(map(int, match[1].split()))
    stats["result"] = nums if name == "bubble" else nums[0]
    stats.pop("depth")
    return stats


def benchmark(name, args, out):
    rng = random.Random(1256)
    data = bytes(rng.randrange(100 if name == "bubble" else 256) for _ in range(256))
    ram = bytearray(4096)
    if name in ("checksum", "copy", "bubble"):
        ram[256:512] = data
    expected = oracle(name, args, data)
    result = {}
    for tag in ("asm", "O0", "O2"):
        initial = ram.copy()
        if tag == "asm":
            src = (EX / f"{name}.asm").read_text()
            rom, kind, _, _, symbols = assembler.assemble(src)
            for i, n in enumerate(args):
                store(initial, [f"B{i}"], n)
            stats, memory, _ = execute(rom, kind, initial, 0, symbols["DONE"])
            stats.update(
                rom=sum(map(bool, kind)),
                cells=len(set(re.findall(r"\b[AB][0-9A-F]\b", re.sub(";.*", "", src)))),
            )
            if name in RESULT:
                stats["result"] = read(memory, [RESULT[name]])
        else:
            c = Compiler((EX / f"{name}.fast").read_text(), int(tag[1]))
            write(c, out.parent / f"{name}-{tag}")
            stats, memory, _ = run(c, args, initial)
        if name == "copy":
            stats["result"] = list(memory[512:768])
        if name == "bubble":
            stats["result"] = list(memory[256 : 256 + args[0]])
        result[tag] = stats
    if name in PROGRAMS:
        result["П7"] = control(name, args, data, out)
    for tag, s in result.items():
        if s["result"] != expected:
            raise ValueError(f"{name}{args} {tag}: {s['result']} != {expected}")
    return result


def call_cost():
    """Charge all argument copies, transfer, return and result moves to the caller."""
    from .projects import build

    spec = dict(
        entry="main.fast",
        files={
            "main.fast": "extern proc multiply(a: byte, b: byte): byte\nproc main(x: byte,y: byte): byte\nreturn multiply(x,y)\nend",
            "math.asm": (EX / "lib/math.asm").read_text(),
        },
        args=[7, 9],
    )
    image = build(spec)
    symbols = image["symbols"]
    ram = bytearray(4096)
    for a, v in image["debug"]["initial"].items():
        ram[a] = v

    def measure(start, stop):
        return execute(image["bytes"], image["kind"], ram, start, stop)[0]["ticks"]

    body = symbols["MULTIPLY"]
    ret = next(
        pc
        for pc, point in image["debug"]["pcs"].items()
        if point["proc"] == "multiply" and image["bytes"][pc] == 0x3B
    )
    total = measure(symbols["FN_MAIN"], symbols["DONE"])
    inner = measure(body, ret)
    return dict(total=total, inner=inner, overhead=total - inner)


def main():
    directory = ROOT / "bench"
    directory.mkdir(exist_ok=True, parents=True)
    rows = {}
    for name, cases in CASES.items():
        for args in cases:
            key = "-".join(map(str, (name, *args)))
            r = benchmark(name, args, directory / key)
            rows[key] = r
            print(
                key, *(f"{tag} {s['ticks'] / 10:g}" for tag, s in r.items()), flush=True
            )
    core = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else "third_party/dac-emulation/machines/iskra1256"
    )
    checkout = "third_party/dac-emulation"
    rev = subprocess.check_output(
        ["git", "-C", checkout, "rev-parse", "HEAD"], text=True
    ).strip()
    if core != Path(checkout) / "machines/iskra1256":
        rev = subprocess.check_output(
            ["git", "rev-parse", "HEAD:" + checkout], text=True
        ).strip()
        for path in [*core.glob("*.h"), core / "functional.c", core / "keyboard.c"]:
            original = subprocess.check_output(
                [
                    "git",
                    "-C",
                    checkout,
                    "show",
                    rev + ":machines/iskra1256/" + path.name,
                ]
            )
            if original != path.read_bytes():
                rev = "custom"
                break
    cost = call_cost()
    meta = {
        "mixedMultiplyTicks": cost,
        "firmware": {
            f: hashlib.sha256((FW / f).read_bytes()).hexdigest()
            for f in ("p7.bin", "valid.bin")
        },
        "core": rev,
        "functionalSha256": hashlib.sha256(
            (core / "functional.c").read_bytes()
        ).hexdigest(),
        "ramKiB": 4,
        "seed": 1256,
        "rows": rows,
    }
    (directory / "results.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    )
    lines = [
        "# FAST on the 4 KiB model",
        "",
        "Nominal microseconds, excluding program entry and output.",
        "",
        "| Case | Assembly | O0 | O2 | П7 | O2 overhead | П7 / O2 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    ratios = []
    for key, r in rows.items():
        asm, slow, fast, p7 = [
            r.get(tag, {}).get("ticks", 0) / 10 for tag in ("asm", "O0", "O2", "П7")
        ]
        ratios.append(fast / asm)
        lines.append(
            f"| {key} | {asm:g} | {slow:g} | {fast:g} | {p7 or '—'} | {fast / asm - 1:+.1%} | "
            + (f"{p7 / fast:.2f}×" if p7 else "—")
            + " |"
        )
    lines += [
        "",
        f"Geometric mean O2 / assembly across input cases is {math.prod(ratios) ** (1 / len(ratios)):.3f}.",
    ]
    lines += [
        "",
        "## Native resources",
        "",
        "Each entry gives retired instructions, occupied ROM bytes, scalar RAM cells and peak call depth. Array pages are additional.",
        "",
        "| Case | Assembly | O0 | O2 | П7 instructions |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, r in rows.items():
        fields = [
            " / ".join(
                str(r[tag][k]) for k in ("instructions", "rom", "cells", "depth")
            )
            for tag in ("asm", "O0", "O2")
        ]
        lines.append(
            "| "
            + " | ".join([key, *fields, str(r.get("П7", {}).get("instructions", "—"))])
            + " |"
        )
    lines += [
        "",
        f"Library multiply(7, 9) took {cost['total'] / 10:g} µs, including {cost['overhead'] / 10:g} µs outside the routine body for argument preparation, call, return and result handling.",
        "",
        f"Emulator revision `{rev}`. See `results.json` for the ROM and validity map hashes.",
    ]
    (directory / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
