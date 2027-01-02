"""Programs in segments, which the UnHarvard card holds one after another."""

import re
import unittest

from tools.fast.backend import cell
from tools.fast.cassette import programs
from tools.fast.monitor import monitor
from tools.fast.projects import build, check
from tools.fast.runtime import execute, read
from tools.fast.trace import compare, difference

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
    """What a program returns on its machine."""
    debug = made["debug"]
    last = [made, *made.get("segments", [])][-1]["debug"]
    _, ram, _ = execute(
        made["bytes"],
        made["kind"],
        bytes(4096),
        made["symbols"]["FN_MAIN"] if "tape" in debug else 0,
        last["done"],
        last["trap"],
        boot=debug if "tape" in debug else None,
    )
    return read(ram, last["frames"][last["ending"]]["result"])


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

    def test_rom(self):
        """One ROM can hold all segments, each procedure and table once."""
        made = project(SHARED + FILL + ADD, target="rom")
        self.assertEqual(run(made), RESULT)
        self.assertEqual(made["source"].count("fn_count:"), 1)
        self.assertNotIn("fn_count__2:", made["source"])
        self.assertIn("fn_fill:", made["source"])
        self.assertIsNone(compare(made, 400)["firstDifference"])
        debug = made["debug"]
        # A step in the second segment has a line and a procedure too.
        at = debug["pcs"][debug["done"]]
        self.assertEqual(at["proc"], debug["ending"])
        for opt in (0, 1, "s"):
            with self.subTest(opt=opt):
                self.assertEqual(
                    run(project(SHARED + FILL + ADD, target="rom", opt=opt)), RESULT
                )
        self.assertEqual(run(project(TEXTS, target="rom")), 17 * 4 + 2)

    def test_common_procedure(self):
        """A procedure of the common part is the same in each segment, whatever else the segment
        does with the tables."""
        text = """table steps = 1, 16, 255, 240
byte sum
proc walk(n: byte)
    while n != 0
        n -= 1
        sum += steps[n and 3]
        if sum and 1
            sum += 2
        else
            sum += 1
        end
    end
end
segment
proc main()
    walk(9)
    restart
end
segment
proc main(): byte
    for i = 0 to 1
        sum += steps[i] + steps[i + 1] + steps[i + 2] + steps[i xor 1] + steps[i xor 2]
        sum += steps[i] xor steps[i + 1] xor steps[i xor 3]
    end
    walk(7)
    return sum
end
"""
        made = project(text, target="rom")
        self.assertEqual(made["source"].count("fn_walk"), made["source"].count("fn_walk:") + 2)
        self.assertNotIn("fn_walk__2:", made["source"])
        self.assertEqual(run(made), run(project(text, target="unharvard")))

    def test_same_end(self):
        """Two procedures of one segment can end alike."""
        part = """proc {0}(from: byte)
    for i = 0 to 7
        if data[i] == from
            data[i] = {1}
        end
    end
end
"""
        text = "byte data[16]\nsegment\nproc main()\n    restart\nend\nsegment\n"
        text += part.format("one", 1) + part.format("two", 2)
        text += """proc main(): byte
    for i = 0 to 15
        data[i] = i
    end
    one(5)
    two(0)
    return data[0] * 16 + data[5]
end
"""
        for target in ("rom", "unharvard"):
            with self.subTest(target):
                self.assertEqual(run(project(text, target=target)), 2 * 16 + 1)

    def test_same_text(self):
        """Procedures of two segments that call different ones are different."""
        part = """segment
byte own
proc step()
    n += {0}
end
proc twice()
    step()
    step()
end
proc main(){1}
    twice()
    {2}
end
"""
        text = "byte n = 1\n" + part.format(5, "", "restart")
        text += part.format(9, ": byte", "return n")
        for target in ("rom", "unharvard"):
            with self.subTest(target):
                self.assertEqual(run(project(text, target=target)), 29)

    def test_round(self):
        """The last segment leads back to the first one in a ROM."""
        text = """byte rounds
word sum
segment
proc main()
    sum += 1
    restart
end
segment
proc main(): word
    rounds += 1
    sum += 10
    if rounds < 3
        restart
    end
    return sum
end
"""
        self.assertEqual(run(project(text, target="rom")), 33)

    def test_card(self):
        """A program can ask where it stands."""
        text = "proc main(): byte\nif unharvard\nreturn 1\nend\nreturn 2\nend\n"
        for target, value in (("unharvard", 1), ("rom", 2)):
            made = project(text, target=target)
            self.assertEqual(run(made), value)
            self.assertNotIn("BW1", made["source"])
        for text in (
            "byte unharvard\nproc main()\nend\n",
            "proc main()\nbyte unharvard = 1\nend\n",
            "proc unharvard()\nend\nproc main()\nend\n",
        ):
            with self.assertRaisesRegex(ValueError, "unharvard is a constant"):
                project(text)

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
