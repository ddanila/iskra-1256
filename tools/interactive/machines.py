"""Run a common program on both machines, for tests and measurements."""

from collections import Counter
from functools import cache
from pathlib import Path

from ..console import display
from ..fast.common import keyboard_source
from ..fast.projects import build as link
from .observer import run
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
