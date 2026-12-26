"""Play the П7 Sokoban against an independent model of its rules."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import allocate, contacts
from .console import screen_text

OUT = Path("build/sokoban")
GAME = json.loads(Path("build/workloads.json").read_text())["sokoban"]
STEPS = {4: (-1, 0), 6: (1, 0), 8: (0, -1), 2: (0, 1)}
KEYS = dict(zip("lrud", STEPS))
# Levels 1 to 4 as XSokoban numbers them, each followed by a solution.
PARTS = Path("tools/sokoban-levels.txt").read_text().split("\n\n")
LEVELS = [part.strip("\n").splitlines() for part in PARTS[::2]]
SOLUTIONS = [[KEYS[c] for c in "".join(part.split())] for part in PARTS[1::2]]
UNDO, RESTART, BACK, NEXT, HISTORY = 5, 81, 7, 9, 576
GAP, REDRAW = 250, 7000


class Model:
    """Sets of cells, with whole-state undo. Shares nothing with the listing."""

    def __init__(self, level=0):
        self.load(level)

    def load(self, level):
        self.level = level % len(LEVELS)
        rows = LEVELS[self.level]
        cells = {(x, y): c for y, r in enumerate(rows) for x, c in enumerate(r)}

        def find(kinds):
            return frozenset(p for p, c in cells.items() if c in kinds)

        self.walls, self.goals = find("#"), find(".")
        self.start = (find("@"), find("$"), 0, 0)
        self.state, self.past = self.start, []

    def press(self, key):
        if key in (RESTART, BACK, NEXT):
            ahead = self.won() if key == RESTART else 1 if key == NEXT else -1
            self.load(self.level + ahead)
        elif key == UNDO:
            if self.past:
                self.state = self.past.pop()
        elif key in STEPS and not self.won():
            (man,), boxes, moves, pushes = self.state
            dx, dy = STEPS[key]
            to, beyond = ((man[0] + dx * n, man[1] + dy * n) for n in (1, 2))
            if to in self.walls:
                return
            if to in boxes:
                if beyond in self.walls | boxes:
                    return
                boxes, pushes = boxes - {to} | {beyond}, pushes + 1
            self.past = [*self.past, self.state][-HISTORY:]
            self.state = frozenset([to]), boxes, moves + 1, pushes

    def won(self):
        return self.state[1] == self.goals

    def rows(self):
        man, boxes, moves, pushes = self.state

        def tile(p):
            if p in self.walls:
                return "##"
            if p in man:
                return "<>"
            if p in boxes:
                return "**" if p in self.goals else "[]"
            return ".." if p in self.goals else "  "

        board = [" " + "".join(tile((x, y)) for x in range(19)) for y in range(14)]
        return board, self.level + 1, moves, pushes, self.won()


def play(keys, *, lines=GAME["lines"], step=50000, profile=False):
    # Contacts during the redraw after ПУСК are lost, as on the machine.
    events, now = [], 1000
    for key in keys:
        events.append((now, key))
        now += REDRAW if key in (RESTART, BACK, NEXT) else GAP
    trace = realtime.run(
        events, now + 1500, step, contacts=contacts(lines), profile=profile
    )
    accepted = [r.endswith(" 1") for r in trace if r.startswith("K ")]
    assert accepted == [True] * len(keys)
    return trace


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    rows = [text[i : i + 64] for i in range(0, 1024, 64)]
    # The CRT text uses Latin lookalikes for shared letters.
    words = rows[14].split()
    board = [row[:39] for row in rows[:14]]
    return board, int(words[1]), int(words[3]), int(words[5]), len(words) > 6


def check(keys):
    model = Model()
    for key in keys:
        model.press(key)
    assert screen(play(keys)) == model.rows(), keys
    return model


def wander(seed):
    """Follow a solution with wrong turns, undo and now and then a restart."""
    rng, model, keys = random.Random(seed), Model(), []

    def press(key):
        keys.append(key)
        model.press(key)

    for _ in range(seed % 4):
        press(NEXT)
    solution = SOLUTIONS[model.level]
    for key in solution[: rng.randrange(20, len(solution))]:
        if rng.random() < 0.2:
            depth = len(model.past)
            for _ in range(rng.randrange(1, 5)):
                press(rng.choice([*STEPS, 0, 1, 3]))
            while len(model.past) > depth:
                press(UNDO)
        press(key)
    keys += rng.choices(
        [*STEPS, UNDO, RESTART, BACK, NEXT], [9, 9, 9, 9, 6, 1, 1, 1], k=rng.randrange(30)
    )
    return keys


def cases():
    yield []
    yield [UNDO, 2, 4, 6, RESTART]
    yield [BACK, 8, BACK, 4, NEXT, NEXT, 6, NEXT]
    for level, solution in enumerate(SOLUTIONS):
        reach = [NEXT] * level
        yield reach + solution
        yield reach + solution + [4, 8, UNDO, UNDO]
        yield reach + solution + [UNDO] * (len(solution) + 3)
        # ПУСК goes on after a solved level, from the last one to the first.
        yield reach + solution + [RESTART, 8, 4, 6, 2]
        yield reach + solution[:-1] + [RESTART, 8, 4]
    # Undo reaches back a limited way and then stops. An irregular walk shows
    # a step read from the wrong place.
    yield random.Random(1).choices([*STEPS], k=2400) + [UNDO] * (HISTORY + 5)
    for seed in range(24):
        yield wander(seed)


def demo():
    events = [k for _, k in GAME["events"]]
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    model = Model()
    for key in events:
        model.press(key)
    assert screen(trace) == model.rows()
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(row.rstrip() for row in screen(trace)[0]))
    return trace


def waits(keys):
    """Longest gap between keyboard polls after each key, in milliseconds."""
    trace = [r.split() for r in play(keys, profile=True)]
    polls = [int(r[1]) / 10000 for r in trace if r[0] == "P"]
    times = [int(r[1]) / 10000 for r in trace if r[0] == "K"]
    result, i = [], 0
    for start, end in zip(times, [*times[1:], polls[-1]]):
        while polls[i + 1] < start:
            i += 1
        j, gap = i, 0
        while j + 1 < len(polls) and polls[j] < end:
            gap = max(gap, polls[j + 1] - polls[j])
            j += 1
        result.append(gap)
    return result


def spare():
    """Count the extra 24-byte strings that still leave a working game."""

    def fits(count):
        lines = list(GAME["lines"])
        allocate(lines, count)
        try:
            return screen(play([8, 4], lines=lines))[2] == 2
        except (AssertionError, IndexError, ValueError):
            return False

    count = 0
    while fits(count + 1):
        count += 1
    return count


def bench():
    first = SOLUTIONS[0]
    forward, undo = waits(first), waits(first[:200] + [UNDO] * 200)[200:]
    print(f"Longest move {max(forward):.1f} ms, longest undo {max(undo):.1f} ms")
    for level, wait in enumerate(waits([RESTART, NEXT, NEXT, NEXT]), 1):
        print(f"Drawing level {level} {wait:.0f} ms")
    print(f"{spare()} spare strings of 24 bytes")


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "sokoban-test":
        with ThreadPoolExecutor(6) as pool:
            models = list(pool.map(check, cases()))
        assert {m.level for m in models if m.won()} == set(range(len(LEVELS)))
        print(f"{len(models)} sessions match the model.")
    elif target == "sokoban-bench":
        bench()
    elif target == "sokoban-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
