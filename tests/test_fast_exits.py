"""break, continue and else if, compared with a Python model on every target."""

import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.fast.common import interactive
from tools.fast.compiler import Compiler
from tools.fast.runtime import run
from tools.interactive.console_rom import TOKENS
from tools.interactive.syntax.machine import session

from tests.test_fast_language import native


class Break(Exception):
    pass


class Continue(Exception):
    pass


class Generator:
    """Build a terminating random program as source lines and as a model."""

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.count = 0
        self.loops = 0

    def test(self, names):
        v, k = self.random.choice(names), self.random.randint(2, 4)
        r = self.random.randrange(k)
        return f"{v} mod {k} == {r}", lambda e: e[v] % k == r

    def block(self, depth, names, inside):
        parts = [self.statement(depth, names, inside) for _ in range(2)]

        def execute(e):
            for _, f in parts:
                f(e)

        return [row for rows, _ in parts for row in rows], execute

    def statement(self, depth, names, inside):
        kind = self.random.choice(["add", "if", "chain", "loop", "exit", "exit"])
        if kind == "loop" and depth and self.loops < 4:
            return self.loop(depth, names)
        if kind in ("if", "chain") and depth:
            test, check = self.test(names)
            a, fa = self.block(depth - 1, names, inside)
            b, fb = self.block(depth - 1, names, inside)
            if kind == "if":
                rows = [f"if {test}", *a, "else", *b, "end"]
                return rows, lambda e: (fa if check(e) else fb)(e)
            second, check2 = self.test(names)
            rows = [f"if {test}", *a, f"else if {second}", *b, "end"]
            return rows, lambda e: fa(e) if check(e) else check2(e) and fb(e)
        if kind == "exit" and inside:
            word, error = self.random.choice([("break", Break), ("continue", Continue)])
            test, check = self.test(names)

            def leave(e):
                if check(e):
                    raise error

            return [f"if {test}", word, "end"], leave
        k = self.random.randint(1, 9)

        def add(e):
            e["n"] += k

        return [f"n += {k}"], add

    def loop(self, depth, names):
        self.loops += 1
        self.count += 1
        v = f"v{self.count}"
        kind = self.random.choice(["for", "while", "repeat"])
        last = self.random.randint(1, 5)
        body, execute = self.block(depth - 1, [*names, v], True)

        def model(e):
            e[v] = 1 if kind == "for" else 0
            while kind == "repeat" or e[v] < last or kind == "for":
                if kind != "for":
                    e[v] += 1
                try:
                    execute(e)
                except Break:
                    return
                except Continue:
                    pass
                if e[v] == last and kind != "while":
                    return
                if kind == "for":
                    e[v] += 1

        if kind == "for":
            return [f"for {v} = 1 to {last}", *body, "end"], model
        head = f"while {v} < {last}" if kind == "while" else "repeat"
        tail = "end" if kind == "while" else f"until {v} == {last}"
        return [f"{v} = 0", head, f"{v} += 1", *body, tail], model

    def program(self):
        body, execute = self.loop(3, ["n"])
        e = {"n": 0}
        execute(e)
        names = [f"v{i}" for i in range(1, self.count + 1)]
        return body, names, e["n"] * 7 + e["v1"]


class Exits(unittest.TestCase):
    def compare(self, seed):
        """Return whether the program also fitted the keyboard machine."""
        body, names, want = Generator(seed).program()
        declare = "word n = 0\n" + "".join(f"byte {v}\n" for v in names)
        code = declare + "\n".join(body)
        text = f"proc main(): word\n{code}\nreturn n * 7 + v1\nend"
        for opt in range(3):
            stats = run(Compiler(text, opt), [])[0]
            self.assertEqual(stats["result"], want, (seed, opt, text))
        common = code + "\nprint n * 7 + v1"
        self.assertEqual(int(native(common)[0]), want, common)
        try:
            data = interactive(common, TOKENS)
            screen = session(data["contacts"] + [77])[0]
        except ValueError as exc:
            # The machine holds 99 lines of limited length.
            self.assertRegex(str(exc), "99 lines|source full|capacity")
            return False
        if "?5" in screen:
            return False  # Too many blocks or loops for the resident ROM.
        self.assertEqual(int(screen), want, common)
        return True

    def test_random(self):
        # Most of the time goes to runner processes, so threads are enough.
        with ThreadPoolExecutor(4) as pool:
            self.assertGreater(sum(pool.map(self.compare, range(150))), 50)

    def test_condition_after_break(self):
        # Testing the condition again would index past the array.
        text = """byte data[256]
word i = 0
while data[i] == 0
    i += 1
    if i > 255
        break
    end
end
print i
repeat
    i += 1
    if i == 300
        break
    end
until data[i mod 256] != 0
print i"""
        screen = session(interactive(text, TOKENS)["contacts"] + [77])[0]
        self.assertEqual(screen.split(), ["256", "300"])
        self.assertEqual(native(text)[0], screen)

    def test_origins(self):
        text = "word n\nwhile 1 == 1\nn += 1\nif n == 3\nbreak\nend\nend\nprint n"
        data = interactive(text, TOKENS)
        self.assertEqual(set(data["origins"].values()), set(range(2, 9)))
        self.assertIn("main.exit1", data["names"].values())

    def test_procedures(self):
        # Each procedure has its own state, so a call inside a loop is safe.
        text = """proc find(limit)
    for j = 1 to 9
        if j == limit
            break
        end
    end
    print j
end
for i = 2 to 9
    find(i)
    if i == 4
        break
    end
end"""
        screen = session(interactive(text, TOKENS)["contacts"] + [77])[0]
        self.assertEqual(screen.split(), ["2", "3", "4"])
        self.assertEqual(native(text)[0], screen)

    def test_descending(self):
        text = """proc main(a: byte): byte
    byte n = 0
    for i = 9 downto 0
        if i == a
            continue
        else if i + 7 < a
            break
        end
        n += i
    end
    return n * 10 + i
end"""
        for opt in range(3):
            for a, want in [(3, 420), (9, 351)]:
                stats = run(Compiler(text, opt), [a])[0]
                self.assertEqual(stats["result"], want & 255, (opt, a))

    def test_endless_return(self):
        # Only a break can lead to the end of an endless loop.
        text = """proc main(a: byte): byte
    while true
        a += 1
        while a < 9
            break
        end
        if a == 40
            return a
        end
    end
end"""
        for opt in range(3):
            self.assertEqual(run(Compiler(text, opt), [3])[0]["result"], 40)
        with self.assertRaisesRegex(ValueError, "missing return"):
            Compiler(text.replace("return a", "break"))

    def test_errors(self):
        for word in ("break", "continue"):
            with self.assertRaisesRegex(ValueError, "line 2: " + word + " outside"):
                Compiler(f"proc main()\n{word}\nend")
            with self.assertRaisesRegex(ValueError, "1: " + word + " outside"):
                native(word)
        with self.assertRaisesRegex(ValueError, "expected end"):
            Compiler("proc main(a: byte)\nif a\nelse if a\nend")


if __name__ == "__main__":
    unittest.main()
