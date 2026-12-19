"""Index physical accesses and source ranges without assigning meaning from frequency."""

import csv
import gzip
import hashlib
import json
from collections import defaultdict

from .firmware_trace import OUT


def pack(image, kind, value):
    raw = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
    payload = gzip.compress(raw, compresslevel=6, mtime=0)
    file = f"{kind}-{image}.bin"
    (OUT / file).write_bytes(payload)
    return {"file": file, "sha256": hashlib.sha256(payload).hexdigest()}


def accesses(d, index):
    image = d["image"]
    rows = defaultdict(list)
    by_pc = defaultdict(set)
    for entry, rec in index["records"].items():
        if rec["kind"] != "anchor":
            for pc in rec["body"]:
                by_pc[pc].add(entry)
    with (OUT / image / "ram.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "physical",
                "operation",
                "site",
                "mask",
                "hits",
                "first",
                "last",
                "min",
                "max",
                "first_session",
                "containing_entries",
            ]
        )
        for pc, detail in sorted(d["details"].items()):
            for op in "RW":
                for addr, mask, n, first, last, low, high, sid in detail.get(op, []):
                    rows[addr].append([pc, op, mask, n, low, high, sid])
                    writer.writerow(
                        [
                            f"{addr:04X}",
                            op,
                            f"{pc:04X}",
                            f"{mask:02X}",
                            n,
                            first,
                            last,
                            low,
                            high,
                            d["sessions"][sid]["name"],
                            " ".join(f"{e:04X}" for e in sorted(by_pc[pc])),
                        ]
                    )
    index["ramIndex"] = pack(image, "ram", rows)


def track_calls(rows, index, name):
    """Read-before-write masks and net changes for matched dynamic frames.

    Include nested calls. A write followed by restoration is visible separately
    from a register that was never touched. Discard overwritten stack slots.
    """
    stack = []
    witness = index.setdefault("witness", {})
    table = index.setdefault("tableWitness", {})
    for step, row in enumerate(rows, 1):
        pc, dest, kind, _, _, before, after = row[:7]
        if kind in (3, 4):
            table.setdefault(f"{pc}/{row[7]}", [name, step])
        if kind == 1:
            if len(stack) == 16:
                stack.pop(0)
            stack.append((row, step, {}))
        start = 7 + (0 if kind < 3 else 2 if kind < 5 else 3)
        for i in range(start, len(row), 5):
            op, addr, mask, old, new = row[i : i + 5]
            if op < 2 and addr < 256:
                witness.setdefault(
                    f"{pc}/{addr}/{'W' if op else 'R'}/{mask}", [name, step]
                )
            if op > 1 or not 0x18 <= addr < 0x30:
                continue
            for _, _, regs in stack:
                v = regs.setdefault(addr, [0, 0, old, old])
                if op:
                    v[1] |= mask
                    v[3] = new
                else:
                    v[0] |= mask & ~v[1]
        if kind != 2 or not stack:
            continue
        call, first, regs = stack.pop()
        if (call[6], call[5], (call[0] & 0x3F00) | ((call[0] + 2) & 255)) != (
            before,
            after,
            dest,
        ):
            stack.clear()
            continue
        rec = index["records"][str(call[1])]
        life = rec.setdefault(
            "registers", {"example": [name, first, step], "calls": 0, "masks": {}}
        )
        life["calls"] += 1
        for a, (read, written, old, new) in regs.items():
            masks = life["masks"].setdefault(a, [0, 0, 0])
            masks[0] |= read
            masks[1] |= written
            masks[2] |= old ^ new


def regions(d, index):
    """Group runs by physical adjacency and source meaning, including interior reads."""
    lines = [text.splitlines() for text in index["files"].values()]
    groups = []
    for pc, (f, n) in enumerate(index["loc"]):
        line = lines[f][n - 1].strip()
        if not line.startswith(
            (
                "infix ",
                "grammar_",
                ".byte ",
                ".fill ",
                ".nibbles ",
                ".bcd ",
                ".iskra ",
                ".iskra7 ",
                ".bosgi ",
                ".hole ",
            )
        ):
            continue
        category = (
            "hole"
            if not d["mask"][pc]
            else "packed"
            if line.startswith((".nibbles ", ".bcd "))
            else "text"
            if not line.startswith((".byte ", ".fill ", "infix ", "grammar_"))
            else "possible offset"
            if "possible offset for $" in line
            else "dispatch"
            if "dispatch offset" in line
            else "unknown"
            if "unclassified" in line
            else "lookup"
            if "lookup" in line
            else "data"
        )
        if (
            not groups
            or groups[-1][1] + 1 != pc
            or groups[-1][2] != category
            or pc in index["names"]
            or pc % 256 == 0
        ):
            groups.append([pc, pc, category])
        groups[-1][1] = pc
    index["regions"] = [
        [
            start,
            end,
            kind,
            " ".join(
                f"{d['rom'][pc]:02X}" if d["mask"][pc] else "??"
                for pc in range(start, end + 1)
            ),
        ]
        for start, end, kind in groups
    ]
    with (OUT / d["image"] / "regions.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["start", "end", "class", "label", "observed readers", "next check"]
        )
        for start, end, kind in groups:
            readers = sorted(
                {
                    r[0]
                    for i in range(start, end + 1)
                    for r in index["readers"].get(i, [])
                }
            )
            writer.writerow(
                [
                    f"{start:04X}",
                    f"{end:04X}",
                    kind,
                    index["names"].get(start, ""),
                    " ".join(f"{r:04X}" for r in readers),
                    "Vary selector at reader"
                    if readers
                    else "Missing ROM evidence"
                    if kind == "hole"
                    else "Check incoming control flow and indirect table offsets",
                ]
            )


def evidence(d, index):
    accesses(d, index)
    regions(d, index)
    lint_source(d, index)


def direct_operands(d, index, definitions):
    """Preserve the operand's local interpretation and the observed physical pages."""
    from re import search

    lines = [text.splitlines() for text in index["files"].values()]
    symbols = {
        x["name"].lower(): x["value"]
        for x in definitions
        if x["type"] in ("constant", "variable")
    }
    result = {}
    aliases = defaultdict(set)
    for pc, (f, n) in enumerate(index["loc"]):
        source = lines[f][n - 1]
        m = search(
            r"^    [A-Z.]+ +\[([a-z_0-9]+|\$[A-F0-9]{2})\] +; ([A-F0-9]{4})", source
        )
        if not m or int(m[2], 16) != pc:
            continue
        key = m[1]
        addr = int(key[1:], 16) if key.startswith("$") else symbols.get(key)
        if addr is None:
            continue
        physical = sorted(
            {
                x[0]
                for tag in "RW"
                for x in d["details"].get(pc, {}).get(tag, [])
                if x[0] & 255 == addr
            }
        )
        result[pc] = [addr, key, physical]
        if not key.startswith("$"):
            aliases[addr].add(key)
    index["operands"] = result
    index["aliases"] = {addr: sorted(names) for addr, names in aliases.items()}


def check_examples(d):
    """Keep the original mathematical tables and reviewed experiments reproducible."""
    from .recovery import baseline

    rom = d["rom"]
    results = {s["name"]: s["text"] for s in d["sessions"]}
    if d["image"] == "p7":
        expected = {
            "second-variable": "12.000000",
            "reuse": "12.000000",
            "square": "81.000000",
            "absolute": "9.0000000",
            "round-down": "9.0000000",
            "sqrt-negative": "OШИБKA 28",
        }
    else:
        p7, _ = baseline("p7")
        for a, b, n in [
            (0x3900, 0x103, 18),
            (0x3923, 0x126, 205),
            (0x3D00, 0x500, 146),
        ]:
            if p7[a : a + n] != rom[b : b + n]:
                raise ValueError(f"shared data mismatch at {a:04X}")
        expected = {
            lang + "-" + op: value
            for lang in ("f", "a")
            for op, value in (
                ("carry", "10.0"),
                ("negative", "-6.0"),
                ("fraction", "12.1"),
            )
        }
        for size in (9, 24, 123, 257, 321, 456, 512, 699, 799, 899, 999, 1000):
            name = f"f-dimension-{size}"
            expected[name] = {999: "!0013 TOO BIG", 1000: "!0013 ERROR"}.get(
                size, "12.0"
            )
            if 100 <= size <= 999:
                column = size // 100 - 1
                path = OUT / "trainer" / ("probe-" + name)
                reads = {
                    (int(row[1]), int(row[2]))
                    for line in path.read_text().splitlines()
                    if line.startswith("T ")
                    for row in [line.split()]
                }
                if not {(0x2341, 0x2309 + column), (0x2346, 0x2300 + column)} <= reads:
                    raise ValueError(f"missing hundreds lookup for {size}")
    for probe, text in expected.items():
        if text not in results["probe-" + probe]:
            raise ValueError(f"{probe} did not produce {text}")


# Reviewed exceptions. Retain a literal where the observed role is too narrow
# to name the storage consistently. Key each decision to its instruction.
RAW_SITES = {
    "p7": {
        "Startup defaults with no confirmed owner": "0047",
        "Editor and program scan scratch with multiple lifetimes": "01AD 01EF 04EA 05BD 05CA 06DC 08A1 08AE 08B2 08C3 08DF 08E3",
        "Short-lived numeric or I/O scratch, including static paths": "10A3 10A9 1706 1863 19C9 1FB7 1FE4",
        "Statement initialization and incomplete transfer paths": "2113 2119 211B 2234 2A8E",
        "Formatter storage without established field boundaries": "3491 3500 3503 3506",
        "Media and operator workspace overlays": "3626 3633 3644 3696 36A2 36D3 36DE 36EB 3713 3870 3873 3894 38A2 38B6 38C3 38F3 3A23 3F5C 3F9E 3FD8 3FF2",
    },
    "trainer": {
        "Console or translation state without a confirmed owner": "1160 133B",
        "First RAM byte of the RECORD block, independent of workspace ownership": "152B",
        "Runtime scratch with no stable role across calls": "29AB 29B4 3C91",
    },
}


def lint_source(d, index):
    from re import search

    image = d["image"]
    reviewed = {
        int(pc, 16): why for why, pcs in RAW_SITES[image].items() for pc in pcs.split()
    }
    raw = {pc for pc, (_, name, _) in index["operands"].items() if name.startswith("$")}
    if raw != reviewed.keys():
        raise ValueError(f"{image} review raw operands {sorted(raw ^ reviewed.keys())}")
    index["exceptions"] = reviewed
    files = [s.splitlines() for s in index["files"].values()]
    for lines in files:
        for i, line in enumerate(lines):
            if (
                search(r"cell_[0-9a-f]{2}\w*:$", line)
                or line.startswith("; Traced")
                or (i and line.startswith("; ") and line == lines[i - 1])
            ):
                raise ValueError("unreviewed name or comment: " + line)
    for pc, (f, n) in enumerate(index["loc"]):
        if pc and index["loc"][pc - 1] == [f, n]:
            continue
        source = files[f][n - 1]
        if not search(f"; {pc:04X}\\b", source) or not source.startswith("    "):
            raise ValueError(f"source alignment at {image} {pc:04X}")
        if "possible offset for $" in source:
            reader = int(source[-4:], 16)
            target = (d["rom"][reader + 1] << 8) | d["rom"][pc]
            if (
                d["rom"][reader] != 48
                or f"lo({index['names'][target]})" not in source
                or pc in index["readers"]
            ):
                raise ValueError(f"review candidate {image} {pc:04X}")
    # Page notes describe a reading route. An entry can share a tail or live
    # in the separate overlay, so do not infer routine boundaries from them.
    pages = {}
    for f, lines in enumerate(files):
        for i, line in enumerate(lines):
            if line.startswith("; Focus · "):
                _, title, goal = line.split(" · ")
                match = search(r"^\.org \$([0-9A-F]{4})$", lines[i + 1])
                if not match or not title or not goal:
                    raise ValueError(f"invalid reading route {line}")
                origin = int(match[1], 16)
                page, offset = divmod(origin, 256)
                # A verified multi-byte record can extend across a page boundary.
                # Every byte before the origin must still belong to that same
                # source line. A new record must begin exactly at the origin.
                loc = index["loc"]
                base = page * 256
                if offset and (
                    not base
                    or any(loc[pc] != loc[base - 1] for pc in range(base, origin))
                    or loc[origin] == loc[base - 1]
                ):
                    raise ValueError(f"unexplained page prefix for {line}")
                if page in pages or loc[origin][0] != f:
                    raise ValueError(f"wrong page for {line}")
                pages[page] = [title, goal]
    if set(pages) != set(range(64)):
        raise ValueError("incomplete page guide")
    index["pages"] = pages
    for pc in d["entries"]:
        rec = index["records"][pc]
        if pc not in rec["body"] or not rec["review"] or not rec["evidence"]:
            raise ValueError(f"entry context missing at {image} {pc:04X}")
    index["columns"] = math_columns(d)


def math_columns(d):
    """Transpose the table in the order of the actual TABLE reads."""
    base, reader = (0x3D00, 0x3DBB) if d["image"] == "p7" else (0x500, 0x5E6)
    labels = {
        66: ("ln(10)", "2302585092994058"),
        67: ("π", "3141592653589798"),
        68: ("π/2", "1570796326794908"),
    }
    result = []
    observed = {r[0] for r in d["details"][reader]["T"]}
    for start, width, height in ((0, 29, 2), (58, 11, 8)):
        for i in range(start, start + width):
            slots = [base + i + width * j for j in range(height)]
            pairs = "".join(f"{d['rom'][pc]:02X}" for pc in slots)
            label, expected = labels.get(i, ("", None))
            if expected and pairs != expected:
                raise ValueError(f"changed {label} column at {slots[0]:04X}")
            result.append(
                {
                    "reader": reader,
                    "slots": slots,
                    "pairs": pairs,
                    "label": label,
                    "observed": sum(pc in observed for pc in slots),
                }
            )
    return result
