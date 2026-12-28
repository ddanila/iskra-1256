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
from .rom.machine import after, contacts, finish

SOURCES = Path("examples/fast/games")
P7_LIST = "ЛИСТ"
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
    # Keys after СЧЕТ and after RUN, or a function that finds when to press them.
    p7: bytes | Callable
    keys: bytes | Callable
    follow: Callable  # display and key events -> seconds of each step, what they show
    ram: int = 4096


def gaps(times):
    return [(b - a) / 1e7 for a, b in zip(times, times[1:], strict=False)]


def turns(events, keys):
    """The display when each key is taken, and the time to answer the last one."""
    screen, events = Screen(), iter(events)
    ahead = next(events, None)
    for i, (key, at) in enumerate(keys):
        until = keys[i + 1][1] if i + 1 < len(keys) else float("inf")
        last = at
        while ahead and ahead[1] < at:
            screen.write(ahead[0])
            ahead = next(events, None)
        before = screen.text()
        while ahead and ahead[1] < until:
            screen.write(ahead[0])
            last = ahead[1]
            ahead = next(events, None)
        yield key, before, screen.text(), (last - at) / 1e7


def generations(events, keys):
    """Life clears the display for each generation and then takes the next step."""
    found = [
        (at, tuple(row for row in rows[1:]))
        for at, rows in pictures(events)
        if re.match(r"\d+(-| G)", rows[0].strip())
    ]
    # The last picture may be unfinished.
    return gaps([at for at, _ in found]), [rows for _, rows in found[:-1]]


def rallies(events, keys):
    """Pong moves a ball. The score stands on the display before each serve."""
    balls = [at for code, at in events if code == ord("*")]
    found = (
        re.search(r"(\d+) *: *(\d+)", "".join(rows[:3])) for _, rows in pictures(events)
    )
    scores = [tuple(map(int, m.groups())) for m in found if m]
    return gaps(balls), list(dict.fromkeys(scores))


def board(rows):
    """The tiles of 2048, which are four rows and ten columns apart."""
    return [
        int(re.sub(r"\D", "", rows[y + 1][x : x + 10]) or 0)
        for y in range(0, 16, 4)
        for x in range(0, 40, 10)
    ]


def slide(tiles, key):
    """The board after a move, before the new tile, and the points it brings."""
    tiles, points = list(tiles), 0
    for line in range(4):
        cells = [line * 4 + i if key in (4, 6) else i * 4 + line for i in range(4)]
        if key in (2, 6):
            cells.reverse()
        row, joined = [], True
        for tile in filter(None, [tiles[i] for i in cells]):
            if not joined and row[-1] == tile:
                row[-1] *= 2
                points += row[-1]
                joined = True
            else:
                row.append(tile)
                joined = False
        for i, tile in zip(cells, row + [0] * (4 - len(row)), strict=True):
            tiles[i] = tile
    return tiles, points


def moves(events, keys):
    """Check every move of 2048. Each machine draws its own random tiles."""
    seconds, legal, score = [], [], 0
    for key, before, after_, time in turns(events, keys):
        if key not in (2, 4, 6, 8):
            continue
        was, now = board(before), board(after_)
        want, points = slide(was, key)
        score += points
        new = [b for a, b in zip(want, now, strict=True) if a != b]
        if want == was:
            legal.append(now == was)
        else:
            seconds.append(time)
            legal.append(
                len(new) == 1
                and new[0] in (2, 4)
                and sum(now) == sum(want) + new[0]
                and score == int(after_[3][40:])
            )
    if not all(legal):
        raise ValueError(f"2048 breaks a rule at move {legal.index(False) + 1}")
    return seconds, legal


def steps(events, keys):
    """Sokoban's map and its three numbers after each key."""
    answers = [
        (time, [row[:40].rstrip() for row in rows[:14]], re.findall(r"\d+", rows[14]))
        for key, _, rows, time in turns(events, keys)
    ]
    return [time for time, *_ in answers if 0 < time < 1], [a[1:] for a in answers]


def foes(events):
    """When Xonix draws an enemy, and the display then."""
    screen, last = Screen(), None
    for code, at in events:
        screen.write(code)
        if last == ord("(") and code == ord(")"):
            yield at, screen.text()
        last = code


def field(events, keys):
    """Xonix draws one enemy in each step of the game."""
    found = [
        (at, [row[:56].rstrip() for row in rows[:13]], re.findall(r"\d+", rows[14]))
        for at, rows in foes(events)
    ]
    return gaps([at for at, *_ in found]), [f[1:] for f in found[: FLIGHT[-1][0]]]


def pilot(play_):
    """Press the keys of Xonix at the same steps of the game on each machine.

    The first enemy starts in a column that depends on how long the title stays.
    """
    for wait in range(9000, 10500, 40):
        keys = after(wait, bytes([START]))
        display, _ = play_(keys + finish(7000))
        _, rows = next(foes(display))
        column = max(row[:56].find("()") for row in rows)
        if column == COLUMN:
            break
    else:
        raise ValueError(f"no enemy starts in column {COLUMN}")
    pressed = play_(keys + finish(1))[1][-1][1]
    for step, key in FLIGHT:
        display, _ = play_(keys + finish(10000))
        at = [at for at, _ in foes(display)][step]
        keys += after((at - pressed) / 10000, bytes([key]))
        pressed = at
    return keys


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

    def attempt(more):
        _, _, events = run((*firmware(), {}), bytes(port.ram), keys + more, True)
        return since(events, len(keys))

    _, _, before = run((*firmware(), {}), bytes(port.ram), p7_keys([P7_LIST]), True)
    listed = p7_keys([*lines[:-1], P7_LIST])
    _, _, after_ = run((*firmware(), {}), bytes(port.ram), listed, True)
    return dict(
        bytes=free(before) - free(after_),
        keys=len(keys) - 1,
        play=attempt(chosen(port.p7, attempt)),
    )


def chosen(keys, attempt):
    return keys if isinstance(keys, bytes) else keys(attempt)


def since(events, count):
    """The display and the keys after the first ones, which type the program."""
    keys = [k[:2] for k in events["K"]]
    start = keys[count - 1][1] if count else 0
    return [d for d in events["D"] if d[1] > start], keys[count:]


def free(events):
    """The number of free bytes that ЛИСТ shows last."""
    text = "".join(chr(c) if 32 <= c < 127 else " " for c, _ in events["D"])
    return int(text.rpartition("=")[2].split()[0])


def play(port):
    # A pause between steps is for the player. The step itself is compared.
    source = re.sub(
        r"const pace = \d+",
        "const pace = 0",
        (SOURCES / (port.name + ".fi")).read_text(),
    )
    rows = {"П7": play_p7(port)}
    typing = bytes(contacts(keyboard_source(source)[0]))
    keys = chosen(
        port.keys, lambda more: since(typed(source, more)[1], len(typing) + 1)
    )
    stats, events, ram = typed(source, keys)
    rows["Interactive"] = dict(
        bytes=stored(ram), keys=len(typing), play=since(events, len(typing) + 1)
    )
    keys = chosen(port.keys, lambda more: since(compiled(source, more)[1], 0))
    stats, events, _ = compiled(source, keys)
    rows["Native"] = dict(bytes=stats["rom"], keys=None, play=since(events, 0))
    want = None
    for machine, row in rows.items():
        seconds, seen = port.follow(*row.pop("play"))
        if not seconds or len(seen) < 2:
            raise ValueError(f"{port.name} on {machine} made no step")
        row["seconds"] = median(seconds)
        if want is None:
            want = seen
        elif len(seen) < len(want) or seen[: len(want)] != want:
            i = next(
                (i for i, (a, b) in enumerate(zip(want, seen, strict=False)) if a != b),
                len(seen),
            )
            raise ValueError(
                f"{port.name} on {machine} differs at {i} of {len(want)}:\n"
                f"{want[i]}\n{seen[i] if i < len(seen) else 'nothing'}"
            )
    return rows


# An R-pentomino, whose first generations have no symmetry.
CELLS = [(31, 6), (32, 6), (30, 7), (31, 7), (31, 8)]


def life_p7():
    rows = [row for x, y in CELLS for row in ("1", str(x), str(y))]
    return p7_keys([*rows, "2"]) + finish(230000)


def life():
    text = "".join(f"{x}\n{y}\n" for x, y in CELLS)
    return bytes(contacts(text + "0\n")) + finish(33000)


def rally(first):
    """Serve and miss, then serve and return the ball once."""
    waits = (first, 5000, 750)
    return b"".join(after(ms, bytes([1])) for ms in waits)


# ПУСК starts a game of 2048.
START = 81
# Cut the sea in two, go right, go up and back into the trail, then cut again.
# 255 ends the run.
COLUMN = 8
FLIGHT = [(2, 2), (20, 6), (24, 8), (28, 2), (40, 8), (70, 255)]
MOVES = [4, 8, 6, 8, 4, 2] * 5


def presses(contacts_, first, gap):
    return b"".join(
        after(gap if i else first, bytes([key])) for i, key in enumerate(contacts_)
    ) + finish(gap)


def solution(wait):
    """Solve level 1 of Sokoban, start level 2, then step, undo and push."""
    text = Path("tools/sokoban-levels.txt").read_text().split("\n\n")
    keys = ["lurd".index(c.lower()) for c in "".join(text[1].split())]
    keys = [(4, 8, 6, 2)[k] for k in keys]
    first = presses(keys, wait, 300)[: -len(finish(1))]
    return first + presses([START], 300, 6000)[:-5] + presses([6, 6, 5, 4], 6000, 600)


PORTS = [
    Port("life", "generation", life_p7(), life(), generations, ram=8192),
    Port(
        "pong",
        "ball step",
        p7_keys(["АЛЕКС", "ИРА"]) + rally(9000) + finish(5000),
        rally(1000) + finish(5000),
        rallies,
    ),
    Port(
        "game2048",
        "move",
        after(9000, bytes([START])) + presses(MOVES, 2000, 1500),
        presses(MOVES, 3000, 1500),
        moves,
    ),
    Port("sokoban", "step", solution(9000), solution(9000), steps),
    Port("xonix", "step", pilot, pilot, field),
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
