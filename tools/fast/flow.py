"""Instruction-level control flow for isolated FAST frames.

Each vertex is a single-instruction basic block. Branches clear ACC, and
K.ST consumes the address retained by the preceding arithmetic operation.
"""

from dataclasses import dataclass
from collections import deque
from .layout import size

BRANCH = {"BNW1", "BW1", "BW2", "JMP"}
TIMES = {
    "ADDI": 26,
    "XORI": 28,
    "ORI": 28,
    "ANDI": 28,
    "PAGE": 13,
    "ADDK": 13,
    "SUBK": 13,
    "RET": 16,
    **dict.fromkeys(BRANCH, 28),
}


@dataclass(frozen=True)
class Op:
    code: str
    arg: str
    line: int
    length: int
    ticks: int
    uses: frozenset
    defs: frozenset

    @classmethod
    def parse(cls, text, line, last):
        code, _, arg = text.partition(" ")
        reads = set()
        writes = set()
        ticks = TIMES.get(code, 20)
        if code in ("ADD", "ST", "SUB"):
            if arg.startswith("[A"):
                reads.update(("PAGE", arg[1:3]))
                ticks = 36 if code == "ST" else 40
            elif arg.startswith("[$"):
                ticks = 32 if code == "ST" else 34
            (writes if code == "ST" else reads).add(arg)
            writes.add("address")
        if code.endswith(".ST"):
            reads.add("address")
            writes.add(last)
        if code == "PAGE":
            writes.add("PAGE")
        if code in ("BNW1", "BW1", "BW2"):
            reads.add(code[-2:])
        if code.startswith(("ADD", "SUB")):
            writes.update(("W1", "W2"))
        if code in ("ANDI", "ORI", "XORI"):
            writes.update(("W1", "W2"))
        if code not in BRANCH and code != "RET":
            reads.add("ACC")
        if code != "RET":
            writes.add("ACC")
        return cls(
            code, arg, line, size(text), ticks, frozenset(reads), frozenset(writes)
        )


def optimize(c):
    groups = c.bodies["main"]
    locations = []
    labels = {}
    ops = []
    last = None
    for g in groups:
        for j, text in enumerate(g.ops):
            if text.endswith(":"):
                labels[text[:-1]] = len(ops)
                continue
            op = Op.parse(text, g.line, last)
            if op.code not in TIMES and op.code not in (
                "ADD",
                "ST",
                "SUB",
                "ADDK.ST",
                "SUBK.ST",
            ):
                return
            if op.code.endswith(".ST") and last is None:
                return
            last = op.arg if op.code == "ADD" else None
            locations.append((g, j))
            ops.append(op)
    count = len(ops)
    pred = [set() for _ in ops]
    succ = [set() for _ in ops]
    for i, op in enumerate(ops):
        if op.code != "JMP" and i + 1 < count:
            succ[i].add(i + 1)
        if op.code in BRANCH:
            if op.arg not in labels:
                return
            succ[i].add(labels[op.arg])
        for j in succ[i]:
            pred[j].add(i)
    frame = c.frames["main"]
    keep = set(frame["result"])
    for t, v in c.global_env.values():
        if t != "array":
            keep.update(v)
    live = [set() for _ in ops]
    queue = deque(reversed(range(count)))
    while queue:
        i = queue.popleft()
        out = set().union(*(live[j] for j in succ[i]))
        if i == labels["done"]:
            out.update(keep)
        incoming = ops[i].uses | (out - ops[i].defs)
        if incoming != live[i]:
            live[i] = incoming
            queue.extend(pred[i])
    # Forward reaching constant PAGE definitions. Unknown at any join wins.
    pages = [None] * count
    queue = deque([0])
    pages[0] = -1
    while queue:
        i = queue.popleft()
        value = pages[i]
        if ops[i].code == "PAGE":
            g, j = locations[i]
            value = (
                int(ops[i - 1].arg)
                if j == 1 and ops[i - 1].code in ("ADDI", "ADDK")
                else -1
            )
        for j in succ[i]:
            joined = value if pages[j] in (None, value) else -1
            if pages[j] != joined:
                pages[j] = joined
                queue.append(j)

    def hide(cell):
        for name, (typ, v) in frame["variables"].items():
            if typ != "array" and cell in v:
                c.hidden.add(name)

    for i, o in enumerate(ops[:-1]):
        group, pos = locations[i]
        nxt = ops[i + 1]
        if (
            o.code == "PAGE"
            and pos == 1
            and ops[i - 1].code in ("ADDI", "ADDK")
            and pages[i] == int(ops[i - 1].arg)
            and not live[i + 1].intersection(("W1", "W2"))
        ):
            group.ops.clear()
            c.decisions.append("redundant PAGE")
        if o.code != "ST" or o.arg.startswith("[A") or o.arg in keep:
            continue
        if pos == 0 and len(group.ops) == 1 and o.arg not in live[i + 1]:
            group.ops.clear()
            hide(o.arg)
            c.decisions.append("dead zero store")
            continue
        if not (
            pos == 1
            and ops[i - 1].code == "ADD"
            and ops[i - 1].arg.startswith("[A")
            and nxt.code == "ADD"
            and nxt.arg == o.arg
            and pred[i + 1] == {i}
            and i + 2 < count
        ):
            continue
        # Forward the indexed load into a comparison. A conditional store
        # may reread the same address only before any intervening write.
        src = ops[i - 1].arg
        if ops[i + 2].code not in ("XORI", "SUB") or o.arg in ops[i + 2].uses:
            continue
        if o.arg in live[i + 2]:
            if (
                i + 6 >= count
                or ops[i + 3].code != "BW2"
                or ops[i + 4] != Op.parse("ADD " + o.arg, ops[i + 4].line, None)
                or ops[i + 5].code != "ST"
                or not ops[i + 5].arg.startswith("[A")
            ):
                continue
            if (
                any(pred[k] != {k - 1} for k in range(i + 2, i + 6))
                or o.arg in live[i + 6]
                or o.arg in live[labels[ops[i + 3].arg]]
            ):
                continue
            if (
                o.arg in ops[i + 5].uses
                or nxt.ticks + o.ticks <= ops[i - 1].ticks - nxt.ticks
            ):
                continue
            g, j = locations[i + 4]
            g.ops[j] = "ADD " + src
        g, j = locations[i + 1]
        g.ops[j] = "ADD " + src
        group.ops.clear()
        hide(o.arg)
        c.decisions.append("indexed load forwarding")


def static_cost(data, starts, paired):
    """Static ticks per source iteration, counting unrolled pairs at half cost."""
    total = 0
    for pc in starts:
        pc = int(pc)
        before = total
        op = data[pc]
        if op < 32:
            total += 26
        elif op < 64:
            total += (
                28,
                28,
                28,
                26,
                34,
                32,
                34,
                13,
                13,
                50,
                0,
                0,
                28,
                28,
                28,
                28,
                40,
                13,
                0,
                0,
                0,
                500,
                500,
                0,
                0,
                13,
                0,
                16,
                0,
                500,
                500,
                13,
            )[op - 32]
        elif 104 <= op < 112:
            total += 13
        elif op >= 120 and op & 8 and op & 48:
            total += 36 if op >= 192 else 40
        else:
            total += 20
        if paired[0] <= pc < paired[1]:
            total = (total + before) / 2
    return total


def smallest(build, key):
    choices = []
    for level in (2, 1, 0):
        try:
            choices.append(build(level))
        except ValueError:
            if not choices and level == 0:
                raise
    return min(choices, key=key)
