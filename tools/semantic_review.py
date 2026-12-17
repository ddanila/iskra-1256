"""Audit symbolic coverage and retain evidence for actual returning calls."""

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict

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
        0x0808: "Operand of BW2 at 0807. Observe the bank and target of the proposed call at 0949.",
        0x0950: "Unclassified branch target. Capture a taken branch before interpreting the two bytes.",
    },
}
PLACEHOLDER = re.compile(
    r"^(?:call|sub|loop|case|branch|entry|loc|return|store|lookup|dispatch|device_io)_(?:\w+_)?[a-f0-9]{4}$"
)
CONTRACTS = {
    "p7": {
        0x1A50: "BF:BE → packed decimal in A4 low, A2 and A0. ЛИСТ converts $0B60 to $2912 and $0B5C to $2908.",
        0x01C1: "Initializes the cursor and increments the line counter to one. Falls through to enter_prompt.",
        0x01CC: "Selects the opposite bank for prompt_continue. No paired return in the corpus.",
        0x1E90: "Calls reconstructed code at $23E3. Continues at $1E93 with ACC zero in these runs.",
        0x1E93: "A7 ← ACC, BD ← RAM[$50]. ST clears ACC before set_line_number.",
        0x02F6: "RAM[$4E] ← ACC, RAM[$4F] ← 0. Direct calls and fallthrough supply different initial values.",
        0x091A: "BD:A7 → A5. Restores page zero and leaves the cursor in place.",
        0x0914: "Decrements BD:A7, then shares the read at $091A.",
        0x2A20: "Index = RAM[$37] − 14. Slots $2A27–$2A2D select tables by index. A0 supplies the offset.",
    },
    "trainer": {
        0x1647: "RAM[$68] selects the translation table, RAM[$69] supplies its offset. The byte returns in ACC.",
        0x206E: "Packed ACC selects offsets from $66. High nibble → A1, low nibble → A0.",
        0x20A2: "Copy two bytes from the high selector pair to the low selector pair. Both offsets advance once.",
        0x20BC: "ACC → B0, decrement pointer zero, check against pointer three and write B0 on success.",
        0x2175: "ACC supplies the destination offset. Read two consecutive bytes and advance pointer zero twice.",
        0x2130: "ACC selects a two-byte pointer. Returns the addressed byte in ACC with page zero restored.",
    },
}


def check_boundaries(image, result):
    raw = json.dumps(result["starts"], sort_keys=True).encode()
    if hashlib.sha256(raw).hexdigest() != BOUNDARIES[image]:
        raise ValueError(f"{image} instruction boundaries changed")


def calls(d):
    """Select one concrete example per caller and bank, preserving the session."""
    found = defaultdict(dict)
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
    return {entry: list(rows.values()) for entry, rows in found.items()}


def review(d, index):
    image = d["image"]
    samples = calls(d)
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
    for pc, name in sorted(names.items()):
        rec = annotations.get(pc)
        if bool(PLACEHOLDER.match(name)) != (pc in UNKNOWN[image]):
            raise ValueError(f"review placeholder at {image} {pc:04X} {name}")
        detail = d["details"].get(pc, {})
        touched = pc in d["hits"]
        if pc in UNKNOWN[image]:
            level = "unresolved"
            note = UNKNOWN[image][pc]
        elif rec and rec["evidence"] != "Unresolved purpose":
            level = "annotated"
            note = rec["evidence"]
        elif pc in d["entries"] and re.search(r"_case_[a-f0-9]{2}$", name):
            level = "selector"
            selector = int(name[-2:], 16)
            origins = sorted(
                {
                    src
                    for src in d["sources"][pc]
                    if d["rom"][src] == 48
                    and any(
                        t[1] == selector and t[3] == pc
                        for t in d["details"].get(src, {}).get("T", [])
                    )
                }
            )
            if not origins:
                raise ValueError(f"unverified selector {name}")
            note = (
                f"Index ${selector:02X} from "
                + ", ".join(f"${src:04X}" for src in origins)
                + ". Compare adjacent selectors to establish purpose."
            )
        else:
            level = "operation"
            note = (
                "Describes the entry instructions. Higher-level purpose remains open."
            )
        counts[level] += 1
        sources = sorted(d["sources"][pc])
        if pc in d["entries"]:
            entries[level] += 1
        if not touched:
            note += " No retirement in this corpus."
        if rec:
            rec.update(
                review=level,
                evidence=note,
                contract=CONTRACTS[image].get(pc, ""),
                invocations=samples.get(pc, []),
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
        if level != "annotated":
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
    index["review"] = {"labels": counts, "entries": entries, "unknown": UNKNOWN[image]}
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
