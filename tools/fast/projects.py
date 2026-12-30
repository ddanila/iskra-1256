"""Filesystem adapters for the portable linker."""

import json
import re
import subprocess
from pathlib import Path

from .. import assembler
from .library import SOURCE
from .linker import project


def check(source):
    layout = {}
    try:
        data, kind, lines, _, symbols = assembler.assemble(source, layout=layout)
    except ValueError as exc:
        m = re.match(r"Line (\d+):\d+: (.*)", str(exc))
        return dict(error=m[2] if m else str(exc), line=int(m[1]) if m else 1)
    return dict(
        bytes=list(data),
        kind=list(kind),
        lines={str(k): n for k, n in lines.items()},
        symbols=symbols,
        starts={k: v[1] for k, v in layout.items() if v[1]},
    )


def libraries():
    root = Path(__file__).resolve().parents[2] / "examples/fast/lib"
    names = ("console", "device", "display", "keyboard", "tape")
    names += ("fraction", "functions", "fractext", "fractcall")
    files = [*(name + ".asm" for name in names), SOURCE]
    texts = {name: (root / name).read_text() for name in files}
    texts[SOURCE] += "".join(
        (root / name).read_text() for name in ("fractions.fast", "tape.fast")
    )
    return texts


def build(spec):
    from .native import prepare

    spec = prepare({k: v for k, v in spec.items() if k != "_written"}, libraries())
    roots = [n for n in spec["files"] if n.endswith(".asm")]
    if spec["entry"].endswith(".asm"):
        roots.remove(spec["entry"])
        roots.insert(0, spec["entry"])
    rows = []
    if roots:
        result = json.loads(
            subprocess.check_output(
                ["node", "tools/fast-expand.mjs"],
                input=json.dumps(dict(files=spec["files"], roots=roots)).encode(),
            )
        )
        if error := result.get("error"):
            raise ValueError(
                f"{error.get('file')}:{error.get('line')}: {error['message']}"
            )
        rows = result["rows"]
    return project(spec, rows, check)


def read_files(paths):
    files = {}

    def add(path, name):
        if name in files:
            raise ValueError("duplicate project file " + name)
        files[name] = path.read_text()
        for inc in re.findall(
            r'(?im)^\s*(?:\.include|import)\s+"([^"]+)"', files[name]
        ):
            target = Path(name).parent / inc
            if target.is_absolute() or ".." in target.parts:
                raise ValueError("invalid include")
            if str(target) not in files:
                add(path.parent / inc, str(target))

    for p in paths:
        add(p, p.name)
    return files


def save(result, prefix):
    prefix.parent.mkdir(parents=True, exist_ok=True)
    assembler.write(prefix, result["source"])
    if "tape" in result["debug"]:
        prefix.with_suffix(".tap").write_bytes(bytes(result["debug"]["tape"]))
        prefix.with_suffix(".boot.bin").write_bytes(
            bytes(result["debug"]["loader"]).ljust(8192, b"\0")
        )
    prefix.with_suffix(".asm").write_text(result["source"])
    for key in ("link", "debug"):
        prefix.with_suffix("." + key + ".json").write_text(
            json.dumps(result[key], indent=2) + "\n"
        )
