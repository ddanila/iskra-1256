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
from .extended_asm import baseline
from .number_bench import measure as numeric_bench, packed, signed
from .runtime import ROOT, execute, read, run, store, write

EX = Path("examples/fast")
FW = Path("build/functional")
# Released df45f62, core 0d2cb79, nominal 100 ns ticks. Keep the
# original workloads separate from exploratory cases.
RELEASE_02 = {
    "sum-5": 888,
    "sum-20": 2808,
    "fibonacci-6": 1457,
    "fibonacci-12": 2705,
    "gcd-21-15": 1200,
    "gcd-119-34": 1228,
    "primes-7": 9877,
    "primes-16": 50454,
    "bubble-4": 3487,
    "bubble-8": 13373,
    "multiply-7-9": 1168,
    "multiply-15-16": 1108,
    "checksum": 38040,
    "copy": 60482,
    "sieve-32": 18585,
    "sieve-127": 83395,
}
BASELINE = {
    "sum-5": 828,
    "sum-20": 2748,
    "fibonacci-6": 1001,
    "fibonacci-12": 1853,
    "gcd-21-15": 980,
    "gcd-119-34": 1036,
    "primes-7": 9837,
    "primes-16": 50414,
    "bubble-4": 3039,
    "bubble-8": 11781,
    "multiply-7-9": 1168,
    "multiply-15-16": 1108,
    "checksum": 37967,
    "copy": 60449,
    "sieve-32": 16397,
    "sieve-127": 74747,
}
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
    for tag in ("asm", "O0", "O2", "Os"):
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
            c = Compiler(
                (EX / f"{name}.fast").read_text(), "s" if tag == "Os" else int(tag[1])
            )
            write(c, out.parent / f"{name}-{tag}")
            stats, memory, _ = run(c, args, initial)
            stats["decisions"] = c.decisions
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


def extended():
    # Report separately from the original integer release suite.
    rows = {}

    def sample(name, src, args, want, data=b""):
        row = {"asm": baseline(EX, name, args, want, data, RESULT)}
        for level in (0, 2, "s"):
            c = Compiler(src, level)
            ram = bytearray(4096)
            ram[256 : 256 + len(data)] = data
            stats, after, _ = run(c, args, ram)
            got = after[256 : 256 + len(data)] if data else stats["result"]
            if got != want:
                raise ValueError(f"{name} O{level} gave {got}")
            row[f"O{level}"] = dict(stats, decisions=c.decisions)
        rows[name] = row

    for name, args in [
        ("gcd", (255, 1)),
        ("gcd", (255, 255)),
        ("fibonacci", (255,)),
        ("sieve", (0,)),
        ("sieve", (2,)),
    ]:
        sample(
            name + str(args),
            (EX / f"{name}.fast").read_text(),
            args,
            oracle(name, args, []) & 255,
        )
    for name, data in [
        ("ascending", bytes(range(16))),
        ("descending", bytes(reversed(range(16)))),
        ("equal", bytes([3] * 16)),
    ]:
        sample(
            name,
            (EX / "bubble.fast").read_text(),
            [len(data)],
            bytes(sorted(data)),
            data,
        )
    for expr, expected in [
        ("x * 3", 253),
        ("x / 7", 36),
        ("x shr y", 1),
        ("x shl y", 128),
    ]:
        sample(
            expr,
            f"proc main(x: byte,y: byte): byte\nreturn {expr}\nend",
            [255, 7],
            expected,
        )
    sample(
        "word boundary", "proc main(x: word): bool\nreturn x + 1 > x\nend", [65535], 0
    )
    sample(
        "pages",
        "byte a[256]\nbyte b[256]\nproc main(x: byte): byte\na[x]=9\nb[x]=7\nreturn a[x]+b[x]\nend",
        [255],
        16,
    )
    sample(
        "pressure",
        "proc main(x: byte): byte\n"
        + "".join(f"byte v{i}=x+{i}\n" for i in range(25))
        + "return "
        + "+".join(f"v{i}" for i in range(25))
        + "\nend",
        [17],
        725 & 255,
    )
    sample(
        "calls",
        "proc triple(x: byte): byte\nreturn x*3\nend\nproc main(n: byte): byte\nreturn triple(triple(n))\nend",
        [37],
        333 & 255,
    )
    return rows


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
        "baseline": dict(revision="2b02b96", core="0d2cb79", ticks=BASELINE),
        "release02": dict(revision="df45f62", core="0d2cb79", ticks=RELEASE_02),
        "extended": extended(),
        "decimal": packed(directory / "decimal"),
        "signed": signed(directory / "signed"),
        "fixed": numeric_bench(EX / "numeric", directory / "fixed"),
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
    lines.extend(
        [
            "",
            "## Release comparison in nominal µs",
            "",
            "| Case | 0.2 O2 | 0.3 O2 | Current O2 | Os |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for key, old in BASELINE.items():
        r = rows[key]
        lines.append(
            f"| {key} | {RELEASE_02[key] / 10:g} | {old / 10:g} | {r['O2']['ticks'] / 10:g} | {r['Os']['ticks'] / 10:g} |"
        )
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
    lines.extend(
        [
            "",
            "## Q4.12 and decimal, nominal µs",
            "",
            "| Kernel | Assembly | O0 | O1 | O2 | Os | П7 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name, row in (meta["signed"] | meta["fixed"] | meta["decimal"]).items():
        times = [
            f"{row[tag]['ticks'] / 10:g}"
            for tag in ("asm", "O0", "O1", "O2", "Os", "П7")
        ]
        lines.append("| " + " | ".join([name, *times]) + " |")
    for suite, limit in [("extended", 1.10), ("signed and fixed", 1.20)]:
        group = (
            meta["extended"] if suite == "extended" else meta["signed"] | meta["fixed"]
        )
        mean = math.prod(
            r["O2"]["ticks"] / r["asm"]["ticks"] for r in group.values()
        ) ** (1 / len(group))
        lines.append(
            f"\n{suite.capitalize()} geometric mean O2 / assembly is {mean:.3f}."
        )
        if mean > limit:
            raise ValueError(f"{suite} performance budget exceeded")
    (directory / "report.md").write_text("\n".join(lines) + "\n")
    regressions = [k for k, t in BASELINE.items() if rows[k]["O2"]["ticks"] > t]
    for name, row in meta["decimal"].items():
        if row["O2"]["ticks"] > 1.2 * row["asm"]["ticks"]:
            regressions.append(name)
    if regressions or math.prod(ratios) ** (1 / len(ratios)) > 1.03:
        raise ValueError(f"release performance budget exceeded: {regressions}")


if __name__ == "__main__":
    main()
