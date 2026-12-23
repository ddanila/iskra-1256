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
# Level 1 of the DOS game, in the usual notation.
LEVEL = """\
    #####
    #   #
    #$  #
  ###  $##
  #  $ $ #
### # ## #   ######
#   # ## #####  ..#
# $  $          ..#
##### ### #@##  ..#
    #     #########
    #######""".splitlines()
SOLUTION = [
    int(k)
    for k in (
        "8444888484886242422844222664488866228844224426688866222666648884484244"
        "2226644888662866622266448884488842262662226666666444444444444844266666"
        "6662244448266668866666268486424444444446668884488624242226668884484228"
        "6662224444484426868864224266666662244448266668866666862426484444444444"
        "4844266666666666668664422684864244444444444888662288442226666664888448"
        "422288442226666442266668866666266448862426864444444224444886666666666"
    )
]
STEPS = {4: (-1, 0), 6: (1, 0), 8: (0, -1), 2: (0, 1)}
UNDO, RESTART, HISTORY = 5, 81, 960
GAP, REDRAW = 250, 7000


class Model:
    """Sets of cells, with whole-state undo. Shares nothing with the listing."""

    def __init__(self):
        cells = {(x, y): c for y, r in enumerate(LEVEL) for x, c in enumerate(r)}

        def find(kinds):
            return frozenset(p for p, c in cells.items() if c in kinds)

        self.walls, self.goals = find("#"), find(".")
        self.start = (find("@"), find("$"), 0, 0)
        self.press(RESTART)

    def press(self, key):
        if key == RESTART:
            self.state, self.past = self.start, []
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

        board = [" " + "".join(tile((x, y)) for x in range(19)) for y in range(11)]
        return board, moves, pushes, self.won()


def play(keys, *, lines=GAME["lines"], step=50000, profile=False):
    # Contacts during the redraw after ПУСК are lost, as on the machine.
    events, now = [], 1000
    for key in keys:
        events.append((now, key))
        now += REDRAW if key == RESTART else GAP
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
    words = rows[13].split()
    board = [row[:39] for row in rows[:11]]
    return board, int(words[3]), int(words[5]), len(words) > 6


def check(keys):
    model = Model()
    for key in keys:
        model.press(key)
    assert screen(play(keys)) == model.rows(), keys
    return model


def wander(seed):
    """Follow the solution with wrong turns, undo and now and then a restart."""
    rng, model, keys = random.Random(seed), Model(), []

    def press(key):
        keys.append(key)
        model.press(key)

    for key in SOLUTION[: rng.randrange(20, len(SOLUTION))]:
        if rng.random() < 0.2:
            depth = len(model.past)
            for _ in range(rng.randrange(1, 5)):
                press(rng.choice([*STEPS, 0, 1, 3, 7, 9]))
            while len(model.past) > depth:
                press(UNDO)
        press(key)
    keys += rng.choices(
        [*STEPS, UNDO, RESTART], [9, 9, 9, 9, 6, 1], k=rng.randrange(30)
    )
    return keys


def cases():
    yield []
    yield [UNDO, 2, 4, 6, RESTART]
    yield SOLUTION
    yield SOLUTION + [4, 8, UNDO, UNDO]
    yield SOLUTION + [UNDO] * (len(SOLUTION) + 3)
    yield SOLUTION + [RESTART, 8, 4]
    # Undo reaches back 960 moves and then stops. An irregular walk shows
    # a step read from the wrong place.
    yield random.Random(1).choices([*STEPS], k=2400) + [UNDO] * 965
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
            return screen(play([8, 4], lines=lines))[1] == 2
        except (AssertionError, IndexError, ValueError):
            return False

    count = 0
    while fits(count + 1):
        count += 1
    return count


def bench():
    forward, undo = waits(SOLUTION), waits(SOLUTION[:200] + [UNDO] * 200)[200:]
    print(f"Longest move {max(forward):.1f} ms, longest undo {max(undo):.1f} ms")
    print(f"Restart {waits([8, RESTART])[-1]:.0f} ms")
    print(f"{spare()} spare strings of 24 bytes")


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "sokoban-test":
        with ThreadPoolExecutor(6) as pool:
            models = list(pool.map(check, cases()))
        assert any(m.won() for m in models)
        print(f"{len(models)} sessions match the model.")
    elif target == "sokoban-bench":
        bench()
    elif target == "sokoban-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
