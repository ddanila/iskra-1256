"""Replay published Iskra-1256 keyboard sessions and check CRT and printer output."""

import argparse
from collections import Counter
import html
import json
import math
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from .console import command, display, encode, screen_text
    from .credits import listing
    from .functional import ROOT, fragments, image
else:
    from console import command, display, encode, screen_text
    from credits import listing
    from functional import ROOT, fragments, image

OUT = ROOT / "build/compatibility"
SW = ROOT / "software"
BOTTLES = "https://bolknote.ru/all/99-butylok-vhodnoy-yazyk-pevm-iskra-1256"
RUN = ":CЧET "
ERROR = "OШИБKA "
SORTED = "-412.00000 -123.00000 -11.000000 -11.000000 0.0000000 0.3240000 0.6000000 123.00000 312.00000 312.00000"
# Д14 worked examples in printed order. Compare displayed precision, including
# trailing zeroes. The prose sometimes omits zeroes on integer results.
LIBRARY = [
    ("Smallest divisor", "127.00000"),
    ("Complex polynomial", "-11.000000 23.000000"),
    ("Cross product", "-14.000000 0.0000000 7.0000000"),
    ("Angle between vectors", "1.4058256 80.325234"),
    ("Complex power", "-3.0749196 6.7188450"),
    ("Quadratic roots", "2.0000000 -1.0000000 1.0000000 3.0000000"),
    (
        "Binary expansion",
        "16.000000 14.000000 13.000000 12.000000 9.0000000 8.0000000 6.0000000 5.0000000",
    ),
    ("Least common multiple", "1764.0000"),
    (
        "Generator, first ten",
        "0.000046566 0.145519152 0.747350901 0.471568107 0.650336295 0.300924480 0.388999879 0.624623000 0.946876406 0.988771021",
    ),
    ("Chebyshev", "6.0000000"),
    ("Legendre, printed input only", "1.0000000"),
    ("Hermite", "-487154.56"),
    ("Maximum", "312.00000"),
    ("Descending order", " ".join(reversed(SORTED.split()))),
    ("Interval", "0.0000000 0.3240000 0.6000000"),
    ("Minimum", "-412.00000"),
    ("Ascending order", SORTED),
]
# Card and matches, or the last card number, for the three translated 1251 programs.
SEARCH = ("1 3 2 1 3 3 3 4 3 4", "1 4 2 1 3 2 4 4", "1 3 2 1 3 1 3 1 1 3 2 3")
NUMBERS = (
    "-27.490000 -64000.000 0.4000000 2753600.0 3.7100000E+10 "
    "31.006277 17.000000 0.5396320 1.3490801 0.5235987 57.174481 "
    "0.1218693 4.1231056 0.5369747 29.596000 1.3764064 78.514420 "
    "1.2083622 3.14159265358"
)


@dataclass(frozen=True)
class Case:
    name: str
    description: str
    path: Path = None
    expected: str = ""


def cases():
    for i, (title, values) in enumerate(LIBRARY, 1):
        name = f"library-{i:02}"
        yield Case(name, f"Д14 §2.{i} {title}", SW / (name + ".txt"), values)
    for name, title in {
        "factory-01": "Д15 operations and RAM",
        "factory-02": "Д15 decimal precision and range",
        "factory-03": "Д15 timing loop (functional only)",
        "factory-04": "Д15 editing and stop",
        "factory-06": "Д15 display patterns",
        "factory-07": "Д15 installed memory",
        "factory-keyboard": "Д15 КЛАВ",
        "manual-pack": "§5.11.3 · Indirect numeric fields",
        "manual-binary-output": "§5.11.3 · Two-byte binary output",
        "manual-plot": "§5.10.3 · Plot a sine curve",
        "manual-59": "Figure 59 · Measurement report",
        "manual-tabs": "§5.10.4 · Tab stops",
        "manual-trap": "§9 · Handle a typing error",
        "manual-convert": "§5.11 · Decimal conversion",
        "manual-exponent": "§5.11 · Scientific notation",
        "manual-binary": "Table 9 · Binary input",
        "manual-find": "§5.11.2 · Character search",
        "manual-buffer": "§5.13.1 · Move a substring",
        "manual-index": "§5.13.12 · Index truncation",
        "manual-power": "§5.13.14 · Power limits",
        "manual-rounding": "§5.13.22 · Four-digit rounding",
        "manual-shift": "§5.13.15 · Shift bits",
        "manual-zero-step": "§5.13.12 · Zero step",
        "manual-table": "§5.11.4 · Restore a table",
        "manual-editor": "Figures 33–41 · Edit and delete",
        "manual-48": "Figure 48 · Trace until STOP",
        "manual-49": "Figures 49–50 · Power overflow",
        "manual-53": "Figures 53–54 · Conditional exit",
        "manual-56": "Figure 56 · Point in a region",
        "manual-58": "Figure 58 · Nested loops",
        "manual-array": "§5.8 · Indexed π table",
        "manual-strings": "§5.2 · String variables",
        "manual-branch": "§5.7.3 · Computed branch",
        "manual-calls": "§5.7.4 · Nested calls",
        "manual-delimiter": "§5.12 · Missing end marker",
        "manual-input": "§5.12 · Three raw keyboard contacts",
        "manual-boundaries": "Table 16 · Interpreter errors",
        "manual-05": "Figure 5",
        "manual-numbers": "Figures 10–20 and angle examples",
        "manual-errors": "Missing assignment, division and domains",
    }.items():
        yield Case(name, title, SW / (name + ".txt"))
    for num in (28, 32):
        yield Case(f"manual-{num}", f"Figure {num}", ROOT / f"examples/figure{num}.txt")
    for name, reason in {
        "factory-05": "Technological test cassette",
        "factory-08": "Test tape for overflow sequence",
        "factory-printers": "ДАРО and Искра physical printer diagnostics",
        "factory-plotter": "ГРАФ plotter",
        "factory-analog": "Physical calibration (reconstructed loopback via make analog-guest)",
        "factory-timer": "Hardware timer",
        "factory-tape": "КНМЛ factory media and physical transport",
        "factory-interface": "БСОИ interface",
        "factory-soak": "Integrated peripheral and endurance suites",
        "manual-io": "Programming appendix §8 external devices",
    }.items():
        yield Case(name, reason)
    yield Case("adc", "Искра 015-11 · Two-channel capture (1988, simulated)", SW / "adc.txt")
    yield Case("life", "Жизнь · Conway’s Life (1989, 8 KiB)", SW / "life.txt")
    yield Case("vocabulary", "Лексика · English vocabulary drill (1990, 8 KiB)", SW / "vocabulary.txt")
    yield Case("crane", "Судовой кран · Three-speed drive fragment (1985)", SW / "crane.txt")
    for i, title in enumerate(("One digit per feature", "Three digits per feature", "Features and words"), 1):
        yield Case(f"search-{i}", f"Искра-1251 · Card search {i}: {title} (1978)",
                   ROOT / f"examples/iskra125/search-{i}.txt", SEARCH[i - 1])
    yield Case("izluchatel", "Излучатель · Sound emitter design (undated printout)", SW / "izluchatel.txt")
    yield Case("survey1", "Искра-1Ш · Two measured surveys (1986)", SW / "survey1.txt")
    yield Case("survey2", "Искра-2Ш · Reduced first survey (1986)", SW / "survey2.txt")
    for name, title in {
        "acid": "§1.1.1 Acid titration",
        "base": "§1.1.2 Base titration",
        "redox": "§1.2 Redox titration",
        "complex": "§1.3 Complexometric titration",
        "error": "§1.4 Measurement statistics, corrected reading",
        "fit": "§1.5 Linear calibration, corrected reading",
    }.items():
        folder = OUT if name in ("error", "fit") else SW
        yield Case("workbook-" + name, title, folder / f"workbook-{name}.txt")
    for game, title in (
        ("ochko", "Очко · Twenty-one"),
        ("pong", "Настольный теннис · Two-player rally"),
        ("piton", "Питон и мыши · Snake (reconstructed ending)"),
        ("bega", "Тараканьи бега · Race (modern ending)"),
    ):
        yield Case(game, title, SW / (game + ".txt"))
    yield Case(
        "treasure-island",
        "Остров сокровищ · Treasure Island (1988)",
        SW / "treasure-island.txt",
    )
    yield Case(
        "bottles", "Community listing, no verified hardware run", OUT / "bottles.txt"
    )

    yield Case(
        "bottles-adapted",
        "Community experiment · modified counter and plural logic",
        OUT / "bottles-adapted.txt",
    )


def fetch_bottles():
    with urlopen(BOTTLES, timeout=30) as response:
        page = response.read().decode()
    block = re.search(r'<pre class="post-code"><code[^>]*>(.*?)</code>', page, re.S)
    if not block:
        raise ValueError("community listing missing")
    lines = html.unescape(block[1]).splitlines()
    if not lines or not all(
        line.startswith(f"{i} ") for i, line in enumerate(lines, 1)
    ):
        raise ValueError("check listing numbering")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "bottles.txt").write_text(
        "".join("#" + s.split(" ", 1)[1] + "\n" for s in lines) + "СЧЕТ\n"
    )

    # Keep the downloaded transcription intact. Never count the experiment
    # as a pass for the original. Refuse ambiguous edits if the site changes.
    adapted = (OUT / "bottles.txt").read_text()
    for before, after in [
        ("И01,0,98", "И01,1,98"),
        ("И01-99", "99-И01"),
        ('"S"=>СА01', '" "=>СА01'),
        ('""=>СА01', '"S"=>СА01'),
    ]:
        if adapted.count(before) != 1:
            raise ValueError("review changed community source")
        adapted = adapted.replace(before, after)
    (OUT / "bottles-adapted.txt").write_text(adapted)


def frames(path):
    """Native frame records at input waits, retaining shared glyph codes."""
    with path.open("rb") as f:
        while header := f.readline():
            emitted, width, height, x, y, bells = map(int, header.split())
            rows = [screen_text(f.read(width)).rstrip() for _ in range(height)]
            yield dict(
                offset=emitted,
                width=width,
                height=height,
                cursor=[x, y],
                bells=bells,
                rows=rows,
            )


# Shared Latin/Cyrillic glyphs as emitted by display(). Programs 10–12
# print only numbers. Check headings after RUN, excluding stop listings.
HEADINGS = {
    1: "HAИMEHЬШИЙ ДEЛИTEЛЬ=",
    2: "ДEЙCTBИTEЛЬHAЯ ЧACTЬ=",
    3: "KOЭФ. BEKTOPHOГO ПPOИЗBEДEHИЯ:",
    4: "УГOЛ MEЖДУ BEKTOPAMИ:",
    5: "ДEЙCTBИTEЛЬHAЯ ЧACTЬ=",
    6: "KOPHИ УPABHEHИЯ:",
    7: "ПOKAЗATEЛИ CTEПEHИ:",
    8: "HAИMEHЬШEE OБЩEE KPATHOE:",
    9: "ПCEBДOCЛУЧAЙHЫE ЧИCЛA:",
    13: "MAKCИMAЛЬHOE ЧИCЛO=",
    14: "УБЫBAЮЩИЙ MACCИB ЧИCEЛ",
    15: "ЧИCЛA MACCИBA, ПOПAДAЮЩИE B ЗAДAHHЫЙ ИHTEPBAЛ:",
    16: "MИHИMAЛЬHOE ЧИCЛO B MACCИBE",
    17: "PACПOЛOЖEHИE ЧИCEЛ B ПOPЯДKE BOЗPACTAHИЯ",
}


def numbers(text):
    return re.findall(r"-?\d+\.\d+(?:E[+-]\d+)?", text)


# Compare output rows after RUN, including tab stops and signs. Keep key
# echo separate from results. Several lessons intentionally request input.
LESSONS = {
    "manual-pack": [f" {i}.000000" for i in range(10, 25)],
    "manual-binary-output": ["ABCD"],
    "manual-59": [" 37ИЗMEPEHИE:УГOЛ  B PAД. PABEH 45.47"],
    "manual-tabs": ["CИHУC     TAHГEHC", "    CEK   PAД    ГPAД"],
    "manual-trap": [
        "?X",
        "ЧИCЛO HAБPAHO HEBEPHO, HAБEPИTE BEPHOE ЧИCЛO?",
        "?12",
        " 12.000000",
    ],
    "manual-convert": [" 12.34-56.78", " 12.340000-56.780000"],
    "manual-exponent": ["-1.200E-01 5.600E+03", "-0.1200000 5600.0000"],
    "manual-binary": [
        " 65.000000 66.000000 67.000000 68.000000",
        " 16706.000 17220.000",
    ],
    "manual-find": [" 3.0000000", " 0.0000000"],
    "manual-buffer": ["ИCKPA 1256"],
    "manual-index": ["  0", ":0.5=>И00", "= 0.5000000"],
    "manual-shift": ["  1 64"],
    "manual-zero-step": ["  0"] * 6 + ["           OCTAHOB", "2 ПEЧATЬ(И00,)"],
    "manual-table": [f" {i:.{8 - len(str(i))}f}" for i in range(1, 31)],
    "manual-plot": [
        " " * 10 + "." + " " * (max(11, x) - 10) + "*"
        for x in (0, 7, 15, 22, 28, 33, 37)
    ],
}


def check_curve(name, rows):
    """Recompute the demo using the listings' approximate decimal logarithm."""
    factors = [.3, .5, .7, .9, .991, .993, .995, .997, .999, 1,
               1.001, 1.003, 1.005, 1.007, 1.009, 1.1, 1.3, 1.5]
    points = {}
    for row in rows:
        for i, f, y in re.findall(r"(?<![.\d])(\d+)\s+(\d+\.\d{3})\s+(\d+\.\d+)", row):
            points[int(i)] = float(f), float(y)
    if set(points) != set(range(1, 19)):
        return "missing curve points"

    def lg(x):
        return math.log(x) / 2.3

    for i, f in enumerate(factors, 1):
        if name == "workbook-redox":
            e = 1.51 + .058 / 5 * lg(2**8)
            if f < 1:
                want = .77 + .058 * lg(f / (1 - f))
            elif f == 1:
                want = (.77 + 5 * e) / 6
            else:
                want = e + .058 / 5 * lg(f - 1)
        elif name == "workbook-complex":
            at_eq = 15.1 - lg(.002 / 1.04)
            if f < 1:
                want = -lg(.002 * (1 - f) / (1 + .04 * f))
            elif f == 1:
                want = at_eq / 2
            else:
                want = at_eq + lg(4 * (f - 1))
        else:
            want = 7
            if f < 1:
                want = -lg(.01 * (1 - f) / (1 + f))
            elif f > 1:
                want = 14 + lg(.005 * (f - 1))
            if name == "workbook-base":
                want = 14 - want
        factor, value = points[i]
        # Formatted output truncates to two or three decimal places.
        unit = .01 if name in ("workbook-acid", "workbook-base") else .001
        if factor != f or not -1e-5 <= want - value <= unit + 1e-5:
            return f"point {i} expected {f}, {want}, got {points[i]}"
    return ""


def check_survey(paper):
    rows = [line.split(":") for line in paper.splitlines() if re.match(r": +\d+ :", line)]
    results = [(129, .767, 0), (112, .946, -.081), (130, 1.064, -.242),
               (131, 1.190, -.519), (132, 1.089, -.786)]
    if len(rows) != len(results):
        return "missing station printout"
    for row, (station, settlement, movement) in zip(rows, results):
        if len(row) < 6 or [row[k].strip() for k in (1, 4, 5)] != [
            str(station), f"{settlement:.3f}", f"{movement:.3f}"
        ]:
            return f"station {station} disagrees with table 22"
    return ""


def verify(case, text, screens, paper=""):
    """Return a discrepancy or an empty string. Never match a program literal in key echo."""
    name = case.name
    if name == "manual-power":
        if re.findall(ERROR + r"(\d+)", text) != ["28"] or not text.endswith(
            "= 1.6455045E+63\r\n:"
        ):
            return "power limit and recovery"
        return ""
    if name == "crane":
        # The fragment begins by reading an ADC that is absent here.
        end = [line.strip() for line in text.splitlines() if line.strip()][-3:]
        found = re.findall(ERROR + r"(\d+)", text) == ["43"]
        return "" if found and end[1:] == ["2 BBOД M(,,,CA00,7)", ":"] else f"stop {end}"
    if name in ("manual-49", "manual-53"):
        if RUN not in text or not text.endswith(":"):
            return "power listing did not finish"
        output = text.split(RUN)[1]
        pairs = re.findall(r"CTEПEHЬ = +([.0-9]+) +([.0-9E+-]+)", output)
        if len(pairs) != 42 or any(
            float(k) != i * 5 or abs(float(v) / 2 ** (5 * i) - 1) > 1e-6
            for i, (k, v) in enumerate(pairs)
        ):
            return "powers of two, 0 to 205"
        errors = ["28"] if name == "manual-49" else []
        return (
            ""
            if re.findall(ERROR + r"(\d+)", text) == errors
            else "unexpected overflow behavior"
        )
    if name in ("manual-errors", "manual-boundaries", "manual-delimiter"):
        errors = (
            ["1", "25", "28", "28"]
            if name == "manual-errors"
            else ["32", "31", "7", "8", "13", "9", "16", "33"]
        )
        if name == "manual-delimiter":
            errors = ["37"]
        return (
            ""
            if re.findall(ERROR + r"(\d+)", text) == errors
            and "= 56.000000" in text
            and text.endswith(":")
            else "error recovery"
        )
    if ERROR in text:
        return (
            (text.split(ERROR, 1)[0].strip().splitlines() or [""])[-1]
            + " "
            + ERROR
            + text.split(ERROR, 1)[1].partition("\n")[0].strip()
        )
    if name == "manual-rounding":
        return "" if text.endswith("= 11.00\r\n:") else "precision selection"
    if name in ("manual-numbers", "manual-05"):
        want = NUMBERS if name == "manual-numbers" else "302.91608"
        got = numbers("\n".join(s for s in text.splitlines() if s.startswith("=")))
        return "" if got == want.split() and text.endswith(":") else f"results {got}"
    if name == "manual-strings":
        return (
            ""
            if "TAБЛ. 13ИCKPA   Б" in text and text.endswith(":")
            else "string assignments"
        )
    if RUN not in text:
        return "missing СЧЕТ"
    result = text.rsplit(RUN, 1)[1].split("\n", 1)[-1]
    if name == "adc":
        values = [tuple(map(int, row.split())) for row in screens[-1]["rows"]
                  if re.fullmatch(r" *\d+ +\d+ +\d+", row)]
        want = [(i, 2*i, 510-2*i) for i in [*range(0, 256, 32), 255]]
        return "" if values == want and result.endswith(":") else f"ADC samples {values}"
    if name == "life":
        rows = screens[-1]["rows"]
        if "***" not in result or "2-E ПOKOЛEHИE" not in result or "OCTAHOB" not in result:
            return "missing blinker generation or stop"
        stars = [(i, j) for i, row in enumerate(rows) for j, c in enumerate(row) if c == "*"]
        return "" if stars == [(i, 30) for i in (4, 5, 6)] else f"blinker {stars}"
    if name.startswith("search-"):
        rows = re.findall(r"^ +\d+(?: +\d+)?$", result.replace("\r", ""), re.M)
        found = " ".join(" ".join(rows).split())
        return "" if found == case.expected else f"cards {found}"
    if name == "izluchatel":
        paper = (SW.parent / "captures/izluchatel/results.txt").read_text().splitlines()
        rows = [" ".join(row.split()) for row in result.splitlines()]
        found = [row for row in rows if re.search(r"E-1\d$", row)]
        return "" if found == paper else f"printed table differs {found}"
    if name == "vocabulary":
        ok = "ACCUMULATOR - CУMMATOP" in result and "APPLICATION - " in result
        return "" if ok and result.endswith("?") else "first two words missing"
    if name in ("survey1", "survey2"):
        return check_survey(paper) if result.endswith(":") else "survey did not finish"
    if name in ("workbook-acid", "workbook-base", "workbook-redox", "workbook-complex"):
        return check_curve(name, screens[-1]["rows"])
    if name in ("ochko", "pong", "piton", "bega"):
        if ERROR in text or not screens:
            return "listing rejected or no screen"
        rows = screens[-1]["rows"]
        if name == "ochko":
            ok = (" 6 OЧKOB" in result and "BЫ BЫИГPAЛИ" in result and
                  "БУДETE  ИГPATЬ?" in result and result.endswith("?"))
        elif name == "pong":
            ok = (" 0:  0" in result and "ПOДAЧA CЛEBA" in result and
                  sum(row.count("#--#") for row in rows) == 4 and "*" in "".join(rows))
        elif name == "piton":
            ok = rows[7].find("Ж") == 32 and rows[11].find("9") == 15
        else:
            ok = ("ПOБEДИЛ <  HOMEP   9" in result and
                  "BЫИГPABШИX БИЛETOB      2" in result and result.endswith(":"))
        return "" if ok else "game outcome or CRT differs"
    if name == "treasure-island":
        rows = screens[-1]["rows"]
        if "OCTPOB COKPOBИЩ" not in result or not rows[0].startswith("*"):
            return "title or player missing"
        if sum(row.count("♦") for row in rows) != 5 or "Ж KЛAД Ж" not in rows[14]:
            return "pirates or treasure missing"
        return "" if sum(row.count("M") for row in rows) == 19 else "visible mines for seed 123"
    if name == "workbook-error":
        # Five measurements. The Q test rejects 13.10. The remaining four
        # give a mean of 12.57 and sample deviation 0.03559026...
        fields = numbers(result)
        return (
            ""
            if (
                result.endswith(":")
                and "13.100 - ПPOMAX" in result
                and fields[-5:] == ["12.570", "0.0355", "3.18", "0.056", "0.45"]
            )
            else "measurement statistics"
        )
    if name == "workbook-fit":
        # Independent least squares on the six OCR pairs, truncated by PRINT.
        return (
            ""
            if result.endswith(":")
            and numbers(result)[-6:]
            == ["3.700", "1.888", "3.290000", "1.683000", "-0.0025", "0.5144"]
            else "calibration totals or coefficients"
        )
    if name in LESSONS:
        ending = "?" if name == "manual-trap" else ":"
        rows = [s.rstrip() for s in result.splitlines() if s.strip()]
        return (
            "" if rows == LESSONS[name] + [ending] else f"unexpected output {rows[:8]}"
        )
    if name.startswith("library-"):
        # The examples contain one reply per ? prompt. Discard its keyboard echo.
        rows = [s for s in result.splitlines() if not s.startswith("?")]
        output = "\n".join(rows).split("OCTAHOB")[0]
        got = numbers(output)
        if got != case.expected.split():
            return f"expected {case.expected}, saw {' '.join(got)[:180]}"
        if not output.lstrip().startswith(HEADINGS.get(int(name[-2:]), "")):
            return "missing result heading"
        ending = "?" if name in ("library-10", "library-11", "library-12") else ":"
        if not result.endswith(ending) or (
            name == "library-09" and "OCTAHOB" not in result
        ):
            return "unexpected final prompt"
        return ""
    if name == "manual-56":
        labels = [s for s in result.splitlines() if "OБЛACTИ G" in s]
        return (
            ""
            if labels == ["ПPИHAДЛEЖИT OБЛACTИ G", "HE ПPИHAДЛEЖИT OБЛACTИ G"]
            and result.endswith("?")
            else "region test"
        )
    if not result.endswith(":"):
        return "no return to prompt"
    if name == "bottles-adapted":
        counts = re.findall(
            r"(?:^|[\n\r]) *(\d+) BOTTLES? +OF BEER ON THE WALL,", result
        )
        return (
            ""
            if list(map(int, counts)) == list(range(99, 0, -1))
            and result.count("TAKE ONE DOWN") == 99
            and "99 ON THE WALL!" in result
            else "modified countdown"
        )
    if name == "manual-editor":
        runs = text.split(RUN)[1:]
        return (
            ""
            if len(runs) == 2
            and [s.strip().splitlines()[0] for s in runs] == ["4.7106", "8.1830"]
            and "=2886" in text
            else "line editing"
        )
    if name == "manual-48":
        values = numbers("\n".join(s for s in result.splitlines() if s.startswith("=")))
        return (
            ""
            if values == ["10.000000", "22.000000", "8.1830695"]
            and result.count("4 CTOП") == 2
            else "statement trace"
        )
    if name == "manual-input":
        return "" if result.strip().splitlines()[0] == "ABC" else "raw input"
    if name == "manual-58":
        want = [
            f"{n:.6f}" if n >= 10 else f"{n:.7f}"
            for outer in (10, 20, 30)
            for n in (outer, 1, 2, 3, 4)
        ]
        return "" if numbers(result) == want else "nested loops"
    expected = {
        "manual-branch": ["3.2700000"],
        "manual-calls": ["2.4000000", "0.3090170"],
        "manual-array": ["3.1415926"] * 3,
    }
    if name in expected:
        return "" if numbers(result) == expected[name] else "unexpected result"
    if name.startswith("manual-"):
        runs = [numbers(s.split("\n", 1)[-1]) for s in text.split(RUN)[1:]]
        want = [["10.000000", "22.000000", "8.1830695"]]
        if name == "manual-32":
            want.append(["0.0000000", "22.000000", "7.6912861"])
        return "" if runs == want else f"results {runs}"
    if name in ("factory-01", "factory-02", "factory-04"):
        if f"TECT {int(name[-1])} ПPOШEЛ" not in result:
            return "missing diagnostic success"
        if name == "factory-01" and [
            row.count("*") for row in result.split(".")[:-1]
        ] != [1, 10, 40, 80, 160, 254]:
            return "wrong string lengths"
        if (
            name == "factory-02"
            and numbers(result)
            != "6.667 6.66667 6.6666667 6.666666667 6.66666666667".split()
        ):
            return "wrong precision sequence"
        if name == "factory-04":
            if (
                text.count(RUN) != 2
                or "=2829" not in text
                or "TECT 4 HE ПPOШEЛ" not in text.split(RUN)[1].split("OCTAHOB")[0]
            ):
                return "missing pre-edit failure or allocation"
        return ""
    if name == "factory-03":
        counts = re.findall(r"TECT ИДET +(\d+) CEK", result)
        return (
            ""
            if list(map(int, counts)) == list(range(1, 21))
            and "KOHEЦ CЧETA<07><07>" in result
            and screens[-1]["bells"] == 2
            and screens[-1]["cursor"] == [1, 2]
            else "timing loop"
        )
    if name == "factory-06":
        waits = screens[-6:]
        if [(s["width"], s["cursor"]) for s in waits] != [
            (64, [1, 14]),
            (64, [1, 4]),
            (64, [7, 13]),
            (32, [1, 6]),
            (32, [6, 5]),
            (64, [1, 15]),
        ]:
            return "display wait positions"
        alphabet = "".join(" " + display(bytes([i])) for i in range(32, 128))
        if result.replace("\n", "").replace("\r", "").count(alphabet) != 2:
            return "character sequence"
        shown = result.split("OCTAHOB")[0]
        if re.findall(r"F09\( *(\d+)\)", shown) != list(map(str, range(53, 1, -4))):
            return "column sequence"
        if {s["width"] for s in screens} != {32, 64} or "<07>" not in shown:
            return "mode change or bell"
        if (
            shown.count("X       X       X       X       X       X       X       X")
            != 6
        ):
            return "final grid"
        if not all(
            any(
                s["width"] == w and any(row == "H" * w for row in s["rows"])
                for s in screens
            )
            for w in (32, 64)
        ):
            return "fill pattern"
        return ""
    if name == "factory-07":
        return "" if "4 KБAЙT" in result and "OЗУ ПPOШEЛ" in result else "memory probe"
    if name == "factory-keyboard":
        codes = [str(i) for base in (0, 128) for i in range(base, base + 107)]
        observed = re.findall(r"(?m)^ *(\d+) *$", result.replace("\r", ""))
        if observed != codes or "HEПPABИЛЬHЫЙ KOД" in result:
            return "keyboard sweep diverged"
        return (
            "" if screens[-1]["rows"][0] == "TECT KЛAB ПPOШEЛ" else "keyboard sequence"
        )
    return "no independent reference"


def run(case):
    if not case.path:
        return dict(status="UNSUPPORTED", detail=case.description)
    if not case.path.exists():
        return dict(status="UNVERIFIED", detail="source unavailable")
    folder = OUT / case.name
    folder.mkdir(exist_ok=True, parents=True)
    trace = folder / "tail.csv"
    reads = folder / "reads.txt"
    printer = folder / "device12.bin"
    for artifact in (
        printer,
        folder / "device12.txt",
        reads,
        trace,
        folder / "frames.bin",
        folder / "display.bin",
        folder / "console.txt",
        folder / "screens.json",
    ):
        artifact.unlink(missing_ok=True)
    keys = bytearray()
    source = listing(case.path).splitlines()
    line_numbers = []
    for i, line in enumerate(source, 1):
        try:
            encoded = encode(line)
            keys.extend(encoded)
            line_numbers.extend([i] * len(encoded.split()))
        except ValueError as exc:
            return dict(status="TRANSCRIPTION UNCERTAIN", detail=f"line {i} {exc}")
    frame_file = folder / "frames.bin"
    env = dict(os.environ, ISKRA_FRAMES=str(frame_file), ISKRA_COVERAGE=str(reads))
    env.pop("ISKRA_TRACE", None)
    env.pop("ISKRA_ADC", None)
    if case.name == "adc":
        env["ISKRA_ADC"] = "demo"
    env.pop("ISKRA_PRINTER", None)
    if case.name in ("survey1", "survey2"):
        env["ISKRA_PRINTER"] = str(printer)
    env.pop("ISKRA_TAPE_IN", None)
    env.pop("ISKRA_TAPE_OUT", None)
    if case.name.startswith("search-"):
        tape = folder / "cards.tap"
        tape.unlink(missing_ok=True)
        env["ISKRA_TAPE_OUT"] = str(tape)
    env.pop("ISKRA_RALLY", None)
    if case.name == "pong":
        env["ISKRA_RALLY"] = "1"
    if case.name in ("life", "piton", "vocabulary"):
        env.update(ISKRA_RAM_KIB="8", ISKRA_LONG_RUN="1")
    try:
        proc = subprocess.run(
            command(), input=keys, capture_output=True, timeout=15, env=env, check=False
        )
    except subprocess.TimeoutExpired:
        return dict(status="FAIL", detail="wall clock timeout")
    stderr = proc.stderr.decode().strip()
    raw = proc.stdout
    text = display(raw)
    screens = list(frames(frame_file)) if frame_file.exists() else []
    (folder / "display.bin").write_bytes(raw)
    (folder / "console.txt").write_text(text)
    (folder / "screens.json").write_text(json.dumps(screens, ensure_ascii=False))
    paper = ""
    if printer.exists():
        paper = display(printer.read_bytes()).replace("\n\r", "\n")
        (folder / "device12.txt").write_text(paper)
    detail = (
        (stderr or f"runner exited {proc.returncode}")
        if proc.returncode
        else verify(case, text, screens, paper)
    )
    status = "PASS"
    if proc.returncode and ERROR in text:
        detail += " (first diagnostic " + verify(case, text, screens) + ")"
    context = {}
    if detail:
        status = "P7 GAP" if "unknown P7 byte" in detail else "FAIL"
        if not proc.returncode and (
            case.name == "bottles" or detail == "no independent reference"
        ):
            status = "UNVERIFIED"
        env.pop("ISKRA_PRINTER", None)
        env.pop("ISKRA_FRAMES")
        env.pop("ISKRA_COVERAGE")
        sent = min(len(screens), len(line_numbers))
        if sent:
            line_no = line_numbers[sent - 1]
            context.update(
                last_input=line_no,
                source=source[line_no - 1],
                recent_contacts=keys.decode().split()[:sent][-16:],
            )
        # An interpreter diagnostic can occur before a subsequent stop.
        if ERROR in text:
            prefix = text.split(ERROR, 1)[0].strip().splitlines()
            context["before_error"] = prefix[-1] if prefix else ""
        fault = re.search("fault=([0-9a-f]{4})", stderr)
        if fault and status == "P7 GAP":
            context["unresolved"] = fault[1]
        env.update(ISKRA_TRACE=str(trace), ISKRA_TAIL="1")
        try:
            retry = subprocess.run(
                command(), input=keys, capture_output=True, timeout=30, env=env, check=False
            )
            context["registers"] = (
                retry.stderr.decode().partition("registers ")[2].strip()
            )
        except subprocess.TimeoutExpired:
            detail += " (trace timed out)"
    elif case.name in ("factory-03", "factory-06"):
        status = "PARTIAL"
        detail = (
            "20 iterations, no timing calibration"
            if case.name == "factory-03"
            else "patterns checked, physical display unverified"
        )
    elif case.name == "library-11":
        detail = "printed example only, suspected variable typo"
    steps = re.search(r"after (\d+) instructions", stderr)
    return dict(
        status=status,
        detail=detail,
        steps=int(steps[1]) if steps else None,
        contacts=len(keys.split()),
        stop=stderr,
        experimental_reads=reads.read_text().splitlines() if reads.exists() else [],
        **context,
    )


def coverage_report(results):
    valid = image()[1]
    read_by = {}
    for name, item in results.items():
        for address in item.get("experimental_reads", []):
            read_by.setdefault(address, []).append(name)
    summary = dict(
        exercised=len(read_by),
        experimental=valid.count(2),
        unresolved=valid.count(0),
        provisional_returns=["2049", "204a"],
        stops={n: v["unresolved"] for n, v in results.items() if "unresolved" in v},
        read_by=read_by,
    )
    lines = [
        "# П7 experimental reads",
        "",
        f"{len(read_by)} of {valid.count(2)} experimental bytes read. {valid.count(0)} unknown.",
        "Includes data and operands. A read does not establish correctness.",
        "",
        "| Fragment | Read | Programs |",
        "|---|---:|---|",
    ]
    for start, length in sorted(fragments().items()):
        addresses = [f"{start + i:04x}" for i in range(length)]
        names = sorted({n for a in addresses for n in read_by.get(a, [])})
        mark = (
            " (provisional return)"
            if addresses[0] in summary["provisional_returns"]
            else ""
        )
        lines.append(
            f"| {addresses[0]}{mark} | {sum(a in read_by for a in addresses)}/{len(addresses)} | {', '.join(names)} |"
        )
    lines += ["", "## Unresolved reads", ""] + [
        f"- {n} at {a}" for n, a in summary["stops"].items()
    ]
    (OUT / "coverage.json").write_text(json.dumps(summary, indent=2) + "\n")
    (OUT / "coverage.md").write_text("\n".join(lines) + "\n")
    print(lines[2])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case")
    parser.add_argument("--index", action="store_true")
    parser.add_argument("--fetch-bottles", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.fetch_bottles:
        fetch_bottles()
    selected = [c for c in cases() if not args.case or c.name == args.case]
    if not selected:
        parser.error("unknown software case")
    if args.index:
        for c in selected:
            print(c.name, c.description)
        return
    results = {}
    report = [
        "# Iskra-1256 compatibility",
        "",
        "| Case | Status | Instructions | Notes |",
        "|---|---|---:|---|",
    ]
    for c in selected:
        item = run(c)
        results[c.name] = item
        print(c.name, item["status"], item["detail"])
        if item.get("recent_contacts"):
            print(
                "  Last input",
                item["last_input"],
                item["source"][:100],
                item["recent_contacts"],
            )
            print(" ", item.get("registers", ""), "See", OUT / c.name / "tail.csv")
        note = (item["detail"] or c.description).replace("|", "/").replace("\n", " ")
        report.append(
            f"| {c.name} | {item['status']} | {item.get('steps') or ''} | {note} |"
        )
    if not args.case:
        coverage_report(results)
    report.extend(["", "## Outcomes by source and feature", ""])
    for group in ("library", "manual", "factory", "workbook", "community"):
        selected_names = [
            name
            for name in results
            if (
                name.split("-")[0]
                if name.startswith(("manual-", "factory-", "library-", "workbook-"))
                else "community"
            )
            == group
        ]
        if selected_names:
            report.append(
                f"- {group} — "
                + ", ".join(
                    f"{n} {status}"
                    for status, n in Counter(
                        results[name]["status"] for name in selected_names
                    ).items()
                )
            )
    for case in selected:
        item = results[case.name]
        if item.get("experimental_reads"):
            report.append(
                f"- {case.description} — {item['status']}, {len(item['experimental_reads'])} experimental bytes read"
            )
    base = OUT / (args.case or "report")
    base.with_suffix(".json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    )
    base.with_suffix(".md").write_text("\n".join(report) + "\n")
    if not args.case:
        from tools.evidence import stamp
        stamp(base.with_suffix(".json"), "compatibility", vars(args), catalog=False)
    if args.case and results[args.case]["status"] in (
        "FAIL",
        "P7 GAP",
        "TRANSCRIPTION UNCERTAIN",
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
