"""Measure matching П7, resident FAST and exported native FAST kernels."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter
from functools import cache
from pathlib import Path
from statistics import geometric_mean

from ..console import display, encode
from ..fast.bench import FW
from ..fast.compiler import Compiler
from ..fast.runtime import execute, read, run
from .console_rom import RAM, build
from .controls import execute_vm, images, slot, translate
from .examples import program
from .profile import OUT
from .session import native
from .workloads import kernels


@cache
def firmware():
    return tuple((FW / name).read_bytes() for name in ("p7.bin", "valid.bin"))


def p7(lines):
    stats, _, crt = execute(
        *firmware(), bytes(4096), 0x21E5, 0x20ED, keys=b"".join(map(encode, lines))
    )
    text = display(crt).split("CЧET")[-1].replace("\r", "")
    found = re.fullmatch(r"\s*!\s*!([\d\s-]+)\s+\d+ CTOП\s*:\s*", text)
    if not found or not stats["ticks"]:
        raise ValueError(f"П7 output {text!r}")
    stats.pop("depth")
    return stats, list(map(int, found[1].split()))


def native_kernel(listing, params):
    # The exported ROM normally zeroes globals on boot. Pass fixture
    # scalars as main arguments so input setup stays outside the timer.
    source = native(listing)["files"]["main.fast"]
    for v in params:
        source = source.replace(f"word {v}=0\n", "")
    args = ", ".join(f"{v}: word" for v in params)
    source = source.replace("proc main()", f"proc main({args})")
    return source, Compiler(source, 2)


def cases(kernel, translator, vm, *, translated=None):
    params, *registers = kernel.inputs.split() or [""]
    outputs, *fields = kernel.outputs.split()
    array = outputs == "A[]"
    listing = program(kernel.body)
    initial = (
        translate(translator, listing) if translated is None else bytearray(translated)
    )
    source, compiled = native_kernel(listing, params)
    body = kernel.extract()
    for i, values in enumerate(kernel.samples, 1):
        key = f"{kernel.name}-{i}"
        expected = kernel.oracle(*values)
        if isinstance(expected, int):
            expected = [expected]
        args = (2, len(values)) if array and params else values
        setup = [f"#{x}=>{reg}" for x, reg in zip(args, registers, strict=True)]
        ram = initial.copy()
        memory = bytearray(4096)
        for v, x in zip(params, args, strict=True):
            ram[slot(v) : slot(v) + 2] = x.to_bytes(2, "little")
        if array:
            start = int(fields[0][1:])
            end = start + len(expected)
            page = compiled.global_env["arrA"][1][0] * 256
            memory[page + start : page + start + len(values)] = bytes(values)
            ram[1536 + start : 1536 + start + len(values)] = bytes(values)
            setup.extend(f"#{x}=>А{j:02}" for j, x in enumerate(values, start))
            results = [f"А{j:02}" for j in range(start, end)]
        else:
            results = fields
        prints = [
            f"#ПЕЧАТЬ({f}{'(5.0)' if f.startswith('А') else ''},)" for f in results
        ]
        lines = [
            *setup,
            '#ПЕЧАТЬ("!",)',
            *body,
            '#ПЕЧАТЬ("!",)',
            *prints,
            "#СТОП",
            "СЧЕТ",
        ]
        historical, pout = p7(lines)
        resident, rout = execute_vm(vm, ram)
        fast, nout, _ = run(compiled, args, memory)
        fast.pop("result")
        if array:
            a = list(rout[1536 + start : 1536 + end])
            b = list(nout[page + start : page + end])
        else:
            a = [int.from_bytes(rout[slot(v) : slot(v) + 2], "little") for v in outputs]
            b = [read(nout, compiled.global_env[v][1]) for v in outputs]
        words = [x % 65536 for x in expected]
        if pout != expected or a != words or b != words:
            raise ValueError((key, values, expected, pout, a, b))
        resident["codeBytes"] = (initial[RAM["work"]] - 2) * 256 + initial[RAM["state"]]
        fixture = dict(
            inputMap=kernel.inputs,
            outputMap=kernel.outputs,
            inputs=values,
            expected=expected,
            p7Source=lines,
            interactiveSource=listing,
        )
        yield (
            key,
            dict(
                kernel=kernel.name,
                file=kernel.file,
                spans=kernel.spans,
                **fixture,
                fixture=hashlib.sha256(
                    json.dumps(fixture, sort_keys=True).encode()
                ).hexdigest()[:16],
                nativeSource=source,
                p7=historical,
                resident=resident,
                native=fast,
            ),
        )


def collect():
    translator, vm = images()
    rows = {}
    for kernel in kernels():
        for key, row in cases(kernel, translator, vm):
            if key in rows:
                raise ValueError(f"{key}: duplicate workload")
            rows[key] = row
    return rows


BASELINE = Path("tests/interactive-p7.csv")
ENGINES = ("p7", "resident", "native")


def snapshot(rows, path):
    with path.open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "case",
                "fixture",
                *ENGINES,
                "lineChecks",
                "codeBytes",
                *(e + "Instructions" for e in ENGINES),
            ]
        )
        for key, row in rows.items():
            writer.writerow(
                [
                    key,
                    row["fixture"],
                    *(row[e]["ticks"] for e in ENGINES),
                    row["resident"]["lineChecks"],
                    row["resident"]["codeBytes"],
                    *(row[e]["instructions"] for e in ENGINES),
                ]
            )


def compare(rows, path):
    with path.open() as stream:
        previous = {}
        for record in csv.DictReader(stream):
            key = record["case"]
            if key in previous:
                raise ValueError(f"{key}: duplicate baseline")
            previous[key] = record
    if previous.keys() != rows.keys():
        raise ValueError(f"Different case set: {previous.keys() ^ rows.keys()}")
    slower = []
    for key, row in rows.items():
        old = previous[key]
        if old["fixture"] != row["fixture"]:
            raise ValueError(f"{key}: changed workload, review before rebasing")
        row["change"] = {e: row[e]["ticks"] / int(old[e]) - 1 for e in ENGINES}
        row["instructionDelta"] = {
            e: row[e]["instructions"] - int(old[e + "Instructions"]) for e in ENGINES
        }
        row["codeDelta"] = row["resident"]["codeBytes"] - int(old["codeBytes"])
        row["checkDelta"] = row["resident"]["lineChecks"] - int(old["lineChecks"])
        for e in ENGINES:
            if row[e]["ticks"] * 100 > int(old[e]) * 105:
                slower.append(f"{key} {e} {row['change'][e]:+.1%}")
    return slower


def summary(rows):
    by_kernel = {}
    for row in rows.values():
        by_kernel.setdefault(row["kernel"], []).append(row)
    result = {}
    for name, group in by_kernel.items():
        costs = Counter()
        for row in group:
            costs.update(row["resident"]["routineTicks"])
        hot, ticks = costs.most_common(1)[0]
        result[name] = dict(
            hottest=hot,
            hotShare=ticks / costs.total(),
            p7Speedup=geometric_mean(
                r["p7"]["ticks"] / r["resident"]["ticks"] for r in group
            ),
            nativeSpeedup=geometric_mean(
                r["p7"]["ticks"] / r["native"]["ticks"] for r in group
            ),
            checkShare=sum(r["resident"]["lineChecks"] for r in group)
            / sum(r["resident"]["ticks"] for r in group),
            change=geometric_mean(1 + r["change"]["resident"] for r in group) - 1,
        )
    return dict(
        kernels=result,
        **{
            k: geometric_mean(v[k] for v in result.values())
            for k in ("p7Speedup", "nativeSpeedup")
        },
    )


def report(rows, stats):
    lines = [
        "# П7 listing benchmarks",
        "",
        f"{len(rows)} inputs across {len(stats['kernels'])} kernels. Equal weight per kernel.",
        f"Relative to П7, Interactive runs {stats['p7Speedup']:.2f}× as fast and native FAST O2 runs {stats['nativeSpeedup']:.2f}× as fast.",
        "",
        "Each run checks the result before recording its time. Only the listed statements are timed.",
        "Change measures resident time against the saved baseline. Positive means slower.",
        "The largest ROM routine and statement check shares can overlap.",
        "",
        "| Kernel | П7 / Interactive | П7 / native | Line checks | Largest routine | Change |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, r in stats["kernels"].items():
        lines.append(
            f"| {name} | {r['p7Speedup']:.2f}× | {r['nativeSpeedup']:.2f}× | {r['checkShare']:.1%} | `{r['hottest']}` {r['hotShare']:.1%} | {r['change']:+.1%} |"
        )
    lines += [
        "",
        "## Execution in nominal microseconds",
        "",
        "| Case | Listing and lines | Inputs | П7 | Interactive | Native | П7 / Interactive | Code B | Change |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in rows.items():
        spans = ", ".join(f"{a}–{b}" for a, b in r["spans"])
        times = " | ".join(f"{r[e]['ticks'] / 10:.1f}" for e in ENGINES)
        ratio = r["p7"]["ticks"] / r["resident"]["ticks"]
        lines.append(
            f"| {name} | {r['file']} {spans} | {', '.join(map(str, r['inputs'])) or 'fixed'} | {times} | {ratio:.2f}× | {r['resident']['codeBytes']} | {r['change']['resident']:+.1%} |"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument(
        "--check", action="store_true", help="fail on any slowdown over 5 percent"
    )
    parser.add_argument(
        "--core", default="third_party/dac-emulation/machines/iskra1256"
    )
    args = parser.parse_args()
    if args.baseline.resolve() == (OUT / "p7.csv").resolve():
        parser.error("copy the generated CSV before using it as a baseline")
    rows = collect()
    snapshot(rows, OUT / "p7.csv")
    slower = compare(rows, args.baseline)
    stats = summary(rows)

    def digest(data):
        return hashlib.sha256(b"".join(data)).hexdigest()

    def revision(directory):
        return subprocess.check_output(
            ["git", "-C", directory, "rev-parse", "HEAD"], text=True
        ).strip()

    metadata = dict(
        revision=revision("."),
        core=revision(args.core),
        p7Image=digest(firmware()),
        residentImage=digest(build()[1][:2]),
        tickNs=100,
        baseline=str(args.baseline),
    )
    (OUT / "p7.json").write_text(
        json.dumps(
            dict(metadata=metadata, **stats, rows=rows), ensure_ascii=False, indent=2
        )
        + "\n"
    )
    text = report(rows, stats)
    (OUT / "p7.md").write_text(text)
    print(text.split("##")[0])
    if slower:
        print("Slowdowns over 5%\n" + "\n".join(slower))
        if args.check:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
