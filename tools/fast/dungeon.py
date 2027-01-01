"""Play «Подземелье», the dungeon in examples/fast/games, and see whether it can be finished.

The player looks into the data RAM of the program that the Python compiler makes, so it
knows the whole level. It presses keys like anyone else.

    python3 -m tools.fast.dungeon 0 20
    python3 -m tools.fast.dungeon -o dungeon.tap
"""

import argparse
import math
import random
import tempfile
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from ..interactive.ports import Screen
from .projects import build
from .runtime import read
from .selfhost import HERE, Machine, compile_and_run

SOURCE = HERE / "games/dungeon.fast"
KIB = 32
ENTER, MAP, LATER, WAIT, UP, DOWN = 81, 5, 3, 0, 12, 11
GOLD, POTION, STAIRS, CROWN = 6, 7, 9, 10
# The keys for a step ahead, to the right, back and to the left
AHEAD = 8
STEPS = AHEAD, 9, 2, 7
SIDES = (1, 0), (0, 1), (-1, 0), (0, -1)


def project():
    return dict(entry=SOURCE.name, files={SOURCE.name: SOURCE.read_text()})


@lru_cache
def rom():
    """The same game for an Iskra without the card, in the place of the П7 ROM."""
    return bytes(build(dict(project(), target="rom", kib=16))["bytes"])


@lru_cache
def built():
    """The cassette, and where the game keeps its variables."""
    image = build(dict(project(), target="unharvard", kib=KIB))
    game = image["segments"][1]["debug"]["frames"]["main"]["variables"]
    return bytes(image["debug"]["tape"]), game


def iskra_cassette():
    """The cassette that the compiler on the Iskra makes."""
    return compile_and_run(SOURCE.read_text(), execute=False)["tape"]


class Game:
    """One Iskra with the cassette in its drive, from power-on. It has the card, or ROM in the
    place of П7 and the 16 KiB of data RAM that the game needs."""

    def __init__(self, tape=b"", seed=1, rom=None):
        self.folder = tempfile.TemporaryDirectory()
        self.machine = Machine().__enter__()
        self.screen = Screen()
        # What the program has displayed after each key
        self.shown = []
        self.ticks = 0
        self.insert(tape)
        if rom:
            path = Path(self.folder.name, "rom")
            path.write_bytes(rom)
            self.machine(f"rom={path}")
        self.machine(f"kib={16 if rom else KIB}", f"power={seed}")
        self.go()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.machine.__exit__()
        self.folder.cleanup()

    def insert(self, tape):
        path = Path(self.folder.name, "tape")
        path.write_bytes(tape)
        self.machine(f"insert={path}")

    def cassette(self):
        """Take the cassette out."""
        path = Path(self.folder.name, "out")
        self.machine(f"save={path}", "run")
        return path.read_bytes()

    def go(self):
        run = self.machine("run")[0]
        self.seconds = (run.ticks - self.ticks) / 1e7
        self.ticks = run.ticks
        self.shown.append(run.shown)
        for code in run.shown.encode():
            self.screen.write(code)

    def press(self, *keys):
        for key in keys:
            self.machine(f"key={key}")
            self.go()

    def ram(self):
        path = Path(self.folder.name, "ram")
        # The machine still waits for a key, so it only writes out its memory.
        self.machine(f"ram={path}", "run")
        return path.read_bytes()

    def text(self):
        return "\n".join("".join(row).rstrip() for row in self.screen.rows)


class Player:
    """Take what lies around, let what is alive come near and fight it, then go down.

    The player drinks when life gets low. Otherwise potions are the last things to take. Each
    MOOD above 0 makes other choices about when to drink and how long to wait.
    """

    def __init__(self, game, number, mood=0):
        self.game = game
        self.keys = []
        self.moods = random.Random(mood) if mood else None
        self.press(ENTER, *map(int, str(number)), ENTER)

    def choice(self, usual, *others):
        return self.moods.choice((usual, *others)) if self.moods else usual

    def press(self, *keys):
        self.game.press(*keys)
        self.keys += keys

    def look(self):
        ram, names = self.game.ram(), built()[1]

        def page(name):
            return 256 * int(names[name][1][0])

        for name in ("x", "y", "heading", "level", "life", "ended"):
            setattr(self, name, read(ram, names[name][1]))
        world = ram[page("world") + 256 * self.level :][:256]
        # 1 is a wall and 2 stands in the way. Whoever walks into a door, 3, opens it. The
        # ceiling of a hall is high.
        self.doors = [p for p, n in enumerate(world) if n & 3 == 3]
        self.halls = [p for p, n in enumerate(world) if n & 128]
        self.floor = [n & 3 in (1, 2) for n in world]
        at = page("thing") + 8 * self.level
        places, kinds = ram[at : at + 8], ram[at + 48 : at + 56]
        self.things = [(p, k) for p, k in zip(places, kinds) if k]
        self.here = self.y // 16 * 16 + self.x // 16

    def ways(self, start):
        """How many steps each place is away."""
        found, queue = {start: 0}, deque([start])
        while queue:
            place = queue.popleft()
            for x, y in SIDES:
                near = place + x + 16 * y
                if near not in found and not self.floor[near]:
                    found[near] = found[place] + 1
                    queue.append(near)
        return found

    def face(self, heading):
        turns = (heading - self.heading) % 16
        self.press(*([6] * turns if turns <= 8 else [4] * (16 - turns)))

    def turn(self):
        self.look()
        if self.ended:
            return
        away = self.ways(self.here)
        alive = [(k, p) for p, k in self.things if k < GOLD and away.get(p) == 1]
        if alive:
            place = max(alive)[1]
            x, y = (16 * n + 8 for n in (place % 16, place // 16))
            angle = math.atan2(y - self.y, x - self.x)
            self.face(round(angle * 8 / math.pi) % 16)
            self.press(ENTER)
            return
        near = any(k < GOLD and away.get(p) == 2 for p, k in self.things)
        patience = self.choice(2, 0, 1, 3)
        if near and [WAIT] * patience != self.keys[len(self.keys) - patience :]:
            # Whoever comes closer cannot strike in the same turn.
            self.press(WAIT)
            return
        goods = [p for p, k in self.things if GOLD <= k < STAIRS and k != POTION]
        potions = [p for p, k in self.things if k == POTION]
        if potions and (self.life <= self.choice(40, 20, 30, 50) or not goods):
            goods = potions
        goal = min(goods, key=away.get) if goods else self.exit()
        left = self.ways(goal)
        x, y = min(SIDES, key=lambda s: left.get(self.here + s[0] + 16 * s[1], 999))
        # Before a turn, back to the middle of the passage
        if x and self.y % 16 != 8:
            x, y = 0, 1 if self.y % 16 < 8 else -1
        elif y and self.x % 16 != 8:
            x, y = 1 if self.x % 16 < 8 else -1, 0
        aside = SIDES.index((x, y)) * 4 - self.heading
        if aside % 4:
            self.face(SIDES.index((x, y)) * 4)
            aside = 0
        self.press(STEPS[aside // 4 % 4])

    def exit(self):
        return next(p for p, k in self.things if STAIRS <= k <= CROWN)

    def play(self, most=3000):
        """Go on until the end. Return what the program keeps: 1 for a death, 2 for the crown."""
        self.ended = 0
        while not self.ended:
            if len(self.keys) > most:
                raise ValueError(f"no end after {most} keys")
            self.turn()
        return self.ended


def attempt(number, mood=0):
    with Game(built()[0]) as game:
        player = Player(game, number, mood)
        return player.play(), player.keys, game.shown


def finish(number, attempts=20):
    """The keys that lead to the crown, from the first attempt that gets there."""
    for mood in range(attempts):
        ended, keys, shown = attempt(number, mood)
        if ended == 2:
            return mood + 1, keys, shown
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "first", type=int, nargs="?", default=0, help="number of the first dungeon"
    )
    parser.add_argument("count", type=int, nargs="?", default=1)
    parser.add_argument(
        "-o",
        type=Path,
        help="only write the cassette that the compiler on the Iskra makes",
    )
    args = parser.parse_args()
    if args.o:
        args.o.write_bytes(iskra_cassette())
        return
    numbers = range(args.first, args.first + args.count)
    lost = []
    tries = []
    with ProcessPoolExecutor(6) as pool:
        for number, found in zip(numbers, pool.map(finish, numbers)):
            if not found:
                lost.append(number)
                continue
            tries.append(found[0])
            print(
                f"{number}: the crown after {len(found[1])} keys, attempt {tries[-1]}"
            )
    print(f"{len(tries)} of {len(numbers)} finished, {tries.count(1)} at once")
    if lost:
        raise SystemExit(f"never finished: {lost}")


if __name__ == "__main__":
    main()
