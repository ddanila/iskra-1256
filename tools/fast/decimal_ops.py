"""Packed decimal lowering. Only valid digits enter the decimal unit."""

from .backend import cell, literal
from .numeric import encode

ACC = tuple(map(cell, range(8)))
SRC = tuple(map(cell, range(8, 16)))
DOUBLE = tuple(map(cell, range(16, 24)))


class DecimalOps:
    def decimal_operand(self, e):
        if isinstance(e, int):
            return literal(encode("decimal", e), 8)
        if self.hint(e) != "decimal":
            raise ValueError("expected decimal operand")
        return self.value(e)[1]

    def decimal_pair(self, x, y):
        return self.preserve(self.decimal_operand(x), y), self.decimal_operand(y)

    def bcd(self, minus=False, bank=8):
        self.emit(f"ADDI {bank}", "BCDSUB" if minus else "BCDADD")

    def decimal_flag(self, minus, x, y):
        a, b = self.decimal_pair(x, y)
        d = self.scratch()
        self.move(ACC, a)
        self.move(SRC, b)
        self.boolean(
            d,
            lambda yes: self.emit(
                "ADDI 8",
                "BCDSUB" if minus else "BCDADD",
                "BW2 " + yes,
            ),
        )
        if minus:
            self.emit(*self.load(d[0]), "XORI 1", "ST " + d[0])
        return "bool", d

    def times_ten(self):
        # 2x, 4x, 8x, then add the saved 2x using the second bank.
        for i in range(3):
            self.move(SRC, ACC)
            self.bcd()
            if i == 0:
                self.move(DOUBLE, ACC)
        self.bcd(bank=0)

    def decimal_binary(self, op, x, y, dest):
        if op not in ("+", "-", "*", "/", "mod"):
            raise ValueError("unsupported decimal operator")
        a, b = self.decimal_pair(x, y)
        if op in ("+", "-"):
            self.move(ACC, a)
            self.move(SRC, b)
            self.bcd(op == "-")
            d = dest or self.scratch(8)
            self.move(d, ACC)
            return d
        # Horner multiplication or schoolbook division, most significant
        # digit first. The partial dividend never exceeds the input.
        digits = self.scratch(8)
        self.move(digits, tuple(reversed(a)))
        count = self.scratch()
        self.move(count, (8,))
        quotient = self.scratch(8)
        self.move(quotient, (0,))
        if op != "*":
            if not any(b):
                raise ValueError("division by zero")
            self.compare("=", b, (0,), "trap")
        self.move(ACC, (0,))
        loop = self.label()
        self.mark(loop)
        for high in (True, False):
            self.times_ten()
            digit = self.scratch()
            if high:
                self.shift(digit, digits[:1], (4,), True)
            else:
                self.emit(*self.load(digits[0]), "ANDI 15", "ST " + digit[0])
            again, end = self.label(), self.label()
            if op == "*":
                self.move(SRC, b)
                self.mark(again)
                self.compare("=", digit, (0,), end)
                self.bcd()
                self.addsub(digit, digit, (1,), True)
            else:
                self.move(SRC, digit)
                self.bcd()
                self.move(SRC, b)
                self.move(digit, (0,))
                self.mark(again)
                success = self.label()
                self.emit("ADDI 8", "BCDSUB", "BW2 " + success, "JMP " + end)
                self.mark(success)
                self.addsub(digit, digit, (1,))
            self.emit("JMP " + again)
            self.mark(end)
            if op != "*":
                self.bcd()  # undo trial subtraction
                if high:
                    self.shift(quotient[:1], digit, (4,), False)
                else:
                    self.addsub(quotient[:1], quotient[:1], digit)
        self.move(digits[:-1], digits[1:])
        self.addsub(count, count, (1,), True)
        done = self.label()
        self.compare("=", count, (0,), done)
        self.move(quotient[:0:-1], quotient[-2::-1])
        self.emit("JMP " + loop)
        self.mark(done)
        if op != "/":
            self.move(quotient, ACC)
        return quotient

    def decimal_cast(self, t, e):
        if t == "decimal":
            if isinstance(e, int) or self.hint(e) == "decimal":
                return t, self.decimal_operand(e)
            source, v = self.value(e)
            if source not in ("byte", "word"):
                raise ValueError("expected unsigned integer")
            self.move(ACC, (0,))
            for i in range(len(v) * 8):
                skip = self.label()
                self.test_bit(v[i // 8], i % 8, skip, False)
                self.move(SRC, self.decimal_operand(1 << i))
                self.bcd()
                self.mark(skip)
            d = self.scratch(8)
            self.move(d, ACC)
            return t, d
        if t not in ("byte", "word"):
            raise ValueError("expected unsigned integer")
        v = self.decimal_operand(e)
        d = self.scratch(1 if t == "byte" else 2)
        self.range_trap = True
        self.compare(">=", v, self.decimal_operand(256 ** len(d)), "range_trap")
        self.move(ACC, v)
        self.move(d, (0,))
        for i in reversed(range(len(d) * 8)):
            yes, end = self.label(), self.label()
            self.move(SRC, self.decimal_operand(1 << i))
            self.emit("ADDI 8", "BCDSUB", "BW2 " + yes)
            self.bcd()
            self.emit("JMP " + end)
            self.mark(yes)
            self.emit(*self.load(d[i // 8]), f"ORI {1 << (i % 8)}", "ST " + d[i // 8])
            self.mark(end)
        return t, d

    def decimal_array(self, e, src=None):
        page, n = self.lookup(e[1])[1]
        typ, idx = self.value(e[2])
        if typ not in ("bool", "byte"):
            raise ValueError("expected byte index")
        self.range_trap = True
        self.compare(">=", idx, (n,), "range_trap")
        self.resize_bits(("A6",), idx, 3)
        self.select(page)
        data = src or self.scratch(8)
        for i, x in enumerate(data):
            if i:
                self.emit("ADD A6", "ADDK.ST 1")
            if src:
                self.move(("[A6]",), (x,))
            else:
                self.move((x,), ("[A6]",))
        return data
