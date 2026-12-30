"""Macros and placement for the resident ROM.

ACC is clear between macros. Every routine fits a 256-byte ROM page, and the
builder adds BANK before a call into the other half.

  set X a b ..   X = a + b + ..       inc X n, dec X n
  page a         select a RAM page    eq|ne|ge|lt X a label
  give a r       call routine r with a in ACC
  fail n         end with error n     quit n    return with error n
  cease n        end the work of the tape with error n
  go r           jump to another routine
  say "text"     print                texts n [..]  offsets in page n, 0 for none
Operands: a register, [An], a cell, a number, %statement, !operator,
#operand and @class of a contact.
"""

import json
import re
from collections import Counter

from ... import assembler
from .arithmetic import length, local
from .codes import CLASS, OPERAND, OPERATOR, STATEMENT

# Page zero. The translator's stack is 00..17, the arithmetic uses 30..35, and
# number output and the linker 70..7F.
CELLS = """raw quoted target target2 insert immediate
stepk paused ipo ipb valid seed seed2 nend nsave nrec
fresh prec items sliced
block ln ln2 last eo nest from from2 upto upto2 mute
origin made argc argo argp column held
depth opos unary begun sign paper""".split()
RAM = {n: 0x36 + i for i, n in enumerate(CELLS)}
# The tape works between statements, when the editor's cells are free, and a listing on
# tape translates nothing.
SHARED = dict(typing="quoted", mode="insert", naming="column")
SHARED |= dict(phase="begun", inproc="prec", which="items")
RAM |= {name: RAM[other] for name, other in SHARED.items()}
# A register takes a byte less than a cell each time. Each group serves in a part of the
# work where nothing else needs these, and a running program has other uses for most.
# The number of an error waits in A7. Only a translation and the arithmetic change that.
REGISTERS = dict(err="A7")
# A number that is shown
REGISTERS |= dict(width="BC", digits="BA")
# The scanner and the editor. A kind of name and the size of a page never meet.
REGISTERS |= dict(tok="BB", kind="BA", size="BA", len="BE", wp="BD")
# A program that is linked
REGISTERS |= dict(lineend="B0", linetail="B1", branched="B2")
# A line that is translated
REGISTERS |= dict(note="A0", signs="A5", inexact="B4", lv="B5")
REGISTERS |= dict(want="BD", slot="B2", block2="B3", newkind="B3")
# A line that is listed
REGISTERS |= dict(many="B4", prior="B5", nth="B6", begins="BB")
# The tape, once the drive is ready
REGISTERS |= dict(entire="A3", zones="BC", total="BE", togo="B4", togo2="B6")
assert max(RAM.values()) < 0x70, max(RAM.values())
PREFIX = {
    "%": STATEMENT,
    "!": OPERATOR,
    "#": OPERAND,
    "@": CLASS,
}

# What follows an error. Only the linker returns to its caller.
WAYS = dict(fail="go failed", quit="RET", cease="go tapeend")
HALF = 8192


class Pool:
    """Text, gathered into pages with a routine each to print it."""

    def __init__(self):
        # The first pages serve tables, where offset zero stands for no text.
        self.pages = [bytearray(1), bytearray(1)]
        self.found = {}

    def add(self, text, only=None):
        data = text.encode("ascii")
        # The end of a longer text will do.
        for other, (page, at) in self.found.items():
            if other.endswith(text) and only in (None, page):
                return page, at + len(other) - len(text)
        page = only
        if page is None:
            sizes = [len(p) + len(data) for p in self.pages] + [0]
            page = next(i for i, n in enumerate(sizes) if n <= 220)
            if page == len(self.pages):
                self.pages.append(bytearray())
        at = len(self.pages[page])
        self.found[text] = page, at
        self.pages[page] += data[:-1] + bytes([data[-1] | 128])
        return page, at

    def routines(self):
        for i, page in enumerate(self.pages):
            # A1 walks the page. The high bit marks the last character.
            yield (
                f"text{i}",
                """ADDI lo(chars)
ST A1
loop:
ADD A1
TABLE
ST BC
inc A1
ADD BC
ANDI 127
ST B0
CALL char
ADD BC
ANDI 128
BW1 loop
RET
chars:
.byte """
                + ",".join(map(str, page)),
            )


def load(x):
    if x[0] in PREFIX and len(x) > 1:
        x = str(PREFIX[x[0]][x[1:]])
    if x.isdigit():
        n = int(x)
        if n > 251:
            # A smaller byte with the same sum, and no borrow in place of a carry
            return f"SUBK {256 - n}"
        return "" if n == 0 else f"ADDK {n}" if n < 5 else f"ADDI {n}"
    return "ADD " + x


SHORT = re.compile(r"B[0-9A-F]|A[0-7]|\[A[0-7]\]")  # what SUB can take


def compared(cmd, x, y, label):
    """A branch. W2 is the carry of a sum, and no borrow after a difference."""
    if y[0] in PREFIX:
        y = str(PREFIX[y[0]][y[1:]])
    short = SHORT.fullmatch(x)
    if y.isdigit():
        n = int(y)
        if cmd == "lt":
            # Either n - 1 - x without a borrow, or 255 - x + n with a carry
            by = [load(str(n - 1)), "SUB " + x] if short else [load(x), "XORI 255"]
            return [*by, *([] if short else [load(y)]), "BW2 " + label]
        out = [load(x), load(str(256 - n)) if cmd == "ge" else f"XORI {n}"]
    elif cmd == "lt":
        out = [load(x), "XORI 255", load(y)]
        return [*out, "BW2 " + label]
    else:
        out = []
        if not SHORT.fullmatch(y):
            if short and cmd != "ge":
                x, y = y, x
            else:
                out = [load(y), "ST BF"]
                y = "BF"
        out += [load(x), "SUB " + y]
        if cmd != "ge":
            out.append("XORI 0")
    return [*out, dict(eq="BW1", ne="BNW1", ge="BW2")[cmd] + " " + label]


def shorter(text):
    """Test for zero with a borrow. Only 0 borrows for 1, and x from 0 unless it is 0."""
    # A branch over a jump first becomes the opposite branch.
    for one, other in (("BW1", "BNW1"), ("BNW1", "BW1")):
        over = rf"(?m)^{one} (\w+)\nJMP (\w+)\n\1:"
        text = re.sub(over, rf"{other} \2\n\1:", text)
    text = re.sub(r"(?m)^XORI 0\nBNW1 ", "SUBK 1\nBW2 ", text)
    # The row before has to leave ACC clear, and may be the branch of another test.
    test = re.compile(
        r"(?m)^((?:ST|PAGE|B|JMP|CALL).*|.*(?:\.ST .*|:))\n"
        r"ADD (B[0-9A-F]|A[0-7]|\[A[0-7]\])\nXORI 0\nBW1 "
    )
    while test.search(text):
        text = test.sub(r"\1\nSUB \2\nBW2 ", text)
    return text


def macro(body, pool):
    out = []
    body = re.sub(
        r"\b(" + "|".join(REGISTERS) + r")\b(?![(:])",
        lambda m: REGISTERS[m[0]],
        body,
    )
    for row in body.strip().splitlines():
        row = row.split(" ;")[0].strip()
        if not row or row.startswith(";"):
            continue
        cmd, *a = row.split()
        if cmd == "set":
            out.extend(load(x) for x in a[1:])
            out.append("ST " + a[0])
        elif cmd in ("inc", "dec"):
            n = int(a[1]) if len(a) > 1 else 1
            # The short form stores only to a register or a cell.
            if re.fullmatch(r"\[A[0-7]\]", a[0]):
                out += [f"ADD {a[0]}", ("ADDK" if cmd == "inc" else "SUBK") + f" {n}"]
                out.append("ST " + a[0])
                continue
            while n:
                out.append("ADD " + a[0])
                out.append(f"{'ADDK' if cmd == 'inc' else 'SUBK'}.ST {min(n, 4)}")
                n -= min(n, 4)
        elif cmd == "page":
            out += [load(a[0]), "PAGE"]
        elif cmd in ("eq", "ne", "ge", "lt"):
            out += compared(cmd, *a)
        elif cmd in ("fail", "quit", "cease"):
            out += [f"DISPATCH page({cmd}{a[0]})", f".byte lo({cmd}{a[0]})"]
        elif cmd == "say":
            page, at = pool.add(row[5:-1])
            out += [f"ADDI {at}" if at else "", f"CALL text{page}"]
        elif cmd == "texts":
            page, items = int(a[0]), json.loads(row.split(None, 2)[2])
            places = [pool.add(t, page)[1] if t else 0 for t in items]
            out.append(".byte " + ",".join(map(str, places)))
        elif cmd == "go":
            out += [f"DISPATCH page({a[0]})", f".byte lo({a[0]})"]
        elif cmd == "give":
            out += [load(a[0]), "CALL " + a[1]]
        elif cmd == "emit":
            for x in a:
                out += [load(x), "CALL emit"]
        else:
            out.append(row)
    text = "\n".join(x for x in out if x)
    text = re.sub(r"[%!#@](\w+)", lambda m: str(PREFIX[m[0][0]][m[1]]), text)
    return re.sub(
        r"\b(" + "|".join(RAM) + r")\b(?![(:])",
        lambda m: f"[${RAM[m[0]]:02X}]",
        text,
    )


def tails(text):
    """Jump to a routine that is called last. ACC has to be clear for that."""
    return re.sub(
        r"(?m)^((?:ST|PAGE|B|JMP|CALL).*|.*(?:\.ST .*|:))\n\s*CALL (\w+)\n\s*RET$",
        r"\1\nDISPATCH page(\2)\n.byte lo(\2)",
        shorter("\n".join(r.strip() for r in text.splitlines() if r.strip()) + "\n"),
    )


def units(text):
    """The lines of a routine as (text, bytes). Zero bytes stop a shared part."""
    rows = [r.strip() for r in text.splitlines() if r.strip()]
    labels = {r[:-1] for r in rows if r.endswith(":")}
    found = []
    i = 0
    while i < len(rows):
        row = rows[i]
        single = re.fullmatch(r"\.byte lo\(\w+\)", rows[i + 1]) if rows[i + 1 :] else 0
        if row.startswith("DISPATCH") and single:
            found.append((row + "\n" + rows[i + 1], 3))
            i += 2
            continue
        stops = row.startswith((".", "BW", "BNW", "JMP", "TABLE", "DISPATCH"))
        stops |= row.endswith(":") or bool(labels & set(re.findall(r"\w+", row)))
        found.append((row, 0 if stops else length(row)))
        i += 1
    return found


def measured(text):
    """The rows of a block as (text, bytes), with a far jump as one row."""
    rows = [
        r.strip()
        for r in re.sub(r"\)\n\s*\.byte lo\(", ")\r.byte lo(", text).split("\n")
    ]
    rows = [r.replace("\r", "\n") for r in rows if r]
    return [
        (r, 3 if r.startswith("DISPATCH") and "\n" in r else length(r)) for r in rows
    ]


def ends(unit):
    return unit == "RET" or unit.startswith("DISPATCH")


def share(blocks, cold):
    """Give the parts that cold routines have in common a routine of their own.

    A part that ends its routine is entered by a jump and any other by a call.
    ACC and the flags survive both, but a jump needs ACC to be clear.
    """
    code = {n: units(s) for n, s in blocks if n in cold}
    shared = 0
    while True:
        places = {}
        for name, rows in code.items():
            for i in range(len(rows)):
                size = 0
                for j in range(i, min(i + 24, len(rows))):
                    row, n = rows[j]
                    if not n or (j == i and row.endswith(".ST")):
                        break
                    if j == i and re.search(r"\.ST \d", row):
                        break
                    size += n
                    last = ends(row)
                    after = rows[j + 1][0] if j + 1 < len(rows) else ""
                    if size < 3 or re.search(r"\.ST \d", after):
                        if last:
                            break
                        continue
                    if (
                        last
                        and i
                        and not re.match(r"ST|PAGE|B|.*:$|.*\.ST|CALL", rows[i - 1][0])
                    ):
                        break
                    if last and not re.match(r"ADD|SUB|CALL|DISP", rows[i][0]):
                        break
                    key = tuple(r for r, _ in rows[i : j + 1])
                    places.setdefault((key, size), []).append((name, i))
                    if last:
                        break
        # A call takes two bytes, and one more into the other half. What costs next to
        # nothing pays in the end, as more routines of a page then end alike.
        best, chosen = -0.3, None
        for (key, size), found in places.items():
            if len(found) < 2:
                continue
            apart, end = [], {}
            for name, i in found:
                if i >= end.get(name, 0):
                    apart.append((name, i))
                    end[name] = i + len(key)
            n = len(apart)
            gain = (
                n * (size - 3) - size if ends(key[-1]) else n * (size - 2.1) - size - 1
            )
            if gain > best:
                best, chosen = gain, (key, size, apart)
        if not chosen:
            break
        key, size, apart = chosen
        name = f"shared{shared}"
        shared += 1
        jump = ends(key[-1])
        go = f"DISPATCH page({name})\n.byte lo({name})"
        for where, i in reversed(apart):
            code[where][i : i + len(key)] = [(go, 3) if jump else ("CALL " + name, 2)]
        code[name] = [(r, length(r.replace("\n", "\n"))) for r in key]
        code[name] = [(r, 3 if r.startswith("DISP") else n) for r, n in code[name]]
        if not jump:
            code[name].append(("RET", 1))
    out = [(n, s) for n, s in blocks if n not in code]
    for name, rows in code.items():
        start = "" if name in cold else name + ":\n"
        out.append((name, start + "\n".join(r for r, _ in rows) + "\n"))
    return out


GO = re.compile(r"DISPATCH page\((\w+)\)\n\.byte lo\(\1\)[ \t]*\n?")
ROOM = 236  # for a joined block, which has to fit a page with others


def nest(blocks, fixed, *kinds):
    """Put a routine that has one caller in the place of the call.

    This saves the call, the return and a level of the stack. ACC and the flags are the
    same behind it. One that ends in a jump may find a better place through that. Only
    routines of the same kind come together, as each kind is packed in its own way.
    """
    text = dict(blocks)
    words = {n: Counter(re.findall(r"\w+", s)) for n, s in blocks}
    for name, _ in blocks:
        labels = re.findall(r"(?m)^(\w+):", text[name])
        users = [n for n in text if n != name and any(words[n][k] for k in labels)]
        if name in fixed or len(users) != 1 or words[name][name] > 1:
            continue
        user = users[0]
        call = f"\nCALL {name}\n"
        if (
            sum(words[user][k] for k in labels) != 1
            or call not in text[user]
            or any((name in kind) != (user in kind) for kind in kinds)
            or length(text[user]) + length(text[name]) > ROOM
            or not text[name].endswith("RET\n")
        ):
            continue
        # The last RET goes, and any other becomes a jump to the end.
        body = GO.sub(r"CALL \1\nRET\n", text.pop(name)).removesuffix("RET\n")
        body = re.sub(r"(?m)^RET$", f"JMP {name}_zend", body)
        text[user] = text[user].replace(call, f"\n{body}{name}_zend:\n")
        words[user] = Counter(re.findall(r"\w+", text[user]))
    return list(text.items())


def join(blocks, fixed, hot):
    """Put each routine in the place of one jump to it.

    Nothing runs into the code after a jump, so any jump will do. Further jumps
    inside a block get the short form. Returns the blocks with their routines. A label marks the end of each.
    """
    text = dict(blocks)
    size = {n: length(s) for n, s in blocks}
    wants = {}
    for name, body in blocks:
        for m in GO.finditer(body):
            if m[1] in text and m[1] not in fixed:
                wants.setdefault(m[1], {})[name] = None
    inside = {}

    def root(n):
        while n in inside:
            n = inside[n]
        return n

    # What runs most comes first, in the order of HOT. Of the others the longest are
    # the hardest to fit.
    use = {n: i for i, n in enumerate(hot)}
    for target in sorted(wants, key=lambda t: (use.get(t, len(use)), -size[t], t)):
        homes = [
            n
            for n in wants[target]
            if root(n) != target
            and (root(n) in hot) == (target in hot)
            and size[root(n)] + size[target] - 3 <= ROOM
        ]
        if homes:
            home = min(homes, key=lambda n: (n not in hot, size[root(n)], n))
            size[root(home)] += size[target] - 3
            inside[target] = home

    def write(name, row):
        row.append(name)

        def place(m):
            if inside.get(m[1]) == name and m[1] not in row:
                return write(m[1], row)
            return m[0]

        return GO.sub(place, text[name]) + f"{name}_zend:\n"

    joined = []
    for name in text:
        if name not in inside:
            row = []
            body = write(name, row)
            near = lambda m, row=row: f"JMP {m[1]}\n" if m[1] in row else m[0]
            joined.append((name, GO.sub(near, body), row))
    return joined


def halves(sizes, calls, fixed, hot, spare, less):
    """Choose a half for each routine, so that few calls need BANK."""
    lower = set(fixed) | set(hot)
    upper = {n for n in sizes if n not in lower}
    users = {n: Counter() for n in sizes}
    for name, targets in calls.items():
        for target, n in targets.items():
            users[name][target] += n
            users[target][name] += n
    # Leave some room for each BANK and because routines do not fill every page.
    room = {True: HALF - 80 + spare - less, False: HALF - 80 + less}
    for n, size in sizes.items():
        room[n in lower] -= size
    movable = sorted(upper)

    def gain(n):
        """How many calls no longer cross if n changes sides."""
        here = n in lower
        return sum(-k if (o in lower) == here else k for o, k in users[n].items())

    def move(n):
        here = n in lower
        room[here] += sizes[n]
        room[not here] -= sizes[n]
        (lower.remove if here else lower.add)(n)

    # Fill the lower half with what it calls most, for each byte that it takes.
    while room[False] < 0:
        move(max(set(movable) - lower, key=lambda n: (gain(n) / sizes[n], n)))
    while True:
        gains = {n: gain(n) for n in movable}
        single = [
            (gains[n], n, None)
            for n in movable
            if gains[n] > 0 and sizes[n] <= room[n not in lower]
        ]
        # Or let two change places.
        best = max(single, default=None) or max(
            (
                (gains[a] + gains[b] - 2 * users[a][b], a, b)
                for a in movable
                if a in lower and gains[a] > -4
                for b in movable
                if b not in lower
                and gains[a] + gains[b] > 2 * users[a][b]
                and sizes[b] - sizes[a] <= room[True]
                and sizes[a] - sizes[b] <= room[False]
            ),
            default=None,
        )
        if best is None:
            return lower
        for n in best[1:]:
            if n:
                move(n)


def routine(label, names):
    return label if label in names else label.rsplit("_", 1)[0]


def rooms(text):
    """What a block leaves free inside, as pairs of an offset and a size."""
    before, *rest = re.split(r"(?m)^\.room (\d+)$", text)
    at = length(before)
    for size, after in zip(map(int, rest[::2]), rest[1::2]):
        yield at, size
        at += size + length(after)


def quick_rows(rows, inside, quick):
    """The rows of a block that belong to a quick routine."""
    stack, found = [], set()
    for i, (row, _) in enumerate(rows):
        if row[:-1] in inside and row.endswith(":"):
            stack.append(row[:-1])
        elif row == f"{stack[-1]}_zend:":
            stack.pop()
        if stack and stack[-1] in quick:
            found.add(i)
    return found


def leaving(name):
    """How a routine ends when it goes on to another."""
    return (f"DISPATCH page({name})\n.byte lo({name})",), ("CALL " + name, "RET")


class Endings:
    """What the routines of a page end in. A second one can jump to the first.

    The short jump keeps ACC and the flags, so any equal ending will do. A far jump
    to a routine of the same page becomes a short one as well.
    """

    def __init__(self, rows, inside, quick):
        self.rows = rows
        self.inside = inside
        numbers = {}
        self.ends = {}
        self.starts = {}
        for name, parts in rows.items():
            kept = quick_rows(parts, inside[name], quick)
            self.ends[name] = [
                (
                    last,
                    last in kept,
                    [(i, n, numbers.setdefault(k, len(numbers))) for i, n, k in found],
                )
                for last, found in self.of(parts)
                if found
            ]
        for name, parts in rows.items():
            self.starts[name] = {
                numbers[key]: (name, i)
                for i, (row, _) in enumerate(parts)
                if row[:-1] in inside[name]
                for key in leaving(row[:-1])
                if key in numbers
            }

    @staticmethod
    def of(rows):
        """For each end of a routine, its longer and longer endings."""

        def leaves(row):
            return ends(row) or row.startswith("JMP ")

        for last, (row, _) in enumerate(rows):
            if not leaves(row):
                continue
            size, found = 0, []
            for i in range(last, max(last - 24, -1), -1):
                row, n = rows[i]
                if not n or (i < last and leaves(row)):
                    break
                size += n
                if size > 2 and not re.search(r"\.ST\b", row):
                    found.append((i, size, tuple(r for r, _ in rows[i : last + 1])))
            yield last, found

    def cuts(self, names):
        """What to replace in the blocks of a page, and the bytes this saves."""
        places, out, saved = {}, [], 0
        for name in names:
            places.update(self.starts[name])
        rest = []
        for name in names:
            for last, kept, found in self.ends[name]:
                # A quick routine keeps its code, and only shortens a jump.
                if not kept:
                    rest.append((name, last, found))
                    continue
                for i, _, key in found:
                    place = places.setdefault(key, (name, i))
                    if key in self.starts[place[0]]:
                        out.append((name, i, last, place))
                        saved += 1
                        break
        for name, last, found in rest:
            known = [f for f in found if f[2] in places]
            if known:
                i, size, key = known[-1]
                out.append((name, i, last, places[key]))
                saved += size - 2
            else:
                for i, _, key in found:
                    places.setdefault(key, (name, i))
        return out, saved


def fill(names, cost, endings, start, room):
    """Give each block a page, together with those that end like it.

    start maps a page to the blocks that it already has, and room to its size.
    """
    pages = {p: list(row) for p, row in start.items()}

    def size(row):
        return sum(cost[n] for n in row) - endings.cuts(row)[1]

    left = sorted(names, key=lambda n: (-cost[n], n))
    for page, row in pages.items():
        while left:
            full = size(row)
            best = None
            for name in left:
                if full + cost[name] - 40 > room[page]:
                    continue
                more = size([*row, name]) - full
                if full + more <= room[page]:
                    # A large block first, unless a smaller one shares more.
                    worth = (cost[name] - more) * 80 + cost[name]
                    if best is None or worth > best[0]:
                        best = worth, name
            if not best:
                break
            row.append(best[1])
            left.remove(best[1])
    return pages, left


class Full(ValueError):
    pass


def pack(joined, fixed, hot, quick, less):
    """The address and the text of each block, with a BANK for each far call.

    less moves that many bytes from the lower half to the upper.
    """
    sizes = {n: length(s) for n, s, _ in joined}
    home = {n: name for name, _, row in joined for n in row}
    calls = {}
    for name, text, _ in joined:
        targets = re.findall(r"(?m)^\s*CALL (\w+)", text)
        calls[name] = Counter(home[routine(t, home)] for t in targets)
    texts = {n: s for n, s, _ in joined}
    inner = [
        [page * 256 + offset, size]
        for name, page in fixed.items()
        for offset, size in rooms(texts[name])
    ]
    lower = halves(sizes, calls, fixed, hot, sum(size for _, size in inner), less)
    cost = {
        n: size + sum(k for t, k in calls[n].items() if (t in lower) != (n in lower))
        for n, size in sizes.items()
    }
    for name, n in cost.items():
        if n > 256:
            raise ValueError(f"{name} takes {n} bytes")
    rows = {}
    for name in sizes:
        rows[name] = [
            (
                r,
                n
                + (
                    r.startswith("CALL ")
                    and (home[routine(r[5:], home)] in lower) != (name in lower)
                ),
            )
            for r, n in measured(texts[name])
        ]
    endings = Endings(rows, {n: set(row) for n, _, row in joined}, quick)
    at = {name: page * 256 for name, page in fixed.items()}
    rest = sorted((n for n in cost if n not in at), key=lambda n: (-cost[n], n))
    for name in rest:
        # The tables are in the lower half.
        fits = [r for r in inner if r[1] >= cost[name]]
        if name in lower and name not in hot and fits:
            space = min(fits, key=lambda r: r[1])
            at[name] = space[0]
            space[0] += cost[name]
            space[1] -= cost[name]
    pages = {page: [name] for name, page in fixed.items()}
    left = []
    for half, first in ((lower, 0), (set(cost) - lower, 32)):
        start = {p: pages.get(p, []) for p in range(first, first + 32)}
        some, over = fill(
            [n for n in half if n not in at],
            cost,
            endings,
            start,
            dict.fromkeys(start, 256),
        )
        pages |= some
        left += over
    if left:
        raise Full(f"ROM full, {sum(cost[n] for n in left)} bytes left, {left}")
    cuts = {}
    for page, row in pages.items():
        found, _ = endings.cuts(row)
        for name, i, j, place in found:
            cuts.setdefault(name, []).append((i, j, place))
        spot = page * 256
        for name in row:
            at[name] = spot
            gone = sum(
                n for i, j, _ in cuts.get(name, ()) for _, n in rows[name][i : j + 1]
            )
            spot += cost[name] - gone + 2 * len(cuts.get(name, ()))
    # Mark the endings that others use and put a jump in place of the copies.
    marks = {
        place: f"ending{n}"
        for n, place in enumerate(sorted({c[2] for v in cuts.values() for c in v}))
    }
    for name, parts in rows.items():
        lines = [r for r, _ in parts]
        for i, j, place in cuts.get(name, ()):
            lines[i : j + 1] = [f"JMP {marks[place]}"] + [""] * (j - i)
        for (owner, i), mark in marks.items():
            if owner == name:
                lines[i] = f"{mark}:\n{lines[i]}"
        texts[name] = "\n".join(r for r in lines if r) + "\n"
    return at, texts


def place(routines, fixed, hot, whole=()):
    """Pack routines into ROM pages. A fixed routine names its page.

    The hot ones go first, so they share the lower half and call each other
    without BANK. Neither these nor the whole ones share parts of their code.
    """
    pool = Pool()
    # The longest first, as shorter ones may be their ends.
    tables = re.findall(r"(?m)^texts (\d) (.*)$", "\n".join(r[1] for r in routines))
    for page, row in tables:
        for text in sorted(set(json.loads(row)) - {""}, key=lambda t: (-len(t), t)):
            pool.add(text, int(page))
    if clash := {name for name, _, _ in routines} & {*RAM, *REGISTERS}:
        raise ValueError(f"routines named as cells: {clash}")
    for name, body, raw in routines:
        labels = set(re.findall(r"(?m)^(\w+):", body))
        hidden = labels & set(re.findall(r"(?m)^(?:CALL|go) (\w+)", body))
        if hidden and not raw:
            raise ValueError(f"{name} calls its own label: {hidden}")
        clash = labels & {*RAM, *REGISTERS}
        if clash and not raw:
            raise ValueError(f"{name} has a label named as a cell: {clash}")
    blocks = []
    for name, body, raw in routines:
        blocks.append((name, tails(local(name, body if raw else macro(body, pool)))))
    blocks += [(n, local(n, macro(s, pool))) for n, s in pool.routines()]
    # An error is rare, so all that leave the same one share its code.
    text = "".join(b for _, b in blocks)
    for kind, n in sorted({*re.findall(r"page\((fail|quit|cease)(\d+)\)", text)}):
        body = macro(f"set err {n}\n" + WAYS[kind], pool)
        blocks.append((kind + n, local(kind + n, body)))
    if len(blocks) != len({n for n, _ in blocks}):
        names = [n for n, _ in blocks]
        raise ValueError("duplicate routines", {n for n in names if names.count(n) > 1})
    if unknown := set(hot) - {n for n, _ in blocks}:
        raise ValueError(f"no routines {unknown}")
    apart = {*fixed, *hot, *whole, *(n for n, _ in pool.routines())}
    blocks = share(blocks, {n for n, _ in blocks} - apart)
    blocks = nest(blocks, fixed, hot, whole)
    joined = join(blocks, fixed, hot)
    front = {n for n, _, row in joined if set(row) & set(hot)}
    # The halves share their endings to a different degree.
    for less in range(0, 200, 40):
        try:
            at, texts = pack(joined, fixed, front, {*hot, *whole}, less)
            break
        except Full as exc:
            full = exc
    else:
        raise full
    home = {n: name for name, _, row in joined for n in row}
    nested = re.findall(r"(?m)^(\w+)_zend:", "".join(texts.values()))
    out = []
    for name, _, _ in joined:
        text = texts[name]

        def call(m, name=name):
            target = home[routine(m[1], home)]
            far = (at[name] ^ at[target]) & 0x2000
            return ("BANK\n" if far else "") + f"CALL13 {m[1]} & $1FFF"

        text = re.sub(r"(?m)^\s*CALL (\w+)\s*$", call, text)
        for offset, size in rooms(text):
            after = f".org {at[name] + offset + size}"
            text = re.sub(r"(?m)^\.room \d+$", after, text, count=1)
        out.append(f".org {at[name]}\n{text}\n")
    source = "".join(out)
    data, kind, _, _, names = assembler.assemble(source)
    # A routine extends over those inside it.
    cost = {n: names.pop(f"{n}_zend".upper()) - names[n.upper()] for n in nested}
    source = re.sub(r"(?m)^\w+_zend:\n", "", source)
    return source, (bytes(data), bytes(kind), names), cost
