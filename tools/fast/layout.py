"""Pack instruction groups, relaxing transfers after page placement."""

from dataclasses import dataclass
from .. import assembler


@dataclass
class Group:
    line: int
    ops: list


def size(op):
    name, _, arg = op.partition(" ")
    if op.endswith(":"):
        return 0
    if name in ("BW1", "BNW1", "BW2", "JMP", "CALL", "ADDI", "XORI", "ORI", "ANDI"):
        return 2
    if name in ("ADD", "ST") and arg.startswith("[$"):
        return 2
    return 1


def pack(groups):
    # Boundaries between groups have ACC zero. DISPATCH via a single inline
    # vector transfers anywhere in the ROM and sets the new call bank.
    wide = set()
    for _ in range(128):
        labels = {}
        loc = {}
        pages = []
        used = 0
        for i, g in enumerate(groups):
            length = 0
            for j, op in enumerate(g.ops):
                length += size(op)
                if (i, j) in wide:
                    length += 1 if op.startswith(("CALL ", "JMP ")) else 5
            if length > 253:
                raise ValueError(f"line {g.line}: instruction group exceeds page")
            if used + length > 253:
                pages.append(i)
                used = 0
            for j, op in enumerate(g.ops):
                loc[i, j] = len(pages)
                if op.endswith(":"):
                    labels[op[:-1]] = len(pages)
            used += length
        if len(pages) >= 64:
            raise ValueError("program exceeds 16 KiB ROM")
        old = len(wide)
        for (i, j), page in loc.items():
            name, _, target = groups[i].ops[j].partition(" ")
            if name in ("JMP", "BW1", "BNW1", "BW2", "CALL"):
                other = labels[target]
                if name == "CALL":
                    # Earlier expansions may have moved both ends into one bank.
                    # Keep the reserved byte in this case but omit BANK below.
                    if other // 32 != page // 32:
                        wide.add((i, j))
                elif other != page:
                    wide.add((i, j))
        if old == len(wide):
            break
    else:
        raise ValueError("unstable page layout")
    out = []
    lines = {}

    def emit(s):
        out.append(s if s.endswith(":") or s.startswith(".") else "    " + s)
        lines[len(out)] = g.line

    def jump(target):
        emit(f"DISPATCH page({target})")
        emit(f".byte lo({target})")

    for i, g in enumerate(groups):
        if i in pages:
            target = f"page_{i}"
            jump(target)
            emit(f".org {(pages.index(i) + 1) * 256}")
            emit(target + ":")
        for j, op in enumerate(g.ops):
            if (i, j) not in wide:
                emit(op)
                continue
            name, target = op.split()
            if name == "CALL":
                if labels[target] // 32 != loc[i, j] // 32:
                    emit("BANK")
                emit("CALL13 " + target + " & $1FFF")
            elif name == "JMP":
                jump(target)
            else:
                prefix = f"far_{i}_{j}"
                emit(name + " " + prefix)
                emit("JMP " + prefix + "_end")
                emit(prefix + ":")
                jump(target)
                emit(prefix + "_end:")
    source = "\n".join(out) + "\n"
    data, kind, listing, _, symbols = assembler.assemble(source)
    return source, data, kind, symbols, {pc: lines[row] for pc, row in listing.items()}
