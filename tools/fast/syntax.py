"""Line-oriented statements and precedence climbing expressions."""

import re
from dataclasses import dataclass

from .library import statement as screen_statement

PREC = {
    op: i
    for i, group in enumerate(
        ("or", "xor", "and", "= <> < > <= >= slt norm", "shl shr", "+ -", "* / mod qmul", "^"), 1
    )
    for op in group.split()
}
TYPES = ("byte", "word", "bool", "page", "integer", "sbyte", "long", "fixed", "decimal")
NAME = r"[A-Za-z_]\w*"
LEX = re.compile(
    r"0[xX][\da-fA-F]+(?:_[\da-fA-F]+)*|0[bB][01]+(?:_[01]+)*|\d+\.\d+|\d+(?:_\d+)*"
    r'|[A-Za-z_]\w*|==|!=|<>|<=|>=|"[^"]*"|\S'
)
# Operators keep one spelling in the tree, whatever the source notation.
EQUALITY = {"==": "=", "!=": "<>"}


@dataclass
class Procedure:
    name: str
    args: list
    result: str
    body: list
    line: int
    # Whether it stands before the segments and belongs to all of them.
    common: bool = False


def walk(node):
    if isinstance(node, (tuple, list)):
        yield node
        for child in node:
            yield from walk(child)


def expr(text):
    tokens = LEX.findall(text)
    if "=" in tokens:
        raise ValueError("= assigns a value, use == to compare")
    if "<>" in tokens:
        raise ValueError("use != instead of <>")
    tokens = [EQUALITY.get(t, t) for t in reversed(tokens)]

    def pop(expected=None):
        if not tokens or expected and tokens[-1] != expected:
            raise ValueError(f"expected {expected or 'expression'}")
        return tokens.pop()

    def read(low=0):
        op = pop()
        if op == "(":
            x = read()
            pop(")")
        elif op in ("not", "-"):
            x = ("not", read(9)) if op == "not" else ("neg", read(9))
        elif op[0] == '"':
            if len(op) != 3:
                raise ValueError("a text belongs in print, write, put or table")
            x = character(op[1])
        elif "." in op:
            x = ("fraction", op)
        elif op[0].isdigit():
            x = whole(op)
            if x >= 10**16:
                raise ValueError("literal exceeds decimal")
        elif re.fullmatch(NAME, op):
            x = op
            if tokens and tokens[-1] == ".":
                pop()
                x += "." + pop()
            if tokens and tokens[-1] == "(":
                pop()
                args = []
                if tokens and tokens[-1] != ")":
                    args.append(read())
                    while tokens and tokens[-1] == ",":
                        pop()
                        args.append(read())
                pop(")")
                x = ("call", op, *args)
            elif tokens and tokens[-1] == "[":
                pop()
                x = ("index", x, read())
                while tokens and tokens[-1] == ",":
                    pop()
                    x += (read(),)
                pop("]")
                if tokens and tokens[-1] == ".":
                    pop()
                    x = "index", f"{x[1]}.{pop()}", *x[2:]
        else:
            raise ValueError(f"unexpected {op}")
        while tokens and PREC.get(tokens[-1], -1) >= low:
            op = pop()
            x = (op, x, read(PREC[op] + 1))
        return x

    result = read()
    if tokens:
        raise ValueError("unexpected " + tokens[-1])
    return result


# The 7-bit codes of the display, from space. Latin and Cyrillic letters of the
# same shape have codes of their own.
SCREEN = (
    " !\"#¤%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^Ъ"
    "ЮАБЦДЕФГХИЙКЛМНОПЯРСТУЖВЬЫЗШЭЩЧ"
)


def character(c):
    if c not in SCREEN:
        raise ValueError(f"the display has no character {c}")
    return 32 + SCREEN.index(c)


# Text and what lies between texts. A comment ends at the end of the line.
QUOTED = re.compile(r'"[^"]*"|(//)|.')
SPACES = re.compile(r'("[^"]*")|\s+')


def uncommented(line):
    if "//" not in line:
        return line
    for m in QUOTED.finditer(line):
        if m[1]:
            return line[: m.start()]
    return line


def in_display_codes(source):
    """A source as a compiler on the Iskra reads it, with its texts in display codes."""

    def line(row):
        code = uncommented(row)
        if re.match(r'\s*(import|export)\s*"', code):
            # The name of a file is never shown.
            return row
        return (
            re.sub(
                '"([^"]*)"',
                lambda m: '"' + "".join(chr(character(c)) for c in m[1]) + '"',
                code,
            )
            + row[len(code) :]
        )

    return "\n".join(map(line, source.split("\n")))


def small(source):
    """A source in capital letters, as FAST Interactive writes it, in small ones."""
    lines = source.splitlines()
    if any(re.search("[a-z]", SPACES.sub(" ", uncommented(line))) for line in lines):
        return source
    fold = re.compile(r'"[^"]*"|//.*|[A-Z]+')
    return fold.sub(lambda m: m[0].lower() if m[0].isalpha() else m[0], source)


def logical_lines(source):
    """Yield numbered statements. A trailing comma continues on the next line."""
    held = None
    for n, line in enumerate(source.splitlines(), 1):
        # Any run of blanks outside a text counts as one space.
        text = SPACES.sub(lambda m: m[1] or " ", uncommented(line)).strip()
        if not text:
            continue
        first, start = held or (n, "")
        held = first, (start + " " + text).lstrip()
        if not text.endswith(","):
            yield held
            held = None
    if held:
        yield held


WHOLE = r"(?:0[xX][\da-fA-F_]+|0[bB][01_]+|\d[\d_]*)"


def whole(text):
    """A whole number, decimal, hexadecimal or binary."""
    digits = text.replace("_", "").lower()
    return int(digits, 0 if "x" in digits or "0b" in digits else 10)


def table_values(text, kind):
    low, high = (-128, 127) if kind == "sbyte" else (0, 255)
    values = []
    for item in re.findall(r'(?:"[^"]*"|[^,])+|(?<=,)(?=,|$)', text):
        item = item.strip()
        if re.fullmatch(r'"[^"]+"', item):
            values += map(character, item[1:-1])
            continue
        if not re.fullmatch(rf"-?{WHOLE}", item):
            raise ValueError(
                "expected a number in the table, got " + (item or "nothing")
            )
        n = whole(item)
        if not low <= n <= high:
            hint = ", declare it as name: sbyte" if n < 0 and kind != "sbyte" else ""
            raise ValueError(f"table value {n} is outside {low}..{high}{hint}")
        values.append(n & 255)
    return tuple(values)


def pieces(text, sign):
    """Split at a sign that stands outside texts and brackets."""
    parts, depth = [""], 0
    for token in re.findall(r'"[^"]*"|.', text):
        depth += token in "([" and token != ""
        depth -= token in ")]"
        if token == sign and not depth:
            parts.append("")
        else:
            parts[-1] += token
    return [part.strip() for part in parts]


def section(text):
    """The array, the first element and the number of elements in name[from : count]."""
    m = re.fullmatch(r"(\w+) ?\[(.+)\]", text)
    parts = pieces(m[2], ":") if m else ()
    return (m[1], *map(expr, parts)) if len(parts) == 2 else None


def shown(word, text):
    """What a statement for the screen or the keyboard says."""
    if word in ("print", "write", "put"):
        items = []
        for part in pieces(text, ",") if text else ():
            if re.fullmatch('"[^"]*"', part):
                for c in part[1:-1]:
                    character(c)
                items.append(("text", part[1:-1]))
            elif word == "put" and (cut := section(part)):
                items.append(("section", *cut))
            else:
                e, *width = pieces(part, ":")
                if len(width) > (word != "put"):
                    raise ValueError("unexpected :")
                items.append(("value", expr(e), expr(width[0]) if width else 0))
        return word, tuple(items)
    if word == "at":
        place = pieces(text, ",")
        if len(place) != 2:
            raise ValueError("at needs a row and a column")
        return word, *map(expr, place)
    if word in ("wait", "output"):
        return word, expr(text)
    if word == "input" and (cut := section(text)):
        return "ask", *cut
    if not re.fullmatch(NAME, text):
        raise ValueError(f"{word} needs a variable")
    return word, text


def parse(source):
    rows = list(logical_lines(source))[::-1]
    procs = {}
    globals = []
    n = 1

    def conditional(test):
        test = expr(test)
        body, end = block()
        other = []
        if end == "else":
            other, end = block()
        elif end.startswith("else if "):
            # The chain shares one end, which the innermost branch consumes.
            return "if", test, body, [(n, conditional(end[8:]))]
        if end != "end":
            raise ValueError("expected end")
        return "if", test, body, other

    def block():
        nonlocal n
        out = []
        while rows:
            n, s = rows.pop()
            if s in ("end", "else") or s.startswith(("until ", "else if ")):
                return out, s
            line = n
            if m := re.fullmatch(rf"record (\w+)(?:\[({WHOLE})\])?\((.+)\)", s):
                fields = []
                for part in m[3].split(","):
                    field, kind = map(str.strip, part.split(":"))
                    if not re.fullmatch(NAME, field) or kind not in TYPES:
                        raise ValueError("invalid record field")
                    fields.append((field, kind))
                item = ("decl", m[1], "record", tuple(fields), None)
                if m[2]:
                    item = ("decl", m[1], "records", (whole(m[2]), *fields), None)
            elif m := re.fullmatch(
                r"table (\w+)(?:\s*:\s*(byte|sbyte))?\s*=\s*(.+)", s
            ):
                typ = "signed_table" if m[2] == "sbyte" else "table"
                item = ("decl", m[1], typ, table_values(m[3], m[2]), None)
            elif m := re.fullmatch(
                r"(byte|word|bool|page|const|integer|sbyte|long|fixed|decimal|string) (\w+)(?:\[(%s(?:\s*,\s*%s)*)\])?(?:\s*=\s*(.+))?"
                % (WHOLE, WHOLE),
                s,
            ):
                typ, name, size, val = m.groups()
                item = (
                    "decl",
                    name,
                    typ,
                    tuple(map(whole, size.replace(" ", "").split(",")))
                    if size and "," in size
                    else whole(size)
                    if size
                    else None,
                    expr(val) if val else None,
                )
            elif s.startswith("fraction "):
                raise ValueError("fractions belong in the main file")
            elif found := screen_statement(s):
                item = shown(*found)
            elif s.startswith("if "):
                item = conditional(s[3:])
            elif s.startswith("while "):
                test = expr(s[6:])
                body, end = block()
                if end != "end":
                    raise ValueError("expected end")
                item = ("while", test, body, [])
            elif s in ("break", "continue", "restart", "segment"):
                item = (s,)
            elif s == "repeat":
                body, end = block()
                if not end.startswith("until "):
                    raise ValueError("expected until")
                item = ("repeat", expr(end[6:]), body, [])
            elif m := re.fullmatch(r"for (\w+(?:\.\w+)?)\s*=\s*(.+?) (to|downto) (.+)", s):
                name, a, d, b = m.groups()
                a, b = expr(a), expr(b)
                body, end = block()
                if end != "end":
                    raise ValueError("expected end")
                item = ("for", name, a, d, b, body)
            elif s.startswith("asm "):
                item = ("asm", s[4:])
            elif s == "return" or s.startswith("return "):
                item = ("return", expr(s[7:]) if s != "return" else None)
            elif m := re.fullmatch(
                r"(\w+(?:\.\w+)?(?:\[.+?\](?:\.\w+)?)?)\s*([+\-*/]?)=(?!=)\s*(.+)", s
            ):
                lhs, op, rhs = m.groups()
                lhs = expr(lhs)
                if isinstance(lhs, int):
                    raise ValueError("expected a variable before =")
                if not op and re.fullmatch('"(?:|[^"]{2,})"', rhs):
                    if not isinstance(lhs, tuple) or lhs[0] != "index" or len(lhs) != 3:
                        raise ValueError("only a byte array takes text")
                    item = ("copy", lhs, rhs[1:-1])
                else:
                    rhs = expr(rhs)
                    if op:
                        # The right side is an expression of its own. This also tells
                        # an update from a sum that names the element itself.
                        marked = isinstance(rhs, tuple) or isinstance(lhs, tuple)
                        own = ("own", rhs) if marked else rhs
                        rhs = op, lhs, own
                    item = ("set", lhs, rhs)
            else:
                e = expr(re.sub(r"^call\s+(?=\w)", "", s))
                if not isinstance(e, tuple) or e[0] != "call":
                    raise ValueError("expected statement")
                item = ("do", e)
            out.append((line, item))
        return out, ""

    def head():
        """The optional global declarations before the procedures."""
        nonlocal rows
        first = next(
            (i for i, r in enumerate(reversed(rows)) if r[1].startswith("proc ")),
            len(rows),
        )
        rest = rows[: len(rows) - first]
        rows = rows[len(rows) - first :]
        found, end = block()
        if end or any(x[0] not in ("decl", "segment") for _, x in found):
            raise ValueError("expected global declaration")
        rows = rest
        return found

    try:
        globals = head()
        while rows:
            if rows[-1][1] == "segment":
                for p in procs.values():
                    p.common = True
                globals += head()
                continue
            n, s = rows.pop()
            line = n
            m = re.fullmatch(rf"proc ({NAME})(?: ?\((.*)\))?(?:\s*:\s*(\w+))?", s)
            if not m:
                raise ValueError("expected procedure")
            name, params, result = m.groups()
            args = []
            for p in params.split(",") if (params or "").strip() else []:
                a, colon, t = map(str.strip, p.partition(":"))
                t = t if colon else "word"
                if t == "table" and name != "main":
                    t = "choice"
                elif t not in TYPES:
                    raise ValueError("bad parameter")
                if not re.fullmatch(NAME, a):
                    raise ValueError("bad parameter")
                args.append((a, t))
            if result and result not in TYPES:
                raise ValueError("unknown result type")
            if name in procs:
                raise ValueError("duplicate procedure " + name)
            if any(name in s[1:2] for _, s in globals):
                raise ValueError("duplicate name " + name)
            if other := next((p for p in procs if p.lower() == name.lower()), None):
                raise ValueError(f"{name} differs from {other} only by case")
            body, end = block()
            if end != "end":
                raise ValueError("expected end")
            procs[name] = Procedure(name, args, result, body, line)
        return globals, procs
    except ValueError as exc:
        raise ValueError(f"line {n}: {exc}") from exc
