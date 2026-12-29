"""Turn a common program into native source or into lines for the keyboard."""

import re

from .grammar import (
    COMPARISONS,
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
from .syntax import SCREEN

BYTEWISE = ("+", "-", "*", "and", "or", "xor")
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
    # Fractions. The value of an expression stays where the library keeps it.
    "settle": """proc settle()
    if fr_fault() != 0
        refuse()
    end
end""",
    "element": """proc element(base: byte, size: byte, index: word): byte
    if index >= word(size)
        refuse()
    end
    return base + byte(index) * 5
end""",
    "show_fraction": """proc show_fraction(decimals: byte, width: byte)
    byte size = fr_format(decimals)
    while width > size
        put(32)
        width -= 1
    end
    byte c = fr_letter()
    while c != 0
        put(c)
        c = fr_letter()
    end
end""",
    "take_figure": """proc take_figure(c: byte)
    if c == 46
        c = 98
    else if c == 69
        c = 14
    else if c == 45
        c = 81
    else if c >= 48 and c <= 57
        c -= 48
    else
        refuse()
    end
    if fr_accept(c) != 0
        refuse()
    end
end""",
    "end_figures": """proc end_figures(minus: byte)
    if fr_ended() != 0
        refuse()
    end
    if minus != 0
        fr_negate()
    end
end""",
    "input_fraction": """proc input_fraction()
    fr_blank()
    byte k = next_key()
    byte minus = 0
    if k == 11
        minus = 1
        put(45)
        k = next_key()
    end
    while k != 81
        take_figure(glyphs[k])
        put(glyphs[k])
        k = next_key()
    end
    newline()
    end_figures(minus)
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
        n = tenfold(n, digits[k])
        put(48 + k)
        k = next_key()
    end
    newline()
    return n
end""",
    "input_integer": """proc input_integer(): word
    word n = 0
    byte k = next_key()
    byte minus = k
    if k == 11
        put(45)
        k = next_key()
    end
    while k != 81
        n = tenfold(n, digits[k])
        put(48 + k)
        k = next_key()
    end
    newline()
    if minus != 11 and n > 32767
        refuse()
    end
    return with_minus(n, byte(minus == 11))
end""",
    # Stop with an error, as an index outside an array does.
    "refuse": """proc refuse()
    word last = 65535
    byte stop = digits[checked_index(last)]
end""",
    "tenfold": """proc tenfold(n: word, digit: byte): word
    if n > 6553 or n == 6553 and digit > 5
        refuse()
    end
    return n * 10 + digit
end""",
    "with_minus": """proc with_minus(n: word, minus: byte): word
    if minus == 0
        return n
    end
    if n > 32768
        refuse()
    end
    return word(-n)
end""",
    "show_signed": """proc show_signed(n: word, width: byte)
    if n < 32768
        show(n, width)
        return
    end
    n = word(-n)
    byte size = 2
    word limit = 10
    while size < 6 and n >= limit
        size += 1
        limit *= 10
    end
    while width > size
        put(32)
        width -= 1
    end
    put(45)
    show(n, 0)
end""",
    "power": """proc power(x: word, n: word): word
    if n > 32767
        refuse()
    end
    word result = 1
    while n != 0
        if (n and 1) != 0
            result *= x
        end
        x *= x
        n = n shr 1
    end
    return result
end""",
    # The tape. A fault stops the drive and the program.
    "tape_ready": """proc tape_ready(): byte
    byte state = 8
    while (state and 8) != 0
        state = tape_state()
    end
    if (state and 1) == 0
        refuse()
    end
    return state
end""",
    "tape_fail": """proc tape_fail()
    tape_move(0)
    refuse()
end""",
    "tape_next": """proc tape_next()
    byte waited = 0
    byte found = 1
    while found == 1
        found = tape_seek(waited)
        waited = 1
    end
    if found != 0
        tape_fail()
    end
end""",
    "tape_record": """proc tape_record(value: byte, command: byte)
    if tape_put(value, command) != 0
        tape_fail()
    end
end""",
    # Finish the header and record it.
    "tape_start": """proc tape_start()
    tape_head[0] = 70
    tape_head[1] = 73
    tape_head[2] = 1
    byte sum = 0
    for i = 0 to 38
        sum += tape_head[i]
    end
    tape_head[39] = 0 - sum
    if (tape_ready() and 16) != 0
        refuse()
    end
    tape_move(4)
    tape_rest(250)
    byte command = 8
    for i = 0 to 255
        if i < 40
            tape_record(tape_head[i], command)
        else
            tape_record(0, command)
        end
        command = 9
    end
    tape_rest(40)
end""",
    # Whether the next zone is the header of a part of an array.
    "tape_header": """proc tape_header(): byte
    tape_next()
    byte sum = 0
    for i = 0 to 255
        word got = tape_get()
        if got > 255
            return 0
        end
        if i < 40
            tape_head[i] = byte(got)
        end
        sum += byte(got)
    end
    if sum != 0 or tape_head[0] != 70 or tape_head[1] != 73 or tape_head[2] != 1
        return 0
    end
    return byte(tape_head[3] == 0)
end""",
    "pick": """proc pick(limit: word): word
    seed = seed * 25173 + 13849
    return high(seed, limit)
end""",
    # A missing device stops the program, as in П7.
    "device": """proc device(number: byte, command: byte, value: byte): word
    if choose(number) == 0
        refuse()
    end
    word answer = exchange(command, value)
    listen()
    return answer
end""",
    # What replaces PUT in a program with OUTPUT. paper holds the device, less the
    # display. A printer takes each byte as the last of its line, once it is ready.
    "send": """proc send(code: byte)
    if paper == 0
        put(code)
        return
    end
    if choose(paper xor 5) == 0
        refuse()
    end
    word state = 256
    while state shr 8 == 1
        state = exchange(4, 0)
    end
    if state shr 8 != 2
        refuse()
    end
    if code >= 96
        code += 128
    end
    state = exchange(10, code)
end""",
    "travel": """proc travel(row: byte, column: byte)
    send(1)
    while row != 0
        send(10)
        row -= 1
    end
    while column != 0
        send(9)
        column -= 1
    end
end""",
    "place": """proc place(row: byte, column: byte)
    cursor(column, row)
end""",
    "qmul": """proc qmul(x: word, y: word): word
    long p = long(integer(x)) * long(integer(y))
    return word(p / 4096)
end""",
    "norm": """proc norm(a: word, b: word): word
    integer x = integer(a)
    integer y = integer(b)
    if x > 8192 or x < -8192 or y > 8192 or y < -8192
        return 1
    end
    return word(long(x) * long(x) + long(y) * long(y) > 67108864)
end""",
}
CELLS = {
    "held": "byte held = 255",
    "seed": "word seed = 1",
    "paper": "byte paper = 0",
    "tape_head": "byte tape_head[40]",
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
    "choose": ("device", "choose(number: byte): byte"),
    "exchange": ("device", "exchange(command: byte, value: byte): word"),
    "spin": ("console", "spin()"),
    "high": ("console", "high(a: word, b: word): word"),
    "tape_state": ("tape", "tape_state(): byte"),
    "tape_move": ("tape", "tape_move(code: byte)"),
    "tape_put": ("tape", "tape_put(value: byte, command: byte): byte"),
    "tape_get": ("tape", "tape_get(): word"),
    "tape_seek": ("tape", "tape_seek(waited: byte): byte"),
    "tape_rest": ("tape", "tape_rest(ms: byte)"),
}
NUMBER = "(a: byte, b: byte, c: byte, d: byte, e: byte)"
EXTERNAL |= {
    name: (module, name + rest)
    for module, names in {
        "fraction": {
            **dict.fromkeys("fr_add fr_sub fr_mul fr_div fr_negate".split(), "()"),
            "fr_from": "(n: word)",
            "fr_signed": "(n: word)",
            "fr_whole": "(): word",
            "fr_compare": "(wanted: byte)",
        },
        "functions": dict.fromkeys(["fr_pow", *("fr_" + f for f in FUNCTIONS)], "()"),
        "fractext": {"fr_format": "(decimals: byte): byte"},
        "fractcall": {
            **dict.fromkeys("fr_begin fr_page fr_part fr_abs fr_blank".split(), "()"),
            **dict.fromkeys("fr_not fr_and fr_or".split(), "()"),
            **dict.fromkeys(
                "fr_fault fr_tenths fr_ended fr_letter".split(), "(): byte"
            ),
            **dict.fromkeys("fr_load fr_second fr_keep".split(), "(p: page, at: byte)"),
            **dict.fromkeys(["fr_value", "fr_other"], NUMBER),
            "fr_accept": "(code: byte): byte",
        },
    }.items()
    for name, rest in names.items()
}
# What a file needs besides itself.
TOGETHER = ("fraction", "fractext", "fractcall")
# The routine of an operator, and what fr_compare takes.
FRACTION_OPS = {"+": "add", "-": "sub", "*": "mul", "/": "div", "^": "pow"}
FRACTION_OPS |= {"and": "and", "or": "or"}
COMPARE = {"==": 0, "<": 1, ">": 2, "!=": 128, ">=": 129, "<=": 130}


# Procedures for one array each. A is its name and B that of a second one.
PART = """proc char_A(at: word, left: byte): byte
    if left == 0
        return 32
    end
    return A[INDEX]
end"""
LAST = """    if left != 0
        byte last = A[checked_index(at + word(left) - 1)]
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
        A[checked_index(at)] = 32
        at += 1
        left -= 1
    end
    while left != 0
        A[checked_index(at)] = fr_letter()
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
            n = word(-n)
        end
    end
    at += word(left)
    byte c = 48
    while c != 32 or left != 0
        if c != 32 and left == 0
            refuse()
        end
        if c == 48
            c = 48 + byte(n mod 10)
            n = n / 10
        end
        at -= 1
        left -= 1
        A[checked_index(at)] = c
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
    byte last = A[checked_index(at + size - 1)]
    tape_head[3] = 0
    tape_head[4] = byte(size)
    tape_head[5] = byte(size shr 8)
    tape_head[6] = 0
    tape_head[7] = 0
    word next = at
    word left = size
    for zone = 25 to 38
        byte sum = 0
        for i = 0 to 255
            if left != 0
                sum += A[checked_index(next)]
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
                value = A[checked_index(at)]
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
    byte last = A[checked_index(at + size - 1)]
    word left = word(tape_head[4]) + word(tape_head[5]) * 256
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
            sum += byte(got)
            if left != 0
                A[checked_index(at)] = byte(got)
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


class Native:
    """Write native FAST, whose results equal those of the keyboard machine."""

    def __init__(self, program):
        self.program = program
        self.sends = any(line.op == "output" for line in program.lines)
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
        return page, f"{self.use('element')}({base}, {size}, {self.word(index)})"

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
                name = self.part("fraction", PARSE_FRACTION, symbol)
                first = given(self.word(start))
                return rows.append(
                    f"{name}({first}, {given(self.byte(count), 'byte')})"
                )
            kind = "signed" if signed(e) else "from"
            rows.append(f"fr_{kind}({given(self.word(e))})")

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

    # Expressions. word and byte return source of that type.

    def narrow(self, e):
        """Source of type byte, if the value always fits one."""
        if e[0] == "paren":
            return self.narrow(e[1])
        if e[0] == "number" and e[1] < 256:
            return str(e[1])
        if e[0] == "name" and e[1].kind == "byte":
            return self.name(e[1])
        if e[0] == "item" and e[1].kind not in ("words", "integers"):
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
        if op == "cut":
            return self.formula(args[0], True)
        if op in ("signed", "int"):
            return self.word(args[0])
        if op == "paren":
            return f"({self.word(args[0])})"
        if op == "abs":
            return f"word(abs({self.integer(args[0])}))"
        if op == "^":
            return f"{self.use('power')}({self.word(args[0])}, {self.word(args[1])})"
        if op == "parse":
            return f"{self.part('parse', PARSE, args[0][1])}({self.span(args[0])})"
        if op == "same":
            return self.same(*args)
        if op in PLAIN:
            a = self.integer(args[0])
            b = self.word(args[1]) if op == "sshr" else self.integer(args[1])
            return f"word({a} {PLAIN[op]} {b})"
        if op == "number":
            return str(args[0])
        if op == "name":
            return self.name(args[0])
        if op == "item":
            return self.item(e)
        if op == "random":
            return f"{self.use('pick')}({self.word(args[0])})"
        if op == "device":
            return f"{self.use('device')}({', '.join(map(self.byte, args))})"
        if op == "not":
            return f"word(not {self.word(args[0])})"
        if op == "neg":
            return f"word(-{self.word(args[0])})"
        if op in ("qmul", "norm"):
            return f"{self.use(op)}({self.word(args[0])}, {self.word(args[1])})"
        if op == "slt":
            a, b = map(self.word, args)
            a, b = map(self.integer, args)
            return f"word({a} < {b})"
        a, b = map(self.narrow, args)
        if not (a and b and op in (*COMPARISONS, "/", "mod", "and", "or", "xor")):
            a, b = map(self.word, args)
        return f"word({a} {op} {b})"

    def integer(self, e):
        if e[0] == "paren":
            return self.integer(e[1])
        n = with_sign(e[1]) if e[0] == "number" else self.word(e)
        return f"integer({n})"

    def span(self, part):
        return f"{self.word(part[2])}, {self.byte(part[3])}"

    def helper(self, name, source):
        """Keep a procedure that belongs to an array, and what it calls."""
        if name not in self.extra:
            self.extra[name] = source
            for other in (*HELPERS, *CELLS, *EXTERNAL):
                if re.search(rf"\b{other}\b", source):
                    self.use(other)
        return name

    def part(self, name, source, symbol):
        array = self.name(symbol)
        self.char(array, "checked_index(at)")
        source = re.sub(r"\bA\b", array, source).replace("_A(", f"_{array}(")
        return self.helper(f"{name}_{array}", source)

    def char(self, array, index):
        source = re.sub(r"\bA\b", array, PART).replace("_A(", f"_{array}(")
        self.helper(f"char_{array}", source.replace("INDEX", index))

    def same(self, op, part, other):
        touch = ""
        if other[0] == "text":
            text = other[1] or " "
            b = self.texts.setdefault(text, f"text{len(self.texts)}")
            self.char(b, "byte(at)")
            second = f"0, {len(other[1])}"
        else:
            b = self.name(other[1])
            self.char(b, "checked_index(at)")
            touch = LAST.replace("A[", f"{b}[").replace("last", "end_")
            touch = touch.replace("left", "size").replace("at +", "other +")
            second = self.span(other)
        a = self.name(part[1])
        self.char(a, "checked_index(at)")
        name = f"same_{a}__{b}"
        source = SAME.replace("TOUCH", touch).replace("same_A_B", name)
        source = source.replace("char_A", "char_" + a).replace("char_B", "char_" + b)
        self.helper(name, re.sub(r"\bA\b", a, source))
        text = f"{name}({self.span(part)}, {second})"
        return text if op == "==" else f"word({text} == 0)"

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
        if symbol in self.homes:
            page, at = self.fixed(target)
            self.add(self.formula(e[1]))
            return self.call("fr_keep", page, at)
        text = self.name(symbol) if target[0] == "name" else self.item(target)
        value = self.byte(e) if symbol.kind in ("byte", "bytes") else self.word(e)
        self.add(f"{text} = {value}")

    def fixed(self, target):
        """The place of a fraction, before the value is worked out."""
        page, at = self.spot(target)
        if not at.isdigit():
            name = self.fresh("at")
            self.add(f"byte {name} = {at}")
            at = name
        return page, at

    def set(self, symbol, text):
        value = text if symbol.kind == "byte" else f"word({text})"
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

    def do_tell(self, symbol, start, count, e):
        if e[0] == "fraction":
            at, left = self.fresh("at"), self.fresh("left")
            self.add(f"word {at} = {self.word(start)}")
            self.add(f"byte {left} = {self.byte(count)}")
            self.add(self.formula(e[1]))
            name = self.part("digits", TELL_FRACTION, symbol)
            return self.add(f"{name}({at}, {left})")
        name = self.part("tell", TELL, symbol)
        span = self.span(("slice", symbol, start, count))
        minus = int(e[0] == "signed")
        self.add(f"{name}({span}, {self.word(e)}, {minus})")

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
        self.store(target, (op, target, ("paren", e)))

    def do_declare(self, symbol, e, depth):
        """Give a variable its cells here if nothing can read it before."""
        if self.local(symbol) and (e or not symbol.owner) and depth == self.base:
            self.placed.add(symbol)
            value = "0"
            if e:
                value = self.byte(e) if symbol.kind == "byte" else self.word(e)
            self.add(f"{self.type(symbol)} {self.name(symbol)} = {value}")
        elif e:
            self.store(("name", symbol), e)

    def type(self, symbol):
        """An integer is kept as a word. The operators know its sign."""
        kind = symbol.kind.removesuffix("s")
        return "word" if kind == "integer" else kind

    def local(self, symbol):
        return symbol.kind in SCALARS and symbol.users <= {symbol.owner}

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
        first, last = self.name(counter), end
        if counter.kind == "integer":
            first, last = f"integer({first})", f"integer(word({end}))"
        self.add(f"if {first} <= {last}")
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
        params = ", ".join(f"{self.name(p)}: {self.type(p)}" for p in symbol.params)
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
                if e[0] == "fraction":
                    self.print_fraction(e, width)
                    continue
                width = self.byte(width) if width else "0"
                show = self.use("show_signed" if e[0] == "signed" else "show")
                self.add(f"{show}({self.word(e)}, {width})")

    def print_fraction(self, e, width):
        """A width such as 8.3 also has the decimals."""
        self.add(self.formula(e[1]))
        if not width or width[0] == "number":
            return self.call("show_fraction", 255, width[1] & 255 if width else 0)
        slot, size, places = (
            self.slot("shown"),
            self.fresh("size"),
            self.fresh("places"),
        )
        self.call("fr_keep", slot)
        self.add(f"byte {size} = {self.byte(width)}")
        cut = width[0] == "cut"
        self.add(f"byte {places} = {self.use('fr_tenths') + '()' if cut else 255}")
        self.call("fr_load", slot)
        self.call("show_fraction", places, size)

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
        if symbol in self.homes:
            self.call("input_fraction")
            return self.call("fr_keep", *self.homes[symbol])
        kind = "integer" if symbol.kind == "integer" else "number"
        text = self.use("input_" + kind) + "()"
        text = f"byte({text})" if symbol.kind == "byte" else text
        self.add(f"{self.name(symbol)} = {text}")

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
        self.add(f"{name}({self.word(start)}, {self.word(count)})")

    def do_save(self, text, *part):
        self.add(self.file("title_", TITLE, text, COPY_NAME) + "()")
        self.cassette("save", SAVE, *part)

    def do_load(self, text, *part):
        self.add(self.file("find_", FIND, text, SAME_NAME) + "()")
        self.cassette("load", LOAD, *part)

    def do_rewind(self):
        state = self.fresh("state")
        self.add(f"byte {state} = {self.use('tape_ready')}()")
        self.add(f"{self.use('tape_move')}(15)")

    def do_key(self, symbol):
        self.set(symbol, self.use("next_key") + "()")

    def do_poll(self, symbol):
        self.set(symbol, self.use("poll_key") + "()")

    def do_wait(self, e):
        self.add(f"{self.use('pause')}({self.word(e)})")

    def do_output(self, e):
        self.use("send")
        self.add(f"{self.use('paper')} = {self.byte(e)} xor 5")

    def do_at(self, row, column):
        name = "travel" if self.sends else "place"
        self.add(f"{self.use(name)}({self.byte(row)}, {self.byte(column)})")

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
            if s.kind in ("bytes", "words", "integers"):
                first.append(f"{self.type(s)} {name}[{s.size}]")
                i = self.fresh("i")
                if s.size > 256:
                    start += [f"word {i} = 0", f"while {i} < {s.size}"]
                    start += [f"{name}[checked_index({i})] = 0", f"{i} += 1", "end"]
                    continue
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
            i = self.fresh("i")
            start += [f"for {i} = 0 to 255", f"fractions{page}[{i}] = 0", "end"]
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
            if name in self.used and name != "send"
            for row in text.splitlines()
        ]
        helpers += [row for text in self.extra.values() for row in text.splitlines()]
        rows = [
            *((t, 0) for t in helpers),
            *self.procedures,
            *((t, 0) for t in ("proc main()", *start)),
            *self.main,
            ("end", 0),
        ]
        if self.sends:
            rows = [(re.sub(r"\bput\(", "send(", t), n) for t, n in rows]
            send = HELPERS["send"].splitlines()
            rows = [*((t, 0) for t in send), *rows]
        rows = [*((t, 0) for t in (*external, *first)), *rows]
        return (
            "\n".join(t for t, _ in rows) + "\n",
            {i: line for i, (_, line) in enumerate(rows, 1)},
            self.names,
        )

    def modules(self):
        found = {EXTERNAL[name][0] for name in self.used & set(EXTERNAL)}
        return found | set(TOGETHER) if found & {*TOGETHER, "functions"} else found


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


def prepare(spec, libraries):
    """Compile a common program. A native project stays as it is."""
    entry = spec["entry"]
    if not entry.endswith((".fast", ".fi")) or entry not in spec["files"]:
        return spec
    text = spec["files"][entry]
    if entry.endswith(".fast") and re.search(
        r"(?m)^\s*(?:proc\s+main\s*\(|import\s+|extern\s+|segment\s*(?://|$))", text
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
