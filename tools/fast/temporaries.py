"""Leave out the temporary cells that nobody needs.

Each statement leaves an intermediate result in a cell, and the next step loads it. If nothing
reads the cell again, the value can stay in ACC, and a result that nobody reads at all needs no
instructions. This pass looks at all procedures and follows their jumps and calls.
"""

import re

from .flow import BRANCH
from .layout import size

CONDITIONS = BRANCH - {"JMP"}
LONGEST = 48
# These change only ACC, the flags and what they store.
PURE = {"ADDI", "ADDK", "SUBK", "ANDI", "ORI", "XORI"}
PURE |= {name + half for name in ("ADD", "SUB", "ST") for half in ("", ".H", ".L")}
# These name every cell that they read. The decimal instructions do not, and nobody knows where
# a DISPATCH goes.
PLAIN = (
    PURE | BRANCH | {"RET", "PAGE", "ADDK.ST", "SUBK.ST", "TABLE", "XCHG", "IO", "POLL"}
)


class Body:
    """The instructions of one procedure in order, and where control goes from each."""

    def __init__(self, groups):
        self.at = {}
        self.ops = []
        self.labels = {}
        for g in groups:
            for j, text in enumerate(g.ops):
                if text.endswith(":"):
                    self.labels[text[:-1]] = len(self.ops)
                else:
                    self.at[id(g), j] = len(self.ops)
                    self.ops.append(text)

    def next(self, i):
        name, _, target = self.ops[i].partition(" ")
        if name not in ("JMP", "RET"):
            yield i + 1
        if name in BRANCH:
            yield self.labels.get(target)

    def dead(self, cell, start, frames):
        """Whether all ways from here leave the procedure or write the cell before they read it."""
        seen, ahead = set(), [start]
        while ahead:
            i = ahead.pop()
            if i is None:
                # A jump out of the procedure
                return False
            if i in seen or i >= len(self.ops):
                continue
            seen.add(i)
            name, _, arg = self.ops[i].partition(" ")
            if name in ("CALL", "CALL13"):
                frame = frames.get(arg.removeprefix("fn_"))
                if not frame or cell in frame["used"]:
                    return False
            elif name not in PLAIN:
                return False
            elif arg == cell or cell in arg and arg.startswith("[A"):
                if name != "ST" or arg != cell:
                    return False
                continue
            ahead += self.next(i)
        return True


def pairs(groups):
    """Neighbours that belong to the same line, with nothing between them."""
    last = None
    for g in groups:
        if not g.ops:
            continue
        if last and (last.line, last.inline, last.original) == (
            g.line,
            g.inline,
            g.original,
        ):
            yield last, g
        last = g


def cells(ops):
    return {
        arg for name, _, arg in (x.partition(" ") for x in ops) if name.startswith("ST")
    }


def unused(c, groups, named):
    """Empty a group whose results nobody reads. Return whether there was one."""
    body = Body(groups)
    for i, g in enumerate(groups):
        if not g.ops or not g.ops[-1].startswith("ST"):
            continue
        if not {x.partition(" ")[0] for x in g.ops} <= PURE:
            continue
        stored = cells(g.ops)
        if stored & named or any(x.startswith("[A") for x in stored):
            continue
        following = next((h.ops[0] for h in groups[i + 1 :] if h.ops), "")
        if following.partition(" ")[0] in CONDITIONS:
            continue
        after = body.at[id(g), len(g.ops) - 1] + 1
        if all(body.dead(x, after, c.frames) for x in stored):
            g.ops = []
            return True
    return False


def forward(c, groups, named):
    """Join the next group to one that ends with a store. Return whether it did."""
    body = Body(groups)
    for a, b in pairs(groups):
        code, _, cell = a.ops[-1].partition(" ")
        if (
            code != "ST"
            or cell in named
            or cell.startswith("[A")
            or cell in ("A6", "A7")
        ):
            continue
        load = "ADD " + cell
        if b.ops[0] == load:
            rest = b.ops[1:]
            joined = a.ops[:-1] + rest
            read = 0
        elif b.ops[1:4] == ["ST A7", load, "SUB A7"] and b.ops[0].startswith("ADD [$"):
            # The other side of a difference goes first.
            other = b.ops[0][4:]
            if any(
                "A7" in x or x.startswith("CALL") or x == "ST " + other for x in a.ops
            ):
                continue
            rest = b.ops[3:]
            joined = b.ops[:2] + a.ops[:-1] + rest
            read = 2
        else:
            continue
        # A store to the last address needs the cell, and a jump the carry of the load.
        following = next((x for x in rest if not x.startswith(("ST ", "PAGE"))), "")
        if rest and rest[0].partition(" ")[0].endswith(".ST"):
            continue
        if following.partition(" ")[0] in CONDITIONS:
            continue
        if not following and not all(x.startswith("ST ") for x in rest[-1:]):
            continue
        # A group stays in one page, so a long one leaves gaps.
        if sum(map(size, joined)) > LONGEST:
            continue
        if not body.dead(cell, body.at[id(b), read] + 1, c.frames):
            continue
        b.ops = joined
        a.ops = []
        return True
    return False


def short_ends(c, groups):
    """Count first and compare then at the end of a loop whose counter nobody reads afterwards."""
    body = Body(groups)
    # A label that nothing leads to may stand between the parts.
    used = {x for op in body.ops for x in re.findall(r"\w+", op)[1:]}
    full = [
        g for g in groups if any(not x.endswith(":") or x[:-1] in used for x in g.ops)
    ]
    found = 0
    for test, step, back, end in zip(full, full[1:], full[2:], full[3:]):
        if len(test.ops) != 3 or not test.ops[1].startswith("XORI "):
            continue
        load, last, leave = test.ops
        out = leave.removeprefix("BW1 ")
        if step.ops != [load, "ADDK.ST 1"] or end.ops[0] != out + ":":
            continue
        start = back.ops[0].removeprefix("JMP ")
        cell = load.removeprefix("ADD ")
        if len(back.ops) != 1 or start == back.ops[0] or cell.startswith("[A"):
            continue
        if not body.dead(cell, body.labels[out], c.frames):
            continue
        n = int(last[5:]) + 1
        if n == 256:
            test.ops = [*step.ops, "BW2 " + out]
            step.ops = []
        else:
            test.ops = [*step.ops, load, f"XORI {n}", "BNW1 " + start]
            step.ops = back.ops = []
        found += 1
    return found


def tidy(c):
    for name, groups in c.bodies.items():
        frame = c.frames[name]
        named = {x for _, v in frame["variables"].values() for x in v}
        named |= set(frame["result"])
        found = 0
        while forward(c, groups, named) or unused(c, groups, named):
            found += 1
        if short := short_ends(c, groups):
            c.decisions.append(f"{short} loops of {name} count before they compare")
        if found:
            c.decisions.append(f"{found} temporary cells of {name} left out")
