"""Combine independent cold-start witnesses and checked access exclusions."""

import argparse
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_block as block
from . import trainer_context as context
from . import trainer_explore as explore
from . import trainer_keyboard_routes as keyboard
from . import trainer_reach as reach
from . import trainer_rom as tr
from . import trainer_routes as routes
from .trainer_rom import OUT, SIZE, digest, load, require, rom, save


def profile(run):
    device = "keyboard"
    if "p12" in run:
        device = "P12"
    elif "emptyTape" in run or run.get("disconnected"):
        device = "cassette" if run.get("emptyTape") else "cassette disconnected"
    elif "daro" in run:
        device = "printer timing"
    elif run.get("printerDisconnected"):
        device = "printer disconnected"
    return f"{run['ramKiB']} KiB {device}"


def profiles(a):
    masks = defaultdict(lambda: bytearray(SIZE))
    counts = Counter()
    runs = tr.deck()
    require(len(runs) == sum(not b for _, _, b in a["sessions"]), "different workload")
    complete = bytearray(SIZE)
    for i, run in enumerate(runs):
        name, n, bounded = a["sessions"][i]
        require(name == run["id"] and not bounded, "session order changed")
        group = profile(run)
        counts[group] += 1
        mask = masks[group]
        raw = gzip.decompress((OUT / "sessions" / f"{i}.gz").read_bytes())
        retired = 0
        for line in raw.splitlines():
            if line[0] >= 97:
                continue
            t, _, addr, _, hits, *_ = line.split()
            mask[int(addr)] |= tr.BITS[t.decode()]
            if t == b"O":
                retired += int(hits)
        require(n == retired, name)
    result = {}
    for group, mask in sorted(masks.items()):
        for i, v in enumerate(mask):
            complete[i] |= v
        result[group] = {
            "sessions": counts[group],
            "completed": SIZE - mask.count(0),
            "roles": mask.hex(),
        }
    require(list(complete) == a["roles"], "profiles disagree with completed audit")
    # No tape is attached in either group. Keep the explicitly disconnected
    # cassette workload visible as a subset of the stock keyboard profile.
    stock = result["4 KiB keyboard"]
    other = result["4 KiB cassette disconnected"]
    combined = bytes(
        x | y
        for x, y in zip(
            bytes.fromhex(stock["roles"]), bytes.fromhex(other["roles"]), strict=True
        )
    )
    stock.update(
        roles=combined.hex(),
        completed=SIZE - combined.count(0),
        sessions=stock["sessions"] + other["sessions"],
    )
    return result


def peripherals():
    """Exercise additional real configurations without mounting fabricated RAM."""
    runs = {r["id"]: r for r in tr.deck()}
    tr.trainer.prepare()
    explore.circuit_library.FOLDER.mkdir(exist_ok=True, parents=True)
    records = []
    for kib in explore.RAM:
        for name in (
            "catalog-product",
            "word-pause",
            "reset-rerun",
            "echo-before-busy",
            "printer-offline",
            "p12-offset-empty",
            "dictionary-disconnected",
        ):
            run = {**runs[name], "ramKiB": kib}
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "events"
                fresh, events = tr.search.profile(run, rom_events=path)
                require(events is not None, (name, kib))
                reads, _, _ = tr.observe(path.read_bytes(), rom())
                require(reads == tr.inferred(events), (name, kib))
            result = {"sha256": None}
            if kib in (4, 8):
                result = explore.circuit_library.replay(
                    run, True, fresh["retired"], rom_image=rom() + bytes([1]) * SIZE
                )
                require(result["matched"], result)
            mask = bytearray(SIZE)
            for tag, _, addr in reads:
                mask[addr] |= tr.BITS[tag]
            records.append(
                {
                    "id": name,
                    "profile": profile(run),
                    "retired": fresh["retired"],
                    "roles": mask.hex(),
                    "circuitSha256": result["sha256"],
                }
            )
        print("Verified configurations", kib, flush=True)
    save(
        "configurations.json", {"audit": digest(OUT / "audit.json"), "records": records}
    )


def classify(complete, bounded, may):
    require(len(complete) == len(bounded) == len(may) == SIZE, "incomplete partition")
    categories = []
    for i, (c, b, r) in enumerate(zip(complete, bounded, may)):
        require(not (c | b) & ~r, ("proof contradicts read", i))
        categories.append(
            "completed" if c else "bounded" if b else "excluded" if not r else "open"
        )
    return categories


def obligations(rows, may, proof):
    """Report surviving access routes, including readers outside the observed graph."""
    image = rom()
    p7 = json.loads((tr.AUDIT / "p7.json").read_bytes())
    old = bytes.fromhex(p7["rom"])
    routes = defaultdict(set)
    sources = defaultdict(set)
    for pc, bank, acc, f in proof["states"]:
        values = int(acc, 16)
        if image[pc] in (0x26, 0x30, 0x38):
            for x in reach.bits(values):
                slot = (pc & ~255) | x if image[pc] == 0x26 else tr.next_byte(pc, x + 2)
                routes[slot].add((pc, x))
        for dest, _, _, _ in reach.transitions(
            image, pc, bank, values, f, bytearray(SIZE)
        ):
            sources[dest].add(pc)
    entries = {}
    for row in rows:
        i = row["address"]
        if row["completed"] or row["bounded"]:
            continue
        label = (
            "division"
            if row["selector"]
            else "slot"
            if "slot" in row
            else "TABLE RET"
            if "pair" in row
            else "raw $38"
            if image[i] == 56
            else "other"
        )
        # A short matching sequence is an analogy only. Ignore missing P7 bytes.
        sample = bytes(image[tr.next_byte(i, k)] for k in range(5))
        matches = []
        pos = old.find(sample)
        while pos >= 0:
            if pos % 256 <= 251 and "0" not in p7["mask"][pos : pos + 5]:
                matches.append([pos, p7["roles"][pos : pos + 5]])
            pos = old.find(sample, pos + 1)
        entries[i] = {
            "group": label,
            "may": may[i],
            "readers": sorted(routes[i]),
            "incoming": sorted(sources[i]),
            "p7": matches,
            "operandOf": tr.next_byte(i, -1) if may[i] & 2 else None,
        }
    return entries


def media(a, may):
    data = load("media.json")
    require(data["audit"] == digest(OUT / "audit.json"), "stale media observations")
    expected = json.loads(Path("firmware/trainer-media-witnesses.json").read_bytes())
    complete = bytearray(a["roles"])
    bounded = bytearray(a["bounded"])
    witnesses = {}
    for entry in data["records"]:
        i = entry["address"]
        run = entry["run"]
        status = entry["status"]
        require(
            expected.pop(f"{i:04X}")
            == [status, entry["step"], run.get("retired"), entry["trace"]],
            i,
        )
        medium = block.input_block(run)
        require(
            hashlib.sha256(medium).hexdigest() == entry["medium"]
            and tr.next_byte(0xF54, 2 + medium[41]) == i,
            i,
        )
        require(not complete[i] and not bounded[i] and may[i] & 4, i)
        if status == "matched":
            mask = bytes.fromhex(entry["roles"])
            require(
                len(mask) == SIZE
                and mask[i] & 4
                and all(not bits & ~allow for bits, allow in zip(mask, may)),
                i,
            )
            complete[i] |= 4
        else:
            require(status == "bounded", status)
            bounded[i] |= 4
        witnesses[i] = {k: v for k, v in entry.items() if k != "roles"}
    require(not expected, "missing cassette witnesses")
    return complete, bounded, witnesses


def verified_roles(a):
    return bytes(x & y for x, y in zip(reach.verify(a), context.verify(), strict=True))


def close():
    a = load("audit.json")
    require(load("verified.json") == tr.evidence(), "unverified audit")
    may = verified_roles(a)
    proof = {"states": context.entries()}
    rows = load("inventory.json")
    groups = profiles(a)
    config = load("configurations.json")
    require(config["audit"] == digest(OUT / "audit.json"), "stale configurations")
    extended = {}
    for r in config["records"]:
        key = r["profile"]
        mask = extended.setdefault(key, bytearray(SIZE))
        trial = bytes.fromhex(r["roles"])
        require(len(trial) == SIZE, key)
        for i, v in enumerate(trial):
            require(not v & ~may[i], (key, i))
            mask[i] |= v
    completed, bounded, witnesses = media(a, may)
    edits = routes.checked(may, completed, bounded)
    keys = keyboard.checked(may, completed, bounded)
    categories = classify(completed, bounded, may)
    injected = bytearray.fromhex(groups["4 KiB P12"]["roles"])
    bounded_media = bytearray(SIZE)
    for record in load("media.json")["records"]:
        if record["status"] == "matched":
            for j, mask in enumerate(bytes.fromhex(record["roles"])):
                require(not mask or completed[j], ("review additional cassette hit", j))
                injected[j] |= mask
    for i in witnesses.keys() | edits.keys():
        injected[i] |= completed[i]
        bounded_media[i] = bounded[i]
    groups["4 KiB P12"]["coverage"] = Counter(classify(injected, bounded_media, may))
    counts = Counter(categories)
    require(sum(counts.values()) == SIZE, "partition")
    for group, v in groups.items():
        if group == "4 KiB P12":
            v["roles"] = injected.hex()
            v["completed"] = v["coverage"]["completed"]
            v["sessions"] += sum(x["status"] == "matched" for x in witnesses.values())
            v["sessions"] += len(
                {
                    (h["medium"], h["key"])
                    for rows_for_byte in edits.values()
                    for h in rows_for_byte
                    if h["retired"]
                }
            )
            continue
        subset = bytearray.fromhex(v["roles"])
        extra = bytearray(SIZE)
        if group == "4 KiB keyboard":
            extra[:] = a["bounded"]
            for i in keys:
                subset[i] |= completed[i]
                extra[i] |= bounded[i]
            v["roles"] = subset.hex()
            v["completed"] = SIZE - subset.count(0)
            v["sessions"] += len({r["id"] for r in keys.values() if r["retired"]})
        v["coverage"] = Counter(classify(subset, extra, may))
    summary = {
        "audit": digest(OUT / "audit.json"),
        "proof": digest(OUT / "proof.json"),
        "rom": a["rom"],
        "counts": counts,
        "media": witnesses,
        "edited": edits,
        "keyboard": keys,
        "context": digest(OUT / "context.json"),
        "configurations": digest(OUT / "configurations.json"),
        "profiles": groups,
        "extendedChecks": {k: SIZE - m.count(0) for k, m in extended.items()},
        "categories": categories,
        "obligations": obligations(rows, may, proof),
    }
    save("closure.json", summary)
    lines = [
        "# Trainer access evidence",
        "",
        f"Image `{a['rom']}`",
        "",
        "| Profile | Completed | Bounded only | Excluded | Open |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, c in [
        ("All reviewed sessions", counts),
        *((k, v["coverage"]) for k, v in groups.items()),
    ]:
        lines.append(
            f"| {name} | {c['completed']} | {c['bounded']} | {c['excluded']} | {c['open']} |"
        )
    lines += [
        "",
        "The extended configuration checks are separate from the published workload.",
        "All exclusions apply to the functional model under the joint constraints of proof.json and context.json.",
        "",
        "| Address | Evidence | Possible roles | Group |",
        "|---|---|---|---|",
    ]
    for i, row in summary["obligations"].items():
        roles = " ".join(t for t, b in tr.BITS.items() if row["may"] & b)
        lines.append(
            f"| ${i:04X} | {categories[i]} | {roles or 'none'} | {row['group']} |"
        )
    (OUT / "closure.md").write_text("\n".join(lines) + "\n")
    print(counts, "stock", groups["4 KiB keyboard"]["coverage"])


def export(path):
    a = load("audit.json")
    summary = load("closure.json")
    may = verified_roles(a)
    completed, bounded, witnesses = media(a, may)
    edits = routes.checked(may, completed, bounded)
    keys = keyboard.checked(may, completed, bounded)
    require(
        summary["proof"] == digest(OUT / "proof.json")
        and summary["context"] == digest(OUT / "context.json")
        and summary["edited"] == {str(i): items for i, items in edits.items()}
        and summary["keyboard"] == {str(i): item for i, item in keys.items()}
        and summary["counts"] == Counter(summary["categories"])
        and summary["audit"] == digest(OUT / "audit.json")
        and summary["categories"] == classify(completed, bounded, may)
        and summary["configurations"] == digest(OUT / "configurations.json"),
        "stale closure",
    )
    tr.report(a)
    tr.export(a, path)
    data = load("trainer-evidence.json")
    data["proof"] = summary["proof"]
    data["context"] = summary["context"]
    data["counts"] = summary["counts"]
    b = json.loads(path.read_bytes())
    for witness in witnesses.values():
        src = witness["run"]["p12"]["loadFrom"]
        require(bytes.fromhex(b["p12Blocks"][src]["hex"]) == block.record(src), src)
    data["profiles"] = {k: v["coverage"] for k, v in summary["profiles"].items()}
    for key, r in data["extra"].items():
        i = int(key)
        r["may"] = may[i]
        if i in witnesses:
            r["media"] = witnesses[i]
            r["tier"] = "media" if completed[i] else "media-bounded"
        if i in edits:
            r["routes"] = edits[i]
            r["tier"] = "edited" if completed[i] else "edited-bounded"
            for h in edits[i]:
                src = "p12-record-" + h["source"]
                require(
                    bytes.fromhex(b["p12Blocks"][src]["hex"]) == block.record(src), src
                )
        if i in keys:
            r["keyboard"] = keys[i]
            r["tier"] = "keyboard" if completed[i] else "keyboard-bounded"
        if not may[i]:
            r["tier"] = "excluded"
    save("trainer-evidence.json", data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("peripherals", "close", "export"))
    p.add_argument("--map", type=Path, default=Path("build/browser/roles-trainer.json"))
    args = p.parse_args()
    if args.action == "peripherals":
        peripherals()
    elif args.action == "export":
        export(args.map)
    else:
        close()
