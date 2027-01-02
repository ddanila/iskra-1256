"""What an expression means, settled before any code is made.

Whole numbers have 16 bits in every program, and an operand with a sign gives one to the
whole expression. The rest of the compiler works with the widths of its operands. This
pass puts it right: it adds the conversions that keep every bit that matters, and it
leaves an operation on bytes where the result is the same. For that it follows the least
and the greatest value that each part can have.

An operand or a place that is LONG, FIXED or DECIMAL makes every step of the expression one
of that type.

A statement is worked out from left to right. The compiler takes the index of an assignment
after the value, so an index that a call could change before that waits in a variable.
"""

from typing import NamedTuple

from .backend import ELEMENTS, PAIRS, PLANES, SHORT, TABLES, WIDE, width
from . import kernels
from .numeric import CASTS, SCALE, Constant, decode, encode
from .syntax import walk

RANGE = {
    "bool": (0, 1),
    "byte": (0, 255),
    "page": (0, 255),
    "word": (0, 65535),
    "sbyte": (-128, 127),
    "integer": (-32768, 32767),
}
SIGNED = ("sbyte", "integer")
# How many units a one has
SCALES = {"long": 1, "fixed": SCALE}
SMALL = ("bool", "byte", "page")
# These remember what they did last.
DRAWING = ("random", "device", "io", "xchg", "poll")
STEPS = ("+", "-", "*", "/", "mod", "and", "or", "xor", "shl", "shr", "neg", "own")
COMPARISONS = ("=", "<>", "<", ">", "<=", ">=")
# The low byte of the result depends on nothing but the low bytes of the operands.
LOW = ("+", "-", "*", "and", "or", "xor", "shl")
ORDER = {
    "=": lambda a, b: a == b,
    "<>": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b,
    ">=": lambda a, b: a >= b,
}


# What an expression does that matters to its neighbours: it reads something that a
# procedure can change, it calls what remembers its last call, or it calls a procedure.
READS, DRAWS, CALLS = 1, 2, 4


def disturbed(first, second):
    """Whether two expressions with these facts give something else the other way round."""
    return bool(
        first & CALLS
        and second
        or second & CALLS
        and first
        or first & DRAWS
        and second & DRAWS
    )


class Name(NamedTuple):
    kind: str
    # The elements of an array or a table, or the sizes of a matrix
    size: object = 0
    # The number that a constant stands for
    number: object = None


class Value(NamedTuple):
    """A part of an expression with its type, and the least and greatest value."""

    e: object
    kind: str
    low: int
    high: int

    @property
    def constant(self):
        n = self.e[1] if isinstance(self.e, tuple) and self.e[0] == "neg" else self.e
        return isinstance(n, int) or n in ("true", "false")

    def within(self, low, high):
        return low <= self.low and self.high <= high


def number(n):
    kind = "sbyte" if n < 0 else "byte"
    if not -129 < n < 256:
        kind = "integer" if n < 0 else "word"
    return Value(n if n >= 0 else ("neg", -n), kind, n, n)


def boolean(n):
    """TRUE or FALSE, which keeps its type."""
    return Value("true" if n else "false", "bool", n, n)


def wrapped(n, kind):
    """What a place of this type keeps of a number."""
    least, most = RANGE[kind]
    return (n - least) % (most - least + 1) + least


def flat(e):
    """The names and the numbers in an expression."""
    if not isinstance(e, tuple):
        return [e]
    return [] if e[0] == "fraction" else [x for part in e[1:] for x in flat(part)]


def cast(v, kind):
    """The same bits as another type."""
    if v.constant:
        return number(wrapped(v.low, kind)).e if v.low >= 0 else v.e
    if v.kind == kind:
        return v.e
    return "call", kind, v.e


def divided(op, a, b):
    if not b:
        raise ValueError("division by zero")
    quotient = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
    return quotient if op == "/" else a - quotient * b


def calculate(op, a, b, sign):
    if op in ("/", "mod"):
        n = divided(op, a, b)
    elif op == "shl":
        n = a << min(b & 65535, 16)
    else:
        n = {
            "+": lambda: a + b,
            "-": lambda: a - b,
            "*": lambda: a * b,
            "and": lambda: a & b,
            "or": lambda: a | b,
            "xor": lambda: a ^ b,
            "shr": lambda: a >> min(b & 65535, 16),
        }[op]()
    return wrapped(n, "integer" if sign else "word")


def step(op, kind, a, b):
    """What a step between two LONG or FIXED numbers gives, to the last bit."""
    scale = SCALES[kind]
    if op == "*":
        n = divided("/", a * b, scale)
    elif op == "/":
        n = divided(op, a * scale, b)
    else:
        n = {"+": a + b, "-": a - b}[op] if op != "mod" else divided(op, a, b)
    text = str(decode(kind, n % 256 ** width(kind)))
    size = text.lstrip("-")
    e = int(size) if kind == "long" else ("fraction", size)
    return ("neg", e) if text != size else e


def bounds(op, a, b):
    """The least and the greatest result before it wraps."""
    if op == "+":
        return a.low + b.low, a.high + b.high
    if op == "-":
        return a.low - b.high, a.high - b.low
    if op == "*" or op == "shl":
        by = (b.low, b.high)
        if op == "shl":
            by = [1 << min(max(n, 0), 16) for n in by]
        products = [x * y for x in (a.low, a.high) for y in by]
        return min(products), max(products)
    if op == "shr":
        by = [min(max(n, 0), 16) for n in (b.low, b.high)]
        ends = [x >> y for x in (a.low, a.high) for y in by]
        return min(ends), max(ends)
    if op == "/":
        most = max(abs(a.low), abs(a.high))
        if a.low >= 0 and b.low >= 0:
            return a.low // max(b.high, 1), a.high // max(b.low, 1)
        return -most, most
    if op == "mod":
        most = max(abs(b.low), abs(b.high)) - 1
        high = min(max(a.high, 0), most)
        return (0 if a.low >= 0 else -min(-a.low, most)), high
    # AND keeps no bit that one operand without a sign lacks.
    if op == "and" and (a.low >= 0 or b.low >= 0):
        return 0, min(v.high for v in (a, b) if v.low >= 0)
    if a.low >= 0 and b.low >= 0:
        return 0, (1 << max(a.high, b.high).bit_length()) - 1
    return -32768, 32767


class Meaning:
    def __init__(self, procs, checked=False, raw=False):
        """CHECKED adds a test to each index. RAW memory access can change a counter."""
        self.names = {}
        # Local names that hide others and have not been declared yet
        self.later = set()
        self.procs = procs
        self.checked = checked
        self.raw = raw
        self.line = 0
        # What a counter can be inside its loop
        self.counters = {}

    # Names

    def look(self, name):
        if name in self.later:
            raise ValueError(f"{name} is declared further down")
        if name not in self.names:
            raise ValueError("unknown name " + name)
        return self.names[name]

    def known(self, name, kind, cells):
        """A name as the compiler keeps it."""
        size, constant = 0, None
        if kind in ("array", "string", *PAIRS, *PLANES):
            size = cells[1]
        elif kind == "matrix":
            size = cells[1:]
        elif kind in TABLES:
            size = len(cells)
        elif isinstance(cells, Constant):
            constant = cells.number
        elif kind == "bool" and isinstance(cells[0], int):
            constant = cells[0]
        self.names[name] = Name(kind, size, constant)

    def local(self, s):
        """A name that a procedure declares."""
        _, name, kind, size, x = s
        constant = None
        if kind == "const":
            v = self.value(x) if not self.wide(x) else None
            kind = v.kind if v else self.wide(x)
            constant = v.low if v and v.constant else x if not v else None
        elif kind in ("record", "records"):
            for key in [k for k in self.names if k.startswith(name + ".")]:
                del self.names[key]
            if kind == "record":
                fields = {field: Name(type_) for field, type_ in size}
            else:
                fields = {f: Name(type_ + "_plane", size[0]) for f, type_ in size[1:]}
            self.names |= {f"{name}.{field}": found for field, found in fields.items()}
        elif kind in TABLES:
            size = len(size)
        elif isinstance(size, tuple):
            kind = "matrix"
        elif size is not None and kind != "string":
            ending = "_plane" if kind in WIDE else "_array"
            kind = "array" if kind == "byte" else kind + ending
        self.names[name] = Name(kind, size or 0, constant)

    # Types

    def wide(self, e):
        """The type of an expression with LONG, FIXED or DECIMAL in it, or None."""
        if isinstance(e, int):
            return "long" if e > 65535 else None
        if isinstance(e, str):
            name = self.look(e)
            if isinstance(name.number, str):
                return "fixed"
            return name.kind if name.kind in WIDE else None
        op, *parts = e
        if op == "fraction":
            return "fixed"
        if op == "call":
            kind = self.result(e)
            return kind if kind in WIDE else None
        if op == "index":
            kind = self.element(self.look(e[1]).kind)
            return kind if kind in WIDE else None
        if op in COMPARISONS or op == "not":
            return None
        return next(filter(None, map(self.wide, parts)), None)

    def result(self, e):
        _, name, *args = e
        if name in self.procs:
            return self.procs[name].result
        if name in ("random", "device"):
            return "word"
        if name in CASTS or name == "decimal":
            return name
        if name in ("min", "max", "abs", "isqrt"):
            return next(filter(None, map(self.wide, args)), None)
        return "bool" if name in ("poll", "add_carry", "sub_borrow") else "byte"

    def signed(self, e):
        """Whether something in it has a sign. Indices and arguments do not count."""
        if isinstance(e, int):
            return False
        if isinstance(e, str):
            name = self.look(e)
            negative = isinstance(name.number, int) and name.number < 0
            return negative or name.kind in SIGNED
        op, *parts = e
        if op == "neg" or op == "call" and parts[0] == "abs":
            return True
        if op == "call":
            if parts[0] in ("min", "max"):
                return any(map(self.signed, parts[1:]))
            return self.result(e) in SIGNED
        if op == "index":
            return self.element(self.look(parts[0]).kind) in SIGNED
        return op != "fraction" and any(map(self.signed, parts))

    @staticmethod
    def element(kind):
        return ELEMENTS.get(kind, "byte")

    # Values

    def value(self, e, sign=None):
        """An expression that keeps all its bits. A larger one passes its sign on."""
        v = self.exact(e, self.signed(e) if sign is None else sign)
        if v.kind in ("word", "integer") and v.within(0, 255) and not v.constant:
            return v._replace(e=("call", "byte", v.e), kind="byte")
        return v

    def exact(self, e, sign):
        v = self.part(e, sign)
        if sign and v.kind == "word" and v.high > 32767:
            if v.constant:
                return number(wrapped(v.low, "integer"))
            return Value(cast(v, "integer"), "integer", -32768, 32767)
        return v

    def part(self, e, sign):
        if isinstance(e, int):
            return number(wrapped(e, "integer") if sign else e)
        if isinstance(e, str):
            return self.name(e, sign)
        op, *parts = e
        if op == "own":
            return self.value(parts[0])
        if op == "neg":
            return self.negative(parts[0])
        if op == "not":
            return Value(("not", self.truth(parts[0], sign)), "bool", 0, 1)
        if op == "call":
            return self.call(e)
        if op == "index":
            kind = self.element(self.look(parts[0]).kind)
            return Value(self.index(e), kind, *RANGE[kind])
        if op in COMPARISONS:
            return self.compare(op, *parts, sign)
        if op == "^":
            return self.power(*parts, sign)
        if op in ("slt", "qmul", "norm"):
            a, b = (self.value(x, sign) for x in parts)
            if op == "slt":
                e = "<", cast(a, "integer"), cast(b, "integer")
                return Value(e, "bool", 0, 1)
            return Value(
                ("call", "_" + op, cast(a, "word"), cast(b, "word")), "word", 0, 65535
            )
        return self.arithmetic(op, *parts, sign)

    def name(self, e, sign):
        name = self.look(e)
        if isinstance(name.number, int) and name.kind != "bool":
            return self.part(name.number, sign and name.number >= 0)
        kind = "page" if name.kind in ("array", "records") else name.kind
        if kind not in RANGE:
            raise ValueError("aggregate requires field or index")
        if name.number is not None:
            return boolean(name.number)
        return Value(e, kind, *self.counters.get(e, RANGE[kind]))

    def negative(self, x):
        v = self.value(x, True)
        if v.constant:
            return number(calculate("-", 0, v.low, True))
        low, high = -v.high, -v.low
        if high > 32767:
            low, high = -32768, 32767
        x = v.e if v.kind == "integer" else ("call", "integer", v.e)
        return Value(("neg", x), "integer", low, high)

    def arithmetic(self, op, x, y, sign):
        a = self.value(x, sign)
        b = self.value(y, sign)
        if op in ("/", "mod") and b.constant and not b.low:
            raise ValueError("division by zero")
        logic = a.kind == b.kind == "bool" and op in ("and", "or", "xor")
        if a.constant and b.constant:
            n = calculate(op, a.low, b.low, sign)
            return boolean(n) if logic else number(n)
        if logic:
            return Value((op, a.e, b.e), "bool", 0, 1)
        low, high = bounds(op, a, b)
        if 0 <= low and high <= 255:
            if op in LOW:
                return Value((op, *self.lows(op, x, y, b, sign)), "byte", low, high)
            if a.within(0, 255) and b.within(0, 255):
                return Value((op, cast(a, "byte"), cast(b, "byte")), "byte", low, high)
        if op in ("shl", "shr"):
            return self.shift(op, a, b, low, high, sign)
        kinds = {v.kind for v in (a, b) if not v.constant}
        if kinds == {"sbyte"} and all(
            -128 <= n <= 127 for n in (low, high, a.low, a.high, b.low, b.high)
        ):
            return Value((op, cast(a, "sbyte"), cast(b, "sbyte")), "sbyte", low, high)
        if a.low >= 0 and b.low >= 0 and not kinds & set(SIGNED):
            if low >= 0 and (high <= 32767 or not sign) or not sign:
                if low < 0 or high > 65535:
                    low, high = 0, 65535
                return Value((op, *self.words(a, b, "word")), "word", low, high)
        if low < -32768 or high > 32767:
            low, high = -32768, 32767
        return Value((op, *self.words(a, b, "integer")), "integer", low, high)

    def power(self, x, y, sign):
        a, b = self.value(x, sign), self.value(y, sign)
        if b.constant and not 0 <= b.low < 32768:
            raise ValueError("a power is a whole number from 0 to 32767")
        if a.constant and b.constant:
            n = pow(a.low, b.low, 65536)
            return number(wrapped(n, "integer" if sign else "word"))
        if "_power" not in self.procs:
            raise ValueError("unknown operator ^")
        e = "call", "_power", cast(a, "word"), cast(b, "word")
        return Value(e, "word", 0, 65535)

    @staticmethod
    def words(a, b, kind):
        """Two operands, one of which makes the operation as wide as this type."""
        done = kind in {v.kind for v in (a, b) if not v.constant}
        parts = []
        for v in (a, b):
            if v.kind in SMALL and (kind == "integer" or v.kind == "bool" or not done):
                # A second byte stays one, unless it has to get a sign.
                v = v._replace(
                    e=cast(v, kind if kind == "integer" or not done else "byte")
                )
            elif not done or v.kind == "word":
                v = v._replace(e=cast(v, kind))
            done = done or not v.constant
            parts.append(v.e)
        return tuple(parts)

    def lows(self, op, x, y, b, sign):
        if op != "shl":
            return self.low(x, sign), self.low(y, sign)
        return self.low(x, sign), self.count(b)

    @staticmethod
    def count(b):
        """By how many bits a shift moves. It has no sign."""
        if b.constant:
            return b.low & 65535
        return b.e if b.kind not in SIGNED else ("call", "word", b.e)

    def shift(self, op, a, b, low, high, sign):
        by = self.count(b)
        if op == "shr":
            kind = "byte" if a.kind in SMALL else a.kind
            x = ("call", kind, a.e) if a.constant else a.e
            return Value((op, x, by), kind, low, high)
        kind = "integer" if sign else "word"
        if low < RANGE[kind][0] or high > RANGE[kind][1]:
            low, high = RANGE[kind]
        x = a.e if a.kind == kind and not a.constant else ("call", kind, a.e)
        return Value((op, x, by), kind, low, high)

    def compare(self, op, x, y, sign):
        if self.wide(x) or self.wide(y):
            kind = self.wide(x) or self.wide(y)
            return Value((op, self.kept(x, kind), self.kept(y, kind)), "bool", 0, 1)
        a, b = self.value(x, sign), self.value(y, sign)
        if a.constant and b.constant:
            return boolean(int(ORDER[op](a.low, b.low)))
        if not sign and self.wraps_alike(op, x, b):
            return Value((op, self.low(x, sign), b.e), "bool", 0, 1)
        kinds = {v.kind for v in (a, b) if not v.constant}
        if not kinds & set(SIGNED) and a.low >= 0 and b.low >= 0:
            return Value((op, a.e, b.e), "bool", 0, 1)
        small = kinds == {"sbyte"} and a.within(-128, 127) and b.within(-128, 127)
        kind = "sbyte" if small else "integer"
        return Value((op, cast(a, kind), cast(b, kind)), "bool", 0, 1)

    def wraps_alike(self, op, x, b):
        """Whether X - Y compares with B in a byte as in a word.

        A negative difference is at least 256 less the greatest Y in a byte, and above
        all bytes in a word. Both are above B if that is small enough.
        """
        if not isinstance(x, tuple) or x[0] != "-" or b.low < 0:
            return False
        p, q = (self.value(v) for v in x[1:])
        return (
            p.within(0, 255)
            and q.within(0, 255)
            and q.high + b.high + (op in (">", "<=")) <= 256
            and b.kind in SMALL
        )

    # Uses

    def low(self, e, sign=None):
        """The low byte of an expression, as a byte."""
        sign = self.signed(e) if sign is None else sign
        if isinstance(e, tuple):
            op, *parts = e
            if op == "own":
                return self.low(parts[0])
            if op in LOW:
                a, b = (self.value(v, sign) for v in parts)
                if a.constant and b.constant:
                    return calculate(op, a.low, b.low, False) & 255
                x, y = self.lows(op, *parts, b, sign)
                if op in ("and", "or", "xor") and a.kind == b.kind == "bool":
                    return "call", "byte", (op, a.e, b.e)
                return op, x, y
            if op == "neg":
                v = self.value(e, True)
                return v.low & 255 if v.constant else ("-", 0, self.low(parts[0], True))
        # What a single operand is does not depend on the sign.
        plain = isinstance(e, str) or isinstance(e, tuple) and e[0] == "index"
        v = self.value(e, sign and not plain)
        if v.constant:
            return v.low & 255
        return v.e if v.kind in ("byte", "page") else ("call", "byte", v.e)

    def into(self, e, kind):
        """An expression that goes to a place of this type."""
        if kind == "choice":
            return self.choice(e)
        if kind in WIDE or self.wide(e):
            return self.kept(e, kind if kind in WIDE else None)
        if kind in ("byte", "page"):
            return self.low(e)
        v = self.exact(e, self.signed(e))
        if kind == "bool":
            return v.e
        if v.constant:
            return number(wrapped(v.low, kind)).e
        if kind == "sbyte":
            return v.e if v.kind == kind else ("call", kind, self.low(e))
        if v.kind in SMALL and kind == "word":
            return v.e
        return cast(v, kind)

    def truth(self, e, sign=None):
        """An expression that only has to differ from 0 or not."""
        if self.wide(e):
            return self.kept(e)
        if isinstance(e, tuple) and e[0] == "-":
            a, b = (self.value(v) for v in e[1:])
            if a.within(0, 255) and b.within(0, 255):
                return self.low(e)
        return self.value(e, sign).e

    def kept(self, e, kind=None):
        """Settle the parts of an expression whose steps are LONG, FIXED or DECIMAL."""
        if isinstance(e, int) or isinstance(e, tuple) and e[0] == "fraction":
            return e
        own = self.wide(e)
        if not kind or any(isinstance(x, str) for x in flat(e)):
            # Numbers alone take the type of the place.
            kind = own or kind
        op, *parts = e if isinstance(e, tuple) else (None,)
        if not own and (not kind or op not in STEPS):
            v = self.value(e)
            # Every whole number fits into a LONG.
            return ("call", kind, v.e) if kind == "long" and not v.constant else v.e
        if isinstance(e, str):
            return e
        if op == "own":
            return self.kept(parts[0], kind)
        if op in ("shl", "shr"):
            return op, self.kept(parts[0], kind), self.value(parts[1]).e
        if op == "call":
            return self.call(e).e
        if op == "index":
            return self.index(e)
        if kind == "long" and op == "*":
            factors = [self.factor(x) for x in parts]
            if all(factors):
                return op, *factors
        parts = [self.kept(x, kind) for x in parts]
        if kind in SCALES and op in ("+", "-", "*", "/", "mod"):
            numbers = [self.amount(x, kind) for x in parts]
            if None not in numbers:
                return step(op, kind, *numbers)
        if kind in ("long", "fixed") and op in kernels.STEPS:
            if not self.shorter(op, kind, *parts):
                return "call", kernels.routine(kind, op), *parts
        return op, *parts

    def factor(self, e):
        """A part of a LONG product if 16 bits hold it with its sign."""
        while isinstance(e, tuple) and e[:2] == ("call", "long") and len(e) == 3:
            e = e[2]
        if self.wide(e):
            return None
        v = self.value(e)
        if v.constant or not v.within(-32768, 32767):
            return None
        return "call", "long", cast(v, "integer")

    def shorter(self, op, kind, a, b):
        """Whether there is a shorter way than the one for all numbers."""
        numbers = [n and abs(n) for n in (self.amount(x, kind) for x in (a, b))]
        if op == "mod":
            return numbers[1] == 0
        if op == "/":
            return numbers[1] is not None and numbers[1].bit_count() < 2
        few = [n for n in numbers if n is not None]
        return any(n.bit_count() < 2 or kind == "long" and n < 16 for n in few)

    def amount(self, e, kind):
        """A number in the units of this kind, or None for anything else."""
        sign = 1
        while isinstance(e, tuple) and e[0] == "neg":
            e, sign = e[1], -sign
        if isinstance(e, str):
            e = self.look(e).number
        elif isinstance(e, tuple):
            e = e[1] if e[0] == "fraction" else None
        if e is None:
            return None
        if sign < 0:
            e = -e if isinstance(e, int) else e[1:] if e[0] == "-" else "-" + e
        size = 256 ** width(kind)
        n = encode(kind, e)
        return n - size if n >= size // 2 else n

    def choice(self, e):
        """The table that a procedure gets, or the one that the caller got itself."""
        kind, size, _ = self.look(e) if isinstance(e, str) else Name(None)
        if kind == "choice":
            return e
        if kind != "table":
            raise ValueError("expected a table of bytes")
        if size > SHORT:
            raise ValueError(f"a parameter takes a table of up to {SHORT} bytes")
        return "choice", e

    def call(self, e):
        _, name, *args = e
        if name not in self.procs:
            name = {"random": "_pick", "device": "_device"}.get(name, name)
        if name == "_show" and self.signed(args[0]):
            name = "_show_signed"
        if name in self.procs:
            p = self.procs[name]
            if len(args) != len(p.args):
                raise ValueError("argument count for " + name)
            args = [self.into(a, kind) for a, (_, kind) in zip(args, p.args)]
        elif name in CASTS and len(args) == 1:
            return self.converted(name, args[0])
        elif name in ("min", "max") and len(args) == 2 and not self.wide(e):
            return self.extreme(name, *args)
        elif name in ("abs", "isqrt") and len(args) == 1 and not self.wide(e):
            return self.single(name, args[0])
        elif name == "decimal" and len(args) == 1 and not self.wide(args[0]):
            if not isinstance(args[0], int):
                args = [self.value(args[0]).e]
        elif name in ("io", "xchg"):
            args = [self.low(a) for a in args]
        elif name == "poke" and len(args) == 2:
            args = [self.into(args[0], "word"), self.low(args[1])]
        elif name == "peek" and len(args) == 1:
            args = [self.into(args[0], "word")]
        elif name == "append" and len(args) == 2:
            args = [args[0], self.low(args[1])]
        elif name not in ("length", "clear_string"):
            args = [self.kept(a, self.wide(e)) for a in args]
        kind = self.result(e)
        return Value(("call", name, *args), kind, *RANGE.get(kind, (0, 0)))

    def converted(self, kind, x):
        if kind in WIDE or self.wide(x):
            return Value(("call", kind, self.kept(x)), kind, *RANGE.get(kind, (0, 0)))
        v = self.value(x)
        least, most = RANGE[kind]
        if v.constant:
            return number(wrapped(v.low, kind))
        low, high = (v.low, v.high) if v.within(least, most) else (least, most)
        if kind == "byte":
            e = self.low(x)
            if not v.within(0, 255) and isinstance(e, tuple) and e[0] != "call":
                # A wider place would take the carry too.
                e = "call", kind, e
            return Value(e, kind, low, high)
        if kind == "sbyte" and v.kind != kind:
            return Value(("call", kind, self.low(x)), kind, low, high)
        if v.kind in SMALL:
            # A byte widens where the operation needs it.
            return v._replace(e=cast(v, "byte"), kind="byte")
        return Value(cast(v, kind), kind, low, high)

    def extreme(self, name, x, y):
        sign = self.signed(x) or self.signed(y)
        # Like any argument, each settles its own sign first.
        a, b = (self.exact(("own", v), sign) for v in (x, y))
        pick = min if name == "min" else max
        low, high = pick(a.low, b.low), pick(a.high, b.high)
        if a.constant and b.constant:
            return boolean(low) if a.kind == b.kind == "bool" else number(low)
        kinds = {v.kind for v in (a, b) if not v.constant}
        if kinds & set(SIGNED) or a.low < 0 or b.low < 0:
            small = a.within(-128, 127) and b.within(-128, 127)
            kind = "sbyte" if kinds == {"sbyte"} and small else "integer"
        else:
            kind = "word" if "word" in (a.kind, b.kind) else "byte"
            if a.kind == b.kind == "bool":
                kind = "bool"
        if kind in SIGNED:
            a, b = (v._replace(e=cast(v, kind)) for v in (a, b))
        return Value(("call", name, a.e, b.e), kind, low, high)

    def single(self, name, x):
        # What stands in the brackets settles its own sign first.
        v = self.value(("own", x), name == "abs")
        if name == "isqrt":
            kind = "byte" if v.kind in SMALL else v.kind
            return Value(("call", name, v.e), kind, 0, 255)
        if v.constant:
            return number(abs(v.low))
        if v.low >= 0:
            return v
        most = max(-v.low, v.high)
        low, high = (0, most) if most <= 32767 else (-32768, 32767)
        return Value(("call", name, cast(v, "integer")), "integer", low, high)

    # Places

    def index(self, e):
        """Leave a byte that is inside, or mark what has to be compared first."""
        _, name, *at = e
        kind, size, _ = self.look(name)
        if any(map(self.wide, at)):
            raise ValueError("explicit conversion required for index")
        sizes = size if kind == "matrix" else (size or 256,)
        if len(at) != len(sizes):
            raise ValueError("incorrect number of indices")
        if kind == "string" or sizes[0] > (SHORT if kind in TABLES else 256):
            # The reading of these compares the index in any case.
            v = self.value(at[0])
            if v.constant and not 0 <= v.low < (256 if kind == "string" else size):
                raise ValueError("array index out of range")
            return "index", name, v.e if v.kind not in SIGNED else cast(v, "word")
        test = self.checked or kind in ("matrix", *TABLES)
        return "index", name, *(self.place(x, n, test) for x, n in zip(at, sizes))

    def place(self, x, size, test):
        v = self.value(x)
        if v.constant:
            if not 0 <= v.low < size:
                raise ValueError("array index out of range")
            return v.low
        if not test or v.within(0, size - 1):
            return self.low(x)
        return "checked", v.e if v.kind not in SIGNED else cast(v, "word")

    # Statements

    def block(self, body):
        rows = []
        for line, s in body:
            self.line = line
            if s[0] == "set" and isinstance(s[1], tuple):
                before, s = self.in_order(*s[1:])
                rows += [(line, x) for x in before]
            rows.append((line, self.statement(line, s)))
        return rows

    def facts(self, e):
        """What matters about the order of an expression and its neighbours."""
        if isinstance(e, str):
            name = self.look(e)
            fixed = name.kind in (*TABLES, "array", "records", "choice")
            fixed = fixed or name.number is not None
            return 0 if fixed or e in self.own and name.kind != "string" else READS
        if not isinstance(e, tuple) or e[0] == "fraction":
            return 0
        op, *parts = e
        found = 0
        if op == "index":
            found = READS
            if self.look(parts.pop(0)).kind in (*TABLES, "choice"):
                found = 0
        elif op == "call":
            name = parts.pop(0)
            if name in self.procs and name[0] != "_":
                found = CALLS
            elif name in self.procs or name in DRAWING:
                found = READS | DRAWS
            elif name == "peek":
                found = READS
        for x in parts:
            found |= self.facts(x)
        return found

    def in_order(self, target, x):
        """Let the index of an element wait in a variable if the value could change it.

        The page of a PAGE variable is read behind the index.
        """
        _, name, *at = target
        update = isinstance(x, tuple) and len(x) == 3 and x[1] == target
        update = update and isinstance(x[2], tuple) and x[2][0] == "own"
        value = self.facts(x[2] if update else x)
        moves = self.look(name).kind == "page" and name not in self.own
        facts = [self.facts(i) for i in at]
        index = 0
        for fact in facts:
            index |= fact
        if not (
            disturbed(index | (READS if moves else 0), value)
            or update
            and index & (DRAWS | CALLS)
        ):
            return [], ("set", target, x)
        rows = []

        def keep(kind, e):
            hidden = f"_at{len(self.hidden)}"
            self.hidden.append(hidden)
            self.own.add(hidden)
            self.names[hidden] = Name(kind)
            rows.append(("decl", hidden, kind, None, self.into(e, kind)))
            return hidden

        size = self.look(name).size
        for n, fact in enumerate(facts):
            if fact:
                v = self.value(at[n])
                small = v.within(0, 255) or size and not isinstance(size, tuple)
                small = small and not self.checked and size <= 256 or v.within(0, 255)
                kind = "byte" if small else "integer" if v.kind in SIGNED else "word"
                e = ("call", "byte", at[n]) if kind == "byte" else at[n]
                at[n] = keep(kind, e)
        if moves and value & CALLS:
            name = keep("page", name)
        place = "index", name, *at
        if update:
            x = x[0], place, x[2]
        return rows, ("set", place, x)

    def statement(self, line, s):
        self.line = line
        op = s[0]
        if op == "decl":
            _, name, kind, size, x = s
            if x is not None:
                x = self.kept(x) if kind == "const" else self.into(x, kind)
            self.later.discard(name)
            return op, name, kind, size, x
        if op == "set":
            return self.assignment(*s[1:])
        if op == "do":
            v = self.call(s[1])
            return op, v.e if isinstance(v.e, tuple) and v.e[0] == "call" else s[1]
        if op == "return":
            if s[1] is None or not self.kind:
                return s
            return op, self.into(s[1], self.kind)
        if op == "repeat":
            body = self.block(s[2])
            self.line = line
            return op, self.truth(s[1]), body, []
        if op in ("if", "while"):
            test = self.truth(s[1])
            return op, test, self.block(s[2]), self.block(s[3])
        if op == "for":
            return self.loop(*s[1:])
        return s

    def assignment(self, target, x):
        if isinstance(target, str):
            kind = self.look(target).kind
            if kind not in (*RANGE, *WIDE, "choice"):
                raise ValueError("read-only " + target)
            if x == ("call", "_input_number") and kind in SIGNED:
                x = "call", "_input_integer"
            return "set", target, self.into(x, kind)
        kind = self.element(self.look(target[1]).kind)
        return "set", self.index(target), self.into(x, kind)

    def loop(self, name, first, way, last, body):
        kind = self.look(name).kind
        if kind == "choice":
            raise ValueError(f"{name} is a table and cannot count")
        a, b = self.value(first), self.value(last)
        changed = any(
            x and x[0] in ("set", "for", "decl") and x[1] == name for x in walk(body)
        )
        outer = self.counters
        if not changed and name in self.own and not self.raw:
            low, high = (a.low, b.high) if way == "to" else (b.low, a.high)
            least, most = RANGE.get(kind, (0, 0))
            low, high = max(low, least), min(high, most)
            if low <= high:
                self.counters = {**outer, name: (low, high)}
        line = self.line
        body = self.block(body)
        self.counters, self.line = outer, line
        end = self.into(last, "integer" if kind in SIGNED else "word")
        if kind in SIGNED and b.constant:
            small = kind == "sbyte" and b.within(-128, 127)
            end = "call", "sbyte" if small else "integer", end
        return "for", name, self.into(first, kind), way, end, body

    def counter(self, first, last):
        """The least type for a counter without a declaration."""
        limits = self.value(first), self.value(last)
        if any(v.low < 0 for v in limits):
            raise ValueError("a loop below 0 needs a declared counter")
        return "byte" if all(v.high < 256 for v in limits) else "word"

    def procedure(self, p, names, near):
        """Settle the body of a procedure. NAMES are those outside it.

        NEAR has the ones of the same file, in which a loop can count.
        The result is that body and the declarations of its counters.
        """
        self.names, self.counters, self.kind = dict(names), {}, p.result
        nodes = list(walk(p.body))
        declared = [x for x in nodes if len(x) == 5 and x[0] == "decl"]
        self.own = {s[1] for s in declared} | {a for a, _ in p.args}
        near = {n for n in near if names[n].kind in RANGE and names[n].number is None}
        for name, kind in p.args:
            self.names[name] = Name(kind)
        for s in declared:
            self.local(s)
        # A loop without a variable gets one. That of another file does not count, so
        # an importing file cannot disturb a library.
        counters = {}
        for x in nodes:
            if len(x) != 6 or x[0] != "for" or "." in x[1]:
                continue
            if x[1] not in self.own | near:
                kind = self.counter(x[2], x[4])
                if counters.get(x[1]) != "word":
                    counters[x[1]] = kind
                    self.names[x[1]] = Name(kind)
        self.own |= set(counters)
        self.hidden = []
        self.later = {s[1] for s in declared if s[1] in names}
        return self.block(p.body), [
            ("decl", name, kind, None, None) for name, kind in counters.items()
        ]
