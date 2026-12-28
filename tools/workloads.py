"""Build the shared native and exhibit workload catalog."""

import argparse
import hashlib
import json
import sys

import trainer_catalog
from compatibility import BOTTLES, cases
from console import encode
from credits import credit, listing
from functional import ROOT
from workbook import DIGEST

# The checked-in examples run offline. Keep expected output out of the CPU.
notes = {
    "manual-pack": "Convert variables 10 through 24 into six-digit fields, clear numeric storage and read them back.",
    "manual-plot": "Seven rows plot 40 sin(x) for x from 0 through 1.2 in steps of 0.2.",
    "manual-59": "Combine text and numbers. Expect measurement 37 and 45.47 radians.",
    "manual-tabs": "Look for headings starting in columns 4, 10 and 17, counting from zero.",
    "manual-trap": "F01 catches the letter X. The second entry prints 12 and returns to input.",
    "manual-convert": "F03 writes 12.34 and −56.78 to a string. F02 reads both back.",
    "manual-exponent": "Convert −0.12 and 5600 through scientific notation, then read them back.",
    "manual-binary": "Decode ABCD as four single bytes and then as 16706 and 17220.",
    "manual-find": "К is third in ИСКРА. Searching for Я gives zero.",
    "manual-buffer": "Use a temporary string to insert a space in ИСКРА 1256.",
    "manual-index": "The stored index is zero. Immediate mode displays 0.5.",
    "manual-power": "Expect error 28 at 2^210. Multiplying 2^209 by two gives 1.6455045E+63.",
    "manual-rounding": "At four significant digits, 2815 divided by 256 rounds to 11.00.",
    "manual-shift": "F05 shifts FA left five positions. The extracted bit is 1 and the remaining byte is 64.",
    "manual-zero-step": "An index step of 0.3 becomes zero. The replay presses ОСТАН after six zeroes.",
    "manual-table": "Serialize 30 values, reset numeric storage and restore the sequence from 1 through 30.",
    "manual-05": "Square root and addition give 302.91608.",
    "manual-28": "Look for 10, 22 and 8.1830695.",
    "manual-32": "Restart at line two. The first value changes from 10 to 0.",
    "manual-48": "Trace the assignments through 8.1830695, then stop on line four.",
    "manual-49": "Powers of two overflow at exponent 210. Error 28 is expected.",
    "manual-53": "The branch stops at 205 before overflow.",
    "manual-56": "Test (2,2) inside and (0,0) outside. Enter more coordinates at the prompts.",
    "manual-58": "Each of 10, 20 and 30 starts a nested count from 1 to 4.",
    "manual-numbers": "Number formats, trigonometry and π to twelve significant digits.",
    "manual-errors": "Expect errors 1, 25, 28 and 28, then a successful result of 56.",
    "manual-boundaries": "Trigger errors 32, 31, 7, 8, 13, 9, 16 and 33. Finish with 56.",
    "manual-editor": "Insert a logarithm and change the print format. Removing the line changes 4.7106 to 8.1830.",
    "manual-input": "Raw contacts 41, 42 and 43 produce ABC.",
    "manual-delimiter": "A missing end marker gives error 37. The next calculation returns 56.",
    "manual-branch": "The computed jump skips division and prints 3.27.",
    "manual-calls": "A nested call returns to the multiplication. Look for 2.4 and 0.3090170.",
    "manual-array": "Read π back from three indexed variables.",
    "manual-strings": "Print a table label, the machine name and a single letter.",
    "factory-01": "Check arithmetic, calls and memory. Expect ТЕСТ 1 ПРОШЕЛ.",
    "factory-02": "Compare five precisions of 20/3. Expect ТЕСТ 2 ПРОШЕЛ.",
    "factory-04": "The first failure is intentional. The editor repairs the listing before ТЕСТ 4 ПРОШЕЛ.",
    "factory-06": "Display diagnostic · physical CRT comparison pending. Restart & run stops on the X grid. For the manual test press ПУСК four times to inspect the alphabet and H fill at both sizes, then reset.",
    "factory-07": "The firmware should report the configured RAM size and a successful memory test.",
    "factory-keyboard": "The sweep sends codes 0–106 and 128–234. Expect ТЕСТ КЛАВ ПРОШЕЛ.",
}
book = {
    "source": "Клещев et al. · Задачник по аналитической химии (1993), Appendix I",
    "url": "https://djvu.online/file/01OsfwuyKHvhp",
}
restored = {
    "workbook-error": dict(
        **book,
        title="§1.4 Measurement statistics",
        expected="Discard 13.10. The four remaining readings give 12.570 ± 0.056 and 0.45% relative error.",
        corrections="We repaired OCR punctuation, indexing and the Q test, restored squared terms and the sample deviation formula, and corrected the Student factor lookup and percentage calculation. Line 86 now prints the absolute interval from А20 to three decimal places. А22 holds the percentage. These readings still need checking against the page images.",
    ),
    "workbook-fit": dict(
        **book,
        title="§1.5 Linear calibration",
        expected="The six pairs give a displayed intercept of −0.0025 and slope of 0.5144.",
        corrections="We restored keyboard input, initialized А02, added the call to П40 and repaired indexing, squares, cross products and both least-squares formulas. The last column contains products despite its plus sign. An independent fit agrees with the display for these inputs. The workbook text gives −0.0008 and 0.508. The source data still need checking against the page images.",
    ),
    "bottles-adapted": {
        "title": "99 Bottles · adapted",
        "source": "Евгений Степанищев · 99 бутылок (2025)",
        "url": BOTTLES,
        "expected": "Count down from 99 to zero, then return from the store with 99.",
        "corrections": "The published listing triggers error 32 on an empty string. We changed the loop step from 0 to 1, reversed И01−99 to 99−И01, and used a space for the singular suffix and S for the plural. Only this adaptation completes the countdown in our tests.",
    },
}
digests = {f"workbook-{key}": value for key, value in DIGEST.items()}
# These two sources stay outside the repository.
fetched = {
    **{key: credit("software/workbook-acid.txt").notice for key in digests},
    "bottles-adapted": "© Евгений Степанищев, 2025. Modern listing, adapted by "
    f"LLM, Danila Sukharev, 2026. Source: {BOTTLES}",
}
digests["bottles-adapted"] = (
    "1883319522d89a35438a7eb0761df0c6cf10ec03d6be45a890cd3f4b6135edf5"
)

restored["treasure-island"] = {
    "source": "Пётр Гангнус · Вычислительная техника, № 3 (1988), pp. 86–92",
    "url": "https://ru.djvu.online/file/OqY0VCUnFdx93",
    "expected": "Move * to Ж in the lower right. Avoid mines (M), pirates (♦) and the edges. Seed 123 gives 19 visible mines after 20 placements.",
    "corrections": "We transcribed all 222 lines. We restored the assignment on line 14, closed HEX on 33 and used two-digit subroutine numbers. Lines 5–6 supply 63 right steps and 15 down steps after the initial control byte. The article reverses left and right. The program moves left on 4 and right on 6. The diamond approximates character 19 hex.",
}
restored["adc"] = {
    "source": "А. В. Германенко, Г. М. Миньков · Микропроцессорные средства и системы, № 1 (1988), pp. 62–63, fig. 2",
    "url": "https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1988/mpss-1988-01.pdf#page=37",
    "adc": True,
    "expected": "Two simulated inputs feed 512 bytes each. The CRT shows nine sample pairs, from 0 and 510 to 510 and 0.",
    "corrections": "The article gives a subroutine. We kept its setup at line 1 and П01 at lines 12–21. Our caller and П02 display selected words. The device replays synthetic ramps on the ±5 V channels. Values are test codes. The original acquisition hardware and timing are absent.",
}
restored["life"] = {
    "source": "Е. Шушарина · Вычислительная техника, № 12 (1989), pp. 40–41 · 1989-12.djvu",
    "url": "https://hobot.pdp-11.net/BIBLIOTEKA/VTP/1989.rar",
    "ramKiB": 8,
    "expected": "Three cells across row 7 become a vertical line in column 31. The demo presses ОСТАН during generation 2.",
    "corrections": "All 92 statements are present. We normalized STR and assignments, including line 50, and kept the two tests for М03. Use 8 KiB or more. In the editor, enter 1, column, row for each cell, then 2 ~1800 to run with a timed stop.",
}
restored["vocabulary"] = {
    "source": "С. В. Фадеев · Вычислительная техника, № 6 (1990), pp. 26–28 · 1990-6.djvu",
    "url": "https://hobot.pdp-11.net/BIBLIOTEKA/VTP/1990.rar",
    "ramKiB": 8,
    "expected": "Mode 1 shows ACCUMULATOR - СУММАТОР, then waits at the second word. Press ПУСК for each next word. After the twentieth, choose 2, 3 or 4 for a graded test.",
    "corrections": "All 171 statements are present and unchanged. We removed typeset spaces around * and # and typed dashes as minus signs. Use 8 KiB or more. In a test, type each translation with letter keys. A keyword key such as ПРОГР enters different characters.",
}
restored["crane"] = {
    "source": "С. А. Михайлов · Микропроцессорные средства и системы, № 4 (1985), p. 84, fig. 2",
    "url": "https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1985/mpss-1985-04.pdf#page=43",
    "expected": "The program stops at line 2 with error 43, because the crane controller it reads through device 32 is absent.",
    "corrections": "This is a 56-statement fragment of a three-speed motor drive. We read the faint label on line 46 as М08. The article omits the setup of И00–И05, and the thyristor outputs on device 36 have no simulation here.",
}
fian = {
    "source": "Ф. Г. Богатов, Э. Г. Морозов, В. И. Пелипенко, В. И. Федоров · ФИАН preprint 263 (1978)",
    "url": "https://github.com/ddanila/iskra-1256/blob/main/docs/iskra1251.md",
}
repairs = "Translated from the Iskra 1251. Numbers go to tape as strings and cards are read in order. The typescript has slips. The linked page marks every repair."
restored["search-1"] = dict(
    fian,
    emptyTape=True,
    tapeSha256="9e938f183673ed4008ddce64651d1ccee3e3c0722939b86e43b74090b8ae81f8",
    expected="Three cards are written to the cassette. The query 4, 12, 19, 253 finds 3, 1 and 3 matches. The last input rereads card 1 as card 4.",
    corrections=repairs + " Card 1 is the example on p. 10.",
)
restored["search-2"] = dict(
    fian,
    emptyTape=True,
    tapeSha256="cf50eeb2d8a61106f32502074bad89cc4cb9b81de4128f8bd85d07e987249038",
    expected="The query 4, 12, 19, 33, 170 finds 4, 1 and 2 matches. Card 3 has all 72 features. The last input rereads card 1 as card 4.",
    corrections=repairs + " Card 1 is the example on p. 10.",
)
restored["search-3"] = dict(
    fian,
    emptyTape=True,
    tapeSha256="47a7e847ebe353c0eda9b84a1f2073b9460953ae56c89830d6d2a44b3fa05644",
    expected="Features 4, 12, 19 give 3, 1 and 1. The words ИВАНОВ and КУРСК give 1 on card 1 and 2 on card 3.",
    corrections=repairs + " Letters are typed as numbers from А = 01 to Я = 33. The names are invented.",
)
restored["izluchatel"] = {
    "source": "Photographed printout · author, date and origin unknown",
    "url": "https://github.com/ddanila/iskra-1256/tree/main/captures/izluchatel",
    "expected": "With every input at 1, the table for 1–10 Hz matches the photographed test run in every digit.",
    "corrections": "All 197 lines are present and unchanged, including the misprint ШНАЧЕНИЕ on line 56. Ink covers one character in the prompt on line 22, which we read as a dash. If you know who wrote this program, please tell us.",
}
for n, mode in [
    (1, "Enter both measured lengths."),
    (2, "Enter the first horizontal projection directly."),
]:
    restored[f"survey{n}"] = {
        "source": "Mine surveying guidelines (1986) · Appendix 7, tables 20–22",
        "url": "https://rags.ru/documents/prod/akt_forma/1/metod_27209.html",
        "printer": True,
        "expected": f"{mode} See the printer for five stations ending at 132 with settlement 1.089 and movement −0.786.",
        "corrections": "We followed the prose for the 1Ш and 2Ш names. The scans appear reversed and the endings overlap or break off. We rebuilt the common print routine and used А38 for the final length. Inputs inferred from table 22 assume zero corrections. Some lengths and deformations differ in the last digit.",
    }
for key, page, expected, repair in [
    (
        "acid",
        189,
        "pH rises from 2.27 to 11.39.",
        "We paired the two output columns to prevent erasure. Enter 1 for indicators.",
    ),
    (
        "base",
        196,
        "pH falls from 11.72 to 2.60.",
        "The book prints pH and the indicator comparisons reversed from the acid routine. Enter 1 for indicators.",
    ),
    (
        "redox",
        202,
        "The iron and permanganate example gives 1.409 V at F = 1.",
        "We read the hydrogen terms as powers and used LN / 2.3 in both directions. The example uses illustrative potentials of 0.77 and 1.51 V.",
    ),
    (
        "complex",
        207,
        "The EDTA example displays pM 8.909 at F = 1.",
        "We used the pH register А04 and widened pM. Line 72 is uncertain. We retained its apparent excess volume term. The two logarithms 25.1 and 10 are illustrative.",
    ),
]:
    restored["workbook-" + key] = {
        "source": f"{book['source']}, p. {page}",
        "url": book["url"],
        "expected": expected + " The last reply selects 1 for screen or 2 for printer.",
        "corrections": "Experimental reconstruction checked against page images. We shortened prompts and repaired operators and branch labels. "
        + repair
        + " For historical demonstration only.",
    }

games = {
    "ochko": {
        "expected": "The sample hand wins 25. Enter ДА to play again or НЕТ to exit. For a new game enter a seven-digit seed, ДА, a stake and a number from 1 to 36 for each draw. Enter 0 to stand.",
        "corrections": "All 153 statements are represented. We normalized subroutine numbers and spacing. A fold obscures the joke on line 90. A 2014 film of the program running from cassette confirms the opening lines and one complete hand. The dealer and card generator follow the printout.",
    },
    "pong": {
        "rally": True,
        "expected": "АЛЕКС serves from the left. Tap Serve, then press Return as the ball reaches the opposite goal. Two people share the same button. A miss awards a point. Use ОСТАН to end the victory display.",
        "corrections": "The title is descriptive. All 97 statements are represented. We read line 25 as 2ЗН and encode #--# as HEX. The ROM responds to asynchronous keyboard interrupts. The museum slows the flight and pauses between serves.",
    },
    "piton": {
        "ramKiB": 8,
        "expected": "Steer Ж to the numbered mouse before it counts down. Use 1–9 or the arrow keys. 5 and 0 keep the current direction. At the replay prompt enter Н to leave or Д to try again.",
        "corrections": "8 KiB. The photographed title and several right edges are cut off. Lines 183 onward are new code that uses the surviving direction table and shifts the coordinate strings. The function of П01 is unknown. Use the direction keys during play.",
    },
    "bega": {
        "expected": "With seed 1256, lane 9 wins two tickets. For a new race enter a seed, a symbol or lane (0 for 10), a ticket count, then 1 for another bet or 0 to start.",
        "corrections": "Only lines 1–72 survive. Some symbols are uncertain and decorative runs are normalized. The seed prompt, ticket handling, movement and result after line 72 are a modern completion in the Iskra language. The original race rules are unknown.",
    },
}
for game, info in games.items():
    restored[game] = dict(
        info,
        game=True,
        source="ISKRA · photographed listings, author and date unknown",
        url="https://github.com/ddanila/iskra-1256/blob/main/docs/games.md#" + game,
    )


def main():
    programs = []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restored", action="store_true")
    args = parser.parse_args()
    for case in cases():
        if case.name in digests:
            if not args.restored:
                continue
            if (
                not case.path.is_file()
                or hashlib.sha256(case.path.read_bytes()).hexdigest()
                != digests[case.name]
            ):
                sys.exit(f"Missing or changed {case.path}. See docs/compatibility.md.")
        elif not case.path or not (
            case.name.startswith("library-")
            or case.name in notes
            or case.name in restored
        ):
            continue
        lines = listing(case.path).splitlines()
        contacts = b"".join(map(encode, lines)).decode().split()
        editable = (
            case.name.startswith(("library-", "workbook-")) or case.name == "manual-56"
        )
        entry = {
            "id": case.name,
            "title": case.description,
            "lines": lines,
            "contacts": contacts,
            "expected": case.expected or notes.get(case.name),
            "credit": credit(case.path.relative_to(ROOT).as_posix()).notice
            if case.name not in digests
            else fetched[case.name],
        }
        if case.name in restored:
            entry.update(restored[case.name])
        if (
            editable
            or case.name in games
            or case.name in ("factory-06", "factory-keyboard")
        ):
            cut = lines.index("СЧЕТ") + 1
            entry["start"] = sum(len(encode(s).split()) for s in lines[:cut])
            if editable:
                entry["inputs"] = [s.split(" ~")[0] for s in lines[cut:]]
        programs.append(entry)

    data = {"programs": programs, "trainer": {"programs": trainer_catalog.programs()}}
    for name, events, duration in [
        ("calibration", [], 0),
        ("motion", [[120, 6], [850, 4]], 1400),
        (
            "cascade",
            [[100, 4], [400, 5], [1000, 0], [2000, 6], [2300, 0], [3300, 2]],
            3800,
        ),
        (
            "sokoban",
            [
                [t * 250 + 500, k]
                for t, k in enumerate([8, 4, 4, 4, 8, 5, 8, 8, 8, 8, 4])
            ],
            3800,
        ),
        (
            "maze",
            [[1500, 81], [17000, 8], [18000, 8], [19000, 6], [20000, 5]],
            21500,
        ),
        (
            "game2048",
            [[6000, 81], [7200, 4], [8400, 8], [9600, 6]],
            11000,
        ),
        (
            "laser",
            [[2000, 81], [12000, 5], [15000, 6], [17000, 5]],
            20000,
        ),
        (
            "xonix",
            [[3000, 81], [6000, 4], [7000, 2], [10000, 6], [14000, 78]],
            16000,
        ),
        (
            "junkyard",
            [[4000, 81], [8000, 4], [9500, 5], [11000, 0], [14000, 78]],
            16000,
        ),
        (
            "seabattle",
            [[5000, 81], [12000, 81], [19000, 6], [20000, 5], [24000, 78]],
            26000,
        ),
        (
            "chess4",
            [[3000, 1], [8000, 5], [8500, 2], [9000, 5], [9500, 4], [60000, 78]],
            62000,
        ),
        (
            "chess",
            [[4000, 1], [5000, 1], [24000, 81], [25000, 85], [25300, 85], [25600, 81], [50000, 78]],
            52000,
        ),
    ]:
        lines = listing(ROOT / f"software/{name}.txt").splitlines()
        data[name] = {
            "lines": lines,
            "credit": credit(f"software/{name}.txt").notice,
            "contacts": b"".join(map(encode, lines)).decode().split(),
            "ramKiB": 64 if name == "chess" else 4,
            "events": events,
            "durationMs": duration,
        }
    # Stop at the last ПУСК so the timed guest starts with the viewer.
    for name, duration in (("video", 6080), ("journey", 32000)):
        lines = listing(ROOT / f"software/{name}.txt").splitlines()
        data[name] = {
            "lines": lines,
            "credit": credit(f"software/{name}.txt").notice,
            "contacts": b"".join(map(encode, lines)).decode().split()[:-1],
            "ramKiB": 4,
            "events": [[1, 81]],
            "durationMs": duration,
        }
    data["cascade"]["edition"] = "2.2"
    data["maze"]["edition"] = "1.1"
    data["sokoban"]["edition"] = data["game2048"]["edition"] = "1.2"
    data["laser"]["edition"] = data["xonix"]["edition"] = "1.1"
    data["junkyard"]["edition"] = data["seabattle"]["edition"] = "1.1"
    data["chess"]["edition"] = "1.3"
    data["chess4"]["edition"] = "1.1"
    for edition, digest in {
        "1.0": "1712a402a316df786109c806b7e77e3012898cf1e43efa304a3265416caeb9d4",
        "1.1": "7434f9e5106de20d39783f6db0385383dad6533a47a3f11ff56e6c689c429d24",
        "1.2": "96c3936d1c794d5c7b9c201ba17182d641e9d0aba7210e9f556536c7f5b577d5",
        "1.3": "b9f2e828dc58d85ed911abe624eb3d509f4d72c0a664ef41dc71c8f126abdd1c",
        "2.0": "0f6c1b12943eb96970d9cd79a9d014899494ecdd27ebb4c54e96f5e7c423070b",
    }.items():
        name = f"cascade-{edition}"
        classic = ROOT / f"software/{name}.txt"
        assert hashlib.sha256(listing(classic).encode()).hexdigest() == digest
        lines = listing(classic).splitlines()
        data[name] = dict(
            data["cascade"],
            edition=edition,
            lines=lines,
            contacts=b"".join(map(encode, lines)).decode().split(),
        )
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    (out / "workloads.json").write_text(json.dumps(data, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
