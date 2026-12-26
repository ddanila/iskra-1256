"""Full firmware integration, with no external media or audio required."""
from fractions import Fraction
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tools.compatibility import SW, frames
from tools.console import KEYS, command, display, encode


class Media(unittest.TestCase):
    def session(self, lines, **options):
        with tempfile.TemporaryDirectory() as folder:
            screen = Path(folder) / "screen"
            env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
            if "ISKRA_TEST_FLOW" in os.environ:
                env["ISKRA_FLOW"] = os.environ["ISKRA_TEST_FLOW"]
            env.update({"ISKRA_" + k: str(v) for k, v in options.items()})
            run = subprocess.run(
                command(), input=b"".join(map(encode, lines)), capture_output=True,
                timeout=15, env=dict(env, ISKRA_FRAMES=str(screen)), check=False
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            text = display(run.stdout)
            self.assertNotIn("OШИБKA", text)
            return text, list(frames(screen))[-1]["rows"]

    def test_adc_transfer(self):
        # Print the four acquired strings before the demo's display routine.
        lines = (SW / "adc.txt").read_text().splitlines()
        lines = lines[:2] + [
            "#СЕЛЕКТ(3,12,128)", "#ПЕЧАТЬ(СА00,СА01,СА02,СА03,,)", "#СЕЛЕКТ(3,5,64)"
        ] + lines[lines.index("#П01"):lines.index("#П02")] + ["СЧЕТ"]
        with tempfile.TemporaryDirectory() as folder:
            capture = Path(folder) / "samples"
            paper = Path(folder) / "paper"
            raw = b"".join(((i * 13) % 501).to_bytes(2, "big") for i in range(512))
            capture.write_bytes(raw)
            self.session(lines, ADC=capture, PRINTER=paper)
            # Device 12 inserts line breaks after each 128-byte row.
            self.assertEqual(paper.read_bytes(), b"".join(
                raw[i:i+128] + b"\n\r" for i in range(0, len(raw), 128)))

    def test_sizes(self):
        for kib in (4, 8, 16, 32, 48, 64):
            _, rows = self.session((SW / "factory-07.txt").read_text().splitlines(), RAM_KIB=kib)
            self.assertIn(f" - {kib} KБAЙT", "\n".join(rows))

    def test_island_cold_load_and_move(self):
        with tempfile.TemporaryDirectory() as folder:
            image = Path(folder) / "island.tap"
            lines = (SW / "treasure-island.txt").read_text().splitlines()
            self.session(lines[:lines.index("СЧЕТ")] + ["ВЫВОДП(,)"], TAPE_OUT=image)
            raw = image.read_bytes()
            self.assertEqual(len(raw) % 256, 0)
            self.assertEqual(raw[:2], b"\x01\x1f")
            self.assertEqual(raw[-256], 0x1C)
            self.assertIn(0x17, raw[-256:])
            _, rows = self.session(["ВВОДП(,)", "СЧЕТ", "123", "@06060202"], TAPE_IN=image)
            self.assertTrue(rows[2].startswith("  *"))
            self.assertIn("Ж KЛAД", rows[14])

    def test_string_rewind(self):
        with tempfile.TemporaryDirectory() as folder:
            _, rows = self.session(
                ['"TEST"=>СА01', 'ВЫВОДА(,СА01,1)', 'F04(2)', 'ВВОДА(,СА02,1)', 'ПЕЧАТЬ(СА02,)'],
                TAPE_OUT=Path(folder) / "data.tap",
            )
            self.assertIn("TEST", rows)

    def test_island_victory_and_next_round(self):
        lines = (SW / "treasure-island.txt").read_text().splitlines()
        route = "33333333333336666936666699336936666666666636666699399336"
        text, rows = self.session(lines + ["@" + "".join("0" + d for d in route)])
        result = text.rsplit(":CЧET", 1)[1]
        self.assertIn("KЛAД BЗЯT !!!", result)
        self.assertIn("HA ПOЛE MИH :  40", result)
        self.assertTrue(rows[0].startswith("*"))

    def test_photographed_games(self):
        def game(name):
            return (SW / (name + ".txt")).read_text().splitlines()

        _, rows = self.session(game("ochko") + ["ДА"])
        self.assertIn("475.00", "".join(rows))
        # A hand played from an original cassette, docs/games.md#ochko.
        listing = game("ochko")
        hand = "212432255 ДА 100 2 4 5 9 2".split()
        text, rows = self.session(listing[:listing.index("СЧЕТ") + 1] + hand)
        scores = re.findall(r"MAЭCTPO +(\d+) OЧKOB", text)
        self.assertEqual(scores, ["4", "8", "11", "18", "27"])
        self.assertIn("ИCПЫTAЙTE CBOE CЧACTЬE, ГOCПOДA", [row.strip() for row in rows])
        _, rows = self.session(game("pong") + ["@01"], RALLY=1)
        self.assertIn("1:  0", "".join(rows))
        race = game("bega")
        _, rows = self.session(race[:race.index("СЧЕТ")+1] + ["1256", "9", "2", "1", "<", "3", "0"])
        self.assertIn("BЫИГPABШИX БИЛETOB      5", "".join(rows))

        snake = game("piton")[:-1]
        _, rows = self.session(snake + ["@" + "01"*4 + "04"*14], RAM_KIB=8)
        self.assertEqual(rows[11].strip(), "ЖЖЖ                      9")
        text, rows = self.session(snake + ["@" + "06"*33, "Н"], RAM_KIB=8)
        self.assertIn("BPEЗAЛИCЬ B CTEHKУ", text)
        self.assertIn("ЗAИГPAЛCЯ", "".join(rows))

    def test_vocabulary(self):
        source = (SW / "vocabulary.txt").read_text().splitlines()
        source = source[:source.index("СЧЕТ") + 1]
        words = [re.match(r'#"([^*]+)\*([^#]+)#', line).groups() for line in source[3:23]]

        def grade(mode, mistakes):
            # Follow the printed generator with exact arithmetic to know each question.
            state, seen, lines = Fraction(0), [], source + ["@51", str(mode)]

            def draw(span):
                nonlocal state
                state = (state * 5 + Fraction("0.1122334791")) % 1
                return int(state * Fraction(span)) + 1

            for question in range(20):
                word = draw("19.99999")
                while word in seen:
                    word = draw("19.99999")
                seen.append(word)
                english, russian = words[word - 1]
                backwards = mode == 3 or mode == 4 and draw("1.999999") == 2
                if question < mistakes:
                    lines += ["X", "@51"]
                else:
                    answer = english if backwards else russian
                    lines.append("@" + "".join(f"{KEYS[c]:02x}" for c in answer) + "51")
            text, _ = self.session(lines + ["@51"] * bool(mistakes), RAM_KIB=8, LONG_RUN=1)
            text = text.rsplit(":CЧET", 1)[1]
            self.assertEqual(text.count("ИЗBИHИTE"), mistakes)
            return re.search("OЦEHKA: (\\S+)", text)[1]

        self.assertEqual(grade(2, 0), "OTЛИЧHO")
        self.assertEqual(grade(3, 2), "XOPOШO")
        self.assertEqual(grade(4, 8), "УДOBЛETBOPИTEЛЬHO")
        self.assertEqual(grade(2, 9), "ПЛOXO")

    def test_crane_logic(self):
        # Start after the ADC read and stop before the DAC write, docs/compatibility.md.
        source = (SW / "crane.txt").read_text().splitlines()[:54]
        outputs = [f"{i + 10}=>И0{i}" for i in range(6)]
        for pressed, expected in {1: "000000", 3: "000010", 4: "010000", 6: "100101"}.items():
            inputs = [f'"{int(i == pressed)}"=>СА0{i}' for i in range(1, 7)]
            text, _ = self.session(source + outputs + inputs + [
                "СЧЕТ 3", "ПЕЧАТЬ(" + ",".join(f"СА1{i}" for i in range(6)) + ",)"])
            printed = text.rsplit("CA15,)", 1)[1].split(":")[0]
            self.assertEqual("".join(printed.split()), expected)

    def test_device_12(self):
        with tempfile.TemporaryDirectory() as folder:
            paper = Path(folder) / "print.bin"
            _, rows = self.session([
                'СЕЛЕКТ(3,12,136)', 'ПЕЧАТЬ("ABC",)', 'ПЕЧАТЬ("X",,)',
                'СЕЛЕКТ(3,5,64)', 'ПЕЧАТЬ("CRT",)',
            ], PRINTER=paper)
            self.assertEqual(paper.read_bytes(), b"ABC\n\rX")
            self.assertIn("CRT", rows)
            self.assertNotIn("ABC", rows)
