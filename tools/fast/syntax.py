"""Line-oriented statements and precedence climbing expressions."""

import re
from dataclasses import dataclass

PREC = {
    op: i
    for i, group in enumerate(
        ("or", "xor", "and", "= <> < > <= >=", "shl shr", "+ -", "* / mod"), 1
    )
    for op in group.split()
}
TYPES = ("byte", "word", "bool", "page", "integer", "sbyte", "long", "fixed", "decimal")
NAME = r"[A-Za-z_]\w*"
LEX = re.compile(
    r"0x[\da-fA-F]+(?:_[\da-fA-F]+)*|0b[01]+(?:_[01]+)*|\d+\.\d+|\d+(?:_\d+)*"
    r"|[A-Za-z_]\w*|==|!=|<>|<=|>=|\S"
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
            x = ("not", read(8)) if op == "not" else ("neg", read(8))
        elif "." in op:
            x = ("fraction", op)
        elif op[0].isdigit():
            x = int(op.replace("_", ""), 0 if op[:2] in ("0x", "0b") else 10)
            if x >= 10**16:
                raise ValueError("literal exceeds decimal")
        elif re.fullmatch(NAME, op):
            x = op
            if tokens and tokens[-1] == ".":
                pop()
                x += "." + pop()
            elif tokens and tokens[-1] == "(":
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
                x = ("index", op, read())
                while tokens and tokens[-1] == ",":
                    pop()
                    x += (read(),)
                pop("]")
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
# Text and what lies between texts. A comment ends at the end of the line.
QUOTED = re.compile(r'"[^"]*"|(//)|.')
SPACES = re.compile(r'("[^"]*")|\s+')


def uncommented(line):
    for m in QUOTED.finditer(line):
        if m[1]:
            return line[: m.start()]
    return line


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


def table_values(text, kind):
    low, high = (-128, 127) if kind == "sbyte" else (0, 255)
    values = []
    for item in re.findall(r'(?:"[^"]*"|[^,])+|(?<=,)(?=,|$)', text):
        item = item.strip()
        if re.fullmatch(r'"[^"]+"', item):
            for c in item[1:-1]:
                if c not in SCREEN:
                    raise ValueError(f"the display has no character {c}")
                values.append(32 + SCREEN.index(c))
            continue
        if not re.fullmatch(r"-?(0x[\da-fA-F_]+|0b[01_]+|\d[\d_]*)", item):
            raise ValueError(
                "expected a number in the table, got " + (item or "nothing")
            )
        n = int(item, 0 if "x" in item or "b" in item else 10)
        if not low <= n <= high:
            hint = ", declare it as name: sbyte" if n < 0 and kind != "sbyte" else ""
            raise ValueError(f"table value {n} is outside {low}..{high}{hint}")
        values.append(n & 255)
    return tuple(values)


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
            if m := re.fullmatch(r"record (\w+)\((.+)\)", s):
                fields = []
                for part in m[2].split(","):
                    field, kind = map(str.strip, part.split(":"))
                    if not re.fullmatch(NAME, field) or kind not in TYPES:
                        raise ValueError("invalid record field")
                    fields.append((field, kind))
                item = ("decl", m[1], "record", tuple(fields), None)
            elif m := re.fullmatch(
                r"table (\w+)(?:\s*:\s*(byte|sbyte))?\s*=\s*(.+)", s
            ):
                typ = "signed_table" if m[2] == "sbyte" else "table"
                item = ("decl", m[1], typ, table_values(m[3], m[2]), None)
            elif m := re.fullmatch(
                r"(byte|word|bool|page|const|integer|sbyte|long|fixed|decimal|string) (\w+)(?:\[([\d, ]+)\])?(?:\s*=\s*(.+))?",
                s,
            ):
                typ, name, size, val = m.groups()
                item = (
                    "decl",
                    name,
                    typ,
                    tuple(map(int, size.split(",")))
                    if size and "," in size
                    else int(size)
                    if size
                    else None,
                    expr(val) if val else None,
                )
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
            elif m := re.fullmatch(r"for (\w+)\s*=\s*(.+?) (to|downto) (.+)", s):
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
                r"(\w+(?:\.\w+|\[.+?\])?)\s*([+\-*/]?)=(?!=)\s*(.+)", s
            ):
                lhs, op, rhs = m.groups()
                lhs, rhs = expr(lhs), expr(rhs)
                item = ("set", lhs, (op, lhs, rhs) if op else rhs)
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
            m = re.fullmatch(rf"proc ({NAME})\((.*)\)(?:\s*:\s*(\w+))?", s)
            if not m:
                raise ValueError("expected procedure")
            name, params, result = m.groups()
            args = []
            for p in params.split(",") if params.strip() else []:
                a, t = map(str.strip, p.split(":"))
                if t not in TYPES or not re.fullmatch(NAME, a):
                    raise ValueError("bad parameter")
                args.append((a, t))
            if result and result not in TYPES:
                raise ValueError("unknown result type")
            if name in procs:
                raise ValueError("duplicate procedure " + name)
            if other := next((p for p in procs if p.lower() == name.lower()), None):
                raise ValueError(f"{name} differs from {other} only by case")
            body, end = block()
            if end != "end":
                raise ValueError("expected end")
            procs[name] = Procedure(name, args, result, body, line)
        return globals, procs
    except ValueError as exc:
        raise ValueError(f"line {n}: {exc}") from exc
