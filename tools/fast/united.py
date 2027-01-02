"""Put all segments of a program into one ROM, where `restart` jumps to the next one.

Each segment is compiled by itself, as for the card, so what they share has the same cells in
all of them and their own variables lie in the same RAM. A procedure, a table or another piece
of code that comes out the same several times stands in the ROM once.
"""

import re
from dataclasses import replace

from . import ordering
from .layout import Group, size

RESTART = ["DISPATCH 1", ".byte 0"]
# The lines of the segments must stay apart until the linker knows their files.
STRIDE = 1_000_000
# What a byte of ROM is worth, in jumps that run once. All segments share 16 KiB.
SPARE = 64


def renamed(op, names):
    return re.sub(r"\w+", lambda m: names.get(m[0], m[0]), op)


class Piece:
    """Groups that only a jump or a call enters."""

    def __init__(self, groups):
        self.groups = groups
        self.labels = [op[:-1] for g in groups for op in g.ops if op.endswith(":")]
        numbers = {label: f"#{i}" for i, label in enumerate(self.labels)}
        self.text = [renamed(op, numbers) for g in groups for op in g.ops]
        # A table has a name from a counter, and everything else one that means something.
        name = next((x for x in self.labels[:1] if not re.fullmatch(r"L\d+", x)), "")
        self.key = name, *self.text
        self.words = {word for op in self.text for word in re.findall(r"#?\w+", op)}


def pieces(groups):
    """The beginning of a segment, then its procedures, its tables and where it stops."""
    parts = [[]]
    closed = loose = False
    for g in groups:
        if not g.ops:
            continue
        # What a group runs into belongs to it, and a procedure has all that stands behind it.
        label = re.match(r"\w+:", g.ops[0])
        if closed and label and (
            loose or g.loose or not re.fullmatch(r"L\d+:", label[0])
        ):
            parts.append([])
        parts[-1].append(g)
        loose = g.loose
        closed = g.ops[-1].partition(" ")[0] in ("RET", "JMP", ".byte")
    return [Piece(part) for part in parts]


class United:
    """Stands for the compiler of a program in the linker."""

    def __init__(self, parts):
        """PARTS has the compiler of each segment."""
        if any(c.common_env != parts[0].common_env for c in parts):
            raise ValueError(
                "internal error: the segments disagree on shared variables"
            )
        self.externals = parts[0].externals
        self.decisions = [x for c in parts for x in c.decisions]
        self.sqrt_trap = any(c.sqrt_trap for c in parts)
        self.range_trap = any(c.range_trap for c in parts)
        last = len(parts) - 1
        self.pieces = [
            pieces(entered(c.groups, k == last, k)) for k, c in enumerate(parts)
        ]
        self.homes = self.settled()
        self.groups = []
        bodies = {}
        self.frames = {name: parts[0].frames[name] for name in self.externals}
        self.names = []
        for k, c in enumerate(parts):
            names = self.named(k)
            self.names.append(names)
            for i, piece in enumerate(self.pieces[k]):
                if self.homes[k][i] == (k, i):
                    # The pieces of a procedure stay together, and so do the tables of a segment.
                    label = names[piece.labels[0]]
                    if not i or label.startswith("fn_") or piece.groups[0].loose:
                        name = label.removeprefix("fn_")
                        bodies[name] = []
                    bodies[name] += [moved(g, k, names) for g in piece.groups]
                    for label in piece.labels:
                        if (
                            own := label.removeprefix("fn_")
                        ) != label and own in c.frames:
                            self.frames[names[label][3:]] = c.frames[own]
        start, *others = (name for name in bodies if not bodies[name][0].loose)
        self.groups = bodies.pop(start)
        used = sum(size(op) for g in self.groups for op in g.ops)
        main = [final("main", k) for k in range(len(parts))]
        # One segment may have most of the calls of a procedure that stands in another one, so
        # each step chooses from all that are left.
        order = ordering.arrange(others, bodies, used, main, SPARE, len(others))
        for name in order:
            self.groups += bodies.pop(name)
        # What is left goes wherever there is room.
        self.groups += [g for body in bodies.values() for g in body]
        # The result of the program is that of its last segment.
        self.ending = final("main", last)

    def settled(self):
        """The segment and the number of the piece in the ROM that stands for each one."""
        first = {}
        homes = []
        for k, part in enumerate(self.pieces):
            homes.append([first.setdefault(p.key, (k, i)) for i, p in enumerate(part)])
        # Two equal procedures differ after all if what they call does.
        changed = True
        while changed:
            changed = False
            labels = [self.named(k, homes) for k in range(len(self.pieces))]
            for k, part in enumerate(self.pieces):
                for i, piece in enumerate(part):
                    home = homes[k][i][0]
                    if any(
                        labels[k].get(x) != labels[home].get(x) for x in piece.words
                    ):
                        homes[k][i] = k, i
                        changed = True
        return homes

    def named(self, k, homes=None):
        """The name in the ROM of each label of a segment."""
        names = {}
        for piece, (home, i) in zip(self.pieces[k], (homes or self.homes)[k]):
            labels = self.pieces[home][i].labels
            names |= {x: final(y, home) for x, y in zip(piece.labels, labels)}
        return names

    def label_at(self, symbols, name):
        """The address of a label that the last segment has, or else one before it."""
        found = (names[name] for names in reversed(self.names) if name in names)
        return symbols.get(next(found, name).upper())

    @staticmethod
    def paired(symbols):
        return 0, 0

    @staticmethod
    def locations(symbols):
        return []


def final(name, k):
    return f"{name}__{k + 1}" if k else name


def entered(groups, last, k):
    """Lead each RESTART to the next segment. From the last one, the Reset address is the way
    back to the first."""
    begin = Group(0, ["start:"])
    if last:
        return [begin, *groups]
    ahead = ["JMP " + final("start", k + 1)]
    return [begin, *(replace(g, ops=ahead) if g.ops == RESTART else g for g in groups)]


def moved(g, k, names):
    """A group of the segment K with the names and the line numbers of the whole program."""
    original = g.original and g.original + k * STRIDE
    ops = [renamed(op, names) for op in g.ops]
    return replace(g, ops=ops, line=g.line + k * STRIDE, original=original)
