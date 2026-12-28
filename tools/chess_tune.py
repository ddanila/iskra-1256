"""Fit the values of the chessmen to positions that the search reaches.

    python -m tools.chess_tune label 12000      add a sample of judged positions
    python -m tools.chess_tune fit              write cosim/chess_values.h

The C copy plays itself and prints some of the quiet positions at the ends of
its lines, each with the position from which that search began. Stockfish
judges the first. The program prepares its values from the second, so the fit
must see both: pawns and kings that have moved since still count where they
stood. The fit looks for the numbers whose sum comes closest to the judgments,
starting from PeSTO and from no effect of distance. It then rounds them to
what the ROM can hold, the surest first, and lets the others adjust.

A lower error is a hint and not a proof. Keep the old program and play it:

    cp build/chess/search build/chess/before
    python -m tools.chess_tune fit
    python -m tools.chess_search duel 1500 10 build/chess/before
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess

import numpy as np

from .chess_search import PROGRAM, WORKERS, build

FOLDER = Path("build/chess")
LABELS = FOLDER / "labels.txt"
VALUES = Path("cosim/chess_values.h")
KINDS = "pnkbrq"
WEIGHT = dict(zip(KINDS, (0, 1, 0, 1, 2, 4), strict=True))
# Hundredths of a pawn that change the odds by a factor of e.
ODDS = 250
TEMPO = 3
SCALE = 0.026  # a unit of the values in the logarithm of the odds
# The kinds of man that care for each anchor: pawns and king of their own side,
# then of the other side. Leaving out the other blocks cost least.
CARE = ["pnkbrq", "pr", "nkbr", ""]
NEAR = [sum(1 << a for a in range(4) if k in CARE[a]) for k in KINDS]
BLOCK = {}
for kind in range(6):
    for anchor in range(4):
        if NEAR[kind] >> anchor & 1:
            BLOCK[kind, anchor] = 192 + 26 * len(BLOCK)
ROWS = 192 + 26 * len(BLOCK)  # passed pawns by row, then two for the kings
SIZE = ROWS + 8


def sample(games, positions, first):
    """Pairs of a quiet position and the one from which its search began."""

    def run(seed):
        share = str(games // WORKERS)
        out = subprocess.run(
            [PROGRAM, "sample", share, str(seed), f"nodes={positions}"],
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.splitlines()

    with ThreadPoolExecutor(WORKERS) as pool:
        found = {
            tuple(row.split("|"))
            for rows in pool.map(run, range(first, first + WORKERS))
            for row in rows
        }
    # The hunt for a bare king has its own values.
    return {
        leaf: root
        for leaf, root in sorted(found)
        if all(armed(f, upper) for f in (leaf, root) for upper in (True, False))
    }


def armed(fen, upper):
    return sum(c.isalpha() and c.isupper() == upper for c in fen.split()[0]) > 1


def label(fens, nodes):
    """Ask one Stockfish for each share of the positions."""

    def run(share):
        engine = subprocess.Popen(
            ["stockfish"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        )
        engine.stdin.write("setoption name Hash value 4\n")
        rows = []
        for fen in share:
            engine.stdin.write(f"position fen {fen}\ngo nodes {nodes}\n")
            engine.stdin.flush()
            score = None
            for line in engine.stdout:
                if line.startswith("bestmove"):
                    break
                if found := re.search(r" score (cp|mate) (-?\d+)", line):
                    score = int(found[2])
                    if found[1] == "mate":
                        score = 9999 if score > 0 else -9999
            if score is not None:
                rows.append(f"{score} {fen}\n")
        engine.stdin.write("quit\n")
        engine.stdin.flush()
        engine.wait()
        return rows

    with ThreadPoolExecutor(WORKERS) as pool:
        parts = pool.map(run, [fens[i::WORKERS] for i in range(WORKERS)])
        return [row for part in parts for row in part]


def men(fen, flip):
    """Kind, square with a8 as 0, and whether it belongs to the side to play."""
    at = 0
    for c in fen.split()[0]:
        if c.isdigit():
            at += int(c)
        elif c != "/":
            yield KINDS.index(c.lower()), at ^ flip, c.isupper() == (flip == 0)
            at += 1


def steps(a, b):
    return max(abs((a & 7) - (b & 7)), abs((a >> 3) - (b >> 3)))


def passed(root, leaf, row):
    """Count the pawns on the way of a passed pawn, and how near the kings are."""
    for own, turn, sign in ((True, 0, 1), (False, 56, -1)):
        seen = [(k, s ^ turn, side == own) for k, s, side in root]
        rivals = [s for k, s, mine in seen if k == 0 and not mine]
        kings = [
            next(s for k, s, m in seen if k == 2 and m == w) for w in (False, True)
        ]
        begin = {}
        for k, s, mine in seen:
            if k == 0 and mine:
                near = [r for r in rivals if abs((r & 7) - (s & 7)) < 2]
                if all(r >> 3 >= s >> 3 for r in near):
                    begin[s & 7] = max(begin.get(s & 7, 0), s >> 3)
        for k, s, side in leaf:
            s ^= turn
            if k == 0 and side == own and s >> 3 <= begin.get(s & 7, 0):
                far = 6 - (s >> 3)
                row[far] += sign
                for i in (0, 1):
                    if far >= 2:
                        row[6 + i] += sign * (far - 1) * steps(s - 8, kings[i])


def load():
    """Count how often each number of the program enters each position."""
    lines = LABELS.read_text().splitlines()
    np.random.default_rng(1256).shuffle(lines)
    n = len(lines)
    score = np.zeros(n)
    early = np.zeros(n, np.float32)
    count = np.zeros((n, SIZE), np.int8)
    kind = np.full((2, n, 32), -1, np.int16)
    square = np.zeros((2, n, 32), np.int16)
    own = np.zeros((2, n, 32), bool)
    for i, line in enumerate(lines):
        number, fens = line.split(" ", 1)
        score[i] = int(number)
        leaf, root = fens.split("|")
        flip = 56 if leaf.split()[1] == "b" else 0
        both = [list(men(f, flip)) for f in (leaf, root)]
        phase = min(24, sum(WEIGHT[KINDS[k]] for k, _, _ in both[1]))
        early[i] = (phase - phase // 3) / 16
        for j, part in enumerate(both):
            m = len(part)
            kind[j, i, :m], square[j, i, :m], own[j, i, :m] = zip(*part, strict=True)
        passed(both[1], both[0], count[i, ROWS:])
    every = np.arange(n)

    def add(where, index, sign):
        np.add.at(count, (every[where], index[where]), sign[where])

    for a in range(32):
        k, mine = kind[0, :, a], own[0, :, a]
        s = np.where(mine, square[0, :, a], square[0, :, a] ^ 56)
        sign = np.where(mine, 1, -1).astype(np.int8)
        file = np.minimum(s & 7, 7 - (s & 7))
        add(k >= 0, k * 32 + (s >> 3) * 4 + file, sign)
        for b in range(32):
            t = np.where(mine, square[1, :, b], square[1, :, b] ^ 56)
            up, across = (s >> 3) - (t >> 3), np.abs((s & 7) - (t & 7))
            for (man, anchor), block in BLOCK.items():
                here = (k == man) & (kind[1, :, b] == (2 if anchor & 1 else 0))
                here &= (mine == own[1, :, b]) == (anchor < 2)
                if not here.any():
                    continue
                add(here, block + 3 + np.clip(up, -3, 3), sign)
                add(here, block + 7 + np.minimum(across, 3), sign)
                near = here & (np.abs(up) < 3) & (across < 3)
                add(near, block + 11 + (up + 2) * 3 + across, sign)
    target = 1 / (1 + np.exp(-np.clip(score, -3000, 3000) / ODDS))
    return count, early, target


def start():
    """PeSTO in bytes, with both halves of the board alike."""
    text = subprocess.run(
        [PROGRAM, "pesto"], capture_output=True, text=True, check=True
    ).stdout
    squares = np.array(text.split(), float).reshape(2, 48, 2, 4)
    values = np.zeros((2, SIZE))
    values[:, :192] = (squares[:, :, 0] + squares[:, :, 1, ::-1]).reshape(2, 192) / 2
    return values.ravel()


def parts(count, early):
    for i in range(0, len(count), 20_000):
        some, share = count[i : i + 20_000].astype(np.float32), early[i : i + 20_000]
        yield i, np.hstack([some * share[:, None], some * (1 - share)[:, None]])


def chance(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def loss(count, early, target, values):
    total = 0
    for i, x in parts(count, early):
        gap = chance(SCALE * (x @ values + TEMPO)) - target[i : i + len(x)]
        total += float(gap @ gap)
    return total / len(count)


def grain():
    """The step of each number in units, and which of them have only 4 bits."""
    size = np.ones(SIZE)
    for block in BLOCK.values():
        size[block : block + 11] = 0.25
        size[block + 11 : block + 26] = 0.5
    size[ROWS : ROWS + 6] = 2
    size[ROWS + 6 :] = 0.5
    return np.tile(size, 2), np.tile(np.arange(SIZE) >= 192, 2)


def holds(pull):
    """How strongly each number is held near its start, and pairs together.

    A queen that loses a little by every pawn, wherever it stands, looks like a
    cheaper queen, and what the rows add the files can take away. So numbers that
    cover many distances are held harder, and the rows and the files of a block
    must each come to about zero. Otherwise the sums overflow a byte.
    """
    size = np.ones(SIZE)
    size[:192] = 2
    level = np.zeros((SIZE, SIZE))
    for block in BLOCK.values():
        size[block : block + 7] = [40, 8, 8, 8, 8, 8, 40]
        size[block + 7 : block + 11] = [15, 15, 15, 75]
        level[block : block + 7, block : block + 7] = 100
        level[block + 7 : block + 11, block + 7 : block + 11] = 100
    return pull * np.kron(np.eye(2), np.diag(size) + level)


def fit(count, early, target, old, pull, rounds=4):
    """Newton's method, then rounding. The pull holds rare cases near the start."""
    values = old.copy()
    hold = len(count) * holds(pull)
    for _ in range(rounds):
        slope, curve = np.zeros(len(old)), np.zeros((len(old),) * 2)
        for i, x in parts(count, early):
            p = chance(SCALE * (x @ values + TEMPO))
            bend = (SCALE * p * (1 - p)).astype(np.float32)
            slope += x.T @ (bend * (p - target[i : i + len(x)]))
            heavy = x * bend[:, None]
            curve += heavy.T @ heavy
        curve += hold
        slope += hold @ (values - old)
        goal = curve @ values - slope
        values = np.linalg.solve(curve, goal)
    size, small = grain()
    free = np.ones(len(old), bool)

    def rounded(v):
        steps = np.rint(v / size)
        return np.where(small, np.clip(steps, -8, 7), steps) * size

    while free.any():
        gap = np.abs(rounded(values) - values) / size
        # Numbers beyond 4 bits go first, so that others can make up for them.
        gap[small & (np.abs(values) >= 7.5 * size)] = -1
        gap[~free] = np.inf
        some = np.argsort(gap)[: min(free.sum(), max(20, free.sum() // 10))]
        values[some] = rounded(values)[some]
        free[some] = False
        if free.any():
            rest = goal[free] - curve[np.ix_(free, ~free)] @ values[~free]
            values[free] = np.linalg.solve(curve[np.ix_(free, free)], rest)
    return values


def write(values):
    size, _ = grain()
    whole = np.rint(values / size).astype(int).reshape(2, SIZE)
    squares = whole[:, :192].copy()
    # No pawn stands on the first or last row.
    squares[:, :4] = squares[:, 28:32] = 20
    if squares.min() < 1 or squares.max() > 254:
        raise ValueError("a value does not fit a byte")
    digits = (whole[0] + 8) + 16 * (whole[1] + 8)
    tables = {
        "squares": squares.ravel(),
        "anchors": NEAR,
        "relative": digits[192:ROWS],
        "passed_row": digits[ROWS : ROWS + 6],
        "passed_king": digits[ROWS + 6 :],
    }
    text = "/* Written by python3 -m tools.chess_tune fit. Do not edit. */\n"
    for name, row in tables.items():
        lines = [", ".join(map(str, row[i : i + 16])) for i in range(0, len(row), 16)]
        text += f"static const unsigned char {name}[{len(row)}] = {{\n    "
        text += ",\n    ".join(lines) + "};\n"
    VALUES.write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["label", "fit"])
    parser.add_argument("games", type=int, nargs="?", default=12000)
    parser.add_argument("--nodes", type=int, default=2000, help="for Stockfish")
    parser.add_argument("--pull", type=float, default=3e-8)
    args = parser.parse_args()
    build()
    if args.action == "label":
        # Short and long searches leave different pawns behind.
        pairs = sample(args.games * 3 // 4, 1280, 1)
        pairs |= sample(args.games // 4, 5120, 1 + WORKERS)
        with LABELS.open("a") as out:
            for row in label(sorted(pairs), args.nodes):
                score, leaf = row.rstrip("\n").split(" ", 1)
                out.write(f"{score} {leaf}|{pairs[leaf]}\n")
        print(f"{len(pairs)} positions")
        return
    count, early, target = load()
    cut = len(count) // 10
    old = start()
    values = fit(count[cut:], early[cut:], target[cut:], old, args.pull)
    held = count[:cut], early[:cut], target[:cut]
    write(values)
    print(
        f"error on unseen positions {loss(*held, old):.5f}, then {loss(*held, values):.5f}"
    )


if __name__ == "__main__":
    main()
