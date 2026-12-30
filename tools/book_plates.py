"""Offline illustrations and reader aids for the Russian П7 book."""

from base64 import b64encode
from html import escape

from tools.book_inventory import BOOK, ROOT, inventory
from tools.distribution import keyboard

FIGURES = BOOK / "figures"


def key_width(sw):
    return {16: 18, 1: 4, 82: 4, 109: 4, 110: 4}.get(sw, 2)


def switch(sw, x, y, *labels):
    """Render a key on the 1982 console using the atlas half-key grid."""
    width = key_width(sw) * 22 - 4
    left = -width // 2
    radius = 19 if sw <= 11 else 3
    rim = "#b63c2b" if sw in (76, 77, 78, 79, 80, 81, 83, 84, 85, 110) else "url(#rim)"
    face = "url(#ivory)"
    if sw == 16:
        face, rim, labels = "url(#bakelite)", "#101a22", ()
    elif sw == 109:
        labels = ("НИЖНИЙ", "РЕГИСТР")
    elif sw == 110:
        labels = ("ФИКСАЦИЯ",)
    parts = [f'<g transform="translate({105 + 22 * x} {150 + 22 * y})">']
    if y == 0:
        color = "#46535c" if 92 <= sw <= 107 else "#ded5be"
        parts.append(
            f'<rect x="-21" y="-24" width="42" height="17" rx="3" fill="{color}"/>'
        )
        parts.append(
            '<rect x="-22" y="-5" width="44" height="27" fill="#eee5d3" stroke="#958d81"/>'
        )
        if sw == 108:
            parts.append('<rect x="-6" y="-20" width="12" height="10" fill="#ba442c"/>')
    else:
        for inset, top, height, fill in (
            (0, -20, 41, "#0e171e"),
            (2, -19, 37, rim),
            (6, -17, 30, face),
        ):
            parts.append(
                f'<rect x="{left + inset}" y="{top}" width="{width - 2 * inset}" height="{height}" rx="{radius}" fill="{fill}"/>'
            )
    for i, label in enumerate(labels):
        baseline = (0 if len(labels) == 2 else 5) + i * 13 + (9 if y == 0 else 0)
        size = min(12 if len(labels) == 2 else 17, int((width - 10) * 1.4 / len(label)))
        parts.append(f'<text y="{baseline}" font-size="{size}">{escape(label)}</text>')
    return "".join(parts) + "</g>"


# Switch numbers in appendix 1 of the 007-30 manual, execution 1.
HELP = {
    16: "Пробел внутри надписи занимает одно место.",
    27: "Для числа π нажмите нуль в нижнем регистре.",
    34: "Стрелка присваивания. Справа укажите, куда записать результат.",
    35: "Меняет знак набранного числа.",
    36: "Синус угла в радианах.",
    37: "Косинус угла в радианах.",
    38: "Тангенс угла в радианах.",
    39: "ARC выбирает обратную функцию. ГР переводит градусы в радианы.",
    40: "Гиперболические функции, на экране — HIP. РГ переводит радианы в градусы.",
    41: "Натуральный логарифм или абсолютная величина.",
    42: "Экспонента или целая часть.",
    43: "Открывающая скобка или возведение в степень.",
    44: "Закрывающая скобка или квадратный корень.",
    46: "ЦИКЛ задаёт счётчик, шаг и предел.",
    49: "СЕЛЕКТ выбирает распределение памяти или устройство.",
    50: "Н запрашивает число во время счёта.",
    55: "HEX позволяет записать символы по их кодам.",
    56: "Латинская F начинает обозначения функций F00, F04 и F09.",
    57: "ВЫВОД П записывает программу на ленту.",
    58: "ВВОД П читает программу с ленты.",
    59: "А обозначает действительную переменную.",
    60: "ПЕРЕХ передаёт управление метке или подпрограмме.",
    67: "ПЕЧАТЬ выводит числа и надписи.",
    69: "М отмечает место перехода. STR выделяет часть строки.",
    70: "И обозначает целочисленную переменную.",
    71: "СТОП приостанавливает выполнение программы.",
    76: "ПРОГР выбирает место в программе для просмотра или вставки.",
    77: "СЧЕТ начинает выполнение программы.",
    78: "СБРОС с последующим ПУСК стирает программу.",
    79: "ОСТАН прерывает счёт.",
    80: "Стирает целый оператор при правке.",
    81: "ЛИСТ показывает свободную память или следующую часть программы.",
    82: "ПУСК завершает строку.",
    83: "Стирает знак под курсором.",
    84: "№ начинает новый оператор с автоматической нумерацией.",
    85: "РЕД вызывает указанный оператор для правки.",
    107: "ВСТАВКА освобождает место для знака.",
    108: "Возвращает управление зависшей машине. Программа и данные обычно сохраняются.",
    109: "Удерживайте клавишу для набора второго знака.",
    110: "Фиксирует нижний регистр. Чтобы снять фиксацию, нажмите и отпустите клавишу нижнего регистра.",
}


# Direct readers to an example of the selected key, including shifted uses.
LESSONS = {
    "02-first": (34, 44, 82, 109, 17),
    "03-program": (43, 78, 84),
    "04-again": (77,),
    "06-numbers": (35,),
    "11-circle": (27,),
    "09-angles": (36, 37, 38, 39),
    "ref-loop": (46,),
    "ref-select": (49,),
    "29-dialog": (50,),
    "32-table": (56,),
    "37-tape": (57, 58),
    "ref-real": (59, 70),
    "ref-jump": (60,),
    "ref-print": (67,),
    "19-slice": (69,),
    "36-step": (71,),
    "33-list": (76, 81),
    "26-stop": (79,),
    "34-edit": (80, 83, 85, 107, *range(86, 92)),
    "ref-reset": (108, 110),
    "ref-log": (40, 41, 42),
    "ref-slice": (55,),
    "ref-step": range(92, 107),
}


def keymap():
    caps = []
    links = {key: page for page, keys in LESSONS.items() for key in keys}
    for sw, (x, y, *labels) in keyboard().items():
        if 92 <= sw <= 106:
            hint = f"Вызов подпрограммы {sw - 91}, в нижнем регистре — {sw - 76}."
            group = "special"
        elif 86 <= sw <= 91:
            group, hint = "control", "Перемещение курсора при правке строки."
        elif sw <= 15:
            group, hint = "numeric", "Отдельная клавиша для набора числа или выражения."
        else:
            group = "control" if sw >= 76 else "math" if 35 <= sw <= 44 else "letter"
            hint = HELP.get(sw, "Набор знака или буквы.")
        if len(labels) == 2 and group != "special":
            hint = f"Основной знак — {labels[0]}. Нижний регистр — {labels[1]}. {hint}"
        width = key_width(sw)
        # In print, make each legend as large as its key allows.
        legend = "".join(
            f'<span style="--fit:{min(cap, 14.5 * width / max(1, len(t.strip("(")))):.1f}pt">{escape(t)}</span>'
            for cap, t in zip((8.5, 7), labels)
        )
        target = links.get(sw, "02-first" if sw <= 15 else "51-help")
        caps.append(
            f'<button type="button" class="{group}" data-switch="{sw}" data-page="{target}" '
            f'title="{escape(hint)}" style="grid-area:{y + 1}/{x + 3 - width // 2}/span 2/span {width}">{legend}</button>'
        )
    return (
        '<div class="key-scroll"><div class="keymap">'
        + "".join(caps)
        + '</div></div><p class="keyhint screen" aria-live="polite">Нажмите клавишу на схеме, чтобы прочесть пояснение.</p>'
    )


# The page that shows each error happen or explains it.
ERRORS = {
    7: "23-back",
    9: "52-repair",
    13: "26-trace",
    19: "15-space",
    20: "50-limits",
    25: "52-zero",
    28: "ref-err25",
    31: "ref-real",
    43: "37-tape",
    46: "ref-save-data",
}


def lesson(code):
    if code not in ERRORS:
        return ""
    stem = ERRORS[code]
    title = (ROOT / f"book/ru/{stem}.md").read_text().splitlines()[0]
    return f'<a href="#{stem}">{escape(title.lstrip("# "))}, с. <b data-number="{stem}"></b></a>'


def plate(key, dac):
    if key == "desk":
        keys = "".join(switch(sw, *pos) for sw, pos in keyboard().items())
        return (FIGURES / "desk.svg.in").read_text().replace("<!-- switches -->", keys)
    if key == "head":
        return (FIGURES / "head.svg").read_text()
    if key == "keyboard":
        return keymap()
    if key == "life":
        data = b64encode((ROOT / "software/life.txt").read_bytes()).decode()
        return (
            f'<p><a href="{dac}?program=life" target="_blank" rel="noopener">Открыть «Жизнь» в эмуляторе ↗</a>'
            f' <a class="screen" href="data:text/plain;base64,{data}" download="life.txt">Скачать текст программы</a></p>'
        )
    if key in ("errors-1", "errors-2"):
        scan = "73" if key == "errors-1" else "74"
        rows = "".join(
            f"<tr><td>{int(rule[3:])}</td><td>{escape(row['form'])}</td>"
            f"<td>{lesson(int(rule[3:]))}</td></tr>"
            for rule, row in inventory().items()
            if rule.startswith("err") and row["scan"] == scan
        )
        return f'<table class="errors"><thead><tr><th>Код</th><th>Причина по табл. 16</th><th>Где разобрана</th></tr></thead><tbody>{rows}</tbody></table>'
    raise ValueError(f"Unknown book illustration {key}")
