"""Instruction selection. Each public operation starts and ends with ACC clear."""

from .layout import Group
from .arithmetic import Arithmetic
from .rules import PRODUCTS, IMMEDIATES
from .syntax import TYPES

# A byte indexes a table of up to SHORT values. A longer one takes a word.
SHORT = 224
# The types of more than 16 bits
WIDE = ("long", "fixed", "decimal")
# Table kinds and the type that a read returns.
TABLES = {"table": "byte", "signed_table": "sbyte"}
# A parameter of the type TABLE is a CHOICE, the number of the table that the call names.
# Arrays of two-byte elements, low byte first.
PAIRS = {"word_array": "word", "integer_array": "integer"}
# Fields of an array of records, and arrays of longer elements. All bytes of a place K stand
# next to each other: element I has them at FIRST + K * N + I.
PLANES = {kind + "_plane": kind for kind in TYPES}
# The type of an element. That of other arrays is a byte.
ELEMENTS = {**TABLES, **PAIRS, **PLANES}


def cell(n):
    if 24 <= n < 32:
        return f"A{n - 24}"
    if 32 <= n < 48:
        return f"B{n - 32:X}"
    return f"[${n:02X}]"


def width(t):
    return {"decimal": 8, "integer": 2, "long": 4, "word": 2, "fixed": 4}.get(t, 1)


def literal(n, w=1):
    return tuple(n >> 8 * i & 255 for i in range(w))


def extend(v, w):
    return v + (0,) * (w - len(v))


class Backend(Arithmetic):
    def __init__(self, opt):
        self.opt = opt
        self.groups = []
        self.line = 0
        self.serial = 0
        self.page = None
        self.high = 0
        self.temp = 0
        self.free = []

    def label(self):
        self.serial += 1
        return f"L{self.serial}"

    def emit(self, *ops):
        self.groups.append(Group(self.line, list(ops)))

    def mark(self, label):
        self.emit(label + ":")
        self.page = None

    def select(self, p):
        if self.opt == 2 and isinstance(p, int) and self.page == p:
            return
        self.emit(*self.load(p), "PAGE")
        self.page = p

    def scratch(self, w=1):
        a = self.temp
        self.temp += w
        if self.temp > len(self.free):
            raise ValueError("page zero exhausted")
        self.high = max(self.high, self.temp)
        return tuple(self.free[a : self.temp])

    def load(self, x):
        if not isinstance(x, int):
            return ["ADD " + x]
        if x == 0:
            return []
        if self.opt == 2 and x in IMMEDIATES:
            return [IMMEDIATES[x]]
        return [f"ADDK {x}" if self.opt == 2 and x <= 4 else f"ADDI {x}"]

    def move(self, d, s):
        pairs = list(zip(d, extend(s, len(d)), strict=True))
        if len(d) == 2 and pairs[1][1] == d[0]:
            # A byte that goes up leaves its place first.
            pairs.reverse()
        for a, b in pairs:
            if a != b:
                self.emit(*self.load(b), "ST " + a)

    def difference(self, x, y):
        # Direct page-zero SUB has no encoding. Stage a spill before loading ACC.
        if isinstance(y, str) and y.startswith("[$"):
            return ["ADD " + y, "ST A7", *self.load(x), "SUB A7"]
        return self.load(x) + self.sub(y)

    def sub(self, x):
        if not isinstance(x, int):
            return ["SUB " + x]
        if x == 0:
            return ["ADDI 0"]
        return [f"SUBK {x}"] if x <= 4 else [f"ADDI {256 - x}"]

    def addsub(self, d, a, b, minus=False):
        w = len(d)
        a = extend(a, w)
        b = extend(b, w)
        if w > 2:
            return self.wide_add(d, a, b, minus)
        if (
            self.opt == 2
            and w == 1
            and d == a
            and isinstance(b[0], int)
            and 1 <= b[0] <= 4
            and not d[0].startswith("[A")
        ):
            self.emit(*self.load(a[0]), ("SUB" if minus else "ADD") + f"K.ST {b[0]}")
            return

        def part(i):
            return (
                self.difference(a[i], b[i])
                if minus
                else self.load(a[i]) + self.load(b[i])
            )

        if self.opt == 2 and w == 2 and (b[0] == 0 or a[0] == 0 and not minus):
            # Nothing comes from the low bytes. Take care that no part overwrites another one.
            low = a[0] if b[0] == 0 else b[0]
            high = self.scratch() if d[0] in (a[1], b[1]) else d[1:]
            if high != d[1:]:
                self.emit(*part(1), "ST " + high[0])
                self.move(d, (low, *high))
                return
            self.move(d[:1], (low,))
            self.emit(*part(1), "ST " + d[1])
            return
        if w == 1 or isinstance(b[0], int) and not b[0]:
            if self.opt == 2 and b[0] == 0:
                self.move(d[:1], a[:1])
            else:
                self.emit(*part(0), "ST " + d[0])
            if w == 2:
                self.emit(*part(1), "ST " + d[1])
            return
        carry, end = self.label(), self.label()
        self.emit(
            *part(0),
            "ST " + d[0],
            "BW2 " + carry,
            *part(1),
            *(["SUBK 1"] if minus else []),
            "ST " + d[1],
            "JMP " + end,
            carry + ":",
            *part(1),
            *([] if minus else ["ADDK 1"]),
            "ST " + d[1],
            end + ":",
        )

    def compare(self, op, a, b, target):
        """Branch on true. High bytes decide first. Arithmetic W2 means >=."""
        w = max(len(a), len(b))
        a, b = extend(a, w), extend(b, w)
        if op in (">", "<="):
            a, b = b, a
            op = ">=" if op == "<=" else "<"
        if self.opt == 2 and op in ("<", ">=") and self.order(op, a, b, target):
            return
        end = self.label()
        for i in reversed(range(w)):
            x, y = a[i], b[i]
            if op in ("=", "<>") or i:
                equal = self.label()
                code = (
                    self.load(x) + [f"XORI {y}"]
                    if isinstance(y, int)
                    else self.difference(x, y) + ["XORI 0"]
                )
                if op in ("=", "<>"):
                    self.emit(
                        *code,
                        (
                            "BW1 " + target
                            if op == "=" and not i
                            else "BNW1 " + (target if op == "<>" else end)
                        ),
                    )
                    continue
                self.emit(*code, "BW1 " + equal)
            if y == 0:
                self.emit("JMP " + (target if op == ">=" else end))
            else:
                self.emit(
                    *self.difference(x, y),
                    "BW2 " + (target if op == ">=" else end),
                    "JMP " + (end if op == ">=" else target),
                )
            if i:
                self.mark(equal)
        self.mark(end)

    def order(self, op, a, b, target):
        """Compare the order of short numbers. Return False for a long one."""
        if all(isinstance(x, int) for x in a):
            # N < b means b >= N + 1, and N >= b means b < N + 1.
            n = int.from_bytes(bytes(a), "little") + 1
            if n >> 8 * len(a):
                if op == ">=":
                    self.emit("JMP " + target)
                return True
            a, b = b, literal(n, len(a))
            op = "<" if op == ">=" else ">="
        # Equal bytes at either end decide nothing.
        while len(a) > 1 and a[-1] == b[-1]:
            a, b = a[:-1], b[:-1]
        while len(a) > 1 and b[0] == 0:
            a, b = a[1:], b[1:]
        if len(a) > 2:
            return False
        end = self.label()
        less, other = (target, end) if op == "<" else (end, target)
        if len(a) == 2:
            # The low bytes tell whether equal high ones mean less.
            above = self.label()
            self.at_least(a[0], b[0], above, None)
            self.at_least(b[1], a[1], less, other)
            self.mark(above)
            a, b = a[1:], b[1:]
        self.at_least(a[0], b[0], other, less, end)
        self.mark(end)
        return True

    def at_least(self, x, y, yes, no, following=None):
        """Go to YES if x >= y and else to NO, where None is the next group."""
        if y == 0:
            self.emit("JMP " + yes)
            return
        if isinstance(y, int) and not y & (y - 1) and yes == following:
            # Only bits above it make a number as large as a power of two.
            self.emit(*self.load(x), f"ANDI {256 - y}", "BW1 " + no)
            return
        spilled = isinstance(y, str) and y.startswith("[$")
        if spilled and yes == following:
            # The complement of x and y have a carry if y is larger.
            self.emit(*self.load(x), "XORI 255", "ADD " + y, "BW2 " + no)
            return
        self.emit(*self.difference(x, y), "BW2 " + yes)
        if no not in (None, following):
            self.emit("JMP " + no)

    def boolean(self, d, condition):
        yes, end = self.label(), self.label()
        condition(yes)
        self.move(d, (0,))
        self.emit("JMP " + end)
        self.mark(yes)
        self.move(d, (1,))
        self.mark(end)

    def bitwise(self, op, d, a, b, bits=8):
        """Combine two values, of which only so many bits of each byte can be 1."""
        for dest, x, y in zip(d, extend(a, len(d)), extend(b, len(d)), strict=True):
            if isinstance(x, int):
                x, y = y, x
            if isinstance(y, int):
                self.emit(*self.load(x), f"{op.upper()}I {y}", "ST " + dest)
                continue
            t = self.scratch()[0]
            self.emit("ST " + t)
            for i in range(bits):
                skip, put = self.label(), self.label()
                mask = 1 << i
                if op == "xor":
                    # Isolate both bits before summing to prevent lower carries.
                    u = self.scratch()[0]
                    self.emit(
                        "ADD " + x,
                        f"ANDI {mask}",
                        "ST " + u,
                        "ADD " + y,
                        f"ANDI {mask}",
                        "ADD " + u,
                        f"ANDI {mask}",
                        "BW1 " + skip,
                    )
                    self.temp -= 1
                else:
                    self.emit(
                        "ADD " + x,
                        f"ANDI {mask}",
                        ("BW1 " + skip if op == "and" else "BNW1 " + put),
                        "ADD " + y,
                        f"ANDI {mask}",
                        "BW1 " + skip,
                        put + ":",
                    )
                self.emit("ADD " + t, f"ORI {mask}", "ST " + t, skip + ":")
            self.move((dest,), (t,))
            self.temp -= 1

    def nibble_product(self, d, v, k):
        # Tenths of a microsecond. Both paths load and mask the argument.
        # An inline table costs offset, TABLE and a jump past the data.
        # For a constant multiplier the alternative doubles and accumulates.
        lookup = 26 + 34 + 28
        arithmetic = 60 * (k.bit_length() - 1) + 60 * (bin(k).count("1") - 1) + 40
        if lookup < arithmetic:
            table, end = self.label(), self.label()
            self.emit(
                *self.load(v[0]),
                "ANDI 15",
                f"ADDI lo({table})",
                "TABLE",
                "ST " + d[0],
                "JMP " + end,
                table + ":",
                *(f".byte {i * k & 255}" for i in range(16)),
                end + ":",
            )
        else:
            a = self.scratch()
            self.bitwise("and", a, v, (15,))
            self.product(d, a, (k,))

    def product(self, d, a, b):
        w = len(d)
        if all(isinstance(x, int) for x in a):
            a, b = b, a
        a, b = extend(a, w), extend(b, w)
        if (
            self.opt == 2
            and w == 1
            and b[0] in PRODUCTS
            and isinstance(a[0], str)
            and len(a[0]) == 2
        ):
            self.emit(*(op.replace("X", a[0]) for op in PRODUCTS[b[0]]), "ST " + d[0])
            self.decisions.append("short constant product")
            return
        t = d if self.opt == 2 and not set(d).intersection(a + b) else self.scratch(w)
        self.move(t, (0,))
        bits = range(8 * w)
        if self.opt and all(isinstance(x, int) for x in b):
            n = sum(x << (8 * i) for i, x in enumerate(b))
            bits = range(n.bit_length())
        for i in reversed(bits):
            if i != len(bits) - 1:
                self.addsub(t, t, t)
            x = b[i // 8]
            mask = 1 << (i % 8)
            if isinstance(x, int):
                if x & mask:
                    self.addsub(t, t, a)
            else:
                skip = self.label()
                self.emit("ADD " + x, f"ANDI {mask}", "BW1 " + skip)
                self.addsub(t, t, a)
                self.mark(skip)
        self.move(d, t)

    def divide(self, d, a, b, remainder):
        w = len(d)
        if w > 1:
            return self.binary_div(d, a, b, remainder)
        r = self.scratch(w)
        q = self.scratch(w)
        self.move(r, a)
        self.move(q, (0,))
        if all(isinstance(x, int) for x in b):
            if not any(b):
                raise ValueError("division by zero")
        else:
            self.compare("=", b, (0,), "trap")
        if self.opt == 2 and isinstance(b[0], int):
            self.decisions.append("unrolled constant division")
            for bit in reversed(range((255 // b[0]).bit_length())):
                skip = self.label()
                divisor = (b[0] << bit,)
                self.compare("<", r, divisor, skip)
                self.addsub(r, r, divisor, True)
                if not remainder:
                    self.addsub(q, q, (1 << bit,))
                self.mark(skip)
            self.move(d, r if remainder else q)
            return
        loop, end = self.label(), self.label()
        self.mark(loop)
        self.compare("<", r, b, end)
        self.addsub(r, r, b, True)
        self.addsub(q, q, (1,))
        self.emit("JMP " + loop)
        self.mark(end)
        self.move(d, r if remainder else q)

    def shift(self, d, a, b, right):
        w = len(d)
        if self.opt == 2 and all(isinstance(x, int) for x in b):
            n = min(b[0] + 256 * sum(b[1:]), 8 * w)
            a = extend(a, w)
            # Copy bits, nibbles or bytes to where they belong. A short way
            # to the left takes doubling instead.
            double = 0 if right or n % 4 == 0 else n % 8
            t = self.scratch(w) if set(d) & set(a) else d
            self.resize_bits(t, a, -n if right else n - double)
            for _ in range(double):
                self.addsub(t, t, t)
            self.move(d, t)
            return
        t = self.scratch(w)
        self.move(t, a)
        count = self.scratch()
        self.move(count, b[:1])
        loop, end = self.label(), self.label()
        if len(b) == 2:
            zero = self.label()
            self.compare("=", b[1:], (0,), zero)
            self.move(t, (0,))
            self.emit("JMP " + end)
            self.mark(zero)
        self.mark(loop)
        self.compare("=", count, (0,), end)
        if right:
            tmp = self.scratch(w)
            self.move(tmp, (0,))
            for i in range(1, 8 * w):
                skip = self.label()
                x = tmp[(i - 1) // 8]
                self.emit(
                    "ADD " + t[i // 8],
                    f"ANDI {1 << (i % 8)}",
                    "BW1 " + skip,
                    "ADD " + x,
                    f"ORI {1 << ((i - 1) % 8)}",
                    "ST " + x,
                    skip + ":",
                )
            self.move(t, tmp)
        else:
            self.addsub(t, t, t)
        self.addsub(count, count, (1,), True)
        self.emit("JMP " + loop)
        self.mark(end)
        self.move(d, t)
