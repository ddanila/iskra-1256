"""Combine explicitly imported FAST procedures while retaining source positions."""

import re
from pathlib import PurePosixPath


def sources(entry, files):
    active = set()
    units = {}

    def load(name):
        if name in active:
            raise ValueError(f"{name}:1: circular FAST import")
        if name in units:
            return
        if len(active) >= 64:
            raise ValueError("FAST imports nested too deeply")
        active.add(name)
        lines = units[name] = []
        for n, line in enumerate(files[name].splitlines(), 1):
            code = line.split("//")[0].strip()
            m = re.fullmatch(r'import "([^"]+\.fast)"', code)
            if m:
                path = PurePosixPath(name).parent / m[1]
                if path.is_absolute() or ".." in path.parts or str(path) not in files:
                    raise ValueError(f"{name}:{n}: missing or invalid import {m[1]}")
                load(str(path))
                line = ""
            elif code.startswith("export proc "):
                line = code[7:]
                if re.match(r"proc main\(", line):
                    raise ValueError(f"{name}:{n}: cannot export main")
            elif name != entry and code.startswith("proc "):
                raise ValueError(f"{name}:{n}: expected export proc")
            lines.append(line)
        active.remove(name)

    load(entry)
    unused = sorted(n for n in files if n.endswith(".fast") and n not in units)
    if unused:
        raise ValueError("unimported FAST file " + unused[0])
    origins = {0: (entry, 0)}
    combined = []
    for name, lines in units.items():
        for i, line in enumerate(lines, 1):
            combined.append(line)
            origins[len(combined)] = (name, i)
    return "\n".join(combined), origins
