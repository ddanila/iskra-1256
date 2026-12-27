"""Generate operator sheets and verify them on cold П7 machines."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from . import physical
from .console import command, display, encode
from .credits import MODERN, stamp

OUT = Path("build/distribution")
GUIDE = Path("tools/distribution.html")
SAVE = "ВЫВОДП(,)"
LOAD = "ВВОДП(,)"
RUN = "СЧЕТ"
BUDGET = 600000000  # instructions for typing and playing a long listing
PROGRAMS = ("calibration", "cascade", "sokoban", "maze", "game2048", "laser", "xonix", "junkyard", "seabattle", "chess4", "chess")
# Keys that show four different screens and leave the game.
PLAYS = {
    "cascade": "@04 05 00 4e",
    "sokoban": "@08 04 04 4e",
    "maze": "@51 08 06 4e",
    "game2048": "@51 04 02 4e",
    "laser": "@51 05 06 4e",
    "xonix": "@51 04 02 4e",
    "junkyard": "@51 04 05 4e",
    "seabattle": "@51 51 05 4e",
    "chess4": "@01 05 02 4e",
    "chess": "@01 01 55 4e",
}


# 007-30 execution 1, appendix 1. Coordinates are schematic key centres
# in half-key units. Keep the two blank-producing switches distinct.
def keyboard():
    layout = {}

    def row(x, y, start, labels):
        for i, label in enumerate(labels.split()):
            layout[start + i] = [x + i * 2, y, *label.split("|")]

    row(0, 0, 92, " ".join(f"{i + 15}|{i}" for i in range(1, 16)))
    for i, sw in enumerate([107, 86, 87, 88, 91, 90, 89, 108]):
        row(30 + i * 2, 0, sw, "ВСТ ↑ ⇤ ← → ⇥ ↓ RESET".split()[i])
    row(2, 3, 17, ';|+ 1|! 2|" 3|# 4|¤ 5|% 6|& 7|′ 8|( 9|) 0|π −|=')
    row(26, 3, 34, "⇒")
    row(3, 5, 45, "Й|J Ц|ЦИКЛ У|U К|K Е|СЕЛЕКТ( Н|N Г|G Ш|[ Щ|] З|Z Х|HEX")
    row(25, 5, 29, ":|∗")
    row(4, 7, 56, "Ф|F Ы|ВЫВОД В|ВВОД А|Y П|ПЕРЕХ Р|R О|O Л|L Д|D Ж|V Э")
    row(26, 7, 30, ".|>")
    row(5, 9, 75, "Я|Q")
    row(7, 9, 67, "Ч|ПЕЧАТЬ С|S М|STR( И|I Т|СТОП Ь Б Ю|W")
    row(23, 9, 31, ",|< /|? —")
    row(1, 7, 110, "ФИКС")
    row(1, 11, 109, "SHIFT")
    row(15, 11, 16, "Пробел")
    row(26, 11, 82, "ПУСК")
    for i, sw in enumerate([35, 78, 76, 77, 79]):
        row(30, 3 + 2 * i, sw, "ЗН СБРОС ПРОГР СЧЕТ ОСТАН".split()[i])
    row(32, 3, 36, "SIN COS TAN ARC|ГР HYP|РГ")
    row(38, 5, 41, "LN|ABS EXP|INT")
    row(38, 7, 43, "(|∧ )|SQR")
    for i in range(3):
        row(32, 9 - 2 * i, 2 + 3 * i, " ".join(str(j + 3 * i) for j in (1, 2, 3)))
    row(33, 11, 1, "0")
    row(36, 11, 11, ".")
    row(38, 9, 12, "−")
    row(40, 9, 14, "/")
    row(38, 11, 13, "+")
    row(40, 11, 15, "∗")
    for i, sw in enumerate([85, 81, 83, 80, 84]):
        row(44, 3 + 2 * i, sw, "РЕД ЛИСТ СТ.СИМ СТ.ОП №".split()[i])
    return layout


def keys(line):
    return [int(k, 16) for k in encode(line).split()]


def instructions(line, layout):
    steps = []
    for code in keys(line):
        sw = (code & 127) + 1
        label = layout[sw][2 + (code >> 7)]
        steps.append([sw, label])
    return steps


def replay(steps, layout):
    return [sw - 1 + 128 * layout[sw][2:].index(label) for sw, label in steps]


def terminal(lines, source=None, dest=None, *, kib=4):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(ISKRA_RAM_KIB=str(kib), ISKRA_LONG_RUN="1")
    if source:
        env["ISKRA_TAPE_IN"] = str(source)
    if dest:
        env["ISKRA_TAPE_OUT"] = str(dest)
        env["ISKRA_TAPE_MODEL"] = "physical" if dest.suffix == ".flux" else "instant"
    result = subprocess.run(
        command(),
        input=b"".join(map(encode, lines)),
        capture_output=True,
        check=True,
        env=env,
        timeout=90,
    )
    text = display(result.stdout).replace("\r\n", "\n")
    if not text.endswith(":") or b"keyboard wait 183a" not in result.stderr:
        raise ValueError((lines[-1], text[-200:], result.stderr[-100:]))
    return text


def groups(lines):
    start = cost = 0
    for i, line in enumerate(lines):
        size = len(keys(line))
        if i - start == 12 or cost + size > 190:
            yield start, i
            start, cost = i, 0
        cost += size
    yield start, len(lines)


def memory(text):
    return int(re.search(r"ПAMЯTЬ=(\d+)\n:$", text)[1])


def guide(lines, layout, kib):
    blocks, sequence = [], []
    for start, end in groups(lines):
        sequence.extend(lines[start:end] + ["ЛИСТ"])
        blocks.append(dict(first=start + 1, last=end))
    transcript = terminal(sequence, kib=kib)
    chunks = transcript.split("CBOБOДHAЯ ПAMЯTЬ=")
    for block, chunk in zip(blocks, chunks[1:], strict=True):
        block["free"] = int(chunk.splitlines()[0])
    rows = []
    # A statement may hold colons. The next prompt has a number or a report.
    prompt = r"^:(\d+ .+?)\n(?=:(?:\d+ | {3}))"
    echoes = re.findall(prompt, transcript, re.M | re.S)
    for i, (line, echo) in enumerate(zip(lines, echoes, strict=True), 1):
        assert echo.startswith(f"{i} ")
        rows.append(dict(number=i, echo=echo, steps=instructions(line, layout)))
    return blocks, rows, sequence


def repair_tests(lines):
    # Exercise all repairs at the same internal insertion point.
    a, b = lines[:2]
    rest = lines[2:4]
    target = [a, b, *rest]
    end = f"ПРОГР {len(target)}"

    def listing(seq):
        return terminal(seq + [end, "ЛИСТ"]).split(f"ПPOГP {len(target)}\n")[-1]

    expected = listing(target)
    cases = [
        [a, *rest, "ПРОГР 1", b],
        [a, b, b, *rest, "РЕД 2", "@4f"],
        [a, a, *rest, "РЕД 2", "@4f", b],
        [a, "@53 02 0c 4f", b, *rest],
        [a, "#2+", b, *rest],
    ]
    for seq in cases:
        assert listing(seq) == expected, seq
    assert "OШИБKA 1" in terminal(["#2+"])
    if rest:
        # One wrong digit changes the listing and leaves the size alone.
        wrong = re.sub(r"\d(?=\D*$)", lambda m: str(9 - int(m[0])), rest[-1])
        bad = [*target[:-1], wrong]
        assert listing(bad) != expected and memory(listing(bad)) == memory(expected)


def playback(name, sequence, flux, tape, circuit, *, trace, kib):
    physical.OUT.mkdir(parents=True, exist_ok=True)
    play = encode(RUN) + (encode(PLAYS[name]) if name in PLAYS else b"")

    def screens(prefix):
        waits = [
            s.split()
            for s in prefix.with_suffix(".trace").read_text().splitlines()
            if s.startswith("W ")
        ]
        assert waits[-1][2] == "183a"
        if name in PLAYS:
            frames = [w[4] for w in waits if w[2] == "1f3b"]
            assert len(set(frames)) == len(frames) == 4
            return frames
        return []

    expected = screens(
        physical.run(trace, b"".join(map(encode, sequence)) + play, kib=kib, budget=BUDGET)
    )
    for variant in ["base", "01", "02"]:
        # The circuit model has no 64 KiB memory board.
        both = circuit and variant == "base" and kib <= 8
        runner = physical.compare if both else physical.run
        prefix = runner(
            f"{trace}-{variant}",
            encode(LOAD) + play,
            source=flux,
            kib=kib,
            budget=BUDGET,
            **{"005": variant},
        )
        physical.check(prefix, tape)
        assert screens(prefix) == expected
    return expected


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(name, workload, folder, circuit=False, *, listing=None):
    lines = workload["lines"][:-1]
    kib = workload["ramKiB"]
    assert workload["lines"][-1] == RUN
    assert all(line.startswith("#") for line in lines)
    layout = keyboard()
    blocks, rows, sequence = guide(lines, layout, kib)
    codes = [k for row in rows for k in replay(row["steps"], layout)]
    assert codes + keys(RUN) == [int(k, 16) for k in workload["contacts"]]
    repair_tests(lines)
    base = folder / name
    source = base.with_suffix(".txt")
    source.write_text(stamp(f"software/{name}.txt", "\n".join(workload["lines"]) + "\n"))
    assert source.read_bytes() == (listing or Path("software", source.name)).read_bytes()
    tap, flux = base.with_suffix(".tap"), base.with_suffix(".flux")
    terminal(lines + [SAVE], dest=tap, kib=kib)
    tape = tap.read_bytes()
    assert tape and len(tape) % 256 == 0
    terminal(sequence + ["F04(2)", SAVE], dest=flux, kib=kib)
    physical.inspect(flux, tape, 256)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "copy.tap"
        terminal([LOAD, "F04(2)", SAVE], source=tap, dest=copy, kib=kib)
        assert copy.read_bytes() == tape
        if 32 in codes:
            spaces = "@" + bytes(15 if c == 32 else c for c in codes).hex()
            alt = Path(tmp) / "space.tap"
            terminal([spaces, SAVE], dest=alt, kib=kib)
            assert alt.read_bytes() == tape
    review = [f"ПРОГР {len(lines)}", "ЛИСТ"]
    stored = terminal(["F04(2)", LOAD, *review], source=tap, kib=kib)
    assert memory(stored) == blocks[-1]["free"]
    # A branch to П03 echoes as typed but lists as П3. Capture both views.
    marker = f"ПPOГP {len(lines)}\n"
    listing = stored.split(marker)[1]
    assert listing == terminal(sequence + review, kib=kib).split(marker)[1]
    # A wrapped string can put a number at the start of a line. Look for the next one.
    entries, rest = [], listing.split("\n:")[0]
    for row in rows[1:]:
        entry, found, rest = rest.partition(f"\n{row['number']} ")
        assert found, f"statement {row['number']} is missing from ЛИСТ"
        entries.append(entry)
        rest = found[1:] + rest
    entries.append(rest)
    for row, entry in zip(rows, entries, strict=True):
        assert entry.startswith(f"{row['number']} ")
        if entry.replace("\n", "") != row["echo"].replace("\n", ""):
            row["listing"] = entry
    if name == "calibration":
        assert "5.0000000" in terminal([LOAD, RUN], source=tap)
    # Keep trial recordings separate from the published edition's bus traces.
    trace = "dist-" + name + ("-" + sha(source)[:12] if listing else "")
    frames = playback(name, sequence, flux, tape, circuit, trace=trace, kib=kib)
    commands = {
        s: instructions(s, layout) for s in ["СБРОС", "ЛИСТ", SAVE, "F04(2)", LOAD, RUN]
    }
    for line, steps in commands.items():
        assert replay(steps, layout) == keys(line)
    data = dict(
        program=name,
        credit=MODERN,
        version=sha(source)[:12],
        ramKiB=kib,
        empty=memory(terminal(["ЛИСТ"], kib=kib)),
        keyboard="007-30 · 1",
        contacts=len(codes),
        shifted=sum(c >= 128 for c in codes),
        minutesAtTwoPerSecond=round(len(codes) / 120, 1),
        layout=layout,
        commands=commands,
        blocks=blocks,
        rows=rows,
        verification=dict(
            hardware="unverified",
            zones=len(tape) // 256,
            crb=["base", "01", "02"],
            gameScreens=frames,
        ),
    )
    if "edition" in workload:
        data["edition"] = workload["edition"]
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    base.with_suffix(".json").write_text(payload + "\n")
    print(
        name, len(rows), "statements,", len(codes), "contacts,", len(blocks), "groups"
    )
    return payload


def printed(html, blocks):
    """Print the sheets and check that each group is on its own page."""
    pdf = html.with_suffix(".pdf")
    browser = os.environ.get("CHROME", "google-chrome")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--user-data-dir=" + profile,
                "--print-to-pdf=" + str(pdf.resolve()),
                html.resolve().as_uri(),
            ],
            check=True,
            timeout=60,
        )
    pages = (
        subprocess.check_output(["pdftotext", "-layout", pdf, "-"]).decode().split("\f")
    )
    assert len(pages) == len(blocks) + 3 and "ПУСК" in pages[0]
    assert all(MODERN in page for page in pages[:-1])
    for block, page in zip(blocks, pages[1:-2], strict=True):
        assert f"Statements {block['first']}–{block['last']}" in page
        assert f"ПАМЯТЬ={block['free']}" in page


def publish(folder, name, payload):
    html = folder / (name + ".html")
    html.write_text(
        GUIDE.read_text().replace("/*DATA*/", payload.replace("</", "<\\/"))
    )
    if json.loads(payload)["ramKiB"] == 4:
        printed(html, json.loads(payload)["blocks"])
    else:
        # Hundreds of sheets and megabytes of pulses that nobody would use.
        (folder / (name + ".flux")).unlink()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    manifest = {
        k: v
        for k, v in json.loads(payload).items()
        if k not in ("rows", "blocks", "layout", "commands")
    }
    manifest.update(
        revision=revision, sha256={p.name: sha(p) for p in folder.iterdir()}
    )
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    OUT.mkdir(exist_ok=True)
    shutil.copytree(folder, OUT / name, dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    parser.add_argument("program", choices=PROGRAMS, nargs="?", default="cascade")
    args = parser.parse_args()
    workloads = json.loads(Path("build/workloads.json").read_text())
    for name in PROGRAMS if args.test else dict.fromkeys(["calibration", args.program]):
        with tempfile.TemporaryDirectory(dir="build") as tmp:
            folder = Path(tmp)
            payload = generate(name, workloads[name], folder, circuit=args.test)
            if not args.test:
                publish(folder, name, payload)


if __name__ == "__main__":
    main()
