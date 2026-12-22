"""Compile a cached executable with one dependency rule per translation unit."""

import subprocess
import sys
import tempfile
from pathlib import Path


def build(target, key, *args):
    sources = [arg for arg in args if arg.endswith(".c")]
    flags = [arg for arg in args if arg not in sources]
    output = Path(target)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        objects = []
        rules = []
        for i, src in enumerate(sources):
            obj = Path(tmp) / f"{i}.o"
            objects.append(obj)
            subprocess.run(
                [*flags, "-MMD", "-MP", "-MT", target, "-c", src, "-o", obj], check=True
            )
            rules.append(obj.with_suffix(".d").read_text())
        subprocess.run([*flags, *objects, "-o", Path(tmp) / "exe"], check=True)
        dep = Path(tmp) / "deps"
        dep.write_text(
            "".join(rules)
            + f"ifeq ($(native_key),{key})\nready_native += {target}\nendif\n"
        )
        Path(tmp, "exe").replace(output)
        dep.replace(target + ".d")


if __name__ == "__main__":
    build(*sys.argv[1:])
