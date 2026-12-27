"""Static data, multi-file linking and the calculator's real I/O."""

from pathlib import Path
import unittest
from tools.fast.compiler import Compiler
from tools.fast.projects import build, read_files
from tools.fast.runtime import run, execute, read
from tools.fast.numeric import decode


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

    def test_calculator(self):
        root = Path("examples/fast")
        spec = dict(
            entry="calculator.fast",
            files=read_files(
                [
                    root / "projects/calculator.fast",
                    root / "lib/keyboard.asm",
                    root / "lib/display.asm",
                ]
            ),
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
        spec["files"]["lib/format.fast"] = 'import "format.fast"'
        with self.assertRaisesRegex(ValueError, "circular"):
            build(spec)
