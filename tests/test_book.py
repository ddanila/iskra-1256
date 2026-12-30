"""Check the printed answers, chapter navigation and exercises on П7."""

import calendar
import json
import os
import re
import subprocess
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree
from unittest.mock import patch

from tools import book, print_html
from tools.book_plates import ERRORS, plate
from tools.circuit import OUT, image
from tools.distribution import memory, terminal


class BookTests(unittest.TestCase):
    def test_card(self):
        html = book.sheet(book.BOOK / "card.md", {}, {"card": "01"})
        self.assertIn('class="card"', html)
        self.assertIn("<td>выражение =&gt; А00</td>", html)
        self.assertIn("<footer>", html)
        self.assertNotIn("|---", html)

    def test_inventory(self):
        rules = book.inventory()
        self.assertEqual(rules["err25"]["scan"], "73")
        self.assertEqual(rules["err52"]["scan"], "74")
        self.assertNotIn("err24", rules)
        self.assertEqual(rules["quoted"]["form"], '"…"')

    def test_replay(self):
        transcript = ":1/0=>A00\r\n\tOШИБKA 25\r\n:7*8=>A00\r\n= 56.000000\r\n:"
        record = {"result": ["ОШИБКА 25", "= 56.000000"]}
        book.compare("trial", record, transcript)
        for bad in [
            transcript[:-1],
            transcript.replace("25", "26"),
            transcript.replace("56.", "57."),
        ]:
            with self.assertRaises(ValueError):
                book.compare("trial", record, bad)

    def test_whitespace_and_exponent(self):
        self.assertEqual(
            book.outputs(":CЧET \r\n   * \n\r 1.0737418E+09\n\r:"),
            ["   *", " 1.0737418E+09"],
        )
        with self.assertRaises(ValueError):
            book.compare("trial", {"result": ["1.0000000"]}, ":1.0000000\r\n:")

    def test_keyboard_replies(self):
        transcript = ":CЧET \r\n?3\r\n?4\r\n 5.0000000\n\r:"
        record = {"result": ["?3", "?4", " 5.0000000"]}
        book.compare("trial", record, transcript)
        with self.assertRaises(ValueError):
            book.compare("trial", record, transcript.replace("?4", "4"))

    def test_exercise_links(self):
        record = {"lines": ["№ Н=>А00"], "credit": "test", "result": ["?3"]}
        html = book.example("trial", record)
        self.assertIn("#workbench", html)
        self.assertIn("№ Н=&gt;А00", html)
        self.assertIn('aria-controls="answer-trial"', html)
        self.assertIn('id="answer-trial"', html)
        manual = book.example("trial", dict(record, scan=53))
        self.assertIn("?program=trial", manual)
        self.assertNotIn("#workbench", manual)

    def test_edited_translation(self):
        with (
            TemporaryDirectory() as d,
            patch.object(book, "OUT", Path(d)),
            patch.object(book, "BOOK", Path(d)),
        ):
            page = Path(d) / "lesson.md"
            page.write_text("# Пример\n\n<!-- example: demo -->\n")
            target = Path(d) / "en" / page.name
            target.parent.mkdir()
            digest = book.hashlib.sha256(page.read_bytes()).hexdigest()
            target.write_text(
                f"<!-- source-sha256: {digest} -->\n# Example\n\n<!-- example: demo -->\n"
            )
            book.translations([page])
            target.write_text(target.read_text().replace("demo", "different"))
            with self.assertRaises(ValueError):
                book.translations([page])

    def test_chapter_order(self):
        with TemporaryDirectory() as d:
            first, next_page = Path(d) / "first.md", Path(d) / "more.md"
            first.write_text("# 1. Начало")
            next_page.write_text("# 2. Продолжение")
            self.assertEqual(book.chapters([first, next_page]), {"first": 1, "more": 2})
            with self.assertRaises(ValueError):
                book.chapters([next_page, first])

    def test_grouped_rules(self):
        entries = book.reference_entries([Path("ref-jump.md"), Path("ref-loop.md")])
        self.assertEqual(entries["equal"], entries["jump"])
        self.assertEqual(entries["end-loop"], entries["loop"])

    def test_timed_stop(self):
        record = {
            "lines": ["СЧЕТ ~30"],
            "credit": "test",
            "result": ["ОСТАНОВ"],
            "scan": 52,
        }
        html = book.example("trial", record)
        self.assertNotIn("~30", html)
        self.assertNotIn('class="copy"', html)
        self.assertIn("?program=trial", html)

    def test_index_links(self):
        pages = sorted((book.BOOK / "ru").glob("*.md"), key=book.page_order)
        records = json.loads((book.BOOK / "examples.json").read_text())
        index = book.alphabetical(pages, records)
        for stem in ("16-five", "ref-real", "24-grid", "ref-call"):
            n = pages.index(book.BOOK / "ru" / f"{stem}.md") + 1
            number = "—" if stem.startswith("ref-") else str(n)
            self.assertIn(f'href="#{stem}">{number}</a>', index)
        self.assertLess(index.index("Ошибка 7"), index.index("Ошибка 13"))
        self.assertIn("Вложенные циклы", index)
        self.assertIn("Условный переход", index)

    def test_prose_about_numbers(self):
        lost = book.outputs(terminal(["1-3=>И00", "ПЕЧАТЬ(И00,)"]))
        self.assertEqual(lost, ["=-2.0000000", "  2"])
        for order in ("E+3", "E3", "E03"):
            self.assertEqual(
                book.outputs(terminal([f"2.4{order}=>А00"])), ["ОШИБКА 1"], order
            )

    def test_prose_about_dialog(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        name = [*records["name"]["lines"][:-1], "НОВОСИБИРСК"]
        for setup, title in {
            (): "ГОРОД НОВОСИБИ",
            ("СЕЛЕКТ(1,16,3)",): "ГОРОД НОВОСИБИРСК",
        }.items():
            self.assertEqual(book.outputs(terminal([*setup, *name]))[-1], title)
        wrong = ["12.345=>А00", "ПЕЧАТЬ(А00)", "ПЕЧАТЬ(А00(3,2),)"]
        self.assertEqual(book.outputs(terminal(wrong))[1:], ["ОШИБКА 1"] * 2)
        table = [s.replace("1,3)", "1,12)") for s in records["columns"]["lines"]]
        rows = book.outputs(terminal(table))
        self.assertEqual(len({row.index(".") for row in rows}), 1)
        self.assertEqual(rows[7].split(), ["8", "10.00"])

    def test_prose_about_programs(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        rows = book.outputs(terminal(["5=>А01", "А01ЗН=>А02", "-А01=>А03"]))
        self.assertEqual(rows, ["= 5.0000000", "=-5.0000000", "ОШИБКА 1"])
        # Position 66 is past the end of a 64-character line.
        curve = [s.replace("А00^2", "4*А00^2") for s in records["curve"]["lines"]]
        rows = [s for s in book.outputs(terminal(curve)) if s]
        self.assertEqual((rows[0], rows[-1]), ("*", "*"))
        # The second program must replace the first, not follow it.
        both = records["calendar"]["lines"] + records["month"]["lines"]
        self.assertEqual(book.outputs(terminal(both))[-1], " 26 27 28 29")
        # A shorter program gets past this memory check, so run the whole listing.
        life = (book.ROOT / "software/life.txt").read_text().splitlines()
        life = life[: life.index("СЧЕТ") + 1]
        rows = book.outputs(terminal(life))
        self.assertEqual(rows[-2:], ["ОШИБКА 20", "1 СЕЛЕКТ(1,62,100)"])

    def test_prose_about_iskra125(self):
        for line in ("№ Н+Н+Н=>А03", "№ 7=>А00=>А01", "№ 100И00", "№ F00"):
            self.assertEqual(book.outputs(terminal([line])), ["ОШИБКА 1"], line)

    def test_prose_about_errors(self):
        loop = ["№ ЦИКЛ(И00,1,300)", "№ ЦИКЛ*", "СЧЕТ"]
        rows = book.outputs(terminal(loop))
        self.assertEqual(rows, ["ОШИБКА 22", "2 ЦИКЛ*"])
        self.assertEqual(book.outputs(terminal(["300=>И00"])), ["ОШИБКА 31"])
        self.assertEqual(book.outputs(terminal(["№ А00>0ПЕЧАТЬ(А00,)"])), ["ОШИБКА 1"])
        skip = ["№ А00<0ПЕРЕХ М01", "№ А00=0ПЕРЕХ М01", "№ ПЕЧАТЬ(А00,)", "№ М01"]
        for value, rows in (("5", [" 5.0000000"]), ("0", []), ("5ЗН", [])):
            text = terminal([*skip, f"{value}=>А00", "СЧЕТ 1"])
            self.assertEqual(book.outputs(text)[1:], rows)
        for digits, free in ((4, 3063), (12, 3051)):
            text = terminal([f"СЕЛЕКТ(2,{digits},3)", "ЛИСТ"])
            self.assertEqual(memory(text), free)
        # Each page named in the error table must mention its error.
        examples = json.loads((book.BOOK / "examples.json").read_text())
        for code, stem in ERRORS.items():
            page = (book.BOOK / f"ru/{stem}.md").read_text()
            for key in re.findall(r"example: ([\w-]+)", page):
                page += "\n".join(map(str, examples[key]["result"]))
            self.assertRegex(page, rf"(?i)ошибк[аиу] {code}\b")

    def test_prose_about_reference(self):
        for line, error in {
            "0HIP=>А00": 1,
            "-А01=>А00": 1,
            "№ А00<=2ПЕРЕХ М00": 1,
            "№ А00>=2ПЕРЕХ М00": 1,
            "№ А00<>2ПЕРЕХ М00": 1,
            "ПЕЧАТЬ(А00)": 1,
            "ПЕЧАТЬ(А00(3,2),)": 1,
            "2ARCSIN=>А00": 28,
            "2ARCCOS=>А00": 28,
            "STR(СА00,7,5)=>СА01": 34,
        }.items():
            self.assertEqual(book.outputs(terminal([line])), [f"ОШИБКА {error}"], line)
        day = ["№ НС=>СА00", "№ ПЕЧАТЬ(СА00,)", "СЧЕТ", "ПОНЕДЕЛЬНИК"]
        self.assertEqual(book.outputs(terminal(day))[-1], "ПОНЕДЕЛЬ")

    def test_edition(self):
        with TemporaryDirectory() as d, TemporaryDirectory() as out:
            old, new = (Path(p) / "iskra-p7-ru.html" for p in (d, out))
            new.write_text(f"<b>{book.edition()}</b> new")
            with patch.object(book, "OUT", Path(out)):
                book.check_edition(d)
                old.write_text("<b>Пробное издание</b> old")
                book.check_edition(d)
                old.write_text(new.read_text())
                book.check_edition(d)
                old.write_text(f"<b>{book.edition()}</b> old")
                with self.assertRaises(ValueError):
                    book.check_edition(d)

    def test_printing_pause(self):
        def steps(select):
            lines = [select, "№ ЦИКЛ(И00,1,8)", "№ ПЕЧАТЬ(И00,)", "№ ЦИКЛ*", "СЧЕТ"]
            proc = subprocess.run(
                book.command(),
                input=b"".join(map(book.encode, lines)),
                capture_output=True,
                check=True,
                timeout=60,
                env=dict(os.environ, ISKRA_RAM_KIB="4", ISKRA_LONG_RUN="1"),
            )
            return int(re.search(rb"after (\d+) instructions", proc.stderr)[1])

        plain, short, long = map(
            steps, ("СЕЛЕКТ(0,0,0)", "СЕЛЕКТ(0,0,5)", "СЕЛЕКТ(0,1,0)")
        )
        self.assertAlmostEqual((long - plain) / (short - plain), 2, delta=0.05)

    def test_tape_names(self):
        save = ["№ 3=>А00", 'ВЫВОД П("ОПЫТ",)', "СБРОС", "№ 4=>А00"]
        save += ["№ П10", "№ 5=>А01", 'ВЫВОД П("КОРЕНЬ",)', "ВЫВОД П(,П10)"]
        show = ["ПРОГР", "ЛИСТ"]
        with TemporaryDirectory() as d:
            tape = Path(d) / "a.tap"
            terminal(save, dest=tape)
            text = terminal(['ВВОД П("КОРЕНЬ",)', *show], source=tape)
            self.assertIn("4=>", text)
            self.assertNotIn("3=>", text)
            text = terminal(["F05(1,2)", "ВВОД П(,)", *show], source=tape)
            self.assertNotIn("4=>", text)
            self.assertIn("5=>", text)

    def test_prose_about_jumps(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        wrong = [s.replace("=20П", "<20П") for s in records["equal"]["lines"]]
        self.assertEqual(book.outputs(terminal(wrong)), ["?20", "НЕТ", "?19.9", "ДА"])
        home, away = '№ ПЕЧАТЬ("ДОМА",)', '№ ПЕЧАТЬ("ТАМ",)'
        for target, result in {"П01": ["ТАМ", "ДОМА"], "М01": ["ТАМ"]}.items():
            # The second subroutine marks the end of the first.
            tail = ["№ П02", home] if target == "П01" else []
            lines = [f"№ ПЕРЕХ {target}", home, f"№ {target}", away, *tail, "СЧЕТ"]
            self.assertEqual(book.outputs(terminal(lines)), result)
        # Without a separate path for the first roller zero stays the minimum.
        lines = ["№ 5=>А00", "№ А00>А02ПЕРЕХ М01", "№ А00=>А02", "№ М01"]
        self.assertEqual(
            book.outputs(terminal([*lines, "№ ПЕЧАТЬ(А02,)", "СЧЕТ"])), [" 0.0000000"]
        )

    def test_prose_about_precision(self):
        four, eight = "СЕЛЕКТ(2,4,3)", "СЕЛЕКТ(2,8,32)"
        for lines, result in [
            (["30.5ГР=>А00", "30.50ГР=>А00"], ["= 0.5381431"] * 2),
            ([four, "PI=>А00", "2/3=>А00"], ["= 3.141", "= 0.666"]),
            (
                [four, "2815/256=>А00", eight, "PI=>А00", "2^210=>А00", "2*2^209=>А00"],
                ["= 11.00", "= 3.1415926", "ОШИБКА 28", "= 1.6455045E+63"],
            ),
        ]:
            self.assertEqual(book.outputs(terminal(lines)), result)

    def test_prose_about_memory_and_text(self):
        self.assertEqual(memory(terminal(["СЕЛЕКТ(2,8,3)", "ЛИСТ"])), 2912 + 145)
        label = '"ИСКРА1256"=>СА00'
        printed = "ПЕЧАТЬ(СА00,)"
        self.assertEqual(book.outputs(terminal([label, printed])), ["ИСКРА125"])
        for move, result in {
            ("STR(СА00,6,4)=>STR(СА00,7,4)",): "ИСКРА11111",
            (
                "STR(СА00,6,4)=>STR(СА01,2,4)",
                "СА01=>STR(СА00,6,5)",
            ): "ИСКРА 1256",
        }.items():
            lines = ["СЕЛЕКТ(1,20,10)", label, *move, printed]
            self.assertEqual(book.outputs(terminal(lines)), [result])

    def test_printed_page_numbers(self):
        pages = [Path(f"{s}.md") for s in ("01-a", "ref-b", "ref-c", "ref-d", "zz-e")]
        dests = """Page  Destination                 Name
   2 [ XYZ    0  842 null      ] "ref-b"
   2 [ XYZ   48  310 null      ] "ref-c"
   3 [ XYZ   48  500 null      ] "ref-d"
   5 [ XYZ    0  842 null      ] "zz-e"
"""
        with patch.object(book.subprocess, "check_output", return_value=dests):
            printed = book.layout(pages, "book.pdf", 5)
            self.assertEqual(list(printed.values()), [1, 2, 2, 3, 5])
            self.assertEqual(book.numbering(pages, printed)["ref-c"], "02")
            with self.assertRaises(ValueError):
                book.layout(pages[:1], "book.pdf", 2)
            # The index link must agree with the page count.
            with self.assertRaises(ValueError):
                book.layout(pages, "book.pdf", 6)
        self.assertEqual(book.numbering(pages)["zz-e"], "—")

    def test_inspection_repeated_runs(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        lines = records["inspection"]["lines"]
        script = lines[: lines.index("СЧЕТ")]
        expected = []
        for batch, report in [
            ("20.2 20.1 20 19.9 19.8", [" 20.000000 19.800000", " 20.200000  2"]),
            ("20 20 20 20 20", [" 20.000000 20.000000", " 20.000000  0"]),
            ("20.1 19.9 20.1 19.9 20", [" 20.000000 19.900000", " 20.100000  0"]),
            ("21 22 18 19 24", [" 20.800000 18.000000", " 24.000000  5"]),
        ]:
            script.extend(["СЧЕТ", *batch.split()])
            expected.extend("?" + value for value in batch.split())
            expected.extend(report)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        proc = subprocess.run(
            book.command(),
            input=b"".join(map(book.encode, script)),
            capture_output=True,
            check=True,
            timeout=20,
            env=dict(env, ISKRA_RAM_KIB="4"),
        )
        self.assertEqual(book.outputs(book.display(proc.stdout)), expected)

    def test_hardware_illustrations(self):
        for name in ("desk", "head"):
            drawing = ElementTree.fromstring(plate(name, book.DAC))
            self.assertEqual(drawing.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertTrue(drawing.get("aria-label"))
            self.assertIsNone(drawing.find(".//{*}image"))
            if name == "desk":
                caps = drawing.findall(".//{*}g[@transform]")
                self.assertEqual(len(caps), 110)
                self.assertEqual(sum("+" in list(cap.itertext()) for cap in caps), 2)

    def test_book_keyboard_and_diagnostics(self):
        keyboard = plate("keyboard", book.DAC)
        switches = re.findall(r'data-switch="(\d+)"', keyboard)
        self.assertCountEqual(map(int, switches), range(1, 111))
        for page in set(re.findall(r'data-page="([^"]+)"', keyboard)):
            self.assertTrue((book.BOOK / "ru" / (page + ".md")).exists(), page)
        pages = dict(re.findall(r'data-switch="(\d+)" data-page="([^"]+)"', keyboard))
        for page, keys in {
            "ref-reset": (108, 110),
            "ref-log": (40, 41, 42),
            "ref-slice": (55,),
            "ref-step": (92, 106),
        }.items():
            for key in keys:
                self.assertEqual(pages[str(key)], page)
        tables = plate("errors-1", book.DAC) + plate("errors-2", book.DAC)
        numbers = [int(rule[3:]) for rule in book.inventory() if rule.startswith("err")]
        self.assertEqual(
            list(map(int, re.findall(r"<tr><td>(\d+)</td>", tables))), numbers
        )

    def test_edit_lesson(self):
        self.assertEqual(memory(terminal(["ЛИСТ"])), 2912)
        short = ["№ 3=>А00", "№ ПЕЧАТЬ(А00,)"]
        self.assertEqual(memory(terminal([*short, "ЛИСТ"])), 2907)
        edited = [
            *short,
            "ПРОГР 1",
            "№ А00*2=>А00",
            "РЕД 2",
            "@4f",
            "№ А00*3=>А00",
            "СЧЕТ",
        ]
        self.assertEqual(book.outputs(terminal(edited))[-1], " 9.0000000")

    def test_prose_about_the_current_place(self):
        short = ["№ 3=>А00", "№ ПЕЧАТЬ(А00,)"]
        shown = terminal([*short, "ПРОГР", "ЛИСТ"]).translate(book.GLYPHS)
        page = (book.BOOK / "ru/33-list.md").read_text()
        for row in re.findall(r"^    (?!№)(.+)$", page, re.M):
            self.assertIn(row.strip(), shown)
        added = "№ ПЕЧАТЬ(А01,)"
        stopped = ["№ 6=>А00", "№ СТОП", *short, "СЧЕТ"]
        for start, place in (
            (short, 3),
            ([*short, "ПРОГР 1"], 2),
            ([*short, "СЧЕТ 1СТОП"], 1),
            (stopped, 1),
        ):
            text = terminal([*start, added]).translate(book.GLYPHS)
            self.assertIn(f":{place} ПЕЧАТЬ(А01,)", text)
        for line, error in {
            "ВЫВОД П(,)": 43,
            "ВВОД П(,)": 43,
            "ВЫВОД П()": 1,
            "ВВОД П()": 1,
        }.items():
            rows = book.outputs(terminal([*short, line]))
            self.assertEqual(rows, [f"ОШИБКА {error}"], line)

    def test_rejected_layout(self):
        # The lesson runs only on a machine that has never held a program.
        large, one = "СЕЛЕКТ(1,255,255)", "№ 3=>А00"
        self.assertIn("ОШИБКА 20", book.outputs(terminal([large])))
        rom = image("p7")
        for lines in ([one, large], [one, "СБРОС", large]):
            contacts = b"".join(map(book.encode, lines))
            runs = [
                subprocess.run(
                    [OUT / f"library-{engine}", "0", "0", "0", "4", "1000000", "0"],
                    input=rom + contacts,
                    capture_output=True,
                    check=True,
                    timeout=180,
                ).stdout.decode()
                for engine in ("reference", "edge")
            ]
            self.assertEqual(*runs)
            self.assertTrue(runs[0].rstrip().endswith("S 1000000 budget"))
        stored = [one, "СЕЛЕКТ(1,62,100)", "1=>А00", "СБРОС"]
        self.assertEqual(book.outputs(terminal(stored)), ["ОШИБКА 2"] * 2)

    def test_editing_after_an_error(self):
        program = ["№ 3=>А00", "№ А00*2=>А00", "№ ПЕЧАТЬ(А00,)"]
        typo = [*program, "РЕД 2", "@4f", "№ А00*=>А00"]
        rows = book.outputs(terminal([*typo, "№ А00*3=>А00", "СЧЕТ"]))
        self.assertEqual(rows[-1], " 9.0000000")
        self.assertIn("2 ПEЧATЬ(A00,)", terminal([*typo, "ПРОГР", "ЛИСТ"]))
        stopped = ["№ ЦИКЛ(И00,1,2)", "СЧЕТ", "№ ЦИКЛ*", "ПРОГР", "ЛИСТ"]
        self.assertIn("2 ЦИKЛ(И00,1,2)", terminal(stopped))

    def test_insertion_point(self):
        program = ["№ 1=>А00", "№ 2=>А01", "№ 3=>А02"]
        listing = ["ПРОГР", "ЛИСТ"]
        added = "№ ПЕЧАТЬ(А02,)"
        loop = ["№ ЦИКЛ(И00,0.3,1)", "№ ПЕЧАТЬ(И00,)", "№ ЦИКЛ*", "СЧЕТ ~30"]
        for start in ([*program, "СЧЕТ 1СТОП"], loop):
            self.assertIn("1 ПEЧATЬ", terminal([*start, added]))
            text = terminal([*start, "ПРОГР 1", added])
            self.assertIn("2 ПEЧATЬ", text)
        edit = [*program, "РЕД 1", "@4f", "№ 5=>А00"]
        rows = book.outputs(terminal([*edit, added, "СЧЕТ"]))
        self.assertEqual(rows[-1], " 0.0000000")
        rows = book.outputs(terminal([*edit, *listing, added, "СЧЕТ"]))
        self.assertEqual(rows[-1], " 3.0000000")
        # A longer program needs ЛИСТ until the free memory appears.
        long = ["№ 1=>А00"] * 20 + ["РЕД 1", "@51", *listing]
        self.assertIn(":16 ПEЧATЬ", terminal([*long, added]))
        self.assertIn(":21 ПEЧATЬ", terminal([*long, "ЛИСТ", added]))
        # After a normal run the number is wrong but the line goes last.
        text = terminal([*program, "СЧЕТ", added, *listing])
        self.assertIn(":0 ПEЧATЬ", text)
        self.assertIn("\n4 ПEЧATЬ", text)

    def test_integer_sign(self):
        lines = ["1-2=>И00", "ПЕЧАТЬ(И00,)", "300=>И01"]
        rows = book.outputs(terminal(lines))
        self.assertEqual(rows[1:], ["  1", "ОШИБКА 31"])
        loop = ["№ 2=>И00", "№ ЦИКЛ(И00,1ЗН,1)", "№ ПЕЧАТЬ(И00,)", "№ ЦИКЛ*"]
        self.assertEqual(book.outputs(terminal([*loop, "СЧЕТ"])), ["  2", "  1"])

    def test_missing_subroutine_key(self):
        rom = image("p7")
        for lines, waits in (
            (["№ 2=>А00", "№ ПЕЧАТЬ(А00,)", "@5b"], False),
            (["№ П01", "№ 5=>А00", "@5b"], True),
        ):
            for engine in ("reference", "edge"):
                run = subprocess.run(
                    [OUT / f"library-{engine}", "0", "0", "0", "4", "1500000", "0"],
                    input=rom + b"".join(map(book.encode, lines)),
                    capture_output=True,
                    check=True,
                    timeout=180,
                ).stdout.decode()
                self.assertEqual("S 1500000 budget" not in run, waits)

    def test_repeated_question(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        lines = records["mean"]["lines"]
        lines = lines[: lines.index("СЧЕТ") + 1]
        for reply in ("@51", "2+"):
            script = [*lines, "19.8", "19.9", reply, "СЧЕТ 3", "20", "20.1", "20.2"]
            rows = book.outputs(terminal(script))
            self.assertIn("ОШИБКА 1", rows)
            self.assertEqual(rows[-1], " 100.00000 20.000000")

    def test_lost_root(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        lines = records["roots"]["lines"]
        lines = lines[: lines.index("СЧЕТ") + 1]
        rows = book.outputs(terminal([*lines, "1", "20000", "1", "А02/(А00*А05)=>А06"]))
        self.assertEqual(rows[-2:], [" 0.0000000 -20000.000", "=-0.0000500"])

    def test_wage_format(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        lines = records["wage"]["lines"]
        lines = lines[: lines.index("СЧЕТ")]
        rows = book.outputs(terminal([*lines, "СЧЕТ", "497", "СЧЕТ", "498"]))
        self.assertEqual(rows[1::2], [" 999.00", " 100.10E+01"])

    def test_format_truncates(self):
        lines = ["9.996=>А00", "А00+0.005=>А01"]
        lines += ["ПЕЧАТЬ(А00(2.2),)", "ПЕЧАТЬ(А01(2.2),)"]
        self.assertEqual(book.outputs(terminal(lines))[-2:], ["  9.99", " 10.00"])

    def test_label_scope(self):
        jump = ["№ 1=>А00", "№ ПЕРЕХ П01", "№ М05", "№ ПЕЧАТЬ(А00,)"]
        jump += ["№ П01", "№ ПЕРЕХ М05"]
        self.assertIn("ОШИБКА 13", book.outputs(terminal([*jump, "СЧЕТ"])))
        own = [*jump, "№ 5=>А00", "№ М05", "СЧЕТ"]
        self.assertEqual(book.outputs(terminal(own)), [" 1.0000000"])

    def test_paper_output(self):
        lines = ["СЕЛЕКТ(3,12,136)", 'ПЕЧАТЬ("ABC",)', "СЕЛЕКТ(3,5,64)"]
        lines.append('ПЕЧАТЬ("7",)')
        self.assertEqual(book.outputs(terminal(lines)), ["ОШИБКА 43", "7"])
        with TemporaryDirectory() as d:
            paper = Path(d) / "paper.bin"
            env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
            proc = subprocess.run(
                book.command(),
                input=b"".join(map(book.encode, lines)),
                capture_output=True,
                check=True,
                timeout=20,
                env=dict(env, ISKRA_PRINTER=str(paper)),
            )
            self.assertEqual(book.outputs(book.display(proc.stdout)), ["7"])
            self.assertIn(b"ABC", paper.read_bytes())

    def test_tape_skip(self):
        lines = ['"А"=>СА01', '"Б"=>СА02', "ВЫВОД А(,СА01,1)", "ВЫВОД А(,СА02,1)"]
        rewind = ["F04(2)", "F05(1,1)", "ВВОД А(,СА03,1)", "ПЕЧАТЬ(СА03,)"]
        with TemporaryDirectory() as d:
            tape = Path(d) / "a.tap"
            self.assertEqual(
                book.outputs(terminal([*lines, *rewind], dest=tape))[-1], "Б"
            )
            back = terminal([*lines, "F05(3,1)"], dest=Path(d) / "b.tap")
            self.assertIn("ОШИБКА 46", book.outputs(back))
            back = [*lines, "F04(2)", "ВВОД А(,СА03,1)", "ВВОД А(,СА03,1)"]
            back += ["F05(3,1)", "ВВОД А(,СА04,1)", "ПЕЧАТЬ(СА04,)"]
            rows = book.outputs(terminal(back, dest=Path(d) / "a.flux"))
            self.assertEqual(rows[-1], "Б")

    def test_tape_lesson(self):
        records = json.loads((book.BOOK / "examples.json").read_text())
        lines = records["square-tape"]["lines"]
        self.assertIn("64", book.replay_tape(lines))

    def test_chrome_discovery(self):
        with patch.dict(os.environ, {"CHROME": "/custom/browser"}):
            self.assertEqual(print_html.chrome(), "/custom/browser")
        with (
            patch.dict(os.environ, {"CHROME": ""}),
            patch.object(print_html.sys, "platform", "darwin"),
            patch.object(print_html.shutil, "which", return_value=None),
            patch.object(Path, "is_file", return_value=True),
            patch.object(os, "access", return_value=True),
        ):
            self.assertEqual(
                print_html.chrome(),
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            )

    def test_failed_print_keeps_no_old_pdf(self):
        with TemporaryDirectory() as d:
            src, dest = Path(d) / "a.html", Path(d) / "a.pdf"
            dest.write_text("old")
            # Chrome can report success without writing the file.
            with (
                patch.object(print_html, "chrome", return_value="chrome"),
                patch.object(print_html.subprocess, "run"),
                self.assertRaises(FileNotFoundError),
            ):
                print_html.print_html(src, dest)
            self.assertFalse(dest.exists())

    def test_complete_reference(self):
        pages = sorted((book.BOOK / "ru").glob("*.md"), key=book.page_order)
        stems = [p.stem for p in pages]
        self.assertEqual(stems[2:4], ["01-preface", "02-first"])
        self.assertLess(stems.index("37-tape"), stems.index("01-desk"))
        self.assertEqual(stems[stems.index("21-fit") + 1], "26-trace")
        self.assertEqual(stems[stems.index("23-back") + 1], "26-stop")
        self.assertLess(stems.index("01-desk"), stems.index("01-history"))
        rules = book.inventory()
        entries = book.diagnostic_pages(rules) | book.reference_entries(pages)
        records = book.examples(rules)
        index = book.alphabetical(pages, records)
        halves = [book.alphabetical(pages, records, i) for i in (0, 1)]
        for rule, row in rules.items():
            self.assertIn(rule, entries)
            name = row["form"]
            if rule.startswith("err"):
                # The index leaves plain numbers to the error table.
                if int(rule[3:]) not in ERRORS:
                    continue
                name = f"Ошибка {int(rule[3:])}"
            term = f"<code>{book.escape(name)}</code>"
            self.assertIn(term, index)
            self.assertEqual(sum(part.count(term) for part in halves), 1)
            links = index.split(term, 1)[1].split("</div>", 1)[0]
            self.assertIn(f'href="#{Path(entries[rule]).stem}"', links)

    def test_calendar(self):
        data = json.loads((book.BOOK / "examples.json").read_text())
        for year in range(2001, 2100):
            rows = book.outputs(terminal(data["calendar"]["lines"][:-1] + [str(year)]))
            expected = []
            for month in range(1, 13):
                weekday, days = calendar.monthrange(year, month)
                expected.append(f"{month:3}{weekday + 1:3}{days:3}")
            self.assertEqual(rows[1:], expected)
        for start, days in product(range(1, 8), range(28, 32)):
            rows = book.outputs(
                terminal(data["month"]["lines"][:-2] + [str(start), str(days)])
            )
            weeks = "   " * (start - 1) + "".join(f"{n:3}" for n in range(1, days + 1))
            self.assertEqual(
                rows[3:], [weeks[i : i + 21] for i in range(0, len(weeks), 21)]
            )

    def test_internal_and_external_book_links(self):
        html = book.markup(
            "| Задача | См. |\n|---|---|\n| Год | [Календарь](44-year.md) |", {}
        )
        self.assertIn('<a href="#44-year">Календарь</a>', html)
        link = book.markup("[Пример](https://example.org/?x=1&y=2)", {})
        self.assertIn('href="https://example.org/?x=1&amp;y=2"', link)
        self.assertNotIn("<a ", book.markup("[Ссылка](javascript:void)", {}))

    def test_life_attachment(self):
        from base64 import b64decode

        html = plate("life", book.DAC)
        data = re.search('base64,([^"]+)', html)
        self.assertEqual(
            b64decode(data[1]), (book.ROOT / "software/life.txt").read_bytes()
        )
        self.assertIn("?program=life", html)
