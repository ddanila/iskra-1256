"""Replay published Iskra-1256 keyboard sessions and check device 5 output."""

import argparse
import html
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from .console import command, display, encode
    from .functional import ROOT
else:
    from console import command, display, encode
    from functional import ROOT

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
        "factory-printers": "ДАРО and Искра printers",
        "factory-plotter": "ГРАФ plotter",
        "factory-analog": "Analog converters",
        "factory-timer": "Hardware timer",
        "factory-tape": "КНМЛ drive and media",
        "factory-interface": "БСОИ interface",
        "factory-soak": "Integrated peripheral and endurance suites",
        "manual-io": "Programming appendix §8 external devices",
    }.items():
        yield Case(name, reason)
    yield Case(
        "treasure-island",
        "Magazine scan, listing not verified",
        OUT / "treasure-island.txt",
    )
    yield Case(
        "bottles", "Community listing, no verified hardware run", OUT / "bottles.txt"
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
    (OUT / "bottles.txt").write_text(
        "".join("#" + s.split(" ", 1)[1] + "\n" for s in lines) + "СЧЕТ\n"
    )


def frames(path):
    """Native frame records at input waits, retaining shared glyph codes."""
    with path.open("rb") as f:
        while header := f.readline():
            emitted, width, height, x, y, bells = map(int, header.split())
            rows = [display(f.read(width)).rstrip() for _ in range(height)]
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


def verify(case, text, screens):
    """Return a discrepancy or an empty string. Never match a program literal in key echo."""
    name = case.name
    if name == "manual-errors":
        return (
            ""
            if re.findall(ERROR + r"(\d+)", text) == ["1", "25", "28", "28"]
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
    if name in ("manual-numbers", "manual-05"):
        want = NUMBERS if name == "manual-numbers" else "302.91608"
        got = numbers("\n".join(s for s in text.splitlines() if s.startswith("=")))
        return "" if got == want.split() and text.endswith(":") else f"results {got}"
    if RUN not in text:
        return "missing СЧЕТ"
    result = text.rsplit(RUN, 1)[1].split("\n", 1)[-1]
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
    if not result.endswith(":"):
        return "no return to prompt"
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
            else "timing loop"
        )
    if name == "factory-06":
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
        return "" if "TECT KЛAB ПPOШEЛ" in result else "keyboard sequence"
    return "no independent reference"


def run(case):
    if not case.path:
        return dict(status="UNSUPPORTED", detail=case.description)
    if not case.path.exists():
        return dict(status="UNVERIFIED", detail="source unavailable")
    folder = OUT / case.name
    folder.mkdir(exist_ok=True, parents=True)
    trace = folder / "tail.csv"
    for artifact in (
        trace,
        folder / "frames.bin",
        folder / "display.bin",
        folder / "console.txt",
        folder / "screens.json",
    ):
        artifact.unlink(missing_ok=True)
    keys = bytearray()
    for i, line in enumerate(case.path.read_text().splitlines(), 1):
        try:
            keys.extend(encode(line))
        except ValueError as exc:
            return dict(status="TRANSCRIPTION UNCERTAIN", detail=f"line {i} {exc}")
    frame_file = folder / "frames.bin"
    env = dict(os.environ, ISKRA_FRAMES=str(frame_file))
    env.pop("ISKRA_TRACE", None)
    try:
        proc = subprocess.run(
            command(), input=keys, capture_output=True, timeout=15, env=env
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
    detail = (
        (stderr or f"runner exited {proc.returncode}")
        if proc.returncode
        else verify(case, text, screens)
    )
    status = "PASS"
    if proc.returncode and ERROR in text:
        detail += " (first diagnostic " + verify(case, text, screens) + ")"
    if detail:
        status = "P7 GAP" if "unknown P7 byte" in detail else "FAIL"
        if case.name == "bottles" and not proc.returncode:
            status = "UNVERIFIED"
        env.pop("ISKRA_FRAMES")
        env.update(ISKRA_TRACE=str(trace), ISKRA_TAIL="1")
        try:
            subprocess.run(
                command(), input=keys, capture_output=True, timeout=30, env=env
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
    )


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
        note = (item["detail"] or c.description).replace("|", "/").replace("\n", " ")
        report.append(
            f"| {c.name} | {item['status']} | {item.get('steps') or ''} | {note} |"
        )
    base = OUT / (args.case or "report")
    base.with_suffix(".json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    )
    base.with_suffix(".md").write_text("\n".join(report) + "\n")
    if args.case and results[args.case]["status"] in (
        "FAIL",
        "P7 GAP",
        "TRANSCRIPTION UNCERTAIN",
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
