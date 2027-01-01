"""Programs in segments, which the UnHarvard card holds one after another."""

import re
import unittest

from tools.fast.backend import cell
from tools.fast.cassette import programs
from tools.fast.monitor import monitor
from tools.fast.projects import build, check
from tools.fast.runtime import execute, read
from tools.fast.trace import difference

# The first segment fills an array and the last one adds it up.
SHARED = """
byte n = 7
word total = 1000 + n * 3
byte data[256]
table steps = 3, 4, 5
proc count()
    n += 1
end
"""
FILL = """
segment
byte extra = 5
proc fill()
    for i = 0 to 9
        data[i] = i + extra
    end
end
proc main()
    fill()
    count()
    total += steps[1]
    restart
end
"""
ADD = """
segment
word sum = 0
byte extra = 2
proc main(): word
    for i = 0 to 9
        sum += data[i]
    end
    count()
    return sum + total + n + extra
end
"""
RESULT = 95 + 1021 + 4 + 9 + 2


def project(text, **options):
    spec = dict(entry="a.fast", files={"a.fast": text}, target="unharvard")
    return build({**spec, **options})

TEXTS = """fraction x = 0.25
word n
proc more()
    x *= 2
end
segment
byte a[4]
proc main()
    more()
    a[0 : 4] = 4
    n = number(a[2 : 2])
    restart
end
segment
byte a[8]
proc main(): word
    a[0 : 4] = 17
    n *= number(a[1 : 3])
    return n + integer(x * 4)
end
"""

def run(made):
    last = [made, *made["segments"]][-1]["debug"]
    _, ram, _ = execute(
        made["bytes"],
        made["kind"],
        bytes(4096),
        made["symbols"]["FN_MAIN"],
        last["done"],
        last["trap"],
        boot=made["debug"],
    )
    return read(ram, last["frames"]["main"]["result"])


class Segments(unittest.TestCase):
    def test_variables_survive(self):
        for opt in (0, 1, 2, "s"):
            with self.subTest(opt=opt):
                made = project(SHARED + FILL + ADD, opt=opt)
                self.assertEqual(len(programs(bytes(made["debug"]["tape"]))), 2)
                self.assertEqual(run(made), RESULT)

    def test_one_segment(self):
        text = SHARED + ADD.replace("data[i]", "i")
        self.assertEqual(run(project(text)), 45 + 1021 + 8 + 2)

    def test_parts_of_texts_and_fractions(self):
        """Each segment has procedures of its own for its arrays."""
        self.assertEqual(run(project(TEXTS)), 17 * 4 + 2)

    def test_every_segment_has_its_own_card(self):
        """Each fits, although all of them together would not."""
        filler = "".join(f"    total = total * {n} + n\n" for n in range(3, 14))
        big = FILL.replace("    restart", filler + "    restart")
        made = project(SHARED + 3 * big + ADD, opt=0)
        parts = [made, *made["segments"]]
        used = [p["link"]["capacity"] - p["link"]["free"] for p in parts]
        self.assertGreater(sum(used), 8192)
        run(made)

    def test_circuit(self):
        made = project(SHARED + FILL + ADD, kib=4)
        self.assertIsNone(difference(made, 25000))

    def test_monitor_leaves_the_variables(self):
        """It may change only the cells that the compilers use for a moment."""
        text = monitor()
        loader = text[: text.index(".org $0100")]
        found = {c.strip("[]") for c in re.findall(r"ST(?:\.\w)? (\S+)", loader)}
        found -= {"1"}
        self.assertEqual(found, {"A6", "A7", "$00", "$01", "$02", "$03"})
        made = project(SHARED + FILL + ADD)
        taken = {c for _, cells in shared(made).values() for c in cells}
        self.assertFalse(taken & {cell(n) for n in (0, 1, 2, 3, 30, 31)})
        # A step of one names its cell elsewhere.
        self.assertNotRegex(loader, r"K\.ST 1\nADD (?!A6|\[\$0[0-3]\])")
        self.assertIsNone(check(text).get("error"))

    def test_errors(self):
        for text, message in [
            (SHARED + "segment\nbyte n\n" + ADD[9:], "invalid or duplicate name n"),
            (SHARED + "segment\nproc n()\nend\n" + ADD[9:], "duplicate name n"),
            (SHARED + "segment\nbyte a\n", "missing main"),
            (SHARED + "proc main()\nend\n" + ADD, "main belongs to a segment"),
            (SHARED + ADD + 'segment\nimport "b.fast"\n', "expected import above"),
            (SHARED + FILL.replace("fill()\n    c", "extra()\n    c"), "extra"),
            (SHARED + "proc a()\n    fill()\nend\n" + FILL, "fill belongs to"),
            (SHARED + "proc a()\n    extra = 1\nend\n" + ADD, "extra"),
            (SHARED + "segment\nproc main()\nsegment\nend\n", "segment|end"),
        ]:
            with (
                self.subTest(message=message),
                self.assertRaisesRegex(ValueError, message),
            ):
                project(text)
        with self.assertRaisesRegex(ValueError, "a.fast:10: segments need the unharv"):
            project(SHARED + ADD, target="rom")

    def test_lines(self):
        """An error names the line of the whole source."""
        text = SHARED + FILL + ADD.replace("+ extra", "+ other")
        line = text.splitlines().index("    return sum + total + n + other") + 1
        with self.assertRaisesRegex(ValueError, f"a.fast:{line}: "):
            project(text)


def shared(made):
    """The global variables of the common part, with their cells."""
    frames = made["debug"]["frames"]["count"]["variables"]
    return {k: v for k, v in frames.items() if k in ("n", "total")}


if __name__ == "__main__":
    unittest.main()
