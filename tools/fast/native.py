"""What native programs share with common ones: parts of texts, tape and fractions.

A line that has any of these goes through the parser and the writer of common programs.
All other lines stay as they are.
"""

import re

from .common import Native
from .grammar import FUNCTIONS, LEX, Parser, Symbol, require
from .library import Library, used
from .modules import imported
from .syntax import logical_lines, small, uncommented

# How the common language sees the types of native variables.
KINDS = {"bool": "byte", "page": "byte", "sbyte": "integer"}
KINDS |= {kind: kind for kind in ("byte", "word", "integer", "fraction")}
DECLARED = re.compile(
    r"(byte|word|integer|bool|page|sbyte|fraction|string|long|fixed|decimal) "
    r"(\w+)(\[[^\]]+\])?"
)
RECORD = re.compile(r"record (\w+) ?(\[[^\]]+\])? ?\((.+)\)")
PROCEDURE = re.compile(r"(?:export )?proc (\w+) ?(?:\((.*)\))?(?: ?: ?(\w+))?")
OPENS = ("if", "for", "while", "repeat", "proc")


class Lines(Parser):
    """Read single lines of a native program. All its names are known before."""

    def __init__(self, text):
        super().__init__()
        self.rows = list(logical_lines(text))
        # The local names of each procedure by its line, and the others before each
        # segment and in it
        self.homes, self.parts = {}, [self.names]
        # What procedures and conversions give
        self.results = dict(KINDS)
        # Variables and strings that take an index though they are no arrays here.
        self.pages = set()
        depth = 0
        for number, row in self.rows:
            self.line = number
            words = row.split(" ")
            if row == "segment":
                self.next_segment()
            elif m := PROCEDURE.match(row):
                self.proc = self.names[m[1]] = Symbol(m[1], "proc")
                self.scope = self.homes[number] = {}
                self.results[m[1]] = KINDS.get(m[3], m[3])
                for part in (m[2] or "").split(","):
                    name, _, kind = map(str.strip, part.partition(":"))
                    if name:
                        self.know(name, kind or "word")
            elif m := RECORD.match(row):
                self.know(m[1], "record", m[2])
                for part in m[3].split(","):
                    field, _, kind = map(str.strip, part.partition(":"))
                    self.know(f"{m[1]}.{field}", kind, m[2])
            elif m := DECLARED.match(row):
                self.know(m[2], m[1], m[3])
            elif m := re.match(r"for (\w+) ?=", row):
                if not (self.scope.get(m[1]) or self.names.get(m[1])):
                    self.know(m[1], "word")
            elif m := re.match(r"(const|table) \w+(?!\w* ?:)", row):
                self.ts = LEX.findall(row)
                try:
                    self.statement()
                except ValueError:
                    # A constant of another type, which these lines cannot use.
                    continue
            depth += words[0] in OPENS
            depth -= words[0] in ("end", "until")
            if not depth:
                self.leave_procedure()
        self.lines = []
        numbers = {"fixed", "decimal"} & {
            word for _, row in self.rows for word in re.findall(r"\w+", row)
        }
        # In a program with other numbers with a point these have their own meaning.
        self.points = not numbers

    def know(self, name, kind, size=""):
        table = self.scope if self.proc else self.names
        paged = kind in ("page", "string")
        kind = KINDS.get(kind, kind)
        elements = 0
        if size:
            self.ts = LEX.findall(size[1:-1])
            kind += "s"
            elements = self.constant()
        symbol = table[name] = Symbol(name, kind, self.proc, elements)
        self.symbols.append(symbol)
        if paged:
            self.pages.add(symbol)

    def next_segment(self):
        self.names = {**self.parts[0]}
        self.parts.append(self.names)

    def enter(self, line, name):
        """Go on inside a procedure."""
        self.proc, self.scope = self.names[name], self.homes[line]

    def leave_procedure(self):
        self.proc, self.scope = None, {}

    def needs(self, row):
        """Whether a line has something that only these parts of the compiler know."""
        ts = LEX.findall(row)
        if ts[0] in ("save", "load", "rewind", "fraction"):
            return len(ts) == 1 or ts[1][0] == '"' or ts[0] == "fraction"
        depth, cut, ends = 0, False, ([], [","])
        for i, t in enumerate(ts):
            following = ts[i + 1 : i + 2]
            if t == "[":
                depth, cut = depth + 1, False
            elif t == ":" and depth:
                cut = True
            elif t == "]":
                depth -= 1
                # PUT and INPUT take a part themselves.
                if cut and (ts[0] not in ("put", "input") or following not in ends):
                    return True
                cut = False
            elif t == "number" and following == ["("] and t not in self.names:
                return True
            elif self.points and (
                self.pointed(t)
                or t in FUNCTIONS
                and following == ["("]
                and t not in self.names
            ):
                return True
            elif symbol := self.scope.get(t) or self.names.get(t):
                if symbol.kind.startswith("fraction"):
                    return True
            elif self.points and self.constants.get(t, "?")[0] == "real":
                return True
        return False

    def read(self, number, row):
        """The line as the common parser reads it."""
        self.line, self.lines = number, []
        self.ts = LEX.findall(row)
        self.blocks = [{"else": "if", "until": "repeat"}.get(self.ts[0], "for")]
        self.blocks = self.blocks[: self.proc is not None]
        self.statement()
        require(not self.ts, "unexpected " + " ".join(self.ts))
        return self.lines[0]

    # What native programs may have in such a line besides

    def new_name(self):
        return self.take()

    def do_fraction(self):
        super().do_fraction()
        # LINE with a name writes this behind every array. Fractions are 0 anyway.
        if self.accept("="):
            require(self.accept("0"), "an array of fractions begins with 0")

    def declare(self, s, kind, local=None, **more):
        table = self.scope if self.proc else self.names
        if s not in table:
            return super().declare(s, kind, local, **more)
        return table[s]

    def lookup(self, s, *kinds):
        """A native program may use the words of some statements as names."""
        symbol = self.scope.get(s) or self.names.get(s)
        require(symbol, f"undeclared {s}")
        require(symbol.kind in kinds, f"{s} is a {symbol.kind}")
        return symbol

    def slice(self, limit=255):
        part = super().slice(limit)
        if part:
            require(not part[1].owner, f"{part[1].name} belongs outside procedures")
        return part

    def reference(self, s):
        if self.peek() == "(" and s not in self.scope:
            require(s in self.results, f"no procedure {s}")
            return "call", s, self.results[s], *self.arguments()
        symbol = self.scope.get(s) or self.names.get(s)
        if symbol and symbol.kind in ("record", "records"):
            return self.field(s)
        if symbol in self.pages and self.accept("["):
            index = self.expression()
            self.take("]")
            return "item", symbol, index
        return super().reference(s)

    def field(self, s):
        """A field of a record, or of one in an array."""
        at = []
        if self.accept("["):
            at = [self.expression()]
            self.take("]")
        self.take(".")
        name = f"{s}.{self.take()}"
        symbol = self.scope.get(name) or self.names.get(name)
        require(symbol, f"undeclared {name}")
        return "item" if at else "name", symbol, *at

    def arguments(self):
        self.take("(")
        args = []
        while not self.accept(")"):
            if args:
                self.take(",")
            args.append(self.expression())
        return args

    def call(self, s):
        self.emit("call", s, tuple(self.arguments()))

    def do_bool(self):
        self.do_word("byte")

    do_page = do_bool

    def do_sbyte(self):
        self.do_word("integer")

    def do_return(self):
        self.emit("give", self.whole())

    def do_for(self):
        counter = self.scalar()
        self.take("=")
        start = self.whole()
        way = self.take()
        require(way in ("to", "downto"), "expected to")
        self.emit("count", counter, start, way, self.whole())


class Mixed(Native):
    """Write those lines as others that the native compiler knows."""

    mark = "_"

    def __init__(self, parser, library):
        parser.lines = []
        super().__init__(parser)
        self.parser = parser
        self.library = library
        self.helpers = [{}]

    def name(self, symbol):
        return symbol.name

    def use(self, name):
        return "_" + super().use(name)

    def helper(self, name, source):
        """The common part of a program sees no array of a segment, so each part keeps
        its own procedures."""
        if name not in self.helpers[0]:
            self.helpers[-1].setdefault(name, self.library.private(source))
        return name

    def text(self, e):
        if e[0] == "call":
            return f"{e[1]}({', '.join(map(self.text, e[3:]))})"
        if e[0] == "item" and "." in e[1].name:
            name, field = e[1].name.split(".")
            return f"{name}[{self.text(e[2])}].{field}"
        return super().text(e)

    def do_declare(self, symbol, e, depth):
        if symbol in self.homes:
            if e:
                self.store(("name", symbol), e)
            return
        self.add(f"{self.kind} {symbol.name}" + (f" = {self.text(e)}" if e else ""))

    def do_array(self, symbol):
        """Only fractions come here. Their pages begin with zeros."""

    def do_give(self, e):
        self.add("return " + self.text(e))

    def do_count(self, counter, start, way, limit):
        first, last = self.text(start), self.text(limit)
        self.add(f"for {counter.name} = {first} {way} {last}")

    def do_call(self, name, args):
        self.add(f"{name}({', '.join(map(self.text, args))})")

    def rows(self, text):
        """All lines of the program with their numbers, or nothing if none changes."""
        parser = self.parser
        kept = dict(enumerate(text.splitlines(), 1))
        numbers = [n for n, _ in parser.rows]
        # A statement goes on behind a comma at the end of a line.
        ends = dict(zip(numbers, [*numbers[1:], len(kept) + 1]))
        changed, first, depth, begun = {}, [], 0, None
        parts = iter(parser.parts)
        parser.names = next(parts)
        for n, row in parser.rows:
            word = row.split(" ")[0]
            if row == "segment":
                parser.names = next(parts)
                self.helpers.append({})
            elif m := PROCEDURE.match(row):
                parser.enter(n, m[1])
                if m[1] == "main" and begun is None:
                    begun = n
            elif word == "const" and parser.needs(row):
                # Its value stands wherever the name is used.
                changed[n] = []
            elif parser.needs(row):
                self.body, self.line, self.kind = [], n, word
                try:
                    line = parser.read(n, row)
                    getattr(self, "do_" + line.op)(*line.args)
                except ValueError as exc:
                    raise ValueError(f"line {n}: {exc}") from exc
                if parser.proc:
                    changed[n] = self.body
                else:
                    # MAIN gives the first value to a fraction that all may use.
                    changed[n] = []
                    first += self.body
            depth += word in OPENS
            depth -= word in ("end", "until")
            if not depth:
                parser.leave_procedure()
        if not changed:
            return None
        result = []
        for page in range(len(self.pages)):
            result.append((f"byte _fractions{page}[256]", 0))
        result += [(f'table {t} = "{text}"', 0) for text, t in self.texts.items()]
        helpers = [
            [(x, 0) for text in part.values() for x in text.splitlines()]
            for part in self.helpers
        ]
        for n, line in kept.items():
            if uncommented(line).strip() == "segment":
                result += helpers.pop(0)
            if n not in changed:
                result.append((line, n))
                if n == begun:
                    for page in range(len(self.pages)):
                        i = self.fresh_name("i")
                        result += [
                            (f"for {i} = 0 to 255", n),
                            (f"_fractions{page}[{i}] = 0", n),
                            ("end", n),
                        ]
                    result += first
                continue
            result += changed[n]
            for more in range(n + 1, ends[n]):
                # Comments between two lines may go, and so do continued lines.
                kept[more] = ""
        return result + helpers.pop(0)


def first_segment(rows):
    """Where the part of a program ends that belongs to all of its segments."""
    found = (i for i, (s, _) in enumerate(rows) if uncommented(s).strip() == "segment")
    return next(found, len(rows))


def with_library(rows, names, library):
    """Add what a program needs to its lines and the numbers that these had."""
    head, procs, files = library.give(names)
    end = first_segment(rows)
    rows = [
        *((text, 0) for text in head),
        *rows[:end],
        *((text, 0) for text in procs),
        *rows[end:],
    ]
    origins = {i: line for i, (_, line) in enumerate(rows, 1)}
    return "\n".join(text for text, _ in rows) + "\n", origins, files


def is_common(entry, text):
    """Whether a file holds a common program and no native one."""
    return entry.endswith(".fi") or not re.search(
        r"(?m)^\s*(?:proc\s+main\b|import\s+|extern\s+|segment\s*(?://|$))", text
    )


def prepare(spec, libraries):
    """Translate a common program, and give any program what its statements need."""
    entry = spec["entry"]
    if not entry.endswith((".fast", ".fi")) or entry not in spec["files"]:
        return spec
    # Other FAST files may be texts for the cassette, which stay as they are.
    try:
        own = imported(entry, spec["files"])
    except ValueError:
        # The linker names what is wrong with the imports.
        return spec
    files = {
        name: small(text) if name in own else text
        for name, text in spec["files"].items()
    }
    spec = dict(spec, files=files)
    text = files[entry]
    library = Library(libraries)
    if is_common(entry, text):
        try:
            program = Parser(spec.get("strict", True)).parse(text)
            rows, names, known = Native(program).source(library)
        except ValueError as exc:
            raise ValueError(f"{entry}:" + re.sub("^line ", "", str(exc))) from exc
        spec = dict(spec, checked=True)
    else:
        known = {}
        try:
            rows = Mixed(Lines(text), library).rows(text)
        except ValueError as exc:
            raise ValueError(f"{entry}:" + re.sub("^line ", "", str(exc))) from exc
        names = set()
        if rows:
            # Only what the pass has written calls the library by its private names.
            called = {x[1:] for line, _ in rows for x in re.findall(r"\b_\w+", line)}
            names = called & library.rows.keys()
        else:
            rows = [(line, i) for i, line in enumerate(text.splitlines(), 1)]
        others = [line for f in own if f != entry for line in files[f].splitlines()]
        names |= used(map(uncommented, [*(line for line, _ in rows), *others]))
        if not names:
            return spec
    code, origins, more = with_library(rows, names, library)
    return dict(
        spec, files={**more, **files, entry: code}, _written=(text, origins, known)
    )
