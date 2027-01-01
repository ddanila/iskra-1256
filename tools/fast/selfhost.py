"""Compile FAST on the Iskra, with the compiler of examples/fast/self.

The Python compiler builds that compiler once. Then the compiler makes itself from its
own source. All of this happens on the simulated machine with the UnHarvard card, which
changes cassettes in between. docs/unharvard.md describes the chain.
"""

import argparse
import json
import re
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from itertools import chain, pairwise
from os import cpu_count
from pathlib import Path

from .grammar import FUNCTIONS
from .cassette import programs, unpack, zones
from .projects import build, check, read_files
from .syntax import in_display_codes
from .modules import in_order
from .monitor import monitor
from .trace import difference

HERE = Path("examples/fast")
CHANGER = Path("build/fast/changer")
# The number of memory boards follows.
RTL = "build/slot/card"
OUT = Path("build/fast/self")
# Programs that the Iskra compiled end here and leave their result in B0.
STOP, RESULT = 0x2002, 32
# Contacts of Y and N, which answer whether there is a new cassette.
YES, NO = 184, 177
# With this much data RAM the compiler compiles itself in one round, and with half of it in
# several. Short programs need only LEAST.
KIB, LEAST = 64, 8


@dataclass
class Stop:
    """Where a run ended and what it took. Ticks are 0.1 us."""

    why: str
    pc: int
    ticks: int
    instructions: int
    depth: int
    loaded: int
    recorded: int
    rewinds: int
    ram: int
    shown: str


@lru_cache
def loader():
    return bytes(check(monitor())["bytes"][:8192])


# The files of the compiler. The first one belongs to all segments, and the others are one
# segment each.
PARTS = """common words reader types values typer ranges settler calls
fraction_library library writer""".split()
# The segments behind this one add the library to the tokens.
LAST = "calls"
# The tables with pairs of what calls and is called in the library: for all programs, for
# fractions, and for LONG, FIXED and DECIMAL
CALLS = "all_calls last_calls first_calls wide_calls more_wide_calls".split()


@lru_cache
def written(name):
    """A file of the compiler without its first line"""
    return (HERE / f"self/compiler/{name}.fast").read_text().split("\n", 1)[1]


@lru_cache
def shared():
    """Procedures that some of the segments share, each with the comment before it"""
    found = re.findall(
        r"(?ms)^(?:// [^\n]*\n)*^proc (?:\w+)\(.*?^end\n", written("shared")
    )
    return {re.search(r"(?m)^proc (\w+)", text)[1]: text for text in found}


def words(text, follows=""):
    return set(re.findall(rf"\w+{follows}", re.sub(r"//.*", "", text)))


def calls(text):
    return words(text, r"(?=\()")


# Constants that follow each other, with the comment before them
CONSTANTS = re.compile(r"(?m)^((?://.*\n)*)((?:const .*\n)+)")


PROCEDURE = re.compile(r"(?ms)^(proc \w+[^\n]*\n)(.*?^end\n)")


def moved_in(constants, text):
    """A segment with its constants, each in the procedure that needs it if only one does.

    The compiler forgets the names of a procedure behind its end."""
    bodies = [words(m[2]) for m in PROCEDURE.finditer(text)]
    outside = words(PROCEDURE.sub("", text))
    inner, rest = [""] * len(bodies), ""
    for row in constants.splitlines(True):
        name = row.split()[1]
        users = [i for i, body in enumerate(bodies) if name in body]
        if row.startswith("const ") and len(users) == 1 and name not in outside:
            inner[users[0]] += "    " + row
        else:
            rest += row
    rows = iter(inner)
    return rest, PROCEDURE.sub(lambda m: m[1] + next(rows) + m[2], text)


def joined(names, items):
    """The segments with what they need: the shared procedures that they call, and the
    constants, tables and procedures of the library that they name. Tables that more than
    one of them names go to the common part. Constants do not, since their names would fill
    the RAM while the compiler reads its other segments. Three segments have parts of the
    library, each its own under the same names."""
    items = dict(items, segments=f"const segments = {len(names) - 1}\n")
    texts, used = [], []
    for name in names:
        text = written(name) if name in PARTS else name
        # One of its own goes before.
        others = shared().keys() - set(re.findall(r"(?m)^proc (\w+)", text))
        needed, more = set(), calls(text)
        while more := more & others - needed:
            needed |= more
            more = set().union(*(calls(shared()[name]) for name in more))
        procedures = [part for name, part in shared().items() if name in needed]
        texts.append((text, procedures))
        used.append(words(text + "".join(procedures)))
    # Those of the common part go to each segment as well, but the comments only once.
    common_text, procedures = texts[0]
    groups = [[m[1], m[2].splitlines(True)] for m in CONSTANTS.finditer(common_text)]
    used[0] = words(CONSTANTS.sub("", common_text) + "".join(procedures))
    texts[0] = CONSTANTS.sub("", common_text), procedures
    made = []
    for i, (text, procedures) in enumerate(texts):
        first = ""
        for group in groups:
            here = used[i] if i == 0 else used[i] - used[0]
            rows = [row for row in group[1] if row.split()[1] in here]
            if rows:
                first += "".join([group[0], *rows])
                group[0] = ""
        for name, item in items.items():
            common = name in used[0] or sum(name in w for w in used) > 1
            if name == "in_part":
                common, item = False, item.get(names[i])
            elif item.startswith("const "):
                common = name in used[0]
            if common if i == 0 else name in used[i] and not common:
                rows, proc, rest = item.partition("proc ")
                # A segment may tell where a table goes.
                text, here = re.subn(rf"(?m)^table {name} = 0\n", rows, text)
                first += "" if here else rows
                procedures = [proc + rest, *procedures] if proc else procedures
        # Each stands before the first procedure and its comment, or behind the last one that
        # it calls. A call further on would cost the last segment another round.
        begin = re.search(r"(?m)^(?://.*\n)*proc ", text).start()
        ends = {
            own[1]: own.end()
            for own in re.finditer(r"(?ms)^proc (\w+)\(.*?^end\n\n?", text)
        }
        added = {}
        for part in procedures:
            at = max([begin, *(ends[name] for name in calls(part) & ends.keys())])
            ends[re.search(r"(?m)^proc (\w+)", part)[1]] = at
            added[at] = added.get(at, "") + f"{part}\n"
        for at in sorted(added, reverse=True):
            text = text[:at] + added[at] + text[at:]
        if i == len(texts) - 1:
            # While the compiler reads this one, RAM has the tokens of all others too.
            first, text = moved_in(first, text)
        if first:
            first = f"// Constants, and what comes from the library\n{first}\n"
        made.append(first + text)
    return "\nsegment\n".join(made)


@lru_cache
def source():
    """The compiler as one text, as it stands on tape"""
    path = HERE / "self/compiler/common.fast"
    return path.read_text().split("\n", 1)[0] + "\n" + joined(PARTS, library())


def compiler(text):
    files = {"compiler.fast": text}
    return build(
        dict(entry="compiler.fast", files=files, target="unharvard", opt="s", kib=KIB)
    )


@lru_cache
def built():
    """The compiler as the Python compiler builds it."""
    return compiler(source())


@lru_cache
def front():
    """The segments that make tokens, without the library, which goes through them."""
    items = known() | {name: listed(name, [0]) for name in CALLS}
    # Nothing in it calls these parts, so they are empty.
    items["in_part"] = {LAST: stored(bytes(224), 136)}
    names = PARTS[: PARTS.index(LAST) + 1]
    # Then it stops.
    end = "proc main()\n    while true\n    end\nend\n"
    return compiler(joined([*names, end], items))


@lru_cache
def generation(n):
    """A cassette with the compiler. The first one comes from the Python compiler, and
    the one before compiled each later one on the Iskra."""
    if n == 1:
        return bytes(built()["debug"]["tape"])
    return compile_and_run(source(), execute=False, by=n - 1)["tape"]


class Machine:
    """One machine that stays on while its cassettes and keys change."""

    def __enter__(self):
        pipes = dict.fromkeys(("stdin", "stdout", "stderr"), subprocess.PIPE)
        self.process = subprocess.Popen([CHANGER, "-"], **pipes)
        self.process.stdin.write(loader())
        return self

    def __exit__(self, *_):
        self.process.kill()
        self.process.communicate()

    def __call__(self, *actions):
        """Carry out the actions of cosim/changer.c and return its runs."""
        stops = []
        for action in actions:
            try:
                self.process.stdin.write(f"{action}\n".encode())
                self.process.stdin.flush()
            except BrokenPipeError:
                pass
            if action == "run" and (row := self.process.stdout.readline().decode()):
                _, why, *numbers, shown = row.split()
                text = bytes.fromhex(shown[:-1]).decode()
                stops.append(Stop(why, *map(int, numbers), text))
        return stops

    def finish(self):
        """Wait until all is done."""
        error = self.process.communicate()[1]
        if self.process.returncode:
            raise ValueError(error.decode().strip() or "the machine failed")

    def attend(self, tapes, answer=YES):
        """Go on, and put in each cassette that the compiler asks for.

        TAPES has a file for each one, which also keeps what is recorded there. Return the
        runs, each up to a question or the end.
        """
        inside = "compiler"
        stops = self("run")
        while stops and stops[-1].why == "key":
            asked = stops[-1].shown.split()
            key, wanted = YES, asked[-2].lower() if len(asked) > 1 else inside
            if asked[-1:] == ["Y/N"]:
                key, wanted = answer, "program" if answer == YES else inside
            if wanted != inside:
                self(f"save={tapes[inside]}")
                new = tapes[wanted]
                self(f"insert={new if new.exists() else ''}")
                inside = wanted
            stops += self(f"key={key}", "run")
        self(f"save={tapes[inside]}")
        return stops


def machine(*actions):
    """Switch a machine on, carry out the actions and return its runs."""
    with Machine() as iskra:
        stops = iskra(*actions)
        iskra.finish()
    return stops


def source_zones(text):
    """A source on tape, or several with the program as the last one"""
    parts = [text] if isinstance(text, str) else text
    return b"".join(zones(in_display_codes(part)) for part in parts)


def input_tape(text, by=1):
    """The first cassette, with the source behind the compiler."""
    return generation(by) + source_zones(text)


# Tokens with more behind them, and how many bytes that is. The rest have none.
OPERANDS = {2: 1, 7: 1, 9: 3, 16: 5, 25: 2, 26: 2, 29: 1, 30: 2, 31: 2, 51: 1, 52: 1}
OPERANDS |= {53: 1}
SKIP, END, DO, PROC, TABLE, LIBRARY, HELP, OPEN = 2, 5, 7, 16, 17, 18, 31, 53
STORE, WIDE_STORE, INDEX, WIDE_INDEX = 25, 26, 51, 52
# Calls name a procedure. The library counts up from FIRST, and a program down to 223.
FIRST = 24
# The variables of the library come last, and so does its table.
VARIABLES, SHARED, ARRAYS, TABLES, GLYPHS = 64, 216, 224, 236, 255
# The variables that need a first value: PAPER, HELD and SEED
FIRST_VALUES = range(218, 221)


def tokens(text):
    """The tokens that the compiler makes of a source before it adds the library."""
    with tempfile.TemporaryDirectory() as folder:
        tape, ram = Path(folder, "tape"), Path(folder, "ram")
        debug = front()["debug"]
        tape.write_bytes(bytes(debug["tape"]) + source_zones(text))
        actions = f"insert={tape}", "power=1", "run", f"ram={ram}"
        machine(f"kib={KIB}", *actions)
        # They begin in an array of the common part.
        _, (page, _) = debug["frames"]["main"]["variables"]["tokens"]
        data = ram.read_bytes()[page * 256 :]
    at = 0
    while data[at]:
        size = 1 + OPERANDS.get(data[at], 0)
        if data[at] == TABLE:
            size = 2 + data[at + 1]
        yield data[at : at + size]
        at += size


# The registers of tape.asm and device.asm that a program does not have for its variables.
# The lower byte of a result stands in ACC, and the upper one in B0.
REGISTERS = {"B1": "A6", "B2": "A7", "B3": "A0"}
WORD_REGISTERS = {**REGISTERS, "B0": "A6", "B1": "B0"}
CODE, DATA, PLACE, PARAMETER, CALLED = 28, 1, 2, 3, 4
# The array of the library
HEAD = 19
# The token of the words that work with fractions. Their numbers follow.
FRACTION_WORD = 26
# That of the words that name procedures of the library, and of those that a program may
# use as names of its own
CALL_WORD, EXTRA_WORD = 58, 1


class Routine:
    """A procedure in assembly that becomes a part of the library.

    Its parameters come from cells of the program, unless other assembly calls it. Then
    they are in registers already.
    """

    def __init__(self, name, body, registers=None):
        self.name = name
        body = re.sub(r" *;.*", "", body)
        self.kinds = re.findall(r"(?m)^\.param \w+, (\w+)", body)
        params = re.findall(r"(?m)^\.param \w+, \w+, (.+)$", body)
        result = re.search(r"(?m)^\.result (\w+), (\w+)", body)
        self.result = result and result[1]
        names = registers.get(self.result, REGISTERS) if registers else {}

        def rename(text):
            return re.sub(r"\bB[0-3]\b", lambda m: names.get(m[0], m[0]), text)

        self.params = rename(", ".join(params)).split(", ") if params else []
        rows = [r for r in body.splitlines() if not re.match(r"\.\w+ ", r)]
        text = rename(re.sub(r"\.(?=[a-z])(?!byte)", "", "\n".join(rows)))
        text = re.sub(r"DISPATCH .*\n +\.byte (.*)", chosen, text)
        self.text = text
        # Other assembly finds the result in this register, and the program in ACC.
        self.answer = f"ADD {rename(result[2])}\n" if result else ""
        self.calls = sorted(set(re.findall(r"CALL (\w+)", text)))
        self.inner = False

    def declaration(self):
        """A procedure with the same parameters for the compiler."""
        params = ", ".join(f"value{i}: {kind}" for i, kind in enumerate(self.kinds))
        result = f": {self.result}\n    return 0" if self.result else ""
        return f"proc {self.name}({params}){result}\nend\n\n"

    def heading(self, number):
        """What the compiler writes for it: also the first cell of the last parameter,
        counted from 1, and the bytes of the result and of all parameters."""
        sizes = [] if self.inner else [1 + (kind == "word") for kind in self.kinds]
        last = 1 + sum(sizes[:-1]) if sizes else 0
        result = 1 + (self.result == "word") if self.result else 0
        return bytes([PROC, number, VARIABLES, last, result, sum(sizes)])

    def assembled(self, at):
        """The bytes and the text of each instruction at an address, and its place."""
        after = 0x3F00
        others = "".join(f"{name}:\nRET\n" for name in self.calls)
        text = self.text
        if not self.inner and self.answer != "ADD ACC\n":
            text = re.sub(r"\bRET\b", self.answer + "RET", text)
        source = f".org ${at:04X}\n{self.name}:\n{text}\n"
        source += f".org ${after:04X}\n{others}"
        made = check(source)
        if "error" in made:
            raise ValueError(f"{self.name}: {made['error']}")
        rows, found = source.splitlines(), {}
        for pc, line in sorted((int(pc), line) for pc, line in made["lines"].items()):
            if pc < after:
                first = found.setdefault(line, (pc - at, rows[line - 1].split(), []))
                first[2].append(made["bytes"][pc])
        return list(found.values())

    def cuts(self, start):
        """Where the code may go on on another page: a jump leaves ACC empty, and no other
        jump or address leads from one part to another."""
        here, moved = self.assembled(start), self.assembled(start + 0x113)
        links = [
            (at, code[1] - (start & 255) & 255)
            for (at, row, code), (_, _, other) in zip(here, moved, strict=True)
            if code != other and row[0] not in ("CALL", ".byte")
        ]
        for (_, before, _), (at, row, _) in pairwise(here):
            if before[0][:2] == "ST" and row[0][:3] in ("ADD", "PAG"):
                if all((a < at) == (b < at) for a, b in links):
                    yield at

    def tokens(self, numbers):
        """The code as the compiler keeps it."""
        start = 0x2010
        rows = []
        cuts = {*self.cuts(start)}
        if not self.inner:
            for i, cell in enumerate(self.params):
                text = f"ST [{cell}]" if cell[0] == "$" else f"ST {cell}"
                made = check(f".org $2000\n{text}\n")
                store = [n for n, kind in zip(made["bytes"], made["kind"]) if kind]
                rows += [PARAMETER, VARIABLES + i, *store]
        moved = self.assembled(start + 0x113)
        for (at, row, code), (_, _, other) in zip(
            self.assembled(start), moved, strict=True
        ):
            if at in cuts:
                rows += [0, CODE]
            if row[0] == "CALL":
                rows += [CALLED, numbers[row[1]]]
            elif row[0] == ".byte":
                rows += [DATA, len(code), *code]
            elif other != code:
                place = [] if 44 <= code[0] < 48 else [PLACE]
                rows += [*place, code[0], (code[1] - start - at - 1) & 255]
            else:
                rows += code
        return bytes(rows)


def chosen(dispatch):
    """Comparisons instead of a jump by a table, whose page the compiler does not know.

    The number is still in A5.
    """
    targets = re.findall(r"0|lo\((\w+)\)", dispatch[1])
    rows = [f"XORI {i}\nBW1 {name}\n" for i, name in enumerate(targets) if name]
    return "ADD.H A5\n".join(rows)


def assembly(path):
    """The procedures of a file and their text."""
    text = (HERE / path).read_text()
    return re.findall(r"(?ms)^\.proc (\w+)\n(.*?)^\.endproc", text)


@lru_cache
def routines():
    """What drives the tape and the devices and works with fractions, for native programs
    as well, what brings them the parameters, and what LONG and DECIMAL need."""
    found = {}
    registers = dict(word=WORD_REGISTERS)
    for file in ("lib/device.asm", "lib/tape.asm"):
        for name, body in assembly(file):
            found[name] = Routine(name, body, registers)
    names = "self/fraction", "lib/fraction", "lib/functions", "lib/fractext"
    for file in (*names, "lib/fractcall", *WIDE_FILES):
        for name, body in assembly(file + ".asm"):
            found[name] = Routine(name, body)
    for routine in found.values():
        for name in routine.calls:
            found[name].inner = True
    return found


def behind(names):
    """These routines and all that they call"""
    return {*names}.union(*(behind(routines()[n].calls) for n in names))


def callers_first(calls):
    """Pairs of a caller and what it calls, those of each before those of what it calls."""
    below = {}
    for caller, callee in calls:
        below.setdefault(caller, set()).add(callee)

    def height(n):
        return 1 + max(map(height, below.get(n, ())), default=0)

    return sorted(calls, key=lambda pair: (-height(pair[0]), pair))


# What the tokens of a program with fractions call, in the order of their numbers. VALUES
# knows some of them by their neighbours.
FRACTIONS = """fbegin fload fload_ fsecond fsecond_ fkeep fkeep_ fpush fback ffetch fhold fvalue fother
ffrom fcut fcompare fshow show_fraction finput read_fraction fwrite element settle fr_part
fr_negate fr_abs fr_not fr_or fr_and fr_add fr_sub fr_mul fr_div fr_pow fr_sqrt fr_ln fr_exp
fr_sin fr_cos fr_tan fr_atan fr_tenths""".split()
# What the tokens of a program with LONG, FIXED or DECIMAL call. They have the same numbers,
# so a program has either these types or fractions.
WIDE = """w_begin w_push w_pop l_from l_low l_add l_negate l_abs l_times l_ratio l_rest l_shift
l_logic l_compare l_pick l_root f_from f_whole f_times f_ratio d_add d_carry d_compare d_pick d_times
d_ratio d_from d_word d_digit w_load w_fetch w_store""".split()
# The assembly behind them
WIDE_FILES = "self/wide", "lib/long"
# The words of the language for some of them. SUB_BORROW has a number but is D_CARRY too.
WIDE_WORDS = dict(digit="d_digit", add_carry="d_carry")
BORROW = "sub_borrow"
# The tokens never call this one of library.fast, so its number is behind theirs.
INNER = "sign_of"
# CALLS brings the parts from this one on, and LIBRARY the others, since a segment of the
# compiler has a limited number of tables.
SPLIT = "show"
# The compiler calls these by other names than P_ and their own.
OTHER_NAMES = dict(
    show_signed="signed",
    poll_="next",
    tape_name="name",
    tape_letter="letters",
    tape_save="save",
    tape_rewind="rewind",
    sign_of="own",
)
# What else a source can call: IO, XCHG and POLL, and from the library RANDOM, ABS and
# DEVICE. Each has its kind and those of its parameters.
KINDS = dict(byte=0, word=1, bool=2, page=4, integer=17)
CALLABLE = {21: (0, 0), 22: (0, 0), 23: (2,)}
CALLABLE |= dict(random_=(1, 1), abs_=(17, 1), device_=(1, 0, 0, 0))
# The compiler adds whether an argument has a sign to these three.
CALLABLE |= dict(min_=(1, 1, 1), max_=(1, 1, 1), isqrt_=(0, 1))
CALLABLE |= dict(peek_=(0, 1), poke_=(4, 1, 0))


@lru_cache
def numbered(wide=False):
    """The source of the library, the number of each procedure in it, and how many of them
    every program can call. The others are those for fractions, or for LONG, FIXED and DECIMAL.

    What only the library calls gets the last numbers of its group, and the order gives the
    others.
    """
    own = (HERE / "self/library.fast").read_text()
    start, end = own.index("proc "), own.index("proc main()")
    # The variables stand first, and MAIN last.
    head, tape = re.split(
        r"(?m)^(?=// A fault)", (HERE / "lib/tape.fast").read_text(), maxsplit=1
    )
    files = ("self/wide",) if wide else ("lib/fractions", "self/fractions")
    others = "".join((HERE / f"{file}.fast").read_text() for file in files)
    code = own[start:end] + tape + others
    called = {n for n in routines() if re.search(rf"\b{n}\(", code)}
    text = own[:start] + head
    text += "".join(routines()[n].declaration() for n in sorted(called))
    text += code + own[end:]

    def procedures(source):
        return re.findall(r"(?m)^proc (\w+)", source)

    first = [n for n in procedures(own[:end]) if n != INNER]
    first += [n for n in procedures(tape) if tape.count(n) == 1]
    machine = [INNER, *(name for name, _ in assembly("lib/device.asm"))]
    machine += [name for name, _ in assembly("lib/tape.asm")]
    order = [*first, *machine, *procedures(tape)]
    common = len(dict.fromkeys(order))
    order += [*([*WIDE, BORROW] if wide else FRACTIONS), *procedures(others)]
    if wide:
        needed = behind(called.union(WIDE).intersection(routines()))
    else:
        needed = {*routines()} - {
            n for f in WIDE_FILES for n, _ in assembly(f + ".asm")
        }
    order += [name for name in routines() if name in needed]
    numbers = {name: FIRST + i for i, name in enumerate(dict.fromkeys(order))}
    return text, numbers, common


@lru_cache
def made(wide=False):
    """The tokens of each procedure of the library, and the calls that are worth knowing."""
    text, numbers, common = numbered(wide)
    found, calls = compiled(text, numbers)
    found |= {numbers[n]: b"" for n in (BORROW,) if n in numbers}
    last = FIRST + common
    for name, routine in routines().items():
        if name not in numbers:
            continue
        n = numbers[name]
        found[n] = routine.tokens(numbers)
        if n < last or wide or routine.params and not routine.inner:
            # The compiler adds these to the others.
            found[n] = routine.heading(n) + bytes([CODE, *found[n], 0, END])
        calls |= {(n, numbers[callee]) for callee in routine.calls}
    # In a program with OUTPUT this one has the number of the other.
    send = numbers["send"]
    found[send] = bytes([PROC, numbers["put_"]]) + found[send][2:]
    # Nothing calls what only native programs need.
    entries = {numbers[n] for n in (WIDE if wide else FRACTIONS)}
    used = {callee for _, callee in calls} | entries
    parts = {n: b"" if n >= last and n not in used else found[n] for n in found}
    return parts, [pair for pair in calls if parts[pair[0]]]


def signatures(text, numbers, names):
    """The number of each procedure, the kind of its result and those of its parameters."""
    rows, count = [], 0
    for name in names:
        params, result = signature(text, name)
        rows += [numbers[name], result, len(params), *params]
        count += len(params)
    return rows, count


def last_wide():
    """The number behind those for LONG, FIXED and DECIMAL"""
    if len(WIDE) >= len(FRACTIONS):
        raise ValueError(
            "LONG, FIXED and DECIMAL need more numbers than fractions have"
        )
    return FIRST + len(numbered(wide=True)[1])


def known():
    """The numbers of the library, its words and its parameters, by their names in the
    compiler. No code is needed for them."""
    text, numbers, common = numbered()
    wide_text, wide_numbers, _ = numbered(wide=True)
    last, end = FIRST + common, last_wide()
    rows, own_parameter = [], 0
    for name, kinds in CALLABLE.items():
        rows += [numbers.get(name, name), kinds[0], len(kinds) - 1, *kinds[1:]]
        own_parameter += len(kinds) - 1
    others, count = signatures(text, numbers, FRACTIONS)
    wide_rows, wide_count = signatures(wide_text, wide_numbers, WIDE)
    if wide_count > count:
        raise ValueError("LONG, FIXED and DECIMAL have more parameters than fractions")
    words = [("fraction", 0), *((f, numbers["fr_" + f]) for f in FUNCTIONS)]
    words = (f'{len(w)}, "{w.upper()}", {FRACTION_WORD}, {n}' for w, n in words)
    named = {w: (CALL_WORD, numbers[w + "_"]) for w in ("random", "abs", "device")}
    named |= {
        w: (EXTRA_WORD, numbers[w + "_"])
        for w in ("min", "max", "isqrt", "peek", "poke")
    }
    named |= {w: (EXTRA_WORD, wide_numbers[n]) for w, n in WIDE_WORDS.items()}
    named[BORROW] = EXTRA_WORD, wide_numbers[BORROW]
    called = (f"{spelled(w)}, {t}, {n}" for w, (t, n) in named.items())
    constants = dict(
        p_split=numbers[SPLIT],
        p_fractions=last,
        p_own_fractions=last + len(FRACTIONS),
        p_end=FIRST + len(numbers),
        p_borrow=wide_numbers[BORROW],
        p_wide_end=end,
        own_parameter=own_parameter,
        first_parameter=own_parameter + count,
    )
    constants |= named_numbers(numbers | {name: wide_numbers[name] for name in WIDE})
    return {name: f"const {name} = {n}\n" for name, n in constants.items()} | dict(
        signatures=listed("signatures", [*rows, *others, 0]),
        wide_signatures=listed("wide_signatures", [*wide_rows, 0]),
        known_fractions=f"table known_fractions = {', '.join(words)}, 0\n",
        known_calls=f"table known_calls = {', '.join(called)}, 0\n",
    )


def lengths(parts, numbers):
    """Each part behind its length. 255 stands for so many bytes and more to come."""
    rows = b""
    for n in numbers:
        data = parts[n]
        while len(data) >= 255:
            rows += b"\xff" + data[:255]
            data = data[255:]
        rows += bytes([len(data)]) + data
    return rows


def library():
    """All that the compiler gets from library.fast, tape.fast, the files for fractions and
    for LONG, FIXED and DECIMAL and the machine code."""
    _, numbers, common = numbered()
    half_way, last, end = numbers[SPLIT], FIRST + common, last_wide()
    (parts, pairs), (wide_parts, wide_pairs) = made(), made(wide=True)
    # The parts for LONG, FIXED and DECIMAL follow those that every program can have.
    small = lengths(parts, range(FIRST, half_way)) + lengths(
        wide_parts, range(last, end)
    )
    others = [parts[n] for n in range(FIRST, last)] + [*wide_parts.values()]
    if max(map(len, others)) > 254:
        raise ValueError("only the parts for fractions may have more than 254 bytes")
    pairs = [
        *callers_first([pair for pair in pairs if pair[0] >= last]),
        *callers_first([pair for pair in pairs if pair[0] < last]),
    ]
    wide_pairs = callers_first([pair for pair in wide_pairs if pair[0] >= last])
    # A table has 224 numbers at most.
    many = sum(caller >= last for caller, _ in pairs)
    half, wide_half = many // 2, len(wide_pairs) // 2
    calls = pairs[many:], pairs[half:many], pairs[:half]
    calls += wide_pairs[:wide_half], wide_pairs[wide_half:]
    items = known()
    for name, rows in zip(CALLS, calls, strict=True):
        items[name] = listed(name, [*chain.from_iterable(rows), 0])
    fractions = lengths(parts, range(last, FIRST + len(numbers)))
    items["in_part"] = dict(
        calls=stored(lengths(parts, range(half_way, last)), 136),
        fraction_library=stored(fractions, 208),
        library=stored(small, 136),
    )
    return items


def spelled(word):
    """A word with its length for a table, where an underscore has no place in a text."""
    letters = ", 127, ".join(f'"{part.upper()}"' for part in word.split("_") if part)
    return f"{len(word)}, {letters}"


def named_numbers(numbers):
    """The numbers of the procedures by the names that the compiler has for them."""
    found = {}
    for name, number in numbers.items():
        # An underscore only tells it from a word of the language.
        plain = name if name.rstrip("_") in numbers else name.rstrip("_")
        found["p_" + OTHER_NAMES.get(name, plain)] = number
    return found


def listed(name, numbers):
    return f"table {name} = {', '.join(map(str, numbers))}\n"


def signature(text, name):
    """The kinds of the parameters of a procedure and of its result, which is 4 for none."""
    routine = routines().get(name)
    if routine:
        kinds = [] if routine.inner else routine.kinds
        return [KINDS[k] for k in kinds], KINDS.get(routine.result, 4)
    params, result = re.search(rf"(?m)^proc {name}\((.*)\)(?:: (\w+))?$", text).groups()
    return [KINDS[k] for k in re.findall(r": (\w+)", params)], KINDS.get(result, 4)


def compiled(text, numbers):
    """The tokens of the procedures in a source, and pairs of what calls and is called."""
    shared = ARRAYS - SHARED

    def variable(n):
        """The numbers of the variables of the library, of others and of its table."""
        if n == ARRAYS:
            return HEAD
        if n < VARIABLES or ARRAYS <= n < TABLES:
            return n
        if n >= TABLES:
            return GLYPHS
        return n - shared if n >= VARIABLES + shared else n - VARIABLES + SHARED

    def number(token):
        """The same token with the numbers that its names have in the library."""
        op, *rest = token
        if op in (PROC, OPEN, DO) and rest[0] in given:
            rest[0] = numbers.get(given[rest[0]])
        if op == PROC:
            rest[1] = variable(rest[1])
        elif op in (STORE, WIDE_STORE, INDEX, WIDE_INDEX):
            rest[0] = variable(rest[0])
        return bytes([variable(op), *rest])

    rows = list(tokens(text))
    # The compiler counts down in the order in which it meets the names.
    names = re.findall(r"(?m)^proc (\w+)", text)
    given = dict(zip((row[1] for row in rows if row[0] == PROC), names))
    given = {n: name for n, name in given.items() if name != "main"}
    found, calls, tables, reader, name = {}, set(), b"", None, None
    for row in map(number, rows):
        if row[0] == LIBRARY:
            break
        if row[0] == TABLE:
            tables = row
        elif row[0] == PROC:
            name = row[1]
            found[name] = row
        elif name and row[0] != SKIP:
            found[name] += row
            if row[0] == INDEX and row[1] == GLYPHS:
                reader = name
            if row[0] in (OPEN, DO, HELP) and row[1] >= FIRST:
                calls.add((name, row[1]))
            elif row[0] in FIRST_VALUES and name != numbers["start"]:
                # MAIN has to give these their first values.
                calls.add((name, numbers["start"]))
    # MAIN also selects the display.
    calls.add((numbers["put_"], numbers["display"]))
    # The table goes with the procedure that reads it.
    found[reader] = tables + found[reader]
    return {n: row for n, row in found.items() if n >= FIRST}, calls


def shortened(data, first):
    """The data with one number for two that often follow each other, and these pairs.

    The numbers from FIRST on stand for pairs, whose own numbers may do so too. Behind 255
    a number stands for itself.
    """
    rows = [(255, n) if n >= first else (n,) for n in data]
    pairs = []
    while first + len(pairs) < 255:
        count, last = Counter(), None
        for pair in pairwise(rows):
            # Three equal numbers have the pair only once.
            last = None if pair == last or 2 in map(len, pair) else pair
            if last:
                count[pair] += 1
        ((a,), (b,)), times = count.most_common(1)[0]
        if times < 4:
            break
        new = []
        for row in rows:
            if row == (b,) and new and new[-1] == (a,):
                new[-1] = (first + len(pairs),)
            else:
                new.append(row)
        rows = new
        pairs.append((a, b))
    return bytes(chain.from_iterable(rows)), pairs


def stored(data, first):
    """The shorter data in tables, two tables with the pairs, and a procedure that reads
    the data."""
    data, pairs = shortened(data, first)
    parts = [data[i : i + 224] for i in range(0, len(data), 224)]
    rows = [listed(f"part_{i}", part) for i, part in enumerate(parts, 1)]
    rows += map(listed, ("part_left", "part_right"), zip(*pairs))
    reads = [f"return part_{i}[spot]\n" for i in range(1, len(parts) + 1)]
    chosen = [
        f"    if part == {i}\n        {read}    end\n"
        for i, read in enumerate(reads[:-1])
    ]
    rows += f"const part_pair = {first}\n", "\nproc in_part(): byte\n"
    return "".join([*rows, *chosen, "    " + reads[-1], "end\n"])


class Error(ValueError):
    """What the compiler on the Iskra shows about a wrong program, and what it recorded"""

    def __init__(self, shown, recorded):
        super().__init__(shown)
        self.code, self.line = map(int, shown[1:].split())
        self.recorded = recorded


def compile_and_run(text, seed=1, execute=True, by=1, kib=KIB):
    """Compile from tape to tape and start the result with Reset.

    The result holds the runs, the recorded cassette, the data RAM that the compiler left,
    and both memories at the end.
    """
    with tempfile.TemporaryDirectory() as folder, Machine() as iskra:
        tape, made, left, ram, program = (
            Path(folder, n) for n in ("in", "out", "left", "ram", "code")
        )
        tape.write_bytes(input_tape(text, by))
        iskra(f"kib={kib}", f"insert={tape}", f"power={seed}")
        runs = iskra.attend(dict(compiler=tape, program=made))
        if runs[-1].shown.strip().startswith("?"):
            raise Error(runs[-1].shown.strip(), sum(run.recorded for run in runs))
        if runs[-1].why != "stop" or runs[-1].shown != "OK":
            raise ValueError(f"the compiler stopped: {runs[-1]}")
        stops = [runs[0], runs[-1]]
        iskra(f"ram={left}")
        if execute:
            stops += iskra("reset", "run", f"ram={ram}", f"program={program}")
        iskra.finish()
        result = dict(
            stops=stops,
            tape=made.read_bytes(),
            left=left.read_bytes(),
            # Each round but the last one ends with the question for the compiler.
            rounds=1 + sum("COMPILER" in r.shown for r in runs),
        )
        if execute:
            if stops[2].why != "stop" or stops[2].pc != STOP:
                raise ValueError(f"the program stopped: {stops[2]}")
            result.update(
                ram=ram.read_bytes(),
                program=program.read_bytes(),
                result=ram.read_bytes()[RESULT],
            )
        return result


def procedures(text, kib=KIB):
    """The address of each procedure in what the Iskra makes of a program.

    The last segment of the compiler still has them in its RAM when it ends.
    """
    ram = compile_and_run(text, execute=False, kib=kib)["left"]
    frame = built()["segments"][-1]["debug"]["frames"]["main"]["variables"]
    low, high = (
        ram[256 * ram[int(frame[name][1][0][2:-1], 16)] :][:256]
        for name in ("proc_low", "proc_high")
    )
    names = {n: name for name, n in numbered()[1].items()}
    places = {high[n] * 256 + low[n]: names.get(n, "main") for n in range(20, ARRAYS)}
    # The program follows the library in the order of its source.
    own = [at for at in sorted(places) if at > 0x2006]
    declared = re.findall(r"(?m)^PROC (\w+)", text.upper())
    places.update(zip(own[len(own) - len(declared) :], declared, strict=True))
    return {at: places[at] for at in own}


def two_cassettes(source, answer=YES, seed=1, by=1, kib=KIB):
    """Compile the first source of a cassette that does not hold the compiler.

    The Iskra asks for that cassette and then for its own again. With NO the program lands
    behind the compiler. Return the runs and the cassette with the program.
    """
    with tempfile.TemporaryDirectory() as folder, Machine() as iskra:
        tapes = {n: Path(folder, n) for n in ("compiler", "source", "program")}
        tapes["compiler"].write_bytes(generation(by))
        tapes["source"].write_bytes(source)
        iskra(f"kib={kib}", f"insert={tapes['compiler']}", f"power={seed}")
        stops = iskra.attend(tapes, answer)
        if answer == YES:
            stops += iskra("reset", "run")
        iskra.finish()
        return stops, tapes["program" if answer == YES else "compiler"].read_bytes()


def one_cassette(text, seed=1, by=1, kib=KIB):
    """Do it all with one cassette. The program lands behind its source and starts.

    Return how it ended, its data RAM and the cassette.
    """
    with tempfile.TemporaryDirectory() as folder:
        tape, ram = Path(folder, "tape"), Path(folder, "ram")
        tape.write_bytes(input_tape(text, by))
        actions = [f"kib={kib}", f"insert={tape}", f"power={seed}", "run"]
        actions += [f"key={NO}", "run", f"ram={ram}", f"save={tape}"]
        return machine(*actions)[1], ram.read_bytes(), tape.read_bytes()


def compile_and_go(text, seed=1, by=1, kib=KIB):
    """The result of the program and the cassette."""
    last, ram, tape = one_cassette(text, seed, by, kib)
    if last.why != "stop" or last.pc != STOP:
        raise ValueError(f"the program stopped: {last}")
    return ram[RESULT], tape


def replay(tape, steps, keys=(), kib=LEAST):
    """Boot a cassette on the circuit model beside the functional one.

    Return the first difference, also in the data RAM and on the cassette at the end.
    """
    debug = dict(kib=kib, initial={}, pcs={}, tape=tape, loader=loader())
    return difference(dict(bytes=b"", kind=b"", debug=debug), steps, keys)


def stages(text, kib, folder, seed=1):
    """Do it with one cassette, and write out each start of the monitor to the folder.

    The monitor starts every program as if power had just come on, so a stage is a run
    of its own. Return them as actions for the Verilog model, with what it must report
    and what it must display.
    """
    tape = folder / "tape"
    tape.write_bytes(input_tape(text, 2))
    state = f"state={folder}/"
    actions = f"kib={kib}", f"insert={tape}", f"power={seed}", state
    asked, end = machine(*actions, "run", f"key={NO}", "run", state)
    starts = []
    while (at := folder / f"{len(starts)}.at").exists():
        starts.append(tuple(map(int, at.read_text().split())))
    if starts[-1][0] != end.instructions:
        raise ValueError("the stages end before the program does")
    shown = (asked.shown + end.shown).encode()
    found = []
    for n, (first, following) in enumerate(pairwise(starts)):
        (begun, position, text), (ended, wound, until) = first, following
        key = [f"+key={NO}"] if begun <= asked.instructions < ended else []
        what = [ended - begun, wound], shown[text:until]
        found.append((n, [f"+position={position}", *key], *what))
    return found


def on_rtl(stage, kib, folder):
    """Repeat a stage on the Verilog model.

    Return what differs from the start of the next one or from the display.
    """
    n, actions, end, text = stage
    # About 20 settled steps make an instruction.
    limit = f"+limit={40 * end[0]}"
    done = subprocess.run(
        [
            f"{RTL}{kib // 4}/Vcard_live",
            f"+monitor={folder}/monitor.hex",
            f"+stage={folder}/{n}",
            limit,
            *actions,
        ],
        capture_output=True,
        check=False,
        text=True,
    )
    if done.returncode:
        raise ValueError(done.stdout[-500:])
    stop = re.search(r"^STOP (\d+) (\d+)$", done.stdout, re.M)
    same = dict(
        end=[int(x) for x in stop.groups()] == end,
        ram=(folder / f"{n}.after.ram").read_bytes()
        == (folder / f"{n + 1}.ram").read_bytes(),
        cassette=(folder / f"{n}.after.tap").read_bytes()
        == (folder / f"{n + 1}.tap").read_bytes(),
    )
    shown = bytes.fromhex("".join(re.findall(r"^SHOW (..)$", done.stdout, re.M)))
    same["screen"] = shown == text
    return [f"{name} {n}" for name, ok in same.items() if not ok]


def compare_rtl(cassettes):
    """Take programs through the Verilog model, all stages side by side.

    Return for each what is different from the functional processor.
    """
    with tempfile.TemporaryDirectory() as name, ThreadPoolExecutor(cpu_count()) as pool:
        jobs = []
        for number, (text, kib) in enumerate(cassettes):
            folder = Path(name, str(number))
            folder.mkdir()
            (folder / "monitor.hex").write_text(loader().hex("\n"))
            found = stages(text, kib, folder)
            jobs.append([pool.submit(on_rtl, s, kib, folder) for s in found])
        return [[name for job in row for name in job.result()] for row in jobs]


def on_circuit(text, kib):
    """Compile with one cassette on the circuit model too, and start the result there.

    Return the first difference. A compiler finds no source behind itself and says so.
    """
    steps = one_cassette(text, by=2, kib=kib)[0].instructions
    return replay(input_tape(text, 2), steps, [NO], kib)


def figures(made):
    """What one compilation took, from power-on to OK on the display."""
    second = made["stops"][1]
    return dict(
        bytes=[len(unpack(p).rstrip(b"\0")) for p in programs(made["tape"])],
        ram=second.ram,
        depth=second.depth,
        # With the loading, but without the time that the tape itself takes.
        milliseconds=round(second.ticks / 10000, 1),
        zonesRead=second.loaded,
        zonesRecorded=second.recorded,
        rewinds=second.rewinds,
    )


def long_program(segments=3, lines=60):
    """A program that takes a round for each segment with LEAST"""
    text = "word total = 1000\nbyte n = 0\nword small = 5\n"
    text += "proc add(a: byte)\ntotal += a\nn += 1\nend\n"
    for k in range(1, segments + 1):
        last = k == segments
        text += f"segment\nbyte own = {k}\nproc main(){': byte' if last else ''}\n"
        for i in range(lines):
            text += f"add({(7 * k + i) % 50})\nif n == {i % 9}\ntotal += {i % 5}\nend\n"
        text += f"total += own\nsmall += {k}\n"
        text += "return byte(total + small)\nend\n" if last else "restart\nend\n"
    return text


def cassettes(text):
    """What the slower models compile, and with how much data RAM"""
    return [(text, LEAST), (long_program(), LEAST), (source(), KIB)]


def report(text):
    """Compile the compiler twice on the Iskra, and a program with the result."""
    links = [part["link"] for part in [built(), *built()["segments"]]]
    made = compile_and_run(source(), execute=False)
    found = dict(
        compiler=dict(
            hostBytes=[link["capacity"] - link["free"] for link in links],
            sourceBytes=len(source().encode()),
            **figures(made),
        ),
        generationsMatch=generation(2) == generation(3),
    )
    less = compile_and_run(source(), execute=False, kib=KIB // 2)
    found["lessRam"] = dict(
        kib=KIB // 2,
        rounds=less["rounds"],
        same=less["tape"] == made["tape"],
        milliseconds=figures(less)["milliseconds"],
    )
    made = compile_and_run(text, by=2, kib=LEAST)
    last = made["stops"][-1]
    found["program"] = dict(
        result=made["result"],
        **figures(made),
        runMilliseconds=round(last.ticks / 10000, 1),
    )
    # The whole way with one cassette, from power-on until the program has begun or ended.
    with ThreadPoolExecutor(3) as pool:
        jobs = zip(*cassettes(text))
        found["circuitDifferences"] = list(pool.map(on_circuit, *jobs))
    return made, found


def origin(files, line):
    """The file and the line in it for a line of all the text on the tape"""
    *others, entry = files
    for name in others:
        count = files[name].count("\n")
        if line <= count:
            # The first line has the name.
            return f"{name}:{line - 1}"
        line -= count
    return f"{entry}:{line}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, nargs="?", default=HERE / "self/gcd.fast")
    parser.add_argument("-o", type=Path, default=OUT, help="folder for the cassettes")
    parser.add_argument(
        "--rtl",
        action="store_true",
        help="compare with the Verilog model, which is slow",
    )
    args = parser.parse_args()
    try:
        files = in_order(args.source.name, read_files([args.source]))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.source}: {exc}\n")
    text = list(files.values())
    if args.rtl:
        found = compare_rtl(cassettes(text))
        print(json.dumps(dict(rtlDifferences=found)))
        if any(found):
            parser.exit(1, "the Verilog model differs\n")
        return
    try:
        made, found = report(text)
    except Error as exc:
        parser.exit(1, f"{origin(files, exc.line)}: the Iskra shows {exc}\n")
    except ValueError as exc:
        parser.exit(1, f"{args.source}: {exc}\n")
    args.o.mkdir(parents=True, exist_ok=True)
    (args.o / "compiler.fast").write_text(source())
    (args.o / "compiler.tap").write_bytes(generation(2))
    (args.o / "input.tap").write_bytes(input_tape(text, 2))
    (args.o / f"{args.source.stem}.tap").write_bytes(made["tape"])
    print(json.dumps(found, indent=2))
    if not found["generationsMatch"] or not found["lessRam"]["same"]:
        parser.exit(1, "the compiler does not reproduce itself\n")


if __name__ == "__main__":
    main()
