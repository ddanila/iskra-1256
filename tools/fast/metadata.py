"""Validate final instructions and derive debugger and link maps."""

from .backend import PAIRS, PLANES, cell
from .numeric import encode

from .relocation import RAM, fail, check_writes


def metadata(spec, result, rows, starts, modules, positions, frames, links, compiler):
    files = spec["files"]
    c = compiler
    fast = c is not None
    rom = result["bytes"]
    kind = result["kind"]
    symbols = result["symbols"]
    pcs = {}
    procedures = {}
    crossing = []
    lines = {k: v.splitlines() for k, v in files.items()}
    for pc in sorted(starts):
        row = rows[result["lines"][str(pc)] - 1]
        name = row["proc"]
        if name in modules:
            if rom[pc] in (0x35, 0x36) and any(
                cell(x) not in modules[name].allowed for x in range(8)
            ):
                fail(row, "declare decimal accumulator writes $00 through $07")
            check_writes(modules[name], pc, rom, starts, row)
            if pc // 256 != positions[name] // 256:
                fail(row, "routine crosses page")
        if rom[pc] == 0x31:
            crossing.append(pc)
        line = row["line"]
        loc = dict(
            file=row["file"],
            line=line,
            proc=name,
            statement=f"{row['file']}:{line}",
            column=row.get("column", 1),
            endColumn=len(lines[row["file"]][line - 1]) + 1 if line else 1,
        )
        if row.get("inline"):
            loc.update(inline=row["inline"], original=row["original"])
        if row.get("originalFile"):
            loc["originalFile"] = row["originalFile"]
        if row.get("via"):
            loc["via"] = row["via"]
        if row.get("generated") or not line:
            loc["generated"] = True
        pcs[pc] = loc
        procedures.setdefault(name, dict(address=pc, bank=pc // 8192, size=0))
    for n in result["lines"].values():
        name = rows[n - 1]["proc"]
        if name in procedures:
            procedures[name]["size"] += 1
    for name, address in positions.items():
        if address not in starts:
            fail(modules[name].at, "procedure entry must be an instruction")
    initial = {}
    args = spec.get("args")
    main = frames.get("main", {})
    if args is None:
        args = [0] * len(main.get("args", []))
    if len(args) != len(main.get("args", [])):
        raise ValueError("wrong argument count for main")
    for n, (t, v) in zip(args, main.get("args", [])):
        n = encode(t, n)
        for i, x in enumerate(v):
            initial[RAM[x]] = n >> (8 * i) & 255
    depth = max(
        [main.get("depth", 0)]
        + [modules[t].frame["depth"] + 1 for _, t in links.get("", {}).values()]
    )
    if depth > 16:
        raise ValueError("stack exceeds 16")
    cells = sorted({RAM[x] for f in frames.values() for x in f["used"]})
    pages = sorted(
        {
            v[0] + i
            for f in frames.values()
            for t, v in f["variables"].values()
            for i in range(-(-v[1] // 256) if t == "array" else 1)
            if t in ("array", "matrix", "string", *PAIRS, *PLANES)
        }
    )
    link = dict(
        version=1,
        procedures=procedures,
        free=16384 - sum(map(bool, kind)),
        crossBank=crossing,
        cells=cells,
        pages=pages,
        depth=depth,
    )
    debug = dict(
        version=1,
        pcs=pcs,
        paired=c.paired(symbols) if fast else (0, 0),
        locations=c.locations(symbols) if fast else [],
        decisions=c.decisions if fast else [],
        frames=frames,
        initial=initial,
        kib=spec.get("kib", 4),
        ending=c.ending if fast else "main",
        done=c.label_at(symbols, "done") if fast else symbols.get("DONE"),
        trap=c.label_at(symbols, "trap") if fast else None,
        sqrtTrap=c.label_at(symbols, "sqrt_trap") if fast and c.sqrt_trap else None,
        ram=RAM,
        lines=result["lines"],
    )
    if fast and c.range_trap:
        debug["rangeTrap"] = c.label_at(symbols, "range_trap")
    return link, debug
