"""Track the firmware naming review by address, independent of symbol spelling."""

import csv
import json
import re
from pathlib import Path

from .firmware_trace import OUT

REVIEW = Path(__file__).resolve().parents[1] / "firmware/naming-review.json"
# Match mnemonic-only names, even after an arbitrary subsystem prefix.
RAW = re.compile(
    r"(?:^|_)(?:add|addi|addk|sub|subk|andi|ori|xori|st|xor)"
    r"(?:_[hl])?_(?:via_)?(?:[0-9a-f]{1,2})$"
    r"|^(?:add|call|sub|st)$|(?:^|_)(?:invoke|case|dispatch_to_page)_"
    r"|^_*(?:sub|call|loc|branch|entry|l|rom)_?[0-9a-f]{4}$"
)


def literal(name):
    return bool(RAW.search(name.lower().split(".")[-1]))


def verify_messages(samples):
    # Net changes in returning calls. A4 is the count, B4 indexes the $0500 page.
    for entry, caller, cell, value in (
        (0x052A, 0x1A1D, 0x1C, 17),
        (0x0534, 0x1A1F, 0x24, 0x12),
        (0x052E, 0x1A12, 0x1C, 7),
        (0x0532, 0x1A14, 0x24, 0x23),
        (0x052E, 0x072C, 0x1C, 7),
        (0x0539, 0x0730, 0x24, 0),
    ):
        if not any(
            row[1] == caller
            and any(a == cell and end == value for a, _, end in row[-1])
            for row in samples.get(entry, [])
        ):
            raise ValueError(
                f"missing message witness {caller:04X} → {entry:04X}, RAM {cell:02X} = {value:02X}"
            )


def check_literals(names, allowed):
    actual = {
        f"{pc:04X}": name.split(".")[-1] for pc, name in names.items() if literal(name)
    }
    for pc in sorted(actual.keys() | allowed.keys()):
        if actual.get(pc) != allowed.get(pc):
            raise ValueError(
                f"review literal label at {pc}: {actual.get(pc)} (previously {allowed.get(pc)})"
            )
    return sorted(int(k, 16) for k in actual)


def check_inventory(image, names):
    manifest = json.loads(REVIEW.read_text())[image]
    pending = check_literals(names, manifest["literal"])
    screened = {int(k, 16) for k in manifest["screened"].split()}
    changed = {int(k, 16) for k in manifest["changed"].split()}
    expanded = {int(k, 16) for k in manifest["expanded"].split()}
    if not (screened | changed | expanded) <= names.keys():
        raise ValueError("reviewed label disappeared")
    return screened, changed, pending, expanded


def audit(index):
    image = index["image"]
    names = index["names"]
    screened, changed, pending, expanded = check_inventory(image, names)
    records = index["records"]
    if image == "p7":
        verify_messages({pc: r["invocations"] for pc, r in records.items()})
    flags = {}
    for pc, name in names.items():
        local = name.split(".")[-1]
        if local.startswith("dispatch_page_"):
            raise ValueError(f"describe the selector at {pc:04X}")
        reasons = [
            kind
            for kind, pattern in (
                ("register", r"(?:^|_)[ab][0-9a-f](?:_|$)"),
                ("sequence", r"_(?:into|via|then)_"),
                ("continuation", r"^(?:begin|repeat|resume)_"),
                ("long", r"^.{35}"),
            )
            if re.search(pattern, local)
        ]
        if reasons:
            flags[pc] = reasons
    files = list(index["files"])
    with (OUT / image / "naming.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "pc",
                "symbol",
                "module",
                "line",
                "screened",
                "renamed",
                "second_pass",
                "literal",
                "review",
                "hits",
                "workload",
                "incoming",
                "evidence",
                "contract",
                "review_flags",
            ]
        )
        for pc, name in sorted(names.items()):
            rec = records.get(pc) or index["blocks"][pc]
            file, line = index["loc"][pc]
            hits = rec["hits"]
            witness = (
                index["sessions"][int(max(hits, key=hits.get))]["name"] if hits else ""
            )
            writer.writerow(
                [
                    f"{pc:04X}",
                    name,
                    files[file],
                    line,
                    pc in screened,
                    pc in changed,
                    pc in expanded,
                    pc in pending,
                    rec["review"],
                    sum(hits.values()),
                    witness,
                    " ".join(f"{n:04X}" for n in rec["sources"]),
                    rec["evidence"],
                    rec.get("contract", ""),
                    " ".join(flags.get(pc, [])),
                ]
            )
    stats = {
        "screened": len(screened),
        "renamed": len(changed),
        "secondPass": len(expanded),
        "screenedRenamed": len(screened & changed),
        "literal": pending,
        "flagged": len(flags),
    }
    index["review"]["naming"] = stats
    print(image, "naming", {**stats, "literal": len(pending)})
