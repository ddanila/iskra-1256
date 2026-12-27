"""Static aggregate storage and bounded element operations."""

from math import prod
from .backend import PAIRS, TABLES, cell, width
from .syntax import walk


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
        if t in TABLES:
            if not 1 <= len(params) <= 224:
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
        masked = isinstance(e, tuple) and e[0] == "and" and isinstance(e[2], int)
        if limit != (256,) and not (masked and e[2] < limit[0]):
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
        t, v = self.value(e[2])
        if t == "byte" and isinstance(v[0], int):
            if v[0] >= len(values):
                raise ValueError("table index out of range")
            if self.opt:
                return (values[v[0]],)
        base = self.temp
        idx = self.bounded(e[2], (len(values),))
        if shared := self.shared_table(e[1], values):
            d = self.scratch()
            self.emit(*self.unspill(idx[0], base), "CALL " + shared, "ST " + d[0])
            self.table_calls = True
            return d
        start, end = self.label(), self.label()
        d = self.scratch()
        self.emit(
            *self.unspill(idx[0], base),
            "ADDI lo(" + start + ")",
            "TABLE",
            "JMP " + end,
            start + ":",
            *[".byte " + str(n) for n in values],
            end + ":",
            "ST " + d[0],
        )
        return d

    def pair_array(self, e, src=None, dest=None):
        """Read or write a two-byte element at twice its index in the page."""
        kind, (page, n) = self.lookup(e[1])
        t, idx = self.value(e[2])
        if t != "byte":
            raise ValueError("expected byte index")
        if isinstance(idx[0], int):
            if idx[0] >= n:
                raise ValueError("array index out of range")
            self.move(("A6",), (2 * idx[0],))
        else:
            self.emit("ADD " + idx[0], "ADD " + idx[0], "ST A6")
        self.select(page)
        data = src or dest or self.scratch(2)
        for i, x in enumerate(data):
            if i:
                self.emit("ADD A6", "ADDK.ST 1")
            self.move(*((("[A6]",), (x,)) if src else ((x,), ("[A6]",))))
        return PAIRS[kind], data

    def shared_table(self, name, values):
        """Return the label of one lookup routine if copies would cost more.

        A call takes 14 ticks more than an inline copy. Two reads of a short
        table therefore stay inline.
        """
        shared = name in self.global_env
        key = "" if shared else self.proc.name, name
        if key not in self.tables:
            procs = self.procs.values() if shared else [self.proc]
            reads = sum(
                x[:2] == ("index", name) for p in procs for x in walk(p.body) if x
            )
            copies = (reads - 1) * len(values)
            self.tables[key] = (self.label() if copies > 16 else None), values
        return self.tables[key][0]

    def table_routines(self):
        called = {op[5:] for g in self.groups for op in g.ops if op[:5] == "CALL "}
        for name, values in self.tables.values():
            if name in called:
                data = self.label()
                self.emit(
                    name + ":",
                    f"ADDI lo({data})",
                    "TABLE",
                    "RET",
                    data + ":",
                    *(f".byte {n}" for n in values),
                )
                self.decisions.append("shared table")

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
