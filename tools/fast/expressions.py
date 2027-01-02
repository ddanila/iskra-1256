"""Typed expression lowering and call generation."""

import operator
from .numeric import SIGNED, CASTS, BUILTINS, encode
from .backend import ELEMENTS, TABLES, extend, literal, width
from .layout import Group, size

from .syntax import walk

OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.floordiv,
    "mod": operator.mod,
    "shl": operator.lshift,
    "shr": operator.rshift,
    "and": operator.and_,
    "or": operator.or_,
    "xor": operator.xor,
}
CMP = {"=": "<>", "<>": "=", "<": ">=", ">": "<=", "<=": ">", ">=": "<"}


class Expressions:
    def address(self, e, reg="A6"):
        if isinstance(e, tuple) and e[0] == "index":
            t, v = self.lookup(e[1])
            if t == "matrix":
                return self.matrix_address(e)
            if len(e) != 3:
                raise ValueError("incorrect number of indices")
            if t == "string":
                return self.string_address(e)
            if t not in ("array", "page", "byte_plane"):
                raise ValueError("expected array or page")
            if t == "array" and v[1] > 256:
                return self.paged_address(v, e[2], reg)
            base = self.temp
            if t == "byte_plane" and v[2]:
                # A field that is not the first one of its record
                idx = self.scratch()
                self.addsub(idx, self.bounded(e[2], v[1]), v[2:])
                return self.indirect(v[0], idx, reg, base)
            idx = self.bounded(e[2], 256 if t == "page" else v[1])
            p = v[0]
        else:
            _, addr = self.value(e)
            return self.absolute(addr)
        return self.indirect(p, idx, reg, base)

    def paged_address(self, array, index, reg):
        """An element of an array that covers several pages."""
        page, n = array
        _, v = self.value(index)
        v = extend(v, 2)
        if all(isinstance(x, int) for x in v):
            if v[0] + 256 * v[1] >= n:
                raise ValueError("array index out of range")
            return self.indirect(page + v[1], v[:1], reg)
        if v[1] != 0:
            self.range_trap = True
            self.compare(">=", v, literal(n, 2), "range_trap")
        p = self.scratch()
        self.addsub(p, v[1:], (page,))
        return self.indirect(p[0], v[:1], reg)

    def absolute(self, addr):
        p = extend(addr, 2)[1]
        if isinstance(p, int) and p >= 4 * self.kib:
            raise ValueError("address outside installed RAM")
        return self.indirect(p, (addr[0],), "A6")

    def accumulate(self, e):
        """Operations that leave the low byte of e in ACC, without a spill."""
        base = self.temp
        _, v = self.value(e)
        return self.unspill(v[0], base) if len(v) == 1 else self.load(v[0])

    def unspill(self, cell, base):
        # The caller reads this cell once, so a fresh temporary can disappear.
        last = self.groups[-1].ops
        if (
            self.opt == 2
            and cell in self.free[base : self.temp]
            and len(last) > 1
            and last[-1] == "ST " + cell
        ):
            self.groups.pop()
            return last[:-1]
        return self.load(cell)

    def indirect(self, p, idx, reg, base=None):
        if isinstance(idx[0], str) and idx[0].startswith("A"):
            reg = idx[0]
        elif base is None:
            self.move((reg,), idx)
        else:
            self.emit(*self.unspill(idx[0], base), "ST " + reg)
        self.select(p)
        return f"[{reg}]"

    def assign(self, lhs, rhs):
        if isinstance(lhs, str):
            t, d = self.lookup(lhs)
            if t in (
                "record",
                "records",
                "matrix",
                *ELEMENTS,
                "string",
                "array",
            ) or isinstance(d[0], int):
                raise ValueError("read-only " + lhs)
            self.value(rhs, (t, d))
        else:
            if isinstance(lhs, int) or lhs[0] != "index":
                raise ValueError("invalid destination")
            if self.update(lhs, rhs):
                return
            name = self.lookup(lhs[1])[0]
            if name in ELEMENTS and name not in TABLES:
                v = self.typed_operand(rhs, ELEMENTS[name])
                self.element(lhs, self.preserve(v, lhs))
                return
            typ, v = self.value(rhs)
            if typ in SIGNED:
                raise ValueError("explicit conversion required for byte array")
            if len(v) > 1:
                raise ValueError("explicit narrowing required")
            v = self.preserve(v, lhs)
            self.move((self.address(lhs),), v)

    def update(self, lhs, rhs):
        """Add to an array element or subtract from it with one address."""
        if (
            self.opt != 2
            or not isinstance(rhs, tuple)
            or rhs[0] not in ("+", "-")
            or rhs[1] != lhs
            or self.lookup(lhs[1])[0] not in ("array", "page", "byte_plane")
            or any(x and x[0] == "call" for x in walk(lhs))
        ):
            return False
        x = rhs[2]
        if isinstance(x, str) and self.lookup(x)[0] == "byte":
            cell = self.lookup(x)[1][0]
        elif isinstance(x, int) and x < 256:
            cell = x
        else:
            return False
        # SUB cannot reach a cell outside the registers.
        if rhs[0] == "-" and isinstance(cell, str) and cell.startswith("["):
            return False
        at = self.address(lhs)
        ops = self.sub(cell) if rhs[0] == "-" else self.load(cell)
        self.emit("ADD " + at, *ops, "ST " + at)
        return True

    def typed_operand(self, e, kind):
        """Evaluate with the rules of an assignment to a variable of this type."""
        if isinstance(e, int) and kind != "bool":
            return literal(encode(kind, e), width(kind))
        if isinstance(e, str) and self.lookup(e)[0] == kind:
            return self.lookup(e)[1]
        d = self.scratch(width(kind))
        self.value(e, (kind, d))
        return d

    def preserve(self, v, expr):
        # A later call can mutate a global that the left operand names.
        if any(x and x[0] == "call" and x[1] in self.procs for x in walk(expr)):
            saved = self.scratch(len(v))
            self.move(saved, v)
            return saved
        return v

    def widened(self, e, v, w):
        """A negative number is as wide as the operation that it belongs to."""
        n = self.constant(e)
        return literal(n, w) if isinstance(n, int) and n < 0 and len(v) < w else v

    def truth_place(self, dest):
        """Where 0 or 1 goes. The condition is worked out before anything is written."""
        if self.opt == 2 and dest and dest[0] in ("bool", "byte", "word"):
            return dest[1][:1]
        return self.scratch()

    def value(self, e, dest=None):
        base = self.temp

        def finish(t, v):
            if not t:
                raise ValueError("void expression")
            if not dest:
                return t, v
            dt, d = dest
            if "decimal" in (t, dt) and t != dt:
                raise ValueError("explicit decimal conversion required")
            if t in SIGNED or dt in SIGNED:
                v = self.convert(t, v, dt)
            if len(v) > len(d):
                raise ValueError("explicit narrowing required")
            if dt == "bool" and t != "bool":
                raise ValueError("expected bool")
            if len(v) == 1 and isinstance(v[0], str) and v[0] != d[0]:
                self.emit(*self.unspill(v[0], base), "ST " + d[0])
                self.move(d[1:], (0,) * (len(d) - 1))
            else:
                self.move(d, v)
            return dest

        context = dest[0] if dest else None
        n = self.constant(e)
        if context == "decimal" and isinstance(e, int):
            return finish("decimal", self.decimal_operand(e))
        if n is not None and (
            context in SIGNED or isinstance(n, str) or abs(n) > 65535
        ):
            t = (
                context
                if context in SIGNED
                else "fixed"
                if isinstance(n, str)
                else "long"
            )
            return finish(t, self.operand(e, t))
        if isinstance(e, int):
            return finish(
                "byte" if e < 256 else "word", literal(e, 1 if e < 256 else 2)
            )
        if isinstance(n, int) and context != "decimal":
            # A negative number is as wide as its destination.
            size = 1 if -256 < n < 256 else 2
            v = literal(n, max(size, len(dest[1])) if dest and n < 0 else size)
            return finish("byte" if size == 1 else "word", v)
        if isinstance(e, str):
            t, v = self.lookup(e)
            if t in ("record", "matrix", "string", *ELEMENTS):
                raise ValueError("aggregate requires field or index")
            if t in ("array", "records"):
                return finish("page", v[:1])
            return finish(t, v)
        op = e[0]
        if op == "call":
            return finish(*self.call(e, direct_result=self.hides and dest is not None))
        if op == "choice":
            return finish("choice", self.choice(e[1]))
        if op == "index":
            if self.lookup(e[1])[0] == "choice":
                return finish("byte", self.chosen_read(e))
            if len(e) != 3 and self.lookup(e[1])[0] != "matrix":
                raise ValueError("incorrect number of indices")
            if kind := TABLES.get(self.lookup(e[1])[0]):
                return finish(kind, self.table_read(e))
            if kind := ELEMENTS.get(self.lookup(e[1])[0]):
                same = dest and dest[0] == kind
                return finish(*self.element(e, dest=dest[1] if same else None))
            if context in SIGNED:
                raise ValueError("explicit conversion required from byte")
            src = self.address(e)
            d = self.scratch() if not dest else dest[1][:1]
            self.move(d, (src,))
            return finish("byte", d)
        if (
            self.opt == 2
            and op in ("and", "or")
            and self.hint(e) == "bool"
            and self.hint(e[2]) == "bool"
            and self.skippable(e[2])
        ):
            d = self.truth_place(dest)
            self.boolean(d, lambda target: self.branch(e, target, True))
            return finish("bool", d)
        if op in CMP:
            d = self.truth_place(dest)
            self.boolean(d, lambda target: self.branch(e, target, True))
            return finish("bool", d)
        if op == "not" and self.hint(e[1]) != "bool":
            d = self.truth_place(dest)
            self.boolean(d, lambda target: self.branch(e[1], target, False))
            return finish("bool", d)
        operands = e[1:]
        if op in ("shl", "shr"):
            operands = e[1:2]
            if self.hint(e[2]) in SIGNED:
                raise ValueError("invalid shift")
        if context == "decimal" or any(self.hint(x) == "decimal" for x in operands):
            if len(e) != 3:
                raise ValueError("unsupported decimal operator")
            return finish(
                "decimal",
                self.decimal_binary(
                    op, *e[1:], dest[1] if context == "decimal" else None
                ),
            )
        typ = self.numeric_type(operands, context)
        if typ:
            if self.opt == 2 and context == typ and op in ("+", "-"):
                a, b = self.pair(e[1], e[2], typ)
                self.addsub(dest[1], a, b, op == "-")
                self.decisions.append(
                    "direct signed sum" if op == "+" else "direct signed difference"
                )
                return dest
            return finish(*self.signed_value(e, typ))
        if op == "neg":
            op, e = "-", ("-", 0, e[1])
        if (
            self.opt == 2
            and op == "*"
            and isinstance(e[2], int)
            and 1 < e[2] <= 255
            and isinstance(e[1], tuple)
            and e[1][0] == "and"
            and e[1][2] == 15
            and isinstance(e[1][1], str)
            and (not dest or dest[0] == "byte")
        ):
            t, v = self.lookup(e[1][1])
            if t == "byte" and isinstance(v[0], str):
                d = dest[1] if dest else self.scratch()
                self.nibble_product(d, v, e[2])
                return finish("byte", d)
        t, a = self.value(e[1])
        if op != "not":
            a = self.preserve(a, e[2])
        if op == "not":
            b = (1,)
            op = "xor"
        elif (
            self.opt == 2
            and op in ("+", "-")
            and isinstance(e[2], tuple)
            and e[2][0] == "index"
            and self.lookup(e[2][1])[0] in ("page", "array")
        ):
            b = (self.address(e[2]),)
        else:
            right, b = self.value(e[2])
            if t == "bool" and op in ("and", "or", "xor") and right != "bool":
                raise ValueError("expected bool")
        w = max(len(a), len(b) if op not in ("shl", "shr") else 1)
        if dest and op in OPS:
            w = max(w, len(dest[1]))
        t = (
            "word"
            if w == 2
            else "bool"
            if t == "bool" and op in ("and", "or", "xor")
            else "byte"
        )
        if dest and dest[0] == "bool" and t != "bool":
            raise ValueError("expected bool")
        if dest and w > len(dest[1]):
            raise ValueError("explicit narrowing required")
        if op in ("/", "mod") and not any(b):
            raise ValueError("division by zero")
        a = self.widened(e[1], a, w)
        if op not in ("shl", "shr") and len(e) == 3:
            b = self.widened(e[2], b, w)
        if all(isinstance(x, int) for x in a + b) and (self.opt or not dest):
            x, y = [sum(n << (8 * i) for i, n in enumerate(v)) for v in (a, b)]
            return finish(t, literal(OPS[op](x, y), w))
        if self.opt == 2 and w == 2 and b[:1] == (8,) and not any(b[1:]):
            # A byte only changes its place.
            if op == "shl":
                return finish(t, (0, a[0]))
            if op == "shr":
                return finish(t, (*a[1:], 0)[:2])
        d = dest[1] if dest and self.opt else self.scratch(w)
        if w == 2 and op != "+" and d[0] in (*a[1:], *b[1:]):
            # The low byte of the result would overwrite a shifted one.
            d = self.scratch(w)
        if op in ("+", "-"):
            self.addsub(d, a, b, op == "-")
        elif op == "*":
            self.product(d, a, b)
        elif op in ("/", "mod"):
            self.divide(d, a, b, op == "mod")
        elif op in ("shl", "shr"):
            self.shift(d, a, b, op == "shr")
        else:
            # A truth value is 0 or 1.
            self.bitwise(op, d, a, b, bits=1 if t == "bool" else 8)
        return finish(t, d)

    def call(self, e, direct_result=False):
        _, name, *args = e
        if name in self.procs:
            f = self.frames[name]
            p = self.procs[name]
            if len(args) != len(f["args"]):
                raise ValueError("argument count for " + name)
            vals = []
            direct = self.hides and all(isinstance(a, (int, str)) for a in args)
            for i, (a, (dt, d)) in enumerate(zip(args, f["args"])):
                # Only a call in this argument or a later one can disturb the parameter.
                ready = (
                    self.hides
                    and not direct
                    and dt in ("byte", "word", "page", "bool")
                    and self.hint(a) == dt
                    and not any(x and x[0] == "call" for b in args[i:] for x in walk(b))
                )
                start = self.temp
                if dt == "decimal":
                    t, v = dt, self.decimal_operand(a)
                elif dt in SIGNED:
                    t, v = dt, self.operand(a, dt)
                elif ready:
                    t, v = self.value(a, (dt, d))
                else:
                    t, v = self.value(a)
                    v = self.widened(a, v, len(d))
                    if t in SIGNED:
                        raise ValueError("explicit argument conversion required")
                if direct:
                    vals.append((t, v))
                    continue
                if ready:
                    vals.append((t, d))
                    continue
                tmp = v
                if self.opt < 2 or not set(v) <= set(self.free[start : self.temp]):
                    tmp = self.scratch(len(v))
                    self.move(tmp, v)
                vals.append((t, tmp))
            if direct and args:
                self.decisions.append("direct argument transfer")
            for (t, v), (dt, d) in zip(vals, f["args"]):
                if len(v) > len(d) or dt == "bool" and t != "bool":
                    raise ValueError("argument type for " + name)
                self.move(d, v)
            shared = name in self.externals or name in self.inside
            body = [] if shared else self.bodies[name][1:-2]
            if (
                self.opt == 2
                and not shared
                and sum(size(o) for g in body for o in g.ops)
                <= (10 if self.safe else 4)
                and all(
                    not o.endswith(":")
                    and not o.startswith(("JMP", "BW", "BNW", "CALL"))
                    for g in body
                    for o in g.ops
                )
            ):
                self.groups.extend(
                    Group(self.line, g.ops.copy(), name, g.line) for g in body
                )
            else:
                if name in self.externals:
                    self.emit("CALL " + name, "ANDI 0")
                else:
                    self.emit("CALL fn_" + name)
            self.page = None
            if p.result:
                if direct_result:
                    self.decisions.append("direct result transfer")
                    return p.result, f["result"]
                tmp = self.scratch(len(f["result"]))
                self.move(tmp, f["result"])
                return p.result, tmp
            return None, ()
        if name in ("add_carry", "sub_borrow") and len(args) == 2:
            return self.decimal_flag(name == "sub_borrow", *args)
        if len(args) == 1 and (
            name == "decimal" or name in CASTS and self.hint(args[0]) == "decimal"
        ):
            return self.decimal_cast(name, args[0])
        if name in ("append", "length", "clear_string") and len(args) == (
            2 if name == "append" else 1
        ):
            return self.string_op(name, args)
        if name == "digit" and len(args) == 2:
            return "byte", self.digit(*args)
        if name in CASTS + BUILTINS:
            return self.intrinsic(name, args)
        arity = {
            "peek": 1,
            "poke": 2,
            "xchg": 1,
            "io": 1,
            "poll": 0,
        }
        if arity.get(name) != len(args):
            raise ValueError("unknown call or bad argument count " + name)
        if name == "poke":
            _, addr = self.value(args[0])
            addr = self.preserve(addr, args[1])
            _, v = self.value(args[1])
            if len(v) != 1:
                raise ValueError("poke needs byte")
            self.move((self.absolute(addr),), v)
            self.page = None
            return None, ()
        d = self.scratch()
        if name == "peek":
            _, addr = self.value(args[0])
            self.move(d, (self.absolute(addr),))
        elif name == "poll":
            self.boolean(d, lambda yes: self.emit("POLL", "BW2 " + yes))
        else:
            _, v = self.value(args[0])
            if len(v) != 1:
                raise ValueError("expected byte")
            self.emit(*self.load(v[0]), name.upper(), "ST " + d[0])
        return "bool" if name == "poll" else "byte", d
