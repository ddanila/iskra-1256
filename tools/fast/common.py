"""Turn a common program into native source or into lines for the keyboard."""

import re

from .grammar import (
    FUNCTIONS,
    PLAIN,
    PREC,
    RESERVED,
    SCALARS,
    Parser,
    Symbol,
    contains,
    fraction,
    fraction_text,
    signed,
    with_sign,
)
from .library import Library, used
from .modules import imported
from .syntax import small, uncommented

# The routine of an operator for fractions, and what fr_compare takes.
FRACTION_OPS = {"+": "add", "-": "sub", "*": "mul", "/": "div", "^": "pow"}
FRACTION_OPS |= {"and": "and", "or": "or"}
COMPARE = {"==": 0, "<": 1, ">": 2, "!=": 128, ">=": 129, "<=": 130}


# Procedures for one array each. A is its name and B that of a second one.
PART = """proc char_A(at: word, left: byte): byte
    if left == 0
        return 32
    end
    return A[at]
end"""
LAST = """    if left != 0
        byte last = A[at + left - 1]
    end
"""
PARSE = (
    """proc parse_A(at: word, left: byte): word
"""
    + LAST
    + """    byte c = char_A(at, left)
    while c == 32
        if left == 0
            refuse()
        end
        at += 1
        left -= 1
        c = char_A(at, left)
    end
    byte minus = 0
    if c == 45
        minus = 1
        at += 1
        left -= 1
        c = char_A(at, left)
    end
    word n = 0
    repeat
        if c < 48 or c > 57
            refuse()
        end
        n = tenfold(n, c - 48)
        at += 1
        left -= 1
        c = char_A(at, left)
    until c == 32
    while left != 0
        if char_A(at, left) != 32
            refuse()
        end
        at += 1
        left -= 1
    end
    return with_minus(n, minus)
end"""
)
PARSE_FRACTION = (
    """proc fraction_A(at: word, left: byte)
"""
    + LAST
    + """    byte c = char_A(at, left)
    while c == 32
        if left == 0
            refuse()
        end
        at += 1
        left -= 1
        c = char_A(at, left)
    end
    byte minus = 0
    if c == 45
        minus = 1
        at += 1
        left -= 1
        c = char_A(at, left)
    end
    fr_blank()
    repeat
        take_figure(c)
        at += 1
        left -= 1
        c = char_A(at, left)
    until c == 32
    while left != 0
        if char_A(at, left) != 32
            refuse()
        end
        at += 1
        left -= 1
    end
    end_figures(minus)
end"""
)
TELL_FRACTION = (
    """proc digits_A(at: word, left: byte)
"""
    + LAST
    + """    fr_page()
    byte size = fr_format(255)
    if size > left
        refuse()
    end
    while left > size
        A[at] = 32
        at += 1
        left -= 1
    end
    while left != 0
        A[at] = fr_letter()
        at += 1
        left -= 1
    end
end"""
)
TELL = (
    """proc tell_A(at: word, left: byte, n: word, minus: byte)
"""
    + LAST
    + """    if minus != 0
        if n < 32768
            minus = 0
        else
            n = -n
        end
    end
    at += left
    byte c = 48
    while c != 32 or left != 0
        if c != 32 and left == 0
            refuse()
        end
        if c == 48
            c = 48 + n mod 10
            n = n / 10
        end
        at -= 1
        left -= 1
        A[at] = c
        if n != 0
            c = 48
        else if minus != 0
            c = 45
            minus = 0
        else
            c = 32
        end
    end
end"""
)
SAME = (
    """proc same_A_B(at: word, left: byte, other: word, size: byte): word
"""
    + LAST
    + "TOUCH"
    + """    while left != 0 or size != 0
        if char_A(at, left) != char_B(other, size)
            return 0
        end
        at += 1
        other += 1
        if left != 0
            left -= 1
        end
        if size != 0
            size -= 1
        end
    end
    return 1
end"""
)
# The format is that of tools/interactive/rom/tape.py.
SAVE = """proc save_A(at: word, size: word)
    byte last = A[at + size - 1]
    tape_head[3] = 0
    tape_head[4] = size
    tape_head[5] = size shr 8
    tape_head[6] = 0
    tape_head[7] = 0
    word next = at
    word left = size
    for zone = 25 to 38
        byte sum = 0
        for i = 0 to 255
            if left != 0
                sum += A[next]
                next += 1
                left -= 1
            end
        end
        tape_head[zone] = sum
    end
    tape_start()
    while size != 0
        byte command = 8
        for i = 0 to 255
            byte value = 0
            if size != 0
                value = A[at]
                at += 1
                size -= 1
            end
            tape_record(value, command)
            command = 9
        end
        tape_rest(40)
    end
    tape_move(0)
end"""
LOAD = """proc load_A(at: word, size: word)
    byte last = A[at + size - 1]
    word left = tape_head[4] + tape_head[5] * 256
    if left > size
        tape_fail()
    end
    byte zone = 25
    while left != 0
        tape_next()
        byte sum = 0
        for i = 0 to 255
            word got = tape_get()
            if got > 255
                tape_fail()
            end
            sum += got
            if left != 0
                A[at] = got
                at += 1
                left -= 1
            end
        end
        if sum != tape_head[zone]
            tape_fail()
        end
        zone += 1
    end
    tape_move(0)
end"""
FIND = """proc find_T()
    byte state = tape_ready()
    tape_move(12)
    byte found = 0
    while found == 0
        found = tape_header()
        CHECK
    end
end"""
SAME_NAME = """if tape_head[8] != LENGTH
            found = 0
        end
        for i = 0 to LAST
            if tape_head[9 + i] != T[i]
                found = 0
            end
        end"""
COPY_NAME = """for i = 0 to LAST
        tape_head[9 + i] = T[i]
    end"""
TITLE = """proc title_T()
    for i = 9 to 24
        tape_head[i] = 0
    end
    tape_head[8] = LENGTH
    CHECK
end"""


class Text:
    """Write expressions back as source."""

    def text(self, e):
        op, *args = e
        if op == "number":
            n = with_sign(args[0])
            if not args[1:]:
                return str(args[0])
            return str(n) if n < 0 else f"integer({n})"
        if op == "real":
            return fraction_text(args[0])
        if op in ("signed", "cut", "fraction"):
            return self.text(args[0])
        if op in ("abs", "int", *FUNCTIONS):
            return f"{'integer' if op == 'int' else op}({self.text(args[0])})"
        if op == "parse":
            return f"number({self.part(args[0])})"
        if op == "same":
            compare, part, other = args
            other = f'"{other[1]}"' if other[0] == "text" else self.part(other)
            return f"{self.part(part)} {compare} {other}"
        if op == "name":
            return self.name(args[0])
        if op == "item":
            return f"{self.name(args[0])}[{self.text(args[1])}]"
        if op == "paren":
            return f"({self.text(args[0])})"
        if op in ("random", "device"):
            return f"{op}({', '.join(map(self.text, args))})"
        if op == "neg":
            return "-" + self.text(args[0])
        if op == "not":
            return "not " + self.text(args[0])
        return f"{self.text(args[0])} {PLAIN.get(op, op)} {self.text(args[1])}"

    def part(self, part):
        _, symbol, start, count = part
        return f"{self.name(symbol)}[{self.text(start)} : {self.text(count)}]"


class Native(Text):
    """Write native FAST. Both have the same rules, so only the names change.

    What native FAST lacks becomes calls: fractions, data on tape, parts of texts.
    """

    def __init__(self, program):
        self.program = program
        self.fresh = fresh(program.lines, True)
        self.used = set()
        self.extra = {}
        self.texts = {}
        self.names = {}
        self.temporary = 0
        self.placed = set()
        # Fractions share pages, and none crosses the end of one.
        self.pages = []
        self.slots = {}
        self.homes = {}
        self.formulas = {}
        kept = [s for s in program.symbols if s.kind.startswith("fraction")]
        for symbol in sorted(kept, key=lambda s: -s.size):
            self.homes[symbol] = self.home(5 * (symbol.size or 1))

    def use(self, name):
        self.used.add(name)
        return name

    def name(self, symbol):
        """A prefix keeps a variable apart from the helpers."""
        parts = [symbol.name.replace("_", "_u")]
        if symbol.owner:
            parts.insert(0, symbol.owner.name.replace("_", "_u"))
        text = "fi_" + "_p".join(parts)
        self.names[text] = ".".join(
            [*([symbol.owner.name] if symbol.owner else []), symbol.name]
        )
        return text

    # Expressions

    def text(self, e):
        op, *args = e
        if op == "real":
            raise ValueError("a fraction in an expression of whole numbers")
        if op == "cut":
            return self.formula(args[0], True)
        if op == "parse":
            return f"{self.array('parse', PARSE, args[0][1])}({self.span(args[0])})"
        if op == "same":
            return self.same(*args)
        if op in PLAIN and not signed(e):
            # The sign comes from a part of the statement that stands elsewhere.
            a, b = map(self.text, args)
            return f"integer({a}) {PLAIN[op]} {b}"
        return super().text(e)

    # Fractions. A procedure works out each expression. Its whole parts, which may
    # read any variable, are parameters.

    def home(self, size):
        """A free place for fractions: the name of a page and the first byte."""
        fits = (i for i, used in enumerate(self.pages) if used + size <= 256)
        i = next(fits, len(self.pages))
        self.pages += [0] * (i == len(self.pages))
        used = self.pages[i]
        self.pages[i] += size
        return f"fractions{i}", used

    def slot(self, n):
        """A place for a part of an expression."""
        if n not in self.slots:
            self.slots[n] = self.home(5)
        return "{}, {}".format(*self.slots[n])

    def call(self, name, *args):
        self.add(f"{self.use(name)}({', '.join(map(str, args))})")

    def spot(self, target):
        """The page and byte of a fraction, as source."""
        page, base = self.homes[target[1]]
        if target[0] == "name":
            return page, str(base)
        size, index = target[1].size, target[2]
        if index[0] == "number":
            return page, str(base + 5 * index[1])
        return page, f"{self.use('element')}({base}, {size}, {self.text(index)})"

    def formula(self, e, whole=False):
        """A call that leaves the value of a fractional expression in F."""
        rows, args = [], []

        def given(text, kind="word"):
            args.append((kind, text))
            return f"p{len(args)}"

        def direct(e):
            """How to load an operand that needs no calculation."""
            while e[0] == "paren":
                e = e[1]
            if e[0] == "real":
                return ("value", "other"), ", ".join(map(str, e[1]))
            if e[0] == "number":
                n = with_sign(e[1]) if e[2:] else e[1]
                top, *digits = fraction(f"{abs(n)}.")
                top |= 128 if n < 0 else 0
                return ("value", "other"), ", ".join(map(str, (top, *digits)))
            if e[0] in ("name", "item") and e[1] in self.homes:
                page, at = self.spot(e)
                return ("load", "second"), f"{page}, " + (
                    at if at.isdigit() else given(at, "byte")
                )
            return None

        def work(e, depth):
            op, *parts = e
            if op == "paren":
                return work(parts[0], depth)
            if place := direct(e):
                return rows.append(f"fr_{place[0][0]}({place[1]})")
            if op in PREC:
                a, b = parts
                work(a, depth)
                if place := direct(b):
                    rows.append(f"fr_{place[0][1]}({place[1]})")
                else:
                    rows.append(f"fr_keep({self.slot(depth)})")
                    work(b, depth + 1)
                    rows.append("fr_part()")
                    rows.append(f"fr_load({self.slot(depth)})")
                if op in COMPARE:
                    return rows.append(f"fr_compare({COMPARE[op]})")
                return rows.append(f"fr_{FRACTION_OPS[op]}()")
            if op in ("neg", "not", "abs", *FUNCTIONS):
                work(parts[0], depth)
                return rows.append(f"fr_{'negate' if op == 'neg' else op}()")
            if op == "parse":
                _, symbol, start, count = parts[0]
                name = self.array("fraction", PARSE_FRACTION, symbol)
                first = given(self.text(start))
                return rows.append(
                    f"{name}({first}, {given(self.text(count), 'byte')})"
                )
            kind = "signed" if signed(e) else "from"
            rows.append(f"fr_{kind}({given(self.text(e))})")

        work(e, 0)
        body = ["fr_begin()", *rows]
        if whole:
            body += ["word n = fr_whole()", "settle()", "return n"]
        else:
            body.append("settle()")
        params = ", ".join(f"p{i}: {kind}" for i, (kind, _) in enumerate(args, 1))
        key = params, tuple(body)
        name = self.formulas.setdefault(key, f"formula{len(self.formulas) + 1}")
        head = f"proc {name}({params})" + (": word" if whole else "")
        self.helper(name, "\n".join([head, *body, "end"]))
        return f"{name}({', '.join(text for _, text in args)})"

    def span(self, part):
        return f"{self.text(part[2])}, {self.text(part[3])}"

    def helper(self, name, source):
        """Keep a procedure that belongs to an array, and what it calls."""
        if name not in self.extra:
            self.extra[name] = source
        return name

    def array(self, name, source, symbol):
        array = self.name(symbol)
        self.char(array)
        source = re.sub(r"\bA\b", array, source).replace("_A(", f"_{array}(")
        return self.helper(f"{name}_{array}", source)

    def char(self, array):
        source = re.sub(r"\bA\b", array, PART).replace("_A(", f"_{array}(")
        self.helper(f"char_{array}", source)

    def same(self, op, part, other):
        touch = ""
        if other[0] == "text":
            text = other[1] or " "
            b = self.texts.setdefault(text, f"text{len(self.texts)}")
            self.char(b)
            second = f"0, {len(other[1])}"
        else:
            b = self.name(other[1])
            self.char(b)
            touch = LAST.replace("A[", f"{b}[").replace("last", "end_")
            touch = touch.replace("left", "size").replace("at +", "other +")
            second = self.span(other)
        a = self.name(part[1])
        self.char(a)
        name = f"same_{a}__{b}"
        source = SAME.replace("TOUCH", touch).replace("same_A_B", name)
        source = source.replace("char_A", "char_" + a).replace("char_B", "char_" + b)
        self.helper(name, re.sub(r"\bA\b", a, source))
        text = f"{name}({self.span(part)}, {second})"
        return text if op == "==" else f"({text} == 0)"

    # Statements

    def add(self, text):
        self.body.append((text, self.line))

    def fresh_name(self, prefix):
        self.temporary += 1
        return prefix + str(self.temporary)

    def store(self, target, e):
        if target[1] in self.homes:
            page, at = self.fixed(target)
            self.add(self.formula(e[1]))
            return self.call("fr_keep", page, at)
        self.add(f"{self.text(target)} = {self.text(e)}")

    def fixed(self, target):
        """The place of a fraction, before the value is worked out."""
        page, at = self.spot(target)
        if not at.isdigit():
            name = self.fresh_name("at")
            self.add(f"byte {name} = {at}")
            at = name
        return page, at

    def do_let(self, target, e):
        self.store(target, e)

    def do_copy(self, symbol, start, text):
        self.add(f'{self.name(symbol)}[{self.text(start)}] = "{text}"')

    def do_tell(self, symbol, start, count, e):
        if e[0] == "fraction":
            at, left = self.fresh_name("at"), self.fresh_name("left")
            self.add(f"word {at} = {self.text(start)}")
            self.add(f"byte {left} = {self.text(count)}")
            self.add(self.formula(e[1]))
            name = self.array("digits", TELL_FRACTION, symbol)
            return self.add(f"{name}({at}, {left})")
        name = self.array("tell", TELL, symbol)
        span = self.span(("slice", symbol, start, count))
        minus = int(e[0] == "signed")
        self.add(f"{name}({span}, {self.text(e)}, {minus})")

    def do_update(self, op, target, e):
        if target[1] in self.homes:
            page, at = self.fixed(target)
            self.add(self.formula(e[1]))
            self.call("fr_part")
            self.call("fr_load", page, at)
            self.call("fr_" + FRACTION_OPS[op])
            self.call("settle")
            return self.call("fr_keep", page, at)
        if target[0] == "item" and any(
            contains(target[2], op) for op in ("random", "device")
        ):
            raise ValueError("an index in an update that changes when it is read")
        self.add(f"{self.text(target)} {PLAIN.get(op, op)}= {self.text(e)}")

    def do_declare(self, symbol, e, depth):
        """Give a variable its cells here if nothing can read it before."""
        if self.local(symbol) and (e or not symbol.owner) and depth == self.base:
            self.placed.add(symbol)
            value = self.text(e) if e else "0"
            self.add(f"{self.type(symbol)} {self.name(symbol)} = {value}")
        elif e:
            self.store(("name", symbol), e)

    @staticmethod
    def type(symbol):
        return symbol.kind.removesuffix("s")

    def local(self, symbol):
        return symbol.kind in SCALARS and symbol.users <= {symbol.owner}

    def do_array(self, symbol):
        pass

    do_table = do_array

    def do_if(self, e):
        self.add("if " + self.text(e))

    def do_elif(self, e):
        self.add("else if " + self.text(e))

    def do_else(self):
        self.add("else")

    def do_while(self, e):
        self.add("while " + self.text(e))

    def do_repeat(self):
        self.add("repeat")

    def do_until(self, e):
        self.add("until " + self.text(e))

    def do_for(self, counter, start, limit):
        if counter.counts and counter in self.fresh and self.local(counter):
            # The compiler chooses its type.
            self.placed.add(counter)
        first, last = self.text(start), self.text(limit)
        self.add(f"for {self.name(counter)} = {first} to {last}")

    def do_end(self, kind):
        self.add("end")
        if kind == "proc":
            self.body, self.base = self.main, 0

    def do_break(self):
        self.add("break")

    def do_continue(self):
        self.add("continue")

    def do_proc(self, symbol):
        self.body, self.base = self.procedures, 1
        params = ", ".join(f"{self.name(p)}: {self.type(p)}" for p in symbol.params)
        self.add(f"proc {self.name(symbol)}({params})")

    def do_return(self):
        self.add("return")

    def do_call(self, symbol, args):
        self.add(f"{self.name(symbol)}({', '.join(map(self.text, args))})")

    def do_write(self, items):
        for kind, *item in items:
            if kind == "text":
                self.add(f'write "{item[0]}"')
                continue
            e, width = item
            if e[0] == "fraction":
                self.print_fraction(e, width)
                continue
            self.add(
                f"write {self.text(e)}" + (f" : {self.text(width)}" if width else "")
            )

    def print_fraction(self, e, width):
        """A width such as 8.3 also has the decimals."""
        self.add(self.formula(e[1]))
        if not width or width[0] == "number":
            return self.call("show_fraction", 255, width[1] & 255 if width else 0)
        slot, size, places = (
            self.slot("shown"),
            self.fresh_name("size"),
            self.fresh_name("places"),
        )
        self.call("fr_keep", slot)
        self.add(f"byte {size} = {self.text(width)}")
        cut = width[0] == "cut"
        self.add(f"byte {places} = {'fr_tenths()' if cut else 255}")
        self.call("fr_load", slot)
        self.call("show_fraction", places, size)

    def do_print(self, items):
        self.do_write(items)
        self.add("print")

    def do_put(self, items):
        for kind, *item in items:
            if kind == "text":
                self.add(f'put "{item[0]}"')
            elif kind == "value":
                self.add(f"put {self.text(item[0])}")
            else:
                self.add("put " + self.part((kind, *item)))

    def do_input(self, symbol):
        if symbol in self.homes:
            self.call("input_fraction")
            return self.call("fr_keep", *self.homes[symbol])
        self.add("input " + self.name(symbol))

    def do_ask(self, *part):
        self.add("input " + self.part(("slice", *part)))

    def file(self, name, source, text, check):
        """A procedure for the name of a file on tape."""
        table = self.texts.setdefault(text or " ", f"text{len(self.texts)}")
        source = source.replace("CHECK", check if text else "")
        source = source.replace("LENGTH", str(len(text)))
        source = source.replace("LAST", str(max(len(text), 1) - 1))
        source = re.sub(r"\bT\b", table, source)
        return self.helper(name + table, source.replace("_T(", f"_{table}("))

    def cassette(self, op, source, symbol, start, count):
        array = self.name(symbol)
        source = re.sub(r"\bA\b", array, source).replace("_A(", f"_{array}(")
        name = self.helper(f"{op}_{array}", source)
        self.add(f"{name}({self.text(start)}, {self.text(count)})")

    def do_save(self, text, *part):
        self.add(self.file("title_", TITLE, text, COPY_NAME) + "()")
        self.cassette("save", SAVE, *part)

    def do_load(self, text, *part):
        self.add(self.file("find_", FIND, text, SAME_NAME) + "()")
        self.cassette("load", LOAD, *part)

    def do_rewind(self):
        self.add(f"byte {self.fresh_name('state')} = tape_ready()")
        self.add("tape_move(15)")

    def do_key(self, symbol):
        self.add("key " + self.name(symbol))

    def do_poll(self, symbol):
        self.add("poll " + self.name(symbol))

    def do_wait(self, e):
        self.add("wait " + self.text(e))

    def do_output(self, e):
        self.add("output " + self.text(e))

    def do_at(self, row, column):
        self.add(f"at {self.text(row)}, {self.text(column)}")

    def source(self, library):
        """The source, the original line of each of its lines and the original names."""
        self.main, self.procedures = [], []
        self.body, self.base = self.main, 0
        for row in self.program.lines:
            self.line = row.number
            try:
                getattr(self, "do_" + row.op)(*row.args)
            except ValueError as exc:
                raise ValueError(f"line {row.number}: {exc}") from exc
        first, start = [], []
        for s in self.program.symbols:
            name = self.name(s)
            if s.kind in ("bytes", "words", "integers"):
                first.append(f"{self.type(s)} {name}[{s.size}]")
                i = self.fresh_name("i")
                start += [f"for {i} = 0 to {s.size - 1}", f"{name}[{i}] = 0", "end"]
            elif s.kind == "table":
                values = (f'"{v}"' if isinstance(v, str) else str(v) for v in s.values)
                first.append(f"table {name} = {', '.join(values)}")
            elif s.kind in SCALARS and s not in self.placed:
                if any(s in p.params for p in self.program.symbols):
                    continue
                own = self.local(s) and not s.owner
                (start if own else first).append(f"{self.type(s)} {name} = 0")
        for page in range(len(self.pages)):
            first.append(f"byte fractions{page}[256]")
            i = self.fresh_name("i")
            start += [f"for {i} = 0 to 255", f"fractions{page}[{i}] = 0", "end"]
        first += [f'table {name} = "{text}"' for text, name in self.texts.items()]
        rows = [
            *((t, 0) for t in first),
            *((row, 0) for text in self.extra.values() for row in text.splitlines()),
            *self.procedures,
            *((t, 0) for t in ("proc main()", *start)),
            *self.main,
            ("end", 0),
        ]
        # The names of a program begin with fi_, so any other is that of a procedure.
        found = {name for text, _ in rows for name in library.found(text)}
        rows = [(library.private(text), n) for text, n in rows]
        return rows, found | used(text for text, _ in rows), self.names


def with_library(rows, names, library):
    """Add what a program needs to its lines and the numbers that these had."""
    head, procs, files = library.give(names)
    # What stands before the first segment belongs to all of them.
    end = next(
        (
            i
            for i, (text, _) in enumerate(rows)
            if uncommented(text).strip() == "segment"
        ),
        len(rows),
    )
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
        rows = [(line, i) for i, line in enumerate(text.splitlines(), 1)]
        known = {}
        names = used(uncommented(line) for f in own for line in files[f].splitlines())
        if not names:
            return spec
    code, origins, more = with_library(rows, names, library)
    return dict(
        spec, files={**more, **files, entry: code}, _written=(text, origins, known)
    )


def called(lines):
    """For each procedure, all that run while it does, itself included."""
    calls, proc = {}, None
    for line in lines:
        if line.op == "proc":
            proc = line.args[0]
            calls[proc] = {proc}
        elif line.op == "end" and line.args == ("proc",):
            proc = None
        elif line.op == "call" and proc:
            calls[proc].add(line.args[0])
    grown = True
    while grown:
        grown = False
        for proc, others in calls.items():
            more = set().union(*(calls[p] for p in others))
            if more != others:
                calls[proc], grown = more, True
    return calls


def fresh(lines, everywhere=False):
    """Local variables that always get a value before a statement uses them.

    EVERYWHERE includes those of the main program.
    """
    given, stale, path, n = {}, set(), [], 0

    def visit(x):
        if isinstance(x, (tuple, list)):
            for part in x:
                visit(part)
        elif isinstance(x, Symbol) and (x.owner or everywhere):
            start = given.get(x)
            if start is None or path[: len(start)] != start:
                stale.add(x)

    for line in lines:
        op, args, n = line.op, line.args, n + 1
        if op in ("end", "until", "else", "elif"):
            if op == "until":
                visit(args)
            path.pop()
        if op == "proc":
            for symbol in args[0].params:
                given[symbol] = []
        elif op == "for" or op == "declare" and args[1]:
            visit(args[1:])
            if path[: len(given.get(args[0], [0]))] != given.get(args[0]):
                given[args[0]] = path[:]
        elif op != "until":
            visit(args)
        if op in ("proc", "if", "while", "repeat", "for", "else", "elif"):
            path.append(n)
    return {symbol for symbol in given if symbol.owner or everywhere} - stale


class Keyboard(Text):
    """Write the lines to type, one for each statement that does something."""

    # The machine keeps names of up to 12 characters within this many bytes.
    WIDTH, ROOM, NAMES, LINE = 12, 223, 64, 122

    def __init__(self, program):
        self.program = program
        self.called = called(program.lines)
        self.fresh = fresh(program.lines)
        for width in range(self.WIDTH, 1, -1):
            self.width = width
            self.names = {}
            self.taken = {}
            for symbol in program.symbols:
                self.name(symbol)
            if self.room() <= self.ROOM:
                break

    def room(self):
        return sum(len(text) + 1 for text in self.taken)

    def free(self, text, symbol):
        """Variables of procedures that never run together can share a name."""
        return text not in RESERVED and all(
            {symbol, other} <= self.fresh
            and symbol.kind == other.kind
            and symbol.owner not in self.called[other.owner]
            and other.owner not in self.called[symbol.owner]
            for other in self.taken.get(text, ())
        )

    def name(self, symbol):
        if symbol not in self.names:
            base = symbol.name.replace("_", "")[: self.width] or "x"
            text, n = base, 1
            while not self.free(text, symbol):
                n += 1
                text = base[: max(1, self.width - len(str(n)))] + str(n)
            self.taken.setdefault(text, []).append(symbol)
            self.names[symbol] = text
        return self.names[symbol]

    def items(self, items):
        for kind, *item in items:
            if kind == "text":
                yield f'"{item[0]}"'
            elif kind == "slice":
                yield self.part((kind, *item))
            else:
                e, width = item
                yield self.text(e) + (" : " + self.text(width) if width else "")

    def row(self, op, args):
        if op == "let":
            return f"{self.text(args[0])} = {self.text(args[1])}"
        if op == "copy":
            symbol, start, text = args
            return f'{self.name(symbol)}[{self.text(start)}] = "{text}"'
        if op == "ask":
            return "input " + next(self.items([("slice", *args)]))
        if op in ("save", "load"):
            return f'{op} "{args[0]}", {self.part(("slice", *args[1:]))}'
        if op == "tell":
            return f"{self.part(('slice', *args[:3]))} = {self.text(args[3])}"
        if op == "update":
            sign = PLAIN.get(args[0], args[0])
            return f"{self.text(args[1])} {sign}= {self.text(args[2])}"
        if op == "declare":
            symbol, value, _ = args
            kind = "" if symbol.kind == "word" else symbol.kind + " "
            if value:
                return f"{kind}{self.name(symbol)} = {self.text(value)}"
            return kind + self.name(symbol) if kind else None
        if op == "array":
            return f"{args[0].kind[:-1]} {self.name(args[0])}[{args[0].size}]"
        if op == "table":
            values = (
                f'"{v}"' if isinstance(v, str) else str(v) for v in args[0].values
            )
            return f"table {self.name(args[0])} = {', '.join(values)}"
        if op in ("if", "while", "until", "wait", "output"):
            return f"{op} {self.text(args[0])}"
        if op == "elif":
            return "else if " + self.text(args[0])
        if op == "for":
            counter, start, limit = args
            return (
                f"for {self.name(counter)} = {self.text(start)} to {self.text(limit)}"
            )
        if op == "proc":
            params = (
                self.name(p) + ("" if p.kind == "word" else f": {p.kind}")
                for p in args[0].params
            )
            return f"proc {self.name(args[0])}({', '.join(params)})"
        if op == "call":
            return f"{self.name(args[0])}({', '.join(map(self.text, args[1]))})"
        if op in ("print", "write", "put"):
            return f"{op} {', '.join(self.items(args[0]))}".rstrip()
        if op == "at":
            return f"at {self.text(args[0])}, {self.text(args[1])}"
        if op == "end":
            return "end"
        return " ".join([op, ", ".join(map(self.name, args))]).rstrip()

    def lines(self):
        origins = {}
        rows = []
        # Names that need no change come first, so they keep their spelling.
        for s in sorted(self.program.symbols, key=lambda s: s.owner is not None):
            self.name(s)
        for row in self.program.lines:
            if text := self.row(row.op, row.args):
                if len(text) > self.LINE:
                    raise ValueError(
                        f"line {row.number}: over {self.LINE} characters to type"
                    )
                rows.append(text)
                origins[len(rows)] = row.number
        return rows, origins


def keyboard_source(text, strict=True):
    """The lines to type, the original line of each and the original names."""
    keyboard = Keyboard(Parser(strict).parse(text))
    rows, origins = keyboard.lines()
    if len(keyboard.taken) > keyboard.NAMES or keyboard.room() > keyboard.ROOM:
        raise ValueError(
            f"line 1: too many names to type, the limit is {keyboard.NAMES}"
        )
    names = {
        typed: "/".join(
            ".".join([*([s.owner.name] if s.owner else []), s.name]) for s in symbols
        )
        for typed, symbols in keyboard.taken.items()
    }
    return "".join(r + "\n" for r in rows), origins, names
