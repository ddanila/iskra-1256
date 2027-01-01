"""Turn the statements for the screen and the keyboard into calls and loops."""

from functools import cache

from .library import STATEMENTS
from .syntax import character, parse

# Texts up to this length are cheaper as calls than as a table and a loop.
SHORT = 4

ASK = """word at = FIRST
byte left = COUNT
byte k = _next_key()
while k != 81
    if left != 0
        TARGET[at] = _glyphs[k]
        PUT(_glyphs[k])
        at += 1
        left -= 1
    end
    k = _next_key()
end
while left != 0
    TARGET[at] = 32
    at += 1
    left -= 1
end
_newline()"""
SECTION = """word at = FIRST
byte left = COUNT
while left != 0
    PUT(TARGET[at])
    at += 1
    left -= 1
end"""
# The same for a part of an array that a byte can count
SHORT_SECTION = """byte at = FIRST
repeat
    PUT(TARGET[at])
    at += 1
until at == END"""
COPY = """word first = FIRST
for i = 0 to LAST
    TARGET[first + i] = TEXT[i]
end"""
SAY = """for i = 0 to LAST
    PUT(TEXT[i])
end"""


@cache
def template(text):
    """The statements of a template and the names that it declares."""
    body = parse(f"proc t()\n{text}\nend")[1]["t"].body
    declared = {s[1] for _, s in body if s[0] in ("decl", "for")}
    return [s for _, s in body], declared


def put_in(node, parts):
    """A tree with other parts in place of some names."""
    if isinstance(node, str):
        return parts.get(node, node)
    if isinstance(node, (tuple, list)):
        return type(node)(put_in(x, parts) for x in node)
    return node


class Screen:
    def __init__(self, names, card=False):
        """NAMES are those of all procedures, the ones in assembly among them. CARD is the
        value of the constant UNHARVARD."""
        self.names = names
        self.constants = {"unharvard": "true" if card else "false"}
        self.texts = {}
        self.count = 0
        self.sends = "_send" in names
        self.put = "_send" if self.sends else "_put"

    def procedure(self, p):
        p.body = self.block(put_in(p.body, self.constants))
        if p.name == "main":
            first = [name for name in ("_arm", "_display") if name in self.names]
            p.body[:0] = [(p.line, self.call(name)) for name in first]

    def block(self, body):
        found = []
        for self.line, s in body:
            if s[0] == "if" and s[1] in ("true", "false"):
                # Nothing else may run, so it needs no place in the program.
                found += self.block(s[2] if s[1] == "true" else s[3])
            else:
                line = self.line
                found += [(line, new) for new in list(self.statement(s))]
        return found

    def tables(self):
        return [
            (0, ("decl", name, "table", tuple(map(character, text)), None))
            for text, name in self.texts.items()
        ]

    def statement(self, s):
        op, *parts = s
        line = self.line
        if op == "do" and parts[0][1] in STATEMENTS and parts[0][1] not in self.names:
            # PUT(65) is no call unless the program has a procedure PUT.
            _, op, *args = parts[0]
            if op in ("print", "write", "put"):
                args = [tuple(("value", x, 0) for x in args)]
            parts = args
        if op in ("if", "while", "repeat"):
            blocks = [self.block(b) for b in parts[1:]]
            self.line = line
            return [(op, parts[0], *blocks)]
        if op == "for":
            body = self.block(parts[-1])
            self.line = line
            return [(op, *parts[:-1], body)]
        action = getattr(self, "do_" + op, None)
        return action(*parts) if action else [s]

    def call(self, name, *args):
        return "do", ("call", name, *args)

    def fill(self, text, **parts):
        body, declared = template(text)
        self.count += 1
        # common.py makes names up as well, and those end without a mark.
        own = {name: f"_{name}_{self.count}" for name in declared}
        return put_in(body, {**own, "PUT": self.put, **parts})

    def text(self, text):
        return self.texts.setdefault(text, f"_text{len(self.texts)}")

    def say(self, text):
        if len(text) <= SHORT:
            return [self.call(self.put, character(c)) for c in text]
        return self.fill(SAY, TEXT=self.text(text), LAST=len(text) - 1)

    def send(self, value):
        """Show a character. The display is selected, so two instructions are enough."""
        if self.sends or isinstance(value, int):
            return [self.call(self.put, value)]
        return [self.call("xchg", value), self.call("io", 9)]

    def do_write(self, items):
        rows = []
        for kind, *item in items:
            if kind == "text":
                rows += self.say(item[0])
            else:
                rows.append(self.call("_show", *item))
        return rows

    def do_print(self, items):
        return [*self.do_write(items), self.call("_newline")]

    def do_put(self, items):
        rows = []
        for kind, *item in items:
            if kind == "text":
                rows += self.say(item[0])
            elif kind == "value":
                rows += self.send(item[0])
            else:
                target, first, count = item
                parts = dict(TARGET=target, FIRST=first)
                known = isinstance(first, int) and isinstance(count, int)
                if known and count and first + count <= 256:
                    end = first + count & 255
                    rows += self.fill(SHORT_SECTION, **parts, END=end)
                else:
                    rows += self.fill(SECTION, **parts, COUNT=count)
        return rows

    def do_at(self, row, column):
        return [self.call("_travel" if self.sends else "_place", row, column)]

    def do_copy(self, target, text):
        if not text:
            return []
        _, name, first = target
        parts = dict(TARGET=name, FIRST=first, TEXT=self.text(text), LAST=len(text) - 1)
        return self.fill(COPY, **parts)

    def do_input(self, name):
        return [("set", name, ("call", "_input_number"))]

    def do_ask(self, target, first, count):
        return self.fill(ASK, TARGET=target, FIRST=first, COUNT=count)

    def do_key(self, name):
        return [("set", name, ("call", "_next_key"))]

    def do_poll(self, name):
        return [("set", name, ("call", "_poll_key"))]

    def do_wait(self, e):
        return [self.call("_pause", e)]

    def do_output(self, e):
        # The library keeps the device less that of the display.
        return [("set", "_paper", ("xor", e, 5))]
