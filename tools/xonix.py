"""Check, time and replay the 4 KiB Xonix against a separate model."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import contacts
from .console import screen_text

GAME = json.loads(Path("build/workloads.json").read_text())["xonix"]
OUT = Path("build/xonix")
LEFT, RIGHT, UP, DOWN, START, STOP = 4, 6, 8, 2, 81, 78
STEPS = {LEFT: (0, -1), RIGHT: (0, 1), UP: (-1, 0), DOWN: (1, 0)}
W, H, LONGEST = 26, 13, 54
SEA, LAND, TRAIL, FOE = "  ", "::", "++", "()"
READY = 3000


class Model:
    """One turn moves the player and then a single enemy."""

    def __init__(self, first=1):
        self.first = first
        self.playing, self.level = False, None
        self.column = 3
        self.fills = self.deaths = self.wins = self.longest = 0

    def begin(self):
        self.level, self.lives, self.score = self.first - 1, 3, 0
        self.playing = True
        self.next_level()

    def next_level(self):
        self.level += 1
        self.field = [
            [LAND if y in (0, H - 1) or x in (0, W - 1) else SEA for x in range(W)]
            for y in range(H)
        ]
        self.foes = [
            [2 * k + 3, (self.column - 1) // 2 + 6 * k, 1, 1]
            for k in range(min(self.level, 4))
        ]
        self.sea, self.turn = (W - 2) * (H - 2), 0
        self.at, self.step, self.trail = (0, 12), (0, 0), []

    def tick(self, key=None):
        if not self.playing:
            self.column = self.column + 2 if self.column < 13 else 3
        if key == START:
            self.begin()
        if key == START or not self.playing:
            return
        if key is not None:
            self.step = STEPS.get(key, (0, 0))
        dead = self.walk()
        if self.sea < (W - 2) * (H - 2) / 4:
            self.wins += 1
            self.next_level()
        elif dead or self.bounce():
            self.die()

    def walk(self):
        y, x = self.at[0] + self.step[0], self.at[1] + self.step[1]
        if self.step == (0, 0) or not (0 <= y < H and 0 <= x < W):
            return False
        cell = self.field[y][x]
        if cell == LAND:
            self.at = y, x
            if self.trail:
                self.step = 0, 0
                self.fill()
            return False
        if cell != SEA or len(self.trail) == LONGEST:
            return True
        self.trail.append(self.at)
        self.longest = max(self.longest, len(self.trail))
        self.field[y][x] = TRAIL
        self.at = y, x
        return False

    def bounce(self):
        self.turn = (self.turn + 1) % len(self.foes)
        foe = self.foes[self.turn]
        y, x, dy, dx = foe
        cell = lambda b, a: self.field[b][a]  # noqa: E731
        if cell(y + dy, x + dx) == TRAIL:
            return True
        if cell(y + dy, x + dx) != SEA:
            side, ahead = cell(y, x + dx) != SEA, cell(y + dy, x) != SEA
            # A corner touched only by its tip turns the enemy up or down.
            foe[2] = -dy if ahead or not side else dy
            foe[3] = -dx if side else dx
            if cell(y + foe[2], x + foe[3]) != SEA:
                return False
        self.field[y][x] = SEA
        foe[:2] = y + foe[2], x + foe[3]
        self.field[foe[0]][foe[1]] = FOE
        return False

    def fill(self):
        """Land takes every cell that no enemy can reach."""
        self.fills += 1
        reached, todo = set(), [tuple(foe[:2]) for foe in self.foes]
        for y, x in todo:
            self.field[y][x] = SEA
        while todo:
            y, x = todo.pop()
            if (y, x) in reached or self.field[y][x] != SEA:
                continue
            reached.add((y, x))
            todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
        for y in range(H):
            for x in range(W):
                self.field[y][x] = SEA if (y, x) in reached else LAND
        self.score += 2 * (self.sea - len(reached))
        self.sea, self.turn, self.trail = len(reached), 0, []

    def die(self):
        self.deaths += 1
        while self.trail:
            y, x = self.at
            self.field[y][x] = SEA
            self.at = self.trail.pop()
        self.step = 0, 0
        self.lives -= 1
        self.playing = self.lives > 0

    def rows(self):
        field = [row[:] for row in self.field]
        field[self.at[0]][self.at[1]] = "[]"
        return ["".join(row) for row in field]


def play(events, end, *, first=1, lines=GAME["lines"]):
    lines = list(lines)
    lines[lines.index("#0=>А23")] = f"#{first - 1}=>А23"
    # Leaving the game would clear nothing but add a prompt. Freeze instead.
    lines[lines.index("#СЕЛЕКТ(15,1,1)")] = "#ПЕРЕХ М15"
    return realtime.run(events, end, contacts=contacts(lines), profile=True)


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64] for i in range(0, 1024, 64)]


def follow(trace, events, first=1):
    """The game takes one turn for each keyboard poll in the trace."""
    model, waiting, pressed = Model(first), [key for _, key in events], None
    for record in trace:
        if record.startswith("K "):
            key = waiting.pop(0)
            # The machine keeps one key and drops the rest.
            if record.endswith(" 1"):
                pressed = key
            else:
                assert key != STOP
        elif record.startswith("P "):
            if pressed == STOP:
                return model
            model.tick(pressed)
            pressed = None
    raise AssertionError("the game did not stop")


def agree(rows, model):
    text = [row.rstrip() for row in rows]
    if model.level is None:
        assert text[1].strip() == "K C O H И K C", text
    else:
        for y, row in enumerate(model.rows()):
            assert rows[y][2:54] == row and not rows[y][54:].strip(), (y, row, text)
        full = (W - 2) * (H - 2)
        done = 100 * (full - model.sea) // full
        status = (
            f"УPOBEHЬ{model.level:4}  ЖИЗHИ{model.lives:3}  ПOЛE{done:4}/75"
            f"  CЧET{model.score:7}"
        )
        assert text[14].strip() == status, (text[14], status)
    assert (text[15].strip() == "ПУCK  ИГPATЬ") == (not model.playing), text[15]


def check(case):
    events, end, first = case
    trace = play(events, end, first=first)
    model = follow(trace, events, first)
    agree(screen(trace), model)
    return model


def keys(start, moves):
    """Turn a gap in milliseconds before each key into absolute times."""
    now, events = start, [(start, START)]
    for gap, key in moves:
        now += gap
        events.append((now, key))
    return events


def cases():
    # A zigzag that never lands reaches the longest trail and costs a life.
    gaps = [1800, 1800, 1000, 200, 780, 260, 780, 230, 860, 230, 860, 200]
    gaps += [700, 230, 700, 200, 700, 230, 860, 230, 780, 3200]
    turns = [RIGHT, *[DOWN, LEFT, UP, LEFT] * 5, STOP]
    yield keys(3100, zip(gaps, turns, strict=True)), 20930, 1
    # One large capture finishes the first level and opens the second.
    gaps = [3700, 1300, 900, 900, 2200, 1700, 900, 900, 900, 900, 1700, 900, 2200]
    gaps += [1700, 900, 1300, 1700, 1700, 900, 900, 900, 1300, 1700, 900, 1300]
    gaps += [2200, 4500]
    turns = [int(key) for key in "44888628226888262868284226"] + [STOP]
    yield keys(3150, zip(gaps, turns, strict=True)), 45150, 1
    yield GAME["events"], GAME["durationMs"], 1
    yield [(READY, STOP)], 4000, 1
    yield [(READY, LEFT), (4000, STOP)], 5000, 1
    yield [(READY, START), (6000, STOP)], 7000, 1
    for seed in range(48):
        rng = random.Random(seed)
        now = READY + 50 * rng.randrange(8)
        events = [(now, START)]
        now += 1500
        for _ in range(60):
            now += rng.randrange(150, 2500)
            key = rng.choice([LEFT, RIGHT, UP, DOWN] * 6 + [5, 7, START])
            events.append((now, key))
        events.append((now + 6000, STOP))
        yield events, now + 7000, 1 + seed % 6


def bench():
    def polls(case):
        trace = play(case[0], case[1], first=case[2])
        ticks = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
        # The title polls faster. Measure from ПУСК to the end.
        ticks = [t for t in ticks if t > case[0][0][0]]
        return [b - a for a, b in zip(ticks, ticks[1:]) if b - a > 40]

    with ThreadPoolExecutor(6) as pool:
        runs = list(pool.map(polls, [c for c in cases() if len(c[0]) > 2]))
    gaps = sorted(gap for run in runs for gap in run)
    steps = [gap for gap in gaps if gap < 400]
    pauses = [gap for gap in gaps if gap >= 400]
    for name, times in (("Step", steps), ("Pause", pauses)):
        middle, high = times[len(times) // 2], times[len(times) * 99 // 100]
        print(
            f"{name} median {middle:.0f} ms, 99% within {high:.0f} ms, "
            f"longest {times[-1]:.0f} ms"
        )


def demo():
    """Record the published listing, which prints СТОП after the last key."""
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    assert any("CTOП" in row for row in screen(trace)), screen(trace)
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(row.rstrip() for row in screen(trace)))
    return trace


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "xonix-test":
        with ThreadPoolExecutor(6) as pool:
            models = list(pool.map(check, cases()))
        assert models[0].longest == LONGEST and models[0].deaths == 1
        assert models[1].wins == 1
        print(
            f"{len(models)} games match the model, with "
            f"{sum(m.fills for m in models)} captures and "
            f"{sum(m.deaths for m in models)} lost lives."
        )
    elif target == "xonix-bench":
        bench()
    elif target == "xonix-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
