"""Play the П7 laser puzzle against independent models of its levels and beam."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import contacts
from .console import screen_text

OUT = Path("build/laser")
GAME = json.loads(Path("build/workloads.json").read_text())["laser"]
START, TURN, UP, DOWN, LEFT, RIGHT = 81, 5, 8, 2, 4, 6
WIDTH, HEIGHT, M = 14, 13, 99991
READY, GAP = 2000, {START: 30000, TURN: 8000}  # Others take under two seconds.
AHEAD = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
BOUNCE = {"/": dict(N="E", E="N", S="W", W="S"), "\\": dict(N="W", W="N", S="E", E="S")}


def move(cell, heading):
    return cell[0] + AHEAD[heading][0], cell[1] + AHEAD[heading][1]


def inside(cell):
    return 1 <= cell[0] <= WIDTH and 1 <= cell[1] <= HEIGHT


def beam(things, row):
    """Every cell the beam crosses, with the way in and the way out."""
    cell, heading, path = (0, row), "E", []
    while True:
        cell = move(cell, heading)
        if not inside(cell) or things.get(cell) == "#":
            return path
        way = BOUNCE.get(things.get(cell), {}).get(heading, heading)
        path.append((cell, heading, way))
        heading = way


class Level:
    """Repeat the generator's draws, then forget how the level was made."""

    def __init__(self, draw, number):
        self.draw, self.number, self.tries = draw, number, 0
        while True:
            self.tries += 1
            if self.lay() >= 2 and not self.scramble():
                break

    def below(self, n, of=100):
        """True with chance n/of."""
        return self.random() * of < n * M

    def random(self):
        self.draw = self.draw * 21 % M
        return self.draw

    def lay(self):
        things, order, crossed = {}, [], set()

        def put(cell, thing):
            things[cell] = thing
            order.append(cell)

        def free(cell):
            return inside(cell)

        self.row = self.random() * 11 // M + 2
        cell, heading = (0, self.row), "E"
        mirrors, targets = min(self.number + 2, 12), 0
        while True:
            cell = move(cell, heading)
            if not inside(cell):
                break
            thing = things.get(cell)
            if thing in BOUNCE:
                heading = BOUNCE[thing][heading]
                continue
            if thing == "O" or cell in crossed:
                continue
            crossed.add(cell)
            if not mirrors:
                put(cell, "O")
                targets += 1
                break
            edge = not free(move(cell, heading))
            draw = self.random()
            if edge or draw < 0.2 * M:
                kind = "/" if self.below(1, 2) else "\\"
                if not free(move(cell, BOUNCE[kind][heading])):
                    kind = "\\" if kind == "/" else "/"
                put(cell, kind)
                mirrors -= 1
                heading = BOUNCE[kind][heading]
            elif draw >= 0.85 * M and targets * 2 <= self.number:
                put(cell, "O")
                targets += 1
        self.needed = len(order)
        for spare in range(6, 0, -1):
            place = self.random() * 206 // M + 17
            cell = place % 16, place // 16
            if not inside(cell) or cell in things or cell in crossed:
                continue
            put(cell, "#" if spare > 3 else "/")
        self.things, self.order = things, order
        self.solution = dict(things)
        return targets

    def scramble(self):
        self.par = 0
        for i, cell in enumerate(self.order):
            if self.things[cell] in BOUNCE and not self.below(4, 10):
                self.things[cell] = "\\" if self.things[cell] == "/" else "/"
                self.par += i < self.needed
        return self.solved(self.things)

    def solved(self, things):
        crossed = {cell for cell, _, _ in beam(things, self.row)}
        return all(c in crossed for c, t in things.items() if t == "O")


class Player:
    def __init__(self):
        self.level = None
        self.number, self.draw = 1, 1

    def press(self, key, polls=0):
        self.draw += polls
        if key == START:
            self.level = Level(self.draw, self.number)
            self.draw = self.level.draw
            self.things = self.level.things
            self.begin()
        elif self.level is None or self.won:
            return
        elif key == TURN:
            kind = self.things[self.cursor]
            self.things[self.cursor] = "\\" if kind == "/" else "/"
            self.turns += 1
            if self.level.solved(self.things):
                self.won, self.number = True, self.number + 1
        elif key in (UP, DOWN, LEFT, RIGHT):
            # Mirrors in reading order. Up and down first jump a whole row.
            self.seek({UP: -16, DOWN: 16, LEFT: -1, RIGHT: 1}[key])

    def begin(self):
        """Start at the first mirror to the right of the laser or below it."""
        self.cursor, self.turns, self.won = (0, self.level.row), 0, False
        self.seek(1)

    def seek(self, step):
        place = self.cursor[1] * 16 + self.cursor[0] + step
        places = sorted(y * 16 + x for (x, y), t in self.things.items() if t in BOUNCE)
        if step > 0:
            place = min((p for p in places if p >= place), default=places[0])
        else:
            place = max((p for p in places if p <= place), default=places[-1])
        self.cursor = place % 16, place // 16

    def rows(self):
        grid = [[" "] * 46 for _ in range(16)]
        for y in range(1, HEIGHT + 1):
            for x in range(1, WIDTH + 1):
                text = {None: " . ", "O": "( )", "#": "###"}.get(
                    self.things.get((x, y)), f" {self.things.get((x, y))} "
                )
                grid[y][3 * x - 2 : 3 * x + 1] = text
        grid[self.level.row][0] = ">"
        across, down = set(), set()
        for (x, y), come, go in beam(self.things, self.level.row):
            if self.things.get((x, y)) in BOUNCE:
                left = come == "E" or go == "W"
                grid[y][3 * x - 2 if left else 3 * x] = "-"
            elif self.things.get((x, y)) == "O":
                grid[y][3 * x - 1] = "*"
            else:
                (across if come in "EW" else down).add((x, y))
        for x, y in across | down:
            if (x, y) in across:
                grid[y][3 * x - 2 : 3 * x + 1] = "-+-" if (x, y) in down else "---"
            else:
                grid[y][3 * x - 1] = "!"
        x, y = self.cursor
        grid[y][3 * x - 2], grid[y][3 * x] = "[", "]"
        return ["".join(row) for row in grid]


def play(keys, *, number=1, first=1, lines=GAME["lines"]):
    lines = list(lines)
    if number > 1:
        # Two statements start at one: the draw and the level.
        lines[lines.index("#1=>А07")] = f"#{number}=>А07"
    lines[lines.index("#1=>А05")] = f"#{first}=>А05"
    events, now = [], READY
    for key in keys:
        events.append((now, key))
        now += GAP.get(key, 2000)
    return realtime.run(events, now, contacts=contacts(lines), profile=True)


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64] for i in range(0, 1024, 64)]


def follow(trace, keys, number=1, first=1):
    """The game counts keyboard polls, so take their number from the trace."""
    player, polls, waiting, pressed = Player(), 0, list(keys), False
    player.polls = 0
    player.number, player.draw = number, first
    for record in trace:
        if record.startswith("K "):
            assert record.endswith(" 1"), record
            pressed = True
        elif record.startswith("P "):
            polls += 1
            if pressed:
                player.press(waiting.pop(0), polls)
                player.polls = player.polls or polls
                polls, pressed = 0, False
    assert not waiting
    return player


def agree(rows, player):
    if player.level is None:
        assert rows[0].startswith("Л A З E P"), rows
        return
    for y, (shown, wanted) in enumerate(zip(rows, player.rows())):
        assert shown[:46] == wanted, (y, shown, wanted)
    side = [row[46:].split() for row in rows]
    lit = {cell for cell, _, _ in beam(player.things, player.level.row)}
    targets = [cell for cell, thing in player.things.items() if thing == "O"]
    assert side[2][1] == str(player.level.number), rows
    assert side[3][1] == str(player.level.par), (player.level.par, rows)
    assert side[5][1::2] == [str(len(lit & set(targets))), str(len(targets))], rows
    assert side[6][1] == str(player.turns), rows
    assert ("ГOTOBO!" in rows[9]) == player.won, rows


def check(case):
    keys, number, first = case
    trace = play(keys, number=number, first=first)
    player = follow(trace, keys, number, first)
    agree(screen(trace), player)
    return player


def solve(level):
    """Keys that turn every scrambled mirror of the path, in reading order."""
    player = Player()
    player.level, player.things = level, dict(level.things)
    player.begin()
    keys = []
    wrong = {
        c for c in level.order[: level.needed] if level.things[c] != level.solution[c]
    }
    while not player.won:
        if player.cursor in wrong:
            key = TURN
            wrong.discard(player.cursor)
        else:
            key = RIGHT
        keys.append(key)
        player.press(key)
    return keys


def start(draw):
    """The first value that makes ПУСК build the level of this draw."""
    # Each poll before ПУСК adds one. A longer number makes them a bit slower.
    polls = 0
    while True:
        first = draw - polls
        seen = follow(play([START], first=first), [START], 1, first).polls
        if seen == polls:
            return first
        polls = seen


def solved(level):
    copy = Level.__new__(Level)
    copy.__dict__ = dict(level.__dict__, things=dict(level.things))
    return [START, *solve(copy)]


def rejected():
    """A draw whose first layout is already solved and has to be replaced."""
    for draw in range(2000, M):
        level = Level.__new__(Level)
        level.draw, level.number = draw, 1
        if level.lay() >= 2 and level.scramble():
            return draw


def double(kinds, seen):
    """Random keys up to a turn after the beam crossed one of these cells twice."""
    rng = random.Random(1)
    while True:
        draw = rng.randrange(2000, M)
        player = Player()
        player.number, player.draw = 8, draw
        player.press(START)
        keys = [START]
        for _ in range(16):
            before = [cell for cell, _, _ in beam(player.things, player.level.row)]
            twice = {
                c
                for c in before
                if player.things.get(c, " ") in kinds and before.count(c) == 2
            }
            keys.append(rng.choice([TURN, TURN, RIGHT, DOWN]))
            cursor = player.cursor
            player.press(keys[-1])
            after = [cell for cell, _, _ in beam(player.things, player.level.row)]
            if keys[-1] == TURN and any(seen(c, cursor, after) for c in twice):
                return draw, keys


def cases():
    yield [], 1, 1
    yield [TURN, RIGHT, START], 1, 1
    rng = random.Random(0)
    for number in (1, 2, 4, 7, 10, 14):
        draw = rng.randrange(2000, M)
        keys, first = solved(Level(draw, number)), start(draw)
        yield keys, number, first
        yield keys[:-1], number, first
        yield [*keys, TURN, LEFT, START], number, first
    yield [START], 1, start(rejected())
    # A target loses one of two beams. A mirror lit on both sides turns.
    draw, keys = double("O", lambda cell, cursor, after: after.count(cell) == 1)
    yield keys, 8, start(draw)
    draw, keys = double("/\\", lambda cell, cursor, after: cell == cursor)
    yield keys, 8, start(draw)
    for seed in range(12):
        rng = random.Random(seed)
        keys = rng.choices(
            [TURN, UP, DOWN, LEFT, RIGHT, 0, 7, 9], [9, 3, 3, 3, 3, 1, 1, 1], k=22
        )
        yield [START, *keys], 1 + seed, rng.randrange(1, M)


def demo():
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    keys = [key for _, key in GAME["events"]]
    agree(screen(trace), follow(trace, keys))
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(row.rstrip() for row in screen(trace)))
    return trace


def bench():
    def waits(number):
        rng = random.Random(number)
        keys = [START, *rng.choices([TURN, LEFT, RIGHT], k=24)]
        trace = play(keys, number=number)
        polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
        gaps = [b - a for a, b in zip(polls, polls[1:]) if b - a > 40]
        return gaps[0], list(zip(keys[1:], gaps[1:]))

    with ThreadPoolExecutor(6) as pool:
        runs = list(pool.map(waits, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]))
    builds = sorted(first for first, _ in runs)
    print(f"New level {builds[0] / 1000:.1f}–{builds[-1] / 1000:.1f} s")
    for name, keys in (("Turn", [TURN]), ("Next mirror", [LEFT, RIGHT])):
        times = sorted(t for _, moves in runs for key, t in moves if key in keys)
        print(
            f"{name} median {times[len(times) // 2]:.0f} ms, longest {times[-1]:.0f} ms"
        )
    rng = random.Random(1)
    for number in (1, 5, 10):
        levels = [Level(rng.randrange(1, M), number) for _ in range(1000)]
        assert all(level.solved(level.solution) for level in levels)
        length = sum(len(beam(v.solution, v.row)) for v in levels) / 1000
        print(
            f"Level {number}: mean norm {sum(v.par for v in levels) / 1000:.1f}, beam {length:.0f} cells"
        )


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "laser-test":
        with ThreadPoolExecutor(6) as pool:
            players = list(pool.map(check, cases()))
        assert any(p.level and p.won for p in players)
        print(f"{len(players)} games match the model.")
    elif target == "laser-bench":
        bench()
    elif target == "laser-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
