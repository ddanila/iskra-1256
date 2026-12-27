"""FAST static frames, typed expression lowering and control flow."""

from collections import Counter
import operator
import re
from . import flow
from .numeric import Numeric, SIGNED, CASTS, BUILTINS, constant
from .aggregate import Aggregates
from .decimal_ops import DecimalOps
from .loops import tail_loop
from .syntax import parse, NAME
from .backend import Backend, cell, extend, literal, width
from .layout import Group, pack, size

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


def walk(node):
    if isinstance(node, (tuple, list)):
        yield node
        for child in node:
            yield from walk(child)


def returns(body):
    return any(
        s[0] == "return" or s[0] == "if" and returns(s[2]) and returns(s[3])
        for _, s in body
    )


class Compiler(Aggregates, DecimalOps, Numeric, Backend):
    def __init__(self, source, opt=2, kib=4, *, modules=None, generate=True):
        if opt == "s":
            if not generate:
                raise ValueError("size selection requires linked candidates")

            def cost(c):
                from .projects import check

                return sum(map(bool, c.kind)), flow.static_cost(
                    c.data, check(c.source)["starts"], c.paired(c.symbols)
                )

            best = flow.smallest(
                lambda level: Compiler(source, level, kib, modules=modules), cost
            )
            self.__dict__.update(best.__dict__)
            self.decisions.append(f"size selected O{self.opt}")
            return
        super().__init__(opt)
        self.decisions = []
        self.hidden = set()
        self.sqrt_trap = self.range_trap = False
        self.product_regs = ()
        self.shared_ops = set()
        self.rotated = None
        self.safe = opt == 2 and not re.search(r"\b(?:asm|peek|poke|page)\b", source)
        self.kib = kib
        self.globals, self.procs = parse(source)
        self.externals = modules or {}
        self.frames = {name: m.frame for name, m in self.externals.items()}
        for name, m in self.externals.items():
            if name in self.procs:
                raise ValueError("duplicate procedure " + name)
            self.procs[name] = m.signature
        self.bodies = {}
        self.active = set()
        self.pool = [cell(i) for i in [*range(32, 48), *range(24, 30), *range(48, 256)]]
        self.env = {"true": ("bool", (1,)), "false": ("bool", (0,))}
        self.array = 1
        reserved = {x for m in self.externals.values() for x in m.frame["used"]}
        self.free = [x for x in self.pool if x not in reserved]
        self.emit("ST A7")
        try:
            for line, s in self.globals:
                self.line = line
                if any(x and x[0] == "call" and x[1] in self.procs for x in walk(s)):
                    raise ValueError("procedure call before main")
                self.declare(s)
                self.free = self.free[self.high :]
                self.high = self.temp = 0
            self.global_env = self.env.copy()
            self.global_free = self.free[self.high :]
            start = self.groups
            if "main" not in self.procs:
                raise ValueError("missing main")
            self.compile_proc("main")
            live = set(self.frames)
            for name in self.procs:
                self.compile_proc(name)
            self.groups = start
            self.page = None
            self.emit("JMP fn_main")
            for name in reversed(self.bodies):
                if not opt or name in live:
                    self.groups.extend(self.bodies[name])
            self.emit("trap:", "JMP trap")
            if self.range_trap:
                self.emit("range_trap:", "JMP range_trap")
            if self.sqrt_trap:
                self.emit("sqrt_trap:", "JMP sqrt_trap")
            if opt == 2:
                self.optimize()
                if self.safe:
                    flow.optimize(self)
            if not generate:
                return
            try:
                self.source, self.data, self.kind, self.symbols, self.mapping = pack(
                    self.groups
                )
            except ValueError as exc:
                if opt != 2 or not any(
                    msg in str(exc)
                    for msg in ("exceeds 16 KiB", "exceeds page", "unstable page")
                ):
                    raise
                fallback = Compiler(source, 1, kib, modules=modules)
                self.__dict__.update(fallback.__dict__)
                self.decisions.append("layout fallback O1")
        except ValueError as exc:
            raise ValueError(f"line {self.line}: {exc}") from exc

    def paired(self, symbols):
        if self.rotated:
            return symbols[self.pair_start.upper()], symbols["DONE"]
        return 0, 0

    def locations(self, symbols):
        # Half-open instruction intervals override the static frame.
        ranges = (
            [
                dict(
                    names=sorted(self.hidden),
                    start=symbols["FN_MAIN"],
                    end=symbols["DONE"] + 1,
                    cells=None,
                )
            ]
            if self.hidden
            else []
        )
        if self.rotated:
            a, b, lo, hi = self.rotated
            v = self.frames["main"]["variables"]
            ranges.append(
                dict(
                    names=[a],
                    start=symbols[lo.upper()],
                    end=symbols[hi.upper()],
                    cells=v[b][1],
                )
            )
        return ranges

    def optimize(self):
        # A local jump to the following block needs no instruction. If
        # placement separates them, the page linker supplies a transfer.
        following = set()
        for g in reversed(self.groups):
            if g.ops and g.ops[-1].startswith("JMP ") and g.ops[-1][4:] in following:
                g.ops.pop()
            for op in reversed(g.ops):
                if op.endswith(":"):
                    following.add(op[:-1])
                else:
                    following.clear()
        # If all explicit PAGE instructions have one constant value and
        # there are no external effects, select it once on entry to main.
        main = self.bodies["main"]
        changes = [g for g in main if "PAGE" in g.ops]
        if (
            changes
            and len({tuple(g.ops) for g in changes}) == 1
            and len(changes[0].ops) == 2
            and changes[0].ops[0].startswith(("ADDK ", "ADDI "))
            and not any(op.startswith("CALL") for g in main for op in g.ops)
        ):
            setup = changes[0].ops
            for g in changes:
                g.ops = []
            self.groups.insert(
                self.groups.index(main[0]) + 1, Group(self.procs["main"].line, setup)
            )

    def declare(self, s, pointer=False):
        _, name, t, n, val = s
        if not re.fullmatch(NAME, name) or name in self.env:
            raise ValueError("invalid or duplicate name " + name)
        if t == "const":
            if (
                n is not None
                or val is None
                or any(x and x[0] in ("index", "call") for x in walk(val))
            ):
                raise ValueError("expected constant")
            typ, v = self.value(val)
            if not all(isinstance(x, int) for x in v):
                raise ValueError("constant required")
            self.env[name] = typ, v
        elif isinstance(n, tuple) or t == "string":
            if val is not None:
                raise ValueError("unexpected initializer")
            self.aggregate(name, t, n)
            if t == "string":
                self.string_op("clear_string", [name])
        elif n is not None:
            if t == "decimal" and 1 <= n <= 32 and val is None:
                if self.array >= 4 * self.kib:
                    raise ValueError("RAM exhausted")
                self.env[name] = "decimal_array", (self.array, n)
                self.array += 1
                return
            if t != "byte" or not 1 <= n <= 256 or val is not None:
                raise ValueError("expected byte array of 1..256 elements")
            if self.array >= 4 * self.kib:
                raise ValueError("RAM exhausted")
            self.env[name] = "array", (self.array, n)
            self.array += 1
        else:
            v = []
            for _ in range(width(t)):
                if not self.free:
                    raise ValueError("page zero exhausted")
                reg = next(
                    (x for x in self.free if pointer and x.startswith("A")),
                    self.free[0],
                )
                self.free.remove(reg)
                v.append(reg)
            self.env[name] = t, tuple(v)
            if val is not None:
                self.assign(name, val)

    def compile_proc(self, name):
        if name in self.frames:
            return
        if name in self.active:
            raise ValueError("recursive call to " + name)
        self.active.add(name)
        p = self.procs[name]
        self.line = p.line
        nodes = list(walk(p.body))
        calls = list(
            dict.fromkeys(
                x[1]
                for x in nodes
                if len(x) > 1 and x[0] == "call" and x[1] in self.procs
            )
        )
        if "main" in calls:
            raise ValueError("cannot call main")
        for child in calls:
            self.compile_proc(child)
        depth = max((self.frames[c]["depth"] + 1 for c in calls), default=0)
        if depth > 16:
            raise ValueError("call depth exceeds 16")
        self.line = p.line
        self.env = self.global_env.copy()
        self.free = [
            x
            for x in self.global_free
            if all(x not in self.frames[c]["used"] for c in calls)
        ]
        self.groups = []
        self.temp = self.high = 0
        self.mark("fn_" + name)
        self.product_regs = ()
        if (
            self.opt == 2
            and len(self.free) > 48
            and not self.free[8].startswith("[")
            and any(
                x and (x[0] == "*" or x[0] == "call" and x[1] == "mulwide")
                for x in nodes
            )
            and (
                "fixed" in [t for _, t in p.args]
                or any(
                    len(x) == 5 and x[0] == "decl" and x[2] == "fixed" for x in nodes
                )
            )
        ):
            self.product_regs = tuple(self.free[:9])
            self.free = self.free[9:]
        pointers = [
            x[2]
            for x in nodes
            if len(x) == 3 and x[0] == "index" and isinstance(x[2], str)
        ]
        for a, t in p.args:
            self.declare(("decl", a, t, None, None), a in pointers)
        decls = [x for x in nodes if len(x) == 5 and x[0] == "decl"]
        names = {s[1] for s in decls}
        for x in nodes:
            if (
                len(x) == 6
                and x[0] == "for"
                and x[1] not in self.env
                and x[1] not in names
            ):
                decls.append(("decl", x[1], "byte", None, None))
                names.add(x[1])
        freq = Counter(y for x in nodes for y in x if isinstance(y, str))
        if self.opt == 2:
            decls.sort(
                key=lambda x: 0 if x[2] == "const" or x[3] is not None else -freq[x[1]]
            )
        for s in decls:
            if s[2] == "const" or s[3] is not None:
                self.declare(s)
            else:
                self.declare((*s[:4], None), s[1] in pointers)
        self.proc = p
        self.result = ()
        if p.result:
            if not returns(p.body):
                raise ValueError("missing return in " + name)
            last = p.body[-1][1]
            if (
                self.safe
                and len([n for n in nodes if n and n[0] == "return"]) == 1
                and last[0] == "return"
                and isinstance(last[1], str)
                and last[1] not in self.global_env
                and self.lookup(last[1])[0] == p.result
                and isinstance(self.lookup(last[1])[1][0], str)
            ):
                self.result = self.lookup(last[1])[1]
                self.decisions.append("return coalescing")
            else:
                self.result = self.scratch(width(p.result))
                self.free = self.free[len(self.result) :]
        self.temp = self.high = 0
        # A shared kernel only lives for the duration of a call. Give it
        # a disjoint prefix of this frame and reuse it across call sites.
        self.kernels = {}
        self.shared_ops = set()
        if (
            self.opt == 2
            and len(self.free) >= 48
            and len(self.procs) < 16
            and any(t in SIGNED for t, _ in self.env.values())
        ):
            counts = Counter(x[0] for x in nodes if x and isinstance(x[0], str))
            self.shared_ops = {op for op in ("*", "/", "mod") if counts[op] > 1}
        self.kernel_base = 0
        if self.shared_ops:
            # Three 4-byte bindings, two magnitudes, wide result,
            # quotient, remainder and one bit counter.
            self.kernel_base = self.temp = self.high = 8 * 4 + 1
        self.exit = self.label()
        if not (self.safe and name == "main" and tail_loop(self, p.body)):
            self.block(p.body)
        self.line = p.line
        if self.groups[-1].ops == ["JMP " + self.exit]:
            self.groups.pop()
        if self.safe and p.body and p.body[-1][1][0] == "return":
            self.line = p.body[-1][0]
        self.mark(self.exit)
        self.emit(*(["done:", "JMP done"] if name == "main" else ["RET"]))
        if self.kernels:
            depth = max(1, depth)
            for _, _, _, _, code in self.kernels.values():
                self.groups.extend(code)
        self.shared_ops = set()
        self.frames[name] = dict(
            args=[self.env[a] for a, _ in p.args],
            result=self.result,
            resultType=p.result,
            used=sorted(set(self.pool) - set(self.free[self.high :])),
            depth=depth,
            variables=self.env,
            declarations={
                s[1]: n for n, s in [*self.globals, *p.body] if s[0] == "decl"
            },
        )
        self.bodies[name] = self.groups
        self.active.remove(name)

    def lookup(self, name):
        if name not in self.env:
            raise ValueError("unknown name " + name)
        return self.env[name]

    def address(self, e, reg="A6"):
        if isinstance(e, tuple) and e[0] == "index":
            t, v = self.lookup(e[1])
            if t == "matrix":
                return self.matrix_address(e)
            if len(e) != 3:
                raise ValueError("incorrect number of indices")
            if t == "string":
                return self.string_address(e)
            if t not in ("array", "page"):
                raise ValueError("expected array or page")
            _, idx = self.value(e[2])
            if (
                len(idx) > 1
                or isinstance(idx[0], int)
                and t == "array"
                and idx[0] >= v[1]
            ):
                raise ValueError("array index out of range")
            p = v[0]
        else:
            _, addr = self.value(e)
            return self.absolute(addr)
        return self.indirect(p, idx, reg)

    def absolute(self, addr):
        p = extend(addr, 2)[1]
        if isinstance(p, int) and p >= 4 * self.kib:
            raise ValueError("address outside installed RAM")
        return self.indirect(p, (addr[0],), "A6")

    def indirect(self, p, idx, reg):
        if isinstance(idx[0], str) and idx[0].startswith("A"):
            reg = idx[0]
        else:
            self.move((reg,), idx)
        self.select(p)
        return f"[{reg}]"

    def assign(self, lhs, rhs):
        if isinstance(lhs, str):
            t, d = self.lookup(lhs)
            if t in (
                "record",
                "matrix",
                "table",
                "string",
                "decimal_array",
                "array",
            ) or isinstance(d[0], int):
                raise ValueError("read-only " + lhs)
            self.value(rhs, (t, d))
        else:
            if lhs[0] != "index":
                raise ValueError("invalid destination")
            if self.lookup(lhs[1])[0] == "decimal_array":
                if len(lhs) != 3:
                    raise ValueError("incorrect number of indices")
                self.decimal_array(lhs, self.preserve(self.decimal_operand(rhs), lhs))
                return
            typ, v = self.value(rhs)
            if typ in SIGNED:
                raise ValueError("explicit conversion required for byte array")
            if len(v) > 1:
                raise ValueError("explicit narrowing required")
            v = self.preserve(v, lhs)
            self.move((self.address(lhs),), v)

    def preserve(self, v, expr):
        # A later call can mutate a global that the left operand names.
        if any(x and x[0] == "call" and x[1] in self.procs for x in walk(expr)):
            saved = self.scratch(len(v))
            self.move(saved, v)
            return saved
        return v

    def value(self, e, dest=None):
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
            self.move(d, v)
            return dest

        context = dest[0] if dest else None
        n = constant(e)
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
        if isinstance(e, str):
            t, v = self.lookup(e)
            if t in ("decimal_array", "record", "matrix", "table", "string"):
                raise ValueError("aggregate requires field or index")
            if t == "array":
                return finish("page", v[:1])
            return finish(t, v)
        op = e[0]
        if op == "call":
            return finish(*self.call(e, direct_result=self.safe and dest is not None))
        if op == "index":
            if len(e) != 3 and self.lookup(e[1])[0] != "matrix":
                raise ValueError("incorrect number of indices")
            if self.lookup(e[1])[0] == "table":
                return finish("byte", self.table_read(e))
            if self.lookup(e[1])[0] == "decimal_array":
                return finish("decimal", self.decimal_array(e))
            if context in SIGNED:
                raise ValueError("explicit conversion required from byte")
            src = self.address(e)
            d = self.scratch() if not dest else dest[1][:1]
            self.move(d, (src,))
            return finish("byte", d)
        if op in CMP:
            d = self.scratch()
            self.boolean(d, lambda target: self.branch(e, target, True))
            return finish("bool", d)
        operands = e[1:2] if op in ("shl", "shr") else e[1:]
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
            b = literal(1 if t == "bool" else 65535, len(a))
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
        if all(isinstance(x, int) for x in a + b) and (self.opt or not dest):
            x, y = [sum(n << (8 * i) for i, n in enumerate(v)) for v in (a, b)]
            return finish(t, literal(OPS[op](x, y), w))
        d = dest[1] if dest and self.opt else self.scratch(w)
        if op in ("+", "-"):
            self.addsub(d, a, b, op == "-")
        elif op == "*":
            self.product(d, a, b)
        elif op in ("/", "mod"):
            self.divide(d, a, b, op == "mod")
        elif op in ("shl", "shr"):
            self.shift(d, a, b, op == "shr")
        else:
            self.bitwise(op, d, a, b)
        return finish(t, d)

    def call(self, e, direct_result=False):
        _, name, *args = e
        if name in self.procs:
            f = self.frames[name]
            p = self.procs[name]
            if len(args) != len(f["args"]):
                raise ValueError("argument count for " + name)
            vals = []
            direct = self.safe and all(isinstance(a, (int, str)) for a in args)
            for a, (dt, _) in zip(args, f["args"]):
                if dt == "decimal":
                    t, v = dt, self.decimal_operand(a)
                elif dt in SIGNED:
                    t, v = dt, self.operand(a, dt)
                else:
                    t, v = self.value(a)
                    if t in SIGNED:
                        raise ValueError("explicit argument conversion required")
                if direct:
                    vals.append((t, v))
                    continue
                tmp = self.scratch(len(v))
                self.move(tmp, v)
                vals.append((t, tmp))
            if direct and args:
                self.decisions.append("direct argument transfer")
            for (t, v), (dt, d) in zip(vals, f["args"]):
                if len(v) > len(d) or dt == "bool" and t != "bool":
                    raise ValueError("argument type for " + name)
                self.move(d, v)
            body = self.bodies[name][1:-2] if name not in self.externals else []
            if (
                self.opt == 2
                and name not in self.externals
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
            index = args[1]
            if not isinstance(index, int) or not 0 <= index < 16:
                raise ValueError("digit index must be a constant in 0..15")
            value = self.decimal_operand(args[0])[index // 2]
            d = self.scratch()
            self.emit(
                *self.load(value),
                "ST A7",
                ("ADD.H" if index % 2 else "ADD.L") + " A7",
                "ST " + d[0],
            )
            return "byte", d
        if name == "q12" and len(args) == 1:
            t, v = self.value(args[0])
            if t != "long":
                raise ValueError("q12 requires a wide product")
            d = self.scratch(2)
            self.resize_bits(d, self.magnitude(v), -12)
            self.negate_if(d, v[-1])
            return "fixed", d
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
            self.move(d, (self.address(args[0]),))
        elif name == "poll":
            self.boolean(d, lambda yes: self.emit("POLL", "BW2 " + yes))
        else:
            _, v = self.value(args[0])
            if len(v) != 1:
                raise ValueError("expected byte")
            self.emit(*self.load(v[0]), name.upper(), "ST " + d[0])
        return "bool" if name == "poll" else "byte", d

    def branch(self, e, label, truth):
        if isinstance(e, tuple) and e[0] in CMP:
            if (
                self.opt == 2
                and e[0] == ">"
                and isinstance(e[2], str)
                and e[1] == ("+", e[2], 1)
            ):
                t, v = self.lookup(e[2])
                if t in ("byte", "word"):
                    self.compare("<>" if truth else "=", v, (255,) * len(v), label)
                    self.decisions.append("unsigned increment boundary")
                    return
            if any(self.hint(x) == "decimal" for x in e[1:]):
                a, b = self.decimal_pair(*e[1:])
                self.compare(e[0] if truth else CMP[e[0]], a, b, label)
                return
            typ = self.numeric_type(e[1:])
            if typ:
                a, b = self.pair(e[1], e[2], typ)
                self.signed_compare(e[0] if truth else CMP[e[0]], a, b, label)
                return
            _, a = self.value(e[1])
            a = self.preserve(a, e[2])
            _, b = self.value(e[2])
            self.compare(e[0] if truth else CMP[e[0]], a, b, label)
        else:
            _, v = self.value(e)
            self.compare("<>" if truth else "=", v, (0,), label)

    def block(self, body):
        base = self.temp
        for self.line, s in body:
            self.temp = base
            op = s[0]
            if op == "decl":
                if s[2] == "string":
                    self.string_op("clear_string", [s[1]])
                if s[2] != "const" and s[4] is not None:
                    self.assign(s[1], s[4])
            elif op == "set":
                self.assign(*s[1:])
            elif op == "do":
                self.call(s[1])
            elif op == "asm":
                ops = [op.strip().upper() for op in s[1].split("|")]
                if not all(
                    re.fullmatch(
                        r"(?:ADD|ST|SUB|ADDI|XORI|ANDI|ORI|ADDK|SUBK) (?:[AB][0-9A-F]|\$[0-9A-F]+|\d+)|IO|XCHG|POLL|PAGE|BCDADD|BCDSUB",
                        ins,
                    )
                    for ins in ops
                ):
                    raise ValueError("unsafe inline instruction")
                self.emit(*ops, "ST A7")
                self.page = None
            elif op == "return":
                if bool(self.proc.result) != (s[1] is not None):
                    raise ValueError("return type mismatch")
                if self.result:
                    self.value(s[1], (self.proc.result, self.result))
                self.emit("JMP " + self.exit)
                if self.opt:
                    break
            elif op == "for":
                self.counted(*s[1:])
            elif op == "while" and self.countdown(s[1], s[2]):
                continue
            else:
                start, end = self.label(), self.label()
                self.mark(start)
                if op != "repeat":
                    self.branch(s[1], end, False)
                if self.safe and op == "while" and self.entered(s[1], s[2]):
                    init, loop, *rest = s[2]
                    self.block([init])
                    self.line, inner = loop
                    inner_start = self.label()
                    self.mark(inner_start)
                    self.block(inner[2])
                    self.line = loop[0]
                    self.branch(inner[1], inner_start, True)
                    self.block(rest)
                    self.decisions.append("guarded loop entry")
                else:
                    self.block(s[2])
                if op == "while":
                    self.emit("JMP " + start)
                if op == "repeat":
                    self.branch(s[1], start, False)
                if s[3]:
                    last = self.label()
                    self.emit("JMP " + last)
                    self.mark(end)
                    self.block(s[3])
                    end = last
                self.mark(end)
        self.temp = base

    def entered(self, test, body):
        # The outer guard proves the first inner condition after initialization.
        if len(body) < 2:
            return False
        init, inner = body[0][1], body[1][1]
        if (
            init[0] != "decl"
            or init[2] != "byte"
            or not isinstance(init[4], int)
            or inner[0] != "while"
        ):
            return False
        cond = inner[1]
        return (
            isinstance(cond, tuple)
            and cond[:2] == ("<", init[1])
            and isinstance(cond[2], str)
            and cond[2] != init[1]
            and test == (">", cond[2], init[4])
        )

    def countdown(self, test, body):
        # Move the decrement to the test when the body cannot observe it.
        if (
            self.opt != 2
            or not body
            or not isinstance(test, tuple)
            or test[0] not in ("<>", ">")
            or test[2] != 0
        ):
            return False
        name = test[1]
        if not isinstance(name, str) or body[-1][1] != ("set", name, ("-", name, 1)):
            return False
        t, d = self.lookup(name)
        if t != "byte" or isinstance(d[0], int):
            return False
        if any(
            name in node or node and node[0] in ("asm", "call", "return")
            for node in walk(body[:-1])
        ):
            return False
        start, check = self.label(), self.label()
        self.emit("JMP " + check)
        self.mark(start)
        self.block(body[:-1])
        self.mark(check)
        self.emit("ADD " + d[0], "SUBK.ST 1", "BW2 " + start, "ST " + d[0])
        return True

    def counted(self, name, first, direction, last, body):
        t, d = self.lookup(name)
        if t != "byte" or isinstance(d[0], int):
            raise ValueError("for needs mutable byte")
        # Summation of a byte induction variable is order independent.
        # Reverse an ascending zero-based reduction and restore its last index.
        reverse = False
        if (
            self.opt == 2
            and direction == "to"
            and first == 0
            and isinstance(last, int)
            and len(body) == 1
        ):
            stmt = body[0][1]
            if (
                stmt[0] == "set"
                and isinstance(stmt[1], str)
                and stmt[1] != name
                and stmt[2] == ("+", stmt[1], name)
            ):
                reverse = True
                first, last, direction = last, first, "downto"
        self.assign(name, first)
        _, limit = self.value(last)
        if len(limit) != 1:
            raise ValueError("for limit must be byte")
        invariant = (
            self.safe
            and isinstance(last, str)
            and last != name
            and not any(
                x
                and (x[0] == "call" or x[0] in ("set", "for", "decl") and x[1] == last)
                for x in walk(body)
            )
        )
        if invariant:
            self.decisions.append("invariant loop bound")
        if not isinstance(limit[0], int) and not invariant:
            saved = self.scratch()
            self.move(saved, limit)
            limit = saved
        start, end = self.label(), self.label()
        down = direction == "downto"
        fast = self.opt == 2 and down and limit == (0,)
        if not fast:
            self.compare("<" if down else ">", d, limit, end)
        self.mark(start)
        pos = len(self.groups)
        self.block(body)
        # Hoist a single invariant page selection in a straight-line loop.
        inner = self.groups[pos:]
        if self.opt == 2 and not any(
            o.endswith(":") or o.startswith(("CALL", "JMP", "BW", "BNW"))
            for g in inner
            for o in g.ops
        ):
            pages = [i for i, g in enumerate(inner) if "PAGE" in g.ops]
            if len(pages) == 1:
                group = inner[pages[0]]
                source = group.ops[0]
                invariant = source.startswith(("ADDK ", "ADDI "))
                if source.startswith("ADD "):
                    # Only a page parameter with no assignments, raw writes
                    # or calls can safely move ahead of its first use.
                    for arg, typ in self.proc.args:
                        if typ == "page" and self.lookup(arg)[1] == (source[4:],):
                            invariant = not any(
                                node
                                and (
                                    node[0] in ("asm", "call")
                                    or node[0] == "set"
                                    and node[1] == arg
                                )
                                for node in walk(body)
                            )
                if len(group.ops) == 2 and group.ops[-1] == "PAGE" and invariant:
                    self.groups.pop(pos + pages[0])
                    self.groups.insert(pos - 1, group)
        if fast:
            self.emit("ADD " + d[0], "SUBK.ST 1", "BW2 " + start)
            self.move(d, (first if reverse else 0,))
        else:
            if (
                self.safe
                and not down
                and limit != (0,)
                and not any(
                    x
                    and (
                        x[0] == "call"
                        or x[0] in ("set", "for", "decl")
                        and x[1] == name
                    )
                    for x in walk(body)
                )
            ):
                self.emit(*self.difference(d[0], limit[0]), "BW2 " + end)
                self.decisions.append("induction carry exit")
            else:
                self.compare("=", d, limit, end)
            self.addsub(d, d, (1,), down)
            self.emit("JMP " + start)
        self.mark(end)
