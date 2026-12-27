"""Try ideas for the FAST chess search in a C copy that counts Iskra time.

    python -m tools.chess_search check              rules and prices
    python -m tools.chess_search match 200 10 null=0 vs null=1
    python -m tools.chess_search rate 100 10 [NAME=N ...]

The numbers after `match` and `rate` are pairs of games and seconds a move.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import math
import os
from pathlib import Path
import subprocess
import tempfile

import chess
import chess.engine

from .chess_fast import Perft, wander
from .chess_games import openings
from .fast.profile import read_profile

PROGRAM = Path("build/chess/search")
WORKERS = max(1, (os.cpu_count() or 2) - 3)
SECOND = 10_000_000
# FAST procedures and the operations of the C copy that take place in them.
GROUPS = [
    (
        ("generate", "add_pawn", "castle"),
        ("node", "slot", "way", "step", "move", "pawn"),
    ),
    (("attacked", "exposed"), ("guard", "guardman", "guardline", "ray", "expose")),
    (("make",), ("make", "special")),
    (("unmake",), ("unmake", "special")),
]


def build():
    PROGRAM.parent.mkdir(parents=True, exist_ok=True)
    source = "cosim/chess_search.c"
    flags = "-std=c11 -O2 -Wall -Wextra -Werror".split()
    subprocess.run(["cc", *flags, source, "-o", PROGRAM], check=True)


def counts(boards):
    text = "".join(b.fen() + "\n" for b in boards)
    out = subprocess.run(
        [PROGRAM, "count"], input=text, capture_output=True, text=True, check=True
    ).stdout
    for row in out.splitlines():
        legal, *pairs = row.split()
        yield int(legal), {k: int(v) for k, v in (p.split("=") for p in pairs)}


def check(size=400, sample=80):
    import numpy as np

    boards = [wander(seed) for seed in range(size)]
    rows = list(counts(boards))
    for board, (legal, _) in zip(boards, rows):
        if legal != board.legal_moves.count():
            raise ValueError(f"{board.fen()}: {legal} moves")
    print(f"{size} positions have the right moves")
    program = Perft()

    def profile(board):
        with tempfile.NamedTemporaryFile("r") as f:
            program.run(board, 1, f.name)
            spent = {}
            for pc, n in read_profile(Path(f.name)).items():
                name = program.debug["pcs"][pc]["proc"]
                spent[name] = spent.get(name, 0) + n
            return spent

    with ThreadPoolExecutor(4) as pool:
        spent = list(pool.map(profile, boards[:sample]))
    for procs, names in GROUPS:
        a = np.array([[r[1][n] for n in names] for r in rows[:sample]], float)
        b = np.array([sum(p.get(n, 0) for n in procs) for p in spent], float)
        x, *_ = np.linalg.lstsq(a, b, rcond=None)
        error = np.abs(a @ x - b).sum() / b.sum()
        prices = ", ".join(f"{n} {v:.0f}" for n, v in zip(names, x))
        print(f"{'+'.join(procs)}: {prices}. Mean error {100 * error:.1f}%")


def elo(score):
    score = min(max(score, 0.002), 0.998)
    return -400 * math.log10(1 / score - 1)


def summary(won, drawn, lost):
    n = won + drawn + lost
    mean = (won + drawn / 2) / n
    error = math.sqrt(
        (won * (1 - mean) ** 2 + drawn * (0.5 - mean) ** 2 + lost * mean**2) / n**2
    )
    low, high = elo(mean - 2 * error), elo(mean + 2 * error)
    return f"+{won} ={drawn} -{lost}, {elo(mean):+.0f} [{low:+.0f}, {high:+.0f}]"


def match(pairs, seconds, options):
    """Both sides play in one process, so thousands of games are cheap."""
    share = math.ceil(pairs / WORKERS)

    def run(seed):
        args = [PROGRAM, "match", share, seed, int(seconds * SECOND), *options]
        out = subprocess.run(
            [str(a) for a in args], capture_output=True, text=True, check=True
        )
        return list(map(float, out.stdout.split()))

    with ThreadPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(run, range(1, WORKERS + 1)))
    total = [int(sum(r[i] for r in rows)) for i in range(3)]
    depth = [sum(r[i] for r in rows) / len(rows) for i in (3, 4)]
    return f"{summary(*total)} depth {depth[0]:.1f} v {depth[1]:.1f}"


def rate(pairs, seconds, options, level=1320, think=0.03):
    """Play Stockfish at a set rating, with python-chess as the referee."""

    def play(case):
        fen, white = case
        board = chess.Board(fen)
        ours = subprocess.Popen(
            [PROGRAM, "play", *options],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        engine = chess.engine.SimpleEngine.popen_uci("stockfish")
        engine.configure(
            {"UCI_LimitStrength": True, "UCI_Elo": level, "Threads": 1, "Hash": 1}
        )
        try:
            while not board.is_game_over(claim_draw=True) and board.ply() < 400:
                if board.turn == white:
                    moves = " ".join(m.uci() for m in board.move_stack)
                    ours.stdin.write(f"{int(seconds * SECOND)} {fen} | {moves}\n")
                    ours.stdin.flush()
                    move = chess.Move.from_uci(ours.stdout.readline().split()[0])
                    if move not in board.legal_moves:
                        raise ValueError(f"{board.fen()}: illegal {move}")
                else:
                    move = engine.play(board, chess.engine.Limit(time=think)).move
                board.push(move)
        finally:
            ours.kill()
            ours.communicate()
            engine.quit()
        winner = board.outcome(claim_draw=True)
        if not winner or winner.winner is None:
            return 1
        return 0 if winner.winner == white else 2

    cases = [(fen, white) for fen in openings(pairs) for white in (True, False)]
    with ThreadPoolExecutor(WORKERS) as pool:
        done = list(pool.map(play, cases))
    return f"v Stockfish {level}: " + summary(*(done.count(i) for i in range(3)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "match", "rate"])
    parser.add_argument("pairs", type=int, nargs="?", default=200)
    parser.add_argument("seconds", type=float, nargs="?", default=10)
    parser.add_argument("options", nargs="*")
    parser.add_argument("--level", type=int, default=1320)
    args = parser.parse_args()
    build()
    if args.action == "check":
        check()
    elif args.action == "match":
        print(match(args.pairs, args.seconds, args.options))
    else:
        print(rate(args.pairs, args.seconds, args.options, args.level))


if __name__ == "__main__":
    main()
