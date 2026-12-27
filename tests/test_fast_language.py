"""One editable source through the resident and native machines."""

import unittest

from tools.console import display
from tools.fast.compiler import Compiler
from tools.fast.common import import_numbered, interactive
from tools.fast.projects import build
from tools.fast.runtime import execute
from tools.interactive.console_rom import TOKENS
from tools.interactive.examples import EXAMPLES, program
from tools.interactive.session import keys
from tools.interactive.syntax.machine import session
from tools.interactive.syntax.samples import EXTRA, common, source


def native(text, inp="", strict=True):
    image = build(
        dict(entry="main.fi", files={"main.fi": text}, args=[], strict=strict)
    )
    d = image["debug"]
    return display(
        execute(
            image["bytes"],
            image["kind"],
            bytes(4096),
            0,
            d["done"],
            contacts=list(keys(inp)),
            bounds=d.get("rangeTrap"),
        )[2]
    ), d


class CommonLanguage(unittest.TestCase):
    def compare(self, text, inp="", strict=False):
        data = interactive(text, TOKENS, strict)
        screen = session(data["contacts"] + [77, *keys(inp)])[0]
        compiled, debug = native(text, inp, strict)
        self.assertEqual(screen, compiled)
        return screen.strip(), debug

    def test_examples(self):
        for key in [*EXAMPLES, *EXTRA]:
            with self.subTest(key=key):
                inp = EXAMPLES[key][2] if key in EXAMPLES else ""
                strict = key in EXAMPLES
                text = common(key) if strict else source(key, "minimal")
                out, _ = self.compare(text, inp, strict)
                if key in EXAMPLES:
                    old = import_numbered(program(EXAMPLES[key][1]), TOKENS)
                    data = interactive(old, TOKENS)
                    self.assertEqual(
                        session(data["contacts"] + [77, *keys(inp)])[0].strip(), out
                    )

    def test_strict(self):
        text = "// unchanged\nbyte x_value = 260\nword count = X_VALUE + 1\nprint count"
        out, d = self.compare(text, strict=True)
        self.assertEqual(out, "5")
        self.assertIn("x_value", d["sourceNames"].values())
        self.assertTrue(
            any(
                row["file"] == "main.fi" and row["line"] == 4
                for row in d["pcs"].values()
            )
        )
        self.assertEqual(
            interactive(text, TOKENS, True)["origins"], {2: 2, 4: 2, 6: 3, 8: 4}
        )
        for check in (
            lambda s: interactive(s, TOKENS, True),
            lambda s: native(s, strict=True),
        ):
            with self.assertRaisesRegex(ValueError, "2: undeclared total"):
                check("// bad\ntotal = 1")

    def test_bounds(self):
        text = "byte data[256]\nword index=256\nprint data[index]"
        self.assertIn("?7", session(interactive(text, TOKENS)["contacts"] + [77])[0])
        with self.assertRaisesRegex(ValueError, "range error"):
            native(text)

    def test_limits(self):
        text = "\n".join(f"word item{i} = {i}" for i in range(23)) + "\nprint item22"
        with self.assertRaisesRegex(ValueError, "capacity"):
            interactive(text, TOKENS)
        self.assertEqual(native(text)[0].strip(), "22")
        with self.assertRaisesRegex(ValueError, "63 key contacts"):
            interactive("word abcdefgh = " + "+".join(["abcdefgh"] * 8), TOKENS)

    def test_calls(self):
        text = """proc add(left: word, small: byte)
    word twice = left * 2
    print twice + small
end
add(20, 258)
call add(1, 1)
"""
        self.assertEqual(self.compare(text, strict=True)[0].split(), ["42", "3"])
        call = "proc show(x: byte): byte\nreturn x\nend\nproc main(): byte\n"
        for form in ("show(1)", "call show(1)"):
            Compiler(call + form + "\nreturn show(0b10_1)\nend")

    def test_decimal_names(self):
        text = "dec large = 9\ndecimal total\nbcdadd total, large, large\ndprint "
        self.assertEqual(int(self.compare(text + "total", strict=True)[0]), 18)
        for bad in (text + "totl", text.replace("decimal total\n", "") + "total"):
            with self.assertRaisesRegex(ValueError, "undeclared tot"):
                interactive(bad, TOKENS)

    def test_native_only(self):
        for text, what in [
            ("table squares = 0, 1, 4", "table"),
            ("integer x", "integer"),
            ("byte small[8]", "array size"),
            ("word scores[8]", "word array"),
            ("proc f(): word\nend", "return value"),
            ("proc f(x: long)\nend", "long parameter"),
            ("proc f()\nreturn 1\nend", "return"),
            ("word x = f(1)", "call inside"),
            ("for i = 3 downto 1\nend", "downto"),
        ]:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, what + ".* needs native FAST"):
                    native(text)
        # The same words remain usable as names.
        text = "byte table[256]\nword page = 1\ntable[page] = 7\nprint table[1]"
        self.assertEqual(self.compare(text, strict=True)[0], "7")
        with self.assertRaisesRegex(ValueError, "belongs in a .fast file"):
            native("proc main()\nend")

    def test_equality(self):
        for test, hint in [("n = 1", "use =="), ("n <> 1", "!=")]:
            for form in (
                f"proc main(n: byte)\nif {test}\nend\nend",
                f"word n\nif {test}\nend",
            ):
                with self.assertRaisesRegex(ValueError, hint):
                    if "proc" in form:
                        Compiler(form)
                    else:
                        native(form)

    def test_case(self):
        for text in (
            "proc main()\nbyte total\nbyte Total\nend",
            "proc Show()\nend\nproc show()\nend\nproc main()\nend",
        ):
            with self.assertRaisesRegex(ValueError, "only by case"):
                Compiler(text)

    def test_missing_key(self):
        with self.assertRaisesRegex(ValueError, "waiting for a key"):
            native(common("game"))
