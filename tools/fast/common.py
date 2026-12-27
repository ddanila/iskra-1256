"""Portable lowering of common FAST for the native linker and the keyboard editor."""

import re

from .exits import lower
from .minimal import PREC, Parser, require

# Keyboard tokens to native operators.
SPELLING = {"=": "==", "#": "!="}

# Functions are included only if the program uses them. All of them run
# on the guest CPU, including the decimal conversion used by PRINT.
HELPERS = {
    "input_number": """proc input_number(): word
    word n=0
    byte k=read_key()
    while k!=81
        n=n*10+word(k)
        k=read_key()
    end
    return n
end""",
    "show": """proc show(n: word)
    byte started=0
"""
    + "".join(
        f"""    byte d{scale}=0
    while n>={scale}
        d{scale}+=1
        n-={scale}
    end
    if d{scale} or started
        put(48+d{scale})
        started=1
    end
"""
        for scale in [10000, 1000, 100, 10]
    )
    + """    put(48+byte(n))
    put(13)
    put(10)
end""",
    "qmul": """proc qmul(x: word, y: word): word
    long p=long(integer(x))*long(integer(y))
    return word(p/4096)
end""",
    "norm": """proc norm(a: word, b: word): word
    long x=long(integer(a))
    long y=long(integer(b))
    if x>8192 or x< -8192 or y>8192 or y< -8192
        return 1
    end
    return word(x*x+y*y>67108864)
end""",
}


def native_source(text, strict=True):
    """Render native IR input with one original line per emitted statement."""
    program = Parser(strict=strict, resident=False).parse(text)
    declarations = {}
    source_names = {}
    functions = []
    main = []
    body = main
    blocks = []
    narrow = set()
    used = {}

    def helper(k):
        used[k] = True
        return k

    def add(s):
        body.append((s, stmt.line))

    def var(x, kind="word"):
        # Prefix user variables so a name such as main or show cannot shadow
        # a compiler helper. Escape underscores before encoding the local scope separator.
        symbol = "fi_" + x.replace("_", "_u").replace(".", "_p")
        source_names[symbol] = x
        declarations.setdefault(
            symbol,
            (kind + " " + symbol + ("[256]" if kind == "byte" else "=0"), stmt.line),
        )
        return symbol

    def take():
        return tokens.pop(0)

    def peek():
        return tokens[0] if tokens else ""

    def ref(x):
        if peek() != "[":
            return var(x)
        take()
        v = var(x, "byte")
        index = expression()
        require(take() == "]", "index")
        return f"{v}[checked_index({index})]"

    def expression(low=1):
        a = take()
        if a == "(":
            left = expression()
            require(take() == ")", "parenthesis")
        elif a in ("-", "NOT"):
            left = f"({a.lower()} {expression(8)})"
        elif a.isdigit():
            left = f"word({a})"
        else:
            left = ref(a)
            if "[" in left:
                left = f"word({left})"
        while PREC.get(peek().lower() if peek() != "#" else "!=", 0) >= low:
            op = take().lower()
            right = expression(PREC["!=" if op == "#" else op] + 1)
            if op in ("qmul", "norm"):
                left = f"{helper(op)}({left},{right})"
            elif op == "slt":
                left = f"word(integer({left})<integer({right}))"
            else:
                left = f"word({left} {SPELLING.get(op, op)} {right})"
        return left

    def step(loop):
        _, v, limit, flag = loop
        for s in [f"if {v}=={limit}", flag + "=0", "else", v + "+=1", "end"]:
            add(s)

    def store(dst, rhs):
        if dst in narrow or "[" in dst:
            rhs = f"byte({rhs})"
        add(f"{dst}={rhs}")

    for stmt in program.statements:
        tokens = stmt.tokens.copy()
        op = take()
        if op == "BYTE":
            dst = var(take())
            narrow.add(dst)
            store(dst, dst)
        elif op == "PRINT":
            add(f"{helper('show')}({expression()})")
        elif op == "PUT":
            add(f"put(byte({expression()}))")
        elif op in ("INPUT", "KEY"):
            store(
                var(take()),
                "read_key()" if op == "KEY" else helper("input_number") + "()",
            )
        elif op == "PROC":
            body = functions
            add(f"proc user_{take()}()")
            blocks.append((op,))
        elif op == "CALL":
            add(f"user_{take()}()")
        elif op in ("IF", "WHILE", "REPEAT"):
            add(op.lower() + (" " + expression() if tokens else ""))
            blocks.append((op,))
        elif op == "ELSE":
            add("else")
        elif op in ("BREAK", "CONTINUE"):
            loop = next(b for b in reversed(blocks) if b[0] != "IF")
            if op == "CONTINUE" and loop[0] == "FOR":
                step(loop)
            add(op.lower())
        elif op == "UNTIL":
            blocks.pop()
            add("until " + expression())
        elif op == "FOR":
            v = var(take())
            require(take() == "=", "loop")
            start = expression()
            require(take() == "UNTIL", "loop limit")
            limit = f"lim{stmt.number}"
            flag = f"active{stmt.number}"
            add(f"word {limit}=" + expression())
            store(v, start)
            add(f"byte {flag}={v}<={limit}")
            add("while " + flag)
            blocks.append((op, v, limit, flag))
        elif op == "END":
            b = blocks.pop()
            if b[0] == "FOR":
                step(b)
            add("end")
            if b[0] == "PROC":
                body = main
        elif op in ("DEC", "BCDADD", "BCDSUB", "DPRINT"):
            dst = var(take(), "decimal")
            if op == "DPRINT":
                for i in reversed(range(16)):
                    add(f"put(48+digit({dst},{i}))")
                add("put(13)")
                add("put(10)")
            else:
                take()
                if op == "DEC":
                    add(dst + "=" + take())
                else:
                    x = var(take(), "decimal")
                    take()
                    add(
                        dst
                        + "="
                        + x
                        + ("+" if op == "BCDADD" else "-")
                        + var(take(), "decimal")
                    )
        else:
            dst = ref(op)
            require(take() == "=", "assignment")
            store(dst, expression())
        require(not tokens, f"line {stmt.line}: unexpected operand")
    lines = [
        *declarations.values(),
        *((line, 0) for k in used for line in HELPERS[k].splitlines()),
        *functions,
        ("proc main()", 0),
        *main,
        ("end", 0),
    ]
    imports = []
    for call, signature in [
        ("put", "put(code: byte)"),
        ("read_key", "read_key(): byte"),
    ]:
        if any(call + "(" in line for line, _ in lines):
            imports.append(("extern proc " + signature, 0))
    lines = imports + lines
    return (
        "\n".join(line for line, _ in lines) + "\n",
        dict(enumerate((n for _, n in lines), 1)),
        source_names,
    )


def prepare(spec, libraries):
    """Adapt only implicit-main source. Preserve existing explicit native projects."""
    entry = spec["entry"]
    if not entry.endswith((".fast", ".fi")) or entry not in spec["files"]:
        return spec
    text = spec["files"][entry]
    if entry.endswith(".fast") and re.search(
        r"(?m)^\s*(?:proc\s+main\s*\(|import\s+|extern\s+)", text
    ):
        return spec
    try:
        code, origins, source_names = native_source(text, spec.get("strict", True))
    except ValueError as exc:
        raise ValueError(f"{entry}:" + re.sub("^line ", "", str(exc))) from exc
    files = {**spec["files"], entry: code}
    for name, proc in (("display", "put"), ("keyboard", "read_key")):
        if f"extern proc {proc}(" in code:
            files.setdefault(name + ".asm", libraries[name])
    return dict(spec, files=files, _minimal=(text, origins, source_names))


def interactive(text, keys, strict=True):
    """Lower to contacts, keeping allocation and compilation on the machine."""
    program = lower(Parser(strict=strict).parse(text))
    names = {}
    aliases = {}
    arrays = []
    decimals = []
    procedures = []
    origins = {}
    stream = []
    pages = [0] * 4
    previous = 0
    for stmt in program.statements:
        tokens = stmt.tokens
        origins[stmt.number] = stmt.line
        row = [] if stmt.number == previous + 2 else list(map(int, str(stmt.number)))
        previous = stmt.number
        stored = 2
        for i, t in enumerate(tokens):
            if t in program.slots:
                if t not in aliases:
                    alias = t
                    if not re.fullmatch("[a-z]{1,8}", t):
                        alias = next(
                            "zz" + c
                            for c in "abcdefghijklmnopqrstuvwxyz"
                            if "zz" + c not in program.slots and "zz" + c not in names
                        )
                    aliases[t] = alias
                    names[alias] = t
                row.extend(keys[c.upper()] for c in aliases[t])
                if tokens[i + 1 : i + 2] == ["["] and t not in arrays:
                    arrays.append(t)
                if tokens[0] == "PROC":
                    procedures.append(t)
                if (
                    tokens[0] in ("DEC", "DPRINT", "BCDADD", "BCDSUB")
                    and t not in decimals
                ):
                    decimals.append(t)
            elif t.isdigit():
                row.extend(map(int, t))
                stored += len(t) - 1
            else:
                row.append(keys[t])
            stored += 1
        # Save typing when the ROM can expand this update on its own.
        if (
            len(tokens) == 5
            and tokens[0] in aliases
            and tokens[1] == "="
            and tokens[2] == tokens[0]
            and tokens[3] in ("+", "-", "*", "/")
            and (tokens[4].isdigit() or tokens[4] in aliases)
        ):
            start = len(aliases[tokens[0]]) + (
                0 if row[0] > 9 else len(str(stmt.number))
            )
            row[start : start + 2 + len(aliases[tokens[0]])] = [
                keys[tokens[3]],
                keys["="],
            ]
        require(len(row) <= 63, f"line {stmt.line}: more than 63 key contacts")
        for page in range(4):
            if pages[page] + stored <= 255:
                pages[page] += stored
                break
        else:
            raise ValueError(f"line {stmt.line}: source full")
        require(
            pages[3] + sum(len(k) + 1 for k in names) <= 255,
            f"line {stmt.line}: source and names full",
        )
        stream.extend([*row, 81])
    return dict(
        contacts=stream,
        names=names,
        arrays=arrays,
        decimals=decimals,
        procedures=procedures,
        origins=origins,
    )


def import_numbered(text, keys):
    """Recover the token boundaries of old single-letter keyboard listings."""
    rows = []
    words = sorted(
        (k for k in keys if k.isalpha() and len(k) > 1), key=len, reverse=True
    )
    for line in text.upper().splitlines():
        if not line.strip():
            continue
        row = re.findall(r"\d+|" + "|".join(words) + r"|<=|>=|\S", line)
        require(len(row) > 1 and row[0].isdigit(), "expected numbered program")
        if row[1] == "FOR":
            row = ["TO" if t == "UNTIL" else t for t in row]
        if row[1] in ("PROC", "CALL"):
            row.append("()")
        assignment = row[1] not in ("IF", "WHILE", "UNTIL", "PRINT", "PUT")
        for i, t in enumerate(row):
            if t == "=":
                if not assignment:
                    row[i] = "=="
                assignment = False
        rows.append(" ".join(row).lower().replace("#", "!="))
    result = "\n".join(rows) + "\n"
    parser = Parser()
    parser.parse(result)
    # Old listings have no word declarations. State them for the strict default.
    known = {r[2] for r in map(str.split, result.splitlines()) if r[1] == "byte"}
    declared = [
        f"byte {v}[256]" if kind == "array" else f"{kind} {v}"
        for v, kind in parser.kinds.items()
        if kind != "procedure" and v not in known
    ]
    return "".join(d.replace("scalar", "word") + "\n" for d in declared) + result
