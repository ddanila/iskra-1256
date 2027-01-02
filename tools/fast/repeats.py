"""Leave out loads of a page number or an address that are still there.

PAGE and A6 keep what they got until something changes them or the variables that they came from.
This pass follows the jumps and calls of a procedure. A value is there only if it is on every way
that leads to a place.
"""

from dataclasses import replace

from .flow import BRANCH
from .temporaries import CONDITIONS, PLAIN, Body

# What the loads of an expression consist of. None of them reads an array.
LOADS = {"ADD", "ADDI", "ADDK", "SUB", "SUBK", "ANDI", "XORI"}
KEPT = "PAGE", "A6"
ANYTHING = None


def written(ops):
    """The cells that these instructions change, and PAGE."""
    before = ""
    for text in ops:
        name, _, arg = text.partition(" ")
        if name == "PAGE":
            yield "PAGE"
        elif name.startswith("ST") and not arg.startswith("[A"):
            yield arg
        elif name.endswith(".ST"):
            yield before
        before = arg


def effects(c, name, known):
    """What a call may change, or ANYTHING."""
    if name not in known:
        known[name] = found = set()
        if name not in c.bodies:
            known[name] = ANYTHING
            return ANYTHING
        ops = [x for g in c.bodies[name] for x in g.ops if not x.endswith(":")]
        found.update(written(ops))
        for text in ops:
            op, _, arg = text.partition(" ")
            if op.startswith("CALL"):
                more = effects(c, arg.removeprefix("fn_"), known)
                if more is ANYTHING:
                    known[name] = ANYTHING
                    return ANYTHING
                found |= more
            elif op not in PLAIN:
                known[name] = ANYTHING
                return ANYTHING
    return known[name]


def begins(ops):
    """The load at the beginning of a group: its instructions and where they go."""
    for i, text in enumerate(ops):
        name, _, arg = text.partition(" ")
        if name == "PAGE" or text == "ST A6":
            return (tuple(ops[:i]), name if name == "PAGE" else arg) if i else None
        if name not in LOADS or arg.startswith("[A"):
            return None
    return None


def follow(c, groups, known):
    """What is in KEPT before each instruction of a procedure."""
    body = Body(groups)
    # The load that ends at an instruction
    ends = {}
    for g in groups:
        if g.ops and not g.ops[0].endswith(":") and (load := begins(g.ops)):
            ends[body.at[id(g), len(load[0])]] = load

    def after(i, state):
        name, _, arg = body.ops[i].partition(" ")
        if name.startswith("CALL"):
            gone = effects(c, arg.removeprefix("fn_"), known)
        elif name not in PLAIN:
            gone = ANYTHING
        else:
            gone = set(written([body.ops[i - 1], body.ops[i]] if i else [body.ops[i]]))
            if i and not name.endswith(".ST"):
                gone = set(written([body.ops[i]]))
        if gone is ANYTHING:
            return {}
        state = {
            where: ops
            for where, ops in state.items()
            if where not in gone
            and not any(x.partition(" ")[2] in gone for x in ops)
        }
        if i in ends:
            ops, where = ends[i]
            if all(x.partition(" ")[2] != where for x in ops):
                state[where] = ops
        return state

    states = {0: {}}
    ahead = [0]
    while ahead:
        i = ahead.pop()
        if i >= len(body.ops):
            continue
        state = after(i, states[i])
        for j in body.next(i):
            if j is None:
                continue
            old = states.get(j)
            new = state if old is None else {k: v for k, v in old.items() if state.get(k) == v}
            if new != old:
                states[j] = new
                ahead.append(j)
    return body, ends, states, after


def leave_out(c, groups, known):
    """Empty the repeated loads of a procedure. Return how many there were."""
    body, _, states, _ = follow(c, groups, known)
    found = 0
    for g in groups:
        if not g.ops or g.ops[0].endswith(":"):
            continue
        while load := begins(g.ops):
            ops, where = load
            n = len(ops) + 1
            following = next(iter(g.ops[n:]), "")
            state = states.get(body.at.get((id(g), 0)), {})
            if state.get(where) != ops or following.partition(" ")[0] in CONDITIONS:
                break
            g.ops = g.ops[n:]
            found += 1
            break
    return found


def move_out(c, groups, known):
    """Move a load from the head of a loop to the place before it, if each new pass still has the
    value. Return whether there was one."""
    body, _, states, after = follow(c, groups, known)
    for k, g in enumerate(groups):
        head = groups[k - 1] if k else None
        if not g.ops or not head or len(head.ops) != 1 or not head.ops[0].endswith(":"):
            continue
        load = begins(g.ops)
        label = head.ops[0][:-1]
        i = body.at.get((id(g), 0))
        if not load or i not in states or states[i].get(load[1]) == load[0]:
            continue
        ways = [
            j
            for j, text in enumerate(body.ops)
            if text.partition(" ")[2] == label and text.partition(" ")[0] in BRANCH
        ]
        before = body.ops[i - 1].partition(" ")[0] if i else "RET"
        if before in ("JMP", "RET") or not ways or min(ways) < i:
            continue
        if any(after(j, states[j]).get(load[1]) != load[0] for j in ways if j in states):
            continue
        n = len(load[0]) + 1
        if next(iter(g.ops[n:]), "").partition(" ")[0] in CONDITIONS:
            continue
        groups.insert(k - 1, replace(g, ops=g.ops[:n]))
        g.ops = g.ops[n:]
        return True
    return False


def tidy(c):
    known = {}
    for name, groups in c.bodies.items():
        total = 0
        while found := leave_out(c, groups, known) or move_out(c, groups, known):
            total += found
        if total:
            c.decisions.append(f"{total} repeated loads of {name} left out")
