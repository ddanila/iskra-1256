"""Referee complete sea battles, time the 4 KiB listing and replay a sample."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from . import realtime
from .cascade import contacts
from .compatibility import frames
from .console import command, encode, screen_text

GAME = json.loads(Path("build/workloads.json").read_text())["seabattle"]
OUT = Path("build/seabattle")
START, FIRE, DOWN = 81, 5, 0
FLEET = [1] * 4 + [2] * 3 + [3] * 2 + [4]
CELLS = [(x, y) for y in range(1, 11) for x in range(1, 11)]
MOVES = {4: (-1, 0), 6: (1, 0), 8: (0, -1), 2: (0, 1)}
READY = "BЫCTPEЛ"
SEED = "#1=>А00"


def play(seed, keys):
    """Return the screen before the first key and after each key."""
    lines = list(GAME["lines"])
    lines[lines.index(SEED)] = f"#{seed}=>А00"
    typed = [encode(line) for line in lines]
    count = sum(len(line.split()) for line in typed)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        path = Path(folder) / "frames.bin"
        env = dict(os.environ, ISKRA_RAM_KIB="4", ISKRA_LONG_RUN="1", ISKRA_FRAMES=str(path))
        data = b"".join(typed) + "".join(f"{key:02x} " for key in keys).encode()
        done = subprocess.run(command(), input=data, capture_output=True, env=env, check=False)
        assert not done.returncode, done.stderr[-200:]
        shown = [[row.ljust(64) for row in f["rows"]] for f in frames(path)][count:]
    assert len(shown) == len(keys) + 1
    return shown


def board(rows, side):
    """Read a board without the cursor brackets, which stand between cells."""
    return {(x, y): rows[y + 2][2 * x + 2 + 32 * side] for x, y in CELLS}


def around(ship):
    near = {(x + i, y + j) for x, y in ship for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return near & set(CELLS) - set(ship)


def fleet(cells):
    """Split occupied cells into ships. Ships that touch would join here."""
    left, ships = set(cells), []
    while left:
        ship, todo = set(), [left.pop()]
        while todo:
            ship.add(cell := todo.pop())
            near = around({cell}) & left
            left -= near
            todo += near
        assert min(len({x for x, _ in ship}), len({y for _, y in ship})) == 1, ship
        ships.append(ship)
    assert sorted(map(len, ships)) == FLEET, ships
    return ships


class Side:
    def __init__(self, ships, open_):
        self.ships, self.open = ships, open_
        self.cells = set().union(*ships)
        self.hits, self.water = set(), set()

    def strike(self, cells):
        self.hits |= cells
        for ship in self.ships:
            if ship & cells and ship <= self.hits:
                self.water |= around(ship)

    def afloat(self):
        return sum(not ship <= self.hits for ship in self.ships)

    def view(self):
        sunk = set().union(*(s for s in self.ships if s <= self.hits))
        return {
            c: "Ж" if c in sunk else "X" if c in self.hits else "." if c in self.water
            else "#" if self.open and c in self.cells else " "
            for c in CELLS
        }


def report(rows, side):
    letter, y, result, _, afloat = rows[14][32 * side : 32 * side + 32].split()
    return ("AБBГДEЖЗИK".index(letter) + 1, int(y)), result, int(afloat)


def word(side, cell):
    return {"Ж": "УБИT", "X": "PAHEH", ".": "MИMO"}[side.view()[cell]]


def route(a, b):
    return [6 if b[0] > a[0] else 4] * abs(b[0] - a[0]) + [
        2 if b[1] > a[1] else 8
    ] * abs(b[1] - a[1])


def battle(case):
    seed, style, tries = case
    rng = random.Random(f"{seed} {style}")
    keys, at = [START], (5, 5)
    for _ in range(tries):
        cell = rng.choice(CELLS)
        keys += [*route(at, cell), rng.choice([FIRE, DOWN])]
        at = cell
    shown = play(seed, keys)
    done = next((i for i, rows in enumerate(shown) if READY in rows[15]), None)
    if done:
        # Every ship is down before the keys run out.
        keys, at = keys[:done], (5, 5)
        for key in keys[1:]:
            dx, dy = MOVES.get(key, (0, 0))
            at = at[0] + dx, at[1] + dy
    else:
        keys.append(START)
    first = len(keys)
    order = list(CELLS)
    if style == "random":
        rng.shuffle(order)
    if style == "informed":
        # Learn the layout from the screen after a lost game with the same start.
        ships = referee(seed, keys, at, CELLS, first, False)[1]
        order = [cell for ship in ships for cell in ship]
        for _ in range(seed % 25):
            order.insert(rng.randrange(len(order)), rng.choice(CELLS))
    return referee(seed, keys, at, order, first, bool(done))


def referee(seed, keys, at, order, first, by_hand, play=play):
    shots = {}
    for cell in order:
        keys = [*keys, *route(at, cell), FIRE]
        at = cell
        shots[len(keys)] = cell
    shown = play(seed, keys)
    end = next(i for i, rows in enumerate(shown) if "ИГPAЛ" in rows[15])
    mine = Side(fleet([c for c, v in board(shown[first], 0).items() if v == "#"]), True)
    foe = Side(fleet([c for c, v in board(shown[end], 1).items() if v in "#XЖ"]), False)
    for i in range(first + 1, end + 1):
        rows, cell = shown[i], shots.get(i)
        own = board(rows, 0)
        if cell and cell not in foe.hits | foe.water:
            if cell in foe.cells:
                foe.strike({cell})
            else:
                foe.water.add(cell)
                # The machine answers a miss. It repeats after hits and stops at a miss.
                before = mine.view()
                mine.strike({c for c in CELLS if own[c] in "XЖ" and before[c] == "#"})
                missed = {c for c in CELLS if own[c] == "." and c not in mine.water}
                assert len(missed) == bool(mine.afloat()), (seed, i, missed)
                assert not missed & mine.cells
                mine.water |= missed
            assert report(rows, 1) == (cell, word(foe, cell), foe.afloat()), (seed, i)
            if mine.hits | mine.water:
                target, result, afloat = report(rows, 0)
                assert result == word(mine, target), (seed, i)
                assert afloat == mine.afloat(), (seed, i)
                # The last reply is the miss, or the shot that ends the game.
                assert (result == "MИMO") == bool(afloat), (seed, i)
        assert own == mine.view(), (seed, i, "own board")
        want = foe.view()
        if not mine.afloat():
            # The machine shows the ships that you did not find.
            assert i == end
            want.update({c: "#" for c in foe.cells - foe.hits})
        assert board(rows, 1) == want, (seed, i, "enemy board")
    assert (not mine.afloat()) != (not foe.afloat())
    winner = "machine" if foe.afloat() else "player"
    assert ("ИCKPA" in shown[end][15]) == (winner == "machine")
    return Counter({winner: 1, "placed by hand": by_hand}), foe.ships


def screen(trace):
    text = screen_text(bytes.fromhex(trace[-1]))
    return [text[i : i + 64] for i in range(0, 1024, 64)]


def demo():
    trace = realtime.run(
        GAME["events"], GAME["durationMs"], contacts=GAME["contacts"], profile=True
    )
    keys = [row for row in trace if row.startswith("K ")]
    assert len(keys) == len(GAME["events"]) and all(k.endswith(" 1") for k in keys)
    assert any("CTOП" in row for row in screen(trace)), screen(trace)
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    print("\n".join(screen(trace)))
    return trace


def times(seed):
    rng = random.Random(seed)
    start = 5000 + seed * 137
    events, at = [(start, START), (start + 19000, START)], start + 39000
    for _ in range(14):
        for key in [*rng.choices(list(MOVES), k=3), FIRE]:
            events.append((at, key))
            at += 9000 if key == FIRE else 1200
    trace = realtime.run(events, at, contacts=contacts(GAME["lines"]), profile=True)
    polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
    names = ["Machine places its fleet", "Machine places yours"] + ["", "", "", "Shot and reply"] * 14
    result = []
    for (at, _), name in zip(events, names):
        i = next(i for i, poll in enumerate(polls) if poll > at)
        done = next(b for a, b in zip(polls[i - 1 :], polls[i:]) if b - a > 60)
        result.append((name or "Cursor step", done - at))
    return result


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    trace = demo()
    if target == "seabattle-test":
        cases = [
            (37 * i + 1, *case)
            for i in range(8)
            for case in (("rows", 0), ("random", 12), ("informed", 0), ("random", 45))
        ]
        with ThreadPoolExecutor(6) as pool:
            seen = sum((result for result, _ in pool.map(battle, cases)), Counter())
        for event in ("machine", "player", "placed by hand"):
            assert seen[event], f"no game had this: {event}"
        print(f"{len(cases)} battles follow the rules:", dict(seen))
    elif target == "seabattle-bench":
        with ThreadPoolExecutor(6) as pool:
            rows = [row for part in pool.map(times, range(8)) for row in part]
        for name in dict.fromkeys(name for name, _ in rows):
            spent = sorted(ms for other, ms in rows if other == name)
            print(f"{name}: median {spent[len(spent) // 2]:.0f} ms, longest {spent[-1]:.0f} ms")
    elif target == "seabattle-verify":
        realtime.circuit(trace, GAME["contacts"], OUT / "game")
        print("Circuit replay matched the sample session.")


if __name__ == "__main__":
    main(sys.argv[1])
