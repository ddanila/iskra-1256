"""Pack instruction groups, relaxing transfers after page placement."""

from dataclasses import dataclass


@dataclass
class Group:
    line: int
    ops: list
    inline: str = ""
    original: int = 0


def size(op):
    name, _, arg = op.partition(" ")
    if op.endswith(":"):
        return 0
    if name in ("BW1", "BNW1", "BW2", "JMP", "CALL", "ADDI", "XORI", "ORI", "ANDI", "DISPATCH"):
        return 2
    if name in ("ADD", "ST") and arg.startswith("[$"):
        return 2
    return 1


def render(groups, external=None, reserved=(), base=0):
    # Boundaries between groups have ACC zero. DISPATCH via a single inline
    # vector transfers anywhere in the ROM and sets the new call bank.
    # Reserve the prefix before the first fixed byte in each page for FAST.
    # The assembly packer can still fill gaps after a fixed block.
    limits = [253] * 64
    for pc in reserved:
        limits[pc // 256] = min(limits[pc // 256], (pc & 255) - 3)
    wide = set()
    # A conditional jump to another page goes through a stub after the last
    # group of its page, so a condition that fails costs nothing extra.
    conditional = ("BW1", "BNW1", "BW2")
    for _ in range(128):
        labels = {key: pc // 256 for key, pc in (external or {}).items()}
        loc = {}
        pages = {}
        page = base // 256
        used = 0
        stubs = set()
        for i, g in enumerate(groups):
            length = 0
            far = set()
            for j, op in enumerate(g.ops):
                length += size(op)
                if (i, j) in wide:
                    name, target = op.split()
                    if name in conditional:
                        far.add(target)
                    else:
                        length += 1
            if length + 3 * len(far) > 253:
                raise ValueError(f"line {g.line}: instruction group exceeds page")
            if used + length + 3 * len(stubs | far) > limits[page]:
                if not i:
                    raise ValueError("fixed ROM overlaps startup")
                page += 1
                while page < 64 and length + 3 * len(far) > limits[page]:
                    page += 1
                if page >= 64:
                    raise ValueError("program exceeds 16 KiB ROM")
                pages[i] = page
                used = 0
                stubs = set()
            stubs |= far
            for j, op in enumerate(g.ops):
                loc[i, j] = page
                if op.endswith(":"):
                    labels[op[:-1]] = page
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

    def emit(s, generated=False):
        out.append(s if s.endswith(":") or s.startswith(".") else "    " + s)
        lines[len(out)] = dict(
            line=g.line, inline=g.inline, original=g.original, generated=generated
        )

    def jump(target):
        emit(f"DISPATCH page({target})", True)
        emit(f".byte lo({target})", True)

    stubs = {}

    def flush():
        for target, name in stubs.items():
            emit(name + ":", True)
            jump(target)
        stubs.clear()

    if base:
        g = groups[0]
        emit(f".org {base}", True)
    for i, g in enumerate(groups):
        if i in pages:
            target = f"page_{i}"
            jump(target)
            flush()
            emit(f".org {pages[i] * 256}")
            emit(target + ":")
        for j, op in enumerate(g.ops):
            if (i, j) not in wide:
                emit(op)
                continue
            name, target = op.split()
            if name == "CALL":
                if labels[target] // 32 != loc[i, j] // 32:
                    emit("BANK", True)
                emit("CALL13 " + target + " & $1FFF")
            elif name == "JMP":
                jump(target)
            else:
                emit(name + " " + stubs.setdefault(target, f"far_{i}_{j}"))
    flush()
    source = "\n".join(out) + "\n"
    return source, lines


def pack(groups):
    from .. import assembler

    source, origins = render(groups)
    lines = {i: g["line"] for i, g in origins.items()}
    data, kind, listing, _, symbols = assembler.assemble(source)
    return source, data, kind, symbols, {pc: lines[row] for pc, row in listing.items()}
