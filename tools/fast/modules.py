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
            elif re.fullmatch(r'export "[^"]+"', code):
                # On tape this line gives the name. Here the file has one.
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
    codes = {
        name: [uncommented(line).split()[:1] for line in lines]
        for name, lines in units.items()
    }
    heads = {
        name: next(
            (i for i, code in enumerate(rows) if code in (["proc"], ["segment"])),
            len(rows),
        )
        for name, rows in codes.items()
    }
    order = list(units)
    if ["segment"] in codes[entry]:
        # The libraries belong to all segments, so they stand before the first one.
        order = [*order[1:], entry]
    parts = [(name, 0, heads[name]) for name in reversed(units)]
    parts += [(name, heads[name], len(units[name])) for name in order]
    for name, start, end in parts:
        for i in range(start, end):
            combined.append(units[name][i])
            origins[len(combined)] = (name, i + 1)
    return "\n".join(combined), origins


def name_on_tape(path):
    """The name that IMPORT compares, without the folder and the type"""
    return re.match(r"\w*", PurePosixPath(path).name)[0].lower()


def in_order(entry, files):
    """The texts of the program and of what it imports, as they stand on tape. Each file
    follows those that it imports, and tells its name in its first line."""
    done = {}

    def add(name):
        for m in re.finditer(r'(?m)^\s*import "([^"]+)"', files[name]):
            path = str(PurePosixPath(name).parent / m[1])
            if path not in done:
                add(path)
        done[name] = files[name]

    # This also refuses what is missing or imports itself.
    imported(entry, files)
    add(entry)
    *others, _ = done
    names = [name_on_tape(name) for name in others]
    for name, short in zip(others, names, strict=True):
        if not 0 < len(short) <= 14 or names.count(short) > 1:
            raise ValueError(f"{name}: an imported file needs a short name of its own")
    for name, short in zip(others, names, strict=True):
        text = done[name].removesuffix("\n")
        done[name] = f'export "{short}.fast"\n{text}\n'
    return done
