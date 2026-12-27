"""Assembly module contracts, relocations and call bindings."""

from dataclasses import dataclass, field
import re
from .syntax import NAME, TYPES, Procedure, parse
from .backend import cell, width

RAM = {cell(i): i for i in range(256)}
CALL = re.compile(r"(?i)^(?:(\.?\w+):\s*)?CALL\s+([a-z_]\w*)$")


def fail(row, message):
    raise ValueError(f"{row['file']}:{row['line']}: {message}")


def binding(row, s):
    s = s.upper()
    if s in RAM:
        return s
    if re.fullmatch(r"\$[\dA-F]{1,2}", s):
        return cell(int(s[1:], 16))
    fail(row, "expected an A/B register or page-zero address")


@dataclass
class Module:
    name: str
    at: dict
    body: list = field(default_factory=list)
    params: list = field(default_factory=list)
    result: tuple = ()
    scratch: set = field(default_factory=set)
    calls: list = field(default_factory=list)
    frame: dict = field(default_factory=dict)

    def directive(self, row):
        key, _, rest = row["text"].expandtabs().partition(" ")
        key = key.lower()
        fields = [s.strip() for s in rest.split(",")]
        if key == ".clobber":
            self.scratch.update(binding(row, x) for x in fields)
            return
        if key == ".param":
            name = fields.pop(0)
            if not re.fullmatch(NAME, name) or any(
                a == name for a, _, _ in self.params
            ):
                fail(row, "invalid or duplicate parameter")
        t = fields.pop(0) if fields else ""
        if t not in TYPES or len(fields) != width(t):
            fail(row, "expected type and one binding per byte")
        v = tuple(binding(row, x) for x in fields)
        if len(set(v)) != len(v):
            fail(row, "overlapping bindings")
        if key == ".param":
            self.params.append((name, t, v))
        elif self.result:
            fail(row, "duplicate result")
        else:
            self.result = (t, v)

    def resolve(self, modules, stack=()):
        if self.frame:
            return
        if self.name in stack:
            fail(self.at, "recursive assembly call")
        if len(stack) >= 16:
            fail(self.at, "stack exceeds 16")
        args = [(t, v) for _, t, v in self.params]
        inputs = [x for _, v in args for x in v]
        result = self.result or (None, ())
        own = set(inputs).union(result[1])
        if len(inputs) != len(set(inputs)) or self.scratch & own:
            fail(self.at, "overlapping bindings")
        self.allowed = own | self.scratch
        used = self.allowed.copy()
        depth = int(any(row.get("slot") for row in self.body))
        for child in self.calls:
            m = modules[child]
            m.resolve(modules, stack + (self.name,))
            used.update(m.frame["used"])
            depth = max(depth, 1 + m.frame["depth"])
        self.signature = Procedure(
            self.name,
            [(a, t) for a, t, _ in self.params],
            result[0],
            [],
            self.at["line"],
        )
        self.frame = dict(
            args=args,
            result=result[1],
            resultType=result[0],
            depth=depth,
            used=sorted(used),
            variables={a: (t, v) for a, t, v in self.params},
            declarations={},
        )


def split(rows, adapter=False):
    fixed = []
    modules = {}
    active = None
    for row in rows:
        s = row["text"].strip()
        key = s.split()[0].lower()
        if key == ".proc":
            name = s[5:].strip()
            if (
                active
                or not re.fullmatch(NAME, name)
                or name.upper() in {k.upper() for k in modules}
                or name in ("main", "done", "trap")
            ):
                fail(row, "invalid or duplicate .proc")
            active = modules[name] = Module(name, row)
        elif key == ".endproc":
            if not active or not active.body:
                fail(row, "empty or unmatched .endproc")
            if not any(re.search(r"(?i)(^|:\s*)RET$", r["text"]) for r in active.body):
                fail(active.at, "procedure needs RET")
            active = None
        elif key in (".param", ".result", ".clobber"):
            if not active:
                fail(row, "binding outside .proc")
            active.directive(row)
        elif active and s.upper() == "P7TOKEN":
            if not adapter:
                fail(row, "P7TOKEN requires unharvard")
            active.body.extend(
                [dict(row, text="BANK", slot=True), dict(row, text="CALL13 $0700")]
            )
        elif active:
            if re.search(
                r"(?i)(^|:\s*)(?:\.(?:org|expect|bank|hole|var|ram)|bank|call13)\b", s
            ):
                fail(row, "fixed layout or raw bank transfer inside .proc")
            active.body.append(row)
        else:
            fixed.append(row)
    if active:
        fail(active.at, "missing .endproc")
    for m in modules.values():
        for row in m.body:
            call = CALL.fullmatch(row["text"])
            if call:
                if call[2] not in modules:
                    fail(row, "unresolved call " + call[2])
                m.calls.append(call[2])
            elif re.search(r"(?i)(^|:\s*)CALL\s", row["text"]):
                fail(row, "use CALL procedureName")
    for m in modules.values():
        m.resolve(modules)
        if m.frame["depth"] >= 16:
            fail(m.at, "stack exceeds 16")
    return fixed, modules


def declarations(source, modules, entry, locations=None):
    lines = source.splitlines()
    imports = {}
    for i, line in enumerate(lines):
        s = line.split("//")[0].strip()
        if not s.startswith("extern "):
            continue
        filename, num = locations[i + 1] if locations else (entry, i + 1)
        try:
            _, decl = parse(s[7:] + "\nend")
        except ValueError as exc:
            raise ValueError(f"{filename}:{num}: invalid extern declaration") from exc
        name, p = next(iter(decl.items()))
        if name in imports or name not in modules:
            raise ValueError(f"{filename}:{num}: duplicate or missing external {name}")
        m = modules[name]
        if p.result != m.signature.result or [t for _, t in p.args] != [
            t for _, t in m.signature.args
        ]:
            raise ValueError(f"{filename}:{num}: signature mismatch for {name}")
        imports[name] = m
        lines[i] = ""
    return "\n".join(lines), imports


def assemble(rows, check):
    source = "\n".join(r["text"] for r in rows) + "\n"
    result = check(source)
    if result.get("error"):
        n = result.get("line", 1)
        if 1 <= n <= len(rows):
            fail(rows[n - 1], result["error"])
        raise ValueError(result["error"])
    return result, source


def transfer(rows, modules, far):
    out = []
    for i, row in enumerate(rows):
        call = CALL.fullmatch(row["text"])
        if call and call[2] in modules:
            label = (call[1] + ": ") if call[1] else ""
            if i in far:
                out.append(dict(row, text=label + "BANK", generated=True))
                label = ""
            out.append(
                dict(
                    row,
                    text=label + f"CALL13 {call[2]} & $1FFF",
                    target=call[2],
                    index=i,
                )
            )
        else:
            out.append(row)
    return out


def probe(rows, modules, far, check, name, shared):
    body = transfer(rows, modules, far)
    if name:
        body.insert(0, dict(modules[name].at, text=name + ":"))
    # Substitute external call operands only during sizing. The final pass
    # resolves the actual labels and checks all page-local branches.
    temp = [
        dict(r, text=r["text"].split("CALL13")[0] + "CALL13 0") if "target" in r else r
        for r in body
    ]
    if name:
        temp.extend(shared)
    result, _ = assemble(temp, check)
    addresses = {int(pc): line for pc, line in result["lines"].items()}
    calls = {
        body[n - 1]["index"]: (pc, body[n - 1]["target"])
        for pc, n in addresses.items()
        if "index" in body[n - 1]
    }
    return body[1:] if name else body, set(addresses), calls


def check_writes(m, pc, rom, sizes, loc):
    op = rom[pc]
    addr = None
    if 0xC0 <= op <= 0xCF:
        addr = 32 + (op & 15)
    elif 0xD0 <= op <= 0xD7 or 0xE0 <= op <= 0xE7 or 0xF0 <= op <= 0xF7:
        addr = 24 + (op & 7)
    elif op == 0x25:
        addr = rom[pc + 1]
    elif 0x58 <= op <= 0x5F:
        prev = rom[pc - 1] if pc and sizes.get(pc - 1) == 1 else 0
        if prev >> 4 in (4, 8):
            addr = 32 + (prev & 15)
        elif prev >> 4 in (5, 6, 7, 9, 10, 11) and not prev & 8:
            addr = 24 + (prev & 7)
        elif sizes.get(pc - 2) == 2 and rom[pc - 2] in (0x24, 0x25):
            addr = rom[pc - 1]
    if addr is not None and cell(addr) not in m.allowed:
        fail(loc, "undeclared write to " + cell(addr))
