"""Audit symbolic coverage and retain evidence for actual returning calls."""

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .assembler import bounded_starts
from .expanded import recovered_starts
from .firmware_trace import OUT

# Address-to-instruction-width maps before the naming pass (8a6ca95).
BOUNDARIES = {
    "p7": "52144603de1bf3155a6437331a34b805b61ce2a11c6a7c6f8a28fd3e12ad40e4",
    "trainer": "113a7ff7cdc4daf05c2e71c979e0fea293fd10139b5fcb917b961f7809bfe98d",
}
UNKNOWN = {
    "p7": {
        0x22F1: "Missing transfer-count branch. Capture carry at 2286 before testing any proposed bytes.",
        0x23C5: "Missing bytes. Trace the incoming numeric conversion path before decoding.",
        0x23CD: "Operand of XORI at 23CC. Confirm the bank and target of the proposed call at 3009.",
    },
    "trainer": {
    },
}
PLACEHOLDER = re.compile(
    r"^(?:call|sub|loop|case|branch|entry|loc|return|store|lookup|dispatch|device_io)_(?:\w+_)?[a-f0-9]{4}$"
)
# Keep the review floor for the first handwritten contracts. Their text
# lives with the code, including the second use of trainer $0808.
CORE_CONTRACTS = {
    "p7": {
        0x00C9, 0x01C1, 0x01CC, 0x02F6, 0x0375, 0x052A, 0x052E, 0x0532,
        0x0534, 0x0539, 0x0914, 0x091A, 0x13D8, 0x13DC, 0x1A50, 0x1E90,
        0x1E93, 0x20ED, 0x2A20, 0x2C26, 0x2C95, 0x32CB, 0x3DA0, 0x3DAD,
    },
    "trainer": {
        0x0302, 0x0334, 0x038A, 0x0640, 0x0808, 0x0B6F, 0x0BB2, 0x0D4B,
        0x0D82, 0x1647, 0x206E, 0x20A2, 0x20BC, 0x2130, 0x2175, 0x3E67,
    },
}


def note_at(lines, index):
    """Keep indented continuation lines with one contract and its immediate target."""
    parts = [lines[index].split(" · ", 1)[1].strip()]
    index += 1
    while index < len(lines) and lines[index].startswith(";   "):
        parts.append(lines[index][4:].strip())
        index += 1
    if not all(parts):
        raise ValueError("empty source note")
    return " ".join(parts), lines[index] if index < len(lines) else "", index + 1


def source_note(lines, index):
    return note_at(lines, index)[:2]


def label_sites(definitions):
    """Use the assembler's scope resolution and original source locations."""
    result = {}
    for entry in definitions:
        if entry["type"] != "label":
            continue
        origin = entry["at"]
        name = entry["name"].lower()
        spelling = name[name.rfind("."):] if "." in name else name
        key = origin["file"], origin["line"], spelling + ":"
        if key in result:
            raise ValueError(f"ambiguous source label at {key}")
        result[key] = entry["value"]
    return result


def check_boundaries(image, result):
    starts = result["starts"].copy()
    audit = json.loads(Path("firmware/audit-boundaries.json").read_text())
    for address, width in audit[image].items():
        if starts.pop(str(int(address, 16)), None) != width:
            raise ValueError(f"changed audit instruction at {address}")
    for pc, width in bounded_starts(image).items():
        if starts.pop(pc, None) != width:
            raise ValueError(f"changed bounded instruction at {int(pc):04X}")
    if image == "trainer":
        for pc, width in recovered_starts().items():
            if starts.pop(str(pc), None) != width:
                raise ValueError(f"recovered trainer instruction changed at {pc:04X}")
        # DIMENSION and power probes reached formerly opaque bytes. Keep the original
        # hash over all other boundaries and check each new width explicitly.
        for start, widths in [
            (0x004E, "1222221121"),
            (0x02F2, "122121"),
            (0x2332, "21112111212121112221211"),
            (0x3094, "222222"),
            (0x313C, "2"),
        ]:
            for width in widths:
                if starts.pop(str(start), None) != int(width):
                    raise ValueError(f"unexpected trainer instruction at {start:04X}")
                start += int(width)
    raw = json.dumps(starts, sort_keys=True).encode()
    if hashlib.sha256(raw).hexdigest() != BOUNDARIES[image]:
        raise ValueError(f"{image} instruction boundaries changed")


def calls(d):
    """Select one concrete example per caller and bank, preserving the session."""
    found = defaultdict(dict)
    effects = defaultdict(lambda: {"flags": [0, 0], "pages": Counter()})
    for i, session in enumerate(d["sessions"]):
        with (OUT / d["image"] / (session["name"] + ".calls")).open() as stream:
            for line in stream:
                fields = line.split()
                entry, src, ret, before, after, device, end, commands, last, steps = (
                    map(int, fields[:10])
                )
                op = d["rom"][src]
                if (
                    op >= 32
                    or entry
                    != (
                        ((before >> 10) & 1) << 13
                        | op << 8
                        | d["rom"][(src & 0x3F00) | ((src + 1) & 255)]
                    )
                    or entry not in d["edges"][src]
                    or d["rom"][ret] not in (51, 59)
                ):
                    raise ValueError(
                        f"unmatched call at {src:04X} in {session['name']}"
                    )
                if src in found[entry]:
                    continue
                changes = [list(map(int, s.split(":"))) for s in fields[10:]]
                # Include the entire delta before truncating the example in DAC.
                effect = effects[entry]
                for bit in (0, 1):
                    effect["flags"][bit] += ((before ^ after) >> (8 + bit)) & 1
                effect["pages"].update(
                    {addr >> 8 for addr, old, new in changes if old != new}
                )
                found[entry][src] = [
                    i,
                    src,
                    ret,
                    before,
                    after,
                    device,
                    end,
                    commands,
                    last,
                    steps,
                    len(changes),
                    changes[:32],
                ]
    return {entry: list(rows.values()) for entry, rows in found.items()}, effects


def review_visits(d, index):
    """Keep actual ingress, successor and machine state for each workload."""
    entries = d["entries"]
    records = index["records"]
    for i, session in enumerate(d["sessions"]):
        with (OUT / d["image"] / (session["name"] + ".entries")).open() as stream:
            for line in stream:
                pc, step, prev, dest, before, after, sp = map(int, line.split())
                if pc not in entries:
                    continue
                require_start = step == 1 and prev == 16384
                if not require_start and str(i) not in d["hits"].get(prev, {}):
                    raise ValueError(f"unobserved predecessor for {pc:04X}")
                visits = records[pc].setdefault("first", {})
                if str(i) in visits or not 1 <= step <= session["steps"]:
                    raise ValueError(f"invalid first visit to {pc:04X}")
                visits[str(i)] = [step, prev, dest, before, after, sp]
    with (OUT / d["image"] / "entries.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "pc",
                "name",
                "review",
                "sessions",
                "shortest_replay",
                "step",
                "from",
                "to",
                "evidence",
            ]
        )
        for pc in sorted(entries):
            rec = records[pc]
            visits = rec.get("first", {})
            if visits.keys() != rec["hits"].keys():
                raise ValueError(f"incomplete session coverage for {pc:04X}")
            example = ["", "", "", ""]
            if visits:
                k = min(visits, key=lambda i: visits[i][0])
                step, prev, dest = visits[k][:3]
                example = [
                    d["sessions"][int(k)]["name"],
                    step,
                    "reset" if prev == 16384 else f"{prev:04X}",
                    f"{dest:04X}",
                ]
            writer.writerow(
                [
                    f"{pc:04X}",
                    rec["name"],
                    rec["review"],
                    len(visits),
                    *example,
                    rec["evidence"],
                ]
            )


def review(d, index, instruction_starts, definitions):
    image = d["image"]
    samples, effects = calls(d)
    names = index["names"]
    annotations = index["records"]
    counts = Counter()
    entries = Counter()
    queue = []
    blocks = {}
    readers = defaultdict(list)
    for reader, trace in d["details"].items():
        for slot, selector, _, dest, *_ in trace.get("T", []):
            readers[slot].append([reader, selector, dest])
    index["readers"] = readers
    index["blocks"] = blocks
    # Validate explicit dispatch notes independently of the action names.
    routes = defaultdict(list)
    contracts = {}
    # A branch or dispatch entry can have a checked reading even when it
    # isn't a catalog routine. Keep this count separate from call contracts.
    entry_notes = {}
    sites = label_sites(definitions)
    for file,source in index["files"].items():
        pending = []
        lines = source.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(("; Entry · ", "; Contract · ")):
                note, label, lineno = note_at(lines, i)
                overlap = re.fullmatch(r"\.overlap \$([0-9A-F]{4})", label)
                if overlap:
                    pc = int(overlap[1], 16)
                else:
                    pc = sites.get((file, lineno, label))
                routine = line.startswith("; Contract · ")
                if (
                    pc not in instruction_starts
                    or pc not in names
                    or (pc in annotations) != routine
                    or pc in UNKNOWN[image]
                    or pc in entry_notes
                    or pc in contracts
                    or not note
                ):
                    raise ValueError(f"invalid or duplicate source note for {label}")
                (contracts if routine else entry_notes)[pc] = note
            match = re.fullmatch(
                r"; Dispatch \$([0-9A-F]{4}) index \$([0-9A-F]{2})", line
            )
            if match:
                pending.append(tuple(int(x, 16) for x in match.groups()))
            elif pending and not line.startswith(";"):
                target = sites[file, i + 1, line]
                for src, selector in pending:
                    if d["rom"][src] != 48 or not any(
                        t[1] == selector and t[3] == target
                        for t in d["details"][src].get("T", [])
                    ):
                        raise ValueError(
                            f"unverified dispatch at {src:04X} to {target:04X}"
                        )
                    routes[target].append((src, selector))
                pending = []
        if pending:
            raise ValueError("orphaned dispatch comment")
    if missing := CORE_CONTRACTS[image] - contracts.keys():
        raise ValueError(f"{image} missing core contracts {sorted(missing)}")
    if len(routes) != {"p7": 105, "trainer": 106}[image]:
        raise ValueError("dispatch review coverage changed")
    files = [s.splitlines() for s in index["files"].values()]
    if not UNKNOWN[image].keys() <= names.keys():
        raise ValueError(f"{image} missing unresolved target")
    for pc, name in sorted(names.items()):
        if re.search(r"_case_[a-f0-9]+$|add_error_offset_|raise_error_\d+", name):
            raise ValueError(f"unnamed action {name}")
        rec = annotations.get(pc)
        if PLACEHOLDER.match(name):
            raise ValueError(f"review placeholder at {image} {pc:04X} {name}")
        detail = d["details"].get(pc, {})
        touched = pc in d["hits"]
        file_id, line = index["loc"][pc]
        source = files[file_id][line - 1].strip()
        if (
            pc not in d["entries"]
            and pc not in UNKNOWN[image]
            and source.startswith(
                (".iskra", ".bosgi", ".byte", ".nibbles", ".bcd", ".fill")
            )
            and not rec
        ):
            level = "data"
            refs = sorted({reader for reader, _, _ in readers.get(pc, [])})
            note = source.split(" ; ")[0] + ". "
            note += (
                ("First byte read at " + ", ".join(f"${r:04X}" for r in refs) + ".")
                if refs
                else "No recorded read of the first byte."
            )
        elif pc in UNKNOWN[image]:
            level = "unresolved"
            note = UNKNOWN[image][pc]
        elif pc in entry_notes:
            level = "annotated"
            note = entry_notes[pc]
        elif rec and rec["evidence"] != "Unresolved purpose":
            level = "annotated"
            note = rec["evidence"]
        else:
            level = "operation"
            note = (
                "Describes the entry instructions. Higher-level purpose remains open."
            )
        if pc in routes:
            if level == "operation":
                level = "dispatch"
                note = "Observed entry action. Higher-level purpose remains open."
            note += " " + " ".join(
                f"Dispatch ${src:04X} index ${selector:02X}."
                for src, selector in routes[pc]
            )
        counts[level] += 1
        sources = sorted(d["sources"][pc])
        if pc in d["entries"]:
            entries[level] += 1
        if not touched and level != "data":
            note += " No retirement in this corpus."
        if rec:
            if len(rec["sources"]) >= 5 and pc not in contracts:
                raise ValueError(f"missing routine contract at {pc:04X}")
            rec.update(
                review=level,
                evidence=note,
                contract=contracts.get(pc, ""),
                invocations=samples.get(pc, []),
                effects=effects.get(pc),
            )
            if "A" in detail:
                rec["acc"] = detail["A"][0][5:7]
            if bool(rec["completed"]) != bool(rec["invocations"]):
                raise ValueError(f"missing call sample at {pc:04X}")
        else:
            blocks[pc] = {
                "name": name,
                "review": level,
                "evidence": note,
                "hits": d["hits"].get(pc, {}),
                "sources": sources,
            }
        if level not in ("annotated", "data"):
            test = note
            if level == "operation":
                test = (
                    "Vary inputs at distinct callers and compare the changed cells."
                    if touched
                    else "Exercise an incoming edge and confirm the bank and first instruction."
                )
            workload = max(d["hits"][pc], key=d["hits"][pc].get) if touched else None
            queue.append(
                (
                    len(sources),
                    sum(d["hits"].get(pc, {}).values()),
                    f"{pc:04X}",
                    name,
                    level,
                    " ".join(f"{n:04X}" for n in sources),
                    d["sessions"][int(workload)]["name"] if touched else "",
                    test,
                )
            )
    if not set(d["entries"]) <= set(names):
        raise ValueError("unreviewed entry")
    with (OUT / image / "review.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "incoming",
                "hits",
                "pc",
                "name",
                "review",
                "sources",
                "most_hits",
                "next_experiment",
            ]
        )
        writer.writerows(sorted(queue, reverse=True))
    review_visits(d, index)
    index["review"] = {
        "contracts": len(contracts),
        "entryNotes": len(entry_notes),
        "labels": counts,
        "entries": entries,
        "unknown": UNKNOWN[image],
    }
    print(image, "label outcomes", dict(counts), "entries", dict(entries))
    if image == "p7":
        setter = d["details"][0x2F6]["A"][0][5:7]
        cursor = d["details"][0x1E93]["A"][0][5:7]
        if setter != [0, 1] or cursor != [0, 0]:
            raise ValueError("line initialization inputs changed")
        if not any(row[1:3] == [0x1C1, 0x1E99] for row in samples[0x1E90]):
            raise ValueError("missing prompt to cursor return")
        for probe, expected in [("probe-list", 2912), ("probe-list-line", 2908)]:
            # At the LIST call site BF:BE is free space, A2:A0 returns packed decimal.
            with (OUT / image / (probe + ".calls")).open() as stream:
                row = next(
                    line for line in stream if line.startswith(f"{0x1A50} {0x1A33} ")
                )
            delta = {
                addr: (old, new)
                for addr, old, new in (map(int, s.split(":")) for s in row.split()[10:])
            }
            binary = delta[0x2F][0] * 256 + delta[0x2E][0]
            packed = delta[0x1A][1] * 256 + delta[0x18][1]
            if binary != expected or packed != int(str(expected), 16):
                raise ValueError(f"{probe} packed decimal conversion changed")
        slots, base, targets = (
            0x2A25,
            0x2A27,
            [0x2A2E, 0x2A32, 0x2A36, 0x2A3A, 0x2A42, 0x2A46, 0x2A3E],
        )
    else:
        slots, base, targets = 0x164C, 0x164E, list(range(0x1658, 0x1680, 4))
    for n, target in enumerate(targets):
        if not any(
            r[0] == base + n and r[1] == n and r[3] == target
            for r in d["details"][slots]["T"]
        ):
            raise ValueError(f"missing table selector {n}")
