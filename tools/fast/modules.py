"""Combine explicitly imported FAST procedures while retaining source positions."""

import re
from pathlib import PurePosixPath

from .syntax import uncommented


def imported(entry, files):
    """The lines of the entry file and of everything that it imports."""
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
            code = uncommented(line).strip()
            m = re.fullmatch(r'import "([^"]+\.fast)"', code)
            if m:
                path = PurePosixPath(name).parent / m[1]
                if path.is_absolute() or ".." in path.parts or str(path) not in files:
                    raise ValueError(f"{name}:{n}: missing or invalid import {m[1]}")
                load(str(path))
                line = ""
            elif code.startswith("export proc "):
                line = code[7:]
                if re.match(r"proc main\b", line):
                    raise ValueError(f"{name}:{n}: cannot export main")
            elif name != entry and code.startswith("proc "):
                raise ValueError(f"{name}:{n}: expected export proc")
            lines.append(line)
        active.remove(name)

    load(entry)
    return units


def sources(entry, files):
    units = imported(entry, files)
    unused = sorted(n for n in files if n.endswith(".fast") and n not in units)
    if unused:
        raise ValueError("unimported FAST file " + unused[0])
    origins = {0: (entry, 0)}
    combined = []
    # Declarations come before every procedure, those of a library first.
    heads = {
        name: next(
            (i for i, line in enumerate(lines) if line.strip().startswith("proc ")),
            len(lines),
        )
        for name, lines in units.items()
    }
    parts = [(name, 0, heads[name]) for name in reversed(units)]
    parts += [(name, heads[name], len(units[name])) for name in units]
    for name, start, end in parts:
        for i in range(start, end):
            combined.append(units[name][i])
            origins[len(combined)] = (name, i + 1)
    return "\n".join(combined), origins
