"""One editable source through the resident and native machines."""

import unittest

from tools.console import display
from tools.fast.common import import_numbered, interactive
from tools.fast.projects import build
from tools.fast.runtime import execute
from tools.interactive.console_rom import TOKENS
from tools.interactive.examples import EXAMPLES, program
from tools.interactive.session import keys
from tools.interactive.syntax.machine import session
from tools.interactive.syntax.samples import EXTRA, source


def native(text, inp="", strict=False):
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
                out, _ = self.compare(source(key, "minimal"), inp)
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
        text = "index=256\nprint data[index]"
        self.assertIn("?7", session(interactive(text, TOKENS)["contacts"] + [77])[0])
        with self.assertRaisesRegex(ValueError, "range error"):
            native(text)

    def test_limits(self):
        text = "\n".join(f"item{i} = {i}" for i in range(23)) + "\nprint item22"
        with self.assertRaisesRegex(ValueError, "capacity"):
            interactive(text, TOKENS)
        self.assertEqual(native(text)[0].strip(), "22")
        with self.assertRaisesRegex(ValueError, "63 key contacts"):
            interactive("abcdefgh = " + "+".join(["abcdefgh"] * 8), TOKENS)
