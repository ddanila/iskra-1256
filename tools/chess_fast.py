"""Check and time the FAST chess moves against python-chess.

python -m tools.chess_fast            compare many positions and report
python -m tools.chess_fast --fen FEN --depth 3
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import random
from pathlib import Path

import chess

from tools.fast.profile import read_profile, report
from tools.fast.projects import build, read_files
from tools.fast.runtime import execute

ROOT = Path("examples/fast/chess")
KINDS = {
    chess.PAWN: 1,
    chess.KNIGHT: 2,
    chess.KING: 3,
    chess.BISHOP: 4,
    chess.ROOK: 5,
    chess.QUEEN: 6,
}
# Positions known for finding faults in move generators, with a depth each.
POSITIONS = {
    "start": (chess.STARTING_FEN, 3),
    "many captures": (
        "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
        2,
    ),
    "pins and en passant": ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 3),
    "promotions": (
        "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
        3,
    ),
    "discovered checks": (
        "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
        2,
    ),
    # The white king is a knight's step from the black one, which is no check.
    "kings": ("8/3k4/1K1P4/p2P4/Pp1p4/7p/8/8 b - - 0 1", 3),
    "middle game": (
        "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
        2,
    ),
}


def square(sq):
    return 0x24 + 16 * chess.square_rank(sq) + chess.square_file(sq)


def load(board, ram, places):
    """Write a position the way the FAST program keeps it."""

    def put(name, offset, value):
        kind, cells = places[name]
        if kind == "array":
            ram[256 * cells[0] + offset] = value
        else:
            raise ValueError(name)

    for sq in range(256):
        real = 2 <= sq >> 4 <= 9 and 4 <= sq & 15 <= 11
        put("board", sq, 0 if real else 0x10)
    for color in chess.COLORS:
        base = 0x40 if color else 0xC0
        rank = 0 if color else 56
        slots = {board.king(color): 0}
        for slot, corner in ((2, chess.A1), (3, chess.H1)):
            home = corner + rank
            right = bool(board.castling_rights & chess.BB_SQUARES[home])
            put("pieces", base + 32 + slot, int(not right))
            if right:
                slots[home] = slot
        if not any(s in slots for s in (chess.A1 + rank, chess.H1 + rank)):
            put("pieces", base + 32, 1)
        free = (n for n in range(1, 16) if n not in slots.values())
        # From a8, as the C copy does, since the order decides between equals.
        men = board.piece_map().items()
        for sq, man in sorted(men, key=lambda m: m[0] ^ 56):
            if man.color == color:
                slot = slots.get(sq) if sq in slots else next(free)
                put("board", square(sq), base + slot)
                put("pieces", base + slot, square(sq))
                put("pieces", base + 16 + slot, KINDS[man.piece_type])
    white = board.turn
    ep = board.ep_square
    return dict(
        mine=0x40 if white else 0xC0,
        bias=0 if white else 0x40,
        ahead=16 if white else 240,
        home=0x30 if white else 0x80,
        far=0x90 if white else 0x20,
        passed=square(ep) if ep is not None else 0,
    )


class Program:
    """A FAST program that starts from a position in RAM."""

    name = ""
    args = []

    def __init__(self, opt=2):
        self.files = read_files([ROOT / self.name])
        spec = dict(entry=self.name, files=self.files, args=self.args, opt=opt)
        self.image = build(spec)
        self.debug = self.image["debug"]
        self.places = self.debug["frames"]["main"]["variables"]

    @property
    def rom(self):
        return sum(map(bool, self.image["kind"]))

    def execute(self, board, args, profile=None):
        d = self.debug
        ram = bytearray(4096)
        for name, value in load(board, ram, self.places).items():
            ram[d["ram"][self.places[name][1][0]]] = value
        for (_, cells), value in zip(d["frames"]["main"]["args"], args, strict=True):
            for i, cell in enumerate(cells):
                ram[d["ram"][cell]] = value >> 8 * i & 255
        stats, after, _ = execute(
            self.image["bytes"],
            self.image["kind"],
            ram,
            0,
            d["done"],
            d["trap"],
            bounds=d.get("rangeTrap"),
            profile=profile,
        )
        return stats, after

    def read(self, ram, name, cells=None):
        cells = cells or self.places[name][1]
        value = bytes(ram[self.debug["ram"][c]] for c in cells)
        signed = bool(name) and self.places[name][0] == "integer"
        return int.from_bytes(value, "little", signed=signed)


class Perft(Program):
    name = "perft.fast"
    args = [1]

    def run(self, board, depth, profile=None):
        stats, ram = self.execute(board, [depth], profile)
        cells = self.debug["frames"]["main"]["result"]
        stats["count"] = self.read(ram, "", cells)
        return stats


class Reply(Program):
    """The search. It answers like the C copy in cosim/chess_search.c."""

    name = "reply.fast"
    args = [1000, 600]

    def run(self, board, positions, profile=None):
        stats, ram = self.execute(board, [positions, positions * 60 // 100], profile)
        for name in ("root_value", "level", "visited"):
            stats[name] = self.read(ram, name)
        man, to = self.read(ram, "root_man"), self.read(ram, "root_to")
        stats["move"] = None
        if man:
            pieces = 256 * self.places["pieces"][1][0]
            at = [
                chess.square((s & 15) - 4, (s >> 4) - 2)
                for s in (ram[pieces + (man & 0xCF)], to)
            ]
            pawn = board.piece_type_at(at[0]) == chess.PAWN
            last = chess.square_rank(at[1]) in (0, 7)
            kinds = (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)
            promotion = kinds[man >> 4 & 3] if pawn and last else None
            stats["move"] = chess.Move(*at, promotion=promotion).uci()
        return stats


def perft(board, depth):
    if depth == 1:
        return board.legal_moves.count()
    total = 0
    for move in board.legal_moves:
        board.push(move)
        total += perft(board, depth - 1)
        board.pop()
    return total


def wander(seed):
    """A position from a random game, so rare moves turn up."""
    rng = random.Random(seed)
    board = chess.Board()
    for _ in range(rng.randint(4, 120)):
        moves = list(board.legal_moves)
        if not moves:
            break
        # Prefer the rare kinds of move while they are possible.
        rare = [m for m in moves if m.promotion or board.is_en_passant(m)]
        board.push(rng.choice(rare or moves))
    return board


def kings(seed):
    """A few men anywhere, with the kings close to each other."""
    rng = random.Random(seed)
    while True:
        board = chess.Board(None)
        at = rng.randrange(64)
        near = [s for s in chess.SQUARES if chess.square_distance(at, s) == 2]
        men = ["K", "k", *rng.choices("QRBNPqrbnp", k=rng.randrange(6))]
        places = [at, rng.choice(near), *rng.sample(range(64), 6)]
        for square, man in zip(places, men):
            board.set_piece_at(square, chess.Piece.from_symbol(man))
        board.turn = rng.random() < 0.5
        if board.is_valid():
            return board


def compare(program, board, depth):
    want = perft(board.copy(), depth)
    stats = program.run(board, depth)
    if stats["count"] != want:
        raise ValueError(f"{board.fen()} depth {depth}: {stats['count']} not {want}")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fen")
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--random", type=int, default=200)
    parser.add_argument("--opt", type=int, default=2)
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    program = Perft(args.opt)
    print(f"ROM {program.rom} bytes")
    jobs = {k: (chess.Board(f), d) for k, (f, d) in POSITIONS.items()}
    if args.fen:
        jobs = {"given": (chess.Board(args.fen), args.depth)}
    if args.profile:
        board, depth = next(iter(jobs.values()))
        path = Path("build/fast/chess-profile.txt")
        program.run(board, depth, path)
        print(report(read_profile(path), program.debug, program.files, 30))
        return
    with ThreadPoolExecutor(4) as pool:
        rows = pool.map(lambda j: compare(program, *j), jobs.values())
        for name, s in zip(jobs, rows):
            seconds = s["ticks"] / 1e7
            print(
                f"{name:20} {s['count']:7} positions {s['count'] / seconds:6.0f} a second"
            )
        if not args.fen:
            boards = [f(seed) for seed in range(args.random) for f in (wander, kings)]
            total = sum(1 for _ in pool.map(lambda b: compare(program, b, 1), boards))
            print(f"{total} random positions agree")


if __name__ == "__main__":
    main()
