"""Show where a FAST program spends its time, by procedure and source line."""

from collections import Counter


def read_profile(path):
    rows = (map(int, row.split()) for row in path.read_text().splitlines())
    return dict(rows)


def report(spent, debug, files, limit=20):
    """Each line includes the code generated for it, not the calls it makes."""
    total = sum(spent.values()) or 1
    procs, lines = Counter(), Counter()
    for pc, ticks in spent.items():
        at = debug["pcs"].get(pc) or debug["pcs"][str(pc)]
        procs[at["proc"]] += ticks
        lines[at["file"], at["line"]] += ticks
    rows = ["share  procedure"]
    rows += [f"{100 * n / total:4.1f}%  {name}" for name, n in procs.most_common(limit)]
    rows += ["", "share  line"]
    for (file, line), n in lines.most_common(limit):
        text = files[file].splitlines()[line - 1].strip() if line else "startup"
        rows.append(f"{100 * n / total:4.1f}%  {file}:{line}  {text}")
    return "\n".join(rows)
