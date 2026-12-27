"""Verify the resident ROM, native exports and a complete circuit edit session."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from .controls import measure
from ..fast.projects import build as link
from ..fast.runtime import execute
from ..fast.mandelbrot import grid
from ..console import display
from .console_rom import build, RAM
from .examples import EXAMPLES, program
from .session import keys, session, native, environment
from .profile import run, OUT

EDIT = program(EXAMPLES["sum"][1]) + "<LIST><RUN>4 FOR I=1 UNTIL 30\n<RUN>"
CONTROL = {
    "sum": "sum-20",
    "fibonacci": "fibonacci-12",
    "multiply": "multiply-15-16",
    "gcd": "gcd-119-34",
    "primes": "primes-16",
    "sieve": "sieve-50",
}


def replay(firmware=None, contacts=None):
    _, (data, kind, _) = firmware or build()
    if contacts is None:
        contacts = bytes(keys(EDIT))
    script = " ".join(f"{x:02x}" for x in contacts).encode()

    def trace(model):
        return subprocess.check_output(
            [
                "build/circuit/library-" + model,
                "0",
                "0",
                "0",
                "4",
                "500000",
                "1",
                "0",
                "0",
            ],
            input=data + kind + script,
            timeout=90,
        )

    reference = trace("reference")
    if reference != trace("edge"):
        raise ValueError("editor circuit mismatch")
    rows = reference.splitlines()
    out = bytes(int(x.split()[2], 16) for x in rows if x.startswith(b"D "))
    waits = [x for x in rows if x.startswith(b"W ")]
    if not out.endswith(b"210\r\n465\r\n") or len(waits) != len(contacts) + 1:
        raise ValueError("incomplete replay")
    return int(waits[-1].split()[1])


def verify(name):
    _, body, inp, want = EXAMPLES[name]
    source = program(body)
    out, ram, stats, events = session(source + "<RUN>" + inp)
    if name == "mandelbrot":
        if ram[1536:2048] != grid():
            raise ValueError("escape grid")
    elif out.strip().replace("\r", "") != want:
        raise ValueError((name, out))
    r = link(native(source))
    d = r["debug"]
    native_stats, _, crt = execute(
        r["bytes"], r["kind"], bytes(4096), 0, d["done"], contacts=list(keys(inp))
    )
    if display(crt) != out:
        raise ValueError((name, "native mismatch"))
    return dict(
        output=out,
        contacts=len(events["K"]),
        sessionTicks=stats["ticks"],
        nativeTicks=native_stats["ticks"],
        bytecode=(ram[RAM["work"]] - 2) * 256 + ram[RAM["state"]],
        depth=stats["depth"],
    )


def benchmark(text):
    # Identical cold boots, cut at entry to dispatch and the final PRINT.
    _, (data, kind, names) = build()
    stream = bytes(keys(text + "<RUN>"))

    def boundary(label):
        stats, _, _ = run(
            (data, kind, dict(names, DONE=names[label])), bytes(4096), "demo", stream
        )
        return stats["ticks"]

    start = boundary("DISPATCH")
    end = boundary("VM_PRINT")
    _, _, _, events = session(text + "<RUN><RUN><MEM>")
    a, b, c = (row[1] for row in events["K"][-3:])
    return dict(execution=end - start, translation=(b - a) - (c - b), cached=c - b)


def export():
    src, image = build()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "interactive.asm").write_text(src)
    (OUT / "interactive.rom").write_bytes(image[0])
    (OUT / "interactive.valid").write_bytes(image[1])
    catalog = dict(
        **environment(),
        rom=image[0].hex(),
        mask=image[1].hex(),
        symbols=image[2],
        sha256=hashlib.sha256(image[0] + image[1]).hexdigest(),
        programs={
            name: dict(title=title, source=program(body), input=inp)
            for name, (title, body, inp, _) in EXAMPLES.items()
        },
    )
    (OUT / "interactive.json").write_text(
        json.dumps(catalog, ensure_ascii=False) + "\n"
    )
    (OUT / "translate.mjs").write_bytes(
        Path(__file__).with_name("translate.mjs").read_bytes()
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", action="store_true")
    args = parser.parse_args()
    export()
    if args.assets:
        return
    steps = replay()
    results = {name: verify(name) for name in EXAMPLES}
    controls = json.loads((OUT / "results.json").read_text())
    for name in CONTROL:
        results[name].update(benchmark(program(EXAMPLES[name][1])))
    summary = dict(steps=steps, examples=results, **measure(controls))
    summary["mandelbrotRatio"] = (
        results["mandelbrot"]["sessionTicks"] / controls["mandelbrot"]["asm"]
    )
    summary["targetMet"] = dict(
        integer=summary["asmRatio"] <= 10,
        p7=summary["p7Speedup"] >= 20,
        mandelbrot=summary["mandelbrotRatio"] <= 3,
    )
    lines = [
        "# FAST Interactive on the resident ROM",
        "",
        f"Balanced execution / assembly {summary['asmRatio']:.2f}×. Matched П7 time / execution {summary['p7Speedup']:.2f}×. Mandelbrot session / assembly {summary['mandelbrotRatio']:.2f}×.",
        "",
        "Times in nominal microseconds. The line check is part of execution.",
        "",
    ]
    for title, group in [("Selection", "rows"), ("Additional inputs", "holdout")]:
        lines += [
            "## " + title,
            "",
            "| Case | Assembly | Native O2 | Resident | Line checks | П7 | ALGOL | FORTRAN |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for k in controls[group]:
            v = summary["cases"][k]
            lines.append(
                "| "
                + k
                + " | "
                + " | ".join(
                    f"{v[t] / 10:.1f}" if t in v else "—"
                    for t in (
                        "asm",
                        "O2",
                        "execution",
                        "lineChecks",
                        "П7",
                        "ALGOL",
                        "FORTRAN",
                    )
                )
                + " |"
            )
        lines += [""]
    lines += [
        "## Standalone keyboard examples",
        "",
        "| Program | Code B | Translation estimate | Cached RUN | Full session |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, v in results.items():
        lines.append(
            f"| {name} | {v['bytecode']} | "
            + " | ".join(
                f"{v[t] / 10:.1f}" if t in v else "—"
                for t in ("translation", "cached", "sessionTicks")
            )
            + " |"
        )
    (OUT / "resident.md").write_text("\n".join(lines) + "\n")
    (OUT / "resident.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        "Circuit",
        steps,
        "instructions. Resident / asm",
        summary["asmRatio"],
        "П7 / resident",
        summary["p7Speedup"],
    )


if __name__ == "__main__":
    main()
