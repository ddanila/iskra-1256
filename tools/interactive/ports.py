"""Compare П7 programs with their FAST ports, typed and compiled.

Each port replays the same play on three machines and must reach the same
picture. The report gives the time of one step, such as a generation or a
flight, with the memory and the keys that each version takes.
"""

import argparse
import random
import re
from bisect import bisect_left
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from statistics import geometric_mean, median

from ..compatibility import listing
from ..console import SCREEN, encode
from ..fast.common import keyboard_source
from ..trainer import KEYS
from .corpus import firmware
from .machines import OUT, compiled, stored, typed
from .observer import Cassette, run
from .rom.machine import after, contacts, finish

SOURCES = Path("examples/fast")
P7_LIST = "ЛИСТ"
WIDTH, HEIGHT = 64, 16
# A mark below the letters that the display can show.
PIRATE = 25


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
        shown = code >= 32 or code == PIRATE
        if self.x == WIDTH and (code in (9, 10) or shown):
            self.x = 0
            if code != 10:
                self.down()
        if code == 1:
            self.x = self.y = 0
        elif code in (3, 14, 15):
            self.clear()
        elif code == 8:
            if self.x or self.y:
                self.y, self.x = divmod(self.y * WIDTH + self.x - 1, WIDTH)
        elif code == 9:
            self.x += 1
        elif code == 10:
            self.down()
        elif code == 12:
            self.y = max(self.y - 1, 0)
        elif code == 13:
            self.x = 0
        elif shown:
            self.rows[self.y][self.x] = chr(code)
            self.x += 1

    def text(self):
        return ["".join(row).rstrip() for row in self.rows]

    def picture(self, characters):
        """Where each of these characters is."""
        return {
            (y, x, c)
            for y, row in enumerate(self.rows)
            for x, c in enumerate(row)
            if c in characters
        }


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
    tapes: Callable | None = None  # what to insert for П7 and for FAST
    file: str = ""  # the source, if it is not among the games
    # How far a number may be from that of П7, besides one in its last digit.
    error: float | None = None

    def source(self):
        return (SOURCES / (self.file or f"games/{self.name}.fi")).read_text()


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


# П7 shows a Latin letter where one looks the same.
LOOKS = str.maketrans("АВЕКМНОРСТХ", "ABEKMHOPCTX")


def look(text):
    return text.translate(LOOKS)


def letters(codes):
    text = "".join(SCREEN[c] for c in codes if c >= 32 or c == PIRATE)
    return look(text)


def crawl(events, keys):
    """Follow the python of Piton from its keys and the mice that it reaches."""
    screen, body, growth, mice = Screen(), [(7, 31)], 0, 0
    mouse, seconds, last, skin = None, [], None, ord("v")
    for code, at in events:
        code &= 127
        if code == 3:
            screen.clear()
            continue
        place = screen.y, min(screen.x, WIDTH - 1)
        screen.write(code)
        if code == ord("9") and mouse and place != mouse[0]:
            if body[-1] != mouse[0]:
                raise ValueError("a mouse escaped from the python")
            growth += mouse[1]
            mice += 1
        if chr(code) in "123456789" and (mouse is None or code != skin):
            if screen.text()[place[0]].count("=") == 0:
                mouse = place, code - 48
        if code != skin:
            continue
        if last is None:
            last = at
            continue
        heading = next(
            (k for k, t in reversed(keys) if t < at and k in range(1, 10)), 5
        )
        heading = 5 if len([k for k in keys if k[1] < at]) < 2 else heading
        dy, dx = 1 - (heading - 1) // 3, (heading - 1) % 3 - 1
        if growth:
            growth -= 1
        else:
            body.pop(0)
        old = body[-1] if body else place
        body.append(place)
        if len(body) > 1 and place != (old[0] + dy, old[1] + dx):
            raise ValueError(f"the python went from {old} to {place} on {heading}")
        cells = {(y, x) for y, x, _ in screen.picture(chr(skin))}
        if cells != set(body):
            raise ValueError(f"the python is at {sorted(cells)}, not {body}")
        seconds.append((at - last) / 1e7)
        last = at
    numbers = re.findall(r"= *(\d+)", "\n".join(screen.text()))
    return seconds, [mice, [int(n) for n in numbers]]


def hunt(play_):
    """Steer the python to the first mouse and on into a wall."""
    keys = after(9000, bytes([1]))
    display, pressed = play_(keys + finish(6000))
    # The first mouse starts with a value of nine.
    screen = Screen()
    for code, _ in display:
        if code == ord("9"):
            y, x = screen.y, screen.x
            break
        screen.write(code)
    dy, dx = y - 7, x - 31
    both = min(abs(dy), abs(dx))
    diagonal = 5 + (dx > 0) - (dx < 0) - 3 * ((dy > 0) - (dy < 0))
    straight = 5 + ((dx > 0) - (dx < 0) if abs(dx) > both else 0)
    straight -= 3 * ((dy > 0) - (dy < 0)) if abs(dy) > both else 0
    moves_ = [(2, diagonal), (2 + both, straight)]
    if not both:
        moves_ = [(2, straight)]
    elif straight == 5:
        moves_ = moves_[:1]
    last = pressed[-1][1]
    for step, key in moves_:
        display, _ = play_(keys + finish(20000))
        at = [at for code, at in display if code & 127 == ord("v")][step]
        keys += after((at - last) / 10000, bytes([key]))
        last = at
    return keys + finish(30000)


def hands(events, keys):
    """Check the rules of Ochko. Each machine draws its own cards."""
    text = letters(c & 127 if c != 10 else 32 for c, _ in events)
    bank, stake, hand, played = 500, 25, 0, []
    for what, number in re.findall(
        look(r"(БАНКЕ|МАЭСТРО  |У МЕНЯ|ПЕРЕБРАЛА) *(\d*)"), text
    ):
        if what == look("БАНКЕ"):
            if played and int(number) != bank:
                raise ValueError(f"the bank has {number}, not {bank}")
            hand = 0
        elif what == look("МАЭСТРО  "):
            card = int(number) - hand
            hand += card
            if card not in (2, 3, 4, 6, 7, 8, 9, 10, 11):
                raise ValueError(f"there is no card of {card}")
            if hand > 21:
                bank += stake
                played.append("bust")
        else:
            mine = int(number) if number else 0
            bank += stake if mine >= hand else -stake
            played.append("stand")
    seconds = []
    for i, (_, at) in enumerate(keys):
        until = keys[i + 1][1] if i + 1 < len(keys) else float("inf")
        answer = [(c & 127, t) for c, t in events if at < t < until and c & 127 > 32]
        if letters(c for c, _ in answer).startswith(look("УВАС")):
            seconds.append((answer[0][1] - at) / 1e7)
    return seconds, [len(played) == HANDS, look("ОТДЫХА") in text]


def dealer(play_):
    """Take cards up to 17 for some hands. What to press depends on the cards."""
    keys = p7_keys(["1234567"])
    yes, stake, card = map(look, ("НЕТ", "ИДЕТЕ", "КАРТУ"))
    dealt = 0
    while True:
        text = letters(c & 127 for c, _ in play_(keys)[0])
        prompt = max((yes, stake, card), key=text.rfind)
        if prompt == yes:
            dealt += 1
            if dealt > HANDS:
                return keys + bytes([KEYS["Н"], ENTER])
            answer = "ДА"
        elif prompt == stake:
            answer = "25"
        else:
            hand = text[text.rfind(stake) :]
            scores = re.findall(look(r"МАЭСТРО +(\d+)"), hand)
            answer = "1" if not scores or int(scores[-1]) < 17 else "0"
        keys += bytes(KEYS[c] for c in answer) + bytes([ENTER])


def beam(rows):
    """What each cell of Laser should show, from its mirrors and its entry."""
    kinds, light = {}, {}
    for y in range(1, 14):
        for x in range(14):
            cell = rows[y].ljust(64)[1 + x * 3 : 4 + x * 3]
            kinds[y, x] = (
                "#" if cell == "###" else "o" if cell in ("( )", "(*)") else cell[1]
            )
            if kinds[y, x] not in "#o/\\":
                kinds[y, x] = "."
    y = next(y for y in range(1, 14) if rows[y].startswith(">"))
    x, dy, dx = 0, 0, 1
    while kinds.get((y, x), "#") != "#":
        kind = kinds[y, x]
        lit = light.setdefault((y, x), set())
        if kind in "/\\":
            slope = -1 if kind == "/" else 1
            left = dx == 1 or (dx == 0 and dy == -slope)
            lit.add("left" if left else "right")
            dy, dx = dx * slope, dy * slope
        else:
            lit.add("across" if dx else "down")
        y, x = y + dy, x + dx
    show = {}
    for place, kind in kinds.items():
        lit = light.get(place, set())
        if kind == "#":
            show[place] = "###"
        elif kind == "o":
            show[place] = "(*)" if lit else "( )"
        elif kind == ".":
            middle = {(): ".", ("across",): "-", ("down",): "!"}.get(tuple(lit), "+")
            sides = "-" if "across" in lit else " "
            show[place] = sides + middle + sides
        else:
            show[place] = (
                ("-" if "left" in lit else " ")
                + kind
                + ("-" if "right" in lit else " ")
            )
    return show


def beams(events, keys):
    """Trace the beam of Laser after each key. Each machine builds its own boards."""
    seconds, checked, last = [], 0, None
    for key, _, rows, time in turns(events, keys):
        if not any(row.startswith(">") for row in rows[1:14]):
            continue
        want = beam(rows)
        for (y, x), cell in want.items():
            shown = rows[y].ljust(64)[1 + x * 3 : 4 + x * 3]
            if shown[0] == "[":
                cell = "[" + cell[1] + "]"
            if shown != cell:
                raise ValueError("\n".join((f"{y}, {x} should be {cell!r}", *rows)))
        lit, targets = (
            sum(c in kind for c in want.values()) for kind in (["(*)"], ["(*)", "( )"])
        )
        if [lit, targets] != [int(n) for n in re.findall(r"\d+", rows[5][46:])]:
            raise ValueError("\n".join(("wrong number of targets", *rows)))
        checked += 1
        if key == 5 and rows != last:
            seconds.append(time)
        last = rows
    return seconds, [checked >= 20]


def island(events, keys):
    """The picture each time that the player steps on Treasure Island."""
    screen, times, shown = Screen(), [], []
    for code, at in events:
        if code & 127 == ord("*"):
            times.append(at)
            shown.append([letters(map(ord, row)) for row in screen.text()])
        screen.write(code)
    return gaps(times)[:LANDFALL], shown[2:LANDFALL]


def walk(first, mark, moves_, wait):
    """Press the keys at the same steps on each machine. A mark shows a step."""

    def keys_for(play_):
        keys = first
        if first:
            last = play_(keys + finish(1))[1][-1][1]
        else:
            # A key that is due after 900 ms shows when the count began.
            last = play_(after(900, b"\0") + finish(900))[1][-1][1] - 9000000
        for step, key in moves_:
            display, _ = play_(keys + finish(wait * 2))
            at = [at for code, at in display if code & 127 == ord(mark)][step]
            keys += after((at - last) / 10000, bytes([key]))
            last = at
        return keys + finish(wait)

    return keys_for


def falls(events, keys):
    """The places of the block in the motion demonstration."""
    screen, times, places = Screen(), [], []
    last = 0
    for code, at in events:
        if code == ord("X") and last != code:
            times.append(at)
            places.append((screen.x, screen.y))
        last = code
        screen.write(code)
    return gaps(times)[:LANDFALL], places[:LANDFALL]


def pit(events, keys):
    """The settled blocks and the score of Cascade after each piece."""
    seconds, shown = [], []
    for key, _, rows, time in turns(events, keys):
        if key == DROP:
            # The next piece is already falling through the upper half.
            blocks = [row.ljust(64)[2:22] for row in rows[8:16]]
            shown.append([*blocks, re.findall(r"\d+", rows[1][30:] + rows[2][30:])])
        elif key in (4, 5, 6):
            seconds.append(time)
    return seconds, shown


def falling(wait):
    """Fill rows in Cascade, so that some of them clear."""
    keys, at = b"", wait
    for moves_ in PIECES:
        for key in [*map(int, moves_), DROP]:
            keys += after(at, bytes([key]))
            at = 250
        at = 2500
    return keys + finish(3000)


def war():
    """Place some ships by hand, let the machine do the rest and fire in rows."""
    from ..seabattle import CELLS, DOWN, FIRE, route

    rng, at = random.Random(1), (5, 5)
    placed = [START]
    for _ in range(6):
        cell = rng.choice(CELLS)
        placed += [*route(at, cell), rng.choice([FIRE, DOWN])]
        at = cell
    placed.append(START)
    shots, spot = [], at
    for cell in CELLS:
        shots += [*route(spot, cell), FIRE]
        spot = cell
    return placed, at, shots


def ships(play_):
    placed, _, shots = war()
    keys, wait = b"", 3000
    for key in placed + shots:
        keys += after(wait, bytes([key]))
        wait = 8000 if key == START else 5000 if key == 5 else 300
    return keys + finish(3000)


def sea(events, keys):
    """Have the referee of the П7 game check every shot, reply and picture."""
    from ..seabattle import CELLS, referee

    placed, at, _ = war()
    played = list(turns(events, keys))
    frames = [played[0][1], *(rows for _, _, rows, _ in played)]
    frames = [[letters(map(ord, row)).ljust(64) for row in rows] for rows in frames]
    referee(0, placed, at, CELLS, len(placed), False, lambda *_: frames)
    seconds = [time for key, _, _, time in played[len(placed) :] if key == 5]
    return [time for time in seconds if time > 0], ["the rules hold"]


def men(rows):
    """The pieces of the small chess, seen by White."""
    found = {}
    for row in rows[:12]:
        if m := re.match(r"\s*([1-8])  ?(.*)", row):
            line = " " * 3 + row[m.start(1) + 2 :].ljust(40)
            for file in range(1, 9):
                found[file, int(m[1])] = line[file * 4 - 1 : file * 4 + 2].strip()
    return found


def replied(before, after_):
    """The move of Black between two pictures, as digits."""
    old, new = men(before), men(after_)
    gone = [at for at, man in old.items() if man.startswith("*") and new[at] == "."]
    come = [at for at, man in new.items() if man.startswith("*") and man != old[at]]
    return "".join(str(n) for n in (*gone[0], *come[0])) if gone and come else ""


def thoughts(events, keys):
    """The time and the reply to each move of the small chess."""
    seconds, shown = [], []
    played = list(turns(events, keys))
    for _, before, rows, time in played[4::4]:
        seconds.append(time)
        shown.append(replied(before, rows))
    return seconds, shown


def duel(wait, think):
    """Play one game. The time of a key decides between equal moves, so vary it.

    The loops that wait for a key take 4 to 14 ms in the different versions, and equal steps
    near a multiple of one would not change the choice.
    """

    def play_game(play_):
        late = [0] * len(GAME)
        while max(late) < 12:
            keys = after(wait, b"\x01")
            for n, (move, _) in enumerate(GAME):
                for i, key in enumerate(move):
                    ms = (
                        300 + late[n] * (10 + late[n]) * (i == 2)
                        if i
                        else think
                        if n
                        else 6000
                    )
                    keys += after(ms, bytes([int(key)]))
            keys += finish(think)
            replies = thoughts(*play_(keys))[1]
            for n, (_, want) in enumerate(GAME):
                if replies[n] != want:
                    late[n] += 1
                    break
            else:
                return keys
        raise ValueError(f"{replies} are not the replies of П7")

    return play_game


def yard(rows):
    """The robots, the scrap and the player of Junkyard, and the status line."""
    found = {"()": set(), "##": set(), "[]": set(), "**": set()}
    for y, row in enumerate(rows[:13]):
        for x in range(2, len(row), 2):
            if row[x : x + 2] in found:
                found[row[x : x + 2]].add((y, x // 2 - 1))
    return found, [int(n) for n in re.findall(r"\d+", rows[14])]


def chase(events, keys):
    """Check each move of Junkyard. Each machine makes its own yards."""
    seconds, checked = [], 0
    for key, before, rows, time in turns(events, keys):
        was, numbers = yard(before)
        now, after_ = yard(rows)
        if key > 9 or not was["[]"] or not numbers[1]:
            continue
        ((y, x),) = was["[]"]
        to = y, x
        if key == 0:
            if not numbers[2]:
                continue
            ((to),) = now["[]"] or now["**"]
        elif key != 5:
            to = y + 1 - (key - 1) // 3, x + (key - 1) % 3 - 1
        if to in was["##"] or not (0 <= to[0] < 13 and 0 <= to[1] < 25):
            continue
        moved = [
            (a + (to[0] > a) - (to[0] < a), b + (to[1] > b) - (to[1] < b))
            for a, b in was["()"]
        ]
        checked += 1
        seconds.append(time)
        if to in was["()"] or to in moved:
            ok = now["**"] == {to}
        else:
            crashed = [m for m in moved if m in was["##"] or moved.count(m) > 1]
            left = set(moved) - set(crashed)
            points = numbers[3] + len(crashed) * (20 if key == 5 else 10)
            ok = after_[3] == points
            if left:
                ok &= now["()"] == left and now["[]"] == {to}
                ok &= now["##"] == was["##"] | set(crashed)
            else:
                ok &= after_[0] == numbers[0] + 1
        if not ok:
            raise ValueError("\n".join((f"key {key}", *before, *rows)))
    return seconds, [checked >= 20]


def labyrinth(seed):
    """The maze that both versions of Maze build from a seed, and its goal."""
    ahead = (-15, 1, 15, -1)
    cells = list(":" * 15 + (":" + "#" * 13 + ":") * 13 + ":" * 15)
    path, goal, deepest = [16], 16, 0
    cells[16] = " "
    while path:
        seed = seed * 7 % 997
        turn = seed * 4 // 997
        while path:
            for d in (turn, turn + 1, turn + 2, turn + 3):
                near, far = (path[-1] + ahead[d % 4] * n for n in (1, 2))
                if cells[near] == "#" and cells[far] == "#":
                    break
            else:
                path.pop()
                continue
            cells[near] = cells[far] = " "
            path.append(far)
            if len(path) - 1 >= deepest:
                goal, deepest = far, len(path) - 1
            break
    return "".join(cells), goal


def explore(play_):
    """Start the same maze on each machine, look at the map and walk to the exit."""
    cells, goal = labyrinth(SEED)
    seeds = {labyrinth(n)[0]: n for n in range(1, 997)}

    def started(wait):
        keys = after(wait, bytes([START])) + after(15000, bytes([5]))
        screen = Screen()
        for code, _ in play_(keys + finish(2000))[0]:
            screen.write(code)
        rows = "".join(row.ljust(64)[44:59] for row in screen.text()[:15])
        return seeds[rows.replace("*", " ").replace("X", " ")]

    def apart(a, b):
        """The shorter way from seed A to B, as the last one comes before the first."""
        return (b - a + 498) % 996 - 498

    # A program takes less time to count small seeds, so every try measures the speed.
    before, wait = 12000, 12400
    old, seed = started(before), started(wait)
    step = 400 / ((seed - old) % 996)
    for _ in range(30):
        if seed == SEED:
            break
        before, old = wait, seed
        wait += apart(seed, SEED) * step
        seed = started(wait)
        if apart(old, seed):
            step = abs((wait - before) / apart(old, seed))
    else:
        raise ValueError(f"no start of the maze gives {SEED}")
    ways = {16: []}
    queue = [16]
    for p in queue:
        for d, move in enumerate((-15, 1, 15, -1)):
            if cells[p + move] == " " and p + move not in ways:
                ways[p + move] = [*ways[p], d]
                queue.append(p + move)
    heading = 1 if cells[17] == " " else 2
    keys = [5, 6, 6, 6, 6, 8]
    for d in ways[goal][1:]:
        keys += {0: [], 1: [6], 2: [6, 6], 3: [4]}[(d - heading) % 4] + [8]
        heading = d
    return after(wait, bytes([START])) + presses(keys, 15000, 700)


def views(events, keys):
    """Every picture of Maze after the first."""
    found = [
        (time, [letters(map(ord, row)).rstrip() for row in rows])
        for key, _, rows, time in turns(events, keys)
    ]
    return [time for time, _ in found[2:-1]], [rows for _, rows in found]


def pilot(play_):
    """Press the keys of Xonix at the same steps of the game on each machine.

    The first enemy starts in a column that depends on how long the title stays.
    """
    for wait in range(9000, 13000, 40):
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
    """The lines of a П7 listing up to СЧЕТ."""
    lines = listing(Path(f"software/{name}.txt")).splitlines()
    return lines[: lines.index("СЧЕТ") + 1]


def session_of(name):
    """What the session of a П7 listing types after СЧЕТ."""
    lines = listing(Path(f"software/{name}.txt")).splitlines()
    return lines[lines.index("СЧЕТ") + 1 :]


def p7_keys(lines):
    return b"".join(bytes(int(x, 16) for x in encode(row).split()) for row in lines)


def play_p7(port, recorded):
    # What goes to the printer appears on the display instead.
    lines = [r.replace("СЕЛЕКТ(3,12,", "СЕЛЕКТ(3,5,") for r in program(port.name)]
    keys = p7_keys(lines)
    tape = recorded and Cassette(recorded)

    def attempt(more):
        _, _, events = run((*firmware(), {}), bytes(port.ram), keys + more, True, tape)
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
        port.source(),
    )
    p7, fast = port.tapes() if port.tapes else (None, None)
    rows = {"П7": play_p7(port, p7)}

    def tape():
        return fast and Cassette(fast)

    typing = bytes(contacts(keyboard_source(source)[0]))
    keys = chosen(
        port.keys,
        lambda more: since(typed(source, more, tape=tape())[1], len(typing) + 1),
    )
    stats, events, ram = typed(source, keys, tape=tape())
    rows["Interactive"] = dict(
        bytes=stored(ram), keys=len(typing), play=since(events, len(typing) + 1)
    )
    keys = chosen(
        port.keys, lambda more: since(compiled(source, more, tape=tape())[1], 0)
    )
    stats, events, _ = compiled(source, keys, tape=tape())
    rows["Native"] = dict(bytes=stats["rom"], keys=None, play=since(events, 0))
    want, differ = None, []
    for machine, row in rows.items():
        seconds, seen = port.follow(*row.pop("play"))
        if not seconds or not seen:
            raise ValueError(f"{port.name} on {machine} made no step")
        row["seconds"] = median(seconds)
        if want is None:
            want = seen
        elif port.error is not None and machine == "Interactive":
            differ = distant(port, want, seen)
            want = seen  # both forms of FAST must agree in every digit
        elif len(seen) < len(want) or seen[: len(want)] != want:
            i = next(
                (i for i, (a, b) in enumerate(zip(want, seen, strict=False)) if a != b),
                len(seen),
            )
            raise ValueError(
                f"{port.name} on {machine} differs at {i} of {len(want)}:\n"
                f"{want[i]}\n{seen[i] if i < len(seen) else 'nothing'}"
            )
    rows["П7"]["differ"] = differ
    return rows


def distant(port, want, seen):
    """The numbers of a table that are not those of П7, which must be close."""
    if [len(row) for row in want] != [len(row) for row in seen]:
        raise ValueError(f"{port.name} shows another table:\n{want}\n{seen}")
    found = []
    for ours, theirs in zip(seen, want, strict=True):
        for a, b in zip(ours, theirs, strict=True):
            if a == b:
                continue
            x, y = Decimal(a), Decimal(b)
            unit = max(Decimal(1).scaleb(n.as_tuple().exponent) for n in (x, y))
            if abs(x - y) >= unit:
                found.append((ours[0], b, a))
            if abs(x - y) > max(unit, abs(y) * Decimal(port.error)):
                raise ValueError(f"{port.name} has {a} for {b} at {ours[0]}")
    return found


# An R-pentomino, whose first generations have no symmetry.
CELLS = [(31, 6), (32, 6), (30, 7), (31, 7), (31, 8)]


def pictures_of_eclipse():
    """Each machine records the pictures of the film with a program of its own."""
    from ..animation import compile_show, load

    p7, fast = Cassette(), Cassette()
    _, writer = compile_show(load("eclipse"))
    run((*firmware(), {}), bytes(4096), p7_keys(writer), True, p7)
    typed((SOURCES / "games/eclipse-art.fi").read_text(), tape=fast)
    return p7.data, fast.data


def film(events, keys):
    """Every frame of one showing of the film. Each begins at the first row."""
    screen, times, shown = Screen(), [], []
    for code, at in events:
        if code & 127 == 1:
            times.append(at)
            shown.append([letters(map(ord, row)) for row in screen.text()[:8]])
        screen.write(code)
    return gaps(times)[:FRAMES], shown[1 : FRAMES + 1]


def shown(events, keys):
    """All that a program showed, and how long it took to answer its keys."""
    text = "".join(chr(c & 127) for c, _ in events)
    times = [at for _, at in events]
    spent = 0
    for (_, pressed), (_, following) in zip(
        keys, [*keys[1:], (0, 1 << 60)], strict=True
    ):
        answer = bisect_left(times, following)
        if answer and times[answer - 1] > pressed:
            spent += times[answer - 1] - pressed
    return text, [spent / 1e7]


def titration(events, keys):
    """The points of a table by number, and the indicators."""
    text, seconds = shown(events, keys)
    points = re.findall(r"(\d+) +(\d\.\d{3}) +(-?\d+\.\d+)(?= *(?:!!|\r|\n))", text)
    points = {int(n): (n, f, value) for n, f, value in points}
    if sorted(points) != list(range(1, 19)):
        raise ValueError(f"the table has points {sorted(points)}")
    changes = re.findall(r"PT= *(\d+\.\d)", text)
    return seconds, [*(points[n] for n in sorted(points)), tuple(changes)]


def frequencies(events, keys):
    """The rows of five numbers that a calculation prints for each frequency."""
    text, seconds = shown(events, keys)
    rows = [row.split() for row in re.split(r"[\r\n]+", text)]
    rows = [
        tuple(row)
        for row in rows
        if len(row) == 5 and all(re.fullmatch(r"-?[\d.]+(E-?\d+)?", n) for n in row)
    ]
    return [seconds[0] / max(len(rows), 1)], rows


def markers(events, keys):
    """The readings of a survey: by marker, by interval and the curvatures."""
    text, seconds = shown(events, keys)
    number = r" *(-?\d*\.\d+)"
    found = set()
    for row in text.replace("\r", "\n").split("\n"):
        if re.match(r": +\d+ :", row):  # the table of П7
            marker, *cells = [c.replace(" ", "") for c in row.split(":")[1:-1]]
            found.add((marker, *cells[:4]))
            cells = [c for c in cells[4:] if c]
            if cells and "-" not in cells[0][1:]:
                found.add((marker, cells.pop(0)))
            if cells:
                found.add(tuple(cells))
        elif m := re.match(
            r"(\d+(?:-\d+)?):" + number * 2 + r"\D*?" + number + r"\D*?" + number, row
        ):
            found.add(m.groups())
        elif m := re.search(r" (\d+):" + number + r" 1/", row):
            found.add(m.groups())
    return seconds, sorted(found)


def life_p7():
    rows = [row for x, y in CELLS for row in ("1", str(x), str(y))]
    return p7_keys([*rows, "2"]) + finish(230000)


def life():
    text = "".join(f"{x}\n{y}\n" for x, y in CELLS)
    return bytes(contacts(text + "0\n")) + finish(33000)


def rally(first, flight=750):
    """Serve and miss, then serve and return the ball once."""
    waits = (first, 5000, flight)
    return b"".join(after(ms, bytes([1])) for ms in waits)


def volley(play_):
    """Return the ball in time. Typed and compiled programs differ in their speed."""
    for flight in range(600, 860, 20):
        keys = rally(1000, flight) + finish(5000)
        if rallies(*play_(keys))[1][:3] == [(0, 0), (1, 0), (1, 1)]:
            return keys
    raise ValueError("the ball never comes back")


# ПУСК starts a game of 2048.
START = 81
# Which of the 996 mazes to walk through.
# The step of these П7 programs contains a pause.
PAUSED = {"pong", "piton", "treasure-island"}
SEED = 123
# Moves of White in the small chess, and what the П7 program replies.
GAME = [
    ("5254", "5755"),
    ("7163", "2836"),
    ("6134", "4745"),
    ("4243", "4534"),
    ("2133", "3443"),
    ("3175", "7857"),
]
# Turns and moves of each piece of Cascade before it drops.
DROP = 0
PIECES = ["4444", "", "666", "54444", "5666", "", "444", "66", "5", "44", "66", "4444"]
# Steps of Treasure Island at which to press keys, and how many to compare.
WALK = [(2, 3), (8, 6), (30, 3)]
LANDFALL = 40
# The film of the eclipse has this many frames.
FRAMES = 804
# The same for the block of the motion demonstration. It draws two marks a step.
SHIFTS = [(20, 6), (30, 4), (34, 4)]
ENTER, HANDS = 81, 3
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


def salvage(wait):
    """Play six yards of Junkyard."""
    keys = b""
    for _ in range(6):
        keys += presses([START], wait, 1)[:5]
        keys += presses([5, 6, 5, 0, 5, 8, 5, 5, 5], 8000, 1200)[:-5]
        wait = 1200
    return keys + finish(1200)


def optics(wait):
    """Build four boards of Laser and turn mirrors on each."""
    keys = b""
    for _ in range(4):
        keys += presses([START], wait, 1)[:5]
        keys += presses([5, 6, 5, 2, 5, 6, 5, 4, 5], 20000, 4000)[:-5]
        wait = 4000
    return keys + finish(4000)


LANDING = walk(p7_keys(["123"]), "*", WALK, 15000)
DROPPING = walk(b"", "X", SHIFTS, 6000)
# The emitter: N^2, elements, losses, capacity, tangent and radius. Then Z and L/C of
# its parts in the order of П7, which asks for the second L/C before Z. Last come RC,
# LC, the frequencies, their step and the numbers of the device and the emitter.
EMITTER = ["1.2", "6", "50", "0.000000002", "0.02", "0.03"]
LINES = [
    "7000",
    "0.000004",
    "0.000005",
    "12000",
    "15000",
    "0.000003",
    "9000",
    "0.00002",
    "20000",
    "0.000008",
]
RANGE = ["10", "0.001", "20000", "24000", "500", "1", "2"]


def calculation(
    name, step, follow, p7=None, fast=None, more=(), first=(), file="", error=0
):
    """A port that asks for numbers and prints a table."""
    p7 = p7 or session_of(name)
    asked = p7[:-1] if name.startswith("workbook") else p7  # the choice of the display
    return Port(
        name,
        step,
        p7_keys([*p7, *more]),
        p7_keys(fast or [*first, *asked]),
        follow,
        file=f"science/{file or name}.fi",
        error=error,
    )


PORTS = [
    Port("motion", "step", DROPPING, DROPPING, falls),
    Port("life", "generation", life_p7(), life(), generations, ram=8192),
    Port(
        "pong",
        "ball step",
        p7_keys(["АЛЕКС", "ИРА"]) + rally(9000) + finish(5000),
        volley,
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
    Port("piton", "step", hunt, hunt, crawl, ram=8192),
    Port("ochko", "card", dealer, dealer, hands),
    Port("maze", "view", explore, explore, views),
    Port("laser", "turn", optics(12000), optics(3000), beams),
    Port("treasure-island", "step", LANDING, LANDING, island),
    Port("cascade", "move", falling(12000), falling(1000), pit),
    Port("seabattle", "shot", ships, ships, sea),
    Port("chess4", "move", duel(3000, 100000), duel(3000, 20000), thoughts),
    Port(
        "eclipse",
        "frame",
        finish(95000),
        finish(48000),
        film,
        tapes=pictures_of_eclipse,
    ),
    Port("junkyard", "move", salvage(15000), salvage(3000), chase),
    calculation("survey1", "table", markers),
    calculation("survey2", "table", markers),
    calculation("workbook-acid", "table", titration, more=["1"], first=["1"]),
    calculation(
        "workbook-base",
        "table",
        titration,
        more=["1"],
        first=["2"],
        file="workbook-acid",
    ),
    calculation("workbook-complex", "table", titration),
    calculation("workbook-redox", "table", titration),
    calculation(
        "izluchatel",
        "frequency",
        frequencies,
        [*EMITTER, *LINES, *RANGE],
        [*EMITTER, *(LINES[i] for i in (0, 1, 3, 2, 8, 9, 4, 5, 6, 7)), *RANGE],
        error=2e-6,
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
    ports = [port for port in PORTS if not names or port.name in names]
    with ThreadPoolExecutor(6) as pool:
        played = list(pool.map(play, ports))
    faster = {"Interactive": [], "Native": []}
    for port, rows in zip(ports, played, strict=True):
        for machine, row in rows.items():
            speed = rows["П7"]["seconds"] / row["seconds"]
            out.append(
                f"| {port.name} | {port.step} | {machine} | {row['bytes']} "
                f"| {row['keys'] or ''} | {row['seconds'] * 1000:.1f} | {speed:.1f}× |"
            )
            if machine in faster and port.name not in PAUSED:
                faster[machine].append(speed)
    out.append("")
    for port, rows in zip(ports, played, strict=True):
        if port.error is not None:
            differ = rows["П7"]["differ"]
            text = "every digit as in П7"
            if differ:
                far = max(differ, key=lambda d: abs(1 - Decimal(d[2]) / Decimal(d[1])))
                text = f"{len(differ)} numbers differ, most {far[2]} for {far[1]}"
            out.append(f"* {port.name}: {text}")
    out.append("")
    for machine, speeds in faster.items():
        if speeds:
            out.append(
                f"{machine} is {geometric_mean(speeds):.1f} times as fast as П7 on "
                "average, without the programs that pause in a step."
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
