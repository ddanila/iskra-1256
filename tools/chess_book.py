"""Build the large opening book of software/chess.txt and read it back.

The book is a tree. At each of our turns it holds one reply, chosen by
Stockfish. The other side may play any reasonable move, and the likeliest
positions are expanded first. The 36 typed lines take precedence, so the tree
grows from the positions that they lead to.

An entry is five bytes: three from a hash of the digits typed so far, then the
two squares of the reply. A fourth hash picks the П routine that holds it.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import heapq
import json
import math
from pathlib import Path
import re
import time

import chess
import chess.engine

from .credits import listing

LISTING = Path("software/chess.txt")
SAVED = Path("build/chess/book.json")
PARTS = 26
PLIES = 12
ENTRIES, LINE = 50, 10  # entries in a string of 250 bytes and in a statement
HASH = ((11, 151), (13, 149), (7, 139))


def digits(move):
    return "".join(
        f"{chess.square_file(q) + 1}{chess.square_rank(q) + 1}"
        for q in (move.from_square, move.to_square)
    )


def squares(text):
    file, rank, to_file, to_rank = (int(c) - 1 for c in text)
    return chess.Move(chess.square(file, rank), chess.square(to_file, to_rank))


def key(text):
    part, keys = 0, [0] * len(HASH)
    for c in text:
        part = (part * 9 + int(c)) % PARTS
        keys = [(k * by + int(c)) % mod for k, (by, mod) in zip(keys, HASH)]
    return part, *(k + 100 for k in keys)


def routines(lines):
    """The numbers of the routines that hold the parts of the book."""
    table = next(line for line in lines[lines.index("#П27") :] if line.startswith("#HEX("))
    return list(bytes.fromhex(table[5 : table.index(")")]))


def body(lines, number):
    first = lines.index(f"#П{number}") + 1
    last = first
    while lines[last].startswith("#HEX("):
        last += 1
    return first, last


def read(lines):
    """All entries as {key: typed digits of the reply}."""
    book = {}
    for part, number in enumerate(routines(lines)):
        for line in lines[slice(*body(lines, number))]:
            data = bytes.fromhex(line[5 : line.index(")")])
            for i in range(0, len(data), 5):
                *keys, start, stop = data[i : i + 5]
                move = "".join(f"{q % 10}{q // 10}" for q in (start, stop))
                book[(part, *keys)] = move
    return book


def typed(lines):
    """The 36 short lines: the replies known after each sequence of digits."""
    known = {}
    for line in lines:
        if found := re.fullmatch(r'#"(\d{40})"=>STR\(СА4\d,\d+,40\)', line):
            for i in range(0, 40, 4):
                known.setdefault(found[1][:i], set()).add(found[1][i : i + 4])
    return known


def write(lines, tree, count):
    parts, seen = [b""] * PARTS, set()
    for text, move in list(tree.items())[:count]:
        part, *keys = key(text)
        if (part, *keys) in seen or len(parts[part]) == 5 * ENTRIES * 5:
            continue
        seen.add((part, *keys))
        a, b, c, d = map(int, move)
        parts[part] += bytes([*keys, 10 * b + a, 10 * d + c])
    for number, data in zip(routines(lines), parts):
        rows = []
        for i in range(0, len(data) // 5, LINE):
            chunk = data[5 * i : 5 * (i + LINE)]
            at = f"СА{8 + i // ENTRIES:02},{5 * (i % ENTRIES) + 1},{len(chunk)}"
            rows.append(f"#HEX({chunk.hex().upper()})=>STR({at})")
        first, last = body(lines, number)
        lines[first:last] = rows
    return len(seen)


def likely(engine, board):
    """Replies weighted by how little they give away, dropping the unlikely."""
    found = engine.analyse(board, chess.engine.Limit(nodes=25000), multipv=24)
    scores = [(r["score"].pov(board.turn).score(mate_score=2000), r["pv"][0]) for r in found]
    best = scores[0][0]
    weights = [(math.exp((score - best) / 70), move) for score, move in scores]
    total = sum(w for w, _ in weights)
    return [(w / total, move) for w, move in weights if w / total > 0.004 and not move.promotion]


def grow(known, count, minutes, workers):
    end = time.monotonic() + 60 * minutes
    engines = [chess.engine.SimpleEngine.popen_uci("stockfish") for _ in range(workers)]

    def expand(engine, weight, text):
        board = chess.Board()
        for i in range(0, len(text), 4):
            board.push(squares(text[i : i + 4]))
        if board.is_game_over():
            return None
        if text in known:
            ours, entry = [squares(m) for m in sorted(known[text])], None
        else:
            ours = [engine.play(board, chess.engine.Limit(nodes=60000)).move]
            if ours[0].promotion:
                return None
            entry = digits(ours[0])
        after = []
        for move in ours:
            board.push(move)
            if not board.is_game_over():
                for part, reply in likely(engine, board):
                    after.append((weight * part / len(ours), text + digits(move) + digits(reply)))
            board.pop()
        return text, entry, after

    def lane(engine, work):
        return [expand(engine, *item) for item in work]

    tree = {}
    heap = [(-1.0, "")] + [(-w, digits(m)) for w, m in likely(engines[0], chess.Board())]
    heapq.heapify(heap)
    with ThreadPoolExecutor(workers) as pool:
        while heap and len(tree) < count and time.monotonic() < end:
            work = []
            while heap and len(work) < 4 * workers:
                weight, text = heapq.heappop(heap)
                if len(text) < 4 * PLIES:
                    work.append((-weight, text))
            for part in pool.map(lane, engines, [work[i::workers] for i in range(workers)]):
                for text, entry, after in filter(None, part):
                    if entry:
                        tree[text] = entry
                    for weight, longer in after:
                        heapq.heappush(heap, (-weight, longer))
    for engine in engines:
        engine.quit()
    return tree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", type=int, help="entries to keep")
    parser.add_argument("--minutes", type=float, default=5)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    lines = listing(LISTING).splitlines()
    tree = grow(typed(lines), args.count, args.minutes, args.workers)
    SAVED.parent.mkdir(parents=True, exist_ok=True)
    SAVED.write_text(json.dumps(tree) + "\n")
    print(write(lines, tree, args.count), "entries in", LISTING)
    LISTING.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
