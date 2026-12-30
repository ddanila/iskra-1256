"""Build the П7 book from Markdown spreads and cold-start workload records."""

import hashlib
import json
import os
import re
import subprocess
import sys
from html import escape

from tools.book_inventory import BOOK, ROOT, OUT, inventory
from tools.compatibility import cases, verify
from tools.console import command, display, encode
from tools.print_html import print_html

DAC = "https://ddanila.github.io/dac/iskra-1256.html"
MARK = re.compile(r"^<!-- example: ([a-z0-9-]+) -->$", re.M)
GLYPHS = str.maketrans("ABCEHKMOPTX", "АВСЕНКМОРТХ")


def examples(rules):
    catalog = json.loads((ROOT / "build/workloads.json").read_text())
    sessions = {row["id"]: row for row in catalog["programs"]}
    records = json.loads((BOOK / "examples.json").read_text())
    for key, record in records.items():
        session = sessions[key]
        if (
            not record["result"]
            or not record["rules"]
            or set(record["rules"]) - rules.keys()
            or not 1 <= record["scan"] <= 89
        ):
            raise ValueError(f"{key}: incomplete example or unknown rule")
        lines = [
            re.sub(r"^#", "№ ", line).replace("A0", "А0") for line in session["lines"]
        ]
        keys = b"".join(map(encode, lines))
        if keys.decode().split() != session["contacts"]:
            raise ValueError(f"{key}: printed keys differ from the workload")
        record.update(lines=lines, keys=keys, credit=session["credit"])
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


def replay(records):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    report = {}
    known = {case.name: case for case in cases()}
    for key, record in records.items():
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
        discrepancy = verify(known[key], text, [])
        if discrepancy:
            raise ValueError(f"{key}: {discrepancy}")
        compare(key, record, text)
        report[key] = status
        print(key, status)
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


def check(pages, rules, records):
    used = []
    entries = {}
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
            entries[rule] = page.name
    if not {"jump", "loop", "print", "err25"} <= entries.keys():
        raise ValueError("Missing pilot reference entry")
    if sorted(used) != sorted(records):
        raise ValueError("Each example must appear exactly once")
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
        f"{len(entries)} reference pages, {len(rules)} inventory rows, {len(used)} sessions"
    )


def example(key, record):
    listing = escape("\n".join(record["lines"]))
    result = escape("\n".join(record["result"]))
    return (
        f'<figure id="{key}" title="{escape(record["credit"])}"><figcaption>Набор · {key} · скан {record["scan"]} '
        f'<a href="{DAC}?program={key}">Открыть в эмуляторе ↗</a></figcaption>'
        f'<pre>{listing}</pre><figcaption>Экран</figcaption><pre class="screen">{result}</pre></figure>'
    )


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
    if block == "<!-- exhibit -->":
        return f'<p><a href="{DAC}">Архив · Открыть «Искру-1256» ↗</a></p>'
    if block.startswith("<!--") or block.count("`") % 2:
        raise ValueError(f"Bad markup: {block}")
    for prefix, tag in [("# ", "h1"), ("## ", "h2"), ("> ", "aside"), ("", "p")]:
        if block.startswith(prefix):
            body = re.sub(
                r"`([^`]+)`", r"<code>\1</code>", escape(block[len(prefix) :])
            )
            return f"<{tag}>{body}</{tag}>"


def render(pages, records, name):
    links, content = [], []
    for i, page in enumerate(pages, 1):
        blocks = page.read_text().strip().split("\n\n")
        heading = escape(blocks[0][2:])
        links.append(f'<a href="#{page.stem}">{heading}</a>')
        body = "".join(markup(b, records) for b in blocks)
        content.append(
            f'<article id="{page.stem}"><header>Искра-1256 · П7 <span>Пробное издание / {i:02}</span></header>{body}</article>'
        )
    css = (BOOK / "book.css").read_text()
    search = (
        """<label>Поиск по тексту <input type="search" id="query"></label>
    <script>
    document.querySelector('#query').oninput = function () {
      const term = this.value.trim().toLowerCase();
      for (const link of document.querySelectorAll('nav a')) {
        const page = document.getElementById(link.hash.slice(1));
        link.hidden = !page.textContent.toLowerCase().includes(term);
      }
    };
    </script>"""
        if len(pages) > 1
        else ""
    )
    html = (
        f'<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(pages[0].read_text().splitlines()[0][2:])}</title><style>{css}</style>"
        f"<body><nav>{search}{''.join(links)}</nav><main>{''.join(content)}</main></body></html>"
    )
    dest = OUT / f"{name}.html"
    dest.write_text(html)
    return dest


def publish(pages, records, name):
    src = render(pages, records, name)
    text = print_html(src, src.with_suffix(".pdf"))
    printed = text.split("\f")[:-1]
    if len(printed) != len(pages):
        raise ValueError(f"{name}: {len(printed)} pages instead of {len(pages)}")
    for n, (page, body) in enumerate(zip(pages, printed), 1):
        if (
            f"/ {n:02}" not in body
            or "\ufffd" in body
            or any(key not in body for key in MARK.findall(page.read_text()))
        ):
            raise ValueError(f"{page}: missing page marker, glyph or example")


def main(action):
    OUT.mkdir(exist_ok=True, parents=True)
    rules = inventory()
    records = examples(rules)
    order = ["print", "loop", "jump", "err25"]

    def page_order(page):
        key = page.stem.removeprefix("ref-")
        return ("ref", order.index(key)) if key in order else (page.stem, 0)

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
    main(sys.argv[1])
