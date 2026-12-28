"""Build the opening book of examples/fast/chess/game.fast and read it back.

    python -m tools.chess_openings 2300     fill about 2300 bytes

There is one tree for each colour that the machine can play. On its own turns
the tree holds one move, or a few in the first turn for variety. On the other
turns it holds the likeliest moves, and the likeliest positions are expanded
first. Stockfish chooses both.

A node is one byte. Bits 0 to 5 give the place of the move in the list that the
move generator makes, bit 6 says that a list of answers follows, and bit 7 that
the list of this node goes on after them.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import heapq
import json
from pathlib import Path
import subprocess

import chess
import chess.engine

from .chess_book import likely
from .chess_search import PROGRAM, WORKERS, build
from .fast.syntax import parse

SOURCE = Path("examples/fast/chess/book.fast")
SAVED = Path("build/chess/openings.json")
FIRST = ("e2e4", "d2d4", "c2c4", "g1f3")
DEEPEST = 16  # half-moves


def lists(games):
    """The generated moves of each position, in the order of the program."""
    text = "".join(f"{chess.STARTING_FEN} | {' '.join(g)}\n" for g in games)
    out = subprocess.run(
        [PROGRAM, "list"], input=text, capture_output=True, text=True, check=True
    )
    return {g: row.split() for g, row in zip(games, out.stdout.splitlines())}


def own(engine, board):
    """The best move, or two of about the same worth in the first turn."""
    if board.ply() == 0:
        return list(FIRST)
    wide = 2 if board.ply() == 1 else 1
    found = engine.analyse(board, chess.engine.Limit(nodes=250000), multipv=wide)
    scores = [r["score"].pov(board.turn).score(mate_score=9000) for r in found]
    return [r["pv"][0].uci() for r, s in zip(found, scores) if s >= scores[0] - 12]


def grow(size, workers):
    """Return {moves so far: our moves}, a position for every two bytes."""
    engines = [chess.engine.SimpleEngine.popen_uci("stockfish") for _ in range(workers)]
    for engine in engines:
        engine.configure({"Threads": 1})

    def expand(engine, weight, game):
        board = chess.Board()
        for move in game:
            board.push_uci(move)
        ours, after = own(engine, board), []
        for move in ours:
            board.push_uci(move)
            for part, reply in likely(engine, board):
                after.append((weight * part / len(ours), (*game, move, reply.uci())))
            board.pop()
        return game, ours, after

    def lane(engine, work):
        return [expand(engine, *item) for item in work]

    # Half of the games are played with each colour.
    book, used = {}, 0
    heap = [(-1.0, ())]
    heap += [(-w, (m.uci(),)) for w, m in likely(engines[0], chess.Board())]
    heapq.heapify(heap)
    with ThreadPoolExecutor(workers) as pool:
        while heap and used < size:
            work = [heapq.heappop(heap) for _ in range(min(len(heap), 4 * workers))]
            work = [(-w, g) for w, g in work]
            rows = pool.map(lane, engines, [work[i::workers] for i in range(workers)])
            for game, ours, after in (row for part in rows for row in part):
                if used < size:
                    book[game] = ours
                    used += len(ours) + bool(game)
                    for weight, longer in after:
                        if len(longer) < DEEPEST:
                            heapq.heappush(heap, (-weight, longer))
    for engine in engines:
        engine.quit()
    return book


def encode(book):
    """Both trees as bytes, and where the tree of Black begins."""
    # It is the machine's turn after each game of the book.
    replies = {}
    for game in book:
        if game:
            replies.setdefault(game[:-1], []).append(game[-1])
    order = lists([*book, *replies])

    def nodes(game, moves, answers):
        out = bytearray()
        for i, move in enumerate(moves):
            place = order[game].index(move)
            if place > 63:
                raise ValueError(f"{game} {move} is too far down the list")
            after = (*game, move)
            more = nodes(after, answers.get(after, ()), other[id(answers)])
            out.append(place | 64 * bool(more) | 128 * (i + 1 < len(moves)))
            out += more
        return out

    other = {id(book): replies, id(replies): book}
    white = nodes((), book.get((), ()), replies)
    return white + nodes((), replies.get((), ()), book), len(white)


def decode(data, start, game=()):
    """One tree again, as {moves so far: next moves}."""
    book, todo = {}, [(start, game)]
    while todo:
        at, game = todo.pop()
        order = lists([game])[game]
        while True:
            node = data[at]
            move = order[node & 63]
            book.setdefault(game, []).append(move)
            if node & 64:
                todo.append((at + 1, (*game, move)))
            if not node & 128:
                break
            at = skip(data, at)
    return book


def skip(data, at):
    """The place after a node and all that follows it."""
    level = data[at] >> 6 & 1
    at += 1
    while level:
        level += (data[at] >> 6 & 1) - (not data[at] & 128)
        at += 1
    return at


def write(data, black):
    rows = [", ".join(map(str, data[i : i + 16])) for i in range(0, len(data), 16)]
    text = ",\n    ".join(rows)
    SOURCE.write_text(
        "// \u00a9 LLM, Danila Sukharev, 2026. Modern program."
        " https://github.com/ddanila/iskra-1256\n"
        "// Written by python3 -m tools.chess_openings, which explains it. Do not edit.\n"
        f"const black_book = {black}\ntable book = {text}\n"
    )


def read():
    """The bytes of the committed book and where the tree of Black begins."""
    declared = {d[1]: d for _, d in parse(SOURCE.read_text() + "proc main()\nend")[0]}
    return bytes(declared["book"][3]), declared["black_book"][4]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", type=int, help="bytes to fill")
    parser.add_argument("--saved", action="store_true", help="shorten the last book")
    args = parser.parse_args()
    build()
    if args.saved:
        book = {tuple(g): m for g, m in json.loads(SAVED.read_text())}
    else:
        book = grow(args.size, WORKERS)
        SAVED.parent.mkdir(parents=True, exist_ok=True)
        SAVED.write_text(json.dumps(list(book.items())) + "\n")
    # The likeliest positions come first, so a shorter book keeps those.
    used, short = 0, {}
    for game, ours in book.items():
        if game[:-2] and game[:-2] not in short:
            continue
        used += len(ours) + bool(game)
        if used > args.size:
            break
        short[game] = ours
    data, black = encode(short)
    write(data, black)
    print(f"{len(data)} bytes, {len(short)} positions, White until {black}")


if __name__ == "__main__":
    main()
