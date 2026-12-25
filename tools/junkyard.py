"""Check, time and replay the 4 KiB robot chase against a separate model."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import copy
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import contacts
from .console import screen_text

GAME = json.loads(Path("build/workloads.json").read_text())["junkyard"]
OUT = Path("build/junkyard")
START, STOP, WAIT, JUMP = 81, 78, 5, 0
W, H, M, SCRAP, MOST = 25, 13, 99991, 8, 16
READY, SETUP, TURN = 4000, 4500, 1600


def sign(n):
    return (n > 0) - (n < 0)


class Model:
    """Robots move at once. The listing moves them in turn within one pass."""

    def __init__(self, first=1):
        self.first, self.draw, self.best = first, 1, 0
        self.playing, self.level, self.seen = False, None, Counter()

    def copy(self):
        twin = copy.copy(self)
        twin.robots, twin.heaps = list(self.robots), set(self.heaps)
        twin.seen = Counter()
        return twin

    def free(self):
        while True:
            self.draw = self.draw * 21 % M
            cell = divmod(self.draw * W * H // M, W)
            if cell != self.at and cell not in self.robots and cell not in self.heaps:
                return cell

    def begin(self):
        self.level, self.jumps, self.score = self.first - 1, 1, 0
        self.playing = True
        self.next_level()

    def next_level(self):
        self.level += 1
        self.jumps += 1
        self.at, self.robots, self.heaps = (H // 2, W // 2), [], set()
        while len(self.heaps) < SCRAP:
            self.heaps.add(self.free())
        while len(self.robots) < min(2 * self.level + 2, MOST):
            y, x = self.free()
            if (y - self.at[0]) ** 2 + (x - self.at[1]) ** 2 >= 10:
                self.robots.append((y, x))

    def press(self, key):
        """Return whether the key took a turn."""
        if key == START:
            self.begin()
            return True
        if not self.playing or key > 9:
            return False
        if key == JUMP:
            if not self.jumps:
                self.seen["no jumps"] += 1
                return False
            self.jumps -= 1
            self.at = self.free()
        elif key != WAIT:
            up, right = divmod(key - 1, 3)
            y, x = self.at[0] + 1 - up, self.at[1] + right - 1
            if not (0 <= y < H and 0 <= x < W) or (y, x) in self.heaps:
                self.seen["blocked"] += 1
                return False
            self.at = y, x
            if self.at in self.robots:
                self.lose()
                return True
        self.chase(20 if key == WAIT else 10)
        return True

    def chase(self, points):
        steps = [
            (y + sign(self.at[0] - y), x + sign(self.at[1] - x)) for y, x in self.robots
        ]
        caught = self.at in steps
        # The robot that catches the player ends the turn for those after it.
        moving = steps.index(self.at) if caught else len(steps)
        meet = Counter(steps[:moving])
        wrecks = {c for c in meet if meet[c] > 1 or c in self.heaps}
        self.seen["pile"] += any(meet[c] > 2 for c in wrecks - self.heaps)
        robots = steps[: moving + 1] + self.robots[moving + 1 :]
        gone = [i < moving and c in wrecks for i, c in enumerate(robots)]
        self.robots = [c for c, dead in zip(robots, gone) if not dead]
        self.score += points * sum(gone)
        self.seen["waited"] += points == 20 and any(gone)
        self.heaps |= wrecks
        self.best = max(self.best, self.score)
        if caught:
            self.lose()
        elif not self.robots:
            self.seen["cleared"] += 1
            self.next_level()

    def lose(self):
        self.playing = False
        self.seen["caught"] += 1

    def rows(self):
        field = [[" ."] * W for _ in range(H)]
        for y, x in self.heaps:
            field[y][x] = "##"
        for y, x in self.robots:
            field[y][x] = "()"
        field[self.at[0]][self.at[1]] = "[]" if self.playing else "**"
        return ["".join(row) for row in field]


def plan(model, depth=2):
    """Choose a turn that survives this many steps, preferring crashes."""
    best = -1, WAIT
    for key in (5, 1, 2, 3, 4, 6, 7, 8, 9):
        after = model.copy()
        if not after.press(key) or not after.playing:
            continue
        if after.level != model.level:
            return 1000 + depth, key
        value = 10 * (len(model.robots) - len(after.robots)) + 1
        value += 50 * after.seen["pile"]  # rare, so take the chance to test it
        if depth > 1:
            later = plan(after, depth - 1)[0]
            if later < 0:
                continue
            value += later
        best = max(best, (value, key))
    return best


def play(events, end, *, first=1, lines=GAME["lines"]):
    lines = list(lines)
    lines[lines.index("#0=>А23")] = f"#{first - 1}=>А23"
    return realtime.run(events, end, contacts=contacts(lines), profile=True)


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64].rstrip() for i in range(0, 1024, 64)]


def follow(trace, events, first=1):
    """The random draw counts keyboard polls. Take their number from the trace."""
    model, waiting, pressed = Model(first), [key for _, key in events], None
    for record in trace:
        if record.startswith("K "):
            key = waiting.pop(0)
            assert record.endswith(" 1"), "the machine dropped a key"
            pressed = key
        elif record.startswith("P "):
            model.draw += 1
            if pressed is not None:
                model.press(pressed)
                pressed = None
    assert not waiting
    return model


def agree(rows, model):
    for y, row in enumerate(model.rows()):
        assert rows[y] == ("  " + row).rstrip(), (y, row, rows)
    status = (
        f"УP{model.level:4}  POБOTЫ{len(model.robots):3}  ПPЫЖKИ{model.jumps:4}"
        f"  CЧET{model.score:7}  PEKOPД{model.best:7}"
    )
    # П7 prints a sign place, then the digits.
    assert rows[14].split() == status.split(), (rows[14], status)
    assert (rows[15] == "ПУCK  ИГPATЬ") == (not model.playing), rows[15]


def check(case):
    seed, first = case
    rng = random.Random(seed)
    now = READY + 37 * rng.randrange(20)
    events = [(now, START)]
    now += SETUP
    # The start fixes the level, so the model can plan until it changes.
    model = follow(play(events, now, first=first), events, first)
    careful = seed % 2
    for _ in range(40):
        if careful:
            key = plan(model)[1]
        else:
            key = rng.choice([1, 2, 3, 4, 5, 5, 5, 6, 7, 8, 9])
        events.append((now, key))
        now += TURN
        model.press(key)
        if not model.playing or model.level != first:
            break
    # Jumps depend on the number of polls. Follow them from the trace.
    now += SETUP
    if model.playing or rng.random() < 0.5:
        if not model.playing:
            events.append((now, START))
            now += SETUP
        for _ in range(rng.randrange(6)):
            events.append((now, rng.choice([JUMP, JUMP, 5, 4])))
            now += SETUP
    trace = play(events, now, first=first)
    model = follow(trace, events, first)
    agree(screen(trace), model)
    return model.seen


def bench():
    with ProcessPoolExecutor(6) as pool:
        for robots, times in pool.map(turns, (1, 3, 5, 7)):
            print(
                f"{robots:2} robots: median {times[len(times) // 2]:.0f} ms, "
                f"longest {times[-1]:.0f} ms"
            )


def turns(level):
    times = []
    for seed in range(12):
        # Times of the first two turns, while all robots take part.
        start = READY + 37 * seed
        events = [(start, START), (start + SETUP, WAIT), (start + SETUP + 2500, WAIT)]
        trace = play(events, start + SETUP + 5000, first=level)
        polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
        gaps = [b - a for a, b in zip(polls, polls[1:]) if a > start + SETUP - 100]
        times += [gap for gap in gaps if gap > 60]
    return 2 * level + 2, sorted(times)


def demo():
    """Record the published listing, which prints СТОП after the last key."""
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    assert any("CTOП" in row for row in screen(trace)), screen(trace)
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(screen(trace)))
    return trace


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "junkyard-test":
        seen = Counter()
        with ProcessPoolExecutor(6) as pool:
            for part in pool.map(check, [(s, 1 + s // 2 % 8) for s in range(64)]):
                seen += part
        for event in ("cleared", "caught", "blocked", "waited", "pile", "no jumps"):
            assert seen[event], f"no game had this: {event}"
        print("64 games match the model:", dict(seen))
    elif target == "junkyard-bench":
        bench()
    elif target == "junkyard-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
