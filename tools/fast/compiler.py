"""Coordinate FAST frame analysis, lowering, optimization and layout."""

import re
from dataclasses import replace
from functools import lru_cache
from . import flow, kernels, ordering, repeats, temporaries
from .meaning import Meaning
from .numeric import Numeric
from .aggregate import Aggregates
from .decimal_ops import DecimalOps
from .screen import Screen, put_in
from .syntax import parse, uncommented, walk
from .backend import Backend, cell
from .layout import Group, pack, size

from .semantics import Semantics
from .expressions import Expressions
from .statements import Statements


@lru_cache(maxsize=64)
def procedures(source):
    """What a segment defines, only to look at"""
    return tuple(parse(source)[1].values())


def declared(globals, procs):
    """The line and the name of each variable and procedure."""
    for line, s in globals:
        yield from ((line, x[1]) for x in walk(s) if x and x[0] == "decl")
    for name, p in procs.items():
        yield from ((p.line, x) for x in (name, *(a for a, _ in p.args)))
        yield from ((p.line, x[1]) for x in walk(p.body) if x and x[0] == "decl")


class Compiler(
    Semantics, Expressions, Statements, Aggregates, DecimalOps, Numeric, Backend
):
    def __init__(
        self,
        source,
        opt=2,
        kib=4,
        *,
        modules=None,
        generate=True,
        checked=False,
        origins=None,
        segment=0,
        siblings=(),
        card=False,
    ):
        """Segment number SEGMENT of a program gets the sources of all of them. CARD tells
        whether the program will stand on the UnHarvard card."""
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
        self.slow = set()
        self.shared_ops = set()
        self.rotated = None
        words = {
            word
            for line in source.splitlines()
            for word in re.findall(r"\w+", uncommented(line))
        }
        self.kib = kib
        self.globals, self.procs = parse(source)
        # Raw memory and assembly can see any cell at any time. A program may use the names
        # for procedures of its own.
        raw = {"asm", "peek", "poke"} - self.procs.keys()
        self.hides = opt == 2 and not words & raw
        self.safe = self.hides and not words & {"page", "restart"}
        marks = [i for i, (_, s) in enumerate(self.globals) if s == ("segment",)]
        if marks and not siblings:
            raise ValueError("segments need the unharvard target")
        # The next segment starts where this one leaves its variables.
        self.safe = self.safe and not marks
        screen = Screen({*self.procs, *(modules or {})}, card)
        for line, name in declared(self.globals, self.procs):
            if name in screen.constants:
                raise ValueError(f"line {line}: {name} is a constant of the language")
        for p in self.procs.values():
            screen.procedure(p)
        self.globals = put_in(self.globals, screen.constants) + screen.tables()
        shared = self.globals[: marks[0]] if marks else []
        own = self.globals[marks[0] + 1 :] if marks else self.globals
        self.globals = shared + own
        self.externals = modules or {}
        self.frames = {name: m.frame for name, m in self.externals.items()}
        for name, m in self.externals.items():
            if name in self.procs:
                raise ValueError("duplicate procedure " + name)
            self.procs[name] = m.signature
        self.inside = {}
        texts = [x for s in (source, *siblings) for x in s.splitlines()]
        if any(kernels.WIDE.search(uncommented(x)) for x in texts):
            self.inside = {name: m for name, (m, _) in kernels.routines().items()}
        for name, m in self.inside.items():
            self.frames[name] = m.frame
            self.procs[name] = replace(m.signature, name=name, common=True)
        self.bodies = {}
        # The file of each line, and of each global variable
        self.file_of = lambda line: (origins or {}).get(line, ("",))[0]
        self.homes = {s[1]: self.file_of(line) for line, s in self.globals}
        self.tables = {}
        # Those that go to procedures, in the order of their numbers
        self.choices = []
        self.copies = {}
        self.active = set()
        self.meaning = Meaning(self.procs, checked, not self.hides)
        self.pool = [cell(i) for i in [*range(32, 48), *range(24, 30), *range(48, 256)]]
        self.env = {"true": ("bool", (1,)), "false": ("bool", (0,))}
        self.outer = {}
        self.learn()
        self.array = 1
        self.table_high = None
        reserved = {x for m in self.externals.values() for x in m.frame["used"]}
        # Only procedures may share cells with what they call.
        shared_cells = {x for m in self.inside.values() for x in m.frame["used"]}
        self.free = [x for x in self.pool if x not in reserved | shared_cells]
        self.emit("ST A7")
        if marks:
            # Every segment must come to the same cells, whatever its own level is.
            everything = [p for text in siblings for p in procedures(text)]
            self.demote(shared, everything)
            self.demote(own, self.procs.values())
        elif opt == 2:
            self.demote(own, self.procs.values())
        try:
            self.common_env = self.common_names = None
            for i, (line, s) in enumerate(self.globals):
                if marks and i == len(shared):
                    self.common_env = self.env.copy()
                    self.common_names = dict(self.meaning.names)
                self.line = line
                if any(x and x[0] == "call" and x[1] in self.procs for x in walk(s)):
                    raise ValueError("procedure call before main")
                before = self.groups
                self.groups = before.copy()
                s = self.settled(s)
                self.declare(s)
                self.learn()
                if s[3] is not None and s[4] is not None:
                    self.begin(s)
                if segment and i < len(shared):
                    # The first segment has set it.
                    self.groups = before
                self.free = self.free[self.high :]
                self.high = self.temp = 0
            self.global_env = self.env.copy()
            self.global_names = dict(self.meaning.names)
            if marks and self.common_env is None:
                self.common_env = self.global_env
                self.common_names = self.global_names
            rest = (shared_cells - reserved).union(self.free[self.high :])
            self.global_free = [x for x in self.pool if x in rest]
            start = self.groups
            if "main" not in self.procs:
                raise ValueError("missing main")
            self.compile_proc("main")
            live = set(self.frames)
            for name in self.procs:
                self.compile_proc(name)
            if self.hides:
                temporaries.tidy(self)
                repeats.tidy(self)
            self.groups = start
            self.page = None
            self.emit("JMP fn_main")
            names = [x for x in reversed(self.bodies) if not opt or x in live]
            if opt == 2:
                used = sum(size(op) for g in start for op in g.ops)
                names = ordering.arrange(names, self.bodies, used)
            for name in names:
                self.groups.extend(self.bodies[name])
            for name in kernels.needed(self.groups):
                self.groups.extend(kernels.body(name, self.procs["main"].line))
            self.table_routines()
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

    # The procedure whose result is that of the program
    ending = "main"

    def label_at(self, symbols, name):
        return symbols.get(name.upper())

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
        # A jump to RET is one.
        ends, ahead = set(), None
        for g in reversed(self.groups):
            for op in reversed(g.ops):
                if op.endswith(":"):
                    if ahead == "RET":
                        ends.add(op[:-1])
                else:
                    ahead = op
        for g in self.groups:
            if g.ops and g.ops[-1].startswith("JMP ") and g.ops[-1][4:] in ends:
                g.ops[-1] = "RET"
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
