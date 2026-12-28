"""Fit the values of the chessmen to positions that the search reaches.

    python -m tools.chess_tune label 40000      sample games, ask Stockfish
    python -m tools.chess_tune fit              write build/chess/values.txt
    python -m tools.chess_tune keep             use them from now on

The C copy plays itself and prints some of the quiet positions at the ends of
its lines. Stockfish judges each one. The fit then looks for the values whose
sum comes closest to those judgments, starting from PeSTO. Try the result with

    CHESS_VALUES=build/chess/values.txt python -m tools.chess_search \\
        match 4000 10 vs values=0

PeSTO already fits well, so weak evidence should not move a value far. With
a pull of 30 the new values lost to it, with 1000 they won.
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
VALUES = FOLDER / "values.txt"
KEPT = Path("cosim/chess_values.h")
KINDS = "pnkbrq"
WEIGHT = dict(zip(KINDS, (0, 1, 0, 1, 2, 4), strict=True))
# Hundredths of a pawn that change the odds by a factor of e.
ODDS = 250
TEMPO = 3


def sample(games, positions):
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
        found = {f for rows in pool.map(run, range(1, WORKERS + 1)) for f in rows}
    # The hunt for a bare king has its own values.
    return sorted(f for f in found if all(bare(f, own) for own in (True, False)))


def bare(fen, upper):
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


def features(fen):
    """Where each man counts in the 768 values, and by how much."""
    field, side = fen.split()[:2]
    men, phase, at = [], 0, 0
    for c in field:
        if c.isdigit():
            at += int(c)
        elif c != "/":
            kind = c.lower()
            phase += WEIGHT[kind]
            white = c.isupper()
            men.append(
                (
                    KINDS.index(kind) * 64 + (at if white else at ^ 56),
                    white == (side == "w"),
                )
            )
            at += 1
    phase = min(phase, 24)
    early = (phase - phase // 3) / 16
    row = np.zeros(768, np.float32)
    for index, own in men:
        sign = 1 if own else -1
        row[index] += sign * early
        row[384 + index] += sign * (1 - early)
    return row


def start():
    """PeSTO in bytes, in the order pawn, knight, king, bishop, rook, queen."""
    text = subprocess.run(
        [PROGRAM, "tables", "values=0"], capture_output=True, text=True, check=True
    ).stdout
    parts = re.findall(r"table (?:early|late)_\w+ = ([\d,\s]+)", text)
    return np.array([int(n) for p in parts for n in p.split(",")], float)


def load():
    scores, rows = [], []
    for line in LABELS.read_text().splitlines():
        score, fen = line.split(" ", 1)
        scores.append(int(score))
        rows.append(features(fen))
    target = 1 / (1 + np.exp(-np.clip(np.array(scores, float), -3000, 3000) / ODDS))
    return np.array(rows, np.float32), target


def chance(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def loss(x, y, values, scale):
    p = chance(scale * (x @ values + TEMPO))
    return float(np.mean((p - y) ** 2))


def best_scale(x, y, values):
    return min((loss(x, y, values, k / 1000), k / 1000) for k in range(5, 80))[1]


def fit(x, y, old, pull, rounds=6):
    """Newton's method. The pull keeps rarely seen squares near the old values."""
    scale = best_scale(x, y, old)
    values = old.copy()
    for _ in range(rounds):
        slope = np.full(768, 0.0)
        curve = np.zeros((768, 768))
        for i in range(0, len(x), 50_000):
            part, want = x[i : i + 50_000], y[i : i + 50_000]
            p = chance(scale * (part @ values + TEMPO))
            slope += scale * (part.T @ (p - want))
            heavy = part * (scale**2 * p * (1 - p))[:, None]
            curve += heavy.astype(np.float32).T @ part
        slope += pull * scale**2 * (values - old)
        curve += pull * scale**2 * np.eye(768)
        values -= np.linalg.solve(curve, slope)
    return values, scale


def as_bytes(values, top=250):
    """Move the kings to the middle of a byte and let the best queen fit one."""
    values = values.copy()
    for end in (0, 384):
        king = slice(end + 128, end + 192)
        values[king] += 180 - values[king].mean()
    men = np.r_[0:128, 192:512, 576:768]
    size = top / values[men].max()
    values *= size
    for end in (0, 384):
        king = slice(end + 128, end + 192)
        values[king] += 180 - values[king].mean()
        for edge in (end, end + 56):
            values[edge : edge + 8] = values[end + 8 : end + 56].mean()
    return np.clip(np.rint(values), 1, 255).astype(int), size


def keep():
    numbers = VALUES.read_text().split()
    rows = [", ".join(numbers[i : i + 16]) for i in range(0, 768, 16)]
    KEPT.write_text(
        "/* Written by python3 -m tools.chess_tune keep. Do not edit. The values of\n"
        " * pawn, knight, king, bishop, rook and queen, a8 first, early in the game\n"
        " * and then late. They were fitted beginning with PeSTO. */\n"
        "static const unsigned char tuned[768] = {\n    "
        + ",\n    ".join(rows)
        + "};\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["label", "fit", "keep"])
    parser.add_argument("games", type=int, nargs="?", default=40000)
    parser.add_argument("--nodes", type=int, default=2000, help="for Stockfish")
    parser.add_argument("--pull", type=float, default=1000)
    args = parser.parse_args()
    if args.action == "keep":
        keep()
        return
    build()
    if args.action == "label":
        fens = sample(args.games, 1190)
        LABELS.write_text("".join(label(fens, args.nodes)))
        print(f"{len(fens)} positions")
        return
    x, y = load()
    mix = np.random.default_rng(1256).permutation(len(x))
    held, seen = mix[: len(x) // 10], mix[len(x) // 10 :]
    old = start()
    values, scale = fit(x[seen], y[seen], old, args.pull)
    new, size = as_bytes(values)
    VALUES.write_text("\n".join(map(str, new)) + "\n")
    before = loss(x[held], y[held], old, scale)
    after = loss(x[held], y[held], new, scale / size)
    print(f"error on unseen positions {before:.5f}, then {after:.5f}")


if __name__ == "__main__":
    main()
