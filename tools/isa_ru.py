"""Russian edition. Keep the assembler dialect, effects, and proof IDs common."""

import hashlib
import json

from tools.isa_findings import ERRATA, FINDINGS
from tools.isa_manual import GLOSSARY, ISA, RULES

DIR = ISA / "ru"
AUDIT = json.loads((DIR / "audit.json").read_text())
NOTES = json.loads((DIR / "errata.json").read_text())
SOURCES = json.loads((DIR / "rules.json").read_text())
LEGEND = [
    "Управление",
    "Арифметика",
    "Память",
    "Логика",
    "Десятичные и ввод-вывод",
    "Опытные",
    "Неизвестные",
]
EXTENT = {
    "partial": "частично",
    "traced": "связи прослежены",
    "conflicting": "есть расхождения",
    "unsupported": "нет проверки по схеме",
}
FIELDS = {
    "header": "заголовок",
    "wait": "ожидание",
    "request": "запрос",
    "unmatched": "лишний возврат",
    "highPage": "номер страницы",
    "postDecimal": "после десятичной команды",
    "invalid": "ошибка цифры",
    "absent": "за пределами ОЗУ",
    "bus": "шина",
}
NAMES = {
    "CALL13": "Вызов подпрограммы",
    "RET": "Возврат",
    "XORI": "Исключающее ИЛИ",
    "ANDI": "Логическое И",
    "ORI": "Логическое ИЛИ",
    "TABLE": "Чтение таблицы",
    "PAGE": "Установка страницы ОЗУ",
    "BANK": "Выбор половины ПЗУ",
    "XCHG": "Обмен",
    "POLL": "Опрос",
    "IO": "Вызов устройства",
    "JMP": "Безусловный переход",
    "DISPATCH": "Переход по индексу",
    "BCDADD": "Десятичное сложение",
    "BCDSUB": "Десятичное вычитание",
    "BNW1": "Переход при W1 = 0",
    "BW1": "Переход при W1 = 1",
    "BW2": "Переход при W2 = 1",
}
TITLES = {
    "hex": "Шестнадцатеричная карта",
    "octal": "Восьмеричная карта",
    "notation": "Как читать описание команды",
    "group-0": "Справочник команд",
    "unlisted": "Коды вне таблицы",
    "sources": "Источники сведений",
    "terms": "Англо-русский словарь",
    "errata": "Расхождения и открытые вопросы",
    "circuits": "Проверка по схемам",
}


def name(row):
    op = row["mnemonic"]
    if op in NAMES:
        return NAMES[op]
    return {"ADD": "Сложение", "SUB": "Вычитание", "ST": "Запись"}[
        op[:2] if op.startswith("ST") else op[:3]
    ]


def timing(row):
    return row["us"].replace(".", ",").replace("-", "–")


def status(key):
    return GLOSSARY[key][1]


def validate(paths):
    for path in paths:
        body = (DIR / path.name).read_text()
        header = "<!-- source-sha256: " + hashlib.sha256(path.read_bytes()).hexdigest() + " -->\n# "
        if (
            not body.startswith(header)
            or body.split("\nRules · ")[-1] != path.read_text().split("\nRules · ")[-1]
        ):
            raise ValueError(f"Review Russian translation of {path.name}")
    for original, translated, size in [
        (FINDINGS, AUDIT, 3),
        ({e[0] for e in ERRATA}, NOTES, 3),
        (RULES, SOURCES, 2),
    ]:
        if set(original) != translated.keys() or any(
            len(v) != size or not all(v) for v in translated.values()
        ):
            raise ValueError("Incomplete Russian appendix")
    for path, sha in json.loads((DIR / "references.json").read_text()).items():
        if hashlib.sha256((ISA.parent / path).read_bytes()).hexdigest() != sha:
            raise ValueError(f"Review Russian reference after editing {path}")


def local(text):
    for en, ru in {
        "Preserve ACC": "Сохранить ACC",
        "complement(PC[13])": "инверсия PC[13]",
        " in reconstruction": " в реконструкции",
        "issue(a, OUT); if a=0 select OUT; ACC ← status; IN ← reply if present": "Выдать (a, OUT). При a = 0 выбрать OUT. ACC ← состояние. При наличии данных IN ← ответ",
        "new EA": "новый EA",
        "new SP": "новый SP",
        "old top": "прежняя вершина",
        "target13": "адрес13",
        "decimal(": "BCD(",
        "round": "округление",
        "answer": "ответ",
        "request": "запрос",
        " XOR ": " ⊕ ",
        " AND ": " ∧ ",
        " OR ": " ∨ ",
    }.items():
        text = text.replace(en, ru)
    return text


def diagram(svg):
    for en, ru in [
        (
            "One bank bit and five page bits followed by eight offset bits",
            "Бит BANK, пять бит страницы и восемь бит смещения",
        ),
        ("6-bit page", "Страница, 6 бит"),
        ("8-bit offset", "Смещение, 8 бит"),
        ("operand", "операнд"),
        ("opcode", "код"),
    ]:
        svg = svg.replace(en, ru)
    return svg


GUIDE = """<h2>С чего начать</h2><p>Для реализации процессора начните с описания состояния машины и порядка выполнения команд. Чтобы расшифровать байт, выберите карту и перейдите от ячейки к команде.</p>"""
NOTATION = """<h1>Как читать описание команды</h1>
<p>Сначала прочитайте входные значения и PC. Затем выполните указанные присваивания. В паре флагов первым стоит W1, вторым W2. PC′ — новый счётчик команд. Остальные поля сохраняются. Длина заголовка не включает следующие за ним данные. Буква x обозначает младший бит операнда.</p>
<p><b>a</b> — исходное значение ACC, <b>i</b> — второй байт, <b>j</b> — индекс ячейки. Знак ‖ соединяет поля. Байтовый результат берётся по модулю 256. K равно значению младшего поля плюс один. O — выбранное десятичное поле. D0 обозначает первый байт D, а M — ячейку ОЗУ по итоговому адресу EA.</p>
<p><b>=</b> сохраняется · <b>?</b> произвольно · <b>Z</b> нулевой результат · <b>C4 / C8</b> перенос из 4-го / 8-го разряда · <b>NB</b> нет заёма · <b>DC</b> десятичный перенос. Десятичные признаки относятся к последней паре цифр. <b>¹</b> См. гл. 6 о W2 после логических операций и гл. 8 о вычитании O2. Обмен описан в гл. 9.</p>
<h2>Допустимые операции с памятью</h2>"""
FIXTURE = """<h2>Условия примеров</h2><p>PC 0000, ACC 12, W1/W2 0/1, PAGE 01, EA 0043, BANK 0. Все байты ОЗУ равны 01, свободные байты ПЗУ — 2A. На вершине стека в ячейке 1 хранится адрес возврата 1234. IN 34, OUT и DEVICE 00. Запрос активен, время ожидания IO истекает. Числа шестнадцатеричные.</p>
<p>В W записаны W1 и W2 по порядку. Каждый пример начинается заново и показывает часть итогового состояния реконструкции. Для DISPATCH предполагается наличие нужного элемента таблицы.</p>"""
UNLISTED = """<h2>Неустановленные коды</h2><p class="mono">{codes}</p>
<p>См. <a href="#audit-DECODE">дешифрацию дополнительных кодов</a> и <a href="#audit-GAPS">свободные выходы</a>. Сохраняйте эти байты без изменений. Для обоснования их выполнения данных недостаточно.</p>
<h2>Возможности модели</h2><p>Декодер Lean принимает исходный байт и возможный операнд. Функция шага читает операнд только при необходимости. Кодировщик возвращает заголовок, если сочетание операции и способа адресации представимо.</p>
<p>Команда <code>make isa-proofs</code> проверяет теоремы, <code>make isa-diff</code> сравнивает результаты с C, <code>make isa-peers</code> — с Rattle и RTL. Последняя проверяет отдельные поля. Полная эквивалентность аппаратного выполнения не доказана.</p>"""
CARD = """<h2>В пределах страницы</h2><p>PC = страница ‖ смещение. Меняется только младший байт. CALL сохраняет next(PC,2). BANK выбирает противоположную половину относительно PC. RET восстанавливает прежнюю половину. Соблюдайте парность вызовов. Страницы DISPATCH — 00–3F. Условные переходы всегда обнуляют ACC.</p>
<h2>Память</h2><p>D 00–07 · O1 08–0F · O2 10–17 · A 18–1F · B 20–2F. Только [Aj] использует PAGE. ST.H переносит младшую тетраду ACC в старшую тетраду ячейки. K = 1–4. K.ST пишет на нулевую страницу. После BCD выберите ячейку заново.</p>
<p>* Дополнительный код · ? Не установлено · коды шестнадцатеричные</p>"""
KEY = """<p>= сохранение · ? произвольно · Z ноль · C перенос · NB нет заёма · DC десятичный перенос. 4 и 8 — разряды переноса. ¹ После логики W2 отражает перенос в реконструкции. BCDSUB с O2 копирует W1 в W2. Время номинальное.</p>"""
