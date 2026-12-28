"""Cross-check assembled byte boundaries against independent retirement logs."""

import argparse
import csv
import json
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import groupby
from multiprocessing import get_context
from pathlib import Path

from . import (
    dictionary,
    firmware_words,
    p7_keys,
    p7_printer,
    reading_cases,
    recovery,
    token_tail,
    trainer_block,
    trainer_cassette,
    trainer_prefixes,
    trainer_record_end,
)
from .assembler import SIZE, audited_listing, bounded_starts, isa
from .completion import PROGRAMS, jumps, validate_message
from .firmware_search import (
    CORPUS,
    IMAGES,
    OUT,
    baseline,
    bounded,
    circuit,
    string_rewind,
    verify,
)
from .trainer_coverage import next_byte

# Sessions, starts, operands and table reads. New programs may add to these.
FLOOR = {
    "p7": (108, 7495, 3343, 2417),
    "trainer": (604, 6718, 4056, 3870),
}
COLORS = [
    "#d9dfe4",
    "#14568c",
    "#62afc9",
    "#b13f64",
    "#dc9134",
    "#b13f64",
    "#b13f64",
    "#b13f64",
]


class Map:
    def __init__(self, rom):
        self.rom = rom
        self.roles = bytearray(SIZE)
        self.witness = [{} for _ in range(SIZE)]
        self.hits = Counter()
        self.readers = defaultdict(set)
        self.edges = defaultdict(set)
        self.runs = []
        self.retired = {}
        self.flags = defaultdict(Counter)
        self.examples = {}
        self.access = defaultdict(set)

    def mark(self, pc, bit):
        self.roles[pc] |= bit
        self.witness[pc].setdefault(bit, len(self.runs) - 1)

    def add(self, run, events):
        self.runs.append(run["id"])
        self.retired[run["id"]] = run["retired"]
        total = 0
        for event, count in events.items():
            tag, pc, *rest = event
            if tag == "P":
                self.mark(pc, 1)
                self.hits[pc] += count
                total += count
                if isa()[self.rom[pc]]["size"] == 2:
                    self.mark(next_byte(pc, 1), 2)
            elif tag == "T":
                self.mark(rest[0], 4)
                self.readers[rest[0]].add(pc)
            elif tag == "F":
                writer, bit = rest
                self.flags[pc][writer, bit] += count
                self.examples.setdefault((pc, writer, bit), len(self.runs) - 1)
            elif tag in ("R", "W", "D"):
                self.access[pc].add((tag, *rest))
            elif tag == "E":
                self.edges[pc].add(rest[0])
        if total != run["retired"]:
            raise ValueError(run["id"] + " retirement mismatch")

    def summary(self):
        return [
            len(self.runs),
            *(sum(bool(v & b) for v in self.roles) for b in (1, 2, 4)),
            self.roles.count(0),
        ]


def conflict(kind, role):
    return ((role & 1 and kind not in ("instruction", "instruction+operand"))
            or (role & 2 and kind not in ("operand", "instruction+operand")))


def findings(kind, role):
    notes = []
    if role & 1 and kind not in ("instruction", "instruction+operand"):
        notes.append("executed " + kind)
    if role & 2 and kind not in ("operand", "instruction+operand"):
        notes.append("operand in " + kind)
    if role & (role - 1):
        notes.append("multiple roles")
    if kind == "instruction" and not role & 1:
        notes.append("read as data only" if role == 4 else "unexecuted instruction")
    if kind == "text" and not role & 4:
        notes.append("unread text")
    if not role:
        notes.append("unseen")
    return notes


def declarations(a, files):
    lines = {k: s.splitlines() for k, s in files.items()}
    for i in range(SIZE):
        row = a["rows"][a["lines"][str(i)] - 1]
        origin = row["via"][0] if row.get("via") else row
        path, n = origin["file"], origin["line"]
        stmt = lines[path][n - 1].strip()
        if str(i) in a["starts"]:
            kind = ("instruction+operand" if a["starts"].get(str(next_byte(i, -1))) == 2
                    else "instruction")
        elif a["starts"].get(str(next_byte(i, -1))) == 2:
            kind = "operand"
        elif stmt.startswith((".iskra", ".bosgi")):
            kind = "text"
        elif stmt.startswith(".hole"):
            kind = "hole"
        elif stmt.startswith(".byte") and "unclassified" in stmt:
            kind = "raw"
        else:
            kind = "data"
        yield path, n, stmt, kind


def report(image, m, mask, old, discoveries):
    a, files = recovery.assemble(image)
    names = recovery.source_names(a)
    refs = defaultdict(set)
    for ref in json.loads((recovery.OUT / image / "inventory.json").read_text())[
        "references"
    ]:
        refs[ref["target"]].add(ref["pc"])
    incoming = defaultdict(set)
    for pc, dests in m.edges.items():
        for dest in dests:
            incoming[dest].add(pc)
    # Include symbolic references in the reviewed source as well as decoder targets.
    sites = defaultdict(set)
    layout = list(declarations(a, files))
    for pc, (file, n, _, kind) in enumerate(layout):
        if kind != "operand":
            sites[file, n].add(pc)
    for symbol in a["defs"]:
        if symbol["type"] == "label":
            for loc in a["xref"].get(symbol["name"], []):
                refs[symbol["value"]].update(sites[loc["file"], loc["line"]])
    issues = {}
    bounded = set(map(int, bounded_starts(image))) if discoveries else set()
    rows = []
    for pc, (path, n, stmt, kind) in enumerate(layout):
        role = m.roles[pc]
        notes = findings(kind, role)
        if pc in bounded:
            if role & 1 or not kind.startswith("instruction"):
                raise ValueError(f"{image} stale bounded boundary at {pc:04X}")
            notes = ["bounded instruction"]
            if role & 4:
                notes.append("table in completed sessions")
            if role & 2:
                notes.append("operand in completed sessions")
        if conflict(kind, role):
            raise ValueError(f"{image} unexpected source conflict at {pc:04X}")
        if role and ("unclassified" in stmt or "possible offset" in stmt
                     or stmt.endswith(" ?")):
            raise ValueError(f"{image} stale source annotation at {pc:04X}")
        if not mask[pc] and role:
            raise ValueError(f"touched hole {pc:04X}")
        if role & 1 and 44 <= m.rom[pc] <= 46 and len(m.edges[pc]) == 1:
            targets = {next_byte(pc, 2), (pc & 0x3F00) | m.rom[next_byte(pc, 1)]}
            if targets - m.edges[pc]:
                notes.append("one successor")
        if notes:
            issues[pc] = notes
        rows.append(
            dict(
                address=f"{pc:04X}",
                byte=f"{m.rom[pc]:02X}" if mask[pc] else "",
                provenance=["hole", "retained", "reconstructed"][mask[pc]],
                file=path,
                line=n,
                label=names.get(pc, ""),
                source=stmt,
                kind=kind,
                role=role,
                baseline=old[pc],
                retired=m.hits[pc],
                witness={b: m.runs[j] for b, j in m.witness[pc].items()},
                static=sorted(refs.get(pc, [])),
                incoming=sorted(incoming.get(pc, [])),
                outgoing=sorted(m.edges.get(pc, [])),
                readers=sorted(m.readers.get(pc, [])),
                findings=notes,
            )
        )
    if discoveries:
        check_promotions(image, m)
    root = OUT / image
    root.mkdir(exist_ok=True, parents=True)
    with (root / "bytes.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    recovery.save(root / "bytes.json", rows)
    summary = m.summary()
    lines = [
        f"# {image} ROM audit",
        "",
        f"{summary[0]} runs, {summary[1]} starts, {summary[2]} operands, {summary[3]} table reads, {summary[4]} unseen bytes.",
        "",
        "Blue marks executed instructions, cyan operands, amber table reads, red overlaps and grey unseen bytes.",
        "",
        "![64 pages of 256 bytes](map.svg)",
        "",
        "## Remaining ranges and next experiments",
        "",
    ]
    for unseen, group in groupby(range(SIZE), lambda i: not m.roles[i]):
        if not unseen:
            continue
        region = list(group)
        lo, hi = region[0], region[-1]
        targets = [(i, x) for i in region for x in sorted(refs.get(i, []))]
        if targets:
            dest, src = targets[0]
            idea = f"Trace the transfer from {src:04X} to {dest:04X} and vary its selector or predicate."
        elif not mask[lo]:
            idea = "Recover the missing physical ROM bytes before execution."
        else:
            nearest = min(m.hits, key=lambda pc: abs(pc - lo))
            run = m.runs[m.witness[nearest][1]]
            idea = f"Vary {run} around {nearest:04X} and watch for control transfers or table reads into this range."
        lines.append(f"- {lo:04X}–{hi:04X} · {rows[lo]['kind']} · {idea}")
    (root / "report.md").write_text("\n".join(lines) + "\n")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 64" shape-rendering="crispEdges">'
    ]
    for i, v in enumerate(m.roles):
        svg.append(
            f'<rect x="{i % 256}" y="{i // 256}" width="1" height="1" fill="{COLORS[v]}"/>'
        )
    (root / "map.svg").write_text("".join(svg) + "</svg>")
    print(
        image,
        summary,
        Counter(n for notes in issues.values() for n in notes),
        flush=True,
    )
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    paths = list(files)
    source = [
        [paths.index(r["file"]), r["line"], r["source"], r["label"]] for r in rows
    ]
    return dict(
        image=image,
        revision=revision,
        paths=paths,
        source=source,
        static={k: sorted(v) for k, v in refs.items() if v},
        rom=m.rom.hex(),
        mask="".join(map(str, mask)),
        baseline="".join(map(str, old)),
        roles="".join(map(str, m.roles)),
        runs=m.runs,
        **(
            {"dictionary": dictionary.report(discoveries, m.retired)}
            if image == "trainer"
            else {}
        ),
        discoveries=discoveries,
        witness=m.witness,
        hits=m.hits,
        edges={k: sorted(v) for k, v in m.edges.items()},
        readers={k: sorted(v) for k, v in m.readers.items()},
        issues=issues,
    )


def check_promotions(image, m):
    widths = json.loads(Path("firmware/audit-boundaries.json").read_text())[image]
    for addr, width in widths.items():
        pc = int(addr, 16)
        if not m.roles[pc] & 1 or isa()[m.rom[pc]]["size"] != width:
            raise ValueError(f"{image} missing retirement at {addr}")
    # These boundaries were in the stock listings before the small
    # arguments reached them. Keep their original boundary hashes.
    first, second, base = (0x3B2F, 0x3B34, 0x3B36) if image == "p7" else (0x79, 0x7E, 0x80)
    if (m.edges[first] != {first + 2, base + 1}
            or m.edges[second] != {base, base + 7}
            or any(not m.roles[base + n] & 1 for n in (0, 1, 3, 4, 6))):
        raise ValueError(f"{image} lost the SH or TH selector replacement")
    if image == "p7":
        if m.roles[0x37C9] != 6 or 0x37BA not in m.readers[0x37C9]:
            raise ValueError("lost operand and dispatch overlap at 37C9")
    elif m.roles[0x808] != 3 or m.edges[0x949] != {0x808} or m.access[0x808] != {("R", 34, 255)}:
        raise ValueError("lost alternate entry through the operand of 0807")
    elif (m.roles[0x950:0x952] != bytes([3, 2]) or m.edges[0x902] != {0x904, 0x950}
          or m.edges[0x952] != {0x922} or m.edges[0x8E7] != {0x8E9, 0x8EF}):
        raise ValueError("lost integer conversion or range error path")
    elif m.edges[0x926] != {0x928, 0x92B} or m.edges[0x928] != {0x8E6}:
        raise ValueError("lost double precision count error")
    elif m.edges[0x916] != {0x909, 0x918} or m.edges[0x90C] != {0x90E, 0x911}:
        raise ValueError("lost rounding or truncation path")
    elif 0x3584 not in m.edges[0x3572] or 0x3572 not in m.readers[0x357B]:
        raise ValueError("lost quoted field dispatch")
    elif m.edges[0x94F] != {0x922} or m.edges[0x807] - {0x809, 0x842}:
        raise ValueError("trainer overlap changed")
    if image == "trainer":
        if (m.roles[0x1680:0x1686] != bytes([5, 5, 6, 5, 6, 4])
                or 0x00B0 not in m.edges[0x1681] or 0 not in m.edges[0x1683]
                or any(0x16C6 not in m.readers[slot] for slot in
                       [0x1600, 0x163B, 0x163C, 0x163E, *range(0x1680, 0x1686)])):
            raise ValueError("lost startup instructions or grammar reads")
        for pc, slots in (
            (0x1D20, (0x1D80, 0x1D81)),
            (0x1F34, (*range(0x1F65, 0x1F6E), 0x1FFE, 0x1FFF)),
        ):
            for slot in slots:
                if pc not in m.readers[slot]:
                    raise ValueError(f"lost grammar read of {slot:04X} at {pc:04X}")
        for pc, slot, role, dest in [
            (0x164C, 0x165C, 5, 0x1680),
            (0x164C, 0x165F, 5, 0x163B),
            (0x0F54, 0x0F5A, 4, 0x0F07),
            (0x342A, 0x342E, 4, 0x3415),
            (0x3816, 0x3816, 5, 0x3830),
            (0x397A, 0x398A, 5, 0x3824),
            (0x07D8, 0x07E6, 6, 0x0702),
            (0x07D8, 0x07E8, 5, 0x0730),
            (0x3504, 0x3511, 6, 0x351A),
            (0x3504, 0x3513, 6, 0x354E),
            (0x399D, 0x39A7, 4, 0x3935),
            (0x399D, 0x39A8, 4, 0x3951),
            (0x399D, 0x39AA, 4, 0x395B),
            (0x399D, 0x39AE, 4, 0x395B),
        ]:
            if m.roles[slot] != role or pc not in m.readers[slot] or dest not in m.edges[pc]:
                raise ValueError(f"lost shared dispatch offset at {slot:04X}")
        for pc in (0x2101, 0x2312, 0x2382, 0x3951):
            if m.roles[pc] != 3:
                raise ValueError(f"lost execution inside an operand at {pc:04X}")
        for slot, role in [(0x3980, 4), (0x3999, 5), (0x39B0, 4), (0x39FA, 5), (0x39FC, 6)]:
            if m.roles[slot] != role or 0x3957 not in m.readers[slot]:
                raise ValueError(f"lost out-of-range priority at {slot:04X}")
        # Keep the original table roles as well as each alternate instruction.
        if (m.roles[0x3935:0x3937] != bytes([5, 6])
                or m.roles[0x2304:0x2312] != bytes([5, 5, 5, 5, 6] + [5, 6] * 4 + [5])
                or m.edges[0x3935] != {0x2304} or m.edges[0x2311] != {0x2382}
                or not {0x230D, 0x230F} <= m.edges[0x2126]):
            raise ValueError("lost traversal of the priorities and DIMENSION columns")
        expected = {base + code for base in (0xE00, 0xE80) for code in range(107)}
        actual = {slot for slot, sites in m.readers.items() if 0xE6C in sites}
        if actual != expected:
            raise ValueError(f"matrix contacts changed at {sorted(actual ^ expected)}")
        for name, example in reading_cases.TRAINER.items():
            for raw, replacement in example.get("substitute", {}).items():
                if m.rom[0xE00 + int(raw, 16)] != m.rom[0xE00 + int(replacement, 16)]:
                    raise ValueError(f"{name} changes the translated key")
        if m.edges[0x35CE] != {0x35D0, 0x3553}:
            raise ValueError("lost the selector-count mismatch in scan-arity")


def audit(image, pool, discoveries):
    rom, mask = recovery.baseline(image)
    m = Map(rom)
    for run, events in baseline(image, pool, reader=True):
        m.add(run, events)
    if any(new < old for new, old in zip(m.summary(), FLOOR[image])):
        raise ValueError(f"{image} lost baseline coverage {m.summary()}")
    old = m.roles.copy()
    expected = (
        json.loads((recovery.OUT / "p7.json").read_text())["roles"]
        if image == "p7"
        else json.loads(Path("build/trainer-coverage/coverage.json").read_text())[
            "roles"
        ]["all"]
    )
    if "".join(map(str, old)) != expected:
        raise ValueError("baseline role map changed")
    for run, events, digest in bounded(pool, partial(verify, reader=True), discoveries):
        if digest != run["sha256"] or run["image"] != image or run["id"] in m.runs:
            raise ValueError(run["id"])
        if run["id"] == dictionary.CONTROL["id"] and (
            not events["E", 0x1F59, 0x1F5B] or events["P", 0x15B6]
        ):
            raise ValueError("disconnected TAPE control changed")
        if run["id"] == "trap-1" or run["id"] in PROGRAMS:
            validate_message(run["id"], events)
        if run["id"] in token_tail.RUNS:
            token_tail.validate(run["id"], events)
        m.add(run, events)
    result = report(image, m, mask, old, discoveries)
    if image == "trainer" and any("p12" in item for item in discoveries):
        result["p12Blocks"] = trainer_block.blocks()
        result["p12Ends"] = trainer_record_end.CASES
        result["p12Resumes"] = {
            name: case["keys"] for name, case in reading_cases.TRAINER.items()
            if case.get("p12", {}).get("loadFrom") in trainer_block.PENDING
        }
    audited_listing(result, OUT / image)
    for pc, hits in m.hits.items():
        if 44 <= rom[pc] <= 46:
            if sum(m.flags[pc].values()) != hits:
                raise ValueError(f"{image} missing flag history at {pc:04X}")
            for _writer, bit in m.flags[pc]:
                taken = bit == (rom[pc] != 44)
                target = (pc & 0x3F00) | rom[next_byte(pc, 1)] if taken else next_byte(pc, 2)
                if target not in m.edges[pc]:
                    raise ValueError(f"{image} branch outcome at {pc:04X}")
    recovery.save(OUT / image / "effects.json", {
        "runs": m.runs,
        "flags": {pc: [[w, b, n, m.examples[pc, w, b]]
                       for (w, b), n in sorted(rows.items())]
                  for pc, rows in m.flags.items()},
        "access": {pc: sorted(rows) for pc, rows in m.access.items()},
    })
    return result


def record_path(run):
    """Keep the audit recording separate from the historical catalog."""
    from .firmware_search import profile
    from .journeys import pack

    image = run["image"]
    name = run["id"].removeprefix("p7-")
    trace = OUT / image / (name + ".trace")
    fresh, events = profile(run, trace)
    if not events or fresh != run:
        raise ValueError("changed audit recording")
    rows, keys = trainer_prefixes.read_trace(trace, run["retired"], run["contacts"])
    meta = pack(image, name, run["id"], rows, keys)
    # A trace can reach hundreds of megabytes. One that fails a check stays.
    trace.unlink()
    if image == "trainer" and name in reading_cases.TRAINER:
        meta["example"] = reading_cases.TRAINER[name]
        origin = run.get("p12", {}).get("loadFrom")
        if origin in trainer_block.PENDING:
            meta["example"] = dict(meta["example"], pendingSource=trainer_block.PENDING[origin])
    if run["id"] in p7_printer.EXAMPLES:
        meta["example"] = p7_printer.EXAMPLES[run["id"]]
    if run["id"] in p7_keys.EXAMPLES:
        meta["example"] = p7_keys.example(run["id"])
    if run["id"] in reading_cases.P7_LINES:
        meta["example"] = reading_cases.P7_LINES[run["id"]]
    return dict(meta, auditSteps=len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    corpus = (
        {i: [] for i in IMAGES} if args.baseline else json.loads(CORPUS.read_text())
    )
    if not args.baseline and (
        "trap-1" not in {r["id"] for r in corpus["p7"]} or not corpus["trainer"]
    ):
        raise ValueError("incomplete audit corpus")
    if not args.baseline:
        recorded = {r["id"]: r for image in IMAGES for r in corpus[image]}
        for run in [
            *trainer_cassette.RUNS,
            *trainer_block.controls(),
            *token_tail.RUNS.values(),
            *reading_cases.runs("trainer"),
            *reading_cases.runs("p7"),
            *jumps(),
            string_rewind(),
            *firmware_words.runs("p7"),
            *firmware_words.runs("trainer"),
        ]:
            if not run.items() <= recorded.get(run["id"], {}).items():
                raise ValueError(f"missing or changed contacts for {run['id']}")
    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(args.jobs, mp_context=get_context("spawn")) as pool:
        for image in IMAGES:
            result = audit(image, pool, corpus[image])
            if not args.baseline:
                cases = [string_rewind()] if image == "p7" else []
                cases.extend(reading_cases.runs(image))
                # Preserve input order even if long traces finish last.
                recordings = list(pool.map(record_path, (recorded[r["id"]] for r in cases)))
                if image == "trainer":
                    extra = list(pool.map(trainer_prefixes.pack_prefix, trainer_prefixes.examples()))
                    # Index the separate evidence in DAC without adding
                    # sessions, hits, role bits or edges to the audit.
                    result["prefixes"] = [
                        dict(name=meta["name"], **meta["prefix"]) for meta in extra
                    ]
                    recordings.extend(extra)
                recovery.save(OUT / image / "recordings.json", recordings)
            recovery.save(OUT / (image + ".json"), result)
            from .evidence import stamp
            stamp(OUT / (image + ".json"), "firmware-audit" if args.baseline else "firmware-audit-verify", vars(args))


if __name__ == "__main__":
    main()
