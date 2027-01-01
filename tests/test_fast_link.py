"""Shared ABI, relocation, and real-device command checks."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.fast.export import compiler_files, lessons
from tools.fast.runtime import execute, read
from tools.fast.projects import build
from tools.circuit_library import window


def linked(source, lib="", entry="main.fast", args=None):
    files = {entry: source}
    if lib:
        files["lib.asm"] = lib
    return build(dict(entry=entry, files=files, args=args))


def run(image):
    d = image["debug"]
    end = (image.get("segments") or [image])[-1]["debug"]
    ram = bytearray(4096)
    for k, v in d["initial"].items():
        ram[k] = v
    timing, ram, display = execute(
        image["bytes"],
        image["kind"],
        ram,
        d.get("origin", 0),
        end["done"],
        end["trap"] or 65535,
        boot=d if "tape" in d else None,
    )
    result = read(ram, end["frames"].get("main", {}).get("result", ()))
    return timing, result, ram, display


class Link(unittest.TestCase):
    def test_examples(self):
        for i, spec in enumerate(lessons()):
            # These wait for a key.
            waiting = "move.fast", "calculator.fast", "compiler.fast", "dungeon.fast"
            if spec["entry"] in waiting:
                continue
            image = build(spec)
            timing, result, ram, _ = run(image)
            self.assertEqual(
                result,
                {
                    "sum.fast": 210,
                    "compare.fast": 1,
                    "mixed.fast": 63,
                    "fibonacci.fast": 144,
                    "standalone.asm": 0,
                    "signed.fast": 65535,
                    "fixed.fast": 118784,
                    "decimal.fast": 0x9007199254741000,
                    "mandelbrot.fast": 0,
                    "patch.asm": 0,
                    "segments.fast": 54,
                    "balls.fast": 213,
                }[spec["entry"]],
            )
            if i in (2, 5):
                self.assertEqual(ram[34], 63)
                raw = bytes(image["bytes"] + image["kind"])
                rows = window(raw, 1, timing["instructions"], trainer=False)
                self.assertTrue(
                    any(r[0] == b"w" and r[2:4] == [b"0022", b"3f"] for r in rows)
                )

    def test_package(self):
        """DAC has only the exported files of the compiler."""
        program = """
import sys
sys.path.insert(0, "tools")
from fast import linker, monitor, native
from fast.compiler import Compiler
Compiler("proc main(x: fixed): fixed\\n    return x * x / 3\\nend", generate=False)
"""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in compiler_files().items():
                path = Path(folder, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            done = subprocess.run(
                [sys.executable, "-I", "-c", program],
                cwd=folder,
                capture_output=True,
                check=False,
                text=True,
            )
        self.assertFalse(done.returncode, done.stderr)

    def test_fixed(self):
        src = ".org 0\nCALL foo\ndone: JMP done\n.org 5\n.fill 8187,0"
        lib = ".proc foo\n.result byte,B0\n ADDK 1\n ST B0\n RET\n.endproc"
        image = linked(src, lib, "main.asm")
        self.assertEqual(image["link"]["crossBank"], [0])
        self.assertEqual(run(image)[2][32], 1)
        self.assertEqual(image["symbols"]["FOO"], 8192)

    def test_nested_word(self):
        src = """extern proc outer(a: word): word
proc main(x: word): word
    word saved = x
    return outer(x) + saved
end"""
        lib = """.proc outer
.param value, word, B0, B1
.result word, B0, B1
    CALL inner
    RET
.endproc
.proc inner
.clobber B0, $31
    ADD B0
    ADDK.ST 1
    ADDI 99
    ST [$31]
    RET
.endproc"""
        image = linked(src, lib, args=[0x1234])
        self.assertEqual(image["link"]["depth"], 2)
        self.assertEqual(run(image)[1], 0x2469)
        self.assertIn("[$31]", image["debug"]["frames"]["outer"]["used"])

    def test_diagnostics(self):
        for body, msg in [
            ("ST B0\nRET", "undeclared"),
            ("ADD B0\nADDK.ST 1\nRET", "undeclared"),
            (".param a,byte,B0\n.param b,word,B0,B1\nRET", "overlapping"),
            ("CALL foo\nRET", "recursive"),
            ("CALL missing\nRET", "unresolved"),
            (".fill 256,0\nRET", "one page"),
            ("JMP nowhere\nRET", "unknown|undefined|unresolved"),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, msg):
                linked(
                    "CALL foo\ndone: JMP done",
                    ".proc foo\n" + body + "\n.endproc",
                    "main.asm",
                )
        with self.assertRaisesRegex(ValueError, "signature"):
            linked(
                "extern proc foo(x: word)\nproc main()\nend", ".proc foo\nRET\n.endproc"
            )

    def test_expansion(self):
        spec = dict(
            entry="main.asm",
            files={
                "main.asm": "CALL foo\ndone: JMP done",
                "lib.asm": '.proc foo\n.clobber B0\n.include "inc.inc"\nRET\n.endproc',
                "inc.inc": ".macro addit n\nADDI n\n.endmacro\naddit 42\nST B0",
            },
        )
        image = build(spec)
        self.assertEqual(run(image)[2][32], 42)
        self.assertTrue(
            any(x["file"] == "inc.inc" for x in image["debug"]["pcs"].values())
        )

    def test_library_declarations(self):
        files = {
            "main.fast": 'import "lib/a.fast"\nbyte own = 2\n'
            "proc main(): byte\nreturn step() * 10 + own\nend",
            "lib/a.fast": 'import "b.fast"\nbyte count = base\n'
            "export proc step(): byte\ncount += rise[1]\nreturn count\nend",
            "lib/b.fast": "const base = 3\ntable rise = 9,\n 4",
        }
        image = build(dict(entry="main.fast", files=files))
        self.assertEqual(run(image)[1], 72)
        with self.assertRaisesRegex(ValueError, "lib/a.fast:2: "):
            files["lib/b.fast"] += "\nbyte count"
            build(dict(entry="main.fast", files=files))

    def test_memory_and_video(self):
        libs = {
            k: v
            for s in lessons()
            for k, v in s["files"].items()
            if k in ("memory.asm", "display.asm", "math.asm")
        }
        src = """byte src[256]
byte dest[256]
extern proc copy_page(a: page,b: page)
extern proc fill_page(a: page,v: byte)
extern proc put(c: byte)
extern proc cursor(x: byte,y: byte)
extern proc clear()
extern proc divide(a: byte,b: byte): byte
extern proc remainder(a: byte,b: byte): byte
proc main(): byte
    fill_page(src, 7)
    copy_page(src, dest)
    clear()
    cursor(2, 1)
    put(88)
    return divide(39,5) + remainder(39,5)
end"""
        image = build(dict(entry="main.fast", files={**libs, "main.fast": src}))
        _, n, ram, display = run(image)
        self.assertEqual(display, bytes([3, 1, 10, 9, 9, 88]))
        self.assertEqual(n, 11)
        self.assertEqual(ram[512:768], bytes([7]) * 256)

    def test_fragmented_and_far(self):
        src = (
            """extern proc value(): byte
proc main(): byte
    byte x = 0
"""
            + "    x += 1\n" * 160
            + "    return value() + x\nend"
        )
        lib = """.org $0100
.fill 256,0
.proc value
.result byte, B0
ADDI 7
ST B0
RET
.endproc"""
        image = linked(src, lib)
        self.assertEqual(run(image)[1], 167)
        self.assertFalse(any(256 <= pc < 512 for pc in image["debug"]["pcs"]))
        # Fill the lower bank except for a short entry stub. Only the
        # upper bank can accommodate the external procedure.
        src = "extern proc value(): byte\nproc main(): byte\nreturn value()\nend"
        image = linked(
            src,
            lib.replace("$0100", "14")
            .replace("256,0", "8178,0")
            .replace("ADDI 7", "ADDI 7\n" + "ADDI 0\n" * 12),
        )
        self.assertGreaterEqual(image["symbols"]["VALUE"], 8192)
        self.assertEqual(run(image)[1], 7)

    def test_move(self):
        image = build(list(lessons())[3])
        _, _, out = execute(
            image["bytes"],
            image["kind"],
            bytes(4096),
            0,
            image["debug"]["done"],
            contacts=[1, 0],
        )
        self.assertEqual(out, bytes([3, 1, 10, 10, 88, 3, 1, 10, 10, 9, 88]))
