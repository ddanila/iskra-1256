"""Pack instruction groups, relaxing transfers after page placement."""

from dataclasses import dataclass


# The bytes of the jump at 0100 that restarts the program.
RESTART = 5


@dataclass
class Group:
    line: int
    ops: list
    inline: str = ""
    original: int = 0
    # Reached only by a call and left by RET, so it may lie anywhere.
    loose: bool = False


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
    # The Reset key starts the processor at 0100 with any value in ACC.
    restart = not base and not any(256 <= pc < 256 + RESTART + 3 for pc in reserved)
    lead = {1: RESTART} if restart else {}
    wide = set()
    loose = [i for i, g in enumerate(groups) if g.loose]
    loose.sort(key=lambda i: -sum(map(size, groups[i].ops)))
    # A conditional jump to another page goes through a stub after the last
    # group of its page, so a condition that fails costs nothing extra.
    conditional = ("BW1", "BNW1", "BW2")
    def put(i, page, loc, labels):
        for j, op in enumerate(groups[i].ops):
            loc[i, j] = page
            if op.endswith(":"):
                labels[op[:-1]] = page

    def fill(page, room, left, filled, *maps):
        """Use the rest of a page for loose groups, the longest first."""
        for i in left[:]:
            length = sum(map(size, groups[i].ops))
            if length <= room:
                room -= length
                left.remove(i)
                filled.setdefault(page, []).append(i)
                put(i, page, *maps)

    for _ in range(128):
        labels = {key: pc // 256 for key, pc in (external or {}).items()}
        loc = {}
        pages = {}
        page = base // 256
        used = 0
        stubs = set()
        left = loose[:]
        filled = {}
        maps = loc, labels

        for i, g in enumerate(groups):
            if g.loose:
                continue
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
                fill(page, limits[page] - used - 3 * len(stubs), left, filled, *maps)
                page += 1
                while (
                    page < 64
                    and lead.get(page, 0) + length + 3 * len(far) > limits[page]
                ):
                    page += 1
                if page >= 64:
                    raise ValueError("program exceeds 16 KiB ROM")
                pages[i] = page
                used = lead.get(page, 0)
                stubs = set()
            stubs |= far
            put(i, page, *maps)
            used += length
        fill(page, limits[page] - used - 3 * len(stubs), left, filled, *maps)
        while left:
            page += 1
            if page >= 64:
                raise ValueError("program exceeds 16 KiB ROM")
            fill(page, limits[page] - lead.get(page, 0), left, filled, *maps)
            if page not in filled and page not in lead and limits[page] == 253:
                raise ValueError("instruction group exceeds page")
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

    def body(i):
        for j, op in enumerate(groups[i].ops):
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

    def rest(page):
        nonlocal g
        flush()
        for i in filled.pop(page, ()):
            g = groups[i]
            body(i)

    def origin(page):
        """Begin a page. Page 1 begins with the way back to address 0."""
        emit(f".org {page * 256}")
        if lead.pop(page, 0):
            emit("ANDI 0", True)
            emit("DISPATCH 0", True)
            emit(".byte 0", True)

    if base:
        g = groups[0]
        emit(f".org {base}", True)
    page = base // 256
    for i, g in enumerate(groups):
        if g.loose:
            continue
        if i in pages:
            target = f"page_{i}"
            jump(target)
            rest(page)
            g = groups[i]
            page = pages[i]
            origin(page)
            emit(target + ":")
        body(i)
    rest(page)
    for page in sorted(filled):
        g = groups[filled[page][0]]
        origin(page)
        rest(page)
    for page in list(lead):
        origin(page)
    source = "\n".join(out) + "\n"
    return source, lines


def pack(groups):
    from .. import assembler

    source, origins = render(groups)
    lines = {i: g["line"] for i, g in origins.items()}
    data, kind, listing, _, symbols = assembler.assemble(source)
    return source, data, kind, symbols, {pc: lines[row] for pc, row in listing.items()}
