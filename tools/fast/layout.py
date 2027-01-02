"""Pack instruction groups, relaxing transfers after page placement."""

from dataclasses import dataclass


# The bytes of the jump at 0100 that restarts the program.
RESTART = 5
# What a page has for a program, without the jump to the next one
ROOM = 253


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


# A conditional jump to another page goes through a stub after the last group of its page, so a
# condition that fails costs nothing extra.
CONDITIONAL = "BW1", "BNW1", "BW2"


class Layout:
    """Which page each group comes to, and which jumps leave their page."""

    def __init__(self, groups, external, limits, lead, base):
        self.groups, self.limits, self.lead = groups, limits, lead
        self.external = {key: pc // 256 for key, pc in (external or {}).items()}
        self.first = base // 256
        self.sizes = [sum(map(size, g.ops)) for g in groups]
        self.labels = [[op[:-1] for op in g.ops if op.endswith(":")] for g in groups]
        loose = [i for i, g in enumerate(groups) if g.loose]
        self.loose = sorted(loose, key=lambda i: -self.sizes[i])
        # The groups of each procedure
        self.procedures = []
        for i, g in enumerate(groups):
            if not g.loose:
                if not self.procedures or self.labels[i][:1] and self.labels[i][0][:3] == "fn_":
                    self.procedures.append([])
                self.procedures[-1].append(i)
        # The transfers of each group, and the group that they lead to if it belongs to the same
        # procedure
        self.jumps = [[] for _ in groups]
        for part in [*self.procedures, self.loose]:
            inside = {x: i for i in part for x in self.labels[i] if not groups[i].loose}
            for i in part:
                for j, op in enumerate(groups[i].ops):
                    name, _, target = op.partition(" ")
                    if name in ("JMP", "CALL", *CONDITIONAL):
                        to = inside.get(target) if name != "CALL" else None
                        self.jumps[i].append((j, name, target, to))

    def limit(self, page):
        # A program that is too long may still become shorter.
        return self.limits[page] if page < 64 else ROOM

    def settle(self):
        """The long jumps and calls, and what PLACE finds with them. Those that leave a procedure
        become long until nothing changes."""
        outside = set()
        for _ in range(128):
            wide, labels, *found = self.place(outside)
            more = self.leaving(found[0], labels) - wide
            if not more:
                return wide, labels, *found
            outside |= more
        raise ValueError("unstable page layout")

    def leaving(self, loc, labels):
        """The jumps to another page and the calls to the other half of the ROM"""
        found = set()
        for i, jumps in enumerate(self.jumps):
            page = loc[i]
            for j, name, target, _ in jumps:
                other = labels[target]
                # Of a call that needs no BANK any more the reserved byte stays empty.
                if other // 32 != page // 32 if name == "CALL" else other != page:
                    found.add((i, j))
        return found

    def place(self, outside):
        """Fill the pages in order. The result has the long jumps, the page of each label and of
        each group, the groups that begin a page, the loose groups of each page, and the last
        page."""
        wide = set(outside)
        loc, pages, rooms = {}, {}, {}
        page, used, stubs = self.first, 0, set()
        for part in self.procedures:
            # The procedure moves only when one before it does, so here the jumps that it needs
            # are soon known.
            while True:
                at, begun, left, *after = self.put(part, page, used, stubs, wide)
                more = {
                    (i, j)
                    for i in part
                    for j, _, _, to in self.jumps[i]
                    if to is not None and at[to] != at[i]
                }
                if more <= wide:
                    break
                wide |= more
            loc |= at
            pages |= begun
            rooms |= left
            page, used, stubs = after
        rooms[page] = self.limit(page) - used - 3 * len(stubs)
        filled = {}
        # The rest of each page is for loose groups, the longest first.
        left = self.loose[:]
        last = page
        page = self.first
        while left:
            room = rooms.get(page, 0)
            if page > last:
                room = self.limit(page) - self.lead.get(page, 0)
            for i in left[:]:
                if self.sizes[i] <= room:
                    room -= self.sizes[i]
                    left.remove(i)
                    filled.setdefault(page, []).append(i)
                    loc[i] = page
            if room == ROOM:
                raise ValueError("instruction group exceeds page")
            page += 1
        labels = self.external | {x: loc[i] for i in loc for x in self.labels[i]}
        return wide, labels, loc, pages, filled, max(last, *filled, 0)

    def put(self, part, page, used, stubs, wide):
        """Put the groups of a procedure behind what the page has already."""
        loc, pages, rooms = {}, {}, {}
        for i, behind in zip(part, [*part[1:], None]):
            length = self.sizes[i]
            # A label goes where the code behind it goes.
            more = self.sizes[behind] if not length and behind is not None else 0
            far = set()
            for j, name, target, _ in self.jumps[i]:
                if (i, j) in wide:
                    if name in CONDITIONAL:
                        far.add(target)
                    else:
                        length += 1
            if length + 3 * len(far) > ROOM:
                line = self.groups[i].line
                raise ValueError(f"line {line}: instruction group exceeds page")
            if used + length + more + 3 * len(stubs | far) > self.limit(page):
                if not i:
                    raise ValueError("fixed ROM overlaps startup")
                rooms[page] = self.limit(page) - used - 3 * len(stubs)
                page += 1
                while (
                    self.lead.get(page, 0) + length + more + 3 * len(far)
                    > self.limit(page)
                ):
                    page += 1
                pages[i] = page
                used = self.lead.get(page, 0)
                stubs = set()
            stubs = stubs | far
            loc[i] = page
            used += length
        return loc, pages, rooms, page, used, stubs


def render(groups, external=None, reserved=(), base=0):
    """The program as assembly, and where each line of it comes from."""
    # Boundaries between groups have ACC zero. DISPATCH via a single inline
    # vector transfers anywhere in the ROM and sets the new call bank.
    # Reserve the prefix before the first fixed byte in each page for FAST.
    # The assembly packer can still fill gaps after a fixed block.
    limits = [ROOM] * 64
    for pc in reserved:
        limits[pc // 256] = min(limits[pc // 256], (pc & 255) - 3)
    # The Reset key starts the processor at 0100 with any value in ACC.
    restart = not base and not any(256 <= pc < 256 + RESTART + 3 for pc in reserved)
    lead = {1: RESTART} if restart else {}
    layout = Layout(groups, external, limits, lead, base)
    wide, labels, loc, pages, filled, end = layout.settle()
    if end >= 64 or len(pages) >= 64:
        raise ValueError("program exceeds 16 KiB ROM")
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
                if labels[target] // 32 != loc[i] // 32:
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
