"""Put the procedures in an order that keeps their loops inside one page.

A jump to another page takes three to four times as long as one inside it. Where the pages end in
a procedure depends on what stands before it. So this takes, again and again, the procedure whose
jumps cost least in the place that comes next. How often a jump runs is an estimate: a loop goes
round eight times.
"""

from collections import defaultdict

from .layout import ROOM, size

ROUNDS = 8
# A procedure stays near those that call it, since a call to the other half of the ROM takes longer.
WINDOW = 12
CONDITIONAL = "BW1", "BNW1", "BW2"


class Piece:
    """The groups of one procedure, with their lengths and the jumps between them."""

    def __init__(self, groups):
        self.groups = groups
        self.sizes = [sum(map(size, g.ops)) for g in groups]
        labels = {
            op[:-1]: i for i, g in enumerate(groups) for op in g.ops if op.endswith(":")
        }
        self.jumps = []
        self.calls = []
        for i, g in enumerate(groups):
            for op in g.ops:
                name, _, target = op.partition(" ")
                if name == "JMP" or name in CONDITIONAL:
                    self.jumps.append((i, labels.get(target), target, name != "JMP"))
                elif name.startswith("CALL"):
                    self.calls.append((i, target.removeprefix("fn_")))
        heads = {}
        for i, j, _, _ in self.jumps:
            if j is not None and j <= i:
                heads[j] = max(heads.get(j, 0), i)
        self.often = [1] * len(groups)
        for first, last in heads.items():
            for i in range(first, last + 1):
                self.often[i] *= ROUNDS
        self.known = {}

    def put(self, used):
        """The byte of a page that the procedure ends before if it begins at this one, the time
        that its jumps take then, and the bytes that they and the ends of pages take."""
        if used not in self.known:
            self.known[used] = self.placed(used)
        return self.known[used]

    def placed(self, start):
        wide = set()
        while True:
            page, used, stubs, pages = 0, start, set(), []
            for i, length in enumerate(self.sizes):
                far = set()
                for at, (_, _, target, conditional) in self.inside(i):
                    if at in wide:
                        if conditional:
                            far.add(target)
                        else:
                            length += 1
                more = 0 if length else next(iter(self.sizes[i + 1 :]), 0)
                if used + length + more + 3 * len(stubs | far) > ROOM:
                    page, used, stubs = page + 1, 0, set()
                stubs |= far
                pages.append(page)
                used += length
            more = {
                at
                for at, (i, j, _, _) in enumerate(self.jumps)
                if j is None or pages[i] != pages[j]
            }
            if more <= wide:
                break
            wide |= more
        used += 3 * len(stubs)
        cost = sum(self.often[self.jumps[at][0]] for at in wide)
        return used, cost, page * ROOM + used - start - sum(self.sizes)

    def inside(self, i):
        if not hasattr(self, "by_group"):
            self.by_group = defaultdict(list)
            for at, jump in enumerate(self.jumps):
                self.by_group[jump[0]].append((at, jump))
        return self.by_group[i]


def arrange(names, bodies, used, first=("main",), spare=0, window=WINDOW):
    """The names in another order, if USED bytes stand before the first one.

    The procedures in FIRST run once. SPARE tells how much time a byte of ROM is worth, and
    WINDOW from how many procedures each step may choose.
    """
    pieces = {name: Piece(bodies[name]) for name in names}
    # Who calls whom decides how often a procedure runs.
    runs = defaultdict(int, dict.fromkeys(first, 1))
    for name in names:
        piece = pieces[name]
        for i, callee in piece.calls:
            runs[callee] += runs[name] * piece.often[i]
    left = list(names)
    order = []
    while left:

        def price(name, used=used):
            _, cost, bytes_ = pieces[name].put(used)
            return cost * max(1, runs[name]) + spare * bytes_

        best = min(left[:window], key=price)
        used = pieces[best].put(used)[0]
        left.remove(best)
        order.append(best)
    return order
