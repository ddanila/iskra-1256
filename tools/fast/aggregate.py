"""Static aggregate storage and bounded element operations."""

from math import prod
from .backend import PAIRS, TABLES, cell, extend, literal, width
from .syntax import walk


# A byte indexes a table of up to SHORT values. A longer one takes a word and
# lies on several ROM pages. The routine that finds the page works up to LONG.
SHORT, CHUNK, LONG = 224, 248, 31 * 256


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
            if not 1 <= len(params) <= LONG:
                raise ValueError(f"table requires 1..{LONG} bytes")
            if len(params) > SHORT and not self.table_high:
                # One cell passes the high byte of the index to the routines.
                self.table_high = (self.free.pop(),)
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

    def checked(self, e):
        """Whether e is an index of a common program, which is a word."""
        return self.minimal and isinstance(e, tuple) and e[:2] == ("call", "checked_index")

    def bounded(self, e, limit, known=None):
        if self.checked(e):
            _, v = self.value(e[2])
            if len(v) > 1:
                self.range_trap = True
                self.compare(">=", v, literal(limit[0], 2), "range_trap")
                return v[:1]
            t = "byte"
        else:
            t, v = known or self.value(e)
        if t not in ("bool", "byte"):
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
        checked = self.checked(e[2])
        if len(values) > SHORT:
            return self.long_read((*e[:2], e[2][2]) if checked else e, values)
        base = self.temp
        # The index may call something, so evaluate it only once.
        t, v = known = ("word", ()) if checked else self.value(e[2])
        if t == "byte" and isinstance(v[0], int):
            if v[0] >= len(values):
                raise ValueError("table index out of range")
            if self.opt:
                return (values[v[0]],)
        idx = self.bounded(e[2], (len(values),), known)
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

    def long_read(self, e, values):
        t, v = self.value(e[2])
        if t not in ("byte", "word"):
            raise ValueError("expected byte or word index")
        v = extend(v, 2)
        if all(isinstance(x, int) for x in v):
            n = v[0] + 256 * v[1]
            if n >= len(values):
                raise ValueError("table index out of range")
            if self.opt:
                return (values[n],)
        self.range_trap = True
        self.compare(">=", v, literal(len(values), 2), "range_trap")
        self.move(self.table_high, v[1:])
        d = self.scratch()
        label = self.shared_table(e[1], values)
        self.emit(*self.load(v[0]), "CALL " + label, "ST " + d[0])
        self.table_calls = True
        return d

    def pair_array(self, e, src=None, dest=None):
        """Read or write a two-byte element at twice its index in the page."""
        kind, (page, n) = self.lookup(e[1])
        if self.checked(e[2]):
            t, idx = "byte", self.bounded(e[2], (n,))
        else:
            t, idx = self.value(e[2])
        if t not in ("bool", "byte"):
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
            if len(values) > SHORT:
                copies = len(values)
            self.tables[key] = (self.label() if copies > 16 else None), values
        return self.tables[key][0]

    def table_routines(self):
        called = {op[5:] for g in self.groups for op in g.ops if op[:5] == "CALL "}
        first = len(self.groups)
        for name, values in self.tables.values():
            if name in called and len(values) > SHORT:
                self.long_table(name, values)
            elif name in called:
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
        for g in self.groups[first:]:
            g.loose = True

    def long_table(self, name, values):
        """Find the page of a value and its place there, then read it.

        ACC holds the low byte of the index and table_high the high byte. With
        248 values to a page, the place is low + 8 * high, less 248 for each
        page that this passes.
        """
        parts = [values[i : i + CHUNK] for i in range(0, len(values), CHUNK)]
        labels = [self.label() for _ in parts]
        steps = [self.label() for _ in parts]
        check, more = self.label(), self.label()
        high = self.table_high[0]
        self.emit(
            *(name + ":", "ST A7", *["ADD " + high] * 8, "ADD A7", "ST A7"),
            *("BW2 " + more, check + ":", "ADD A7", f"ADDI {256 - CHUNK}"),
            *("BW2 " + more, "ADD " + high, f"DISPATCH page({steps[0]})"),
            *(f".byte lo({x})" for x in steps),
            *(more + ":", "ADD A7", f"ADDI {256 - CHUNK}", "ST A7"),
            *("ADD " + high, "ADDK.ST 1", "JMP " + check),
            *(
                op
                for step, x in zip(steps, labels)
                for op in (step + ":", f"DISPATCH page({x})", f".byte lo({x})")
            ),
        )
        for label, part in zip(labels, parts):
            data = self.label()
            self.emit(
                *(label + ":", "ADD A7", f"ADDI lo({data})", "TABLE", "RET"),
                *(data + ":", *(f".byte {n}" for n in part)),
            )
        self.decisions.append("long table")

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
            if t not in ("bool", "byte"):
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
        if t not in ("bool", "byte"):
            raise ValueError("expected byte index")
        self.move(idx, v)
        _, n = self.string_op("length", [e[1]])
        self.range_trap = True
        self.compare(">=", idx, n, "range_trap")
        self.addsub(idx, idx, (1,))
        return self.indirect(self.lookup(e[1])[1][0], idx, "A6")
