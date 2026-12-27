"""Small scene compiler contracts independent of the ROM and browser."""

import unittest
from tools.animation import compile_show, load, render
from tools.animation_check import verify
from tools.credits import listing


def scene(*layers, **opts):
    return {
        "art": {"dot": ["#"], "lit": ["#" * 32], "off": [""]},
        "shots": [dict(name="check", layers=list(layers), **opts)],
    }


class Animation(unittest.TestCase):
    def test_release(self):
        spec = load("eclipse")
        lines, writer = compile_show(spec)
        self.assertEqual(lines, listing("software/eclipse.txt").splitlines())
        # П7 reports ОШИБКА 1 and stores nothing for a label above М15.
        self.assertNotRegex("\n".join(lines), r"М(1[6-9]|[2-9]\d)")
        self.assertEqual(len(writer) - 2, 24)
        self.assertEqual(len(set(w.split('"')[1] for w in writer[1:-1])), 24)
        self.assertEqual(sum("ВВОДА" in l for l in lines), 1)
        self.assertTrue(any("=>STR(" in l for l in lines))
        self.assertTrue(any("И00>1ПЕРЕХ" in l for l in lines))
        frames = list(render(spec))
        self.assertEqual(len(frames), 804)
        self.assertEqual(frames[0][1], frames[-1][1])
        self.assertEqual(frames[0][1], b" " * 256)

    def test_sprite(self):
        spec = scene(
            dict(sprite="dot", pose="off", dx=1, y=0),
            dict(pan="dot", dx=-1, y=1),
            panY=[0, -1],
        )
        frames = [f for _, f in render(spec)]
        self.assertEqual([i for i, b in enumerate(frames[1]) if b == 118], [1, 63])
        self.assertEqual(frames[4][:32], b" " * 32)
        self.assertEqual(frames[32][:32], b" " * 32)
        self.assertEqual(frames[32][32], 118)
        self.assertIn("ПЕРЕХ П2", "".join(compile_show(spec)[0]))

    def test_wipes(self):
        for layer in (dict(invert=True), dict(to="lit")):
            spec = scene(dict(wipe="off", y=1, dx=-1, **layer), bounce=True)
            frames = [f[32:64] for _, f in render(spec)]
            self.assertEqual(frames[32], b"v" * 32)
            self.assertEqual(frames[1], b" " * 31 + b"v")
            self.assertEqual(frames[1], frames[-1])
            compile_show(spec)

    def test_damage(self):
        frame = b" " * 256
        full = b"\1" + b"\r\n".join([b" " * 32] * 8)
        partial = full[:137]
        stream = b"\x0e\x03" + full + partial + full
        frames = [("blank", frame)] * 2
        self.assertEqual(verify(stream, frames), [2, 273, 410])
        for bad in (
            stream[:-1],
            stream.replace(b" ", b"v", 1),
            stream.replace(b"\n", b" ", 1),
        ):
            with self.assertRaises(ValueError):
                verify(bad, frames)

    def test_reject(self):
        for bad in [
            scene(dict(pan="missing", dx=0, y=0)),
            scene(dict(pan="dot", dx=2, y=0)),
            scene(dict(wipe="dot", dx=0, y=2)),
            scene(dict(sprite="dot", dx=0, y=0), repeat=99),
        ]:
            with self.assertRaises(ValueError):
                compile_show(bad)
