"""Conditional, block and loop lowering."""

import re

from .syntax import walk
from .expressions import CMP
from .aggregate import SHORT
from .backend import ELEMENTS, TABLES, extend
from .numeric import CASTS, SIGNED


def leaves(body, *kinds):
    return any(len(x) == 1 and x[0] in kinds for x in walk(body))


class Statements:
    def logical(self, e):
        """Return e without redundant casts if its value can only be 0 or 1."""
        while isinstance(e, tuple) and e[:2] in (("call", "word"), ("call", "byte")):
            e = e[2]
        if isinstance(e, tuple) and e[0] in ("and", "or"):
            a, b = map(self.logical, e[1:])
            return (e[0], a, b) if a is not None and b is not None else None
        if isinstance(e, tuple) and e[0] in CMP:
            return e
        return e if not isinstance(e, int) and self.hint(e) == "bool" else None

    def skippable(self, e):
        """Whether leaving e out can change neither memory nor devices nor traps."""
        for x in walk(e):
            if not isinstance(x, tuple) or not x:
                continue
            if x[0] == "call" and (
                x[1] not in CASTS or any(self.hint(a) == "decimal" for a in x[2:])
            ):
                return False
            if x[0] in ("/", "mod") and not (isinstance(x[2], int) and x[2]):
                return False
            if x[0] == "checked" or x[0] == "index" and not self.harmless(x):
                return False
        return True

    def harmless(self, e):
        """Whether reading this element never stops the program."""
        kind, v = self.lookup(e[1])
        if kind in TABLES:
            return len(v) <= SHORT
        if kind == "array" and v[1] > 256:
            return isinstance(e[2], int) or self.hint(e[2]) == "byte"
        return kind in ("array", "page") or kind in ELEMENTS

    def test(self, e, label, truth):
        """Branch without building a truth value. Return False if e needs one."""
        if isinstance(e, str) and all(isinstance(x, int) for x in self.lookup(e)[1]):
            e = int(any(self.lookup(e)[1]))
        if isinstance(e, int):
            if bool(e) == truth:
                self.emit("JMP " + label)
            return True
        if not isinstance(e, tuple):
            return False
        if e[0] == "not":
            self.branch(e[1], label, not truth)
            return True
        logic = self.logical(e)
        if logic and logic[0] in ("and", "or") and self.skippable(logic[2]):
            _, a, b = logic
            if (logic[0] == "or") == truth:
                self.branch(a, label, truth)
                self.branch(b, label, truth)
            else:
                skip = self.label()
                self.branch(a, skip, not truth)
                self.branch(b, label, truth)
                self.mark(skip)
            self.decisions.append("condition by branches")
            return True
        if logic and logic != e:
            self.branch(logic, label, truth)
            return True
        if e[0] in ("=", "<>") and e[2] == 0:
            x = e[1]
            if (
                isinstance(x, tuple)
                and x[0] == "and"
                and self.test(x, label, truth == (e[0] == "<>"))
            ):
                return True
        if (
            e[0] == "and"
            and isinstance(e[2], int)
            and e[2] < 256
            and self.hint(e[1]) in ("byte", "word", "page", "sbyte", "integer")
        ):
            self.emit(
                *self.accumulate(e[1]),
                f"ANDI {e[2]}",
                ("BNW1 " if truth else "BW1 ") + label,
            )
            return True
        return False

    def compare_constant(self, op, e, n, label):
        """Compare the byte in ACC. Arithmetic sets W2 when it does not borrow."""
        if op in ("<", "<=") and isinstance(e, str):
            # Subtracting a register from the bound needs one jump, not two.
            cell, bound = self.lookup(e)[1][0], n - (op == "<")
            if isinstance(cell, str) and cell[0] != "[" and bound >= 0:
                self.emit(*self.load(bound), "SUB " + cell, "BW2 " + label)
                return True
        if op in (">", "<="):
            op, n = (">=" if op == ">" else "<"), n + 1
        if op in ("=", "<>"):
            branch = "BW1 " if op == "=" else "BNW1 "
            self.emit(*self.accumulate(e), f"XORI {n}", branch + label)
        elif not 0 < n < 256:
            return False
        elif op == ">=":
            self.emit(*self.accumulate(e), *self.sub(n), "BW2 " + label)
        elif not n & (n - 1):
            self.emit(*self.accumulate(e), f"ANDI {256 - n}", "BW1 " + label)
        else:
            end = self.label()
            self.emit(*self.accumulate(e), *self.sub(n), "BW2 " + end, "JMP " + label)
            self.mark(end)
        return True

    def branch(self, e, label, truth):
        if self.opt == 2 and self.test(e, label, truth):
            return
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
            op = e[0] if truth else CMP[e[0]]
            if (
                self.opt == 2
                and isinstance(e[2], int)
                and e[2] < 256
                and self.hint(e[1]) == "byte"
                and self.compare_constant(op, e[1], e[2], label)
            ):
                return
            _, a = self.value(e[1])
            a = self.preserve(a, e[2])
            _, b = self.value(e[2])
            w = max(len(a), len(b))
            a, b = self.widened(e[1], a, w), self.widened(e[2], b, w)
            self.compare(op, a, b, label)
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
                    self.begin(s)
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
                self.emit("RET" if self.returning else "JMP " + self.exit)
                if self.opt:
                    break
            elif op in ("break", "continue"):
                if not self.loops:
                    raise ValueError(op + " outside a loop")
                self.emit("JMP " + self.loops[-1][op == "continue"])
                if self.opt:
                    break
            elif op == "segment":
                raise ValueError("segment stands between procedures")
            elif op == "restart":
                # As the Reset key does. On the UnHarvard card the monitor is there.
                self.emit("DISPATCH 1", ".byte 0")
                self.page = None
            elif op == "for":
                self.counted(*s[1:])
            elif op == "while" and self.countdown(s[1], s[2]):
                continue
            elif op == "while" and self.opt == 2 and not (
                self.safe and self.entered(s[1], s[2])
            ):
                self.tested_last(*s[1:3])
            else:
                start, end = self.label(), self.label()
                self.mark(start)
                if op != "repeat":
                    self.branch(s[1], end, False)
                    # Nothing needs what the condition was worked out with.
                    self.temp = base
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

    def tested_last(self, test, body):
        """A loop with its condition at the end, which saves a jump in each pass."""
        start, check, end = self.label(), self.label(), self.label()
        line = self.line
        if test not in ("true", 1):
            self.emit("JMP " + check)
        self.mark(start)
        self.loops.append((end, check))
        self.block(body)
        self.loops.pop()
        self.mark(check)
        self.line = line
        self.branch(test, start, True)
        self.mark(end)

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
        if t not in ("byte", "word", "sbyte", "integer") or isinstance(d[0], int):
            raise ValueError("for needs a variable of whole numbers")
        small = t == "byte"
        # Summation of a byte induction variable is order independent.
        # Reverse an ascending zero-based reduction and restore its last index.
        reverse = False
        if (
            self.opt == 2
            and small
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
        invariant = (
            self.safe
            and small
            and len(limit) == 1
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
            saved = self.scratch(len(limit))
            self.move(saved, limit)
            limit = saved
        limit = extend(limit, len(d))

        def counter():
            """The counter in as many bytes as the limit."""
            if len(limit) == len(d):
                return d
            return self.value(("call", "integer", name))[1] if t in SIGNED else d

        start, end = self.label(), self.label()
        down = direction == "downto"
        fast = self.opt == 2 and small and down and limit == (0,)
        # The first pass needs no test if both limits are known.
        known = self.opt == 2 and isinstance(first, int) and isinstance(last, int)
        certain = known and (first >= last if down else first <= last)
        if not fast and not certain:
            compare = self.signed_compare if t in SIGNED else self.compare
            compare("<" if down else ">", counter(), limit, end)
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
                and small
                and len(limit) == 1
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
                self.compare("=", counter(), limit, end)
            self.addsub(d, d, (1,), down)
            self.emit("JMP " + start)
        self.mark(end)
