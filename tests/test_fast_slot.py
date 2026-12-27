"""One-connector executable memory, independently interpreted by the C CPU."""

from pathlib import Path
import unittest

from tools.fast.projects import build
from tools.fast.runtime import execute, read
from tools.fast.mandelbrot import grid


def image(name, text, **options):
    return build(dict(entry=name, files={name: text}, target="p7-adapter", **options))


def boot(project, tape=None):
    debug = project["debug"]
    return execute(
        project["bytes"],
        project["kind"],
        bytearray(4096),
        8192,
        debug["done"],
        boot=debug,
        tape=tape,
    )[1]


class Slot(unittest.TestCase):
    def test_patch(self):
        src = Path("examples/fast")
        files = {
            p.name: p.read_text()
            for p in (src / "projects/slot.fast", src / "lib/p7-slot.asm")
        }
        project = build(dict(entry="slot.fast", files=files, target="p7-adapter"))
        self.assertEqual(
            read(boot(project), project["debug"]["frames"]["main"]["result"]), 42
        )
        with self.assertRaisesRegex(ValueError, "P7TOKEN"):
            build(dict(entry="slot.fast", files=files))

    def test_grid(self):
        project = image(
            "m.fast", Path("examples/fast/projects/mandelbrot.fast").read_text()
        )
        self.assertEqual(boot(project)[256:768], grid())
        self.assertEqual(project["link"]["capacity"], 4096)

    def test_bounds(self):
        source = ".org $2000\nADDI 42\nST B0\ndone: JMP done\n.org $2fff\n.byte $aa"
        project = image("a.asm", source)
        self.assertEqual(boot(project)[32], 42)
        for i in (0, 4, 9, 10, 256):
            data = bytearray(project["debug"]["tape"])
            data[i] ^= 1
            with self.assertRaisesRegex(ValueError, "rejected"):
                boot(project, data)
        with self.assertRaisesRegex(ValueError, "4 KiB"):
            image("a.asm", source.replace("2fff", "3000"))
        with self.assertRaisesRegex(ValueError, "4 KiB"):
            image("a.asm", source, kib=16)
