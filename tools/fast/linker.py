"""Portable project linker. The host supplies expansion and the C assembler."""

from dataclasses import dataclass, field
import re
from .syntax import NAME, TYPES, Procedure, parse
from .backend import cell, width
from .compiler import Compiler
from .numeric import encode
from .flow import smallest, static_cost
from .layout import render
from .modules import sources
from .ram_exec import BASE, bootstrap, cassette, monitor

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
                fail(row, "P7TOKEN requires p7-adapter")
            active.body.extend([dict(row, text="BANK", slot=True), dict(row, text="CALL13 $0700")])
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


def place(reserved, blocks, preference):
    occupied = set(reserved)
    placed = {}
    for name, length in sorted(blocks.items(), key=lambda x: -x[1]):
        if not 1 <= length <= 256:
            raise ValueError(name + ": procedure must fit one page")
        pages = sorted(
            range(64), key=lambda page: (page // 32 != preference.get(name, 0), page)
        )
        for page in pages:
            run = 0
            for addr in range(page * 256, page * 256 + 256):
                run = 0 if addr in occupied else run + 1
                if run == length:
                    placed[name] = addr - length + 1
                    occupied.update(range(addr - length + 1, addr + 1))
                    break
            if name in placed:
                break
        else:
            raise ValueError("no contiguous ROM space for " + name)
    return placed


def project(spec, expanded, check):
    if spec.get("opt") == "s":

        def build(level):
            image = _project(dict(spec, opt=level), expanded, check)
            image["debug"]["decisions"].append(f"size selected O{level}")
            return image

        return smallest(
            build,
            lambda r: (
                -r["link"]["free"],
                static_cost(r["bytes"], r["debug"]["pcs"], r["debug"]["paired"]),
            ),
        )
    try:
        return _project(spec, expanded, check)
    except ValueError as exc:
        if spec.get("opt", 2) != 2 or not any(
            msg in str(exc)
            for msg in (
                "exceeds 16 KiB",
                "overlaps",
                "exceeds page",
                "no contiguous ROM space",
                "unstable page",
            )
        ):
            raise
        image = _project(dict(spec, opt=1), expanded, check)
        image["debug"]["decisions"].append("layout fallback O1")
        return image


def _project(spec, expanded, check):
    if spec.get("version", 1) != 1:
        raise ValueError("unsupported project version")
    entry = spec["entry"]
    files = spec["files"]
    if entry not in files or not entry.endswith((".fast", ".asm")):
        raise ValueError("missing entry file")
    if entry.endswith(".asm") and any(n.endswith(".fast") for n in files):
        raise ValueError("assembly entry cannot import FAST")
    if sum(len(s.encode()) for s in files.values()) >= 1048576:
        raise ValueError("project exceeds 1 MiB")
    opt = spec.get("opt", 2)
    target = spec.get("target", "rom")
    if target not in ("rom", "ram-exec", "p7-adapter"):
        raise ValueError("unknown target")
    adapter = target == "p7-adapter"
    base = BASE if target != "rom" else 0
    kib = spec.get("kib", 16 if base and not adapter else 4)
    if adapter and kib != 4:
        raise ValueError("P7 adapter requires stock 4 KiB data RAM")
    if base and not adapter and kib < 16:
        raise ValueError("RAM execution requires 16 KiB")
    if opt not in (0, 1, 2) or kib not in (4, 8, 16, 32, 48, 64):
        raise ValueError("invalid optimization level or RAM size")
    fixed, modules = split(expanded, adapter)
    shared = [r for r in fixed if r["text"].split()[0].lower() in (".equ", ".reg")]
    fast = entry.endswith(".fast")
    if fast:
        combined, locations = sources(entry, files)
        source, imports = declarations(combined, modules, entry, locations)
        try:
            c = Compiler(source, opt, kib, modules=imports, generate=False)
        except ValueError as exc:
            match = re.match(r"line (\d+): (.*)", str(exc))
            if match:
                file, line = locations.get(int(match[1]), (entry, 0))
                raise ValueError(f"{file}:{line}: {match[2]}") from exc
            raise ValueError(entry + ":" + str(exc)) from exc
        if base and c.array > 32:
            raise ValueError("array overlaps executable RAM")
        frames = c.frames
        if re.search(r"\bdecimal\b", source) and any(
            RAM[x] < 24
            for module in imports.values()
            for _, cells in module.frame["args"]
            for x in cells
        ):
            raise ValueError("decimal scratch cannot hold persistent arguments")
        for proc, frame in frames.items():
            if proc in c.externals:
                continue
            for key, line in frame["declarations"].items():
                frame["declarations"][key] = locations[line][1]
    else:
        frames = {}
    far = {name: set() for name in ["", *modules]}
    positions = {name: 0 for name in modules}
    cache = {}
    for _ in range(64):
        blocks = {}
        links = {}
        prepared = {}
        for name, body in [("", fixed), *((k, m.body) for k, m in modules.items())]:
            if not body:
                continue
            key = (name, tuple(sorted(far[name])))
            if key not in cache:
                cache[key] = probe(body, modules, far[name], check, name, shared)
            prepared[name], addresses, links[name] = cache[key]
            if name:
                blocks[name] = max(addresses, default=-1) + 1
            else:
                reserved = addresses
        if not fixed:
            reserved = set()
        if (
            fast
            and fixed
            and reserved
            and not any(r["text"].lower().startswith(".org ") for r in fixed)
        ):
            fail(fixed[0], "fixed code alongside FAST needs .org")
        rows = []
        if fast:
            generated, origins = render(c.groups, positions, reserved, base)
            owner = "startup"
            for i, text in enumerate(generated.splitlines(), 1):
                if text.startswith("fn_") and text.endswith(":"):
                    owner = text[3:-1]
                origin = origins[i].copy()
                file, origin["line"] = locations[origin["line"]]
                if origin.get("original"):
                    original, origin["original"] = locations[origin["original"]]
                    if original != file:
                        origin["originalFile"] = original
                rows.append(dict(file=file, text=text, proc=owner, **origin))
            fake = [
                dict(r, text="CALL13 0")
                if r["text"].strip().startswith("CALL13 ")
                or r["text"].strip().removeprefix("CALL ") in modules
                and r["text"].strip().startswith("CALL ")
                else r
                for r in rows
            ]
            provisional, _ = assemble(fake, check)
            used = set(map(int, provisional["lines"]))
            if used & reserved:
                raise ValueError("fixed ROM overlaps FAST image")
            reserved = reserved | used
        # Vote by static call sites. Ties prefer the lower bank.
        votes = {name: [0, 0] for name in modules}
        if fast:
            for pc, n in provisional["lines"].items():
                call = re.fullmatch(
                    r"CALL(?:13)? (\w+)(?: & \$1FFF)?", rows[n - 1]["text"].strip()
                )
                if call and call[1] in votes:
                    votes[call[1]][int(pc) // 8192] += 1
        for name, calls in links.items():
            for offset, callee in calls.values():
                votes[callee][(positions.get(name, 0) + offset) // 8192] += 2
        preference = {k: int(b > a) for k, (a, b) in votes.items()}
        placed = place(reserved | set(range(base)), blocks, preference)
        newfar = {name: set() for name in far}
        for name, calls in links.items():
            for index, (offset, callee) in calls.items():
                if (placed.get(name, 0) + offset) // 8192 != placed[callee] // 8192:
                    newfar[name].add(index)
        if placed == positions and far == newfar:
            break
        positions, far = placed, newfar
    else:
        raise ValueError("unstable ROM placement")
    rows.extend(dict(r, proc="entry") for r in prepared.get("", []))
    for name, addr in positions.items():
        m = modules[name]
        rows.extend(
            [
                dict(m.at, text=f".org {addr}", proc=name),
                dict(m.at, text=name + ":", proc=name),
            ]
        )
        rows.extend(dict(r, proc=name) for r in prepared[name])
        frames[name] = m.frame
    if not rows:
        raise ValueError("empty project")
    result, source = assemble(rows, check)
    starts = {int(p): n for p, n in result["starts"].items()}
    if base and (base not in starts or any(int(a) < base for a in result["lines"])):
        raise ValueError(
            "RAM execution requires entry at $2000 and all code in upper bank"
        )
    if not base and 0 not in starts:
        raise ValueError("expected entry instruction at 0000")
    rom = result["bytes"]
    kind = result["kind"]
    symbols = result["symbols"]
    pcs = {}
    procedures = {}
    crossing = []
    lines = {k: v.splitlines() for k, v in files.items()}
    for pc in sorted(starts):
        row = rows[result["lines"][str(pc)] - 1]
        name = row["proc"]
        if name in modules:
            if rom[pc] in (0x35, 0x36) and any(
                cell(x) not in modules[name].allowed for x in range(8)
            ):
                fail(row, "declare decimal accumulator writes $00 through $07")
            check_writes(modules[name], pc, rom, starts, row)
            if pc // 256 != positions[name] // 256:
                fail(row, "routine crosses page")
        if rom[pc] == 0x31:
            crossing.append(pc)
        line = row["line"]
        loc = dict(
            file=row["file"],
            line=line,
            proc=name,
            statement=f"{row['file']}:{line}",
            column=row.get("column", 1),
            endColumn=len(lines[row["file"]][line - 1]) + 1 if line else 1,
        )
        if row.get("inline"):
            loc.update(inline=row["inline"], original=row["original"])
        if row.get("originalFile"):
            loc["originalFile"] = row["originalFile"]
        if row.get("via"):
            loc["via"] = row["via"]
        if row.get("generated") or not line:
            loc["generated"] = True
        pcs[pc] = loc
        procedures.setdefault(name, dict(address=pc, bank=pc // 8192, size=0))
    for n in result["lines"].values():
        name = rows[n - 1]["proc"]
        if name in procedures:
            procedures[name]["size"] += 1
    for name, address in positions.items():
        if address not in starts:
            fail(modules[name].at, "procedure entry must be an instruction")
    initial = {}
    args = spec.get("args")
    main = frames.get("main", {})
    if args is None:
        args = [0] * len(main.get("args", []))
    if len(args) != len(main.get("args", [])):
        raise ValueError("wrong argument count for main")
    for n, (t, v) in zip(args, main.get("args", [])):
        n = encode(t, n)
        for i, x in enumerate(v):
            initial[RAM[x]] = n >> (8 * i) & 255
    depth = max(
        [main.get("depth", 0)]
        + [modules[t].frame["depth"] + 1 for _, t in links.get("", {}).values()]
    )
    if depth > 16:
        raise ValueError("stack exceeds 16")
    cells = sorted({RAM[x] for f in frames.values() for x in f["used"]})
    pages = sorted(
        {
            v[0]
            for f in frames.values()
            for t, v in f["variables"].values()
            if t in ("array", "decimal_array", "matrix", "string")
        }
    )
    link = dict(
        version=1,
        procedures=procedures,
        free=16384 - sum(map(bool, kind)),
        crossBank=crossing,
        cells=cells,
        pages=pages,
        depth=depth,
    )
    debug = dict(
        version=1,
        pcs=pcs,
        paired=c.paired(symbols) if fast else (0, 0),
        locations=c.locations(symbols) if fast else [],
        decisions=c.decisions if fast else [],
        frames=frames,
        initial=initial,
        kib=kib,
        done=symbols.get("DONE"),
        trap=symbols.get("TRAP") if fast else None,
        sqrtTrap=symbols.get("SQRT_TRAP") if fast and c.sqrt_trap else None,
        ram=RAM,
        lines=result["lines"],
    )
    if fast and c.range_trap:
        debug["rangeTrap"] = symbols["RANGE_TRAP"]
    if base:
        end = max(map(int, result["lines"])) + 1
        if adapter and (end > BASE + 4096 or initial):
            raise ValueError("P7 adapter requires a parameterless entry and at most 4 KiB of code")
        debug["target"] = target
        debug["tape"] = list(cassette(rom[base:end]))
        loader = check(monitor() if adapter else bootstrap())
        if "error" in loader:
            raise ValueError(loader["error"])
        debug["loader"] = loader["bytes"][:8192 if adapter else 256]
        debug["rejected"] = loader["symbols"]["REJECTED"]
        link["capacity"] = 4096 if adapter else BASE
        link["free"] -= 16384 - link["capacity"]
    return dict(
        source=source, link=link, debug=debug, bytes=rom, kind=kind, symbols=symbols
    )
