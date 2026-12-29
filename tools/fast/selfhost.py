"""Compile FAST on the Iskra, with the compiler of examples/fast/self.

The Python compiler builds that compiler once. Then the compiler makes itself from its
own source. All of this happens on the simulated machine with the UnHarvard card, which
changes cassettes in between. docs/unharvard.md describes the chain.
"""

import argparse
import json
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .cassette import unpack
from .projects import build, check
from .monitor import monitor
from .trace import difference

HERE = Path("examples/fast")
CHANGER = Path("build/fast/changer")
OUT = Path("build/fast/self")
# Programs that the Iskra compiled end here and leave their result in B0.
STOP, RESULT = 0x2002, 32
RUN_KEY = 0x4C
# The compiler needs this much data RAM. What it makes runs with less.
KIB = 8
# The two programs that make up the compiler.
PARTS = "reader", "writer"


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


def source(part):
    return (HERE / f"self/{part}.fast").read_text()


@lru_cache
def built(part):
    """A part of the compiler as the Python compiler builds it."""
    files = {part + ".fast": source(part)}
    return build(
        dict(entry=part + ".fast", files=files, target="unharvard", opt="s", kib=KIB)
    )


@lru_cache
def generation(n):
    """The tapes of both parts. The first ones come from the Python compiler, and each
    later pair was compiled on the Iskra by the pair before it."""
    if n == 1:
        return tuple(bytes(built(part)["debug"]["tape"]) for part in PARTS)
    return tuple(
        compile_and_run(source(part), execute=False, by=n - 1)["tape"] for part in PARTS
    )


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


def zones(text):
    """The source as it lies on tape. A zero byte ends it."""
    if "\0" in text or text.splitlines() != text.removesuffix("\n").split("\n"):
        raise ValueError("lines must end in a line feed and hold no control characters")
    data = text.encode() + b"\0"
    return data.ljust(-(-len(data) // 256) * 256, b"\0")


def input_tape(text, by=1):
    """The first cassette, with the source between the parts of the compiler."""
    reader, writer = generation(by)
    return reader + zones(text) + writer


class Error(ValueError):
    """What the compiler on the Iskra shows about a wrong program."""

    def __init__(self, shown):
        super().__init__(shown)
        self.code, self.line = map(int, shown[1:].split())


def compile_and_run(text, seed=1, execute=True, by=1):
    """Compile from tape to tape and start the result with Reset.

    The result holds the runs, the recorded cassette, and both memories at the end.
    """
    with tempfile.TemporaryDirectory() as folder:
        tape, made, ram, program = (
            Path(folder, n) for n in ("in", "out", "ram", "code")
        )
        tape.write_bytes(input_tape(text, by))
        actions = [f"kib={KIB}", f"insert={tape}", f"power={seed}", "run"]
        stops = machine(*actions)
        if stops[0].why != "key":
            if stops[0].shown.startswith("?"):
                raise Error(stops[0].shown)
            raise ValueError(f"the compiler stopped: {stops[0]}")
        actions += ["insert=", f"key={RUN_KEY}", "run", f"save={made}"]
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


def replay(tape, steps):
    """Boot a cassette on the circuit model beside the functional one.

    Return the first difference. The circuit model stops where a key is awaited.
    """
    debug = dict(kib=KIB, initial={}, pcs={}, tape=tape, loader=loader())
    return difference(dict(bytes=b"", kind=b"", debug=debug), steps)


def figures(made, tape):
    """What one compilation took, from power-on to OK on the display."""
    first, second = made["stops"][:2]
    return dict(
        bytes=len(unpack(made["tape"]).rstrip(b"\0")),
        ram=second.ram,
        depth=second.depth,
        # With the loading, but without the time that the tape itself takes.
        milliseconds=round(second.ticks / 10000, 1),
        zonesRead=second.loaded,
        zonesRecorded=second.recorded,
        rewinds=second.rewinds,
        # The rest of the run needs another cassette, which this model cannot change.
        circuitDifference=replay(tape, first.instructions + 8),
    )


def report(text):
    """Compile the compiler twice on the Iskra, and a program with the result."""
    found = {}
    for part in PARTS:
        link = built(part)["link"]
        made = compile_and_run(source(part), execute=False)
        found[part] = dict(
            hostBytes=link["capacity"] - link["free"],
            sourceBytes=len(source(part).encode()),
            **figures(made, input_tape(source(part))),
        )
    found["generationsMatch"] = generation(2) == generation(3)
    made = compile_and_run(text, by=2)
    last = made["stops"][2]
    found["program"] = dict(
        result=made["result"],
        **figures(made, input_tape(text, 2)),
        runMilliseconds=round(last.ticks / 10000, 1),
        runCircuitDifference=replay(made["tape"], last.instructions + 8),
    )
    return made, found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, nargs="?", default=HERE / "self/gcd.fast")
    parser.add_argument("-o", type=Path, default=OUT, help="folder for the cassettes")
    args = parser.parse_args()
    try:
        text = args.source.read_text()
        made, found = report(text)
    except Error as exc:
        parser.exit(1, f"{args.source}: the Iskra shows {exc}\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.source}: {exc}\n")
    args.o.mkdir(parents=True, exist_ok=True)
    for part, tape in zip(PARTS, generation(2)):
        (args.o / f"{part}.tap").write_bytes(tape)
    (args.o / "input.tap").write_bytes(input_tape(text, 2))
    (args.o / f"{args.source.stem}.tap").write_bytes(made["tape"])
    print(json.dumps(found, indent=2))
    if not found["generationsMatch"]:
        parser.exit(1, "the compiler does not reproduce itself\n")


if __name__ == "__main__":
    main()
