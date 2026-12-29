"""Compile FAST on the Iskra, with the compiler of examples/fast/self.

The Python compiler builds that compiler once. Everything after it happens on the
simulated machine with the UnHarvard card, which changes cassettes in between.
docs/unharvard.md describes the chain.
"""

import argparse
import json
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .cassette import unpack
from .projects import build, check, read_files
from .monitor import monitor
from .trace import compare

HERE = Path("examples/fast")
CHANGER = Path("build/fast/changer")
OUT = Path("build/fast/self")
# Programs that the Iskra compiled end here and leave their result in B0.
STOP, RESULT = 0x2002, 32
RUN_KEY = 0x4C
# The source with the zero byte that ends it.
LONGEST = 2560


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
def compiler():
    """The compiler as the Python compiler builds it."""
    files = read_files([HERE / "self/compiler.fast", HERE / "lib/tape.asm"])
    return build(dict(entry="compiler.fast", files=files, target="unharvard", opt="s"))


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


def input_tape(text):
    """The first cassette, with the compiler and then the source."""
    return bytes(compiler()["debug"]["tape"]) + zones(text)


class Error(ValueError):
    """What the compiler on the Iskra shows about a wrong program."""

    def __init__(self, shown):
        super().__init__(shown)
        self.code, self.line = map(int, shown[1:].split())


def compile_and_run(text, seed=1, execute=True):
    """Compile from tape to tape and start the result with Reset.

    The result holds the runs, the recorded cassette, and both memories at the end.
    """
    with tempfile.TemporaryDirectory() as folder:
        tape, made, ram, program = (
            Path(folder, n) for n in ("in", "out", "ram", "code")
        )
        tape.write_bytes(input_tape(text))
        actions = [f"insert={tape}", f"power={seed}", "run"]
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
    debug = dict(kib=4, initial={}, pcs={}, tape=tape, loader=loader())
    return compare(dict(bytes=b"", kind=b"", debug=debug), steps)["firstDifference"]


def report(text):
    """Compile and run on the Iskra and tell what it took."""
    made = compile_and_run(text)
    link = compiler()["link"]
    first, second, last = made["stops"]
    payload = unpack(made["tape"])
    return made, dict(
        result=made["result"],
        compilerBytes=link["capacity"] - link["free"],
        compilerRam=second.ram,
        compilerDepth=second.depth,
        # Counted from power-on, with the loading and without the tape's own time.
        milliseconds=round(second.ticks / 10000, 1),
        zonesRead=second.loaded,
        zonesRecorded=second.recorded,
        rewinds=second.rewinds,
        sourceBytes=len(text.encode()),
        programZones=len(payload) // 256,
        programMilliseconds=round(last.ticks / 10000, 1),
        circuitDifference=replay(input_tape(text), first.instructions + 8)
        or replay(made["tape"], last.instructions + 8),
    )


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
    (args.o / "compiler.tap").write_bytes(input_tape(text))
    (args.o / f"{args.source.stem}.tap").write_bytes(made["tape"])
    print(json.dumps(found, indent=2))


if __name__ == "__main__":
    main()
