"""Build the П7 book from Markdown spreads and cold-start workload records."""

import hashlib
import json
import os
import re
import subprocess
import sys
from base64 import b64encode
from tempfile import TemporaryDirectory
from html import escape
from pathlib import Path

from tools.book_inventory import BOOK, ROOT, OUT, inventory
from tools.book_plates import ERRORS, plate
from tools.compatibility import cases, frames, verify
from tools.console import SCREEN, command, display, encode
from tools.credits import MODERN, listing
from tools.print_html import print_html
from tools.distribution import terminal

TEMPLATES = ROOT / "isa/templates"
DAC = "https://ddanila.github.io/dac/iskra-1256.html"
MARK = re.compile(r"^<!-- example: ([a-z0-9-]+) -->$", re.M)
SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789\u2212")
GLYPHS = str.maketrans("ABCEHKMOPTX", "АВСЕНКМОРТХ")


def examples(rules):
    catalog = json.loads((ROOT / "build/workloads.json").read_text())
    sessions = {row["id"]: row for row in catalog["programs"]}
    records = json.loads((BOOK / "examples.json").read_text())
    for key, record in records.items():
        if (
            not record["result"]
            or not record["rules"]
            or set(record["rules"]) - rules.keys()
        ):
            raise ValueError(f"{key}: incomplete example or unknown rule")
        if "lines" in record:
            if (
                key in sessions
                or "scan" in record
                or "rows" in record
                or not record["lines"]
            ):
                raise ValueError(f"{key}: conflicting exercise and catalog data")
            record["credit"] = MODERN
        else:
            session = sessions[key]
            if not 1 <= record["scan"] <= 89:
                raise ValueError(f"{key}: invalid scan")
            record["lines"] = [
                re.sub(r"^#", "№ ", line).replace("A0", "А0")
                for line in session["lines"]
            ]
            record["credit"] = session["credit"]
        keys = b"".join(
            encode("@4f" if line == "[СТЕРЕТЬ ОПЕРАТОР]" else line)
            for line in record["lines"]
        )
        if "scan" in record and keys.decode().split() != sessions[key]["contacts"]:
            raise ValueError(f"{key}: printed keys differ from the workload")
        record["keys"] = keys
    return records


def outputs(text):
    # The terminal echoes each line after a colon. Keep meaningful indentation.
    if not text.endswith(":"):
        raise ValueError("No return to the П7 prompt")
    return [
        re.sub(r"(?<=\d)Е(?=[+-]\d)", "E", s.lstrip("\t").rstrip().translate(GLYPHS))
        for s in text.replace("\r", "").split("\n")
        if not s.startswith(":")
    ]


def compare(key, record, text):
    actual = outputs(text)
    if "rows" in record:
        # The powers table prints only the first two and last rows in the book.
        if len(actual) != record["rows"]:
            raise ValueError(f"{key}: wrong row count")
        # compatibility.verify checks the omitted rows against 2**n.
        actual = [*actual[:2], "…", actual[-1]]
    if record["result"] != actual:
        raise ValueError(f"{key}: expected {record['result']}, got {actual}")


def replay_tape(lines):
    with TemporaryDirectory() as folder:
        tape = Path(folder) / "square.tap"
        # Follow the lesson in one session, then load the tape on a fresh machine.
        # Without СБРОС the operators would be in memory twice.
        reload = ["F04(2)", "СБРОС", "ВВОД П(,)", "СЧЕТ", "8"]
        listing = ["ПРОГР", "ЛИСТ"]
        text = terminal([*lines, "ВЫВОД П(,)", *reload, *listing], dest=tape)
        lesson = outputs(text)
        loaded = outputs(terminal(reload, source=tape))
        answer = ["           ВЫПОЛНЕН", "?8", " 64.000000"]
        operators = [line for line in lines if line.startswith("№")]
        if (
            lesson[:5] != ["?7", " 49.000000", *answer]
            or loaded != answer
            or len(re.findall(r"^:?\d+ ", text.split("ПPOГP")[-1], re.M))
            != len(operators)
        ):
            raise ValueError(f"Cassette lesson: {lesson}, {loaded}")
        return "saved 7², reloaded after СБРОС and on cold start, 8² = 64"


def replay(records):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    report = {}
    known = {case.name: case for case in cases()}
    for key, record in records.items():
        if record.get("cassette"):
            with TemporaryDirectory() as folder:
                text = terminal(record["lines"], dest=Path(folder) / "test.tap")
            compare(key, record, text)
            (OUT / f"{key}.txt").write_text(text)
            report[key] = "writable cassette, keyboard wait"
            continue
        proc = subprocess.run(
            command(),
            input=record["keys"],
            capture_output=True,
            check=False,
            env=dict(env, ISKRA_RAM_KIB="4"),
            timeout=20,
        )
        status = proc.stderr.decode().strip()
        if proc.returncode or "keyboard wait" not in status:
            raise ValueError(f"{key}: {status}")
        text = display(proc.stdout)
        (OUT / f"{key}.txt").write_text(text)
        discrepancy = verify(known[key], text, []) if "scan" in record else ""
        if discrepancy:
            raise ValueError(f"{key}: {discrepancy}")
        compare(key, record, text)
        report[key] = status
        print(key, status)
    report["cassette"] = replay_tape(records["square-tape"]["lines"])
    print(report["cassette"])
    # The complete magazine listing is an attachment. Check its screen as well
    # as its transcript, including the timed stop in the second generation.
    life = known["life"]
    with TemporaryDirectory() as folder:
        capture = Path(folder) / "frames.bin"
        proc = subprocess.run(
            command(),
            input=b"".join(map(encode, listing(life.path).splitlines())),
            capture_output=True,
            env=dict(
                env, ISKRA_RAM_KIB="8", ISKRA_LONG_RUN="1", ISKRA_FRAMES=str(capture)
            ),
            check=True,
            timeout=30,
        )
        screens = list(frames(capture))
        if not screens or verify(life, display(proc.stdout), screens):
            raise ValueError("Life: missing vertical line or stop")
        report["life"] = proc.stderr.decode().strip()
        print("life", report["life"])
    (OUT / "replay.json").write_text(json.dumps(report, indent=2) + "\n")


def translations(pages):
    report = {}
    for page in pages:
        target = BOOK / "en" / page.name
        digest = hashlib.sha256(page.read_bytes()).hexdigest()
        state = "missing"
        if target.exists():
            text = target.read_text()
            state = (
                "current"
                if (
                    text.startswith(f"<!-- source-sha256: {digest} -->\n")
                    and MARK.findall(text) == MARK.findall(page.read_text())
                )
                else "stale"
            )
        report[page.name] = {"status": state, "sha256": digest}
        print(page.name, state)
    (OUT / "translation.json").write_text(json.dumps(report, indent=2) + "\n")
    if any(
        v["status"] == "stale" or (v["status"] == "missing" and (BOOK / "en").exists())
        for v in report.values()
    ):
        raise ValueError("English review required")


# First lesson of each chapter, in reading order. Keep existing HTML anchors stable.
def chapters(pages):
    starts = {}
    for page in pages:
        match = re.match(r"# (\d+)\. ", page.read_text())
        if match:
            if int(match[1]) != len(starts) + 1:
                raise ValueError(f"{page}: out-of-order chapter")
            starts[page.stem] = int(match[1])
    return starts


CONCEPTS = {
    "Градусы, минуты, секунды": ("09-angles", "ref-radians"),
    "Исправление программы": ("34-edit", "ref-cursor"),
    "Кассета": ("ref-save",),
    "Корень": ("02-first", "ref-power"),
    "Лента": ("37-tape", "ref-save"),
    "Остановка программы": ("26-stop", "ref-step"),
    "Очистка экрана": ("45-guess", "ref-slice"),
    "Ошибки": ("51-help", "53-codes"),
    "Пауза при печати": ("ref-select",),
    "Переменная": ("02-first", "ref-real"),
    "Печать на бумаге": ("ref-select",),
    "Скобки": ("07-brackets", "ref-group"),
    "Степень": ("03-program", "ref-power"),
    "Строка символов": ("18-words", "ref-string"),
    "Табуляция": ("32-table", "ref-print"),
    "Точность": ("10-precision", "ref-select"),
    "Удаление операторов": ("35-erase", "ref-list"),
    "Формат": ("31-format", "ref-width"),
    "Эмулятор": ("01-preface",),
}

REFERENCES = {
    "reset": ("reset-key", "lower", "lock"),
    "start": ("number", "assign"),
    "clear": ("run", "restart"),
    "literal": ("exponent", "negate", "pi"),
    "group": ("plus", "minus", "times", "divide"),
    "power": ("abs", "integer", "sqrt"),
    "log": ("exp", "hip", "sinh", "cosh", "tanh"),
    "radians": ("degrees", "sin", "cos", "tan"),
    "arc": ("asin", "acos", "atan"),
    "real": ("index", "indirect"),
    "string": ("quoted", "char", "indexed-string"),
    "slice": ("hex", "extract"),
    "format": ("parse", "shift"),
    "select": (),
    "input": ("input-string", "tab"),
    "print": (),
    "width": ("newline",),
    "jump": ("label", "less", "greater", "equal"),
    "call": ("subroutine", "dispatch"),
    "switch": ("trap", "stop"),
    "loop": ("end-loop",),
    "cursor": ("insert", "erase", "erase-line", "edit"),
    "list": ("page", "listing", "delete"),
    "step": ("step-sub", "user", "interrupt"),
    "save": ("load", "rewind"),
    "save-data": ("load-data", "skip"),
    "read": ("write", "ready"),
    "send": ("receive",),
    "err25": (),
}


def page_order(page):
    stem = page.stem
    # Keep the original fragment URLs as the reading order changes.
    if stem in ("01-desk", "01-history", "58-tape"):
        return ("56-history", stem)
    if stem == "01-keys":
        return ("37-zkeys", 0)
    if stem == "26-trace":
        return ("21-trace", 0)
    if stem == "26-stop":
        return ("23-stop", 0)
    if stem.startswith("ref-"):
        return ("ref", list(REFERENCES).index(stem[4:]))
    return (stem, 0)


def flowing(page):
    """Reference entries follow one another in print. Other files fill a page."""
    return page.stem.startswith("ref-")


def numbering(pages, printed=None):
    """Map each file to its page. Only the printed layout can place the reference."""
    if printed:
        return {stem: f"{n:02}" for stem, n in printed.items()}
    numbers = {}
    known = True
    for i, page in enumerate(pages, 1):
        known = known and not flowing(page)
        numbers[page.stem] = f"{i:02}" if known else "—"
    return numbers


def reference_entries(pages):
    return {
        rule: page.name
        for page in pages
        if page.stem.startswith("ref-")
        for key in [page.stem[4:]]
        for rule in (key, *REFERENCES[key])
    }


def diagnostic_pages(rules):
    tables = {"73": "53-codes.md", "74": "54-codes.md"}
    return {
        key: tables[row["scan"]] for key, row in rules.items() if key.startswith("err")
    }


def check(pages, rules, records):
    used = []
    entries = reference_entries(pages)
    for page in pages:
        text = page.read_text()
        if not text.startswith("# ") or text.count("\n# "):
            raise ValueError(f"{page}: expected one page title")
        used.extend(MARK.findall(text))
        if page.stem.startswith("ref-"):
            rule = page.stem[4:]
            if rule not in rules or not any(
                rule in records[k]["rules"] for k in MARK.findall(text)
            ):
                raise ValueError(f"{page}: missing example for reference entry")

    language = {key for key in rules if not key.startswith("err")}
    if missing := language - entries.keys():
        raise ValueError(f"Missing language forms: {sorted(missing)}")
    if len(entries) != sum(1 + len(group) for group in REFERENCES.values()):
        raise ValueError("Repeated rule or missing reference page")
    if not REFERENCES.keys() <= entries.keys() or entries.keys() - rules.keys():
        raise ValueError("Missing reference entry or unknown rule")
    if sorted(used) != sorted(records):
        raise ValueError("Each example must appear exactly once")
    entries = diagnostic_pages(rules) | entries
    coverage = {
        key: dict(
            row,
            entry=entries.get(key),
            examples=[n for n, r in records.items() if key in r["rules"]],
        )
        for key, row in rules.items()
    }
    (OUT / "coverage.json").write_text(
        json.dumps(coverage, indent=2, ensure_ascii=False) + "\n"
    )
    print(
        f"{len(REFERENCES)} reference pages, {len(rules)} inventory rows, {len(used)} sessions"
    )


def example(key, record):
    lines = record["lines"]
    timed = any(" ~" in line for line in lines)
    listing = escape(
        "\n".join(line.split(" ~")[0] if timed else line for line in lines)
    )
    manual = record.get("cassette") or "[СТЕРЕТЬ ОПЕРАТОР]" in lines
    copy = "" if timed or manual else '<button class="copy">Скопировать</button>'
    result = escape("\n".join(record["result"]))
    if manual:
        caption = (
            "Опыт с чистой кассетой" if record.get("cassette") else "Набор вручную"
        )
        caption += f" · {key}"
        link = ""
    elif "scan" in record:
        caption = f"Набор · {key} · скан {record['scan']}"
        link = f'<a target="_blank" rel="noopener" href="{DAC}?program={key}">Открыть в эмуляторе ↗</a>'
    else:
        caption = f"Практикум · {key}"
        link = f'<a target="_blank" rel="noopener" href="{DAC}#workbench">Вставить в эмуляторе ↗</a>'
    # A long listing takes two printed columns, with the screen beside them.
    size = ' class="long"' if len(lines) > 24 else ""
    return (
        f'<figure id="{key}"{size} title="{escape(record["credit"])}"><figcaption class="tag">{caption}'
        f'<span class="commands">{copy}{link}</span></figcaption>'
        f'<pre>{listing}</pre><div class="tag">Экран'
        f'<button aria-controls="answer-{key}" aria-expanded="true">Скрыть ответ</button></div>'
        f'<pre id="answer-{key}" class="answer">{result}</pre></figure>'
    )


def manuscript_links(text):
    """Turn links between manuscript files into anchors in the offline edition."""
    # The book's sans font has no superscript minus or zero.
    text = re.sub(" × (?=10[⁰¹²³⁴⁵⁶⁷⁸⁹⁻])", "\u00a0×\u00a0", text)
    text = re.sub(
        "[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: f"<sup>{m[0].translate(SUPERSCRIPT)}</sup>", text
    )
    text = re.sub(r"\[([^\]]+)\]\(([a-z0-9-]+)\.md\)", r'<a href="#\2">\1</a>', text)
    return re.sub(r"\[([^\]]+)\]\((https://[^\s)]+)\)", r'<a href="\2">\1</a>', text)


def markup(block, records):
    match = MARK.fullmatch(block)
    if match:
        return example(match[1], records[match[1]])
    if block == "<!-- keys: manual-05 -->":
        labels = list("36*8.25+35") + ["SQR", "=>", "А", "0", "0", "ПУСК"]
        if encode("".join(labels[:-1])) != records["manual-05"]["keys"]:
            raise ValueError("Key diagram mismatch")
        return (
            '<div class="keys">'
            + "".join(f"<kbd>{escape(k)}</kbd>" for k in labels)
            + "</div>"
        )
    if block.startswith("→ "):
        steps = block[2:].split(" → ")
        return (
            '<div class="route">'
            + "<span>→</span>".join(f"<b>{escape(step)}</b>" for step in steps)
            + "</div>"
        )
    if block.startswith("1. "):
        items = [line.split(". ", 1) for line in block.splitlines()]
        if [n for n, _ in items] != [str(n + 1) for n in range(len(items))]:
            raise ValueError(f"Bad numbered list: {block}")
        body = "".join(f"<li>{markup(text, records)[3:-4]}</li>" for _, text in items)
        return f"<ol>{body}</ol>"
    if block.startswith("|"):
        rows = [
            [escape(cell.strip()) for cell in line.strip("|").split("|")]
            for line in block.splitlines()
        ]
        if (
            len(rows) < 3
            or any(len(row) != 2 for row in rows)
            or rows[1] != ["---", "---"]
        ):
            raise ValueError(f"Expected a two-column table: {block}")
        head = "".join(f"<th>{cell}</th>" for cell in rows[0])
        body = "".join(
            f"<tr><td>{term}</td><td>{manuscript_links(meaning)}</td></tr>"
            for term, meaning in rows[2:]
        )
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
    if match := re.fullmatch(r"<!-- plate: ([a-z0-9-]+) -->", block):
        return plate(match[1], DAC)
    if block.startswith("    "):
        return (
            '<pre class="listing">'
            + escape("\n".join(line[4:] for line in block.splitlines()))
            + "</pre>"
        )
    if block == "<!-- exhibit -->":
        return f'<p><a target="_blank" rel="noopener" href="{DAC}">{DAC.removeprefix("https://")} ↗</a></p>'
    if block.startswith("<!--") or block.count("`") % 2:
        raise ValueError(f"Bad markup: {block}")
    for prefix, tag in [("# ", "h1"), ("## ", "h2"), ("> ", "aside"), ("", "p")]:
        if block.startswith(prefix):
            body = re.sub(
                r"`([^`]+)`", r"<code>\1</code>", escape(block[len(prefix) :])
            )
            return f"<{tag}>{manuscript_links(body)}</{tag}>"


def cover_grid():
    """The ISA cover's 32 × 8 grid with the БОСГИ renderer's five-dot letters."""
    word = ":СЧЕТ"
    cells = bytes(SCREEN.index(c) for c in word).ljust(1024)
    raster = subprocess.check_output(
        [ROOT / "build/bosgi/reference"], input=bytes([64, 0, 0, 0]) + cells
    )
    dots = []
    for y in range(8):
        for x in range(32):
            slot, bit = divmod(x - 1, 6)
            color = "#456078"
            if 0 <= slot < len(word) and bit < 5 and y < 7:
                row = raster[(y + 2) * 64 + slot]
                if row & (16 >> bit):
                    color = "#f5a380" if slot == 0 else "#83d8c6"
            dots.append(
                f'<rect x="{22 * x}" y="{22 * y}" width="16" height="16" rx="2" fill="{color}"/>'
            )
    return f'<svg viewBox="0 0 700 178" role="img" aria-label="{word}">{"".join(dots)}</svg>'


SUPPLEMENTS = {
    "01-desk": "Из истории",
    "01-keys": "Клавиатура",
    "48-tricks": "Опыты",
    "51-help": "Поиск ошибок",
    "53-codes": "Диагностика",
    "55-basic": "Бейсик",
    "57-return": "Эпилог",
    "60-sources": "Источники",
}


def sections(pages):
    links = {stem: f"Гл. {n}" for stem, n in chapters(pages).items()}
    links["01-keys"] = "Клавиши"
    reference = next(page.stem for page in pages if page.stem.startswith("ref-"))
    links[reference] = "Справочник"
    if any(page.stem == "zz-index" for page in pages):
        links["zz-index"] = "Указатель"
    return links


def contents(pages, numbers):
    sections_by_id = sections(pages)
    links = []
    for page in pages:
        stem = page.stem
        if stem not in sections_by_id and stem not in (
            *SUPPLEMENTS,
            "01-preface",
            "28-solutions",
        ):
            continue
        heading = (
            "Справочник"
            if stem.startswith("ref-")
            else page.read_text().splitlines()[0][2:]
        )
        if stem == "48-tricks":
            links.append("<h2>Дополнения</h2>")
        style = ' class="chapter-start"' if heading[0].isdigit() else ""
        links.append(
            f'<a href="#{stem}"{style}>{escape(heading)}<b>{numbers[stem]}</b></a>'
        )
    return "".join(links)


def alphabetical(pages, records, part=None, numbers=None):
    rules = inventory()
    numbers = numbers or numbering(pages)
    order = [page.stem for page in pages]
    entries = reference_entries(pages)
    terms = {}

    def add(term, stem):
        terms.setdefault(term, set()).add(stem)

    def name(rule):
        if rule.startswith("err"):
            return f"Ошибка {int(rule[3:])}"
        return rules[rule]["form"]

    for page in pages:
        for key in MARK.findall(page.read_text()):
            if key == "grid":
                add("Вложенные циклы", page.stem)
            for rule in records[key]["rules"]:
                if name(rule) not in terms:
                    add(name(rule), page.stem)
    for rule, filename in (diagnostic_pages(rules) | entries).items():
        add(name(rule), Path(filename).stem)
    for term, rule in {
        "Ввод числа": "input",
        "Индекс": "indirect",
        "Метка": "label",
        "Округление": "select",
        "Подпрограмма": "call",
        "Присваивание": "assign",
        "Символьная переменная": "string",
        "Счётчик": "loop",
        "Условный переход": "jump",
    }.items():
        if name(rule) in terms:
            terms[term] = terms[name(rule)]

    for term, stem in {
        "ВВОД П": "37-tape",
        "ВЫВОД П": "37-tape",
        "РЕД": "34-edit",
        "ЛИСТ": "33-list",
        "Клавиатура": "01-keys",
        "Жизнь": "46-life",
        "Календарь": "44-year",
        "Бейсик": "55-basic",
        "Искра-125, 1250, 1251": "47-iskra125",
        "Память": "33-list",
        "Кассета": "37-tape",
        "График": "43-plot",
    }.items():
        add(term, stem)
    for term, stems in CONCEPTS.items():
        for stem in stems:
            add(term, stem)
    # The error table lists every number. Keep those that lead anywhere else.
    for code, stem in ERRORS.items():
        add(f"Ошибка {code}", stem)
    tables = {Path(name).stem for name in diagnostic_pages(rules).values()}
    terms = {k: v for k, v in terms.items() if k == "Ошибки" or v - tables}

    def sort_key(term):
        text = term.casefold().replace("ё", "е")
        return text[0].isalpha(), re.sub(r"\d+", lambda m: m[0].zfill(3), text)

    rows = []
    for term in sorted(terms, key=sort_key):
        if part is not None and ("К" <= term[0].upper() <= "Я") != part:
            continue
        links = " ".join(
            f'<a href="#{stem}">{numbers[stem].lstrip("0")}</a>'
            for stem in sorted(terms[term], key=order.index)
        )
        rows.append(f"<div><code>{escape(term)}</code><span>{links}</span></div>")
    return '<div class="alphabet">' + "".join(rows) + "</div>"


def sheet(page, records, numbers, pages=(), chapter=1):
    blocks = page.read_text().strip().split("\n\n")
    style, label = "practice parallel", f"Глава {chapter:02}"
    if page.stem == "00-title":
        style, label = "cover", "Входной язык"
        title, subtitle = escape(blocks[0][2:]).split(". ", 1)
        body = f"""<div><h1>{title}</h1><h2>{subtitle}</h2>
        <p>{escape(blocks[1])}</p><p><b>{escape(blocks[2])}</b><br>{MODERN}</p></div>
        {cover_grid()}<p>Русское издание &nbsp; / &nbsp; П7<br>Искра-1256 &nbsp; · &nbsp; Процессор интерпретирующий</p>"""
    else:
        extra = ""
        if page.stem == "00-toc":
            style, label = "contents", "Содержание"
            extra = contents(pages, numbers)
        elif page.stem == "card":
            style, label = "card", "Памятка"
        elif flowing(page):
            style, label = "practice parallel flow", "Справочник"
        elif page.stem == "01-preface":
            style, label = "", "Предисловие"
        elif page.stem in ("zz-index", "zz-index-more"):
            style, label = "index", "Указатель"
            extra = alphabetical(pages, records, page.stem == "zz-index-more", numbers)
        elif page.stem == "28-solutions":
            style, label = "practice parallel", "Решения"
        elif page.stem.startswith("01-") or page.stem >= "48-tricks":
            label = next(
                title
                for start, title in reversed(SUPPLEMENTS.items())
                if page.stem >= start
            )
            if page.stem == "58-tape":
                label = SUPPLEMENTS["01-desk"]
            style = "practice parallel supplement"
        body = markup(blocks[0], records) + extra
        body += "".join(markup(b, records) for b in blocks[1:-1])
        body += f'<div class="quiet">{markup(blocks[-1], records)}</div>'
    # A plate leaves room for page numbers, which only the finished layout knows.
    body = re.sub(r'<b data-number="([^"]+)"></b>', lambda m: str(numbers[m[1]]), body)
    if page.stem == "ref-" + next(iter(REFERENCES)):
        intro = (BOOK / "reference.md").read_text().replace("](ru/", "](")
        body = "".join(markup(b, records) for b in intro.strip().split("\n\n")) + body
    if flowing(page) or page.stem == "01-preface":
        # Paper cannot follow a link. Two digits hold the place in the first print.
        body = re.sub(
            r'<a href="#([a-z0-9-]+)">.*?</a>',
            lambda m: (
                f'{m[0]}<span class="folio"> (с.\u00a0{folio(numbers[m[1]])})</span>'
            ),
            body,
        )
    return f"""<section id="{page.stem}" class="{style}">
    <header><span>ISKRA / 1256</span><span>{label}</span></header>
    {body}<footer><span>П7 &nbsp; / &nbsp; RU</span>
    <span>Пробное издание · {MODERN}</span><span>{numbers[page.stem]}</span></footer></section>"""


def edition():
    """Only the cover shows the edition. Raise its number with each publication."""
    return (BOOK / "ru/00-title.md").read_text().split("\n\n")[2].strip()


def check_edition(folder):
    """Refuse to publish different text under a number that is already out."""
    old, new = (Path(d) / "iskra-p7-ru.html" for d in (folder, OUT))
    if not old.exists() or old.read_bytes() == new.read_bytes():
        return
    if f"<b>{edition()}</b>" in old.read_text():
        raise ValueError(f"{edition()} is published. Raise it in book/ru/00-title.md")


def folio(number):
    return "00" if number == "—" else number.lstrip("0")


def fonts():
    """Embed the book's own fonts. The page breaks depend on their widths."""
    rules = []
    for kind, family in (("sans", "Liberation Sans"), ("mono", "DejaVu Sans Mono")):
        for style, weight in (("regular", 400), ("bold", 700)):
            data = (BOOK / f"fonts/{kind}-{style}.woff2").read_bytes()
            rules.append(
                f'@font-face{{font-family:"{family}";font-weight:{weight};'
                f"src:url(data:font/woff2;base64,{b64encode(data).decode()})}}"
            )
    return "\n".join(rules)


def render(pages, records, name, printed=None):
    numbers = numbering(pages, printed)
    starts = chapters(pages)
    chapter = 0
    sheets = []
    for page in pages:
        chapter = starts.get(page.stem, chapter)
        sheets.append(sheet(page, records, numbers, pages, chapter))
    content = "".join(sheets)
    nav = script = ""
    if len(pages) > 1:
        links = " ".join(
            f'<a href="#{stem}">{title}</a>' for stem, title in sections(pages).items()
        )
        nav = f"""<nav><a href="#00-title">ИСКРА / 1256</a><a href="#00-toc">Содержание</a>
        {links}
        <button id="practice" aria-pressed="false">Скрыть ответы</button>
        <input type="search" aria-label="Поиск по тексту" placeholder="Слово, команда, пример">
        <div id="matches" aria-live="polite" data-index="main section" data-empty="Совпадений нет"></div></nav>"""
        script = (
            (TEMPLATES / "search.js").read_text()
            + "\n"
            + (BOOK / "practice.js").read_text()
        )
    ids = re.findall(' id="([^"]+)"', nav + content)
    targets = re.findall('(?:href="#|data-page=")([^"]+)"', nav + content)
    if len(set(ids)) != len(ids) or set(targets) - set(ids):
        raise ValueError("Duplicate or missing book anchor")
    css = "\n".join(
        [
            fonts(),
            (TEMPLATES / "manual.css").read_text(),
            (BOOK / "book.css").read_text().replace("CREDIT", MODERN),
        ]
    )
    title = escape(pages[0].read_text().splitlines()[0][2:])
    html = (
        f'<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{title}</title><style>{css}</style>"
        f"<body>{nav}<main>{content}</main><script>{script}</script></body></html>"
    )
    dest = OUT / f"{name}.html"
    dest.write_text(html)
    return dest


def layout(pages, pdf, count):
    """Find the first printed page of each file from the PDF link targets."""
    text = subprocess.check_output(["pdfinfo", "-dests", pdf], text=True)
    targets = {
        stem: int(n) for n, stem in re.findall(r'^ *(\d+) \[.*\] "(.+)"$', text, re.M)
    }
    flow = [i for i, page in enumerate(pages) if flowing(page)]
    printed = {}
    for i, page in enumerate(pages):
        if flow and i > flow[-1]:
            n = count - len(pages) + i + 1
        elif i in flow:
            n = targets[page.stem]
        else:
            n = i + 1
        if targets.get(page.stem, n) != n:
            raise ValueError(f"{page}: starts on page {targets[page.stem]}, not {n}")
        printed[page.stem] = n
    if not flow and count != len(pages):
        raise ValueError(f"{pdf}: {count} pages instead of {len(pages)}")
    return printed


def publish(pages, records, name):
    src = render(pages, records, name)
    pdf = src.with_suffix(".pdf")
    sheets = print_html(src, pdf).split("\f")[:-1]
    printed = layout(pages, pdf, len(sheets))
    if any(map(flowing, pages)):
        # Print again with the page numbers in the contents and the index.
        render(pages, records, name, printed)
        sheets = print_html(src, pdf).split("\f")[:-1]
        if layout(pages, pdf, len(sheets)) != printed:
            raise ValueError(f"{name}: page numbers moved the text")
    for n, body in enumerate(sheets, 1):
        if (
            not body.rstrip().endswith(f"{n:02}")
            or MODERN.lower() not in body.lower()
            or "\ufffd" in body
        ):
            raise ValueError(f"{name}, page {n}: missing page marker or glyph")
    ends = [*list(printed.values())[1:], len(sheets)]
    for page, end in zip(pages, ends):
        body = "".join(sheets[printed[page.stem] - 1 : end]).lower()
        if any(key not in body for key in MARK.findall(page.read_text())):
            raise ValueError(f"{page}: missing example")


def main(action, folder=None):
    if action == "edition":
        check_edition(folder)
        return
    OUT.mkdir(exist_ok=True, parents=True)
    rules = inventory()
    records = examples(rules)
    pages = sorted((BOOK / "ru").glob("*.md"), key=page_order)
    if action == "test":
        replay(records)
        return
    check(pages, rules, records)
    if action == "translation":
        translations(pages)
    elif action == "card":
        publish([BOOK / "card.md"], records, "iskra-p7-card-ru")
    elif action == "pdf":
        publish(pages, records, "iskra-p7-ru")
    else:
        render(pages, records, "iskra-p7-ru")


if __name__ == "__main__":
    main(*sys.argv[1:])
