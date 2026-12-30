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
SKIP, DO, PROC, TABLE, LIBRARY, HELP, OPEN = 2, 7, 16, 17, 18, 31, 53
STORE, WIDE_STORE, INDEX, WIDE_INDEX = 25, 26, 51, 52
# Calls name a procedure. The library counts up from FIRST, and a program down to 229.
FIRST, LAST_OWN = 24, 229
# The variables of the library come last, and so does its table.
VARIABLES, SHARED, ARRAYS, TABLES, GLYPHS = 64, 223, 230, 242, 255
# The variables that need a first value, and the procedure that gives it
HELD, START = 225, 10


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


def library():
    """The tables of compiler.fast with the procedures of library.fast.

    The procedures get their numbers in the order of the library.
    """

    shared = ARRAYS - SHARED

    def variable(n):
        """The numbers of the variables of the library, of others and of its table."""
        if n < VARIABLES or ARRAYS <= n < TABLES:
            return n
        if n >= TABLES:
            return GLYPHS
        return n - shared if n >= VARIABLES + shared else n - VARIABLES + SHARED

    def number(token):
        """The same token with the numbers that its names have in the library."""
        op, *rest = token
        if op in (PROC, OPEN, DO) and rest[0] >= FIRST + 100:
            rest[0] = FIRST + LAST_OWN - rest[0]
        if op == PROC:
            rest[1] = variable(rest[1])
        elif op in (STORE, WIDE_STORE, INDEX, WIDE_INDEX):
            rest[0] = variable(rest[0])
        return bytes([variable(op), *rest])

    found, calls, tables, reader = [], [], b"", 0
    for token in map(number, tokens((HERE / "self/library.fast").read_text())):
        if token[0] == LIBRARY:
            break
        if token[0] == TABLE:
            tables = token
        elif token[0] == PROC:
            found.append(token)
        elif found and token[0] != SKIP:
            found[-1] += token
            if token[0] == INDEX and token[1] == GLYPHS:
                reader = len(found) - 1
            if token[0] in (OPEN, DO, HELP) and token[1] >= FIRST:
                calls.append((FIRST + len(found) - 1, token[1]))
            elif token[0] in (HELD, HELD + 1) and len(found) - 1 > START:
                # MAIN has to give these their first values.
                calls.append((FIRST + len(found) - 1, FIRST + START))
    # The table goes with the procedure that reads it. The last one is MAIN.
    found[reader] = tables + found[reader]
    data = b"".join(bytes([len(x)]) + x for x in found[:-1])
    parts = [data[i : i + 224] for i in range(0, len(data), 224)]
    pairs = [n for pair in sorted(set(calls), reverse=True) for n in pair]
    return [
        f"table {name} = {', '.join(map(str, part))}\n"
        for name, part in [
            *((f"library_{i}", part) for i, part in enumerate(parts, 1)),
            ("calls", [*pairs, 0]),
        ]
    ]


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
        "--library", action="store_true", help="show the tables for library.fast"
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
        print(*library(), sep="", end="")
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
