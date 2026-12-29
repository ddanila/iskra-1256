"""Split a program into segments, which the UnHarvard card holds one after another.

What stands before the first `segment` belongs to every segment. Its variables keep their
cells and values from one segment to the next. docs/fast.md describes the rules.
"""

import re

from .syntax import uncommented
from .targets import resolve


def split(spec):
    """The text of the entry file for each segment, or nothing for a program without
    them. Lines of the others are empty, so that every line keeps its number."""
    entry = spec["entry"]
    if not entry.endswith(".fast"):
        return []
    lines = spec["files"].get(entry, "").splitlines()
    codes = [uncommented(line).strip() for line in lines]
    marks = [i for i, code in enumerate(codes) if code == "segment"]
    if not marks:
        return []
    if not resolve(spec.get("target", "rom")).cassette:
        raise ValueError(f"{entry}:{marks[0] + 1}: segments need the unharvard target")
    for i, code in enumerate(codes):
        if i > marks[0] and re.match(r"(import|extern)\s", code):
            raise ValueError(f"{entry}:{i + 1}: expected {code.split()[0]} above")
        if i < marks[0] and re.match(r"proc\s+main\s*\(", code):
            raise ValueError(f"{entry}:{i + 1}: main belongs to a segment")
    texts = []
    for start, end in zip(marks, [*marks[1:], len(lines)]):
        kept = [*range(marks[0]), *range(start, end)]
        text = [""] * len(lines)
        for i in kept:
            text[i] = lines[i]
        texts.append("\n".join(text))
    return texts


def join(parts):
    """One result with one cassette. The first segment starts the program, and the last
    one ends it."""
    shared = [part.pop("shared") for part in parts]
    if any(cells != shared[0] for cells in shared):
        raise ValueError("internal error: the segments disagree on shared variables")
    tape = [n for part in parts for n in part["debug"]["tape"]]
    parts[0]["debug"]["tape"] = tape
    return dict(parts[0], segments=parts[1:])
