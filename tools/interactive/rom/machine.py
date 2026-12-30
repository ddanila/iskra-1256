"""Type at the keyboard of the resident ROM."""

import random
import re

from ...console import display
from ...trainer import KEYS
from ..observer import run
from . import build
from .codes import COMMANDS, WORDS, typed

ALIAS = {"true": "1", "false": "0"}
LEX = re.compile(
    r'"[^"]*"|<[A-Z]+>|0[xX][0-9a-fA-F_]+|0[bB][01_]+|[A-Za-z][A-Za-z0-9]*'
    r"|[0-9][0-9_]*(?:\.[0-9]*)?(?:[eE]-?[0-9]+)?|\.[0-9]+(?:[eE]-?[0-9]+)?"
    r"|[<>=!+*/-]=|[^\s]"
)
# RAM holds anything when power comes on.
POWER_ON = random.Random(1256).randbytes(4096)
GLYPH = {c: contact for contact, c in reversed(list(typed().items()))}


def contacts(text):
    """Keys for program lines and commands, one of either to a line."""
    for line in text.splitlines():
        words = LEX.findall(re.sub(r'("[^"]*")|//.*', r"\1", line))
        command = False
        for word in words:
            low = ALIAS.get(word.lower(), word.lower())
            if word in COMMANDS and word not in " ":
                command = word not in ("<BREAK>", "<LINE>", "?")
                yield COMMANDS[word]
            elif word[0] == '"':
                yield WORDS['"'][0]
                for c in word[1:-1]:
                    if c not in GLYPH:
                        raise ValueError(f"no key types {c!r}")
                    yield GLYPH[c]
                yield WORDS['"'][0]
            elif low in WORDS:
                yield WORDS[low][0]
            elif word in ("+=", "-=", "*=", "/="):
                yield WORDS[word[0]][0]
                yield WORDS["="][0]
            elif re.match(r"(?!0[xb])[0-9.].*[.e]|\.[0-9]", low):
                for c in low.replace("_", ""):
                    yield (
                        int(c)
                        if c.isdigit()
                        else KEYS["E"]
                        if c == "e"
                        else WORDS[c][0]
                    )
            elif low[0].isdigit():
                base = {"0x": 16, "0b": 2}.get(low[:2], 10)
                yield from map(int, str(int(low.replace("_", ""), base)))
            elif re.fullmatch("[a-z][a-z0-9]*", low):
                for c in low.upper():
                    yield int(c) if c.isdigit() else KEYS[c]
            else:
                raise ValueError("no key types " + word)
        if words and not command:
            yield 81


def after(milliseconds, key):
    """Press a key this long after the previous one, ready or not."""
    return bytes([254]) + round(milliseconds * 10000 / 256).to_bytes(3, "big") + key


def finish(milliseconds):
    """End the run this long after the previous key."""
    return after(milliseconds, b"\xff")


def session(text, ram=None, tape=None, devices=None):
    """Type contacts. A key pressed while the keyboard ignores it is lost."""
    keys = text if isinstance(text, bytes) else bytes(contacts(text))
    stats, ram, events = run(
        build()[1], ram or POWER_ON, keys, tape=tape, devices=devices
    )
    return display(bytes(c for c, _ in events["D"])), ram, stats, events
