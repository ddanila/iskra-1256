"""break, continue and else if, compared with a Python model on every target."""

import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.fast.common import keyboard_source
from tools.fast.compiler import Compiler
from tools.fast.runtime import run
from tools.interactive.machines import compiled, screen, typed


def native(text):
    return screen(compiled(text)[1])


def interactive(text):
    return screen(typed(text)[1])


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
        body, names, want = Generator(seed).program()
        declare = "word n = 0\n" + "".join(f"byte {v}\n" for v in names)
        code = declare + "\n".join(body)
        text = f"proc main(): word\n{code}\nreturn n * 7 + v1\nend"
        for opt in range(3):
            stats = run(Compiler(text, opt), [])[0]
            self.assertEqual(stats["result"], want, (seed, opt, text))
        common = code + "\nprint n * 7 + v1"
        self.assertEqual(int(native(common)), want, common)
        self.assertEqual(int(interactive(common)), want, common)

    def test_random(self):
        # Most of the time goes to runner processes, so threads are enough.
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(self.compare, range(150)))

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
        shown = interactive(text)
        self.assertEqual(shown.split(), ["256", "300"])
        self.assertEqual(native(text), shown)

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
        shown = interactive(text)
        self.assertEqual(shown.split(), ["2", "3", "4"])
        self.assertEqual(native(text), shown)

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
                keyboard_source(word)
        with self.assertRaisesRegex(ValueError, "expected end"):
            Compiler("proc main(a: byte)\nif a\nelse if a\nend")

    def test_names_that_differ_only_by_case(self):
        for text in (
            "proc main()\nbyte total\nbyte Total\nend",
            "proc Show()\nend\nproc show()\nend\nproc main()\nend",
        ):
            with self.assertRaisesRegex(ValueError, "only by case"):
                Compiler(text)

    def test_equality(self):
        for test, hint in [("n = 1", "use =="), ("n <> 1", "!=")]:
            with self.assertRaisesRegex(ValueError, hint):
                Compiler(f"proc main(n: byte)\nif {test}\nend\nend")

    def test_not_means_zero(self):
        text = """proc main(a: byte, w: word): byte
    byte r = 0
    bool empty = not w
    if not a
        r += 1
    end
    if empty
        r += 2
    end
    if not (a and 3)
        r += 4
    end
    if not (integer(w) - 5)
        r += 8
    end
    if not empty and not (a == 7)
        r += 16
    end
    return r
end"""
        for a in (0, 3, 4, 7):
            for w in (0, 5, 256):
                want = (not a) + 2 * (not w) + 4 * (not a & 3) + 8 * (w == 5)
                want += 16 * bool(w and a != 7)
                for opt in range(3):
                    result = run(Compiler(text, opt), [a, w])[0]["result"]
                    self.assertEqual(result, want, (a, w, opt))


if __name__ == "__main__":
    unittest.main()
