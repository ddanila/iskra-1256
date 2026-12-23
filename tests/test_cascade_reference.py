import unittest

from tools import cascade_reference as game


class Rules(unittest.TestCase):
    def test_turn_and_wall(self):
        state = game.step(game.spawn(), game.TURN)
        self.assertEqual(state.active, {(4, 0), (3, 1), (4, 1)})
        for _ in range(5):
            state = game.step(state, game.LEFT)
        self.assertEqual(state.active, {(1, 0), (0, 1), (1, 1)})
        self.assertEqual(game.rotate(game.rotate(game.BAR)), game.BAR)

    def test_middle_obstacle(self):
        state = game.spawn(frozenset({(5, 15)}), game.BAR)
        self.assertEqual(
            game.step(state, game.DROP).board, {(4, 14), (5, 14), (6, 14), (5, 15)}
        )

    def test_chain(self):
        board = frozenset(
            (x, y)
            for y, holes in [(15, {5}), (14, {3, 4, 5})]
            for x in range(10)
            if x not in holes
        )
        state = game.step(game.spawn(board | {(3, 13)}, cleared=9), game.DROP)
        self.assertEqual((state.score, state.level, state.board), (300, 2, set()))
        self.assertEqual(game.step(game.spawn(board | {(3, 14)}), game.DROP).score, 200)

    def test_generation(self):
        seed = 3
        seen = set()
        for i in range(1, 97):
            seed, piece = game.draw(seed)
            seen.add(seed)
            if i == 74:
                self.assertEqual((seed, piece), (31, game.CORNER))
        self.assertEqual((seed, len(seen)), (3, 96))
        self.assertEqual(game.draw(3), (16, game.CORNER))
        self.assertEqual(game.draw(16), (81, game.DOMINO))

    def test_restart(self):
        over = game.spawn(frozenset({(4, 0)}))
        self.assertTrue(over.over)
        self.assertEqual(game.step(over, game.DROP), over)
        self.assertEqual(game.step(over, game.START), game.spawn())
        self.assertTrue(game.step(over, game.STOP).exited)
