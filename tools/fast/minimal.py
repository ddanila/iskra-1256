"""Common FAST grammar and the two notations it was compared with.

The syntax study calls this grammar minimal. The IR retains source lines
and opaque identifiers until slot allocation. No host expression evaluation.
"""

import re
from dataclasses import dataclass

from .syntax import logical_lines

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

DIALECTS = ("basic", "minimal", "systems")
LEX = re.compile(
    r"0x[0-9a-f]+(?:_[0-9a-f]+)*|0b[01]+(?:_[01]+)*|[0-9]+(?:_[0-9]+)*|[a-z][a-z0-9_]*|\.\.[<=]|==|!=|<>|<=|>=|[+*/-]=|\S"
)
NAME = re.compile("[a-z][a-z0-9_]*")
PREC = {
    s: i
    for i, group in enumerate(
        (
            "or",
            "xor",
            "and",
            "== != <> = < > <= >= slt norm",
            "shl shr",
            "+ -",
            "* / mod qmul",
        ),
        1,
    )
    for s in group.split()
}
RESERVED = set(PREC) | set(
    "true false to in if else end for repeat until while proc call byte word decimal let const input print key put dec dprint bcdadd bcdsub then not step stop break continue".split()
)
OPS = {"==": "=", "!=": "#", "<>": "#"}
IO = {"print", "put", "key", "input", "dprint"}
# These begin a statement only in native files, so they stay usable as names.
NATIVE = set(
    "table record string integer sbyte long fixed bool page return import export extern asm".split()
)


def native_only(what):
    raise ValueError(f"{what} needs native FAST, a .fast file with proc main")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def name(s):
    require(NAME.fullmatch(s) and s not in RESERVED, f"expected identifier, got {s}")
    return s


def number(s):
    return int(s.replace("_", ""), 0 if s.startswith(("0x", "0b")) else 10)


def calculate(a, op, b):
    if op in ("/", "mod") and not b:
        raise ValueError("constant division by zero")
    if op in ("shr", "shl"):
        require(b < 16, "constant shift")
    funcs = {
        "+": int.__add__,
        "-": int.__sub__,
        "*": int.__mul__,
        "/": int.__floordiv__,
        "mod": int.__mod__,
        "and": int.__and__,
        "or": int.__or__,
        "xor": int.__xor__,
        "shl": int.__lshift__,
        "shr": int.__rshift__,
        "=": int.__eq__,
        "#": int.__ne__,
        "<": int.__lt__,
        ">": int.__gt__,
        "<=": int.__le__,
        ">=": int.__ge__,
    }
    require(op in funcs, "unsupported constant operator")
    return funcs[op](a, b) & 65535


@dataclass
class Statement:
    line: int
    number: int
    tokens: list


@dataclass
class Program:
    statements: list
    slots: dict

    def compact(self):
        rows = []
        for stmt in self.statements:
            body = " ".join(self.slots.get(t, t) for t in stmt.tokens)
            row = f"{stmt.number} {body}"
            require(
                len(str(stmt.number))
                + sum(len(t) if t.isdigit() else 1 for t in stmt.tokens)
                <= 63,
                f"line {stmt.line} exceeds 63 contacts",
            )
            rows.append(row + "\n")
        return "".join(rows)


class Parser:
    def __init__(self, dialect="minimal", strict=False, resident=True):
        self.strict = strict
        self.resident = resident
        require(dialect in DIALECTS, "dialect")
        self.dialect = dialect
        self.blocks = []
        self.constants = {"true": 1, "false": 0}
        self.slots = {}
        self.declared = set()
        self.procs = {}
        self.kinds = {}
        self.scope = {}
        self.statements = []
        self.label = 0
        self.folding = False

    def bind(self, s, special=False, kind=None):
        require(s not in self.constants, "constant used as variable")
        var = self.scope.get(name(s), s)
        kind = kind or ("array" if special else "scalar")
        require(self.kinds.setdefault(var, kind) == kind, f"conflicting uses of {s}")
        if var not in self.slots:
            pool = LETTERS[:4] if special else LETTERS[4:]
            slot = next((v for v in pool if v not in self.slots.values()), None)
            if not self.resident and slot is None:
                slot = ("a" if special else "v") + str(len(self.slots))
            require(slot, "slot capacity exceeded")
            self.slots[var] = slot
        return var

    def take(self, expect=None):
        require(self.ts, "missing " + (expect or "operand"))
        s = self.ts.pop(0)
        require(not expect or s == expect, f"expected {expect}, got {s}")
        return s

    def peek(self):
        return self.ts[0] if self.ts else ""

    def expr(self, level=1):
        # Return the original grouping and an optional constant value.
        s = self.take()
        value = None
        if s == "(":
            inside, value = self.expr()
            self.take(")")
            out = ["(", *inside, ")"]
        elif s in ("-", "not"):
            inside, v = self.expr(8)
            out = [s.upper(), *inside]
            if s == "-" and v is not None:
                value = (-v) & 65535
        elif s[0].isdigit() or s in self.constants:
            value = self.constants[s] if s in self.constants else number(s)
            require(value <= 65535, "word literal overflow")
            out = [str(value)]
        else:
            out = self.reference(s)
        while PREC.get(self.peek(), 0) >= level:
            op = self.take()
            if op in ("=", "<>"):
                require(self.dialect == "basic", "use == or !=")
            right, v = self.expr(PREC[op] + 1)
            token = OPS.get(op, op.upper())
            out.extend([token, *right])
            if (
                self.folding
                and value is not None
                and v is not None
                and op not in ("norm", "slt", "qmul")
            ):
                value = calculate(value, token, v)
            else:
                value = None
        return out, value

    def reference(self, s):
        require(s not in self.constants, "assignment to constant")
        if self.dialect == "minimal" and self.peek() == "(":
            native_only("a call inside an expression")
        indexed = self.peek() == "["
        v = self.bind(s, indexed)
        if self.dialect == "systems" or self.strict:
            require(v in self.declared, "undeclared " + s)
        if not indexed:
            return [v]
        self.take()
        index, _ = self.expr()
        self.take("]")
        return [v, "[", *index, "]"]

    def emit(self, *tokens):
        n = self.label or (self.statements[-1].number + 2 if self.statements else 2)
        require(
            0 < n
            and (not self.resident or n < 200)
            and (not self.statements or n > self.statements[-1].number),
            "line order or capacity",
        )
        self.statements.append(Statement(self.line, n, list(tokens)))
        self.label = 0

    def open(self, kind):
        if self.dialect == "systems":
            self.take("{")
        elif self.dialect == "basic" and kind == "if":
            self.take("then")
        self.blocks.append(kind)

    def args(self, formal):
        self.take("(")
        args = []
        while self.peek() != ")":
            if args:
                self.take(",")
            if formal:
                v = name(self.take())
                kind = "word"
                if self.dialect == "minimal" and self.peek() == ":":
                    self.take()
                    kind = self.take()
                    if kind not in ("word", "byte"):
                        native_only(f"a {kind} parameter")
                args.append((v, kind))
            else:
                args.append(self.expr()[0])
        self.take(")")
        return args

    def known(self, v, s):
        require(not self.strict or v in self.declared, "undeclared " + s)

    def input_name(self):
        v = self.bind(self.take())
        require(not self.strict or v in self.declared, "undeclared " + v)
        return v

    def statement(self):
        sys = self.dialect == "systems"
        s = self.take()
        if self.dialect != "systems" and s.isdigit():
            self.label = int(s)
            require(self.label, "zero line")
            s = self.take()
        if s == "}":
            require(sys, "unexpected }")
            s = self.take() if self.peek() in ("else", "until") else "end"
        elif sys and s in ("end", "else", "until"):
            raise ValueError("expected }")
        if self.dialect == "minimal":
            nxt = self.peek()
            if s in NATIVE and (
                NAME.match(nxt) and nxt not in PREC or nxt == '"' or s == "return"
            ):
                native_only(s)
            if nxt == "(" and NAME.fullmatch(s) and s not in RESERVED:
                self.ts.insert(0, s)
                s = "call"
        if s == "const":
            v = name(self.take())
            require(
                v not in self.constants and v not in self.slots, "duplicate constant"
            )
            self.take("=")
            self.folding = True
            _, n = self.expr()
            self.folding = False
            require(n is not None, "expected constant")
            self.constants[v] = n
        elif s in ("if", "while", "repeat"):
            self.emit(s.upper(), *([] if s == "repeat" else self.expr()[0]))
            self.open(s)
        elif s == "for":
            var = self.bind(self.take())
            self.declared.add(var)
            self.take("in" if sys else "=")
            start, _ = self.expr()
            sep = self.take()
            if sep == "downto" and self.dialect == "minimal":
                native_only("downto")
            require(sep in (("..=", "..<") if sys else ("to",)), "range")
            self.folding = sep == "..<"
            end, val = self.expr()
            self.folding = False
            if sep == "..<":
                require(
                    val is not None and val > 0,
                    "exclusive upper bound must be a positive constant",
                )
                end = [str(val - 1)]
            self.emit("FOR", var, "=", *start, "UNTIL", *end)
            self.open(s)
        elif s == "else":
            require(self.blocks and self.blocks[-1] == "if", "orphan else")
            self.blocks[-1] = "else"
            if sys:
                self.take("{")
            self.emit("ELSE")
            if self.dialect == "minimal" and self.peek() == "if":
                # Nest the second test. One end closes the whole chain.
                self.take()
                self.blocks[-1] = "chain"
                self.emit("IF", *self.expr()[0])
                self.blocks.append("if")
        elif s in ("break", "continue") and self.dialect == "minimal":
            require(
                set(self.blocks) & {"while", "repeat", "for"}, s + " outside a loop"
            )
            self.emit(s.upper())
        elif s in ("end", "until"):
            require(self.blocks, "orphan close")
            kind = self.blocks.pop()
            require((kind == "repeat") == (s == "until"), "wrong block ending")
            if s == "until":
                self.emit("UNTIL", *self.expr()[0])
            else:
                if self.dialect == "basic":
                    self.take("if" if kind == "else" else kind)
                if kind == "proc":
                    self.scope = {}
                self.emit("END")
                while self.blocks and self.blocks[-1] == "chain":
                    self.blocks.pop()
                    self.emit("END")
        elif s == "proc":
            proc = self.bind(self.take(), kind="procedure")
            require(
                not self.blocks and proc not in self.procs,
                "nested or duplicate procedure",
            )
            require(proc not in self.declared, "procedure conflicts with variable")
            self.emit("PROC", proc)
            formal = self.args(True)
            args = [v for v, _ in formal]
            require(len(set(args)) == len(args), "duplicate argument")
            if self.peek() == ":" and self.dialect == "minimal":
                native_only("a return value")
            if proc == "main" and self.dialect == "minimal":
                raise ValueError("proc main belongs in a .fast file")
            self.owner = proc
            self.scope = {v: proc + "." + v for v in args}
            self.procs[proc] = [self.bind(v) for v in args]
            self.declared.update(self.procs[proc])
            for v, (_, kind) in zip(self.procs[proc], formal, strict=True):
                if kind == "byte":
                    self.emit("BYTE", v)
            self.open("proc")
        elif s == "call":
            proc = self.take()
            require(
                proc in self.procs
                and not ("proc" in self.blocks and proc == self.owner),
                "unknown or recursive procedure",
            )
            args = self.args(False)
            require(len(args) == len(self.procs[proc]), "wrong argument count")
            for dst, arg in zip(self.procs[proc], args, strict=True):
                self.emit(dst, "=", *arg)
            self.emit("CALL", proc)
        elif s in ("bcdadd", "bcdsub", "dprint", "dec"):
            if sys and s != "dec":
                self.take("(")
            source = self.take()
            v = self.bind(source, True, "decimal")
            if s == "dec":
                self.declared.add(v)
            else:
                self.known(v, source)
            if s == "dec":
                self.take("=")
                n = number(self.take())
                require(0 <= n < 10**16, "decimal overflow")
                self.emit("DEC", v, "=", str(n))
            elif s == "dprint":
                self.emit("DPRINT", v)
            else:
                self.take(",")
                source = self.take()
                x = self.bind(source, True, "decimal")
                self.known(x, source)
                self.take(",")
                source = self.take()
                y = self.bind(source, True, "decimal")
                self.known(y, source)
                self.emit(s.upper(), v, ",", x, ",", y)
            if sys and s != "dec":
                self.take(")")
        elif s in IO:
            if sys:
                self.take("(")
            if s in ("input", "key"):
                require(not sys, "use input() as an assignment")
                self.emit(s.upper(), self.input_name())
                while self.peek() == "," and self.dialect == "basic":
                    self.take()
                    self.emit(s.upper(), self.input_name())
            else:
                self.emit(s.upper(), *self.expr()[0])
            if sys:
                self.take(")")
        else:
            if s in ("word", "let", "byte", "decimal"):
                typ = s
                s = name(self.take())
                if typ == "decimal":
                    v = self.bind(s, True, "decimal")
                    require(v not in self.declared, "duplicate declaration")
                    self.declared.add(v)
                    if self.peek() == "=":
                        raise ValueError("use dec to set a decimal")
                    return
                local = typ == "let" or (
                    self.dialect == "minimal" and "proc" in self.blocks
                )
                if local:
                    require(self.peek() != "[", "declare arrays outside procedures")
                    require(typ == "let" or s not in self.declared, "duplicate name")
                    require(
                        "proc" in self.blocks and s not in self.scope, "local scope"
                    )
                    self.scope[s] = self.owner + "." + s
                arr = self.peek() == "["
                v = self.bind(s, arr)
                require(
                    v not in self.declared and s not in self.constants,
                    "duplicate declaration",
                )
                self.declared.add(v)
                if arr:
                    if self.dialect == "minimal" and typ == "word":
                        native_only("a word array")
                    if self.dialect == "minimal" and typ == "byte":
                        if self.ts != ["[", "256", "]"]:
                            native_only("an array size other than 256")
                    require(
                        typ == "byte" and self.ts == ["[", "256", "]"], "array size"
                    )
                    self.ts = []
                    return
                if typ == "byte":
                    self.emit("BYTE", v)
                if not self.ts:
                    return
            dst = self.reference(s)
            op = self.take()
            require(op in ("=", "+=", "-=", "*=", "/="), "assignment expected")
            if sys and self.peek() in ("input", "key"):
                require(op == "=" and len(dst) == 1, "input target")
                self.emit(self.take().upper(), *dst)
                self.take("(")
                self.take(")")
                return
            rhs, _ = self.expr()
            if op != "=":
                require(len(dst) == 1, "compound assignment needs scalar")
                if len(rhs) > 1 and not (
                    rhs[1] == "[" and rhs.count("]") == 1 and rhs[-1] == "]"
                ):
                    rhs = ["(", *rhs, ")"]
                rhs = [*dst, op[0], *rhs]
            self.emit(*dst, "=", *rhs)

    def parse(self, text):
        for self.line, row in logical_lines(text):
            self.ts = LEX.findall(row.lower())
            try:
                self.statement()
                require(not self.ts, "trailing input " + " ".join(self.ts))
                self.label = 0
            except ValueError as exc:
                raise ValueError(f"line {self.line}: {exc}") from exc
        require(not self.blocks, "unclosed block")
        return Program(self.statements, self.slots)
