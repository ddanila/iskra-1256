"""Try ideas for the FAST chess search in its C copy.

    python -m tools.chess_search agree 40          FAST and C choose alike
    python -m tools.chess_search match 200 10 killer=0 vs killer=1
    python -m tools.chess_search rate 100 10 [NAME=N ...]
    python -m tools.chess_search duel 500 10 OTHER [NAME=N ... vs NAME=N ...]
    python -m tools.chess_search tables            write values.fast

A duel is a match against another build of the C copy, such as that of an
earlier commit.

The numbers after match and rate are pairs of games and seconds a move. The C
copy counts positions instead of time, at the average speed of the Iskra.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import math
import os
from pathlib import Path
import random
import subprocess

import chess
import chess.engine

from .chess_fast import Reply, wander
from .chess_games import openings

PROGRAM = Path("build/chess/search")
WORKERS = max(1, (os.cpu_count() or 2) - 3)
SECOND = 10_000_000
# Positions a second, as agree reports for 1200 positions a move.
SPEED = 119


def build():
    PROGRAM.parent.mkdir(parents=True, exist_ok=True)
    source = "cosim/chess_search.c"
    flags = "-std=c11 -O2 -Wall -Wextra -Werror".split()
    subprocess.run(["cc", *flags, source, "-o", PROGRAM], check=True)


def counts(boards):
    """The number of legal moves in each position."""
    text = "".join(b.fen() + "\n" for b in boards)
    out = subprocess.run(
        [PROGRAM, "count"], input=text, capture_output=True, text=True, check=True
    ).stdout
    return list(map(int, out.split()))


def agree(size=40, positions=300, jobs=6):
    """Require the same move, value, depth and work from FAST and the C copy."""
    program = Reply()
    boards = [b for b in map(wander, range(size)) if any(b.legal_moves)]
    text = "".join(f"{b.fen()} |\n" for b in boards)
    out = subprocess.run(
        [PROGRAM, "play", f"nodes={positions}"],
        input=text,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    with ThreadPoolExecutor(jobs) as pool:
        rows = list(pool.map(lambda b: program.run(b, positions), boards))
    ticks = 0
    for board, want, got in zip(boards, out.splitlines(), rows, strict=True):
        found = [got[k] for k in ("move", "root_value", "level", "visited")]
        if list(map(str, found)) != want.split()[:4]:
            raise ValueError(f"{board.fen()}: FAST {found}, C {want}")
        ticks += got["ticks"]
    total = sum(r["visited"] for r in rows)
    return len(boards), total * SECOND / ticks, program.rom


def table_use(boards, positions):
    """How many values the table of positions gave, and how many were wrong."""
    text = "".join(f"{b.fen()} |\n" for b in boards)
    command = [PROGRAM, "play", f"nodes={positions}"]
    out = subprocess.run(
        command, input=text, capture_output=True, text=True, check=True
    )
    given, mistaken = map(int, out.stdout.split()[-2:])
    return given, mistaken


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


def match(pairs, seconds, options, seed=1):
    """Both sides play in one process, so thousands of games are cheap."""
    share = math.ceil(pairs / WORKERS)

    def run(seed):
        nodes = f"time={int(seconds * 1000)}"
        sides = [nodes, *options]
        if "vs" in sides:
            sides.insert(sides.index("vs") + 1, nodes)
        else:
            sides += ["vs", nodes]
        args = [PROGRAM, "match", share, seed, *sides]
        out = subprocess.run(
            [str(a) for a in args], capture_output=True, text=True, check=True
        )
        return list(map(float, out.stdout.split()))

    with ThreadPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(run, range(seed, seed + WORKERS)))
    total = [int(sum(r[i] for r in rows)) for i in range(3)]
    depth = [sum(r[i] for r in rows) / len(rows) for i in (3, 4)]
    return f"{summary(*total)} depth {depth[0]:.1f} v {depth[1]:.1f}"


def duel(pairs, seconds, other, options=(), seed=0):
    """Play another build of the C copy, with python-chess as the referee."""
    options = list(options)
    cut = options.index("vs") if "vs" in options else len(options)
    limit = f"time={int(seconds * 1000)}"
    commands = (
        [PROGRAM, "play", limit, *options[:cut]],
        [other, "play", limit, *options[cut + 1 :]],
    )

    def play(share):
        sides = [
            subprocess.Popen(
                c, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
            )
            for c in commands
        ]
        scores = []
        for fen in share:
            for white in (True, False):
                board, moves = chess.Board(fen), ""
                while not finished(board) and board.ply() < 400:
                    side = sides[board.turn != white]
                    side.stdin.write(f"{fen} | {moves}\n")
                    side.stdin.flush()
                    move = side.stdout.readline().split()[0]
                    board.push_uci(move)
                    moves += move + " "
                end = board.outcome()
                won = end.winner if end else None
                scores.append(1 if won is None else 0 if won == white else 2)
        for side in sides:
            side.communicate()
        return scores

    fens = openings(seed + pairs)[seed:]
    with ThreadPoolExecutor(WORKERS) as pool:
        done = [
            x
            for part in pool.map(play, [fens[i::WORKERS] for i in range(WORKERS)])
            for x in part
        ]
    return summary(*(done.count(i) for i in range(3)))


def finished(board):
    """The game has ended by the rules that the programs announce.

    python-chess can also claim a draw as soon as a repetition is possible.
    That would end many games that a side could still win.
    """
    return board.is_game_over() or board.is_repetition(3) or board.halfmove_clock >= 100


def opening_book():
    """The moves of the program in the book of the ROM, by the moves so far."""
    from .chess_openings import decode, read

    data, black = read()
    return [decode(data, start) for start in (black, 0)]


def rate(pairs, seconds, options, level=1320, think=0.03, book=False):
    """Play Stockfish at a set rating, with python-chess as the referee.

    With the book all games begin from the usual start. Give 0 seconds and
    nodes=N to play like a level of the ROM.
    """
    books = opening_book() if book else None

    def play(case):
        fen, white = case
        board = chess.Board(fen)
        ours = subprocess.Popen(
            [PROGRAM, "play", f"time={int(seconds * 1000)}", *options],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        engine = chess.engine.SimpleEngine.popen_uci("stockfish")
        engine.configure(
            {"UCI_LimitStrength": True, "UCI_Elo": level, "Threads": 1, "Hash": 1}
        )
        try:
            while not finished(board) and board.ply() < 400:
                played = tuple(m.uci() for m in board.move_stack)
                known = books[white].get(played) if books else None
                if board.turn == white and known:
                    move = chess.Move.from_uci(random.choice(known))
                elif board.turn == white:
                    moves = " ".join(played)
                    ours.stdin.write(f"{fen} | {moves}\n")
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
        winner = board.outcome()
        if not winner or winner.winner is None:
            return 1
        return 0 if winner.winner == white else 2

    fens = [chess.STARTING_FEN] * pairs if book else openings(pairs)
    cases = [(fen, white) for fen in fens for white in (True, False)]
    with ThreadPoolExecutor(WORKERS) as pool:
        done = list(pool.map(play, cases))
    return f"v Stockfish {level}: " + summary(*(done.count(i) for i in range(3)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["agree", "duel", "match", "rate", "tables"])
    parser.add_argument("pairs", type=int, nargs="?", default=200)
    parser.add_argument("seconds", type=float, nargs="?", default=10)
    parser.add_argument("options", nargs="*")
    parser.add_argument("--level", type=int, default=1320)
    parser.add_argument("--book", action="store_true", help="rate from the usual start")
    parser.add_argument("--seed", type=int, default=1, help="other games for match")
    args = parser.parse_args()
    build()
    if args.action == "tables":
        with open("examples/fast/chess/values.fast", "w") as f:
            subprocess.run([PROGRAM, "tables"], stdout=f, check=True)
    elif args.action == "agree":
        count, speed, rom = agree(args.pairs)
        print(f"{count} positions agree, {speed:.0f} searched a second, ROM {rom}")
    elif args.action == "match":
        print(match(args.pairs, args.seconds, args.options, args.seed))
    elif args.action == "duel":
        other, *options = args.options
        print(duel(args.pairs, args.seconds, other, options, args.seed))
    else:
        print(rate(args.pairs, args.seconds, args.options, args.level, book=args.book))


if __name__ == "__main__":
    main()
