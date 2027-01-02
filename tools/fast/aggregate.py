"""Static aggregate storage and bounded element operations."""

from math import prod
from .backend import ELEMENTS, SHORT, TABLES, cell, extend, literal, width
from .syntax import walk


# A table with more than SHORT values lies on several ROM pages. The routine that finds the
# page works up to LONG.
CHUNK, LONG = 248, 31 * 256
BLOCK = 64
# The list of those that go to procedures has to fit a page.
MOST = 60


class Aggregates:
    def aggregate(self, name, t, params):
        if t in ("record", "records"):
            n, *fields = params if t == "records" else (1, *params)
            size = n * sum(width(kind) for field, kind in fields)
            if len(dict(fields)) < len(fields):
                raise ValueError("duplicate field in " + name)
            # A global record of the same name is hidden with all its fields.
            for key in [k for k in self.env if k.startswith(name + ".")]:
                del self.env[key]
        if t == "records":
            if not 2 <= n <= 255 or size > 256:
                raise ValueError("expected 2..255 records in 256 bytes")
            page, first = self.reserve(), 0
            self.env[name] = t, (page, n)
            for field, kind in fields:
                self.env[f"{name}.{field}"] = kind + "_plane", (page, n, first)
                first += n * width(kind)
            return
        if t == "record":
            for base in range(48, 257 - size):
                cells = tuple(map(cell, range(base, base + size)))
                if not all(c in self.free for c in cells):
                    continue
                for c in cells:
                    self.free.remove(c)
                self.env[name] = t, cells
                for field, kind in params:
                    key = name + "." + field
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
        if t == "string":
            if not isinstance(params, int) or not 1 <= params <= 255:
                raise ValueError("expected string capacity in 1..255")
            self.env[name] = t, (self.reserve(), params)
        elif t == "byte" and min(params) > 0 and prod(params) <= 256:
            self.env[name] = "matrix", (self.reserve(), *params)
        else:
            raise ValueError("expected byte matrix of up to 256 elements")

    def reserve(self, pages=1):
        """The first of the next pages of RAM."""
        if self.array + pages > 4 * self.kib:
            raise ValueError("RAM exhausted")
        self.array += pages
        return self.array - pages

    def bounded(self, e, size):
        """The byte of an index. One that is marked is compared with the size first."""
        if not isinstance(e, tuple) or e[0] != "checked":
            return self.value(e)[1]
        _, v = self.value(e[1])
        self.range_trap = True
        self.compare(">=", v, literal(size, len(v)), "range_trap")
        return v[:1]

    def matrix_address(self, e):
        page, *dims = self.lookup(e[1])[1]
        if len(e) != 2 + len(dims):
            raise ValueError("incorrect number of indices")
        offset = self.scratch()
        self.move(offset, (0,))
        for i, (arg, n) in enumerate(zip(e[2:], dims)):
            idx = self.bounded(arg, n)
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
        if len(values) > SHORT:
            return self.long_read(e, values)
        base = self.temp
        idx = self.bounded(e[2], len(values))
        if isinstance(idx[0], int) and self.opt:
            return (values[idx[0]],)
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
        v = extend(self.value(e[2])[1], 2)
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

    def choice(self, name):
        """The number of a table that goes to a procedure."""
        if name not in self.choices:
            self.choices.append(name)
            self.tables.setdefault(("", name), (self.label(), self.lookup(name)[1]))
        return (self.choices.index(name),)

    def chosen_read(self, e):
        """Read the table that a parameter stands for."""
        d = self.scratch()
        idx = self.bounded(e[2], 256)
        self.emit(*self.load(idx[0]), "ST A7")
        number = self.lookup(e[1])[1][0]
        self.emit("ADD " + number, "CALL choose", "ST " + d[0])
        self.table_calls = True
        return d

    def element(self, e, src=None, dest=None):
        """Read or write an element with a type of its own."""
        name, (page, n, *first) = self.lookup(e[1])
        kind = ELEMENTS[name]
        # The bytes of a word or an integer follow each other at twice the index.
        scale, first, step = (1, *first, n) if first else (2, 0, 1)
        idx = self.bounded(e[2], n)
        if isinstance(idx[0], int):
            self.move(("A6",), (scale * idx[0] + first,))
        else:
            self.emit(*["ADD " + idx[0]] * scale, *self.load(first), "ST A6")
        self.select(page)
        data = src or dest or self.scratch(width(kind))
        on = [f"ADDK.ST {step}"] if step < 5 else [f"ADDI {step}", "ST A6"]
        for i, x in enumerate(data):
            if i:
                self.emit("ADD A6", *on)
            self.move(*((("[A6]",), (x,)) if src else ((x,), ("[A6]",))))
        return kind, data

    def shared_table(self, name, values):
        """Return the label of one lookup routine if copies would cost more.

        A call takes 14 ticks more than an inline copy. Two reads of a short
        table therefore stay inline. But one with more than BLOCK bytes cannot be
        divided between two pages, and a routine of its own goes wherever there is room.
        """
        shared = name in self.global_env
        # A procedure of the common part comes out the same in each segment, whatever else
        # reads the table there.
        common = shared and self.proc.common
        key = "" if shared else self.proc.name, name
        if (key, common) not in self.copies:
            procs = self.procs.values() if shared else [self.proc]
            reads = sum(
                x[:2] == ("index", name)
                for p in procs
                if p.common or not common
                for x in walk(p.body)
                if x
            )
            copies = (reads - 1) * len(values)
            if common or len(values) > (BLOCK if self.opt == 2 else SHORT):
                copies = max(copies, len(values))
            self.copies[key, common] = copies
        if self.copies[key, common] <= 16:
            return None
        if key not in self.tables:
            self.tables[key] = self.label(), values
        return self.tables[key][0]

    def table_routines(self):
        called = {op[5:] for g in self.groups for op in g.ops if op[:5] == "CALL "}
        first = len(self.groups)
        ways = {}
        if "choose" in called:
            ways = {self.tables["", name][0]: self.label() for name in self.choices}
            self.choose(ways.values())
        for name, values in self.tables.values():
            if name in called and len(values) > SHORT:
                self.long_table(name, values)
            elif name in called or name in ways:
                data = self.label()
                self.emit(
                    *([ways[name] + ":", "ADD A7"] if name in ways else []),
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

    def choose(self, ways):
        """Go to the table whose number is in ACC, each in two steps.

        DISPATCH clears ACC and reaches one page only. So its list has places next to it, and
        from there another one goes on to any page. The index waits in A7.
        """
        if len(ways) > MOST:
            raise ValueError(f"more than {MOST} tables go to procedures")
        steps = [self.label() for _ in ways]
        page = steps[0] if steps else "choose"
        self.emit(
            *("choose:", f"DISPATCH page({page})", *(f".byte lo({x})" for x in steps)),
            *(
                op
                for step, way in zip(steps, ways)
                for op in (step + ":", f"DISPATCH page({way})", f".byte lo({way})")
            ),
        )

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
        _, v = self.value(e[2])
        idx = self.scratch(len(v))
        self.move(idx, v)
        _, n = self.string_op("length", [e[1]])
        self.range_trap = True
        self.compare(">=", idx, n, "range_trap")
        idx = idx[:1]
        self.addsub(idx, idx, (1,))
        return self.indirect(self.lookup(e[1])[1][0], idx, "A6")
