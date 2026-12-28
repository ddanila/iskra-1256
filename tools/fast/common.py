"""Turn a common program into native source or into lines for the keyboard."""

import re

from .grammar import COMPARISONS, RESERVED, Parser, Symbol, contains
from .syntax import SCREEN

BYTEWISE = ("+", "-", "*", "and", "or", "xor")
SCALAR = ("word", "byte")
# The character of each key contact.
GLYPHS = (
    "0123456789.-+/* ;           : , Ъ!        ()ЙЦУКЕНГШЩЗХФЫВАПРОЛД"
    "ЖЭЧСМИТЬБЮЯ                                                     "
    "                   #       = ><?            JCUKENG[]ZHFYWAPROLD"
    "V  SMITXB@Q"
)

# Procedures and variables that a compiled program includes when it uses them.
# All run on the original processor, like the program itself.
HELPERS = {
    "show": """proc show(n: word, width: byte)
    word scale = 10000
    byte left = 5
    while width > 5
        put(32)
        width -= 1
    end
    while left > 0
        byte d = 48
        while n >= scale
            d += 1
            n -= scale
        end
        if d != 48 or left == 1
            width = 255
        end
        if width == 255
            put(d)
        else if width >= left
            put(32)
        end
        left -= 1
        if left == 4
            scale = 1000
        else if left == 3
            scale = 100
        else if left == 2
            scale = 10
        else
            scale = 1
        end
    end
end""",
    # Print a digit unless it is a leading zero.
    "figure": """proc figure(value: byte, seen: byte): byte
    if value == 0 and seen == 0
        return 0
    end
    put(48 + value)
    return 1
end""",
    "newline": """proc newline()
    put(13)
    put(10)
end""",
    # Move a key that was pressed meanwhile to held. The last one wins.
    "glance": """proc glance()
    listen()
    if requested()
        held = read_key()
        arm()
    end
end""",
    "poll_key": """proc poll_key(): byte
    glance()
    byte k = held
    held = 255
    return k
end""",
    "next_key": """proc next_key(): byte
    glance()
    if held == 255
        held = read_key()
        arm()
    end
    byte k = held
    held = 255
    return k
end""",
    "pause": """proc pause(ms: word)
    listen()
    while ms != 0
        spin()
        if requested()
            glance()
            return
        end
        ms -= 1
    end
end""",
    "input_number": """proc input_number(): word
    word n = 0
    byte k = next_key()
    while k != 81
        n = n * 10 + digits[k]
        put(48 + k)
        k = next_key()
    end
    newline()
    return n
end""",
    "pick": """proc pick(limit: word): word
    seed = seed * 25173 + 13849
    return high(seed, limit)
end""",
    "place": """proc place(row: byte, column: byte)
    cursor(column, row)
end""",
    "qmul": """proc qmul(x: word, y: word): word
    long p = long(integer(x)) * long(integer(y))
    return word(p / 4096)
end""",
    "norm": """proc norm(a: word, b: word): word
    long x = long(integer(a))
    long y = long(integer(b))
    if x > 8192 or x < -8192 or y > 8192 or y < -8192
        return 1
    end
    return word(x * x + y * y > 67108864)
end""",
}
CELLS = {
    "held": "byte held = 255",
    "seed": "word seed = 1",
    # An index above 9 stops the program, as a wrong key should.
    "digits": "table digits = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9",
    "glyphs": "table glyphs = "
    + ", ".join(str(32 + SCREEN.index(c)) for c in GLYPHS.ljust(256)),
}
EXTERNAL = {
    "put": ("display", "put(code: byte)"),
    "cursor": ("display", "cursor(x: byte, y: byte)"),
    "arm": ("keyboard", "arm()"),
    "requested": ("keyboard", "requested(): bool"),
    "read_key": ("keyboard", "read_key(): byte"),
    "listen": ("console", "listen()"),
    "spin": ("console", "spin()"),
    "high": ("console", "high(a: word, b: word): word"),
}


class Native:
    """Write native FAST, whose results equal those of the keyboard machine."""

    def __init__(self, program):
        self.program = program
        self.used = set()
        self.texts = {}
        self.names = {}
        self.temporary = 0
        self.placed = set()

    def use(self, name):
        if name not in self.used:
            self.used.add(name)
            source = HELPERS.get(name, "")
            for other in (*HELPERS, *CELLS, *EXTERNAL):
                if re.search(rf"\b{other}\b", source):
                    self.use(other)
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

    # Expressions. word and byte return source of that type.

    def narrow(self, e):
        """Source of type byte, if the value always fits one."""
        if e[0] == "paren":
            return self.narrow(e[1])
        if e[0] == "number" and e[1] < 256:
            return str(e[1])
        if e[0] == "name" and e[1].kind == "byte":
            return self.name(e[1])
        if e[0] == "item" and e[1].kind != "words":
            return self.item(e)
        return None

    def byte(self, e):
        """The low byte of a value. Most operators need no more of it."""
        if e[0] == "paren":
            return f"({self.byte(e[1])})"
        if e[0] == "number":
            return str(e[1] & 255)
        if e[0] in BYTEWISE:
            return f"byte({self.byte(e[1])} {e[0]} {self.byte(e[2])})"
        return self.narrow(e) or f"byte({self.word(e)})"

    def word(self, e):
        if text := self.narrow(e):
            return f"word({text})"
        op, *args = e
        if op == "paren":
            return f"({self.word(args[0])})"
        if op == "number":
            return str(args[0])
        if op == "name":
            return self.name(args[0])
        if op == "item":
            return self.item(e)
        if op == "random":
            return f"{self.use('pick')}({self.word(args[0])})"
        if op == "not":
            return f"word(not {self.word(args[0])})"
        if op == "neg":
            return f"word(-{self.word(args[0])})"
        if op in ("qmul", "norm"):
            return f"{self.use(op)}({self.word(args[0])}, {self.word(args[1])})"
        if op == "slt":
            a, b = map(self.word, args)
            return f"word(integer({a}) < integer({b}))"
        a, b = map(self.narrow, args)
        if not (a and b and op in (*COMPARISONS, "/", "mod", "and", "or", "xor")):
            a, b = map(self.word, args)
        return f"word({a} {op} {b})"

    def index(self, symbol, e):
        if e[0] == "number":
            return str(e[1])
        text = self.narrow(e)
        if text and symbol.size == 256:
            return text
        return f"checked_index({text or self.word(e)})"

    def item(self, e):
        return f"{self.name(e[1])}[{self.index(e[1], e[2])}]"

    # Statements

    def add(self, text):
        self.body.append((text, self.line))

    def fresh(self, prefix):
        self.temporary += 1
        return prefix + str(self.temporary)

    def store(self, target, e):
        symbol = target[1]
        text = self.name(symbol) if target[0] == "name" else self.item(target)
        value = self.byte(e) if symbol.kind in ("byte", "bytes") else self.word(e)
        self.add(f"{text} = {value}")

    def set(self, symbol, text):
        value = f"word({text})" if symbol.kind == "word" else text
        self.add(f"{self.name(symbol)} = {value}")

    def say(self, text):
        """Short texts are cheaper as calls than as a table and a loop."""
        self.use("put")
        if len(text) < 5:
            for c in text:
                self.add(f"put({32 + SCREEN.index(c)})")
            return
        table = self.texts.setdefault(text, f"text{len(self.texts)}")
        i = self.fresh("i")
        self.add(f"for {i} = 0 to {len(text) - 1}")
        self.add(f"put({table}[{i}])")
        self.add("end")

    def do_let(self, target, e):
        self.store(target, e)

    def do_copy(self, symbol, start, text):
        if not text:
            return
        table = self.texts.setdefault(text, f"text{len(self.texts)}")
        first, i = self.fresh("first"), self.fresh("i")
        self.add(f"word {first} = {self.word(start)}")
        self.add(f"for {i} = 0 to {len(text) - 1}")
        self.add(
            f"{self.name(symbol)}[checked_index({first} + word({i}))] = {table}[{i}]"
        )
        self.add("end")

    def do_update(self, op, target, e):
        if target[0] == "item" and contains(target[2], "random"):
            raise ValueError("a random index in an update")
        self.store(target, (op, target, ("paren", e)))

    def do_declare(self, symbol, e, depth):
        """Give a variable its cells here if nothing can read it before."""
        if self.local(symbol) and (e or not symbol.owner) and depth == self.base:
            self.placed.add(symbol)
            value = "0"
            if e:
                value = self.byte(e) if symbol.kind == "byte" else self.word(e)
            self.add(f"{symbol.kind} {self.name(symbol)} = {value}")
        elif e:
            self.store(("name", symbol), e)

    def local(self, symbol):
        return symbol.kind in SCALAR and symbol.users <= {symbol.owner}

    def do_array(self, symbol):
        pass

    do_table = do_array

    def do_if(self, e):
        self.add("if " + self.word(e))

    def do_elif(self, e):
        self.add("else if " + self.word(e))

    def do_else(self):
        self.add("else")

    def do_while(self, e):
        self.loops.append(None)
        self.add("while " + self.word(e))

    def do_repeat(self):
        self.loops.append(None)
        self.add("repeat")

    def do_until(self, e):
        self.loops.pop()
        self.add("until " + self.word(e))

    def do_for(self, counter, start, limit):
        # The start is stored before the limit is worked out.
        self.store(("name", counter), start)
        end = self.narrow(limit) if limit[0] == "number" else None
        if not end:
            end = self.fresh("limit")
            self.add(f"word {end} = {self.word(limit)}")
        self.loops.append((counter, end))
        self.add(f"if {self.name(counter)} <= {end}")
        self.add("while true")

    def step(self, loop):
        counter, end = loop
        name = self.name(counter)
        self.add(f"if {name} == {end}")
        self.add("break")
        self.add("end")
        self.add(f"{name} += 1")

    def do_end(self, kind):
        if kind in ("for", "while"):
            loop = self.loops.pop()
            if loop:
                self.step(loop)
                self.add("end")
        self.add("end")
        if kind == "proc":
            self.body, self.base = self.main, 0

    def do_break(self):
        self.add("break")

    def do_continue(self):
        if self.loops[-1]:
            self.step(self.loops[-1])
        self.add("continue")

    def do_proc(self, symbol):
        self.body, self.base = self.procedures, 1
        params = ", ".join(f"{self.name(p)}: {p.kind}" for p in symbol.params)
        self.add(f"proc {self.name(symbol)}({params})")

    def do_return(self):
        self.add("return")

    def do_call(self, symbol, args):
        values = (
            self.byte(e) if p.kind == "byte" else self.word(e)
            for p, e in zip(symbol.params, args, strict=True)
        )
        self.add(f"{self.name(symbol)}({', '.join(values)})")

    def do_write(self, items):
        for kind, *item in items:
            if kind == "text":
                self.say(item[0])
            else:
                e, width = item
                width = self.byte(width) if width else "0"
                self.add(f"{self.use('show')}({self.word(e)}, {width})")

    def do_print(self, items):
        self.do_write(items)
        self.add(self.use("newline") + "()")

    def do_put(self, items):
        self.use("put")
        for kind, *item in items:
            if kind == "text":
                self.say(item[0])
            elif kind == "value":
                self.add(f"put({self.byte(item[0])})")
            else:
                symbol, start, count = item
                at, left = self.fresh("at"), self.fresh("left")
                self.add(f"word {at} = {self.word(start)}")
                self.add(f"byte {left} = {self.byte(count)}")
                self.add(f"while {left} != 0")
                self.add(f"put({self.name(symbol)}[checked_index({at})])")
                self.add(f"{at} += 1")
                self.add(f"{left} -= 1")
                self.add("end")

    def do_input(self, symbol):
        text = self.use("input_number") + "()"
        self.add(
            f"{self.name(symbol)} = {text if symbol.kind == 'word' else f'byte({text})'}"
        )

    def do_ask(self, symbol, start, count):
        self.use("put")
        at, left, k = self.fresh("at"), self.fresh("left"), self.fresh("k")
        item = f"{self.name(symbol)}[checked_index({at})]"
        self.add(f"word {at} = {self.word(start)}")
        self.add(f"byte {left} = {self.byte(count)}")
        self.add(f"byte {k} = {self.use('next_key')}()")
        self.add(f"while {k} != 81")
        self.add(f"if {left} != 0")
        self.add(f"{item} = {self.use('glyphs')}[{k}]")
        self.add(f"put(glyphs[{k}])")
        self.add(f"{at} += 1")
        self.add(f"{left} -= 1")
        self.add("end")
        self.add(f"{k} = next_key()")
        self.add("end")
        self.add(f"while {left} != 0")
        self.add(f"{item} = 32")
        self.add(f"{at} += 1")
        self.add(f"{left} -= 1")
        self.add("end")
        self.add(self.use("newline") + "()")

    def do_key(self, symbol):
        self.set(symbol, self.use("next_key") + "()")

    def do_poll(self, symbol):
        self.set(symbol, self.use("poll_key") + "()")

    def do_wait(self, e):
        self.add(f"{self.use('pause')}({self.word(e)})")

    def do_at(self, row, column):
        self.add(f"{self.use('place')}({self.byte(row)}, {self.byte(column)})")

    def do_dec(self, symbol, value):
        self.add(f"{self.name(symbol)} = {value}")

    def do_dprint(self, symbol):
        figure, seen = self.use("figure"), self.fresh("seen")
        self.add(f"byte {seen} = 0")
        for i in reversed(range(16)):
            last = "1" if i == 0 else seen
            digit = f"digit({self.name(symbol)}, {i})"
            self.add(f"{seen} = {figure}({digit}, {last})")
        self.add(self.use("newline") + "()")

    def do_bcdadd(self, to, a, b, op="+"):
        self.add(f"{self.name(to)} = {self.name(a)} {op} {self.name(b)}")

    def do_bcdsub(self, to, a, b):
        self.do_bcdadd(to, a, b, "-")

    def source(self):
        self.main, self.procedures = [], []
        self.body, self.base, self.loops = self.main, 0, []
        for row in self.program.lines:
            self.line = row.number
            try:
                getattr(self, "do_" + row.op)(*row.args)
            except ValueError as exc:
                raise ValueError(f"line {row.number}: {exc}") from exc
        first, start = [], []
        for s in self.program.symbols:
            name = self.name(s)
            if s.kind in ("bytes", "words"):
                first.append(f"{s.kind[:-1]} {name}[{s.size}]")
                i = self.fresh("i")
                if s.size > 256:
                    start += [f"word {i} = 0", f"while {i} < {s.size}"]
                    start += [f"{name}[checked_index({i})] = 0", f"{i} += 1", "end"]
                    continue
                start += [f"for {i} = 0 to {s.size - 1}", f"{name}[{i}] = 0", "end"]
            elif s.kind == "table":
                values = (f'"{v}"' if isinstance(v, str) else str(v) for v in s.values)
                first.append(f"table {name} = {', '.join(values)}")
            elif s.kind == "decimal":
                first.append(f"decimal {name} = 0")
            elif s.kind in SCALAR and s not in self.placed:
                if any(s in p.params for p in self.program.symbols):
                    continue
                own = self.local(s) and not s.owner
                (start if own else first).append(f"{s.kind} {name} = 0")
        first += [text for name, text in CELLS.items() if name in self.used]
        first += [f'table {name} = "{text}"' for text, name in self.texts.items()]
        if "arm" in self.used:
            start.append("arm()")
        external = [
            f"extern proc {text}"
            for name, (_, text) in EXTERNAL.items()
            if name in self.used
        ]
        helpers = [
            row
            for name, text in HELPERS.items()
            if name in self.used
            for row in text.splitlines()
        ]
        rows = [
            *((t, 0) for t in (*external, *first, *helpers)),
            *self.procedures,
            *((t, 0) for t in ("proc main()", *start)),
            *self.main,
            ("end", 0),
        ]
        return (
            "\n".join(t for t, _ in rows) + "\n",
            {i: line for i, (_, line) in enumerate(rows, 1)},
            self.names,
        )

    def modules(self):
        return {EXTERNAL[name][0] for name in self.used & set(EXTERNAL)}


def native_source(text, strict=True):
    """Native source, the original line of each of its lines and its names."""
    return Native(Parser(strict).parse(text)).source()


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


def fresh(lines):
    """Local variables that always get a value before a statement uses them."""
    given, stale, path, n = {}, set(), [], 0

    def visit(x):
        if isinstance(x, (tuple, list)):
            for part in x:
                visit(part)
        elif isinstance(x, Symbol) and x.owner:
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
    return {symbol for symbol in given if symbol.owner} - stale


class Keyboard:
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

    def text(self, e):
        op, *args = e
        if op == "number":
            return str(args[0])
        if op == "name":
            return self.name(args[0])
        if op == "item":
            return f"{self.name(args[0])}[{self.text(args[1])}]"
        if op == "paren":
            return f"({self.text(args[0])})"
        if op == "random":
            return f"random({self.text(args[0])})"
        if op == "neg":
            return "-" + self.text(args[0])
        if op == "not":
            return "not " + self.text(args[0])
        return f"{self.text(args[0])} {op} {self.text(args[1])}"

    def items(self, items):
        for kind, *item in items:
            if kind == "text":
                yield f'"{item[0]}"'
            elif kind == "slice":
                symbol, start, count = item
                yield f"{self.name(symbol)}[{self.text(start)} : {self.text(count)}]"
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
        if op == "update":
            return f"{self.text(args[1])} {args[0]}= {self.text(args[2])}"
        if op == "declare":
            symbol, value, _ = args
            kind = "byte " if symbol.kind == "byte" else ""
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
        if op in ("if", "while", "until", "wait"):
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
                self.name(p) + (": byte" if p.kind == "byte" else "")
                for p in args[0].params
            )
            return f"proc {self.name(args[0])}({', '.join(params)})"
        if op == "call":
            return f"{self.name(args[0])}({', '.join(map(self.text, args[1]))})"
        if op in ("print", "write", "put"):
            return f"{op} {', '.join(self.items(args[0]))}".rstrip()
        if op == "at":
            return f"at {self.text(args[0])}, {self.text(args[1])}"
        if op == "dec":
            return f"dec {self.name(args[0])} = {args[1]}"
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


def prepare(spec, libraries):
    """Compile a common program. A native project stays as it is."""
    entry = spec["entry"]
    if not entry.endswith((".fast", ".fi")) or entry not in spec["files"]:
        return spec
    text = spec["files"][entry]
    if entry.endswith(".fast") and re.search(
        r"(?m)^\s*(?:proc\s+main\s*\(|import\s+|extern\s+)", text
    ):
        return spec
    try:
        native = Native(Parser(spec.get("strict", True)).parse(text))
        code, origins, names = native.source()
    except ValueError as exc:
        raise ValueError(f"{entry}:" + re.sub("^line ", "", str(exc))) from exc
    files = {**spec["files"], entry: code}
    for name in sorted(native.modules()):
        files.setdefault(name + ".asm", libraries[name])
    return dict(spec, files=files, _minimal=(text, origins, names))
