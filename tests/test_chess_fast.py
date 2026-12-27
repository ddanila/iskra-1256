"""The FAST chess moves against python-chess."""

import unittest
from concurrent.futures import ThreadPoolExecutor

import chess

from tools.chess_fast import POSITIONS, Perft, compare, wander


class ChessMoves(unittest.TestCase):
    def test_positions(self):
        program = Perft()
        jobs = [(chess.Board(fen), depth - 1) for fen, depth in POSITIONS.values()]
        jobs += [(wander(seed), 1) for seed in range(300)]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: compare(program, *job), jobs))

    def test_unoptimized(self):
        compare(Perft(0), chess.Board(POSITIONS["many captures"][0]), 1)


if __name__ == "__main__":
    unittest.main()
