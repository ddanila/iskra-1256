"""Reconcile extended language witnesses with reviewed trainer source."""

import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "firmware/trainer-recovery.json"


def recovered_starts():
    result = {}
    for start, widths in json.loads(MANIFEST.read_text())["starts"].items():
        pc = int(start, 16)
        for width in widths:
            result[pc] = int(width)
            pc += int(width)
    return result


def addresses(manifest, key):
    return {int(a, 16) for a in manifest[key].split()}


def check_role(roles, witnesses, pc, role):
    if roles[pc] != str(role) or pc not in witnesses:
        raise ValueError(f"missing trainer role {role} at {pc:04X}")


def check_bounded_operands(rom, text, names, bounded):
    """Check both instructions and the following boundary of each split."""
    shared = {
        0x2DA0: (
            "2C 9C 8E",
            "BNW1 find_return_boundary",
            "ADD.L [A4]",
            "ADD name_tag",
            "add_digit_before_scope_test",
        ),
        0x3730: (
            "23 6A 02 44",
            "ADDI $6A",
            "SUBK 3",
            "CALL append_pair",
            "use_pair_at_page_end",
        ),
    }
    for operand, (pattern, parent, entry, following, name) in shared.items():
        first = operand - 1
        raw = bytes.fromhex(pattern)
        if (
            rom[first : first + len(raw)] != raw
            or not text(first).startswith(parent + " ")
            or not text(operand).startswith(entry + " ")
            or not text(operand + 1).startswith(following + " ")
            or names.get(operand) != name
            or bounded.get(str(operand)) != 1
        ):
            raise ValueError(f"changed shared operand at {operand:04X}")
    return set(shared)


def verify(report, events, entries, baseline, rom, source):
    """Check promoted bytes against live profiles, never an old coverage export."""
    import hashlib
    from collections import defaultdict

    from .assembler import bounded_starts, isa

    if report["rom"] != hashlib.sha256(rom).hexdigest():
        raise ValueError("trainer evidence belongs to a different ROM")
    manifest = json.loads(MANIFEST.read_text())
    roles = report["roles"]["all"]
    owners = report["witness"]
    names = {int(pc): name for pc, name in source["names"].items()}
    files = [s.splitlines() for s in source["files"].values()]

    def text(pc):
        f, n = source["loc"][pc]
        return files[f][n - 1].strip()

    incoming = defaultdict(set)
    readers = defaultdict(set)
    jumps = defaultdict(set)
    for event in events:
        kind, pc = event[:2]
        if kind == "E" and (rom[pc] < 32 or 44 <= rom[pc] <= 48 or rom[pc] == 56):
            incoming[event[2]].add(pc)
            jumps[pc].add(event[2])
        if kind == "T":
            readers[event[2]].add(pc)
    starts = recovered_starts()
    bounded = bounded_starts("trainer")
    # These sessions take the ordinary path. The additional boundaries
    # are checked in the bounded circuit replays, separately from "all".
    shared = check_bounded_operands(rom, text, names, bounded)
    for pc, width in starts.items():
        check_role(roles, owners, pc, 1)
        if isa()[rom[pc]]["size"] != width:
            raise ValueError(f"wrong width at {pc:04X}")
        if width == 2:
            operand = (pc & 0x3F00) | ((pc + 1) & 255)
            check_role(roles, owners, operand, 2)
            if pc == 0x094F:
                # The older 604 runs see only the jump. The full audit
                # independently verifies the two-byte alternate entry.
                if (rom[pc:pc + 3] != bytes.fromhex("2F 22 57")
                        or not text(pc).startswith("JMP remaining_digit_count ")
                        or not text(operand).startswith("ORI $57 ")
                        or source["loc"][operand] != source["loc"][operand + 1]):
                    raise ValueError("changed shared jump operand at 0950")
            elif operand not in shared and source["loc"][pc] != source["loc"][operand]:
                raise ValueError(f"split instruction at {pc:04X}")
        if rom[pc] < 32:
            # CALL13 has an implicit bank. Verify the symbolic destination too.
            destinations = jumps[pc]
            if len(destinations) != 1:
                raise ValueError(f"ambiguous call at {pc:04X}")
            dest = next(iter(destinations))
            if text(pc).split()[1] != names[dest]:
                raise ValueError(f"call bank mismatch at {pc:04X}")
    if jumps[0x094F] != {0x0922} or 0x0950 in jumps[0x0902]:
        raise ValueError("review overlapping trainer target $0950")
    tables = addresses(manifest, "lookup") | addresses(manifest, "dispatch")
    for pc in tables:
        check_role(roles, owners, pc, 4)
        if not readers[pc] or "unclassified" in text(pc):
            raise ValueError(f"missing table reader at {pc:04X}")
        for reader in readers[pc]:
            if rom[reader] == 48:
                dest = (rom[reader + 1] << 8) | rom[pc]
                if (
                    dest not in jumps[reader]
                    or "lo(" not in text(pc)
                    or names[dest].split(".")[-1] not in text(pc)
                ):
                    raise ValueError(f"dispatch mismatch at {pc:04X}")
    extra = entries - baseline
    if not addresses(manifest, "entries") <= extra:
        raise ValueError("lost extended entry")
    for pc in extra:
        check_role(roles, owners, pc, 1)
        if pc not in names or not incoming[pc]:
            raise ValueError(f"review new trainer entry {pc:04X}")
    unknown = [pc for pc in range(len(rom)) if "unclassified" in text(pc)]
    if any(roles[pc] != "0" for pc in unknown):
        raise ValueError("new evidence in unclassified trainer ranges")
    return {
        "instructions": sorted(starts),
        "tables": sorted(tables),
        "entries": sorted(extra),
        "overlaps": [0x0808, 0x0950],
        "incoming": {pc: sorted(incoming[pc]) for pc in extra},
        "readers": {pc: sorted(readers[pc]) for pc in tables},
        "unknown": len(unknown),
    }


def write_reviews(folder, report, index, rom):
    """Export linked witnesses and rank open ranges independently of hit frequency."""
    import csv

    recovery = report["recovery"]
    groups = {key: set(recovery[key]) for key in ("entries", "instructions", "tables")}
    with (folder / "recovered.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["pc", "roles", "symbol", "module", "line", "run", "incoming", "readers"]
        )
        for pc in sorted(set.union(*groups.values())):
            file, line = index["loc"][pc]
            writer.writerow(
                [
                    f"{pc:04X}",
                    " ".join(k for k, pcs in groups.items() if pc in pcs),
                    index["names"].get(str(pc), ""),
                    list(index["files"])[file],
                    line,
                    report["runs"][report["witness"][pc]]["id"],
                    *(
                        " ".join(f"{p:04X}" for p in recovery[k].get(pc, []))
                        for k in ("incoming", "readers")
                    ),
                ]
            )
    for image in ["p7", "trainer"]:
        data = (
            index
            if image == "trainer"
            else json.loads((folder / "p7.json").read_text())
        )
        rows = []
        for start, end, kind, _ in data["regions"]:
            if kind != "unknown":
                continue
            key = str(start)
            sources = (data["records"].get(key) or data["blocks"].get(key) or {}).get(
                "sources", []
            )
            adjacent = {k for k in (start - 1, end + 1) if 0 <= k < len(data["mask"])}
            if image == "trainer":
                code = any(report["roles"]["all"][k] in "12" for k in adjacent)
                table = any(report["roles"]["all"][k] == "4" for k in adjacent)
                branches = [
                    p
                    for p in report["branches"]
                    if start >> 8 == p >> 8
                    and any(
                        t in range(start, end + 1)
                        for t in (
                            (p & 0x3F00) | ((p + 2) & 255),
                            (p & 0x3F00) | rom[(p & 0x3F00) | ((p + 1) & 255)],
                        )
                    )
                ]
            else:
                code = any(str(k) in data["edges"] for k in adjacent)
                table = any(str(k) in data["readers"] for k in adjacent)
                branches = []
            sources = sorted(set(sources) | set(branches))
            priority = 0 if sources else 1 if table else 2 if code else 3
            experiment = [
                "Exercise incoming edge",
                "Vary adjacent table selector",
                "Check page-local fallthrough",
                "Find a reader or caller",
            ][priority]
            rows.append(
                (
                    priority,
                    f"{start:04X}",
                    f"{end:04X}",
                    end - start + 1,
                    " ".join(f"{p:04X}" for p in sources),
                    experiment,
                )
            )
        with (folder / image / "gaps.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ["priority", "start", "end", "bytes", "candidate_sources", "next_check"]
            )
            writer.writerows(sorted(rows))
