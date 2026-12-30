"""Run a common program on both machines, for tests and measurements."""

from collections import Counter
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from ..console import display
from ..fast import selfhost
from ..fast.cassette import programs, unpack
from ..fast.common import keyboard_source
from ..fast.projects import build as link
from ..fast.syntax import SCREEN
from ..fast.targets import CARD
from .observer import Cassette, run
from .rom import build
from .rom.editor import FILL, FIRST, PAGES
from .rom.machine import contacts, session

OUT = Path("build/interactive")


def typed(text, keys=b"", strict=True, tape=None, devices=None):
    """Type a program, press RUN and then the given keys."""
    lines, _, _ = keyboard_source(text, strict)
    _, ram, stats, events = session(
        bytes(contacts(lines + "<RUN>")) + keys, tape=tape, devices=devices
    )
    return stats, events, ram


def compiled(text, keys=b"", strict=True, opt=2, tape=None, devices=None):
    files = {"main.fi": text}
    image = link(dict(entry="main.fi", files=files, args=[], strict=strict, opt=opt))
    debug = image["debug"]
    stops = {"DONE": debug["done"], "FAULT": debug.get("rangeTrap", 65535)}
    stats, ram, events = run(
        (image["bytes"], image["kind"], stops),
        bytes(4096),
        keys,
        tape=tape,
        devices=devices,
    )
    stats["rom"] = sum(map(bool, image["kind"]))
    return stats, events, ram


def listed(text, strict=True):
    """What LINE with a name records of a program, as text."""
    tape = Cassette()
    session(keyboard_source(text, strict)[0] + '<LINE>"TEXT"\n', tape=tape)
    data = bytes(tape.data)
    codes = data[: data.index(0)]
    return "".join("\n" if c == 10 else SCREEN[c - 32] for c in codes)


def native(text, keys=b"", checked=True):
    """The same as compiled() for a native program."""
    files = {"main.fast": text}
    image = link(dict(entry="main.fast", files=files, args=[], checked=checked))
    debug = image["debug"]
    stops = {"DONE": debug["done"], "FAULT": debug.get("rangeTrap", 65535)}
    return run((image["bytes"], image["kind"], stops), bytes(4096), keys)


def built_on_iskra(text, kib=32):
    """The card with a native program that the compiler on the Iskra has compiled."""
    made = selfhost.compile_and_run(text, execute=False, kib=kib)
    code = unpack(programs(made["tape"])[0])
    # The loader in the lower half only jumps to the program. The upper one is RAM.
    size = CARD.capacity
    start = bytes([48, CARD.origin >> 8, 0])
    kinds = b"\1" * len(start)
    memory = start.ljust(size, b"\0") + code.ljust(size, b"\0")
    # A program ends at 2002, and at 2004 with a wrong index.
    stops = {"DONE": CARD.origin + 2, "FAULT": CARD.origin + 4}
    return memory, kinds.ljust(size, b"\0") + b"\1" * size, stops


def recompiled(text, keys=b"", strict=True, tape=None, devices=None):
    """Compile on the Iskra what LINE with a name records, and start that."""
    card = built_on_iskra(listed(text, strict))
    stats, ram, events = run(card, bytes(4096), keys, tape=tape, devices=devices)
    return stats, events, ram


def one_iskra(text, seed=1, kib=32):
    """Type a program, write it to tape, compile it and start it, all on one Iskra.

    The card holds FAST Interactive, which starts because the drive is empty. The runs
    from the power cycle on come back: the questions of the compiler, and the program.
    """
    with TemporaryDirectory() as folder:
        names = "firmware", "compiler", "source", "program"
        firmware, compiler, source, program = (Path(folder, n) for n in names)
        firmware.write_bytes(build()[1][0].ljust(16384, b"\0"))
        compiler.write_bytes(selfhost.generation(1))
        actions = [f"firmware={firmware}", f"kib={kib}", f"power={seed}", "run"]
        for key in contacts(keyboard_source(text)[0] + '<LINE>"TEXT"\n'):
            actions += [f"key={key}", "run"]
        typing = actions.count("run")
        actions += [f"save={source}", f"insert={compiler}", f"power={seed + 1}", "run"]
        for cassette in (f"{source}", f"{compiler}", ""):
            actions += [f"insert={cassette}", f"key={selfhost.YES}", "run"]
        actions += [f"save={program}", "reset", "run"]
        return selfhost.machine(*actions)[typing:]


def screen(events):
    return display(bytes(c for c, _ in events["D"]))


def stored(ram):
    """Bytes of RAM that hold the program itself."""
    used = ram[2 * 256 + FILL + FIRST : 2 * 256 + FILL + PAGES]
    return sum(n for n in used if n != 255)


@cache
def owners():
    """The routine of each address. One inside another comes after it."""
    _, (_, _, symbols), cost = build()
    owner = {}
    for name in sorted(cost, key=cost.get, reverse=True):
        start = symbols[name.upper()]
        owner.update(dict.fromkeys(range(start, start + cost[name]), name))
    return owner


def routines(events):
    """Ticks spent in each routine of the resident ROM."""
    owner = owners()
    ticks = Counter()
    for pc, _, spent in events["P"]:
        ticks[owner[pc]] += spent
    return ticks
