"""Common FAST: the language that both the compiler and the keyboard machine run.

The parser resolves names and constants and returns one Line per statement.
common.py turns the lines into native source or into lines to type.
"""

import re
from dataclasses import dataclass, field

from .syntax import SCREEN, logical_lines

LEX = re.compile(
    r'"[^"]*"|0[xX][0-9a-fA-F]+(?:_[0-9a-fA-F]+)*|0[bB][01]+(?:_[01]+)*'
    r"|(?:[0-9]+(?:_[0-9]+)*(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]-?[0-9]+)?"
    r"|[A-Za-z_]\w*|==|!=|<>|<=|>=|[+*/-]=|\S"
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
            "^",
        ),
        1,
    )
    for s in group.split()
}
COMPARISONS = ("==", "!=", "<", ">", "<=", ">=")
# These depend on whether the expression has a sign.
SIGNED = {op: "s" + op for op in ("<", ">", "<=", ">=", "shr", "/", "mod")}
PLAIN = {text: op for op, text in SIGNED.items()}
UPDATES = ("+=", "-=", "*=", "/=")
FUNCTIONS = ("sqrt", "ln", "exp", "sin", "cos", "tan", "atan")
# What a fraction can do. In such an expression AND and OR join conditions.
FRACTIONAL = (*COMPARISONS, "+", "-", "*", "/", "^", "and", "or")
RESERVED = {*PREC, *FUNCTIONS} | set(
    "true false to if else end for repeat until while break continue proc return call "
    "byte word integer fraction abs number table const input print write put key poll wait at "
    "random device output not save load verify rewind".split()
)
# These begin a statement only in native files, so they stay usable as names.
NATIVE = set(
    "record string sbyte long fixed decimal bool page import export extern asm".split()
)
SCALARS = ("word", "byte", "integer")
# The most elements of an array of fractions, which has five bytes for each.
FRACTIONS = 50
# The longest name of a file on tape.
TAPE_NAME = 16
LOOPS = ("while", "repeat", "for")


def native_only(what):
    raise ValueError(f"{what} needs native FAST, a .fast file with proc main")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def number(s):
    base = {"0x": 16, "0b": 2}.get(s[:2].lower(), 10)
    return int(s.replace("_", ""), base)


def fraction(s):
    """The five bytes of a number with a point or an exponent, as typed.

    The first has the sign in bit 7 and the exponent of ten, the others the
    eight digits, last ones first. Further digits are cut.
    """
    digits, _, power = s.replace("_", "").lower().partition("e")
    whole, _, part = digits.partition(".")
    figures = (whole + part).lstrip("0")
    if not figures:
        return bytes(5)
    exponent = len(figures) - len(part) - 1 + int(power or 0)
    require(-64 <= exponent < 64, f"{s} is out of range")
    pairs = figures[:8].ljust(8, "0")
    return bytes(
        [exponent & 127, *(int(pairs[i : i + 2], 16) for i in range(6, -1, -2))]
    )


def fraction_text(value):
    """The shortest way to type five bytes, with a point or an exponent."""
    exponent = (value[0] & 127 ^ 64) - 64
    figures = "".join(f"{b:02x}" for b in value[:0:-1]).rstrip("0") or "0"
    if exponent < -4 or exponent > 7:
        point = "." + figures[1:] if figures[1:] else ""
        text = f"{figures[0]}{point}E{exponent}"
    elif exponent < 0:
        text = "0." + "0" * (-exponent - 1) + figures
    else:
        figures = figures.ljust(exponent + 1, "0")
        text = f"{figures[: exponent + 1]}.{figures[exponent + 1 :] or '0'}"
    return ("-" if value[0] & 128 else "") + text


def with_sign(n):
    return n - 65536 if n > 32767 else n


def calculate(op, a, b):
    if op in ("^", "shl", "shr", "sshr"):
        require(b < (32768 if op == "^" else 16), "constant shift or power")
    if op == "^":
        return pow(a, b, 65536)
    if op in PLAIN:
        op, a = PLAIN[op], with_sign(a)
        b = b if op == "shr" else with_sign(b)
        if op in ("/", "mod"):
            require(b, "constant division by zero")
            quotient = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            return (quotient if op == "/" else a - quotient * b) & 65535
    if op in ("/", "mod"):
        require(b, "constant division by zero")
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


def signed(e):
    """Whether an integer or a minus sign takes part. An index does not count."""
    if e[0] in ("number", "name", "item"):
        return len(e) > 2 if e[0] == "number" else e[1].kind.startswith("integer")
    if e[0] in ("neg", "abs", "int"):
        return True
    if e[0] == "call":
        return e[2] == "integer"
    if e[0] in ("random", "device", "parse", "same", "real", "cut"):
        return False
    return any(map(signed, e[1:]))


def fractional(e):
    """Whether a fraction takes part. Indexes and arguments do not count."""
    if e[0] in ("name", "item"):
        return e[1].kind.startswith("fraction")
    if e[0] == "real" or e[0] in FUNCTIONS:
        return True
    if e[0] in ("number", "int", "random", "device", "parse", "same", "cut", "call"):
        return False
    return any(map(fractional, e[1:]))


def whole_only(e):
    """Refuse operators that need whole numbers."""
    if e[0] in PREC:
        require(e[0] in FRACTIONAL, f"{e[0]} needs whole numbers")
    if e[0] in PREC or e[0] in FUNCTIONS or e[0] in ("paren", "neg", "not", "abs"):
        for part in e[1:]:
            whole_only(part)


def finish(e, sign=None):
    """Choose the operators of a whole expression and work out its constants."""
    sign = signed(e) if sign is None else sign
    op = e[0]
    if op == "paren":
        inside = finish(e[1], sign)
        return inside if inside[0] == "number" else (op, inside)
    if op in ("neg", "not"):
        inside = finish(e[1], sign)
        if inside[0] != "number":
            return op, inside
        if op == "neg":
            return "number", -inside[1] & 65535, "signed"
        return "number", int(not inside[1]), *inside[2:]
    if op == "abs":
        inside = finish(e[1])
        if inside[0] == "number":
            return "number", abs(with_sign(inside[1])) & 65535, "signed"
        return op, inside
    if op not in PREC:
        return e
    a, b = finish(e[1], sign), finish(e[2], sign)
    op = SIGNED.get(op, op) if sign else op
    if a[0] == b[0] == "number" and op not in ("slt", "norm", "qmul"):
        return "number", calculate(op, a[1], b[1]), *(a[2:] or b[2:])
    return op, a, b


@dataclass(eq=False)
class Symbol:
    """A name of the program. The owner is the procedure that declares it."""

    name: str
    kind: str  # word byte integer bytes words integers fraction fractions table proc
    owner: "Symbol | None" = None
    size: int = 0
    values: tuple = ()
    params: list = field(default_factory=list)
    # A loop declared it.
    counts: bool = False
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
        self.constants = {"true": ("number", 1), "false": ("number", 0)}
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
            require("word" in kinds, f"undeclared {s}")
            symbol = self.declare(s, "word", False)
        require(symbol.kind in kinds, f"{s} is a {symbol.kind}")
        symbol.users.add(self.proc)
        return symbol

    def scalar(self):
        return self.lookup(self.take(), *SCALARS)

    # Expressions

    def expression(self):
        """A whole number. That of a fraction is cut."""
        e = self.terms()
        if fractional(e):
            whole_only(e)
            return "cut", e
        return finish(e)

    def whole(self):
        """The same where a fraction needs integer( )."""
        e = self.expression()
        require(e[0] != "cut", "a fraction here needs integer( )")
        return e

    def value(self, target=False):
        """Either. If it goes to a fraction, all of it is one."""
        e = self.terms()
        if not target and not fractional(e):
            return finish(e)
        whole_only(e)
        return "fraction", e

    def terms(self, level=1):
        left = self.operand()
        while PREC.get(self.peek(), 0) >= level or self.peek() in ("=", "<>"):
            op = self.take()
            require(op not in ("=", "<>"), "use == or != to compare")
            left = op, left, self.terms(PREC[op] + 1)
        return left

    def operand(self):
        if part := self.slice():
            return self.compare(part)
        s = self.take()
        if s == "(":
            left = "paren", self.terms()
            self.take(")")
        elif s in ("-", "not"):
            left = "neg" if s == "-" else "not", self.operand()
        elif s in self.constants:
            left = self.constants[s]
        elif self.pointed(s):
            left = "real", fraction(s)
        elif s[0].isdigit():
            require(
                number(s) <= 65535,
                f"{s} is greater than 65535. A fraction can be, as {s}.0",
            )
            left = "number", number(s)
        elif s in ("random", "device", "abs", "integer", "number", *FUNCTIONS):
            left = self.function(s)
        elif s[0] == '"' and len(s) == 3 and s[1] in SCREEN:
            left = "number", 32 + SCREEN.index(s[1])
        else:
            require(s[0] != '"', "text belongs in print, write, put or table")
            left = self.reference(s)
        return left

    @staticmethod
    def pointed(s):
        """Whether this is a number with a point or an exponent."""
        plain = s[:2].lower() not in ("0x", "0b") and (s[0].isdigit() or s[0] == ".")
        return plain and s != "." and not s.replace("_", "").isdigit()

    def function(self, s):
        self.take("(")
        if s == "abs" or s in FUNCTIONS:
            left = self.terms()
            self.take(")")
            return s, left
        if s == "number":
            left = self.slice()
            require(left, "number needs name[from : count]")
            self.take(")")
            return "parse", left
        left = self.expression()
        if s == "device":
            self.take(",")
            command = self.expression()
            self.take(",")
            left = s, left, command, self.expression()
            self.take(")")
            return left
        self.take(")")
        if s == "random":
            return s, left
        if left[0] == "number":
            return "number", left[1], "signed"
        return "int", left

    def compare(self, part):
        """name[from : count] == "text", or two parts of arrays."""
        op = self.take() if self.ts else ""
        require(op in ("==", "!="), "a part of an array needs == or !=")
        if self.peek()[:1] == '"':
            return "same", op, part, ("text", self.quoted())
        other = self.slice()
        require(other, "expected a text or name[from : count]")
        return "same", op, part, other

    def reference(self, s):
        if self.peek() == "(":
            native_only("a call inside an expression")
        if not self.accept("["):
            return "name", self.lookup(s, *SCALARS, "fraction")
        symbol = self.lookup(s, "bytes", "words", "integers", "fractions", "table")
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
            if slices:
                saved = self.ts.copy()
                part = self.slice()
                if part and self.peek() not in ("==", "!="):
                    result.append(part)
                    continue
                self.ts = saved
            e = self.expression() if slices else self.value()
            if signed(e) and e[0] != "fraction":
                e = e if slices else ("signed", e)
            width = self.expression() if not slices and self.accept(":") else None
            result.append(("value", e, width))
        return tuple(result)

    def slice(self, limit=255):
        """Read name[from : count], or nothing if this is an expression."""
        if self.ts[1:2] != ["["] or ":" not in self.ts:
            return None
        saved = self.ts.copy()
        name = self.take()
        self.take("[")
        start = self.terms()
        if not self.accept(":"):
            self.ts = saved
            return None
        symbol = self.lookup(name, "bytes", "table")
        count = self.terms()
        self.take("]")
        sign = signed(start) or signed(count)
        start, count = (self.bound(e, sign) for e in (start, count))
        if start[0] == count[0] == "number":
            require(
                count[1] <= limit and start[1] + count[1] <= symbol.size,
                f"{name} has elements 0 to {symbol.size - 1}",
            )
        return "slice", symbol, start, count

    @staticmethod
    def bound(e, sign):
        if not fractional(e):
            return finish(e, sign)
        whole_only(e)
        return "cut", e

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
        self.ts.insert(0, s)
        if part := self.slice():
            return self.tell(*part[1:])
        target = self.reference(self.take())
        require(
            target[0] == "name" or target[1].kind != "table",
            f"{s} is a table, which cannot change",
        )
        op = self.take()
        require(op == "=" or op in UPDATES, "expected an assignment")
        if target[1].kind.startswith("fraction"):
            e = self.value(True)
            args = ("let", target, e) if op == "=" else ("update", op[0], target, e)
            self.emit(*args)
        elif op == "=" and self.peek()[:1] == '"':
            self.copy(target)
        elif op == "=":
            self.emit("let", target, self.whole())
        else:
            e = self.whole()
            sign = signed(target) or signed(e)
            op = SIGNED.get(op[0], op[0]) if sign else op[0]
            self.emit("update", op, target, e)

    def tell(self, symbol, start, count):
        """name[from : count] = number writes its digits, aligned to the right."""
        require(
            symbol.kind == "bytes", f"{symbol.name} is a table, which cannot change"
        )
        self.take("=")
        require(self.peek()[:1] != '"', "a text needs name[from]")
        e = self.value()
        if e[0] != "fraction" and signed(e):
            e = "signed", e
        self.emit("tell", symbol, start, count, e)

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

    def do_const(self):
        s = self.new_name()
        require(s not in self.names and s not in self.scope, f"{s} is declared twice")
        self.take("=")
        e = self.terms()
        if e[0] == "neg" and e[1][0] == "real":
            top, *digits = e[1][1]
            e = "real", bytes([top ^ 128 if any(digits) else 0, *digits])
        if e[0] != "real":
            require(not fractional(e), "a constant fraction is one number")
            e = finish(e)
            require(e[0] == "number", "expected a constant")
        self.constants[s] = e

    def do_word(self, kind="word"):
        s = self.new_name()
        if self.accept("["):
            require(not self.proc, "declare arrays outside procedures")
            require(not self.blocks, "declare arrays outside blocks")
            size = self.constant()
            self.take("]")
            limit = {"byte": 256, "fraction": FRACTIONS}.get(kind, 127)
            whole = kind == "byte" and size % 256 == 0 and size <= 13 * 256
            require(
                0 < size <= limit or size and whole,
                f"a {kind} array has 1 to {limit} elements"
                + (" or a multiple of 256" if kind == "byte" else ""),
            )
            return self.emit("array", self.declare(s, kind + "s", size=size))
        value = None
        if self.accept("="):
            value = self.value(True) if kind == "fraction" else self.whole()
        symbol = self.declare(s, kind)
        symbol.users.add(self.proc)
        return self.emit("declare", symbol, value, len(self.blocks))

    def do_byte(self):
        self.do_word("byte")

    def do_integer(self):
        self.do_word("integer")

    def do_fraction(self):
        self.do_word("fraction")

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
            counter = self.lookup(s, *SCALARS)
        else:
            counter = self.declare(s, "word", counts=True)
            counter.users.add(self.proc)
        self.take("=")
        start = self.whole()
        if self.peek() == "downto":
            native_only("downto")
        self.take("to")
        limit = self.whole()
        if signed(start) or signed(limit):
            require(counter.kind == "integer", f"this loop needs integer {s}")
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
            if kind not in SCALARS:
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
            args.append(self.whole())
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
        self.emit("input", self.lookup(self.take(), *SCALARS, "fraction"))

    def cassette(self, op):
        """save "NAME", name[from : count], or the same with load."""
        require(self.peek()[:1] == '"', f"{op} needs a name in quotes")
        name = self.quoted()
        require(
            len(name) <= TAPE_NAME, f"a name on tape has up to {TAPE_NAME} characters"
        )
        require(self.ts, f"{op} without an array is a command of the machine")
        self.take(",")
        part = self.slice(65535)
        require(part and part[1].kind == "bytes", f"{op} needs name[from : count]")
        require(part[3][:2] != ("number", 0), "nothing to " + op)
        self.emit(op, name, *part[1:])

    def do_save(self):
        self.cassette("save")

    def do_load(self):
        self.cassette("load")

    def do_rewind(self):
        self.emit("rewind")

    def do_key(self):
        self.emit("key", self.scalar())

    def do_poll(self):
        self.emit("poll", self.scalar())

    def do_wait(self):
        self.emit("wait", self.whole())

    def do_output(self):
        self.emit("output", self.whole())

    def do_at(self):
        row = self.expression()
        self.take(",")
        self.emit("at", row, self.whole())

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
