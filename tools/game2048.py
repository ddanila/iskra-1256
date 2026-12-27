"""Play the П7 2048 against an independent model of its rules and tiles."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys

from . import realtime
from .cascade import contacts
from .console import screen_text
from .credits import SCREEN

OUT = Path("build/game2048")
GAME = json.loads(Path("build/workloads.json").read_text())["game2048"]
START, UP, DOWN, LEFT, RIGHT = 81, 8, 2, 4, 6
READY, GAP = 6000, 2600
# A new board has only blanks, so a chosen position needs its tiles drawn.
DRAW = """#17=>И03
#М01
#STR(СА21,И03,1)=>СИ07
#STR(СА22,И03,1)=>СИ10
#STR(СА18,И03,1)=>СИ05
#ПЕЧАТЬ(HEX(0D01),STR(СА20,И07,И10),САИ05,,)
#И03+1=>И03
#И03<33ПЕРЕХ М01""".splitlines()
EMPTY = "#HEX(" + "00" * 16 + ")=>STR(СА18,17,16)"


class Model:
    def __init__(self, first=None):
        self.first = first or [0] * 16
        self.tiles = [0] * 16
        self.draw = 1
        self.score = self.best = 0
        self.note = ""

    def spawn(self):
        self.draw = self.draw * 21 % 99991
        blank = [i for i, tile in enumerate(self.tiles) if not tile]
        place = self.draw * len(blank)
        four = place % 99991 >= 0.9 * 99991
        self.tiles[blank[place // 99991]] = 4 if four else 2

    def press(self, key, polls=0):
        self.draw += polls
        if key == START:
            self.tiles = list(self.first)
            self.score, self.note = 0, ""
            self.spawn()
            self.spawn()
        elif key in (UP, DOWN, LEFT, RIGHT):
            before, made = list(self.tiles), False
            for line in range(4):
                cells = [
                    line * 4 + i if key in (LEFT, RIGHT) else i * 4 + line
                    for i in range(4)
                ]
                if key in (RIGHT, DOWN):
                    cells.reverse()
                row, joined = [], False
                for tile in filter(None, (self.tiles[i] for i in cells)):
                    if row and row[-1] == tile and not joined:
                        row[-1] *= 2
                        self.score += row[-1]
                        made |= row[-1] == 2048
                        joined = True
                    else:
                        row.append(tile)
                        joined = False
                for i, tile in zip(cells, row + [0] * (4 - len(row))):
                    self.tiles[i] = tile
            if self.tiles == before:
                return
            self.spawn()
            self.best = max(self.best, self.score)
            if made:
                self.note = "ECTЬ 2048!"
        if self.stuck():
            self.note = "XOДOB HET"

    def stuck(self):
        grid = [self.tiles[i : i + 4] for i in range(0, 16, 4)]
        lines = grid + [list(column) for column in zip(*grid)]
        return 0 not in self.tiles and all(
            a != b for line in lines for a, b in zip(line, line[1:])
        )


def play(keys, *, first=None, gap=GAP, lines=GAME["lines"], profile=True):
    lines = list(lines)
    if first:
        # Start from a chosen position. The game counts the blanks itself.
        cells = "".join(f"{t.bit_length() - 1 if t else 0:02X}" for t in first)
        lines[lines.index(EMPTY)] = EMPTY.replace("00" * 16, cells)
        end = lines.index("#И10<14ПЕРЕХ М00") + 1
        lines[end:end] = DRAW
        lines[lines.index("#16=>И11")] = f"#{first.count(0)}=>И11"
    events = [(READY + i * gap, key) for i, key in enumerate(keys)]
    return realtime.run(
        events,
        READY + len(keys) * gap + 600,
        contacts=contacts(lines),
        profile=profile,
    )


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64] for i in range(0, 1024, 64)]


def follow(trace, keys, first=None):
    """The game counts keyboard polls, so take their number from the trace."""
    model, polls, waiting = Model(first), 0, list(keys)
    pressed = False
    for record in trace:
        if record.startswith("K "):
            assert record.endswith(" 1"), record
            pressed = True
        elif record.startswith("P "):
            polls += 1
            if pressed:
                model.press(waiting.pop(0), polls)
                polls, pressed = 0, False
    assert not waiting
    return model


def agree(rows, model):
    for i, tile in enumerate(model.tiles):
        y, x = i // 4 * 4, i % 4 * 10 + 1
        box = [row[x : x + 9] for row in rows[y : y + 3]]
        label = str(tile or ".")
        assert box[1][1:8].strip() == label, (i, tile, rows)
        edge = box[0][0]
        assert (edge == " ") == (not tile), rows
        assert box[0] == box[2] == edge * 9, rows
        assert box[1][0] == box[1][8] == edge, rows
    assert "2 0 4 8" in rows[0] and "ПУCK" in rows[9], rows
    if not any(model.tiles):
        return  # Before the first ПУСК.
    assert int(rows[3][44:]) == model.score, (model.score, rows)
    assert int(rows[6][44:]) == model.best, (model.best, rows)
    assert rows[13][44:].strip() == model.note, (model.note, rows)
    assert rows[15].strip() == SCREEN, rows


def check(case):
    keys, first = case
    trace = play(keys, first=first)
    model = follow(trace, keys, first)
    agree(screen(trace), model)
    return model


NEAR = [1024, 1024, 8, 4, 2, 4, 2, 4, 4, 2, 4, 2, 2, 4, 0, 0]
LAST = [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 0, 0, 0]
FULL = [2, 4, 8, 16, 32, 64, 128, 256, 8, 16, 32, 64, 512, 512, 0, 0]
HIGH = [65536, 65536, 0, 0, 32768, 32768, 0, 0, 16384, 16384, 0, 0, 8192, 8192, 0, 0]
FOUR = [2, 2, 2, 2, 4, 2, 2, 0, 2, 2, 4, 0, 0, 0, 0, 0]

# The only move left joins the two 2s in the first column.
TALL = [2, 4, 8, 16, 2, 32, 64, 128, 256, 512, 1024, 2048, 8, 0, 16, 0]

# Two new tiles fill it. Equal tiles only follow from one row to the next.
ENDS = [2, 4, 8, 16, 32, 64, 128, 256, 256, 512, 1024, 16, 16, 0, 64, 0]


def cases():
    yield [], None
    yield [UP, START, 0, 5, 9], None
    yield [START], TALL
    yield [START], ENDS
    yield [START, START], FULL
    for key in (UP, DOWN, LEFT, RIGHT):
        for first in (NEAR, LAST, FULL, HIGH, FOUR):
            yield [START, key], first
        yield [START, key, key, START], FOUR
    for seed in range(16):
        rng = random.Random(seed)
        keys = rng.choices([UP, DOWN, LEFT, RIGHT, 0, START], [9] * 4 + [1] * 2, k=30)
        yield [START, *keys], None
    # Random play fills the board and ends the game.
    for seed in range(4):
        rng = random.Random(100 + seed)
        yield [START, *rng.choices([UP, DOWN, LEFT, RIGHT], k=220)], None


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
    def waits(seed):
        rng = random.Random(seed)
        keys = [START, *rng.choices([UP, DOWN, LEFT, RIGHT], k=100)]
        trace = play(keys)
        polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
        gaps = [b - a for a, b in zip(polls, polls[1:]) if b - a > 100]
        return gaps[0], gaps[1:]

    with ThreadPoolExecutor(6) as pool:
        runs = list(pool.map(waits, range(12)))
    turns = sorted(gap for _, gaps in runs for gap in gaps if gap > 320)
    print(f"New game {max(first for first, _ in runs):.0f} ms")
    print(f"Move median {turns[len(turns) // 2]:.0f} ms, longest {turns[-1]:.0f} ms")


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "game2048-test":
        with ThreadPoolExecutor(6) as pool:
            models = list(pool.map(check, cases()))
        assert {"", "ECTЬ 2048!", "XOДOB HET"} == {m.note for m in models}
        print(f"{len(models)} games match the model.")
    elif target == "game2048-bench":
        bench()
    elif target == "game2048-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
