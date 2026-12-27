"""Readable source fixtures. The spelling tables are independent of the controls."""

import re
from pathlib import Path

from ...fast.minimal import Parser

# The first field maps the benchmark ABI (fixture cells) to names in source.
EXAMPLE_ROOT = Path(__file__).resolve().parents[3] / "examples/fast/common"
APPLICATIONS = {
    "sum": "X:total I:index",
    "multiply": "A:left B:right",
    "fibonacci": "A:prev B:next T:temp I:stepper",
    "gcd": "A:left B:right",
    "primes": "N:limit C:count D:divisor R:remain",
    "sieve": "C:count I:prime J:multiple A:marked",
    "sort": "A:values N:size I:index J:prior T:temp",
    "checksum": "S:sum I:index A:buffer",
    "calculator": "X:left Y:right K:op",
    "game": "S:secret X:guess",
    "decimal": "A:large B:small C:total",
    "mandelbrot": "V:imag R:row U:real C:column X:x Y:y N:steps T:product F:escaped A:top B:bottom K:pixel",
}


def common(key):
    return (EXAMPLE_ROOT / (key + ".fi")).read_text()


def undeclared(key):
    """The study compares the notation, so it drops optional declarations."""
    text = common(key)
    text = re.sub(r"(?m)^\s*(?:word|decimal) \w+\n|^byte \w+\[256\]\n", "", text)
    return re.sub(r"(?m)^(\s*)word (?=\w+ = )", r"\1", text)


SAMPLES = {
    **{
        k: (
            abi,
            ";".join(row.strip() for row in undeclared(k).splitlines()),
        )
        for k, abi in APPLICATIONS.items()
    },
    "divisor": (
        "N:number D:factor Q:quot",
        "factor = 1;repeat;factor += 1;quot = number / factor;until quot * factor == number",
    ),
    "lcm": (
        "A:left B:right C:upper D:lower Q:quot R:remain X:lcm",
        "upper = left;lower = right;repeat;quot = upper / lower;remain = upper - lower * quot;if remain != 0;upper = lower;lower = remain;end;until remain == 0;lcm = left / lower * right",
    ),
    "chebyshev": (
        "N:degree X:x A:curr I:order B:prev T:next",
        "curr = 1;order = 0;prev = 0;repeat;next = x * curr * 2 - prev;order += 1;if order <= degree;prev = curr;curr = next;end;until order > degree",
    ),
    "hermite": (
        "N:degree X:x A:curr I:order B:prev T:next",
        "curr = 1;repeat;next = curr * x - prev * order;prev = curr;curr = next;order += 1;until order >= degree",
    ),
    "cross": (
        "A:ax B:ay C:az D:bx E:by F:bz X:cx Y:cy Z:cz",
        "cx = ay * bz - az * by;cy = az * bx - ax * bz;cz = ax * by - ay * bx",
    ),
    "dot": ("A:ax B:ay C:az D:bx E:by F:bz X:dot", "dot = ax * bx + ay * by + az * bz"),
    "norm2": ("A:x B:y X:squared", "squared = x * x + y * y"),
    "table": ("I:index A:table", "for index = 1 to 30;table[index] = index;end"),
    "maze-direction": (
        "S:seed X:state D:turn",
        "state = seed * 7;state = state - state / 997 * 997;turn = state * 4 / 997",
    ),
}
for k, body in {
    "maze-position": "row = (cell - 1) / 15;col = cell - row * 15 + 1;row += 1",
    "laser-position": "row = (cell - 1) / 16;col = cell * 3 - row * 48 - 5;row += 1",
    "junkyard-position": "row = cell / 25;col = (cell - row * 25) * 2 + 1",
    "chess-square": "row = cell / 10;col = cell - 10 * row + 34",
}.items():
    SAMPLES[k] = ("P:cell R:row C:col", body)
for op, k, sort in [("<=", "maximum", "descending"), (">=", "minimum", "ascending")]:
    SAMPLES[k] = (
        "H:last L:first N:size I:index T:saved A:data",
        f"last = first + size - 1;index = first + 1;saved = data[first];while index <= last;if data[first] {op} data[index];data[first] = data[index];end;index += 1;end",
    )
    SAMPLES[sort] = (
        "H:last L:first N:size S:start I:left J:right T:temp A:data",
        f"last = first + size - 1;start = first;left = first;right = start + 1;repeat;while right <= last;if data[left] {op} data[right];temp = data[right];data[right] = data[left];data[left] = temp;end;right += 1;end;left += 1;right = left + 1;until left > last",
    )

EXTRA = {
    "locals": "proc add(amount);let twice = amount * 2;total += twice;end;total = 0;call add(3);call add(4);print total",
    "nested": "const side = 0b10 + 0x2;total = 0;for row = 1 to side;for col = 1 to side;if col != row;total += col;end;end;end;print total",
}


def source(key, dialect):
    if key in APPLICATIONS and dialect == "minimal":
        return undeclared(key)
    text = EXTRA[key] if key in EXTRA else SAMPLES[key][1]
    rows = text.split(";")
    stack = []
    out = []
    if dialect == "systems":
        slots = Parser("minimal").parse("\n".join(rows)).slots
        # The systems variant explicitly declares inputs and zero-initialized storage.
        for var in slots:
            if (
                "." in var
                or "proc " + var + "(" in text
                or "byte " + var + ";" in text
                or key == "decimal"
            ):
                continue
            if var + "[" in text:
                out.append("byte " + var + "[256]")
            else:
                first = next(r for r in rows if re.search(rf"\b{var}\b", r))
                if not first.startswith(
                    (var + " = ", "input " + var, "key " + var, "for " + var + " ")
                ):
                    out.append("word " + var)
    known = {r.split()[1] for r in out}
    for i, row in enumerate(rows, 1):
        op, *tail = row.split(" ", 1)
        if op in ("else", "end", "until"):
            closer = stack.pop()
        depth = len(stack)
        opening = op in ("if", "while", "for", "repeat", "proc", "else")
        if opening:
            stack.append("if" if op == "else" else op)
        prefix = ""
        if dialect == "basic":
            prefix = f"{(4 if key in EXTRA else 2) * i} "
            if op == "if":
                row += " then"
            if op == "end":
                row += " " + closer
            row = row.replace("==", "=").replace("!=", "<>").upper()
        if dialect == "systems":
            if op in ("input", "key"):
                row = f"{tail[0]} = {op}()"
            if op in ("print", "put", "dprint", "bcdadd", "bcdsub"):
                row = f"{op}({tail[0]})"
            if op == "for":
                row = row.replace(" = ", " in ").replace(" to ", "..=")
                known.add(tail[0].split()[0])
            if op == "byte":
                known.add(tail[0])
            if m := re.match(r"^(\w+) = ", row):
                if m[1] not in known:
                    row = "word " + row
                known.add(m[1])
            if op == "end":
                row = "}"
            if op in ("else", "until"):
                row = "} " + row
            if opening:
                row += " {"
        out.append(prefix + "    " * depth + row)
    return "\n".join(out) + "\n"
