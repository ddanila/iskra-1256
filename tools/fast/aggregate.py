"""Static aggregate storage and bounded element operations."""

from math import prod
from .backend import cell, width


class Aggregates:
    def aggregate(self, name, t, params):
        if t == "record":
            size = sum(width(kind) for field, kind in params)
            for base in range(48, 257 - size):
                cells = tuple(map(cell, range(base, base + size)))
                if not all(c in self.free for c in cells):
                    continue
                for c in cells:
                    self.free.remove(c)
                self.env[name] = t, cells
                for field, kind in params:
                    key = name + "." + field
                    if key in self.env:
                        raise ValueError("duplicate field " + key)
                    self.env[key] = kind, cells[: width(kind)]
                    cells = cells[width(kind) :]
                return
            raise ValueError("no contiguous storage for record")
        if t == "table":
            if not 1 <= len(params) <= 224 or not all(0 <= v <= 255 for v in params):
                raise ValueError("table requires 1..224 bytes")
            self.env[name] = t, params
            return
        if self.array >= 4 * self.kib:
            raise ValueError("RAM exhausted")
        if t == "string":
            if not isinstance(params, int) or not 1 <= params <= 255:
                raise ValueError("expected string capacity in 1..255")
            self.env[name] = t, (self.array, params)
        elif t == "byte" and min(params) > 0 and prod(params) <= 256:
            self.env[name] = "matrix", (self.array, *params)
        else:
            raise ValueError("expected byte matrix of up to 256 elements")
        self.array += 1

    def bounded(self, e, limit):
        t, v = self.value(e)
        if t != "byte":
            raise ValueError("expected byte index")
        if limit != (256,):
            self.range_trap = True
            self.compare(">=", v, limit, "range_trap")
        return v

    def matrix_address(self, e):
        page, *dims = self.lookup(e[1])[1]
        if len(e) != 2 + len(dims):
            raise ValueError("incorrect number of indices")
        offset = self.scratch()
        self.move(offset, (0,))
        for i, (arg, n) in enumerate(zip(e[2:], dims)):
            idx = self.bounded(arg, (n,))
            if i and n > 1:
                if n == 256:
                    self.move(offset, (0,))
                else:
                    tmp = self.scratch()
                    self.product(tmp, offset, (n,))
                    self.move(offset, tmp)
            self.addsub(offset, offset, idx)
        return self.indirect(page, offset, "A6")

    def table_read(self, e):
        values = self.lookup(e[1])[1]
        idx = self.bounded(e[2], (len(values),))
        start, end = self.label(), self.label()
        d = self.scratch()
        self.emit(
            *self.load(idx[0]),
            "ADDI lo(" + start + ")",
            "TABLE",
            "ST " + d[0],
            "JMP " + end,
            start + ":",
            *[".byte " + str(n) for n in values],
            end + ":",
        )
        return d

    def string_op(self, op, args):
        if (
            not args
            or not isinstance(args[0], str)
            or self.lookup(args[0])[0] != "string"
        ):
            raise ValueError("expected string")
        page, cap = self.lookup(args[0])[1]
        if op == "clear_string":
            self.move((self.indirect(page, (0,), "A6"),), (0,))
            return None, ()
        if op == "append":
            t, v = self.value(args[1])
            if t != "byte":
                raise ValueError("expected character byte")
        n = self.scratch()
        self.move(n, (self.indirect(page, (0,), "A6"),))
        if op == "length":
            return "byte", n
        self.range_trap = True
        self.compare(">=", n, (cap,), "range_trap")
        self.addsub(n, n, (1,))
        self.move(("[A6]",), n)
        self.move((self.indirect(page, n, "A6"),), v)
        return None, ()

    def string_address(self, e):
        idx = self.scratch()
        t, v = self.value(e[2])
        if t != "byte":
            raise ValueError("expected byte index")
        self.move(idx, v)
        _, n = self.string_op("length", [e[1]])
        self.range_trap = True
        self.compare(">=", idx, n, "range_trap")
        self.addsub(idx, idx, (1,))
        return self.indirect(self.lookup(e[1])[1][0], idx, "A6")
