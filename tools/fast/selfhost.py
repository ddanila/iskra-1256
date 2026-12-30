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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .cassette import programs, unpack, zones
from .projects import build, check
from .syntax import in_display_codes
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
# With this much data RAM the compiler can compile itself. Short programs need only
# LEAST.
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


@lru_cache
def source():
    return (HERE / "self/compiler.fast").read_text()


@lru_cache
def built():
    """The compiler as the Python compiler builds it."""
    files = {"compiler.fast": source()}
    return build(
        dict(entry="compiler.fast", files=files, target="unharvard", opt="s", kib=KIB)
    )


@lru_cache
def generation(n):
    """A cassette with the compiler. The first one comes from the Python compiler, and
    the one before compiled each later one on the Iskra."""
    if n == 1:
        return bytes(built()["debug"]["tape"])
    return compile_and_run(source(), execute=False, by=n - 1)["tape"]


def machine(*actions):
    """Carry out the actions of cosim/changer.c and return its runs."""
    done = subprocess.run(
        [CHANGER, *actions], input=loader(), capture_output=True, check=False
    )
    if done.returncode:
        raise ValueError(done.stderr.decode().strip())
    stops = []
    for row in done.stdout.decode().splitlines():
        _, why, *numbers, shown = row.split()
        text = bytes.fromhex(shown[:-1]).decode()
        stops.append(Stop(why, *map(int, numbers), text))
    return stops


def source_zones(text):
    """A source on tape"""
    return zones(in_display_codes(text))


def input_tape(text, by=1):
    """The first cassette, with the source behind the compiler."""
    return generation(by) + source_zones(text)


# Tokens with more behind them, and how many bytes that is. The rest have none.
OPERANDS = {2: 1, 7: 1, 9: 3, 16: 5, 25: 2, 26: 2, 29: 1, 30: 2, 31: 2, 51: 1, 52: 1}
OPERANDS |= {53: 1}
SKIP, END, DO, PROC, TABLE, LIBRARY, HELP, OPEN = 2, 5, 7, 16, 17, 18, 31, 53
STORE, WIDE_STORE, INDEX, WIDE_INDEX = 25, 26, 51, 52
# Calls name a procedure. The library counts up from FIRST, and a program down to 229.
FIRST = 24
# The variables of the library come last, and so does its table.
VARIABLES, SHARED, ARRAYS, TABLES, GLYPHS = 64, 222, 230, 242, 255
# The variables that need a first value: PAPER, HELD and SEED
FIRST_VALUES = range(224, 227)


def tokens(text):
    """The tokens that the compiler makes of a source before it asks for a cassette."""
    with tempfile.TemporaryDirectory() as folder:
        tape, ram = Path(folder, "tape"), Path(folder, "ram")
        tape.write_bytes(input_tape(text))
        actions = f"insert={tape}", "power=1", "run", f"ram={ram}"
        machine(f"kib={KIB}", *actions)
        # They begin in an array of the common part.
        _, (page, _) = built()["debug"]["frames"]["main"]["variables"]["tokens"]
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
CODE, CALLED, PLACE, PARAMETER, PLAIN = 28, 1, 2, 3, 3
# The array of the library
HEAD = 19


class Routine:
    """A procedure in assembly that becomes a part of the library."""

    def __init__(self, name, body):
        self.name = name
        cells = re.findall(r"(?m)^\.param \w+, byte, (\w+)", body)
        result = re.search(r"(?m)^\.result (\w+), (\w+)", body)
        self.result = result and result[1]
        registers = WORD_REGISTERS if self.result == "word" else REGISTERS

        def rename(text):
            return re.sub(r"\bB[0-3]\b", lambda m: registers.get(m[0], m[0]), text)

        self.params = list(map(rename, cells))
        rows = [r for r in body.splitlines() if not re.match(r"\.\w+ ", r)]
        text = rename(re.sub(r"\.(?=[a-z])", "", "\n".join(rows)))
        if result:
            text = re.sub(r"\bRET\b", f"ADD {rename(result[2])}\nRET", text)
        self.text = text
        self.calls = sorted(set(re.findall(r"CALL (\w+)", text)))

    def declaration(self):
        """A procedure with the same parameters for the compiler."""
        params = ", ".join(f"value{i}: byte" for i in range(len(self.params)))
        result = f": {self.result}\n    return 0" if self.result else ""
        return f"proc {self.name}({params}){result}\nend\n\n"

    def assembled(self, at):
        """The code at an address, and where it calls what."""
        after = 0x3F00
        others = "".join(f"{name}:\nRET\n" for name in self.calls)
        source = f".org ${at:04X}\n{self.text}\n.org ${after:04X}\n{others}"
        made = check(source)
        if "error" in made:
            raise ValueError(f"{self.name}: {made['error']}")
        end = max(i for i in range(after) if made["kind"][i]) + 1
        rows = source.splitlines()
        calls = {
            int(pc) - at: rows[line - 1].split()[1]
            for pc, line in made["lines"].items()
            if rows[line - 1].strip().startswith("CALL ")
        }
        return made["bytes"][at:end], calls

    def tokens(self, numbers):
        """The code in pieces. What differs at another address is a place in it."""
        start = 0x2010
        code, calls = self.assembled(start)
        moved, _ = self.assembled(start + 0x113)
        pieces = []
        for i, cell in enumerate(self.params):
            store = check(f".org $2000\nST {cell}\n")["bytes"][0x2000]
            pieces += [[PARAMETER, VARIABLES + i], [PLAIN + 1, store]]
        at = 0
        while at < len(code):
            if at in calls:
                pieces.append([CALLED, numbers[calls[at]]])
                at += 2
                continue
            if code[at] != moved[at]:
                pieces.append([PLACE, code[at] - (start & 255) + 2 * len(self.params)])
            elif pieces and pieces[-1][0] > PLAIN:
                pieces[-1][0] += 1
                pieces[-1].append(code[at])
            else:
                pieces.append([PLAIN + 1, code[at]])
            at += 1
        return bytes([CODE, *sum(pieces, []), 0, END])


@lru_cache
def routines():
    """What drives the tape and the devices, for native programs as well."""
    found = {}
    for file in ("device", "tape"):
        text = (HERE / f"lib/{file}.asm").read_text()
        for name, body in re.findall(r"(?ms)^\.proc (\w+)\n(.*?)^\.endproc", text):
            found[name] = Routine(name, body)
    return found


def callers_first(calls):
    """Pairs of a caller and what it calls, those of each before those of what it calls."""
    below = {}
    for caller, callee in calls:
        below.setdefault(caller, set()).add(callee)

    def height(n):
        return 1 + max(map(height, below.get(n, ())), default=0)

    return sorted(calls, key=lambda pair: (-height(pair[0]), pair))


def library():
    """The tables of compiler.fast with library.fast, tape.fast and the machine code, and
    the first number that the library does not have.

    What only the library calls gets the last numbers, and the order gives the others.
    """

    shared = ARRAYS - SHARED
    own = (HERE / "self/library.fast").read_text()
    start, end = own.index("proc "), own.index("proc main()")
    # The variables stand first, and MAIN last.
    head, tape = re.split(
        r"(?m)^(?=// A fault)", (HERE / "lib/tape.fast").read_text(), maxsplit=1
    )
    text = own[:start] + head
    text += "".join(r.declaration() for r in routines().values())
    text += own[start:end] + tape + own[end:]
    names = re.findall(r"(?m)^proc (\w+)", text)
    first = re.findall(r"(?m)^proc (\w+)", own[:end])
    first += [n for n in re.findall(r"(?m)^proc (\w+)", tape) if tape.count(n) == 1]
    order = [*first, *(n for n in names if n not in first and n != "main")]
    numbers = {name: FIRST + i for i, name in enumerate(order)}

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
        if op in (PROC, OPEN, DO) and rest[0] >= FIRST + 100:
            rest[0] = numbers[given[rest[0]]]
        if op == PROC:
            rest[1] = variable(rest[1])
        elif op in (STORE, WIDE_STORE, INDEX, WIDE_INDEX):
            rest[0] = variable(rest[0])
        return bytes([variable(op), *rest])

    rows = list(tokens(text))
    # The compiler counts down in the order in which it meets the names.
    given = dict(zip((row[1] for row in rows if row[0] == PROC), names))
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
    for routine in routines().values():
        name = numbers[routine.name]
        found[name] = found[name][:6] + routine.tokens(numbers)
        calls |= {(name, numbers[callee]) for callee in routine.calls}
    # In a program with OUTPUT this one has the number of the other.
    send = numbers["send"]
    found[send] = bytes([PROC, numbers["put_"]]) + found[send][2:]
    # The table goes with the procedure that reads it.
    found[reader] = tables + found[reader]
    for name, n in numbers.items():
        if len(found[n]) > 255:
            raise ValueError(f"{name} is too long for a part of the library")
    pairs = [n for pair in callers_first(calls) for n in pair]
    rare = numbers["refuse"]
    parts = {n: bytes([len(found[n])]) + found[n] for n in numbers.values()}
    return [
        f"table calls = {', '.join(map(str, [*pairs, 0]))}\n",
        f"const p_rare = {rare}\n",
        f"const p_end = {FIRST + len(numbers)}\n",
        stored("rare", b"".join(p for n, p in parts.items() if n >= rare)),
        stored("library", b"".join(p for n, p in parts.items() if n < rare)),
    ]


def stored(name, data):
    """Tables with this data, and a procedure that reads them."""
    parts = [data[i : i + 224] for i in range(0, len(data), 224)]
    rows = [
        f"table {name}_{i} = {', '.join(map(str, part))}\n"
        for i, part in enumerate(parts, 1)
    ]
    reads = [f"return {name}_{i}[spot]\n" for i in range(1, len(parts) + 1)]
    chosen = [
        f"    if part == {i}\n        {read}    end\n"
        for i, read in enumerate(reads[:-1])
    ]
    last = "    " + reads[-1]
    return "".join([*rows, f"\nproc in_{name}(): byte\n", *chosen, last, "end\n"])


def renew():
    """Put the library into compiler.fast."""
    path = HERE / "self/compiler.fast"
    text = path.read_text()
    for new in library():
        word, name = new.split()[:2]
        old = rf"{word} {name} = .*\n"
        if name.endswith("_1"):
            end = f"proc in_{name[:-2]}"
            old = rf"(?s){old[:-4]}.*?\n{end}\(\): byte\n.*?\nend\n"
        text, found = re.subn(old, lambda _: new, text)  # noqa: B023
        if found != 1:
            raise ValueError(f"compiler.fast has no place for {name}")
    path.write_text(text)


class Error(ValueError):
    """What the compiler on the Iskra shows about a wrong program."""

    def __init__(self, shown):
        super().__init__(shown)
        self.code, self.line = map(int, shown[1:].split())


def compile_and_run(text, seed=1, execute=True, by=1, kib=KIB):
    """Compile from tape to tape and start the result with Reset.

    The result holds the runs, the recorded cassette, and both memories at the end.
    """
    with tempfile.TemporaryDirectory() as folder:
        tape, made, ram, program = (
            Path(folder, n) for n in ("in", "out", "ram", "code")
        )
        tape.write_bytes(input_tape(text, by))
        actions = [f"kib={kib}", f"insert={tape}", f"power={seed}", "run"]
        stops = machine(*actions)
        if stops[0].why != "key":
            if stops[0].shown.startswith("?"):
                raise Error(stops[0].shown)
            raise ValueError(f"the compiler stopped: {stops[0]}")
        actions += ["insert=", f"key={YES}", "run", f"save={made}"]
        if execute:
            actions += ["reset", "run", f"ram={ram}", f"program={program}"]
        stops = machine(*actions)
        if stops[1].why != "stop" or stops[1].shown != "OK":
            raise ValueError(f"the compiler stopped: {stops[1]}")
        result = dict(stops=stops, tape=made.read_bytes())
        if execute:
            if stops[2].why != "stop" or stops[2].pc != STOP:
                raise ValueError(f"the program stopped: {stops[2]}")
            result.update(
                ram=ram.read_bytes(),
                program=program.read_bytes(),
                result=ram.read_bytes()[RESULT],
            )
        return result


def two_cassettes(source, answer=YES, seed=1, by=1, kib=KIB):
    """Compile the first source of a cassette that does not hold the compiler.

    The Iskra asks for that cassette and then for its own again. With NO the program lands
    behind the compiler. Return the runs and the cassette with the program.
    """
    with tempfile.TemporaryDirectory() as folder:
        compiler, tape = Path(folder, "compiler"), Path(folder, "tape")
        compiler.write_bytes(generation(by))
        tape.write_bytes(source)
        actions = [f"kib={kib}", f"insert={compiler}", f"power={seed}", "run"]
        actions += [f"insert={tape}", f"key={YES}", "run"]
        actions += [f"insert={compiler}", f"key={YES}", "run"]
        actions += ["insert="] if answer == YES else []
        actions += [f"key={answer}", "run", f"save={tape}"]
        actions += ["reset", "run"] if answer == YES else []
        return machine(*actions), tape.read_bytes()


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


def on_rtl(text, kib=LEAST, seed=1):
    """Do it with one cassette on the Verilog model.

    Return what is different from one_cassette at the end.
    """
    end, after, made = one_cassette(text, seed, by=2, kib=kib)
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        ram = folder / "ram.hex"
        machine(f"kib={kib}", f"power={seed}", f"ram={ram}")
        for path, data in ((folder / "monitor.hex", loader()), (ram, ram.read_bytes())):
            path.write_text(data.hex("\n"))
        (folder / "before.tap").write_bytes(input_tape(text, 2))
        # About 20 settled steps make an instruction.
        limit = 40 * end.instructions
        actions = f"+folder={folder}", f"+key={NO}", f"+limit={limit}"
        done = subprocess.run(
            [f"{RTL}{kib // 4}/Vcard_live", *actions],
            capture_output=True,
            check=False,
            text=True,
        )
        if done.returncode:
            raise ValueError(done.stdout[-500:])
        seen = dict(re.findall(r"^(STOP|SHOW) (\w+)$", done.stdout, re.M))
        shown = re.findall(r"^SHOW (..)$", done.stdout, re.M)
        found = dict(
            instructions=int(seen["STOP"]) == end.instructions,
            ram=bytes.fromhex((folder / "after.hex").read_text()) == after,
            cassette=(folder / "after.tap").read_bytes() == made,
            screen=bytes.fromhex("".join(shown))
            == b"NEW TAPE Y/N" + end.shown.encode(),
        )
    return [name for name, same in found.items() if not same]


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
    made = compile_and_run(text, by=2, kib=LEAST)
    last = made["stops"][-1]
    found["program"] = dict(
        result=made["result"],
        **figures(made),
        runMilliseconds=round(last.ticks / 10000, 1),
    )
    # The whole way with one cassette, from power-on until the program has begun or ended.
    cassettes = [(text, LEAST), (source(), KIB)]
    with ThreadPoolExecutor(2) as pool:
        found["circuitDifferences"] = list(pool.map(on_circuit, *zip(*cassettes)))
    return made, found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, nargs="?", default=HERE / "self/gcd.fast")
    parser.add_argument("-o", type=Path, default=OUT, help="folder for the cassettes")
    parser.add_argument(
        "--library", action="store_true", help="put the library into compiler.fast"
    )
    parser.add_argument(
        "--rtl",
        action="store_true",
        help="compare with the Verilog model, which is slow",
    )
    args = parser.parse_args()
    if args.rtl:
        cassettes = [(args.source.read_text(), LEAST), (source(), KIB)]
        with ThreadPoolExecutor(2) as pool:
            found = list(pool.map(on_rtl, *zip(*cassettes)))
        print(json.dumps(dict(rtlDifferences=found)))
        if any(found):
            parser.exit(1, "the Verilog model differs\n")
        return
    if args.library:
        renew()
        return
    try:
        text = args.source.read_text()
        made, found = report(text)
    except Error as exc:
        parser.exit(1, f"{args.source}: the Iskra shows {exc}\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.source}: {exc}\n")
    args.o.mkdir(parents=True, exist_ok=True)
    (args.o / "compiler.tap").write_bytes(generation(2))
    (args.o / "input.tap").write_bytes(input_tape(text, 2))
    (args.o / f"{args.source.stem}.tap").write_bytes(made["tape"])
    print(json.dumps(found, indent=2))
    if not found["generationsMatch"]:
        parser.exit(1, "the compiler does not reproduce itself\n")


if __name__ == "__main__":
    main()
