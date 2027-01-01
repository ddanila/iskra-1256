"""The FAST procedures behind the statements for the screen, the keyboard and the like.

They are in examples/fast/lib/common.fast. A program gets those that it needs, with an
underscore in front of every name, so that they cannot meet its own names.
"""

import re

SOURCE = "common.fast"
# What each statement or operator may call. The rest follows from the procedures.
NEEDS = {
    "print": ("show", "show_signed", "newline", "put"),
    "write": ("show", "show_signed", "put"),
    "put": ("put",),
    "at": ("place",),
    "input": ("input_number", "input_integer", "next_key", "glyphs", "newline", "put"),
    "key": ("next_key",),
    "poll": ("poll_key",),
    "wait": ("pause",),
    "output": ("send", "travel"),
    "random": ("pick",),
    "device": ("device",),
    "^": ("power",),
    "qmul": ("qmul",),
    "norm": ("norm",),
}
STATEMENTS = "print write put at input key poll wait output".split()
STATEMENT = re.compile(rf"({'|'.join(STATEMENTS)})(?: (?![-+*/]?=(?!=))(.+))?")
OPERATORS = re.compile(r"\b(random|device) ?\(|(\^)|(?<=[\w)\]] )(qmul|norm) ")
PROCEDURE = re.compile(r"(?:export |extern )?proc (\w+)")
DECLARED = re.compile(r"(\w+): |^ +(?:byte|word|integer|long|page) (\w+)|for (\w+) =", re.M)


def statement(text):
    """The word of a statement and what follows it, or None."""
    m = STATEMENT.fullmatch(text)
    if m and m[2] is None and m[1] != "print":
        return None
    return m and m.groups()


def used(lines):
    """What a native program needs, from its statements without comments."""
    texts = [
        re.sub(r"\s+", " ", re.sub('"[^"]*"', '""', line)).strip() for line in lines
    ]
    own = {m[1] for text in texts if (m := PROCEDURE.match(text))}
    found = set()
    for text in texts:
        call = re.match(r"(\w+)\(", text)
        if call and call[1] in STATEMENTS and call[1] not in own:
            found.update(NEEDS[call[1]])
        elif known := statement(text):
            found.update(NEEDS[known[0]])
        for m in OPERATORS.finditer(text):
            name = next(filter(None, m.groups()))
            if name not in own:
                found.update(NEEDS[name])
    return found


class Library:
    def __init__(self, files):
        self.files = files
        self.rows, self.kinds, self.modules = {}, {}, {}
        body = []
        for line in files[SOURCE].splitlines():
            m = re.match(r"(extern proc|proc|byte|word|table) (\w+)", line)
            if m:
                body = self.rows[m[2]] = []
                self.kinds[m[2]] = m[1]
            if line and not line.startswith("//"):
                body.append(line)
        for file, text in files.items():
            for proc in re.findall(r"(?m)^\.proc (\w+)", text):
                self.modules[proc] = file
        # In FAST the name of a procedure stands before a bracket, unlike PUT 65.
        calls = "|".join(n for n in self.rows if "proc" in self.kinds[n])
        cells = "|".join(n for n in self.rows if "proc" not in self.kinds[n])
        self.names = re.compile(
            rf'"[^"]*"|(?<![.\w])(?:(?:{calls})(?=\()|(?:{cells})\b)'
        )
        # A local name must not meet a global one of the program either.
        inner = set()
        for name, rows in self.rows.items():
            if self.kinds[name] == "proc":
                inner.update(*DECLARED.findall("\n".join(rows)))
        self.inner = re.compile(rf"\b({'|'.join(sorted(inner - {''}))})\b(?!\()")
        self.labels = re.compile(rf"(?<![.\w])({'|'.join(self.modules)})\b")

    def found(self, text):
        """The names of the library in FAST source."""
        return {name for name in self.names.findall(text) if name[0] != '"'}

    def private(self, text):
        return self.names.sub(lambda m: m[0] if m[0][0] == '"' else "_" + m[0], text)

    def needed(self, names):
        """These and all that they need, in the order of the library."""
        found, waiting = set(), list(names)
        while waiting:
            name = waiting.pop()
            if name not in found:
                found.add(name)
                waiting += self.found("\n".join(self.rows[name]))
                if name == "put":
                    # MAIN selects the display first.
                    waiting.append("display")
        return [name for name in self.rows if name in found]

    def give(self, names):
        """The declarations, the procedures and the assembly files for these names."""
        names = self.needed(names)
        head, procs, files = [], [], {}
        for name in names:
            rows = [self.private(row) for row in self.rows[name]]
            if self.kinds[name] == "proc":
                rows = [self.inner.sub(r"_\1", row) for row in rows]
                if "send" in names and name not in ("put", "send"):
                    # The device that OUTPUT chose gets everything.
                    rows = [row.replace("_put(", "_send(") for row in rows]
                procs += rows
                continue
            head += rows
            if self.kinds[name] == "extern proc":
                self.link(self.modules[name], files)
        return head, procs, files

    def link(self, file, files):
        """Add an assembly file and those whose procedures it calls."""
        if "_" + file in files:
            return
        rows = []
        for line in self.files[file].splitlines():
            code, mark, comment = line.partition(";")
            rows.append(self.labels.sub(r"_\1", code) + mark + comment)
        text = files["_" + file] = "\n".join(rows) + "\n"
        for name in re.findall(r"\b_(\w+)", text):
            if name in self.modules:
                self.link(self.modules[name], files)
