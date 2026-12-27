"""Conditional, block and loop lowering."""

import re

from .syntax import walk
from .expressions import CMP


def leaves(body, *kinds):
    return any(len(x) == 1 and x[0] in kinds for x in walk(body))


class Statements:
    def branch(self, e, label, truth):
        if isinstance(e, tuple) and e[0] in CMP:
            if (
                self.opt == 2
                and e[0] == ">"
                and isinstance(e[2], str)
                and e[1] == ("+", e[2], 1)
            ):
                t, v = self.lookup(e[2])
                if t in ("byte", "word"):
                    self.compare("<>" if truth else "=", v, (255,) * len(v), label)
                    self.decisions.append("unsigned increment boundary")
                    return
            if any(self.hint(x) == "decimal" for x in e[1:]):
                a, b = self.decimal_pair(*e[1:])
                self.compare(e[0] if truth else CMP[e[0]], a, b, label)
                return
            typ = self.numeric_type(e[1:])
            if typ:
                a, b = self.pair(e[1], e[2], typ)
                self.signed_compare(e[0] if truth else CMP[e[0]], a, b, label)
                return
            _, a = self.value(e[1])
            a = self.preserve(a, e[2])
            _, b = self.value(e[2])
            self.compare(e[0] if truth else CMP[e[0]], a, b, label)
        else:
            _, v = self.value(e)
            self.compare("<>" if truth else "=", v, (0,), label)

    def block(self, body):
        base = self.temp
        for self.line, s in body:
            self.temp = base
            op = s[0]
            if op == "decl":
                if s[2] == "string":
                    self.string_op("clear_string", [s[1]])
                if s[2] != "const" and s[4] is not None:
                    self.assign(s[1], s[4])
            elif op == "set":
                self.assign(*s[1:])
            elif op == "do":
                self.call(s[1])
            elif op == "asm":
                ops = [op.strip().upper() for op in s[1].split("|")]
                if not all(
                    re.fullmatch(
                        r"(?:ADD|ST|SUB|ADDI|XORI|ANDI|ORI|ADDK|SUBK) (?:[AB][0-9A-F]|\$[0-9A-F]+|\d+)|IO|XCHG|POLL|PAGE|BCDADD|BCDSUB",
                        ins,
                    )
                    for ins in ops
                ):
                    raise ValueError("unsafe inline instruction")
                self.emit(*ops, "ST A7")
                self.page = None
            elif op == "return":
                if bool(self.proc.result) != (s[1] is not None):
                    raise ValueError("return type mismatch")
                if self.result:
                    self.value(s[1], (self.proc.result, self.result))
                self.emit("JMP " + self.exit)
                if self.opt:
                    break
            elif op in ("break", "continue"):
                if not self.loops:
                    raise ValueError(op + " outside a loop")
                self.emit("JMP " + self.loops[-1][op == "continue"])
                if self.opt:
                    break
            elif op == "for":
                self.counted(*s[1:])
            elif op == "while" and self.countdown(s[1], s[2]):
                continue
            else:
                start, end = self.label(), self.label()
                self.mark(start)
                if op != "repeat":
                    self.branch(s[1], end, False)
                again = start
                if op == "repeat" and leaves(s[2], "continue"):
                    again = self.label()
                if op != "if":
                    self.loops.append((end, again))
                if self.safe and op == "while" and self.entered(s[1], s[2]):
                    init, loop, *rest = s[2]
                    self.block([init])
                    self.line, inner = loop
                    inner_start = self.label()
                    self.mark(inner_start)
                    self.block(inner[2])
                    self.line = loop[0]
                    self.branch(inner[1], inner_start, True)
                    self.block(rest)
                    self.decisions.append("guarded loop entry")
                else:
                    self.block(s[2])
                if op != "if":
                    self.loops.pop()
                if again != start:
                    self.mark(again)
                if op == "while":
                    self.emit("JMP " + start)
                if op == "repeat":
                    self.branch(s[1], start, False)
                if s[3]:
                    last = self.label()
                    self.emit("JMP " + last)
                    self.mark(end)
                    self.block(s[3])
                    end = last
                self.mark(end)
        self.temp = base

    def entered(self, test, body):
        # The outer guard proves the first inner condition after initialization.
        if len(body) < 2 or leaves(body, "break", "continue"):
            return False
        init, inner = body[0][1], body[1][1]
        if (
            init[0] != "decl"
            or init[2] != "byte"
            or not isinstance(init[4], int)
            or inner[0] != "while"
        ):
            return False
        cond = inner[1]
        return (
            isinstance(cond, tuple)
            and cond[:2] == ("<", init[1])
            and isinstance(cond[2], str)
            and cond[2] != init[1]
            and test == (">", cond[2], init[4])
        )

    def countdown(self, test, body):
        # Move the decrement to the test when the body cannot observe it.
        if (
            self.opt != 2
            or not body
            or not isinstance(test, tuple)
            or test[0] not in ("<>", ">")
            or test[2] != 0
            or leaves(body, "break", "continue")
        ):
            return False
        name = test[1]
        if not isinstance(name, str) or body[-1][1] != ("set", name, ("-", name, 1)):
            return False
        t, d = self.lookup(name)
        if t != "byte" or isinstance(d[0], int):
            return False
        if any(
            name in node or node and node[0] in ("asm", "call", "return")
            for node in walk(body[:-1])
        ):
            return False
        start, check = self.label(), self.label()
        self.emit("JMP " + check)
        self.mark(start)
        self.block(body[:-1])
        self.mark(check)
        self.emit("ADD " + d[0], "SUBK.ST 1", "BW2 " + start, "ST " + d[0])
        return True

    def counted(self, name, first, direction, last, body):
        t, d = self.lookup(name)
        if t != "byte" or isinstance(d[0], int):
            raise ValueError("for needs mutable byte")
        # Summation of a byte induction variable is order independent.
        # Reverse an ascending zero-based reduction and restore its last index.
        reverse = False
        if (
            self.opt == 2
            and direction == "to"
            and first == 0
            and isinstance(last, int)
            and len(body) == 1
        ):
            stmt = body[0][1]
            if (
                stmt[0] == "set"
                and isinstance(stmt[1], str)
                and stmt[1] != name
                and stmt[2] == ("+", stmt[1], name)
            ):
                reverse = True
                first, last, direction = last, first, "downto"
        self.assign(name, first)
        _, limit = self.value(last)
        if len(limit) != 1:
            raise ValueError("for limit must be byte")
        invariant = (
            self.safe
            and isinstance(last, str)
            and last != name
            and not any(
                x
                and (x[0] == "call" or x[0] in ("set", "for", "decl") and x[1] == last)
                for x in walk(body)
            )
        )
        if invariant:
            self.decisions.append("invariant loop bound")
        if not isinstance(limit[0], int) and not invariant:
            saved = self.scratch()
            self.move(saved, limit)
            limit = saved
        start, end = self.label(), self.label()
        down = direction == "downto"
        fast = self.opt == 2 and down and limit == (0,)
        if not fast:
            self.compare("<" if down else ">", d, limit, end)
        self.mark(start)
        pos = len(self.groups)
        again = self.label() if leaves(body, "continue") else None
        self.loops.append((end, again))
        self.block(body)
        self.loops.pop()
        if again:
            self.mark(again)
        # Hoist a single invariant page selection in a straight-line loop.
        inner = self.groups[pos:]
        if self.opt == 2 and not any(
            o.endswith(":") or o.startswith(("CALL", "JMP", "BW", "BNW"))
            for g in inner
            for o in g.ops
        ):
            pages = [i for i, g in enumerate(inner) if "PAGE" in g.ops]
            if len(pages) == 1:
                group = inner[pages[0]]
                source = group.ops[0]
                invariant = source.startswith(("ADDK ", "ADDI "))
                if source.startswith("ADD "):
                    # Only a page parameter with no assignments, raw writes
                    # or calls can safely move ahead of its first use.
                    for arg, typ in self.proc.args:
                        if typ == "page" and self.lookup(arg)[1] == (source[4:],):
                            invariant = not any(
                                node
                                and (
                                    node[0] in ("asm", "call")
                                    or node[0] == "set"
                                    and node[1] == arg
                                )
                                for node in walk(body)
                            )
                if len(group.ops) == 2 and group.ops[-1] == "PAGE" and invariant:
                    self.groups.pop(pos + pages[0])
                    self.groups.insert(pos - 1, group)
        if fast:
            self.emit("ADD " + d[0], "SUBK.ST 1", "BW2 " + start)
            self.move(d, (first if reverse else 0,))
        else:
            if (
                self.safe
                and not down
                and limit != (0,)
                and not any(
                    x
                    and (
                        x[0] == "call"
                        or x[0] in ("set", "for", "decl")
                        and x[1] == name
                    )
                    for x in walk(body)
                )
            ):
                self.emit(*self.difference(d[0], limit[0]), "BW2 " + end)
                self.decisions.append("induction carry exit")
            else:
                self.compare("=", d, limit, end)
            self.addsub(d, d, (1,), down)
            self.emit("JMP " + start)
        self.mark(end)
