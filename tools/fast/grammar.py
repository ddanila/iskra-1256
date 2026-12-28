"""Common FAST: the language that both the compiler and the keyboard machine run.

The parser resolves names and constants and returns one Line per statement.
common.py turns the lines into native source or into lines to type.
"""

import re
from dataclasses import dataclass, field

from .syntax import SCREEN, logical_lines

LEX = re.compile(
    r'"[^"]*"|0[xX][0-9a-fA-F]+(?:_[0-9a-fA-F]+)*|0[bB][01]+(?:_[01]+)*'
    r"|[0-9]+(?:_[0-9]+)*|[A-Za-z_]\w*|==|!=|<>|<=|>=|[+*/-]=|\S"
)
NAME = re.compile("[a-z][a-z0-9_]*")
PREC = {
    s: i
    for i, group in enumerate(
        (
            "or",
            "xor",
            "and",
            "== != < > <= >= slt norm",
            "shl shr",
            "+ -",
            "* / mod qmul",
        ),
        1,
    )
    for s in group.split()
}
COMPARISONS = ("==", "!=", "<", ">", "<=", ">=")
UPDATES = ("+=", "-=", "*=", "/=")
RESERVED = set(PREC) | set(
    "true false to if else end for repeat until while break continue proc return call "
    "byte word decimal table const input print write put key poll wait at random "
    "dec dprint bcdadd bcdsub not".split()
)
# These begin a statement only in native files, so they stay usable as names.
NATIVE = set(
    "record string integer sbyte long fixed bool page import export extern asm".split()
)
LOOPS = ("while", "repeat", "for")


def native_only(what):
    raise ValueError(f"{what} needs native FAST, a .fast file with proc main")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def number(s):
    base = {"0x": 16, "0b": 2}.get(s[:2].lower(), 10)
    return int(s.replace("_", ""), base)


def calculate(op, a, b):
    if op in ("/", "mod"):
        require(b, "constant division by zero")
    if op in ("shl", "shr"):
        require(b < 16, "constant shift")
    return (
        int(
            {
                "+": lambda: a + b,
                "-": lambda: a - b,
                "*": lambda: a * b,
                "/": lambda: a // b,
                "mod": lambda: a % b,
                "and": lambda: a & b,
                "or": lambda: a | b,
                "xor": lambda: a ^ b,
                "shl": lambda: a << b,
                "shr": lambda: a >> b,
                "==": lambda: a == b,
                "!=": lambda: a != b,
                "<": lambda: a < b,
                ">": lambda: a > b,
                "<=": lambda: a <= b,
                ">=": lambda: a >= b,
            }[op]()
        )
        & 65535
    )


def contains(e, op):
    """Whether an operator or operand of this kind occurs in an expression."""
    return e[0] == op or any(isinstance(x, tuple) and contains(x, op) for x in e[1:])


@dataclass(eq=False)
class Symbol:
    """A name of the program. The owner is the procedure that declares it."""

    name: str
    kind: str  # word byte bytes words table decimal proc
    owner: "Symbol | None" = None
    size: int = 0
    values: tuple = ()
    params: list = field(default_factory=list)
    users: set = field(default_factory=set)


@dataclass
class Line:
    number: int
    op: str
    args: tuple = ()


@dataclass
class Program:
    lines: list
    symbols: list


class Parser:
    def __init__(self, strict=True):
        self.strict = strict
        self.names = {}
        self.scope = {}
        self.constants = {"true": 1, "false": 0}
        self.symbols = []
        self.lines = []
        self.blocks = []
        self.proc = None
        self.calls = []

    # Tokens

    def peek(self):
        return self.ts[0] if self.ts else ""

    def take(self, expect=None):
        require(self.ts, "missing " + (expect or "operand"))
        s = self.ts.pop(0)
        require(not expect or s == expect, f"expected {expect}, got {s}")
        return s

    def accept(self, s):
        if self.peek() != s:
            return False
        self.ts.pop(0)
        return True

    # Names

    def new_name(self):
        s = self.take()
        require(NAME.fullmatch(s) and s not in RESERVED, f"expected a name, got {s}")
        require(s not in self.constants, f"{s} is a constant")
        return s

    def declare(self, s, kind, local=None, **more):
        local = self.proc if local is None else local
        table = self.scope if local else self.names
        require(s not in table, f"{s} is declared twice")
        symbol = Symbol(s, kind, local or None, **more)
        table[s] = symbol
        self.symbols.append(symbol)
        return symbol

    def lookup(self, s, *kinds):
        require(s not in self.constants, f"{s} is a constant")
        require(NAME.fullmatch(s) and s not in RESERVED, f"expected a name, got {s}")
        symbol = self.scope.get(s) or self.names.get(s)
        if not symbol:
            require(not self.strict, f"undeclared {s}")
            require(set(kinds) & {"word", "decimal"}, f"undeclared {s}")
            symbol = self.declare(s, "word" if "word" in kinds else "decimal", False)
        require(symbol.kind in kinds, f"{s} is a {symbol.kind}")
        symbol.users.add(self.proc)
        return symbol

    def scalar(self):
        return self.lookup(self.take(), "word", "byte")

    # Expressions

    def fold(self, op, a, b):
        if a[0] == b[0] == "number" and op in ("slt", "norm", "qmul"):
            return op, a, b
        if a[0] == b[0] == "number":
            return "number", calculate(op, a[1], b[1])
        return op, a, b

    def expression(self, level=1):
        s = self.take()
        if s == "(":
            left = self.expression()
            self.take(")")
            if left[0] != "number":
                left = "paren", left
        elif s in ("-", "not"):
            inside = self.expression(8)
            if inside[0] == "number":
                n = inside[1]
                left = "number", -n & 65535 if s == "-" else int(not n)
            else:
                left = "neg" if s == "-" else "not", inside
        elif s[0].isdigit() or s in self.constants:
            n = self.constants[s] if s in self.constants else number(s)
            require(n <= 65535, f"{s} is greater than 65535")
            left = "number", n
        elif s == "random":
            self.take("(")
            left = "random", self.expression()
            self.take(")")
        elif s[0] == '"' and len(s) == 3 and s[1] in SCREEN:
            left = "number", 32 + SCREEN.index(s[1])
        else:
            require(s[0] != '"', "text belongs in print, write, put or table")
            left = self.reference(s)
        while PREC.get(self.peek(), 0) >= level or self.peek() in ("=", "<>"):
            op = self.take()
            require(op not in ("=", "<>"), "use == or != to compare")
            left = self.fold(op, left, self.expression(PREC[op] + 1))
        return left

    def reference(self, s):
        if self.peek() == "(":
            native_only("a call inside an expression")
        if not self.accept("["):
            return "name", self.lookup(s, "word", "byte")
        symbol = self.lookup(s, "bytes", "words", "table")
        index = self.expression()
        self.take("]")
        self.within(symbol, index)
        return "item", symbol, index

    def within(self, symbol, index):
        ok = index[0] != "number" or index[1] < symbol.size
        require(ok, f"{symbol.name} has elements 0 to {symbol.size - 1}")

    def constant(self):
        e = self.expression()
        require(e[0] == "number", "expected a constant")
        return e[1]

    def items(self, slices):
        """What print, write and put show, in order."""
        result = []
        while self.ts:
            if result:
                self.take(",")
            s = self.peek()
            if s[:1] == '"':
                self.take()
                for c in s[1:-1]:
                    require(c in SCREEN, f"the display has no character {c}")
                result.append(("text", s[1:-1]))
                continue
            if slices and (cut := self.slice()):
                result.append(cut)
                continue
            e = self.expression()
            width = self.expression() if not slices and self.accept(":") else None
            result.append(("value", e, width))
        return tuple(result)

    def slice(self):
        """Read name[from : count], or nothing if this is an expression."""
        if self.ts[1:2] != ["["] or ":" not in self.ts:
            return None
        saved = self.ts.copy()
        name = self.take()
        self.take("[")
        start = self.expression()
        if not self.accept(":"):
            self.ts = saved
            return None
        symbol = self.lookup(name, "bytes", "table")
        count = self.expression()
        self.take("]")
        if start[0] == count[0] == "number":
            require(
                count[1] < 256 and start[1] + count[1] <= symbol.size,
                f"{name} has elements 0 to {symbol.size - 1}",
            )
        return "slice", symbol, start, count

    # Statements

    def emit(self, op, *args):
        self.lines.append(Line(self.line, op, args))

    def statement(self):
        s = self.take()
        following = self.peek()
        if s in NATIVE and (NAME.match(following) or following == '"'):
            native_only(s)
        if following == "(" and s not in RESERVED:
            return self.call(s)
        action = getattr(self, "do_" + s, None) if s in RESERVED else None
        if action:
            return action()
        require(s not in RESERVED, f"unexpected {s}")
        return self.assign(s)

    def assign(self, s):
        known = self.scope.get(s) or self.names.get(s)
        if known and known.kind == "decimal":
            return self.assign_decimal(known)
        target = self.reference(s)
        require(
            target[0] == "name" or target[1].kind != "table",
            f"{s} is a table, which cannot change",
        )
        op = self.take()
        require(op == "=" or op in UPDATES, "expected an assignment")
        if op == "=" and self.peek()[:1] == '"':
            self.copy(target)
        elif op == "=":
            self.emit("let", target, self.expression())
        else:
            self.emit("update", op[0], target, self.expression())

    def copy(self, target):
        """name[start] = "text" stores the text from that element on."""
        kind, symbol, *start = target
        require(
            kind == "item" and symbol.kind == "bytes", "only a byte array takes text"
        )
        text = self.quoted()
        if start[0][0] == "number":
            require(
                start[0][1] + len(text) <= symbol.size,
                f"{symbol.name} has elements 0 to {symbol.size - 1}",
            )
        self.emit("copy", symbol, start[0], text)

    def quoted(self):
        text = self.take()[1:-1]
        for c in text:
            require(c in SCREEN, f"the display has no character {c}")
        return text

    def assign_decimal(self, to):
        """a = 5, a = b, a = b + c and a += b in terms of the two operations."""

        def operand():
            return self.lookup(self.take(), "decimal")

        op = self.take()
        if op in ("+=", "-="):
            return self.emit("bcdadd" if op == "+=" else "bcdsub", to, to, operand())
        require(op == "=", "a decimal takes = += -=")
        if self.peek()[:1].isdigit():
            return self.set_decimal(to)
        first = operand()
        op = self.peek()
        if op in ("+", "-"):
            self.take()
            return self.emit("bcdadd" if op == "+" else "bcdsub", to, first, operand())
        if first is not to:
            self.emit("dec", to, 0)
            self.emit("bcdadd", to, to, first)

    def set_decimal(self, to):
        value = number(self.take())
        require(value < 10**16, "a decimal has 16 digits")
        self.emit("dec", to, value)

    def do_const(self):
        s = self.new_name()
        require(s not in self.names and s not in self.scope, f"{s} is declared twice")
        self.take("=")
        self.constants[s] = self.constant()

    def do_word(self, kind="word"):
        s = self.new_name()
        if self.accept("["):
            require(not self.proc, "declare arrays outside procedures")
            require(not self.blocks, "declare arrays outside blocks")
            size = self.constant()
            self.take("]")
            limit = 127 if kind == "word" else 256
            whole = kind == "byte" and size % 256 == 0 and size <= 13 * 256
            require(
                0 < size <= limit or size and whole,
                f"a {kind} array has 1 to {limit} elements"
                + (" or a multiple of 256" if kind == "byte" else ""),
            )
            return self.emit("array", self.declare(s, kind + "s", size=size))
        value = self.expression() if self.accept("=") else None
        symbol = self.declare(s, kind)
        symbol.users.add(self.proc)
        return self.emit("declare", symbol, value, len(self.blocks))

    def do_byte(self):
        self.do_word("byte")

    def do_decimal(self):
        symbol = self.declare(self.new_name(), "decimal")
        if self.accept("="):
            require(self.peek()[:1].isdigit(), "expected a number")
            self.set_decimal(symbol)

    def do_table(self):
        require(not self.proc and not self.blocks, "declare tables outside blocks")
        s = self.new_name()
        if self.peek() == ":":
            native_only("a signed table")
        self.take("=")
        parts = []
        while True:
            if self.peek()[:1] == '"':
                parts.append(self.quoted())
                require(parts[-1], "empty text")
            else:
                parts.append(self.constant())
                require(parts[-1] < 256, "a table holds values up to 255")
            if not self.accept(","):
                break
        size = sum(len(p) if isinstance(p, str) else 1 for p in parts)
        self.emit("table", self.declare(s, "table", size=size, values=tuple(parts)))

    def do_if(self):
        self.emit("if", self.expression())
        self.blocks.append("if")

    def do_else(self):
        require(self.blocks and self.blocks[-1] == "if", "else without if")
        if self.accept("if"):
            return self.emit("elif", self.expression())
        self.blocks[-1] = "else"
        return self.emit("else")

    def do_while(self):
        self.emit("while", self.expression())
        self.blocks.append("while")

    def do_repeat(self):
        self.emit("repeat")
        self.blocks.append("repeat")

    def do_until(self):
        require(self.blocks and self.blocks.pop() == "repeat", "until without repeat")
        self.emit("until", self.expression())

    def do_for(self):
        s = self.new_name()
        if s in self.scope or s in self.names:
            counter = self.lookup(s, "word", "byte")
        else:
            counter = self.declare(s, "word")
            counter.users.add(self.proc)
        self.take("=")
        start = self.expression()
        if self.peek() == "downto":
            native_only("downto")
        self.take("to")
        limit = self.expression()
        if counter.kind == "byte" and limit[0] == "number":
            require(limit[1] < 256, f"{s} is a byte, which ends at 255")
        self.emit("for", counter, start, limit)
        self.blocks.append("for")

    def leave(self, s):
        require(set(self.blocks) & set(LOOPS), s + " outside a loop")
        self.emit(s)

    def do_break(self):
        self.leave("break")

    def do_continue(self):
        self.leave("continue")

    def do_proc(self):
        require(not self.blocks, "a procedure inside a block")
        s = self.new_name()
        require(s != "main", "proc main belongs in a .fast file")
        proc = self.declare(s, "proc", False)
        self.proc = proc
        self.take("(")
        while not self.accept(")"):
            if proc.params:
                self.take(",")
            name = self.new_name()
            kind = self.take() if self.accept(":") else "word"
            if kind not in ("word", "byte"):
                native_only(f"a {kind} parameter")
            proc.params.append(self.declare(name, kind))
        if self.peek() == ":":
            native_only("a return value")
        self.emit("proc", proc)
        self.blocks.append("proc")

    def do_return(self):
        require(self.proc, "return outside a procedure")
        if self.ts:
            native_only("a return value")
        self.emit("return")

    def do_end(self):
        require(self.blocks, "end without a block")
        kind = self.blocks.pop()
        require(kind != "repeat", "close repeat with until")
        self.emit("end", kind)
        if kind == "proc":
            self.proc, self.scope = None, {}

    def do_call(self):
        self.call(self.take())

    def call(self, s):
        require(NAME.fullmatch(s) and s not in RESERVED, f"expected a name, got {s}")
        self.take("(")
        args = []
        while not self.accept(")"):
            if args:
                self.take(",")
            args.append(self.expression())
        self.emit("call", s, tuple(args))
        self.calls.append((self.line, self.proc, self.lines[-1]))

    def do_print(self):
        self.emit("print", self.items(False))

    def do_write(self):
        require(self.ts, "missing operand")
        self.emit("write", self.items(False))

    def do_put(self):
        require(self.ts, "missing operand")
        self.emit("put", self.items(True))

    def do_input(self):
        """A number for a variable, or text for name[from : count]."""
        if self.ts[1:2] == ["["]:
            cut = self.slice()
            require(cut and cut[1].kind == "bytes", "text needs name[from : count]")
            return self.emit("ask", *cut[1:])
        self.emit("input", self.scalar())

    def do_key(self):
        self.emit("key", self.scalar())

    def do_poll(self):
        self.emit("poll", self.scalar())

    def do_wait(self):
        self.emit("wait", self.expression())

    def do_at(self):
        row = self.expression()
        self.take(",")
        self.emit("at", row, self.expression())

    def do_dec(self):
        s = self.new_name()
        if s not in self.names and s not in self.scope:
            self.declare(s, "decimal")
        symbol = self.lookup(s, "decimal")
        self.take("=")
        require(self.peek()[:1].isdigit(), "expected a number")
        self.set_decimal(symbol)

    def do_dprint(self):
        self.emit("dprint", self.lookup(self.take(), "decimal"))

    def carried(self, op):
        names = [self.take()]
        for _ in range(2):
            self.take(",")
            names.append(self.take())
        self.emit(op, *(self.lookup(s, "decimal") for s in names))

    def do_bcdadd(self):
        self.carried("bcdadd")

    def do_bcdsub(self):
        self.carried("bcdsub")

    def link(self):
        """Resolve calls, which may precede their procedure."""
        graph = {}
        for line, caller, row in self.calls:
            self.line = line
            s, args = row.args
            proc = self.names.get(s)
            require(proc and proc.kind == "proc", f"no procedure {s}")
            count = len(proc.params)
            require(len(args) == count, f"{s} takes {count} arguments")
            row.args = proc, args
            graph.setdefault(caller, set()).add(proc)
        for line, caller, row in self.calls:
            self.line = line
            reached, queue = set(), [row.args[0]]
            while queue:
                p = queue.pop()
                require(p is not caller, f"{p.name} calls itself")
                if p not in reached:
                    reached.add(p)
                    queue += graph.get(p, ())

    def parse(self, text):
        self.line = 0
        try:
            for self.line, row in logical_lines(text):
                self.ts = [t if t[0] == '"' else t.lower() for t in LEX.findall(row)]
                self.statement()
                require(not self.ts, "unexpected " + " ".join(self.ts))
            require(not self.blocks, "unclosed " + "".join(self.blocks[-1:]))
            self.link()
        except ValueError as exc:
            raise ValueError(f"line {self.line}: {exc}") from exc
        return Program(self.lines, self.symbols)
