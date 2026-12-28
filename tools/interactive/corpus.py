"""Measure the same kernel in П7, typed into FAST Interactive and compiled."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from functools import cache
from pathlib import Path
from statistics import geometric_mean

from ..console import display, encode
from ..fast.bench import FW
from ..fast.runtime import execute
from .machines import OUT, compiled, stored, typed
from .rom import build
from .workloads import kernels

MARK = 33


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


def between(events):
    """Ticks from the first marker to the second, and what follows them."""
    codes = events["D"]
    first, last = [i for i, (c, _) in enumerate(codes) if c == MARK]
    text = display(bytes(c for c, _ in codes[last + 1 :]))
    return codes[last][1] - codes[first][1], list(map(int, text.split()))


@cache
def overhead(machine):
    return between(machine(f"put {MARK}\nput {MARK}")[1])[0]


def measure(machine, source):
    stats, events, ram = machine(source)
    ticks, values = between(events)
    return dict(ticks=ticks - overhead(machine), total=stats["ticks"]), values, ram


def cases(kernel):
    params, *registers = kernel.inputs.split() or [""]
    outputs, *fields = kernel.outputs.split()
    array = outputs == "A[]"
    body = kernel.body.split("; ")
    names = set(re.findall(r"\b[a-z]\b(?!\[)", kernel.body))
    for i, values in enumerate(kernel.samples, 1):
        key = f"{kernel.name}-{i}"
        expected = kernel.oracle(*values)
        if isinstance(expected, int):
            expected = [expected]
        args = (2, len(values)) if array and params else values
        setup = [f"#{x}=>{reg}" for x, reg in zip(args, registers, strict=True)]
        given = dict(zip(params.lower(), args, strict=True))
        source = [f"word {v} = {given.get(v, 0)}" for v in sorted(names)]
        if array:
            start = int(fields[0][1:])
            cells = range(start, start + len(expected))
            source += ["byte a[256]"]
            source += [f"a[{j}] = {x}" for j, x in enumerate(values, start)]
            setup.extend(f"#{x}=>А{j:02}" for j, x in enumerate(values, start))
            results = [f"А{j:02}" for j in cells]
            shown = [f"a[{j}]" for j in cells]
        else:
            results = fields
            shown = list(outputs.lower())
        source += [f"put {MARK}", *body, f"put {MARK}"]
        source = "\n".join([*source, *(f"print {x}" for x in shown)])
        lines = [
            *setup,
            '#ПЕЧАТЬ("!",)',
            *kernel.extract(),
            '#ПЕЧАТЬ("!",)',
            *(f"#ПЕЧАТЬ({f}{'(5.0)' if f.startswith('А') else ''},)" for f in results),
            "#СТОП",
            "СЧЕТ",
        ]
        historical, pout = p7(lines)
        interactive, a, ram = measure(typed, source)
        native, b, _ = measure(compiled, source)
        words = [x % 65536 for x in expected]
        if pout != expected or a != words or b != words:
            raise ValueError((key, values, expected, pout, a, b))
        interactive["storedBytes"] = stored(ram)
        fixture = dict(
            inputs=values, expected=expected, p7Source=lines, fastSource=source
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
                p7=historical,
                interactive=interactive,
                native=native,
            ),
        )


def collect():
    rows = {}
    for kernel in kernels():
        for key, row in cases(kernel):
            if key in rows:
                raise ValueError(f"{key}: duplicate workload")
            rows[key] = row
    return rows


BASELINE = Path("tests/interactive-p7.csv")
ENGINES = ("p7", "interactive", "native")


def snapshot(rows, path):
    with path.open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["case", "fixture", *ENGINES, "storedBytes"])
        for key, row in rows.items():
            writer.writerow(
                [
                    key,
                    row["fixture"],
                    *(row[e]["ticks"] for e in ENGINES),
                    row["interactive"]["storedBytes"],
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
        result[name] = dict(
            p7Speedup=geometric_mean(
                r["p7"]["ticks"] / r["interactive"]["ticks"] for r in group
            ),
            nativeSpeedup=geometric_mean(
                r["p7"]["ticks"] / r["native"]["ticks"] for r in group
            ),
            change=geometric_mean(1 + r["change"]["interactive"] for r in group) - 1,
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
        "Change measures Interactive time against the saved baseline. Positive means slower.",
        "",
        "| Kernel | П7 / Interactive | П7 / native | Change |",
        "|---|---:|---:|---:|",
    ]
    for name, r in stats["kernels"].items():
        lines.append(
            f"| {name} | {r['p7Speedup']:.2f}× | {r['nativeSpeedup']:.2f}× | {r['change']:+.1%} |"
        )
    lines += [
        "",
        "## Execution in nominal microseconds",
        "",
        "| Case | Listing and lines | Inputs | П7 | Interactive | Native | П7 / Interactive | Stored B | Change |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, r in rows.items():
        spans = ", ".join(f"{a}–{b}" for a, b in r["spans"])
        times = " | ".join(f"{r[e]['ticks'] / 10:.1f}" for e in ENGINES)
        ratio = r["p7"]["ticks"] / r["interactive"]["ticks"]
        lines.append(
            f"| {name} | {r['file']} {spans} | {', '.join(map(str, r['inputs'])) or 'fixed'} | {times} | {ratio:.2f}× | {r['interactive']['storedBytes']} | {r['change']['interactive']:+.1%} |"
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
        interactiveImage=digest(build()[1][:2]),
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
