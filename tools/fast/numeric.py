"""Signed scalars, exact Q4.12 literals and conversions for native FAST."""

import re
from .backend import PAIRS, TABLES, width, literal, extend

SIGNED = ("sbyte", "integer", "long", "fixed")
CASTS = SIGNED + ("byte", "word")
BUILTINS = ("abs", "min", "max", "isqrt", "mulwide")
SCALE = 4096
STEPS = ("+", "-", "*", "/", "mod", "and", "or", "xor", "shl", "shr", "neg")


def encode(t, n):
    if t == "decimal":
        if type(n) not in (int, str) or not re.fullmatch("[0-9]{1,16}", str(n)):
            raise ValueError("decimal argument out of range")
        return int(str(n), 16)
    if (
        t == "fixed"
        and type(n) in (str, int)
        and re.fullmatch(r"[+-]?\d+(?:\.\d+)?", str(n))
    ):
        whole, _, fraction = str(n).lstrip("+-").partition(".")
        denom = 10 ** len(fraction)
        numerator = int(whole + fraction) * SCALE
        if numerator > (32768 if str(n).startswith("-") else 32767) * denom:
            raise ValueError("fixed argument out of range")
        n = (numerator // denom) * (-1 if str(n).startswith("-") else 1)
    if type(n) != int:
        raise ValueError("expected numeric argument")
    modulus = 256 ** width(t)
    low = -modulus // 2 if t in SIGNED else 0
    if not low <= n < low + modulus or t == "bool" and n > 1:
        raise ValueError("argument out of range for " + t)
    return n % modulus


def decode(t, n):
    if t == "decimal":
        digits = f"{n:x}"
        if not digits.isdigit() or len(digits) > 16:
            raise ValueError("invalid packed decimal")
        return digits
    modulus = 256 ** width(t)
    if t in SIGNED and n >= modulus // 2:
        n -= modulus
    if t != "fixed":
        return n
    whole, frac = divmod(abs(n), SCALE)
    return (
        ("-" if n < 0 else "")
        + str(whole)
        + (f".{frac * 5**12:012d}".rstrip("0") if frac else "")
    )


class Constant(tuple):
    """The bytes of a named constant, which still knows its number."""

    def __new__(cls, cells, number):
        self = super().__new__(cls, cells)
        self.number = number
        return self


class Numeric:
    def constant(self, e):
        """The number that e is, if it is one. A name may stand for it."""
        if isinstance(e, int):
            return e
        if isinstance(e, str):
            _, cells = self.env.get(e, (None, None))
            return cells.number if isinstance(cells, Constant) else None
        if e[0] == "fraction":
            return e[1]
        if e[0] == "neg":
            n = self.constant(e[1])
            if isinstance(n, int):
                return -n
            if n is not None:
                return n[1:] if n.startswith("-") else "-" + n
        return None

    def hint(self, e):
        if isinstance(e, int):
            return "long" if e > 65535 else None
        if isinstance(e, str):
            return self.lookup(e)[0]
        op = e[0]
        if op == "fraction":
            return "fixed"
        if op == "call":
            name = e[1]
            if name in self.procs:
                return self.procs[name].result
            if name in ("add_carry", "sub_borrow"):
                return "bool"
            if name == "decimal":
                return name
            if name in CASTS:
                return name
            if name == "q12":
                return "fixed"
            if name == "mulwide":
                return "long"
            if name in ("min", "max") and len(e) == 4:
                if "decimal" in map(self.hint, e[2:]):
                    return "decimal"
                return self.numeric_type(e[2:]) or self.hint(e[2])
            if name in BUILTINS and len(e) > 2:
                return self.hint(e[2])
            return "byte"
        if op == "index":
            t = self.lookup(e[1])[0]
            return {"decimal_array": "decimal", **PAIRS, **TABLES}.get(t, "byte")
        if op in ("=", "<>", "<", ">", "<=", ">=", "not"):
            return "bool"
        # Comparisons are numbers for everything but AND, OR and XOR.
        logic = op in ("and", "or", "xor")
        hints = [self.hint(x) for x in (e[1:2] if op in ("neg", "shl", "shr") else e[1:])]
        hints = ["byte" if t == "bool" and not logic else t for t in hints]
        if "decimal" in hints:
            return "decimal"
        return max(hints, key=lambda t: (t in SIGNED, width(t)))

    def numeric_type(self, e, context=None):
        hints = [self.hint(x) for x in e]
        if "decimal" in hints:
            return None
        signed = [t for t in hints if t in SIGNED]
        if context in SIGNED:
            signed.append(context)
        if not signed:
            return None
        return "fixed" if "fixed" in signed else max(signed, key=width)

    def negate_if(self, v, flag):
        skip = self.label()
        self.test_bit(flag, 7, skip, False)
        self.addsub(v, (0,), v, True)
        self.mark(skip)

    def magnitude(self, v):
        a = self.scratch(len(v))
        self.move(a, v)
        self.negate_if(a, v[-1])
        return a

    def convert(self, t, v, target, explicit=False):
        if t == target:
            return v
        if not explicit and (
            t not in SIGNED
            or target not in SIGNED
            or "fixed" in (t, target)
            or width(t) > width(target)
        ):
            raise ValueError(f"explicit conversion required from {t} to {target}")
        w = width(target)
        if all(isinstance(x, int) for x in v):
            n = int.from_bytes(bytes(v), "little", signed=t in SIGNED)
            if t == "fixed":
                n = abs(n) // SCALE * (-1 if n < 0 else 1)
            if target == "fixed":
                n *= SCALE
            return literal(n, w)
        if t == "fixed":
            d = self.scratch(w)
            self.resize_bits(d, self.magnitude(v), -12)
            self.negate_if(d, v[-1])
            return d
        if target == "fixed":
            if len(v) == 1:
                v = self.convert(t, v, "integer", True)
            d = self.scratch(w)
            self.resize_bits(d, v, 12)
            return d
        if len(v) >= w:
            return v[:w]
        if t not in SIGNED:
            return extend(v, w)
        sign = self.scratch()
        skip = self.label()
        self.move(sign, (0,))
        self.test_bit(v[-1], 7, skip, False)
        self.move(sign, (255,))
        self.mark(skip)
        return v + sign * (w - len(v))

    def operand(self, e, t):
        n = self.constant(e)
        if n is not None:
            return literal(encode(t, n), width(t))
        if t in ("long", "fixed") and e[0] in STEPS and self.hint(e) != t:
            # Numbers alone take the type of what they belong to.
            d = self.scratch(width(t))
            return self.value(e, (t, d))[1]
        src, v = self.value(e)
        return self.convert(src, v, t)

    def pair(self, left, right, t):
        a = self.preserve(self.operand(left, t), right)
        return a, self.operand(right, t)

    def signed_compare(self, op, a, b, target):
        def biased(v):
            if isinstance(v[-1], int):
                return v[:-1] + (v[-1] ^ 128,)
            high = self.scratch()
            self.emit("ADD " + v[-1], "XORI 128", "ST " + high[0])
            return v[:-1] + high

        if op not in ("=", "<>"):
            a, b = biased(a), biased(b)
        self.compare(op, a, b, target)

    def signed_math(self, d, a, b, op, t):
        if op in ("/", "mod") and not any(b):
            raise ValueError("division by zero")
        if self.opt == 2 and op in ("*", "/"):
            if op == "*" and all(isinstance(n, int) for n in a):
                a, b = b, a
            if all(isinstance(n, int) for n in b):
                k = int.from_bytes(bytes(b), "little", signed=True)
                if not k:
                    self.move(d, (0,))
                    return
                if abs(k).bit_count() == 1:
                    bits = abs(k).bit_length() - 1 - (12 if t == "fixed" else 0)
                    if op == "/":
                        bits = -bits
                    if bits < 0:
                        self.resize_bits(d, self.magnitude(a), bits)
                        self.negate_if(d, a[-1])
                    elif bits <= 3:
                        self.move(d, a)
                        for _ in range(bits):
                            self.addsub(d, d, d)
                    else:
                        self.resize_bits(d, a, bits)
                    if k < 0:
                        self.addsub(d, (0,), d, True)
                    self.decisions.append("power-of-two scaling")
                    return
                if op == "*" and t != "fixed" and abs(k) <= 15:
                    self.move(d, a)
                    for bit in bin(abs(k))[3:]:
                        self.addsub(d, d, d)
                        if bit == "1":
                            self.addsub(d, d, a)
                    if k < 0:
                        self.addsub(d, (0,), d, True)
                    self.decisions.append("constant product")
                    return
        if op not in self.shared_ops or len(d) == 1:
            self.emit_math(d, a, b, op, t)
            return
        key = op, t
        if key not in self.kernels:
            outer, self.groups = self.groups, []
            base, self.temp = self.temp, 0
            pool, self.free = self.free, self.free[: self.kernel_base]
            name = self.label()
            self.mark(name)
            x, y, z = (self.scratch(len(d)) for _ in range(3))
            self.emit_math(z, x, y, op, t)
            self.emit("RET")
            self.free = pool
            self.kernels[key] = name, x, y, z, self.groups
            self.groups, self.temp = outer, base
            self.decisions.append("shared " + t + " " + op)
        name, x, y, z, _ = self.kernels[key]
        self.move(x, a)
        self.move(y, b)
        self.emit("CALL " + name)
        self.move(d, z)

    def emit_math(self, d, a, b, op, t):
        fixed = t == "fixed"
        if op in ("+", "-"):
            self.addsub(d, a, b, op == "-")
            return
        if op in ("or", "and", "xor"):
            if fixed:
                raise ValueError("fixed bitwise operation")
            self.bitwise(op, d, a, b)
            return
        if op in ("/", "mod") and not any(b):
            raise ValueError("division by zero")
        if op == "*" and not fixed:
            if len(d) == 1:
                self.product(d, a, b)
            else:
                self.binary_product(d, a, b)
            return
        if fixed and self.product_regs and op in ("*", "mulwide"):
            self.decisions.append("two-pass register product")
            self.word_product(d, a, b, op == "mulwide", self.product_regs)
            return
        x, y = self.magnitude(a), self.magnitude(b)
        if fixed and op == "/" and self.opt == 2:
            self.fixed_div(d, x, y)
            self.negate_if(d, a[-1])
            self.negate_if(d, b[-1])
            self.decisions.append("28-bit fixed division")
            return
        w = 4 if fixed and op != "mod" else len(d)
        tmp = self.scratch(w)
        if op in ("*", "mulwide"):
            self.binary_product(tmp, extend(x, w), y, consume=True)
            if op == "*":
                self.resize_bits(d, tmp, -12)
            else:
                self.move(d, tmp[: len(d)])
        else:
            if fixed and op == "/":
                scaled = self.scratch(w)
                self.resize_bits(scaled, x, 12)
                x = scaled
            self.binary_div(tmp, x, extend(y, w), op == "mod")
            self.move(d, tmp[: len(d)])
        self.negate_if(d, a[-1])
        if op != "mod":
            self.negate_if(d, b[-1])

    def narrow(self, e):
        """An operand of a long product without its widening, if 16 bits hold it."""
        if isinstance(n := self.constant(e), int):
            return e if -32768 <= n <= 32767 else None
        if e[:2] == ("call", "long") and len(e) == 3:
            return self.narrow(e[2])
        return e if self.hint(e) in ("sbyte", "integer") else None

    def signed_value(self, e, t):
        op = e[0]
        w = width(t)
        d = self.scratch(w)
        if op == "neg":
            self.addsub(d, (0,), self.operand(e[1], t), True)
        elif op in ("shl", "shr"):
            a = self.preserve(self.operand(e[1], t), e[2])
            typ, b = self.value(e[2])
            if typ not in ("bool", "byte", "word") or t == "fixed":
                raise ValueError("invalid shift")
            self.signed_shift(d, a, b, op == "shr")
        else:
            small = self.opt == 2 and (op, t) == ("*", "long")
            factors = [self.narrow(x) for x in e[1:]] if small else [None]
            # A constant factor has shorter ways than a product.
            if any(x is None or self.constant(x) is not None for x in factors):
                a, b = self.pair(e[1], e[2], t)
                self.signed_math(d, a, b, op, t)
            else:
                a, b = self.pair(*factors, "integer")
                self.signed_math(d, a, b, "mulwide", "fixed")
                self.decisions.append("product of two integers")
        return t, d

    def intrinsic(self, name, args):
        if len(args) != (2 if name in ("min", "max", "mulwide") else 1):
            raise ValueError("bad argument count for " + name)
        if name in CASTS:
            n = self.constant(args[0])
            if name in SIGNED and n is not None:
                return name, self.operand(args[0], name)
            if isinstance(n, int) and n < 0:
                return name, literal(n, width(name))
            t, v = self.value(args[0])
            return name, self.convert(t, v, name, True)
        if name == "mulwide":
            a, b = self.pair(*args, "fixed")
            d = self.scratch(4)
            self.signed_math(d, a, b, "mulwide", "fixed")
            return "long", d
        if name in ("min", "max"):
            t = self.numeric_type(args)
            if t:
                a, b = self.pair(*args, t)
            elif "decimal" in map(self.hint, args):
                t, (a, b) = "decimal", self.decimal_pair(*args)
            else:
                t, a = self.value(args[0])
                a = self.preserve(a, args[1])
                other, b = self.value(args[1])
                if len(b) > len(a) or t == "bool":
                    t = other
                a, b = (self.widened(x, v, width(t)) for x, v in zip(args, (a, b)))
                a, b = extend(a, width(t)), extend(b, width(t))
            d = self.scratch(width(t))
            skip = self.label()
            self.move(d, a)
            compare = self.signed_compare if t in SIGNED else self.compare
            compare("<" if name == "min" else ">", a, b, skip)
            self.move(d, b)
            self.mark(skip)
            return t, d
        n = self.constant(args[0])
        if isinstance(n, int) and n < 0:
            t = "integer" if n >= -32768 else "long"
            a = self.operand(args[0], t)
        else:
            t, a = self.value(args[0])
        if name == "abs":
            return t, self.magnitude(a) if t in SIGNED else a
        if t not in ("byte", "word", "long", "integer", "sbyte"):
            raise ValueError("isqrt requires integer")
        if t in SIGNED:
            self.sqrt_trap = True
            self.test_bit(a[-1], 7, "sqrt_trap")
        d = self.scratch(len(a))
        self.root(d, a)
        return t, d
