"""Scoring rules, overlay costs and storage models. Only Minimal has a name ROM."""

import re
from collections import Counter
from statistics import mean

from ...fast.minimal import DIALECTS, LEX
from ..session import keys
from .machine import contacts

# Hypothetical replacement legends on available 007-30 contacts. A brace
# gets a dedicated key here, giving Systems the benefit of a custom overlay.
OVERLAY = {
    "then": 102,
    "<>": 147,
    "word": 97,
    "{": 91,
    "}": 93,
    "in": 90,
    "..=": 85,
    "const": 96,
    "let": 92,
}
RUSSIAN = {
    "if": "ЕСЛИ",
    "else": "ИНАЧЕ",
    "while": "ПОКА",
    "for": "ДЛЯ",
    "to": "ДО",
    "end": "КОНЕЦ",
    "print": "ПЕЧАТЬ",
    "input": "ВВОД",
    "repeat": "ПОВТОР",
    "until": "ДОУСЛ",
    "byte": "БАЙТ",
    "key": "КЛАВ",
    "put": "СИМВ",
    "dec": "ДЕС",
    "dprint": "ДПЕЧ",
    "bcdadd": "ДСЛ",
    "bcdsub": "ДВЫЧ",
    "qmul": "УМН",
    "norm": "НОРМ",
    "and": "И",
    "or": "ИЛИ",
    "then": "ТО",
    "word": "СЛОВО",
    "in": "ИЗ",
}


def overlay(text, russian):
    # Both sets of keycaps press the same switches. Identifiers remain Latin.
    table = RUSSIAN if russian else {v.lower(): k for k, v in RUSSIAN.items()}
    return re.sub("[a-zа-яё]+", lambda m: table.get(m[0], m[0]), text.lower())


def projected(text):
    for line in text.splitlines():
        for word in LEX.findall(line.lower()):
            if word in OVERLAY:
                yield OVERLAY[word]
            else:
                yield from list(contacts(word))[:-1]
        yield 81


def shifts(stream):
    return sum(
        c >= 128 and (i == 0 or stream[i - 1] < 128) for i, c in enumerate(stream)
    )


def metrics(text, p, d):
    stream = list(projected(text))
    if d == "minimal":
        assert stream == list(contacts(text))
    rows = text.lower().splitlines()
    words = [t for row in rows for t in LEX.findall(row)]
    used = Counter(t for stmt in p.statements for t in stmt.tokens if t in p.slots)
    punctuation = sum(not c.isalnum() and not c.isspace() for c in text)
    translated = overlay(text, True)
    if list(projected(overlay(translated, False))) != stream:
        raise ValueError("ambiguous overlay")
    russian = translated.splitlines()
    # Compact record already includes one token per reference. Inline
    # estimate adds the remaining letters and one length byte per name.
    # Cost of finding slots by linear search, in name comparisons, for
    # compact aliases (one lookup per declaration) vs inline source on RUN.
    order = list(used)
    comparisons = sum((i + 1) * used[v] for i, v in enumerate(order))
    return dict(
        inlineComparisons=comparisons,
        aliasComparisons=len(used),
        chars=len(text),
        lines=len(rows),
        punctuation=punctuation,
        punctuationPercent=100 * punctuation / len(text),
        nesting=max(len(re.match(r"^(?:\d+ )?( *)", s)[1]) // 4 for s in rows),
        identifiers=len(used),
        meanName=mean(map(len, used)),
        repeats=sum(
            n - 1
            for n in Counter(
                tuple(words[i : i + 3])
                for i in range(len(words) - 2)
                if words[i + 1] in ("+", "-", "*", "/", "[")
            ).values()
        ),
        unnumberedContacts=len(stream)
        - sum(len(m[1]) for row in rows if (m := re.match(r"^(\d+) ", row))),
        contacts=len(stream),
        modifiers=shifts(stream),
        longestLine=max(map(len, rows)),
        russianWidth=max(map(len, russian)),
        inlineExtra=sum(n * len(v) for v, n in used.items()),
        aliasBytes=sum(len(v) + 2 for v in used),
        dictionaryUsed=sum(len(v) + 1 for v in used),
        aliasEntryContacts=len(list(keys(p.compact()))) + sum(len(v) + 3 for v in used),
        maxEditorScratch=max(
            len(list(keys(row.split(" ", 1)[1]))) + 1
            for row in p.compact().splitlines()
        ),
    )


WEIGHTS = dict(readability=30, keyboard=25, memory=20, simplicity=15, native=10)
# Editorial judgements out of ten, explained in the guide.
REVIEW = {"basic": (8, 8, 7), "minimal": (9, 9, 9), "systems": (8, 7, 9)}


def ratings(rows):
    costs = {
        d: mean(
            r[d]["contacts"] + r[d]["modifiers"]
            for r in rows.values()
            if "control" in r
        )
        for d in DIALECTS
    }
    storage = {
        d: mean(
            r[d]["sourceBytes"] + r[d]["dictionaryUsed"]
            for r in rows.values()
            if "control" in r
        )
        for d in DIALECTS
    }
    marks = {}
    for d, (read, simple, native) in REVIEW.items():
        marks[d] = dict(
            readability=read,
            keyboard=10 * min(costs.values()) / costs[d],
            memory=10 * min(storage.values()) / storage[d],
            simplicity=simple,
            native=native,
        )
    scores = {}
    for k in ["default", *WEIGHTS]:
        weights = {f: (v * 2 if k == f else v) for f, v in WEIGHTS.items()}
        scores[k] = {
            d: sum(w * marks[d][f] for f, w in weights.items()) / sum(weights.values())
            for d in DIALECTS
        }
    return dict(marks=marks, weights=WEIGHTS, scores=scores)
