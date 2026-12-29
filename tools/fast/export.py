"""Package the portable compiler for DAC without bundling the CLI adapters."""

import hashlib
import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from .projects import build, libraries, read_files
from .targets import TARGETS


def lessons():
    root = Path("examples/fast")
    for title, entry, libs, args, *target in [
        ("First FAST program", "sum.fast", [], [20]),
        ("Checksum comparison", "projects/compare.fast", ["memory"], []),
        ("Mixed arithmetic", "projects/mixed.fast", ["math"], []),
        ("Move with the keyboard", "projects/move.fast", ["display", "keyboard"], []),
        ("Optimization laboratory", "fibonacci.fast", [], [12]),
        ("Linked assembly", "projects/standalone.asm", ["math"], []),
        ("Signed distance", "projects/signed.fast", [], [-32768, 32767]),
        ("Fixed-point distance", "projects/fixed.fast", [], ["-1.25", "0.5"]),
        ("Packed decimal", "projects/decimal.fast", [], ["9007199254740993", "7"]),
        ("Mandelbrot", "projects/mandelbrot.fast", [], []),
        ("Decimal calculator", "projects/calculator.fast", ["keyboard", "display"], []),
        ("UnHarvard · patch an instruction", "projects/patch.asm", [], [], "unharvard"),
        ("UnHarvard · Mandelbrot", "projects/mandelbrot.fast", [], [], "unharvard"),
        ("UnHarvard · two segments", "projects/segments.fast", [], [], "unharvard"),
    ]:
        files = read_files(
            [root / entry, *[root / "lib" / f"{name}.asm" for name in libs]]
        )
        yield dict(
            title=title,
            **({"target": target[0]} if target else {}),
            entry=Path(entry).name,
            files=files,
            version=1,
            opt=2,
            kib=4,
            args=args,
        )


def main():
    out = Path("build/fast/export")
    out.mkdir(parents=True, exist_ok=True)
    package = {
        k: (Path("tools/fast") / (k + ".py")).read_text()
        for k in (
            "__init__",
            "common",
            "grammar",
            "backend",
            "arithmetic",
            "numeric",
            "functions",
            "decimal_ops",
            "modules",
            "aggregate",
            "cassette",
            "monitor",
            "targets",
            "loops",
            "flow",
            "rules",
            "compiler",
            "semantics",
            "expressions",
            "statements",
            "relocation",
            "placement",
            "segments",
            "metadata",
            "syntax",
            "layout",
            "linker",
        )
    }
    # An import inside a function belongs to a command that DAC never calls.
    needed = {
        m
        for text in package.values()
        for m in re.findall(r"(?m)^from \.(\w+) import", text)
    }
    if missing := needed - set(package):
        raise ValueError(f"the exported compiler lacks {sorted(missing)}")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    pin = subprocess.check_output(
        ["git", "rev-parse", "HEAD:third_party/dac-emulation"], text=True
    ).strip()
    from .mandelbrot import contacts

    (out / "mandelbrot-keys.json").write_text(
        json.dumps(contacts(), separators=(",", ":")) + "\n"
    )
    examples = list(lessons())
    for spec in examples:
        result = build(spec)
        spec["exampleROM"] = hashlib.sha256(bytes(result["bytes"])).hexdigest()
        # Round trip before sorting so integer addresses become JSON keys.
        metadata = json.loads(
            json.dumps([result[k] for k in ("kind", "debug", "link")])
        )
        canonical = json.dumps(
            metadata, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        spec["exampleMaps"] = hashlib.sha256(canonical.encode()).hexdigest()
    clock = list(map(int, subprocess.check_output(["build/fast/timing"]).split()))
    for name, value in [
        (
            "compiler",
            dict(
                revision=revision,
                core=pin,
                pyodide="0.27.7",
                files=package,
                libraries=libraries(),
                ticks=clock,
            ),
        ),
        ("lessons", examples),
        ("targets", {name: asdict(t) for name, t in TARGETS.items()}),
    ]:
        (out / (name + ".json")).write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        )
    (out / "iskra-toolchain.js").write_text(
        "// Exported by Iskra tools/browser.py from tools/toolchain.mjs. Edit upstream.\n"
        + Path("tools/toolchain.mjs").read_text()
    )


if __name__ == "__main__":
    main()
