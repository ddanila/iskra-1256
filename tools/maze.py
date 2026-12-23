"""Walk the П7 maze against independent models of its generator and view."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import contacts
from .console import screen_text

OUT = Path("build/maze")
GAME = json.loads(Path("build/workloads.json").read_text())["maze"]
LEFT, RIGHT, AHEAD, MAP, START = 4, 6, 8, 5, 81
STEPS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
COMPASS = ["CEBEP", "BOCTOK", "ЮГ", "ЗAПAД"]  # CRT spelling
READY, GAP = 17000, 800


class Maze:
    """Seven by seven rooms on a 15 by 15 grid, with the longest dead end as exit."""

    def __init__(self, seed):
        self.open = {(1, 1)}
        self.exit = room = (1, 1)
        trail, deepest = [], 0
        draw = True
        while True:
            if draw:
                seed = seed * 7 % 997
                turn = seed * 4 // 997
            for d in [(turn + i) % 4 for i in range(4)]:
                far = tuple(p + 2 * s for p, s in zip(room, STEPS[d]))
                if far not in self.open and all(0 < p < 14 for p in far):
                    break
            else:
                if not trail:
                    break
                room, draw = trail.pop(), False
                continue
            turn, draw = d, True
            self.open |= {far, tuple(p + s for p, s in zip(room, STEPS[d]))}
            trail.append(room)
            room = far
            if len(trail) >= deepest:
                deepest, self.exit = len(trail), room

    def route(self):
        """Keys for the only way out, starting from the first open heading."""
        back, queue = {(1, 1): None}, deque([(1, 1)])
        while queue:
            cell = queue.popleft()
            for d, step in enumerate(STEPS):
                to = tuple(p + s for p, s in zip(cell, step))
                if to in self.open and to not in back:
                    back[to] = cell, d
                    queue.append(to)
        way, cell = [], self.exit
        while back[cell]:
            cell, d = back[cell]
            way.append(d)
        heading, keys = Walker(self).heading, []
        for d in reversed(way):
            turns = (d - heading) % 4
            keys += [LEFT] if turns == 3 else [RIGHT] * turns
            keys.append(AHEAD)
            heading = d
        return keys


class Walker:
    def __init__(self, maze):
        self.maze, self.cell, self.steps = maze, (1, 1), 0
        self.heading = 1 if (2, 1) in maze.open else 2
        self.shown = "view"

    def move(self, cell, heading, count=1):
        dx, dy = STEPS[heading % 4]
        return cell[0] + dx * count, cell[1] + dy * count

    def press(self, key):
        if key in (LEFT, RIGHT):
            self.heading = (self.heading + (3 if key == LEFT else 1)) % 4
            self.shown = "view"
        elif key == AHEAD:
            to = self.move(self.cell, self.heading)
            if to in self.maze.open:
                self.cell, self.steps = to, self.steps + 1
                self.shown = "won" if to == self.maze.exit else "view"
        elif key == MAP:
            # The map covers the panel of whatever is on the screen.
            self.shown = self.shown.removesuffix("+map") + "+map"
        elif key == START:
            self.__init__(self.maze)

    def view(self):
        rows = [[" "] * 42 for _ in range(15)]
        cell, edges = self.cell, [0, 3, 5, 6]
        for depth in range(3):
            near, far = edges[depth], edges[depth + 1]
            for mirror in (False, True):
                beside = self.move(cell, self.heading + (1 if mirror else 3))
                wall = beside not in self.maze.open
                for x in range(3 * near, 3 * far):
                    column = 41 - x if mirror else x
                    top = x // 3 if wall else far - 1
                    for y in range(top + 1, 14 - top):
                        rows[y][column] = "#:."[depth] if wall else "="
                    if wall and x % 3 == 0:
                        rows[top][column] = "/" if mirror else "\\"
                        rows[14 - top][column] = "\\" if mirror else "/"
            cell = self.move(cell, self.heading)
            if cell == self.maze.exit:
                rows[7][19:24] = "BЫXOД"
                break
            if cell not in self.maze.open:
                for y in range(far, 15 - far):
                    rows[y][3 * far : 42 - 3 * far] = "=" * (42 - 6 * far)
                break
        return ["".join(row) for row in rows]

    def plan(self):
        rows = []
        for y in range(15):
            row = ""
            for x in range(15):
                border = x in (0, 14) or y in (0, 14)
                mark = " " if (x, y) in self.maze.open else ":" if border else "#"
                if (x, y) == self.cell:
                    mark = "*"
                if (x, y) == self.maze.exit:
                    mark = "X"
                row += mark
            rows.append(row)
        return rows


def play(seed, keys, *, lines=GAME["lines"], step=50000, profile=False):
    """Fix the seed, which otherwise counts polls until the first ПУСК."""
    lines = list(lines)
    lines.insert(lines.index("#М10") + 1, f"#{seed}=>А05")
    events, now = [], 2000
    for key in [START, *keys]:
        events.append((now, key))
        now += READY - 2000 if key == START else GAP
    trace = realtime.run(
        events,
        now + 1500,
        step,
        contacts=contacts(lines),
        profile=profile,
    )
    accepted = [r.endswith(" 1") for r in trace if r.startswith("K ")]
    assert accepted == [True] * len(events)
    return trace


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64] for i in range(0, 1024, 64)]


def agree(rows, walker):
    shown = walker.shown
    if shown.startswith("won"):
        assert "HAЙДEH" in rows[0] and shown == "won", rows
        assert int(rows[0].split()[-1]) == walker.steps
        return
    assert [row[:42] for row in rows[:15]] == walker.view()
    if shown.endswith("map"):
        assert [row[44:59] for row in rows[:15]] == walker.plan()
    else:
        assert rows[1].split()[-1] == COMPASS[walker.heading]
        assert int(rows[3][42:].split()[-1]) == walker.steps


def check(case):
    seed, keys = case
    walker = Walker(Maze(seed))
    for key in keys:
        walker.press(key)
    agree(screen(play(seed, keys)), walker)
    return walker


def cases():
    """Complete routes, then walks that end anywhere, on the view or the map."""
    for seed in (1, 333, 996):
        route = Maze(seed).route()
        yield seed, route
        # The exit is in sight one, two and three steps away.
        for left in (1, 2, 3):
            yield seed, route[:-left]
        yield seed, route[:9] + [START, *route[:3]]
    for seed in range(40):
        rng = random.Random(seed)
        chosen = rng.randrange(1, 997)
        maze = Maze(chosen)
        route = maze.route()
        keys = route[: rng.randrange(len(route) - 2)]
        keys += rng.choices([LEFT, RIGHT, AHEAD, 0, 2], [2, 2, 5, 1, 1], k=6)
        walker = Walker(maze)
        for key in keys:
            walker.press(key)
        if walker.shown == "won":
            keys.append(RIGHT)
        yield chosen, keys + [MAP] * (seed % 4 == 0)


def demo():
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    rows = screen(trace)
    # Two steps, a turn and the map, whose first row crosses the panel.
    assert rows[0][44:59] == ":" * 15 and "*" in "".join(rows), rows
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(row.rstrip() for row in rows))
    return trace


def waits(seed, keys):
    trace = play(seed, keys, profile=True)
    polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
    gaps = [b - a for a, b in zip(polls, polls[1:]) if b - a > 100]
    return gaps[0], gaps[1:]


def spare():
    """Bytes that extra strings can take while a walk still succeeds."""
    (i,) = [i for i, s in enumerate(GAME["lines"]) if s.startswith("#СЕЛЕКТ(1,")]
    size, count = map(int, GAME["lines"][i][:-1].split(",")[1:])

    def fits(option):
        extra, longer = option
        lines = list(GAME["lines"])
        lines[i] = f"#СЕЛЕКТ(1,{size + longer},{count + extra})"
        try:
            rows = screen(play(5, [RIGHT, MAP], lines=lines))
        except (AssertionError, IndexError, ValueError):
            return 0
        walker = Walker(Maze(5))
        walker.press(RIGHT)
        if [row[:42] for row in rows[:15]] != walker.view():
            return 0
        return (count + extra) * (size + longer) - count * size

    options = [(extra, longer) for extra in range(4) for longer in range(0, 30, 4)]
    with ThreadPoolExecutor(6) as pool:
        return max(pool.map(fits, options))


def bench():
    with ThreadPoolExecutor(6) as pool:
        runs = list(pool.map(lambda s: waits(s, Maze(s).route()), range(1, 25)))
    views = sorted(gap for _, gaps in runs for gap in gaps)
    build = [first for first, _ in runs]
    print(f"Building a maze {min(build) / 1000:.1f}–{max(build) / 1000:.1f} s")
    print(f"View median {views[len(views) // 2]:.0f} ms, longest {views[-1]:.0f} ms")
    print(f"Map {waits(5, [MAP])[1][0]:.0f} ms, at least {spare()} bytes to spare")
    mazes = [Maze(seed) for seed in range(1, 997)]
    steps = [m.route().count(AHEAD) for m in mazes]
    unique = {(frozenset(m.open), m.exit) for m in mazes}
    print(f"{len(unique)} mazes, {min(steps)}–{max(steps)} steps to the exit")


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "maze-test":
        with ThreadPoolExecutor(6) as pool:
            walkers = list(pool.map(check, cases()))
        assert {"view", "won", "view+map"} == {w.shown for w in walkers}
        print(f"{len(walkers)} walks match the model.")
    elif target == "maze-bench":
        bench()
    elif target == "maze-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
