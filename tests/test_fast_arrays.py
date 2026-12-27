"""Word and integer arrays: storage, conversions, indices and errors."""

import random
import unittest

from tools.fast.compiler import Compiler
from tools.fast.runtime import run


class Arrays(unittest.TestCase):
    def check(self, src, want, args=()):
        for opt in range(3):
            stats, ram, _ = run(Compiler(src, opt), list(args))
            self.assertEqual(stats["result"], want, (opt, src))
        return ram

    def test_layout(self):
        ram = self.check(
            """byte before[256]
word a[128]
proc main(i: byte): word
    before[255] = 7
    a[0] = 0x1234
    a[i] = 0xabcd
    a[i] += 0x0133
    return a[127] + before[255]
end""",
            0xAD07,
            [127],
        )
        self.assertEqual(ram[512:514], bytes([0x34, 0x12]))
        self.assertEqual(ram[512 + 254 : 512 + 256], bytes([0x00, 0xAD]))

    def test_signed(self):
        for a, b in [(-300, 5), (300, -5), (-32768, 32767), (-1, -1)]:
            self.check(
                """integer v[8]
proc main(x: integer, y: integer): integer
    v[2] = x
    v[3] = y
    if v[2] < v[3]
        return v[3] - v[2]
    end
    v[4] = -100
    return v[2] + v[4]
end""",
                wrap(b - a if a < b else a - 100),
                [a, b],
            )

    def test_sort(self):
        # A move list ordered by score, as a search needs it.
        source = """integer score[32]
byte move[32]
proc sort(count: byte)
    for i = 1 to 31
        if i >= count
            break
        end
        integer key = score[i]
        byte item = move[i]
        byte j = i
        while j > 0
            if score[j - 1] >= key
                break
            end
            score[j] = score[j - 1]
            move[j] = move[j - 1]
            j -= 1
        end
        score[j] = key
        move[j] = item
    end
end
proc main()
    sort(32)
end"""
        values = random.Random(1).sample(range(-32768, 32768), 32)
        for opt in range(3):
            c = Compiler(source, opt)
            ram = bytearray(4096)
            for i, n in enumerate(values):
                ram[256 + 2 * i : 258 + 2 * i] = (n & 65535).to_bytes(2, "little")
                ram[512 + i] = i
            after = run(c, [], ram)[1]
            order = sorted(range(32), key=lambda i: -values[i])
            self.assertEqual(list(after[512:544]), order, opt)

    def test_nested_and_calls(self):
        self.check(
            """word a[16]
byte b[16]
word total
proc next(): word
    total += 1000
    return total
end
proc main(i: byte): word
    b[i] = 9
    a[b[i]] = next()
    a[byte(next() / 1000)] = next()
    return a[9] + a[3] + a[b[i]]
end""",
            4000,
            [3],
        )

    def test_errors(self):
        for body, message in [
            ("word a[129]", "word array of 1..128"),
            ("integer a[0]", "integer array of 1..128"),
            ("word a[4]\na[4] = 1", "out of range"),
            ("word a[4]\nword i\na[i] = 1", "expected byte index"),
            ("word a[4]\nbyte x = a[1]", "narrowing"),
            ("word a[4]\ninteger x = a[1]", "explicit conversion"),
            ("integer a[4]\nword x = a[1]", "explicit conversion"),
            ("word a[4]\nword x = a", "aggregate"),
            ("word a[4]\na = 1", "read-only"),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, message):
                Compiler(f"proc main()\n{body}\nend")


def wrap(n):
    return (n + 32768) % 65536 - 32768


if __name__ == "__main__":
    unittest.main()
