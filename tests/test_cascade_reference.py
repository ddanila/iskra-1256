import unittest

from tools import cascade_pieces as pieces
from tools import cascade_reference as game

T, J, L, S, Z, BAR, SQUARE = game.TETROMINOES


class Rules(unittest.TestCase):
    def test_pieces(self):
        sizes = [len(p) for p in game.TETROMINOES]
        self.assertEqual(sizes, [4] * 7)
        table = [cells for cells, _ in pieces.orientations()]
        self.assertEqual((len(table), len(set(table))), (19, 19))

    def test_turn_and_wall(self):
        state = game.step(game.spawn(), game.TURN)
        self.assertEqual(state.active, {(4, 0), (3, 1), (4, 1), (4, 2)})
        for _ in range(5):
            state = game.step(state, game.LEFT)
        self.assertEqual(state.active, {(1, 0), (0, 1), (1, 1), (1, 2)})
        self.assertEqual(game.rotate(game.rotate(BAR)), BAR)
        self.assertEqual(game.rotate(SQUARE), SQUARE)

    def test_middle_obstacle(self):
        state = game.spawn(frozenset({(5, 15)}), BAR)
        self.assertEqual(
            game.step(state, game.DROP).board,
            {(4, 14), (5, 14), (6, 14), (7, 14), (5, 15)},
        )

    def test_chain(self):
        board = frozenset(
            (x, y)
            for y, holes in [(15, {5}), (14, {3, 4, 5, 6})]
            for x in range(10)
            if x not in holes
        )
        state = game.step(game.spawn(board | {(3, 13)}, cleared=9), game.DROP)
        self.assertEqual((state.score, state.level, state.board), (300, 2, set()))
        self.assertEqual(game.step(game.spawn(board | {(3, 14)}), game.DROP).score, 200)

    def test_generation(self):
        seed = 3
        seen = []
        for _ in range(96):
            seed, piece = game.draw(seed)
            seen.append((seed, piece))
        self.assertEqual((seed, len(set(seen))), (3, 96))
        counts = [sum(p == q for _, q in seen) for p in game.TETROMINOES]
        self.assertEqual(counts, [14, 13, 14, 14, 14, 14, 13])
        self.assertEqual(game.draw(3), (16, J))
        self.assertEqual(game.draw(16), (81, BAR))

    def test_restart(self):
        over = game.spawn(frozenset({(4, 0)}))
        self.assertTrue(over.over)
        self.assertEqual(game.step(over, game.DROP), over)
        self.assertEqual(game.step(over, game.START), game.spawn())
        self.assertTrue(game.step(over, game.STOP).exited)


class Encoding(unittest.TestCase):
    def test_release_data(self):
        """The typed constants follow from the shapes."""
        with open("software/cascade.txt") as f:
            lines = f.read().splitlines()
        spawn, data = pieces.listing()
        self.assertEqual([s for s in lines if s in data], data)
        (table,) = [s for s in lines if s.endswith("=>СА19")]
        self.assertTrue(table.startswith(f"#HEX({spawn.hex().upper()}"), table)

    def test_records(self):
        # The bar has one row of eight characters and turns upright.
        self.assertEqual(pieces.record(BAR), [8, 8, 8, 4, 4, 15, 15])
        self.assertEqual(pieces.record(game.rotate(BAR)), [2, 2, 2, 4, 4, 5, 5])
        self.assertEqual(pieces.code(pieces.UP), pieces.UPRIGHT)
