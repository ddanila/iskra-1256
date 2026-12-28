"""Compare П7 programs with their FAST ports, typed and compiled.

Each port replays the same play on three machines and must reach the same
picture. The report gives the time of one step, such as a generation or a
flight, with the memory and the keys that each version takes.
"""

import argparse
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from ..compatibility import listing
from ..console import encode
from ..fast.common import keyboard_source
from .corpus import firmware
from .machines import OUT, compiled, stored, typed
from .observer import run
from .rom.machine import after, contacts

SOURCES = Path("examples/fast/games")
P7_STOP, P7_LIST = 0x4E, "ЛИСТ"
WIDTH, HEIGHT = 64, 16


class Screen:
    """The characters that a program leaves on the display."""

    def __init__(self):
        self.clear()

    def clear(self):
        self.x = self.y = 0
        self.rows = [[" "] * WIDTH for _ in range(HEIGHT)]

    def down(self):
        self.y += 1
        if self.y == HEIGHT:
            self.y -= 1
            self.rows = [*self.rows[1:], [" "] * WIDTH]

    def write(self, code):
        code &= 127
        if self.x == WIDTH and (code in (9, 10) or code >= 32):
            self.x = 0
            if code != 10:
                self.down()
        if code == 1:
            self.x = self.y = 0
        elif code in (3, 14, 15):
            self.clear()
        elif code == 8:
            self.x = max(self.x - 1, 0)
        elif code == 9:
            self.x += 1
        elif code == 10:
            self.down()
        elif code == 12:
            self.y = max(self.y - 1, 0)
        elif code == 13:
            self.x = 0
        elif code >= 32:
            self.rows[self.y][self.x] = chr(code)
            self.x += 1

    def text(self):
        return ["".join(row).rstrip() for row in self.rows]


def pictures(events):
    """What stood on the display each time that it was cleared, and at the end."""
    screen = Screen()
    since = 0
    for code, ticks in events:
        if code & 127 in (3, 14, 15):
            yield since, screen.text()
            since = ticks
        screen.write(code)
    yield since, screen.text()


@dataclass
class Port:
    name: str
    step: str  # what the time is for
    p7: bytes  # keys after СЧЕТ
    keys: bytes  # keys after RUN
    follow: Callable  # display events -> times of the steps, what they show
    ram: int = 4096


def generations(events):
    """Life clears the display for each generation and then takes the next step."""
    found = [
        (at, tuple(row for row in rows[1:]))
        for at, rows in pictures(events)
        if re.match(r"\d+(-| G)", rows[0].strip())
    ]
    # The last picture may be unfinished.
    return [at for at, _ in found], [rows for _, rows in found[:-1]]


def rallies(events):
    """Pong moves a ball. The score stands on the display before each serve."""
    balls = [at for code, at in events if code == ord("*")]
    found = (
        re.search(r"(\d+) *: *(\d+)", "".join(rows[:3])) for _, rows in pictures(events)
    )
    scores = [tuple(map(int, m.groups())) for m in found if m]
    return balls, list(dict.fromkeys(scores))


def program(name):
    """The lines of a П7 listing, and what its session types after СЧЕТ."""
    lines = listing(Path(f"software/{name}.txt")).splitlines()
    start = lines.index("СЧЕТ") + 1
    return lines[:start]


def p7_keys(lines):
    return b"".join(bytes(int(x, 16) for x in encode(row).split()) for row in lines)


def play_p7(port):
    lines = program(port.name)
    keys = p7_keys(lines)
    _, _, events = run((*firmware(), {}), bytes(port.ram), keys + port.p7, True)
    _, _, before = run((*firmware(), {}), bytes(port.ram), p7_keys([P7_LIST]), True)
    listed = p7_keys([*lines[:-1], P7_LIST])
    _, _, after_ = run((*firmware(), {}), bytes(port.ram), listed, True)
    shown = [c for c, t in events["D"] if t > events["K"][len(keys) - 1][1]]
    display = events["D"][-len(shown) :]
    return dict(bytes=free(before) - free(after_), keys=len(keys) - 1, display=display)


def free(events):
    """The number of free bytes that ЛИСТ shows last."""
    text = "".join(chr(c) if 32 <= c < 127 else " " for c, _ in events["D"])
    return int(text.rpartition("=")[2].split()[0])


def play(port):
    source = (SOURCES / (port.name + ".fi")).read_text()
    rows = {"П7": play_p7(port)}
    typing = bytes(contacts(keyboard_source(source)[0]))
    stats, events, ram = typed(source, port.keys)
    shown = [d for d in events["D"] if d[1] > events["K"][len(typing)][1]]
    rows["Interactive"] = dict(bytes=stored(ram), keys=len(typing), display=shown)
    stats, events, _ = compiled(source, port.keys)
    rows["Native"] = dict(bytes=stats["rom"], keys=None, display=events["D"])
    want = None
    for machine, row in rows.items():
        times, seen = port.follow(row.pop("display"))
        gaps = [(b - a) / 1e7 for a, b in zip(times, times[1:], strict=False)]
        if not gaps or len(seen) < 2:
            raise ValueError(f"{port.name} on {machine} made no step")
        row["seconds"] = median(gaps)
        if want is None:
            want = seen
        elif len(seen) < len(want) or seen[: len(want)] != want:
            raise ValueError(f"{port.name} on {machine} shows another picture")
    return rows


# An R-pentomino, whose first generations have no symmetry.
CELLS = [(31, 6), (32, 6), (30, 7), (31, 7), (31, 8)]


def life_p7():
    rows = [row for x, y in CELLS for row in ("1", str(x), str(y))]
    return p7_keys([*rows, "2"]) + after(230000, bytes([P7_STOP]))


def life():
    text = "".join(f"{x}\n{y}\n" for x, y in CELLS)
    return bytes(contacts(text + "0\n")) + after(33000, bytes([1]))


def rally(first):
    """Serve and miss, then serve and return the ball once."""
    waits = (first, 5000, 750)
    return b"".join(after(ms, bytes([1])) for ms in waits)


PORTS = [
    Port("life", "generation", life_p7(), life(), generations, ram=8192),
    Port(
        "pong",
        "ball step",
        p7_keys(["АЛЕКС", "ИРА"]) + rally(9000) + after(5000, bytes([P7_STOP])),
        rally(1000) + after(5000, bytes([1])),
        rallies,
    ),
]


def report(names=None):
    out = [
        "# П7 programs and their FAST ports",
        "",
        "Bytes are the program in RAM, or in ROM for native code. Keys are those that",
        "type the program. Times are milliseconds on the original processor.",
        "",
        "| Program | Step | Machine | Bytes | Keys | Time | Faster than П7 |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for port in PORTS:
        if names and port.name not in names:
            continue
        rows = play(port)
        for machine, row in rows.items():
            speed = rows["П7"]["seconds"] / row["seconds"]
            out.append(
                f"| {port.name} | {port.step} | {machine} | {row['bytes']} "
                f"| {row['keys'] or ''} | {row['seconds'] * 1000:.1f} | {speed:.1f}× |"
            )
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="ports to compare, or all")
    text = report(parser.parse_args().names)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ports.md").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
