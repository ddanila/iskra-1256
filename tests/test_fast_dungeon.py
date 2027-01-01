"""«Подземелье» from both compilers, played to the end with the same keys."""

import unittest

from tools.fast import selfhost
from tools.fast.dungeon import (
    CROWN,
    ENTER,
    DOWN,
    KIB,
    LATER,
    MAP,
    UP,
    Game,
    Player,
    built,
    finish,
    iskra_cassette,
    rom,
)

NUMBER = 7
START = ENTER, NUMBER, ENTER
LINES = 14


class Dungeon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tapes = dict(
            python=built()[0],
            iskra=iskra_cassette(),
        )

    def test_crown(self):
        for number in (NUMBER, 65535):
            with self.subTest(number=number):
                attempt, keys, shown = finish(number)
                self.assertTrue(attempt)
                for machine in (Game(self.tapes["iskra"]), Game(rom=rom())):
                    with machine as game:
                        game.press(*keys)
                        self.assertEqual(game.shown, shown)

    def test_time(self):
        """Nobody waits long for a picture, or for the two of a turn."""
        for name, step, turn in (("python", 0.34, 0.5), ("iskra", 0.55, 0.75)):
            with self.subTest(name), Game(self.tapes[name]) as game:
                game.press(*START)
                for key in (6,) * 16 + (8,) * 8:
                    game.press(key)
                    self.assertLess(game.seconds, turn if key == 6 else step)

    def test_halfway(self):
        """A wall moves evenly over the two pictures of each turn."""
        with Game(self.tapes["python"]) as game:
            game.press(*START)
            places = []
            for key in (6, 6, 4, 4):
                game.press(key)
                # Each picture begins at the top, and so do the two lines below the last one.
                pictures = [
                    p for p in game.shown[-1].split("\x01") if len(p) >= 14 * 64
                ]
                self.assertEqual(len(pictures), 2)
                places += pictures
            # Back on the same way, so the pictures from halfway are the same.
            self.assertEqual(places[0][: 14 * 64], places[6][: 14 * 64])
            self.assertEqual(places[2][: 14 * 64], places[4][: 14 * 64])

    def test_look(self):
        """A look up or down moves the picture by two rows and takes no time in the game."""
        with Game(self.tapes["python"]) as game:
            player = Player(game, NUMBER)

            def rows():
                return game.text().split("\n")[:LINES]

            # Until something dead lies in front of the player
            player.look()
            while not any(k > CROWN for _, k in player.things):
                player.turn()
                player.look()
            view, things = rows(), player.things
            shifts = []
            for key, count in ((DOWN, 4), (UP, 7), (DOWN, 3)):
                for _ in range(count):
                    game.press(key)
                    shifts.append(rows())
            self.assertEqual(shifts[0][: LINES - 2], view[2:])
            self.assertEqual(shifts[2][: LINES - 6], view[6:])
            self.assertEqual(shifts[3], shifts[2])
            self.assertEqual(shifts[9][6:], view[: LINES - 6])
            self.assertEqual(shifts[10], shifts[9])
            self.assertEqual(shifts[13], view)
            player.look()
            self.assertEqual(player.things, things)

    def test_remains(self):
        """What is dead lies on the floor, and the player walks over it."""
        with Game(self.tapes["python"]) as game:
            player = Player(game, NUMBER)
            player.look()
            while not any(k > CROWN for _, k in player.things):
                player.turn()
                player.look()
            place = next(p for p, k in player.things if k > CROWN)
            view = game.text().split("\n")[:LINES]
            self.assertTrue(any("/" in row for row in view[7:]))
            self.assertFalse(any("/" in row for row in view[:7]))
            for _ in range(2):
                game.press(8)
            player.look()
            self.assertEqual(player.here, place)

    def test_power_on(self):
        """What the RAM holds at power-on makes no difference."""
        shown = []
        for seed in (1, 2, 3):
            with Game(self.tapes["python"], seed) as game:
                game.press(*START, 6, 8, 8, MAP, 0)
                shown.append(game.shown)
        self.assertEqual(shown[0], shown[1])
        self.assertEqual(shown[0], shown[2])

    def test_put_off(self):
        """A game goes on from a second cassette, where the other compiler's program left it."""
        with Game(self.tapes["python"]) as game:
            player = Player(game, NUMBER)
            while len(player.keys) < 150:
                player.turn()
            keys = player.keys
            view = game.text().split("\n")[:LINES]
        for name, other in (("python", "iskra"), ("iskra", "python")):
            with self.subTest(name), Game(self.tapes[name]) as game:
                game.press(*keys)
                game.press(LATER)
                self.assertIn("dlq igry", game.text())
                game.cassette()
                game.insert(b"")
                game.press(ENTER)
                self.assertIn("zapisana", game.text())
                kept = game.cassette()
                with Game(self.tapes[other]) as later:
                    later.press(LATER)
                    later.insert(kept)
                    later.press(ENTER)
                    later.insert(self.tapes[other])
                    later.press(ENTER)
                    self.assertEqual(later.text().split("\n")[:LINES], view)

    def test_put_off_in_rom(self):
        """Without the card only the game itself is on a cassette."""
        with Game(rom=rom()) as game:
            game.press(*START, 6, 8, 8)
            view = game.text().split("\n")[:LINES]
            game.press(LATER, ENTER)
            self.assertIn("zapisana", game.text())
            self.assertNotIn("programmoj", game.text())
            kept = game.cassette()
            # The program begins again by itself, and then with another game.
            for taken in range(2):
                with self.subTest(taken=taken):
                    game.press(ENTER, LATER, ENTER)
                    self.assertEqual(game.text().split("\n")[:LINES], view)
                    game.press(LATER, ENTER)
        with Game(kept, 2, rom()) as later:
            later.press(LATER, ENTER)
            self.assertEqual(later.text().split("\n")[:LINES], view)

    def test_circuit(self):
        """The circuit model agrees with the functional one on the first pictures."""
        keys = *START, 6, 8, DOWN, MAP
        with Game(self.tapes["python"]) as game:
            game.press(*keys)
            steps = game.machine("run")[0].instructions
        self.assertIsNone(selfhost.replay(self.tapes["python"], steps, keys, KIB))


if __name__ == "__main__":
    unittest.main()
