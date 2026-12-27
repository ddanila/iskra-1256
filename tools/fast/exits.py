"""Rewrite break and continue for the keyboard machine, which has neither.

One word records how a loop body ended: 0 normally, 1 by continue and 2 by
break or because the loop is over. Statements after a possible exit move into
an else branch or test that word. A loop condition is never evaluated after a
break, because an array index in it could be out of range by then.
"""

from dataclasses import dataclass, field

from .minimal import LETTERS, Program, Statement, require

LOOPS = ("WHILE", "REPEAT", "FOR")
EXITS = ("BREAK", "CONTINUE")


@dataclass
class Node:
    line: int
    tokens: list
    body: list = field(default_factory=list)
    other: list = field(default_factory=list)
    close: tuple = ()

    @property
    def op(self):
        return self.tokens[0]


def tree(statements):
    root = []
    stack = [root]
    owners = []
    for s in statements:
        op = s.tokens[0]
        if op == "ELSE":
            stack[-1] = owners[-1].other
        elif op == "END" or op == "UNTIL":
            stack.pop()
            owners.pop().close = s.line, s.tokens
        else:
            node = Node(s.line, s.tokens)
            stack[-1].append(node)
            if op in ("IF", "PROC", *LOOPS):
                owners.append(node)
                stack.append(node.body)
    return root


def exits(nodes):
    """The kinds of exit that leave the loop directly around these nodes."""
    found = set()
    for n in nodes:
        if n.op in EXITS:
            found.add(n.op)
        elif n.op == "IF":
            found |= exits(n.body) | exits(n.other)
    return found


def stops(nodes):
    return any(n.op in EXITS for n in nodes)


class Lowering:
    def __init__(self, program):
        self.slots = dict(program.slots)
        self.owner = "main"
        self.depth = 0

    def variable(self, kind):
        # A dot keeps the name apart from anything a program can declare.
        name = f"{self.owner}.{kind}{self.depth}"
        if name not in self.slots:
            used = self.slots.values()
            slot = next((c for c in LETTERS[4:] if c not in used), None)
            require(slot, "slot capacity exceeded by break or continue")
            self.slots[name] = slot
        return name

    def when(self, line, test, body):
        return Node(line, ["IF", *test], body, close=(line, ["END"]))

    def block(self, nodes, state=None):
        out = []
        for i, n in enumerate(nodes):
            rest = nodes[i + 1 :]
            if n.op in EXITS:
                value = "2" if n.op == "BREAK" else "1"
                return [*out, Node(n.line, [state, "=", value])]
            if n.op == "IF":
                body, other = n.body, n.other
                leaving = exits([n])
                merged = leaving and (stops(body) or stops(other))
                if merged and stops(body):
                    other = other + rest
                elif merged:
                    body = body + rest
                body, other = self.block(body, state), self.block(other, state)
                out.append(Node(n.line, n.tokens, body, other, n.close))
                if merged:
                    return out
                if leaving and rest:
                    body = self.block(rest, state)
                    return [*out, self.when(rest[0].line, [state, "=", "0"], body)]
            elif n.op in LOOPS:
                out.extend(self.loop(n))
            elif n.op == "PROC":
                self.owner = n.tokens[1]
                out.append(Node(n.line, n.tokens, self.block(n.body), [], n.close))
                self.owner = "main"
            else:
                out.append(n)
        return out

    def loop(self, n):
        self.depth += 1
        found = exits(n.body)
        state = self.variable("exit") if found else None
        limit = self.variable("limit") if n.op == "FOR" and "BREAK" in found else None
        body = self.block(n.body, state)
        self.depth -= 1

        def put(value, line=n.line):
            return Node(line, [state, "=", value])

        if "BREAK" not in found:
            start = [put("0")] if found else []
            return [Node(n.line, n.tokens, start + body, [], n.close)]
        last, tokens = n.close
        over = last, ["UNTIL", state, "=", "2"]
        if n.op == "WHILE":
            inner = self.when(n.line, n.tokens[1:], [put("0"), *body])
            inner.close = last, ["END"]
            return [Node(n.line, ["REPEAT"], [put("2"), inner], [], over)]
        if n.op == "REPEAT":
            test = self.when(last, tokens[1:], [put("2", last)])
            body = [put("0"), *body, self.when(last, [state, "<", "2"], [test])]
            return [Node(n.line, ["REPEAT"], body, [], over)]
        split = n.tokens.index("UNTIL")
        v = n.tokens[1]
        step = [
            self.when(last, [v, "=", limit], [put("2", last)]),
            self.when(last, [state, "<", "2"], [Node(last, [v, "=", v, "+", "1"])]),
        ]
        repeat = Node(n.line, ["REPEAT"], [put("0"), *body, *step], [], over)
        return [
            Node(n.line, [limit, "=", *n.tokens[split + 1 :]]),
            Node(n.line, n.tokens[1:split]),
            self.when(n.line, [v, "<=", limit], [repeat]),
        ]


def lower(program):
    """Return the program unchanged unless it uses an exit."""
    if not any(s.tokens[0] in EXITS for s in program.statements):
        return program
    work = Lowering(program)
    rows = []

    def flatten(nodes):
        for n in nodes:
            rows.append((n.line, n.tokens))
            if n.close:
                flatten(n.body)
                if n.other:
                    rows.append((n.other[0].line, ["ELSE"]))
                    flatten(n.other)
                rows.append(n.close)

    flatten(work.block(tree(program.statements)))
    require(len(rows) <= 99, "more than 99 lines after rewriting break and continue")
    statements = [Statement(line, 2 * i, t) for i, (line, t) in enumerate(rows, 1)]
    return Program(statements, work.slots)
