"""The FAST chess moves against python-chess."""

import unittest
from concurrent.futures import ThreadPoolExecutor

import chess

from tools.chess_fast import POSITIONS, Perft, compare, kings, wander
from tools.chess_search import agree, build, counts, table_use


class ChessMoves(unittest.TestCase):
    def test_positions(self):
        program = Perft()
        jobs = [(chess.Board(fen), depth - 1) for fen, depth in POSITIONS.values()]
        jobs += [(wander(seed), 1) for seed in range(300)]
        jobs += [(kings(seed), 2) for seed in range(300)]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: compare(program, *job), jobs))

    def test_unoptimized(self):
        compare(Perft(0), chess.Board(POSITIONS["many captures"][0]), 1)

    def test_search_copy(self):
        # The C copy of the search must agree on the rules before it is timed.
        build()
        boards = [wander(seed) for seed in range(300)]
        for board, legal in zip(boards, counts(boards), strict=True):
            self.assertEqual(legal, board.legal_moves.count(), board.fen())

    def test_search(self):
        # FAST and C must choose alike after the same number of positions.
        build()
        self.assertGreater(agree(300, 60)[0], 0)
        self.assertGreater(agree(12, 400)[0], 0)

    def test_table_of_positions(self):
        # Other positions share the 16 bits of a key. When only those were
        # compared, one value in sixty was of another position.
        build()
        boards = [b for b in map(wander, range(60)) if any(b.legal_moves)]
        given, mistaken = table_use(boards, 14336)
        self.assertGreater(given, 1000)
        self.assertLess(mistaken * 1000, given)


if __name__ == "__main__":
    unittest.main()
