"""Package the portable compiler for DAC without bundling the CLI adapters."""

import hashlib
import json
import re
import subprocess
from dataclasses import asdict
from pathlib import Path

from . import kernels
from .projects import build, libraries, read_files
from .selfhost import source
from .targets import TARGETS


SELF = (
    "The compiler for FAST is itself a FAST program here, and the source behind it on the "
    "cassette is what it compiles. Press Run. When the screen asks NEW TAPE Y/N, choose N "
    "under the CRT and send it. The new program then starts from the same cassette and "
    "leaves its result in B0, at RAM address 0020. To let the compiler compile itself, "
    "put compiler.fast behind the program instead. With imports.fast, the file that it "
    "imports goes onto the cassette too. FAST Interactive can also bring a "
    "program here that you have typed there."
)


def lessons():
    root = Path("examples/fast")
    card = dict(target="unharvard")
    itself = dict(card, opt="s", kib=64, data="gcd.fast", note=SELF)
    # DAC links to a lesson by its place, so new ones come last.
    for title, entry, libs, args, *more in [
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
        ("UnHarvard · patch an instruction", "projects/patch.asm", [], [], card),
        ("UnHarvard · Mandelbrot", "projects/mandelbrot.fast", [], [], card),
        ("UnHarvard · two segments", "projects/segments.fast", [], [], card),
        ("The Iskra compiles FAST", "self/compiler.fast", [], [], itself),
        ("An array of records", "projects/balls.fast", [], []),
        ("UnHarvard · a dungeon", "games/dungeon.fast", [], [], dict(card, kib=16)),
        ("The dungeon in the place of П7", "games/dungeon.fast", [], [], dict(kib=16)),
    ]:
        paths = [root / entry, *[root / "lib" / f"{name}.asm" for name in libs]]
        settings = dict(*more)
        files = {}
        if name := settings.get("data"):
            # The build writes the compiler, and these are what it can compile.
            files[Path(entry).name] = source()
            paths = [(root / entry).with_name(name), root / "projects/imports.fast"]
        base = dict(version=1, opt=2, kib=4, args=args)
        yield dict(
            title=title,
            entry=Path(entry).name,
            files=files | read_files(paths),
            **{**base, **settings},
        )


def compiler_files():
    """The modules that DAC calls, all that these import and what they read.

    Each has its path in this repository, so the compiler finds the same tree in DAC.
    """
    routines = kernels.FILE.relative_to(Path.cwd())
    package = {str(routines): routines.read_text()}
    waiting = ["__init__", "native", "linker", "monitor"]
    while waiting:
        path = f"tools/fast/{waiting.pop()}.py"
        if path not in package:
            text = package[path] = Path(path).read_text()
            # An import inside a function belongs to a command that DAC never calls.
            for module, names in re.findall(r"(?m)^from \.(\w*) import (.+)", text):
                waiting += [module] if module else names.split(", ")
    return dict(sorted(package.items()))


def main():
    out = Path("build/fast/export")
    out.mkdir(parents=True, exist_ok=True)
    package = compiler_files()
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
