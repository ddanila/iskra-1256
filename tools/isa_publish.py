"""Generate self-contained HTML and both print products from a single catalogue."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

from tools import isa_ru as ru
from tools.credits import MODERN, REPOSITORY
from tools.isa_audit import SOURCES, TAG, VERSION, effects, primary, source_link
from tools.isa_entries import FIXTURE, entries
from tools.isa_findings import ERRATA, FINDINGS, PROOFS
from tools.isa_manual import CAT, GLOSSARY, ISA, OUT, RULES, inventory

ROWS = list(entries())
TABLE = inventory()
ALIASES = CAT["aliases"]
URL = f"{REPOSITORY}/blob/{TAG}/"
CHAPTERS = sorted((ISA / "en").glob("*.md"))
HEADINGS = [p.read_text().splitlines()[0][2:] for p in CHAPTERS]
LEGEND = ["Control", "Arithmetic", "Memory", "Logic", "Decimal / I/O", "Experimental", "Unresolved"]


def translations(verbose=True):
    report = {}
    for path in CHAPTERS:
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        ru = ISA / "ru" / path.name
        status = "missing"
        if ru.exists():
            status = (
                "current" if ru.read_text().startswith(f"<!-- source-sha256: {sha} -->\n") else "stale"
            )
        report[path.stem] = {"status": status, "sha256": sha}
        if verbose:
            print(path.stem, status, sha)
        if status == "stale":
            print(f"::warning file={ru}::English source changed. Review Russian chapter.")
    (OUT / "translations.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def table(head, rows, css=""):
    return (
        f'<table class="{css}"><thead><tr>'
        + "".join(f"<th>{v}</th>" for v in head)
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows)
        + "</tbody></table>"
    )


def family(row):
    return (
        {"OTHER": 0, "BR": 0, "LOG": 3, "K": 1, "BUS": 4, "BCD": 4}.get(row["rule"], 2)
        if row["mnemonic"] != "ADDI"
        else 1
    )


def extent(row):
    base = int(row["id"][-2:], 16)
    return range(base, base + 2 ** row["pattern"].count("x"))


def span(row):
    codes = extent(row)
    return f"{codes[0]:02X}" + (f"–{codes[-1]:02X}" if len(codes) > 1 else "")


def grid(octal=False, card=False, russian=False):
    width = 8 if octal else 16
    mode = "octal" if octal else "hex"
    body = ""
    for start in range(0, 256, width):
        body += "<tr>"
        for op in range(start, start + width):
            label = f"{op:03o}" if octal else f"{op:02X}"
            row = TABLE.get(op)
            alias = ALIASES.get(f"{op:02X}")
            if row:
                name, group, dest = row["mnemonic"], family(row), row["id"]
            elif alias:
                name, group, dest = TABLE[int(alias, 16)]["mnemonic"] + "*", 5, "unlisted"
            else:
                name, group, dest = "?", 6, "unlisted"
            tag = "wide" if not octal and len(name) >= 7 else "short"
            link = "" if card else f' href="#{dest}"'
            body += f'<td class="f{group}"><a{link} title="{op:02X}h · {op:03o}o"><small>{label}</small><b class="{tag}">{name}</b></a></td>'
        body += "</tr>"
    return (
        '<div class="legend">'
        + "".join(
            f'<span class="f{i}">{name}</span>' for i, name in enumerate(ru.LEGEND if russian else LEGEND)
        )
        + f'</div><div class="map"><table class="matrix {mode}">{body}</table></div>'
    )


def module(row):
    return (
        {"BUS": "IO", "BCD": "Decimal", "LOG": "Arithmetic", "BR": "Control", "OTHER": "Control"}.get(
            row["rule"], "Memory"
        )
        if row["mnemonic"] not in ("BANK", "PAGE", "XCHG", "POLL", "ADDI")
        else ("Arithmetic" if row["mnemonic"] == "ADDI" else "Step")
    )


def item(row, russian=False):
    bits = "".join(f'<i class="{"var" if b == "x" else ""}">{b}</i>' for b in row["pattern"])
    keys = " ".join(f"{i:02X} {i:03o}" for i in extent(row))
    rule = row["rule"]
    topic = primary(row)
    mapping = effects(row)
    if russian:
        keys += " " + ru.name(row)
        row = {**row, **{k: ru.local(row[k]) for k in ("pc", "effect", "reads", "flags")}}
        mapping = {ru.FIELDS.get(k, k): v for k, v in mapping.items()}
    grade = FINDINGS[topic][0]
    source, claim = ru.SOURCES[rule] if russian else (RULES[rule][1], RULES[rule][3])
    links = " · ".join(
        f'<a href="#audit-{k}">{", ".join(field for field, topic in mapping.items() if topic == k)} → {k}</a>'
        for k in dict.fromkeys(mapping.values())
    )
    return f'''<article id="{row["id"]}" data-keys="{keys} {row["syntax"]} {row["soviet"]} {row["id"]}">
    <h2>{row["syntax"]} <small>{row["soviet"]} · {span(row)}</small></h2>
    <p><span class="bits">{bits}</span> {row["length"]} {"Б" if russian else "B"} · {ru.timing(row) if russian else row["us"]} {"мкс" if russian else "µs"} · <a href="#rule-{rule}">{rule}</a> · <a href="#audit-{topic}">{"" if topic == rule else topic + " / "}{ru.status(grade) if russian else grade}</a></p>
    <p><b>{"Вход" if russian else "Read"}</b>{row["reads"]} &nbsp; <b>W1 / W2</b>{row["flags"]} &nbsp; <b>PC′</b>{row["pc"]}</p>
    <p>{row["effect"]}</p>
    <p class="example">{row["example"]} → {row["hex"]} &nbsp;·&nbsp; {row["result"]}</p>
    <details><summary>{"Источники и модель" if russian else "Evidence and executable model"}</summary>
    <p>{links}</p>{source} · {claim}. <a href="#notation">{"Условия примеров" if russian else "Shared fixture"}</a> ·
    <a href="{URL}isa/lean/Iskra/{module(row)}.lean">Lean / {module(row)}</a> ·
    <a href="{URL}isa/lean/Iskra/Step.lean">{"Выполнение" if russian else "Execution"}</a></details></article>'''


def cover(russian=False):
    marks = ""
    for i in range(256):
        color = (
            ("#83d8c6", "#f5a380", "#98bce6", "#eac861", "#dfaeec")[family(TABLE[i])]
            if i in TABLE
            else "#456078"
        )
        marks += (
            f'<rect x="{i % 32 * 22}" y="{i // 32 * 22}" width="16" height="16" rx="2" fill="{color}"/>'
        )
    if russian:
        return f"""<div><h1>Искра-1256</h1><h2>Архитектура системы команд</h2>
        <p>Модель для программиста, справочник команд и проверка по схемам</p>
        <p><b>Современная реконструкция, не заводской документ</b><br>{MODERN}</p></div>
        <svg viewBox="0 0 700 178" role="img" aria-label="Все 256 кодов по семействам">{marks}</svg>
        <p>Русское издание &nbsp; / &nbsp; {VERSION}<br>Искра 1256 &nbsp; · &nbsp; Устройство логическое</p>"""
    return f"""<div><h1>Iskra-1256</h1><h2>Instruction Set Architecture</h2>
    <p>Programmer’s model, operation reference and circuit audit</p>
    <p><b>A modern reconstruction, not a factory document</b><br>{MODERN}</p></div>
    <svg viewBox="0 0 700 178" role="img" aria-label="All 256 encodings by family">{marks}</svg>
    <p>English edition &nbsp; / &nbsp; {VERSION}<br>Искра 1256 &nbsp; · &nbsp; Устройство логическое</p>"""


def about(russian=False):
    """Say first what this document is, who made it and what is old in it."""
    link = f'<a href="{REPOSITORY}/tree/{TAG}">{REPOSITORY.removeprefix("https://")}</a>'
    if russian:
        return f"""<h1>О происхождении документа</h1>
        <p><b>Это современная реконструкция, составленная в 2026 году. Это не заводской документ
        и не переиздание руководства 1980-х годов.</b></p>
        <h2>Что взято из исторических источников</h2>
        <p>Таблица команд, их обозначения и номинальное время взяты из заводского технического описания
        3.030.002 ТО, приложение 1, с. 36–44 (около 1982 г., авторы не указаны). Устройство процессора
        прослежено по заводским схемам.</p>
        <h2>Что создано в 2026 году</h2>
        <p>Мнемоники, пояснения, примеры, рисунки, разбор расхождений и проверка по схемам. Всё это
        подготовлено с помощью большой языковой модели (LLM). Автор проекта Danila Sukharev.</p>
        <h2>Насколько этому можно доверять</h2>
        <p>Выводы сделаны по сканам, схемам и моделям. На настоящей машине они не измерены.
        Спорные места помечены и собраны в приложениях D и E.</p>
        <p class="probe">{MODERN}<br>Права на исходную документацию принадлежат её правообладателям.<br>
        Исходные материалы · {link}</p>"""
    return f"""<h1>About this document</h1>
    <p><b>This is a modern reconstruction, written in 2026. It is not a factory document and not a
    reprint of a manual from the 1980s.</b></p>
    <h2>What comes from period sources</h2>
    <p>The instruction table, the operation signs and the nominal times come from the factory technical
    description 3.030.002 ТО, appendix 1, pages 36–44 (c. 1982, authors not named). The processor’s
    behavior is traced through the factory drawings.</p>
    <h2>What was made in 2026</h2>
    <p>The mnemonics, explanations, examples, figures, errata and circuit audit. Danila Sukharev made
    them with a large language model (LLM).</p>
    <h2>How far to trust it</h2>
    <p>The conclusions rest on scans, drawings and models. None has been measured on a real machine.
    Disputed points are marked and collected in Appendices D and E.</p>
    <p class="probe">{MODERN}<br>Rights in the original documentation remain with their holders.<br>
    Sources · {link}</p>"""


def contents():
    sections = [(p.stem, title) for p, title in zip(CHAPTERS, HEADINGS, strict=True)]
    sections += [
        ("hex", "Hexadecimal map"),
        ("octal", "Octal map"),
        ("notation", "How to read an entry"),
        ("group-0", "Instruction reference"),
        ("unlisted", "Unlisted bytes"),
        ("sources", "Evidence register"),
        ("terms", "English–Russian glossary"),
        ("errata", "Errata and open questions"),
        ("circuits", "Circuit audit"),
    ]
    return (
        '<h1>Contents</h1><div class="contents">'
        + "".join(
            f'<a href="#{key}"><b>{i:02}</b>{name}</a>' for i, (key, name) in enumerate(sections, 1)
        )
        + """</div>
    <h2>Two ways in</h2><p>To implement the processor, start with the state and execution chapters.
    To identify a byte, choose a map and follow the cell to the instruction entry.</p>"""
    )


def notation(russian=False):
    modes = ["direct", "short", "indirect", "reg"]
    matrix = []
    for op in ("ADD", "SUB", "ST"):
        for suffix in ("", ".L", ".H"):
            matrix.append(
                [op + suffix]
                + [
                    next((span(r) for r in ROWS if r["mnemonic"] == op + suffix and r["form"] == m), "—")
                    for m in modes
                ]
            )
    if russian:
        return ru.NOTATION + table(["Команда", "[i]", "Aj", "[Aj]", "Bj"], matrix) + ru.FIXTURE
    return (
        """<h1>How to read an entry</h1>
    <p>Read the listed inputs and PC before any updates. The effect lists assignments, the flag column gives W1 then W2, and PC′ is the new program counter. Other fields carry forward. The header length excludes inline data. An x is a low operand bit.</p>
    <p><b>a</b> is incoming ACC, <b>i</b> the second byte and <b>j</b> the encoded cell index. The symbol ‖ joins fields. Arithmetic results stored in bytes wrap modulo 256. K is the low field plus one. O is the selected decimal field. D0 and M mean the first decimal byte and the final RAM cell at EA.</p>
    <p><b>=</b> preserved · <b>?</b> arbitrary · <b>Z</b> result zero · <b>C4 / C8</b> carry at bit 4 / 8 · <b>NB</b> no borrow · <b>DC</b> decimal carry. Decimal flags refer to the final digit pair. <b>¹</b> See chapter 6 for reconstructed logical W2 and chapter 8 for O2 subtraction. Bus effects follow chapter 9.</p>
    <h2>Permitted memory operations</h2>"""
        + table(["Op", "[i]", "Aj", "[Aj]", "Bj"], matrix)
        + f"""<h2>Worked examples</h2><p>{FIXTURE}</p>
    <p>W shows W1 followed by W2. Examples show selected postconditions in the reconstruction profile. Each starts afresh. For the switch example assume a vector covering the selected entry.</p>"""
    )


def unlisted(russian=False):
    rows = [
        (k, v, TABLE[int(v, 16)]["mnemonic"], TABLE[int(v, 16)]["soviet"] + "?")
        for k, v in ALIASES.items()
    ]
    if russian:
        return (
            "<h1>Коды вне таблицы</h1><p>Экспериментальный режим сохраняет исходный байт и выполняет предполагаемую операцию. По умолчанию в листинге эти байты остаются данными. Знак вопроса отмечает предположительное обозначение.</p>"
            + table(["Доп. код", "Основной код", "Команда", "Знак"], rows)
            + ru.UNLISTED.format(codes=" · ".join(CAT["unresolved"]))
        )
    return (
        """<h1>Unlisted bytes</h1><p>The experimental profile retains the raw byte but applies the candidate operation. Default listings preserve these bytes as data. The question marks indicate inferred symbols.</p>"""
        + table(["Alias", "Listed", "Operation", "Symbol"], rows)
        + f"""<h2>Unresolved</h2><p class="mono">{" · ".join(CAT["unresolved"])}</p>
    <p>See <a href="#audit-DECODE">alias decoding</a> and <a href="#audit-GAPS">unassigned decoder outputs</a>. Keep these bytes intact. An unsupported outcome says that execution cannot be justified from the current evidence.</p>
    <h2>Executable boundary</h2><p>The Lean decoder accepts a raw byte and a possible operand. The step function fetches the operand only when required. An encoding returns an optional header, since some typed operation and addressing combinations are unavailable.</p>
    <p>Use <code>make isa-proofs</code> for checked theorems, <code>make isa-diff</code> for C comparisons and <code>make isa-peers</code> for shared Rattle and RTL observations. The latter covers selected fields. It is not a full hardware retirement proof.</p>"""
    )


def chapters():
    import markdown

    yield "cover", "Architecture", cover(), "cover"
    yield "about", "Preamble", about(), ""
    yield "contents", "Reader’s guide", contents(), ""
    for path in CHAPTERS:
        source = path.read_text()
        body, refs = source.split("\nRules · ")
        html = markdown.markdown(body, extensions=["tables"])
        translation = (ru.DIR / path.name).read_text().split("\n", 1)[1].split("\nRules · ")[0]
        html += f'<details lang="ru" class="translation"><summary>Русский текст</summary>{markdown.markdown(translation, extensions=["tables"])}</details>'
        if path.stem == "07-control":
            html += (ISA / "figures/reader.svg").read_text()
        links = " · ".join(f'<a href="#rule-{r}">{r}</a>' for r in refs.strip().split(" · "))
        yield (
            path.stem,
            "Chapter " + path.stem[:2],
            html + '<p class="quiet">Rules · ' + links + "</p>",
            "",
        )
    for i, label in enumerate(["hex", "octal"]):
        yield (
            label,
            "Opcode index",
            f"<h1>{['Hexadecimal', 'Octal'][i]} map</h1>"
            + grid(bool(i))
            + "<p class='quiet'>* Experimental alias &nbsp;·&nbsp; ? Unresolved byte</p>",
            "",
        )
    yield "notation", "Instruction reference", notation(), ""
    for j in range(0, len(ROWS), 4):
        rows = ROWS[j : j + 4]
        yield (
            f"group-{j}",
            "Instruction reference",
            f"<h1>Opcodes {span(rows[0])[:2]} – {span(rows[-1])[-2:]}</h1>" + "".join(map(item, rows)),
            "group",
        )
    yield "unlisted", "Appendix A", unlisted(), ""
    register = [
        (f'<a id="rule-{k}" href="{URL}docs/{v[2]}.md">{k}</a>', v[0], v[1], v[3])
        for k, v in RULES.items()
    ]
    yield (
        "sources",
        "Appendix B",
        """<h1>Evidence register</h1><p>Section numbers refer to appendix 1 of 3.030.002 ТО. The identifiers link to the corresponding research notes.</p>"""
        + table(["ID", "Status", "Source", "Scope"], register, "compact"),
        "",
    )
    yield (
        "terms",
        "Appendix C",
        '<h1>English–Russian glossary</h1><p class="quiet" lang="ru">Русское издание доступно отдельным файлом iskra-isa-ru.html.</p>'
        + table(
            ["ID", "English", "Русский", "Notation"], [(k, *v) for k, v in GLOSSARY.items()], "compact"
        ),
        "",
    )

    yield from audit_pages()


def audit_pages(russian=False):
    rows = [
        (f'<a href="#audit-{topic}">{code} · {topic}</a>', kind, text, action)
        for code, topic, kind, text, action in ERRATA
    ]
    if russian:
        rows = [(row[0], *ru.NOTES[code]) for row, (code, *_) in zip(rows, ERRATA, strict=True)]
        yield (
            "errata",
            "Приложение D",
            f"""<h1>Расхождения и открытые вопросы</h1>
        <p>В третьем столбце кратко передано содержание приложения 1 к <a href="{source_link("TO")}">3.030.002 ТО</a>. Ссылки ведут к разбору схем и описаниям опытов. В этом издании нет подтверждённых опечаток первоисточника.</p>"""
            + table(["Код", "Категория", "По описанию", "Рекомендация"], rows, "compact"),
            "",
        )
    else:
        yield (
            "errata",
            "Appendix D",
            f"""<h1>Errata and open questions</h1>
    <p>The historical column paraphrases <a href="{source_link("TO")}">3.030.002 ТО</a>, appendix 1. Each ID links to a circuit reading and a test. No printing error has been established in this edition.</p>"""
            + table(["ID", "Category", "Historical text", "Guidance"], rows, "compact"),
            "",
        )
    topics = list(FINDINGS)
    for i in range(0, len(topics), 2):
        section = "circuits" if not i else f"circuits-{i}"
        body = "<h1>Circuit audit</h1>"
        if not i:
            body += "<p>Drawing links identify pinned scans. Numbers after P indicate the board and scan. All probes below are proposed physical measurements. Commands run models only. Byte values are hexadecimal.</p>"
        if russian:
            body = "<h1>Проверка по схемам</h1>"
            if not i:
                body += "<p>Ссылки ведут к использованным копиям схем. После P указаны номер платы и номер скана. Опыты на плате ещё предстоит провести. Команды запускают только модели. Значения байтов шестнадцатеричные.</p>"
        for topic in topics[i : i + 2]:
            grade, extent, keys, path, models, target, probe = FINDINGS[topic]
            if russian:
                path, models, probe = ru.AUDIT[topic]
                grade, extent = ru.status(grade), ru.EXTENT[extent]
            scans = " · ".join(
                f'<a href="{source_link(k)}">{k} {SOURCES[k][0].split("/")[-1].split()[0]}</a>'
                for k in keys.split()
            )
            proof = PROOFS.get(topic)
            link = f' · <a href="{URL}isa/lean/Iskra/Proofs.lean">{proof}</a>' if proof else ""
            body += f"""<div class="finding" id="audit-{topic}"><h2>{topic} · {grade}</h2>
            <p class="quiet">{scans} &nbsp; / &nbsp; {extent}</p>
            <p>{path}</p><p><b>{"Модели" if russian else "Models"}</b> &nbsp; {models}</p>
            <p class="probe"><b>{"Опыт на плате" if russian else "Board test"}</b> &nbsp; {probe}</p>
            <p class="quiet"><code>make {target}</code>{link}</p></div>"""
        yield section, "Приложение E" if russian else "Appendix E", body, "audit"


def russian_chapters():
    import markdown

    yield "cover", "Архитектура", cover(True), "cover"
    yield "about", "Предисловие", about(True), ""
    sources = {p.stem: (ru.DIR / p.name).read_text().split("\n", 1)[1] for p in CHAPTERS}
    sections = {k: v.splitlines()[0][2:] for k, v in sources.items()} | ru.TITLES
    toc = "".join(
        f'<a href="#{key}"><b>{i:02}</b>{name}</a>' for i, (key, name) in enumerate(sections.items(), 1)
    )
    yield (
        "contents",
        "Путеводитель",
        '<h1>Содержание</h1><div class="contents">' + toc + "</div>" + ru.GUIDE,
        "",
    )
    for key, source in sources.items():
        body, refs = source.split("\nRules · ")
        html = markdown.markdown(body, extensions=["tables"])
        if key == "07-control":
            html += ru.diagram((ISA / "figures/reader.svg").read_text())
        links = " · ".join(f'<a href="#rule-{r}">{r}</a>' for r in refs.strip().split(" · "))
        yield key, "Глава " + key[:2], html + '<p class="quiet">Правила · ' + links + "</p>", ""
    for key in ["hex", "octal"]:
        yield (
            key,
            "Карты кодов",
            f"<h1>{ru.TITLES[key]}</h1>"
            + grid(key == "octal", russian=True)
            + "<p class='quiet'>* Дополнительный код &nbsp;·&nbsp; ? Назначение не установлено</p>",
            "",
        )
    yield "notation", "Справочник команд", notation(True), ""
    for j in range(0, len(ROWS), 4):
        rows = ROWS[j : j + 4]
        yield (
            f"group-{j}",
            "Справочник команд",
            f"<h1>Коды {span(rows[0])[:2]} – {span(rows[-1])[-2:]}</h1>"
            + "".join(item(r, True) for r in rows),
            "group",
        )
    yield "unlisted", "Приложение A", unlisted(True), ""
    rules = [
        (f'<a id="rule-{k}" href="{URL}docs/{v[2]}.md">{k}</a>', ru.status(v[0]), *ru.SOURCES[k])
        for k, v in RULES.items()
    ]
    yield (
        "sources",
        "Приложение B",
        "<h1>Источники сведений</h1><p>Параграфы относятся к приложению 1 технического описания 3.030.002 ТО. Код правила ведёт к материалам исследования.</p>"
        + table(["Код", "Статус", "Источник", "Содержание"], rules, "compact"),
        "",
    )
    yield (
        "terms",
        "Приложение C",
        "<h1>Англо-русский словарь</h1>"
        + table(
            ["Код", "Английский", "Русский", "Обозначение"],
            [(k, *v) for k, v in GLOSSARY.items()],
            "compact",
        ),
        "",
    )
    yield from audit_pages(True)


def russian_card():
    yield (
        "recto",
        "Памятка / лицевая сторона",
        "<h1>Искра-1256 · карта команд</h1>" + grid(card=True, russian=True) + ru.CARD,
        "card",
    )
    summary = [
        (span(r), r["syntax"], r["soviet"], r["length"], ru.local(r["flags"]), ru.timing(r)) for r in ROWS
    ]
    yield (
        "verso",
        "Памятка / оборотная сторона",
        "<h1>Семейства команд</h1>"
        + table(["Код", "Синтаксис", "Знак", "Б", "W1 / W2", "мкс"], summary)
        + ru.KEY,
        "card",
    )


def card():
    yield (
        "recto",
        "Reference card / front",
        """<h1>Iskra-1256 · opcode map</h1>"""
        + grid(card=True)
        + """
    <h2>Page-local sequencing</h2><p>PC = page ‖ offset. Add only to the low byte. CALL pushes next(PC,2). BANK selects the opposite half from PC in the reconstruction. RET restores the saved half. Keep calls matched. Use dispatch pages 00–3F. Conditional branches clear ACC on both paths.</p>
    <h2>Memory</h2><p>D 00–07 · O1 08–0F · O2 10–17 · A 18–1F · B 20–2F. Only [Aj] uses PAGE. ST.H copies low ACC to high RAM. K is 1–4. K.ST uses page zero. Reselect the cell after BCD.</p>
    <p>* Experimental alias · ? Unresolved · all byte codes in hex</p>""",
        "card",
    )
    summary = [(span(r), r["syntax"], r["soviet"], r["length"], r["flags"], r["us"]) for r in ROWS]
    yield (
        "verso",
        "Reference card / back",
        "<h1>Instruction families</h1>"
        + table(["Hex", "Syntax", "Symbol", "B", "W1 / W2", "µs"], summary)
        + """<p>= held · ? arbitrary · Z zero · C carry · NB no borrow · DC decimal carry. 4 and 8 select the low and high carry points. ¹ Logical W2 follows the reconstructed carry path. BCDSUB with O2 copies W1 into W2. Times are nominal.</p>""",
        "card",
    )


def render(parts, full, russian=False):
    nav = (
        """<nav><a href="#contents">ISKRA / 1256</a><a href="#hex">Hex</a><a href="#octal">Octal</a>
    <a href="#errata">Errata</a><a href="#circuits">Audit</a><a href="#notation">Fields</a><a href="#terms" lang="ru">Словарь</a>
    <input type="search" aria-label="Search instructions" placeholder="Mnemonic, byte, symbol">
    <div id="matches" aria-live="polite"></div></nav>"""
        if full
        else ""
    )
    if russian and full:
        nav = """<nav><a href="#contents">ИСКРА / 1256</a><a href="#hex">16-ричная</a><a href="#octal">8-ричная</a>
        <a href="#errata">Расхождения</a><a href="#circuits">Схемы</a><a href="#notation">Поля</a><a href="#terms">Словарь</a>
        <input type="search" aria-label="Поиск команды" placeholder="Команда, байт, знак">
        <div id="matches" aria-live="polite"></div></nav>"""
    lang = "ru" if russian else "en"
    title = (
        "Искра-1256 · Архитектура системы команд"
        if russian
        else "Iskra-1256 · Instruction Set Architecture"
    )
    title += f" · {MODERN}"
    origin = "современная реконструкция" if russian else "modern reconstruction"
    sheets = []
    for j, (key, label, body, style) in enumerate(parts, 1):
        sheets.append(f'''<section id="{key}" class="{style}"><header><span>ISKRA / 1256</span><span>{label}</span></header>
        {body}<footer><span>ISA · {VERSION} &nbsp; / &nbsp; {lang.upper()}</span>
        <span>{origin} · {MODERN}</span><span>{j:02}</span></footer></section>''')
    content = nav + "".join(sheets)
    ids = re.findall(' id="([^"]+)"', content)
    assert len(set(ids)) == len(ids) and set(re.findall('href="#([^"]+)"', content)) <= set(ids)
    script = (ISA / "templates/search.js").read_text() if full else ""
    return f"""<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title}</title><style>{(ISA / "templates/manual.css").read_text()}</style>
    <body>{content}<script>{script}</script></body></html>"""


def pdf(name, count):
    src = OUT / (name + ".html")
    dest = OUT / (name + ".pdf")
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                os.environ.get("CHROME", "google-chrome"),
                "--headless",
                "--disable-gpu",
                "--disable-background-networking",
                f"--user-data-dir={profile}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={dest}",
                src.as_uri(),
            ],
            check=True,
            timeout=80,
        )
    text = subprocess.check_output(["pdftotext", "-layout", dest, "-"], text=True)
    pages = text.split("\f")[:-1]
    if len(pages) != count or not all(
        VERSION in p and MODERN.lower() in p.lower() for p in pages
    ):
        raise ValueError(f"{name} pagination {len(pages)} expected {count}")
    for r in ROWS:
        if r["soviet"] not in text or r["mnemonic"] not in text:
            raise ValueError(f"missing print glyphs {r['id']}")
    if name.endswith("-ru") and (
        any("RU" not in p or "\ufffd" in p for p in pages) or "Искра-1256" not in text
    ):
        raise ValueError(f"{name} missing Russian edition markers")
    print(name, len(pages), "pages")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    if sys.argv[1] == "translation":
        translations()
        ru.validate(CHAPTERS)
        return
    translations(False)
    ru.validate(CHAPTERS)
    for name, parts in [
        ("iskra-isa", list(chapters())),
        ("iskra-card", list(card())),
        ("iskra-isa-ru", list(russian_chapters())),
        ("iskra-card-ru", list(russian_card())),
    ]:
        (OUT / (name + ".html")).write_text(
            render(parts, name.startswith("iskra-isa"), name.endswith("-ru"))
        )
        if sys.argv[1] == "pdf":
            pdf(name, len(parts))


if __name__ == "__main__":
    main()
