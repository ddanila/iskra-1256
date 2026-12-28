"""Little-endian, bounded native arithmetic. Each group leaves ACC clear."""


class Arithmetic:
    def wide_add(self, d, a, b, minus):
        # Work downwards. More significant limbs are already available for
        # carry propagation, even for an in-place doubling or negation.
        for i in reversed(range(len(d))):
            end = self.label()
            seq = (
                self.difference(a[i], b[i])
                if minus
                else self.load(a[i]) + self.load(b[i])
            )
            seq.append("ST " + d[i])
            if b[i] != 0 and (minus or a[i] != 0):
                # After doubling, the next limb is even. Injecting a
                # single carry cannot propagate any further.
                stop = i + 2 if a == b and not minus else len(d)
                for higher in d[i + 1 : stop]:
                    if minus:
                        seq.append("BW2 " + end)
                    else:
                        carry = self.label()
                        seq.extend(["BW2 " + carry, "JMP " + end, carry + ":"])
                    seq.extend(
                        [
                            "ADD " + higher,
                            "SUBK 1" if minus else "ADDK 1",
                            "ST " + higher,
                        ]
                    )
            self.emit(*seq, end + ":")

    def test_bit(self, x, bit, label, when_set=True):
        self.emit(
            *self.load(x), f"ANDI {1 << bit}", ("BNW1 " if when_set else "BW1 ") + label
        )

    def resize_bits(self, d, a, shift):
        """Copy a shifted bit slice to distinct cells, shifting left for positive counts."""
        if self.opt == 2 and shift % 8 == 4:
            # Combine the upper nibble of one byte and lower nibble of
            # its neighbour. A7 is the ABI's volatile arithmetic scratch.
            for i, out in enumerate(d):
                j = i - shift // 8
                lo = a[j - 1] if 0 <= j - 1 < len(a) else 0
                hi = a[j] if 0 <= j < len(a) else 0
                self.emit(
                    *self.load(lo),
                    "ST A7",
                    "ADD.H A7",
                    "ST A7",
                    *self.load(hi),
                    "ST.H A7",
                    "ADD A7",
                    "ST " + out,
                )
            return
        if shift % 8 == 0:
            self.move(
                d,
                tuple(
                    a[i - shift // 8] if 0 <= i - shift // 8 < len(a) else 0
                    for i in range(len(d))
                ),
            )
            return
        self.move(d, (0,))
        for i in range(8 * len(a)):
            j = i + shift
            if 0 <= j < 8 * len(d):
                skip = self.label()
                self.test_bit(a[i // 8], i % 8, skip, False)
                x = d[j // 8]
                self.emit("ADD " + x, f"ORI {1 << (j % 8)}", "ST " + x, skip + ":")

    def counter(self, n, body):
        base = self.temp
        k = self.scratch()
        self.move(k, (n,))
        top = self.label()
        self.mark(top)
        body()
        self.addsub(k, k, (1,), True)
        self.emit("ADD " + k[0], "XORI 0", "BNW1 " + top)
        self.temp = base

    def binary_product(self, d, a, b, *, consume=False):
        base = self.temp
        factor = b if consume else self.scratch(len(b))
        self.move(factor, b)
        total = (
            d if self.opt == 2 and not set(d).intersection(a) else self.scratch(len(d))
        )
        self.move(total, (0,))

        def step():
            skip = self.label()
            self.addsub(total, total, total)
            self.test_bit(factor[-1], 7, skip, False)
            self.addsub(total, total, a)
            self.mark(skip)
            self.addsub(factor, factor, factor)

        self.counter(len(b) * 8, step)
        self.move(d, total)
        self.temp = base

    def fixed_div(self, d, x, y):
        # Both magnitudes are <= 32768. The remainder is strictly less
        # than y, so a single word holds the shifted remainder and next bit.
        self.compare("=", y, (0,), "trap")
        self.move(d, (0,))
        r = self.scratch(2)
        self.move(r, (0,))

        def step():
            skip, zero = self.label(), self.label()
            self.addsub(r, r, r)
            self.test_bit(x[1], 7, zero, False)
            self.addsub(r[:1], r[:1], (1,))
            self.mark(zero)
            self.addsub(x, x, x)
            self.addsub(d, d, d)
            self.compare("<", r, y, skip)
            self.addsub(r, r, y, True)
            self.addsub(d[:1], d[:1], (1,))
            self.mark(skip)

        # Shift in the dividend followed by twelve fractional zeroes.
        self.counter(28, step)

    def binary_div(self, d, a, b, remainder):
        if self.opt == 2 and len(d) == 2:
            b = (*b, 0)[:2]
            if all(isinstance(x, int) for x in b):
                if 0 < b[0] <= 128 and not b[1]:
                    return self.short_div(d, a, b[:1], remainder)
            elif not isinstance(b[0], int):
                # The sign bit of a byte would overflow the short remainder.
                base = self.temp
                b = self.preserve_cells(b, d)
                full, done = self.label(), self.label()
                if b[1] != 0:
                    self.compare("<>", b[1:], (0,), full)
                self.test_bit(b[0], 7, full)
                self.compare("=", b[:1], (0,), "trap")
                self.short_div(d, a, b[:1], remainder)
                self.emit("JMP " + done)
                self.mark(full)
                self.long_div(d, a, b, remainder)
                self.mark(done)
                self.temp = base
                return
        self.long_div(d, a, b, remainder)

    def preserve_cells(self, b, d):
        """Copy a divisor that the result would overwrite."""
        if not set(b).intersection(d):
            return b
        copy = self.scratch(len(b))
        self.move(copy, b)
        return copy

    def short_div(self, d, a, b, remainder):
        """Divide a word by up to 128 with a remainder of one byte."""
        base = self.temp
        q, r, n = self.scratch(2), self.scratch(), self.scratch()
        self.move(q, a)
        self.move(r, (0,))
        self.move(n, (16,))
        top, skip, byte, high, low, shift = [self.label() for _ in range(6)]
        self.compare(">=", q[1:], b, top)
        self.move(r, q[1:])
        self.move(q[1:], q[:1])
        self.move(q[:1], (0,))
        self.move(n, (8,))
        self.mark(top)
        self.emit(
            *("ADD " + r[0], "ADD " + r[0], "ST " + r[0]),
            *("ADD " + q[1], "ADD " + q[1], "ST " + q[1], "BW2 " + high, byte + ":"),
            *("ADD " + q[0], "ADD " + q[0], "ST " + q[0], "BW2 " + low),
            "JMP " + shift,
            *(high + ":", "ADD " + r[0], "ADDK.ST 1", "JMP " + byte),
            *(low + ":", "ADD " + q[1], "ADDK.ST 1"),
            shift + ":",
        )
        self.compare("<", r, b, skip)
        self.addsub(r, r, b, True)
        self.addsub(q[:1], q[:1], (1,))
        self.mark(skip)
        self.addsub(n, n, (1,), True)
        self.emit("ADD " + n[0], "XORI 0", "BNW1 " + top)
        self.move(d, (r[0], 0) if remainder else q)
        self.temp = base

    def long_div(self, d, a, b, remainder):
        # r is bounded by the dividend prefix. It never needs a guard byte.
        base = self.temp
        q, r = self.scratch(len(d)), self.scratch(len(d))
        self.move(q, a)
        self.move(r, (0,))
        if all(isinstance(x, int) for x in b):
            if not any(b):
                raise ValueError("division by zero")
        else:
            self.compare("=", b, (0,), "trap")

        def step():
            zero, skip = self.label(), self.label()
            self.addsub(r, r, r)
            self.test_bit(q[-1], 7, zero, False)
            self.addsub(r[:1], r[:1], (1,))
            self.mark(zero)
            self.addsub(q, q, q)
            self.compare("<", r, b, skip)
            self.addsub(r, r, b, True)
            self.addsub(q[:1], q[:1], (1,))
            self.mark(skip)

        self.counter(8 * len(d), step)
        self.move(d, r if remainder else q)
        self.temp = base

    def signed_shift(self, d, a, b, right):
        base = self.temp
        # Clamp a large count before iterating. An arithmetic right shift
        # saturates to the sign byte. A left shift discards every bit.
        t = self.scratch(len(d))
        self.move(t, a)
        count = self.scratch()
        self.move(count, b[:1])
        valid, top, end = self.label(), self.label(), self.label()
        self.compare("<", b, (8 * len(d),), valid)
        self.move(count, (8 * len(d),))
        self.mark(valid)
        self.mark(top)
        self.compare("=", count, (0,), end)
        if right:
            tmp = self.scratch(len(d))
            self.resize_bits(tmp, t, -1)
            positive = self.label()
            self.test_bit(t[-1], 7, positive, False)
            self.emit("ADD " + tmp[-1], "ORI 128", "ST " + tmp[-1])
            self.mark(positive)
            self.move(t, tmp)
        else:
            self.addsub(t, t, t)
        self.addsub(count, count, (1,), True)
        self.emit("JMP " + top)
        self.mark(end)
        self.move(d, t)
        self.temp = base

    def root(self, d, a):
        # Try the result bits from the most significant down. Each trial
        # square fits in the input width, including a 16-bit root of a long.
        base = self.temp
        bit = self.scratch(len(d))
        trial = self.scratch(len(d))
        square = self.scratch(len(d))
        self.move(d, (0,))
        n = len(d) * 4
        self.move(bit, tuple((1 << (n - 1)) >> (8 * i) & 255 for i in range(len(d))))

        def step():
            skip = self.label()
            self.addsub(trial, d, bit)
            self.binary_product(square, trial, trial[: (n + 7) // 8])
            self.compare(">", square, a, skip)
            self.move(d, trial)
            self.mark(skip)
            self.resize_bits(trial, bit, -1)
            self.move(bit, trial)

        self.counter(n, step)
        self.temp = base

    def word_product(self, d, a, b, wide, regs):
        """16x16 magnitudes. Two byte passes avoid shifting a word per bit."""
        x, y, total, count = regs[:2], regs[2:4], regs[4:8], regs[8]
        self.move(x, a)
        self.negate_if(x, a[1])
        if a == b:
            self.move(y, x)
        else:
            self.move(y, b)
            self.negate_if(y, b[1])
        self.move(total, (0,))
        for factor in reversed(y):
            # A carry from doubling can only enter an even higher limb.
            # Propagate carries from the addend separately, including FF+1.
            top, skip, plus, more, low, hi, mid, topcarry, over, done = [
                self.label() for _ in range(10)
            ]
            code = [*self.load(8), "ST " + count, top + ":"]
            carries = []
            for i in reversed(range(4)):
                reg = total[i]
                code.extend(["ADD " + reg, "ADD " + reg, "ST " + reg])
                if i < 3:
                    back, carry = self.label(), self.label()
                    code.extend(["BW2 " + carry, back + ":"])
                    carries.extend(
                        [carry + ":", "ADD " + total[i + 1], "ADDK.ST 1", "JMP " + back]
                    )
            code.extend(
                [
                    "ADD " + factor,
                    "ADD " + factor,
                    "ST " + factor,
                    "BW2 " + plus,
                    skip + ":",
                    "ADD " + count,
                    "SUBK.ST 1",
                    "ADD " + count,
                    "XORI 0",
                    "BNW1 " + top,
                    "JMP " + done,
                    plus + ":",
                    "ADD " + total[1],
                    "ADD " + x[1],
                    "ST " + total[1],
                    "BW2 " + hi,
                    low + ":",
                    "ADD " + total[0],
                    "ADD " + x[0],
                    "ST " + total[0],
                    "BW2 " + mid,
                    "JMP " + skip,
                    mid + ":",
                    "ADD " + total[1],
                    "ADDK.ST 1",
                    "BW2 " + more,
                    "JMP " + skip,
                    more + ":",
                    "ADD " + total[2],
                    "ADDK.ST 1",
                    "BW2 " + topcarry,
                    "JMP " + skip,
                    topcarry + ":",
                    "ADD " + total[3],
                    "ADDK.ST 1",
                    "JMP " + skip,
                    hi + ":",
                    "ADD " + total[2],
                    "ADDK.ST 1",
                    "BW2 " + over,
                    "JMP " + low,
                    over + ":",
                    "ADD " + total[3],
                    "ADDK.ST 1",
                    "JMP " + low,
                    *carries,
                    done + ":",
                ]
            )
            self.emit(*code)
        if wide:
            self.move(d, total)
        else:
            self.resize_bits(d, total, -12)
        if a != b:
            self.negate_if(d, a[-1])
            self.negate_if(d, b[-1])
