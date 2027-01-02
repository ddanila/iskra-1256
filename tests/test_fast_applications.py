"""Static data, multi-file linking and the calculator's real I/O."""

from functools import cache
from pathlib import Path
import unittest
from tools.fast.compiler import Compiler
from tools.fast.projects import build, read_files
from tools.fast.runtime import run, execute, read
from tools.fast.numeric import decode
from tools.fast import selfhost
from tools.interactive.machines import built_on_iskra
from tools.interactive.observer import run as observe


class Applications(unittest.TestCase):
    def test_aggregate(self):
        src = """table squares = 0,1,4,9,16,25
proc main(i: byte): byte
    byte grid[8, 8]
    record point(x: byte,y: byte)
    point.x = i
    point.y = 1
    grid[point.x,point.y] = squares[i]
    string text[10]
    append(text,grid[i,1])
    return text[0] + length(text)
end"""
        for opt in (0, 1, 2, "s"):
            c = Compiler(src, opt)
            stats, ram, _ = run(c, [4])
            self.assertEqual(stats["result"], 17)
            self.assertEqual(ram[256 + 33], 16)
            self.assertEqual(ram[512:514], b"\x01\x10")
            with self.assertRaisesRegex(ValueError, "range error"):
                run(c, [6])

    @staticmethod
    @cache
    def card(name):
        """A program that the compiler on the Iskra has compiled"""
        files = read_files([Path("examples/fast/projects") / name])
        return built_on_iskra([*selfhost.in_order(name, files).values()])

    def on_the_iskra(self, name, keys):
        _, _, events = observe(self.card(name), bytes(4096), bytes(keys))
        return bytes(c for c, _ in events["D"])

    def test_move(self):
        shown = self.on_the_iskra("move.fast", [1, 1, 0])
        self.assertEqual(shown, b"".join(b"\x03\x01\n\n" + b"\t" * i + b"X" for i in range(3)))

    def test_calculator(self):
        root = Path("examples/fast")
        spec = dict(
            entry="calculator.fast",
            files=read_files([root / "projects/calculator.fast"]),
        )
        image = build(spec)
        debug = image["debug"]
        self.assertIn("lib/format.fast", {loc["file"] for loc in debug["pcs"].values()})
        for keys, want in [
            ([7, 14, 9], 63),
            ([9, 11, 3], 6),
            ([1, 2, 13, 3], 4),
            ([9, 171], 3),
        ]:
            _, ram, display = execute(
                image["bytes"],
                image["kind"],
                bytearray(4096),
                0,
                debug["done"],
                contacts=[*keys, 76],
            )
            self.assertEqual(display[-16:], f"{want:016}".encode())
            self.assertEqual(
                decode("decimal", read(ram, debug["frames"]["main"]["result"])),
                str(want),
            )
            shown = self.on_the_iskra("calculator.fast", [*keys, 76])
            self.assertEqual(shown[-16:], f"{want:016}".encode())
        spec["files"]["lib/format.fast"] = 'import "format.fast"'
        with self.assertRaisesRegex(ValueError, "circular"):
            build(spec)
