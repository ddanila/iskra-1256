"""Referee both chess listings through their keys and screens, and rate them.

python-chess holds the rules. After every move the whole displayed board,
the machine's move and the announced result must agree with it.
"""

import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import re
import subprocess
import tempfile

import chess
import chess.engine

from . import chess_book, realtime
from .chess_fast import ROOT, load
from .cascade import contacts
from .console import screen_text
from .credits import MODERN, REPOSITORY, listing
from .fast.projects import build, read_files

OUT = Path("build/chess")
START_KEY, STOP_KEY = 81, 78
UP, LEFT, DOWN, RIGHT = 85, 87, 88, 90
LETTERS = dict(zip("abcdefgh", (58, 57, 67, 63, 48, 55, 50, 49)))
CYRILLIC = str.maketrans("KCPABEHMTXO", "КСРАВЕНМТХО")
LATIN = str.maketrans("АВСЕН", "ABCEH")
MEN = {"П": "p", "К": "n", "С": "b", "Л": "r", "Ф": "q", "КР": "k"}
ROMS = ["rom1", "rom2", "rom3", "rom4"]  # the FAST program and its levels
LIMIT = 400  # half-moves, then a game counts as drawn


class Fault(Exception):
    """The listing broke a rule, showed a wrong board or stopped."""


def ending(board):
    if board.is_checkmate():
        return "МАТ"
    if board.is_stalemate():
        return "ПАТ"
    if board.is_insufficient_material():
        return "НЕЧЕМ"
    if board.is_repetition(3):
        return "ПОВТОР"
    if board.halfmove_clock >= 100:
        return "50"
    return None


def digits(square):
    return chess.square_file(square) + 1, chess.square_rank(square) + 1


def swap(lines, before, after):
    (i,) = [i for i, line in enumerate(lines) if line == before]
    lines[i] = after


class Session:
    """One machine with one listing, told keys and read by its screen."""

    def __init__(self, lines, kib):
        with tempfile.NamedTemporaryFile("w", suffix=".keys", dir=OUT) as f:
            f.write(" ".join(contacts(lines)))
            f.flush()
            root = Path("build/functional")
            self.open(root / "p7.bin", root / "valid.bin", kib, f.name)

    def open(self, *args):
        self.run = subprocess.Popen(
            ["build/functional/session", *map(str, args)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
        )
        self.read()

    def read(self):
        head = self.run.stdout.readline().split()
        if not head:
            raise Fault("the session ended")
        self.ms, state = int(head[1]), int(head[2])
        text = screen_text(bytes.fromhex(self.run.stdout.readline()))
        self.rows = [text[i : i + 64].translate(CYRILLIC) for i in range(0, 1024, 64)]
        if state:
            raise Fault("the program stopped\n" + "\n".join(self.rows))

    def key(self, *codes):
        for code in codes:
            self.run.stdin.write(f"{code}\n")
            self.run.stdin.flush()
            self.read()

    def close(self):
        self.run.kill()
        self.run.communicate()


class Player:
    """A listing at the board. `white` is the side that the listing plays."""

    def __init__(self, fen, white, level=0, book=False):
        self.board, self.white, self.times = chess.Board(fen), white, []
        self.start(level, book)
        self.first = self.session.ms

    def start(self, level, book):
        self.session = Session(self.lines(book), self.kib)
        self.session.key(2 if self.white else 1, *([level] if level else []))

    def cells(self, top, left):
        """Occupied squares as the screen shows them."""
        shown = {}
        for row in range(8):
            for col in range(8):
                square = chess.square(7 - col, row) if self.white else chess.square(col, 7 - row)
                at = left + 4 * col
                cell = self.session.rows[top + row][at : at + 3].strip()
                if cell in (".", "+"):  # + is the square that the machine left
                    continue
                man = MEN.get(cell.lstrip("*"))
                if not man:
                    raise Fault(f"{chess.square_name(square)} shows {cell!r}")
                shown[square] = man if cell.startswith("*") else man.upper()
        return shown

    def check(self):
        want = {square: man.symbol() for square, man in self.board.piece_map().items()}
        if self.shown() != want:
            raise Fault("the board differs\n" + "\n".join(self.session.rows))

    def opens(self):
        """Look at the first screen. If it was the listing's turn, take its move."""
        if self.board.turn == self.white:
            self.times.append(self.first)
            return self.reply()
        self.check()
        return None

    def answer(self, move):
        """Type a move for the other side and return the listing's reply."""
        self.enter(move)
        if move.promotion and self.chooses:
            self.session.key(move.promotion)
        self.board.push(move)
        end = ending(self.board)
        if end:
            # A draw that the small listing cannot see ends the game here.
            if end in self.results:
                self.check()
                self.announced()
            return None
        self.times.append(self.session.ms)
        return self.reply()

    def enter(self, move):
        self.session.key(*digits(move.from_square), *digits(move.to_square))

    def reply(self):
        move = self.moved()
        self.board.push(move)
        self.check()
        self.announced()
        return move

    def announced(self):
        end = ending(self.board)
        if end in self.results and end not in self.text():
            raise Fault(f"{end} is missing from {self.text()!r}")
        if not end and any(word in self.text() for word in ("МАТ", "ПАТ", "НИЧЬЯ")):
            raise Fault(f"wrong result {self.text()!r}")


class Large(Player):
    """chess.txt on 64 KiB. Level 1 is quick, 2 strong and 3 deep."""

    source, kib, chooses = Path("software/chess.txt"), 64, True
    results = ("МАТ", "ПАТ", "НЕЧЕМ", "ПОВТОР", "50")

    def lines(self, book):
        lines = listing(self.source).splitlines()
        board, field = self.board, []
        for square in chess.SQUARES:
            man = board.piece_at(square)
            kind = man.piece_type if man else 0
            field.append(str(kind) if not man or man.color else chr(64 + kind))
        rights = "".join(str(int(c in board.fen().split()[2])) for c in "KQkq")
        passed = "".join(map(str, digits(board.ep_square))) if board.ep_square else "0"
        state = rights + ("1" if board.turn else "2") + passed
        i = next(i for i, line in enumerate(lines) if line.endswith("=>СА58"))
        lines[i : i + 2] = [f'#"{"".join(field)}"=>СА58', f'#"{state}"=>STR(СА58,65,{len(state)})']
        clock = f"{board.halfmove_clock:02X}"
        swap(lines, "#HEX(000039)=>STR(СА07,91,3)", f"#HEX({clock}0039)=>STR(СА07,91,3)")
        if not book:
            swap(lines, '#"1"=>STR(СА07,95,1)', '#"0"=>STR(СА07,95,1)')
        return lines

    def shown(self):
        return self.cells(2, 4)

    def enter(self, move):
        """Use digits, letters and the cursor in turn."""
        way = (len(self.board.move_stack) // 2 + move.from_square) % 3
        if way == 0:
            return super().enter(move)
        for square in (move.from_square, move.to_square):
            if way == 1:
                name = chess.square_name(square)
                self.session.key(LETTERS[name[0]], int(name[1]))
                continue
            col, row = self.cursor()
            to_col, to_row = chess.square_file(square), 7 - chess.square_rank(square)
            if self.white:
                to_col, to_row = 7 - to_col, 7 - to_row
            self.session.key(*[RIGHT if to_col > col else LEFT] * abs(to_col - col))
            self.session.key(*[DOWN if to_row > row else UP] * abs(to_row - row))
            if self.cursor() != (to_col, to_row):
                raise Fault("the cursor is elsewhere\n" + "\n".join(self.session.rows))
            self.session.key(START_KEY)

    def cursor(self):
        """The bracketed square as a column and a row of the screen."""
        found = [(i, row.index("[")) for i, row in enumerate(self.session.rows) if "[" in row]
        ((row, at),) = found
        assert self.session.rows[row][at + 4] == "]"
        return (at - 3) // 4, row - 2

    def text(self):
        return " ".join(row[38:].strip() for row in self.session.rows[1:9])

    def moved(self):
        for row in self.session.rows[3:7]:
            if row[38:].startswith("ИСКРА"):
                name = "".join(row[43:].split()[:2]).translate(LATIN).lower()
                for move in self.board.legal_moves:
                    if move.uci()[:4] == name and move.promotion in (None, chess.QUEEN):
                        return move
        raise Fault(f"no legal move in {self.text()!r}")


class RomSession(Session):
    """The machine with the FAST program in place of П7, from power-on."""

    def __init__(self):
        self.open(OUT / "game.bin", OUT / "game.valid", 4, "-")

    def set(self, address, value):
        self.run.stdin.write(f"= {address} {value}\n")


class Native(Large):
    """examples/fast/chess/game.fast on 4 KiB, with levels 1 to 4."""

    debug = None
    chance = 0  # what the count of polls is when the game begins

    @classmethod
    def build(cls):
        files = read_files([ROOT / "game.fast"])
        image = build(dict(entry="game.fast", files=files, args=[], opt=2))
        (OUT / "game.bin").write_bytes(bytes(image["bytes"]))
        (OUT / "game.valid").write_bytes(bytes(image["kind"]))
        cls.debug = image["debug"]
        return image

    def start(self, level, book):
        self.session = RomSession()
        if book and self.board.fen() == chess.STARTING_FEN:
            self.session.set(self.cell("chance")[0], self.chance)
            self.session.key(2 if self.white else 1, level)
            return
        # Set the position in RAM. The 0 key then has nothing to take back,
        # but it makes the program look at the board again.
        self.session.key(1, level)
        self.load(book)
        self.session.key(0)

    def cell(self, name):
        return [self.debug["ram"][c] for c in self.places[name][1]]

    @property
    def places(self):
        return self.debug["frames"]["main"]["variables"]

    def load(self, book=False):
        board, ram = self.board, bytearray(4096)
        clock = board.halfmove_clock
        state = load(board, ram, self.places)
        state.update(
            you=0xC0 if self.white else 0x40,
            now=clock,
            since=0,
            fresh=clock,
            held=bin(board.clean_castling_rights()).count("1"),
            count=0,
            stored=0,
        )
        if not book:
            state.update(white_line=0xFFFF, black_line=0xFFFF)
        for name in ("board", "pieces"):
            page = 256 * self.places[name][1][0]
            for address in range(page, page + 256):
                self.session.set(address, ram[address])
        for name, value in state.items():
            for i, address in enumerate(self.cell(name)):
                self.session.set(address, value >> 8 * i & 255)

    def moved(self):
        shown = self.shown()
        for row in self.session.rows[3:7]:
            if row[38:].startswith("ИСКРА"):
                name = "".join(row[43:].split()[:2]).translate(LATIN).lower()
                for move in list(self.board.legal_moves):
                    self.board.push(move)
                    men = self.board.piece_map().items()
                    want = {square: man.symbol() for square, man in men}
                    self.board.pop()
                    if move.uci()[:4] == name and want == shown:
                        return move
        raise Fault(f"no legal move in {self.text()!r}\n" + "\n".join(self.session.rows))


class Small(Player):
    """chess4.txt on 4 KiB. It has no castling and makes only queens."""

    source, kib, chooses = Path("software/chess4.txt"), 4, False
    results = ("МАТ", "ПАТ")

    def __init__(self, fen, white, level=0, book=False):
        super().__init__(without_castling(fen), white)

    def lines(self, book):
        lines = listing(self.source).splitlines()
        board = self.board
        i = next(i for i, line in enumerate(lines) if line.endswith("=>STR(СА00,21,8)"))
        for rank in range(8):
            men = [board.piece_at(chess.square(file, rank)) for file in range(8)]
            codes = "".join(f"{m.piece_type + 8 * (not m.color) if m else 0:02X}" for m in men)
            lines[i + rank] = f"#HEX({codes})=>STR(СА00,{21 + 10 * rank},8)"
        file, rank = digits(board.ep_square) if board.ep_square else (0, -1)
        assert lines[i + 8 : i + 10] == ["#0=>И00", "#0=>А18"]
        lines[i + 8 : i + 10] = [f"#{0 if board.turn else 8}=>И00", f"#{10 * rank + 10 + file}=>А18"]
        return lines

    def top(self):
        rows = self.session.rows
        return max(i for i in range(8) if rows[i][:3] in (" 8 ", " 1 ") and rows[i + 8].split()[:1] in (["А"], ["Н"]))

    def shown(self):
        return self.cells(self.top(), 3)

    def text(self):
        return " ".join(row.strip() for row in self.session.rows[self.top() + 9 :])

    def moved(self):
        shown = self.shown()
        for move in list(self.board.legal_moves):
            self.board.push(move)
            want = {square: man.symbol() for square, man in self.board.piece_map().items()}
            self.board.pop()
            if want == shown:
                return move
        raise Fault("no legal move gives\n" + "\n".join(self.session.rows))


def without_castling(fen):
    parts = fen.split()
    return " ".join([*parts[:2], "-", *parts[3:]])


class Copy:
    """The C copy of the ROM's search. It requires the same moves of a level."""

    def __init__(self, level, fen):
        from .chess_search import PROGRAM, build

        if not PROGRAM.exists():
            build()
        self.fen = fen
        # It answers like level 2, to save time.
        self.judge, self.mover = (
            subprocess.Popen(
                [PROGRAM, "play", f"nodes={256 * n}"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
            for n in ((1, 5, 14, 56)[level - 1], 5)
        )

    def ask(self, program, moves):
        program.stdin.write(f"{self.fen} | {' '.join(moves)}\n")
        program.stdin.flush()
        return program.stdout.readline().split()[0]

    def move(self, board):
        moves = [m.uci() for m in board.move_stack]
        if moves and (want := self.ask(self.judge, moves[:-1])) != moves[-1]:
            raise Fault(f"{board.fen()}: the ROM played {moves[-1]}, the copy {want}")
        return chess.Move.from_uci(self.ask(self.mover, moves))

    def close(self):
        for program in (self.judge, self.mover):
            program.kill()
            program.communicate()


class Rival:
    """A random mover, Stockfish at a set rating, the C copy or the other listing."""

    def __init__(self, name, fen, white, rng):
        self.rng, self.engine, self.player, self.copy = rng, None, None, None
        if name.startswith("copy"):
            self.copy = Copy(int(name[4:]), fen)
        elif name.startswith("sf"):
            self.engine = chess.engine.SimpleEngine.popen_uci("stockfish")
            self.engine.configure({"UCI_LimitStrength": True, "UCI_Elo": int(name[2:]), "Threads": 1})
        elif name != "random":
            self.player = seat(name, fen, white)

    def move(self, board, last):
        if self.copy:
            return self.copy.move(board)
        if self.engine:
            return self.engine.play(board, chess.engine.Limit(time=0.03)).move
        if self.player:
            return self.player.answer(last) if last else self.player.opens()
        moves = list(board.legal_moves)
        return self.rng.choice([m for m in moves if m.promotion in (None, chess.QUEEN)])

    def close(self):
        if self.copy:
            self.copy.close()
        if self.engine:
            self.engine.quit()
        if self.player:
            self.player.session.close()


def seat(name, fen, white, book=False):
    return {
        "quick": lambda: Large(fen, white, 1, book),
        "strong": lambda: Large(fen, white, 2, book),
        "deep": lambda: Large(fen, white, 3, book),
        "small": lambda: Small(fen, white),
        **{f"rom{n}": lambda n=n: Native(fen, white, n, book) for n in range(1, 5)},
    }[name]()


def game(case):
    name, rival, fen, white, book, seed = case
    if "small" in (name, rival):
        fen = without_castling(fen)
    player = other = None
    try:
        player = seat(name, fen, white, book)
        other = Rival(rival, fen, not white, random.Random(f"{seed} {white}"))
        last = player.opens()
        if other.player and other.player.board.turn == white:
            other.player.check()
        while not ending(player.board) and player.board.ply() < LIMIT:
            move = other.move(player.board, last)
            if move.promotion and not player.chooses:
                move = chess.Move(move.from_square, move.to_square, chess.QUEEN)
            last = player.answer(move)
        if other.player and last:
            other.player.answer(last)
        end = ending(player.board)
        won = end == "МАТ" and player.board.turn != white
        return dict(
            score=1 if won else 0 if end == "МАТ" else 0.5,
            end=end or "long",
            times=player.times,
            fen=fen,
            white=white,
            moves=[m.uci() for m in player.board.move_stack],
        )
    except Fault as fault:
        played = " ".join(m.uci() for m in player.board.move_stack) if player else ""
        raise AssertionError(f"{case}\n{played}\n{fault}") from None
    finally:
        for side in (player and player.session, other):
            if side:
                side.close()


def openings(count):
    """Positions after six random half-moves with the material still level."""
    rng, seen = random.Random(1256), []
    while len(seen) < count:
        board = chess.Board()
        for _ in range(6):
            if moves := list(board.legal_moves):
                board.push(rng.choice(moves))
        men = Counter(man.symbol() for man in board.piece_map().values())
        if not board.is_check() and all(men[c] == men[c.upper()] for c in "pnbrqk"):
            seen.append(board.fen())
    return seen


def elo(score):
    score = min(max(score, 0.005), 0.995)
    return -400 * math.log10(1 / score - 1)


def match(pool, name, rival, pairs, book=None):
    starts = [chess.STARTING_FEN] * pairs if book is not None else openings(pairs)
    cases = [
        (name, rival, fen, white, bool(book), seed)
        for seed, fen in enumerate(starts)
        for white in (True, False)
    ]
    played = list(pool.map(game, cases))
    scores = [g["score"] for g in played]
    mean = sum(scores) / len(scores)
    error = (sum((s - mean) ** 2 for s in scores) / len(scores) ** 2) ** 0.5
    times = sorted(t / 1000 for g in played for t in g["times"])
    print(
        f"{name}{' with book' if book else ''} v {rival}: {len(played)} games,"
        f" +{scores.count(1)} ={scores.count(0.5)} -{scores.count(0)},"
        f" difference {elo(mean):+.0f} [{elo(mean - 2 * error):+.0f}, {elo(mean + 2 * error):+.0f}],"
        f" seconds a move: median {times[len(times) // 2]:.0f},"
        f" 90% {times[len(times) * 9 // 10]:.0f}, longest {times[-1]:.0f}",
        flush=True,
    )
    return played


ROOKS = "r3k2r/pppq1ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PPPQ1PPP/R3K2R {} - 0 1"
ENDED = "4k3/P6p/8/8/8/8/7P/4K3 w - - 0 1"
# A position, the move typed there, and what must follow: the move is made,
# refused, or ends the game with a word on the screen.
RULES = [
    (ROOKS.format("w KQkq"), "e1g1", "made"),
    (ROOKS.format("w KQkq"), "e1c1", "made"),
    (ROOKS.format("b KQkq"), "e8g8", "made"),
    (ROOKS.format("b KQkq"), "e8c8", "made"),
    (ROOKS.format("w Qkq"), "e1g1", "refused"),
    ("4k3/8/8/8/8/5r2/8/R3K2R w KQ - 0 1", "e1g1", "refused"),
    ("3rk3/8/8/8/8/8/8/R3K2R w KQ - 0 1", "e1c1", "refused"),
    ("1r2k3/8/8/8/8/8/8/R3K2R w KQ - 0 1", "e1c1", "made"),
    ("4k3/4r3/8/8/8/8/8/R3K2R w KQ - 0 1", "e1g1", "refused"),
    ("4k3/8/8/8/8/8/8/RN2K1NR w KQ - 0 1", "e1c1", "refused"),
    ("4k3/7p/8/3pP3/8/8/7P/4K3 w - d6 0 1", "e5d6", "made"),
    ("4k3/7p/8/8/3pP3/8/7P/4K3 b - e3 0 1", "d4e3", "made"),
    ("4k3/7p/8/3pP3/8/8/7P/4K3 w - - 0 1", "e5d6", "refused"),
    ("4k3/7p/8/K2pP2r/8/8/7P/8 w - d6 0 1", "e5d6", "refused"),
    ("8/8/8/2k5/3Pp3/8/8/4K2B b - d3 0 1", "e4d3", "made"),
    *((ENDED, "a7a8" + c, "made") for c in "qrbn"),
    ("4k3/7p/8/8/8/8/p6P/1N2K3 b - - 0 1", "a2b1n", "made"),
    ("4r1k1/7p/8/8/8/8/4N2P/4K3 w - - 0 1", "e2c3", "refused"),
    ("4r1k1/7p/8/8/8/8/3N3P/4K3 w - - 0 1", "h2h3", "refused"),
    ("3r2k1/7p/8/8/8/8/7P/4K3 w - - 0 1", "e1d1", "refused"),
    ("8/8/8/3k4/7p/3K4/7P/8 w - - 0 1", "d3d4", "refused"),
    ("4k3/7p/8/8/8/4n3/4P2P/4K3 w - - 0 1", "e2e4", "refused"),
    ("4k3/7p/8/8/8/4P3/7P/4K3 w - - 0 1", "e3e5", "refused"),
    ("4k3/7p/8/8/8/4P3/7P/4K3 w - - 0 1", "a3a4", "refused"),
    ("4k3/7p/8/8/8/4P3/7P/4K3 w - - 0 1", "h7h6", "refused"),
    # A king and a knight beside the corner once sent the small listing off its board.
    ("4k3/7p/8/8/8/8/7P/KN6 w - - 0 1", "a1b2", "made"),
    ("4k3/7p/8/8/8/8/7P/N3K3 w - - 0 1", "a1b3", "made"),
    ("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1", "a1a8", "МАТ"),
    ("6rk/6pp/8/6N1/8/8/8/6K1 w - - 0 1", "g5f7", "МАТ"),
    ("6k1/P4ppp/8/8/8/8/8/6K1 w - - 0 1", "a7a8r", "МАТ"),
    ("7k/8/5K2/6Q1/8/8/8/8 w - - 0 1", "g5g6", "ПАТ"),
    ("4k3/8/8/8/8/8/3r4/4K3 w - - 0 1", "e1d2", "НЕЧЕМ"),
]


def rule(case):
    name, (fen, text, want) = case
    move = chess.Move.from_uci(text)
    if name == "small" and (move.promotion not in (None, chess.QUEEN) or want == "НЕЧЕМ"):
        return 0
    if name == "small":
        fen = without_castling(fen)
        if chess.Board(fen).is_legal(move) != (want != "refused"):
            want = "refused"  # castling
    player = seat(name, fen, chess.Board(fen).turn == chess.BLACK)
    try:
        player.check()
        assert player.board.is_legal(move) == (want != "refused"), (fen, text)
        if want == "refused":
            player.enter(move)
            player.check()
            player.announced()
        else:
            player.answer(move)
            assert want == "made" or want in player.text(), player.text()
        return 1
    except Fault as fault:
        raise AssertionError(f"{name} {fen} {text} {want}\n{fault}") from None
    finally:
        player.session.close()


# Every reply but one is illegal, and that one loses to mate.
TROUBLE = [
    ("2kr4/1pp1pp2/8/p7/3Pq3/6Q1/PP6/RKB5 w - - 0 28", "g3d3"),
    ("rkb5/pp6/6q1/3pQ3/P7/8/1PP1PP2/2KR4 b - - 0 28", "g6d6"),
]


def trouble(case):
    """The machine must still find a legal move when all of them lose."""
    level, (fen, only) = case
    player = seat(level, fen, chess.Board(fen).turn)
    try:
        move = player.opens()
        assert move.uci() == only, (level, fen, move)
    finally:
        player.session.close()


def late(case):
    """Shuffle both kings late in the 50-move count until the draw."""
    level, clock = case
    player = seat(level, f"k7/8/PP6/8/8/7B/8/3K4 w - - {clock} 80", False)
    try:
        player.opens()
        for step in ("d1d2", "d2d1") * 4:
            if not ending(player.board):
                player.answer(chess.Move.from_uci(step))
        assert ending(player.board) == ("ПОВТОР" if clock < 92 else "50"), player.board.fen()
    finally:
        player.session.close()


def chance_match():
    """Another position with the same 16-bit key must not count as a repetition."""
    player = seat("rom1", "k7/8/PP6/8/8/7B/8/3K4 w - - 50 80", False)
    try:
        player.opens()
        page = 256 * player.places["past"][1][0]
        twice = []
        for step, move in enumerate(("d1d2", "d2d1", "d1d2")):
            if step == 2:
                for cell, value in zip((50, 178), twice, strict=True):
                    player.session.set(page + cell, value)
            player.answer(chess.Move.from_uci(move))
            if not step:
                twice = position_key(player.board)
        assert player.board.is_repetition(2) and not ending(player.board)
    finally:
        player.session.close()


def position_key(board):
    """The two bytes by which the FAST program knows a position."""
    texts = [(ROOT / name).read_text() for name in ("values.fast", "search.fast")]
    noise, low, high = (
        list(map(int, re.search(rf"table {name} = ([\d,\s]+)", text)[1].split(",")))
        for name, text in zip(("noise", "low_noise", "high_noise"), (texts[0], *texts[1:] * 2))
    )
    kinds = {chess.PAWN: 1, chess.KNIGHT: 2, chess.KING: 3, chess.BISHOP: 4, chess.ROOK: 5, chess.QUEEN: 6}
    sums = [0, 0 if board.turn else 128]
    for square, man in board.piece_map().items():
        at = 16 * chess.square_rank(square) + chess.square_file(square)
        for i, place in enumerate((low, high) if man.color else (high, low)):
            sums[i] += noise[at + place[kinds[man.piece_type]]]
    return [n & 255 for n in sums]


def back(name):
    """Take a move back and change sides."""
    player = seat(name, chess.STARTING_FEN, False)
    try:
        player.check()
        player.answer(chess.Move.from_uci("g1f3"))
        player.session.key(0)
        player.board.pop()
        player.board.pop()
        player.check()
        player.session.key(9)
        player.white = True
        player.reply()
    finally:
        player.session.close()


def controls():
    """Pick, put back, switch and cancel. Then type fast while a piece blinks."""
    player = seat("quick", chess.STARTING_FEN, False)
    try:
        key, text = player.session.key, player.text
        for keys, want in (
            ([START_KEY], "ВАШ ХОД E2-"),
            ([START_KEY], "ВАШ ХОД"),
            ([LETTERS["g"]], "ВАШ ХОД G"),
            ([0], "ВАШ ХОД"),
            ([LETTERS["g"], 1], "ВАШ ХОД G1-"),
            ([2, 1], "ВАШ ХОД B1-"),
            ([0], "ВАШ ХОД"),
            ([5, 5], "ВАШ ХОД НЕЛЬЗЯ"),
        ):
            key(*keys)
            shown = " ".join(text().split()).translate(LATIN)
            assert shown.startswith(want.translate(LATIN)), (keys, want, shown)
            assert ("-" in shown) == ("-" in want), (keys, want, shown)
            player.check()
        assert player.cursor() == (1, 7), "a refused square leaves the cursor in place"
        key(77, 1, 1)
        assert player.cursor() == (4, 6)
        player.check()
    finally:
        player.session.close()

    # Eleven arrow presses 180 ms apart while the pawn on e2 is picked up.
    keys = [UP] * 5 + [DOWN] * 5 + [RIGHT]
    events = [[4000, 1], [5000, 1], [20000, START_KEY]]
    events += [[21000 + 180 * i, code] for i, code in enumerate(keys)]
    typed = contacts(Large.source.read_text().splitlines())
    trace = realtime.run(events, 24500, contacts=typed, profile=True, kib=64)
    shown = [r.split() for r in trace if r.startswith("D ")]
    cell = {r[3] for r in shown if r[4:] == ["22", "8"] and int(r[1]) > 200_000_000}
    assert {"32", "240"} <= cell, "the picked piece does not blink"  # a space and П
    rows = screen_text(bytes.fromhex(trace[-1]))
    assert rows[8 * 64 :].index("[") == 3 + 4 * 5, "an arrow press was lost"
    return "The cursor, letters and digits work"


class Counted(Large):
    """The random pick from the short lines, with a count of polls set by hand."""

    count = 0

    def lines(self, book):
        lines = super().lines(book)
        i = lines.index("#0=>А05", lines.index("#П85"))
        lines[i] = f"#{self.count}=>А05"
        return lines


def opening(seed):
    """Stay in the book for as long as it has a reply, and check each one."""
    rng = random.Random(seed)
    lines = Large.source.read_text().splitlines()
    book, short = chess_book.read(lines), chess_book.typed(lines)
    text, used = "", Counter()
    kind = type("Seeded", (Counted,), {"count": rng.randrange(97)})
    player = kind(chess.STARTING_FEN, bool(seed % 2), 1, True)

    def wanted(text):
        if len(text) >= 4 * chess_book.PLIES:
            return set()
        entry = book.get(chess_book.key(text))
        return short.get(text) or ({entry} if entry else set())

    try:
        move = player.opens()
        while True:
            if move:
                move = chess_book.digits(move)
                assert move in wanted(text), (seed, player.board.fen(), move, wanted(text))
                used["short" if text in short else "large"] += 1
                text += move
            moves = [m for m in player.board.legal_moves if wanted(text + chess_book.digits(m))]
            if not moves:
                return used
            reply = rng.choice(sorted(moves, key=chess.Move.uci))
            text += chess_book.digits(reply)
            move = player.answer(reply)
    finally:
        player.session.close()


def native_controls():
    """The keys of the FAST program, and ПУСК while it is thinking."""
    player = seat("rom4", chess.STARTING_FEN, False)
    try:
        key, text = player.session.key, player.text
        for keys, want in (
            ([START_KEY], "ВАШ ХОД E2-"),
            ([START_KEY], "ВАШ ХОД"),
            ([LETTERS["g"]], "ВАШ ХОД G"),
            ([0], "ВАШ ХОД"),
            ([LETTERS["g"], 1], "ВАШ ХОД G1-"),
            ([2, 1], "ВАШ ХОД B1-"),
            ([0], "ВАШ ХОД"),
            ([5, 5], "ВАШ ХОД НЕЛЬЗЯ"),
        ):
            key(*keys)
            shown = " ".join(text().split()).translate(LATIN)
            assert shown == want.translate(LATIN), (keys, want, shown)
            player.check()
        # The cursor stops at each edge of the board.
        for code, want in ((LEFT, (0, 7)), (UP, (0, 0)), (RIGHT, (7, 0)), (DOWN, (7, 7))):
            key(*[code] * 9)
            assert player.cursor() == want, (code, player.cursor())
        # Two seconds of thought, then ПУСК. A letter instead must wait.
        key(5, 2, 5, f"4 {START_KEY} 2000")
        assert 2000 <= player.session.ms < 2200, player.session.ms
        player.board.push_uci("e2e4")
        move = player.reply()
        key(LETTERS["d"], 2, LETTERS["d"], f"4 {LETTERS['g']} 2000")
        assert player.session.ms > 20000, player.session.ms
        player.board.push_uci("d2d4")
        assert text().translate(LATIN).split()[2:3] == ["G"], text()
        player.reply()
        # Four of each side's moves can be taken back, here two.
        key(0, 0, 0, 0)
        while player.board.move_stack:
            player.board.pop()
        player.check()
        key(77, 2, 1)
        player.white, player.board = True, chess.Board()
        player.reply()
    finally:
        player.session.close()
    return f"The keys of the FAST program work, and it moves at once ({move})"


def native_book(seed):
    """Stay in the book of the FAST program and compare every reply."""
    from . import chess_openings

    rng, white = random.Random(seed), bool(seed % 2)
    data, black = chess_openings.read()
    book = chess_openings.decode(data, 0 if white else black)
    player = Native.__new__(Native)
    game, used = (), 0
    player.chance = rng.randrange(256)
    player.__init__(chess.STARTING_FEN, white, 1, True)
    try:
        move = player.opens()
        while True:
            if move:
                assert move.uci() in book[game], (seed, game, move)
                used += 1
                game += (move.uci(),)
            if game not in book:
                return used
            reply = rng.choice(book[game])
            game += (reply,)
            if game not in book:
                return used
            move = player.answer(chess.Move.from_uci(reply))
    finally:
        player.session.close()


def native_copy(seed):
    """Without a book, the second level plays the moves of the C copy."""
    from .chess_search import PROGRAM

    rng = random.Random(seed)
    fen = openings(seed + 1)[seed]
    player = seat("rom2", fen, bool(seed % 2))
    try:
        move, count = player.opens(), 0
        while True:
            moves = [m.uci() for m in player.board.move_stack]
            if move:
                text = f"{fen} | {' '.join(moves[:-1])}\n"
                out = subprocess.run(
                    [PROGRAM, "play", "nodes=1280", "half=60"],
                    input=text, capture_output=True, text=True, check=True,
                ).stdout
                assert out.split()[0] == moves[-1], (text, out, moves[-1])
                count += 1
            if ending(player.board) or count == 30:
                return count
            move = player.answer(rng.choice(list(player.board.legal_moves)))
            if move is None:
                return count
    finally:
        player.session.close()


def rom_image(work):
    return base64.b64decode(work["rom"]) if "rom" in work else realtime.rom


def native_work():
    """A short game with the FAST program, for the circuit models and DAC."""
    image = b"".join((OUT / name).read_bytes() for name in ("game.bin", "game.valid"))
    # White, level 1, e2-e4 and its answer from the book, then a3 and a search.
    keys = [1, 1, 5, 2, 5, 4, 1, 2, 1, 3]
    times = [1000, 1500, 2500, 2800, 3100, 3400, 5000, 5300, 5600, 5900]
    return dict(
        edition="1.0",
        credit=f"{MODERN}. Modern program. {REPOSITORY}",
        lines=[],
        contacts=[],
        ramKiB=4,
        events=list(map(list, zip(times, keys))),
        durationMs=14000,
        rom=base64.b64encode(image).decode(),
    )


def circuit(name):
    """Compare a short timed game on both circuit models."""
    folder = Path("build") / name
    folder.mkdir(exist_ok=True)
    if name == "chessrom":
        work = native_work()
        (folder / "workload.json").write_text(json.dumps(work) + "\n")
    else:
        work = json.loads(Path("build/workloads.json").read_text())[name]
    trace = realtime.run(
        work["events"], work["durationMs"], contacts=work["contacts"], profile=True,
        kib=work["ramKiB"], image=rom_image(work),
    )
    keys = [row for row in trace if row.startswith("K ")]
    assert len(keys) == len(work["events"]) and all(k.endswith(" 1") for k in keys)
    text = screen_text(bytes.fromhex(trace[-1]))
    if name == "chessrom":
        assert all(note in text for note in ("ИСКРА", "ВАШ ХОД", "A2 A3")), text
    else:
        assert "CTOП" in text, text
    (folder / "game.json").write_text(json.dumps(realtime.snapshot(trace)) + "\n")
    return trace, work


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["demo", "test", "bench", "rate", "verify"])
    parser.add_argument("listing", nargs="?", choices=["quick", "strong", "deep", "small", *ROMS])
    parser.add_argument("rival", nargs="?", default="sf1320")
    parser.add_argument("pairs", nargs="?", type=int, default=60)
    parser.add_argument("--start", choices=["book", "plain"], help="play from the usual start")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    Native.build()
    copy = "cc -std=c11 -O2 -Wall -Wextra -Werror cosim/chess_search.c -o build/chess/search"
    subprocess.run(copy.split(), check=True)
    with ThreadPoolExecutor(6) as pool:
        if args.task == "test":
            cases = [(name, row) for name in ("quick", "small", "rom1") for row in RULES]
            print(sum(pool.map(rule, cases)), "special positions follow the rules")
            levels = ("quick", "strong", "deep", "rom1", "rom2")
            list(pool.map(trouble, [(level, case) for level in levels for case in TROUBLE]))
            clocks = (0, 50, 56, 89, 90, 95)
            list(pool.map(late, [(n, c) for n in ("quick", "rom1") for c in clocks]))
            list(pool.map(back, ("quick", "small", "rom1")))
            chance_match()
            print(controls())
            print(native_controls())
            print("FAST book replies:", sum(pool.map(native_book, range(40))))
            print("Moves like the C copy:", sum(pool.map(native_copy, range(8))))
            print("Book replies:", dict(sum(pool.map(opening, range(40)), Counter())))
            for name, pairs in (("quick", 6), ("small", 6), ("strong", 1), ("deep", 1), ("rom1", 8), ("rom2", 4)):
                match(pool, name, "random", pairs)
        elif args.task == "bench":
            for name in ("quick", "strong", "deep", "small"):
                match(pool, name, "random", 6)
        elif args.task == "rate":
            book = {"book": True, "plain": False, None: None}[args.start]
            played = match(pool, args.listing, args.rival, args.pairs, book)
            path = OUT / f"{args.listing}-{args.rival}-{args.start or 'varied'}.json"
            path.write_text(json.dumps(played) + "\n")
    if args.task in ("demo", "test", "verify"):
        for name in ("chess", "chess4", "chessrom"):
            trace, work = circuit(name)
            # The circuit models have no 64 KiB memory board.
            if args.task == "verify" and work["ramKiB"] <= 8:
                realtime.circuit(trace, work["contacts"], Path("build") / name / "game", work["ramKiB"], rom_image(work))
                print(f"Circuit replay matched the {name} session.")


if __name__ == "__main__":
    main()
