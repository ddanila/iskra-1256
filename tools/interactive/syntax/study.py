"""Reproduce the readability experiment with the same CPU and input oracles."""

import csv
import json
from dataclasses import replace
from statistics import mean

from ...console import display
from ...fast.common import interactive
from ...fast.mandelbrot import grid
from ...fast.minimal import DIALECTS, Parser, require
from ...fast.projects import build as link
from ...fast.runtime import execute
from .. import corpus
from ..console_rom import RAM, TOKENS, build
from ..controls import images
from ..examples import EXAMPLES, program
from ..profile import OUT, run
from ..release import replay
from ..session import keys, native
from ..workloads import kernels
from .machine import contacts, dictionary, image, session
from .metrics import metrics, overlay, ratings, shifts
from .samples import EXTRA, SAMPLES, source

ROOT = OUT / "syntax"


def edit_script():
    return (
        bytes(contacts(source("sum", "minimal")))
        + bytes(keys("<LIST><RUN>"))
        + bytes(contacts("4 for index = 1 to 30"))
        + bytes(keys("<RUN>"))
    )


def edit():
    stream = edit_script()
    out, _, stats, events = session(stream)
    require(out.endswith("210\r\n465\r\n"), out)
    return dict(
        contacts=len(stream),
        ticks=stats["ticks"],
        display=out,
        editTicks=events["K"][-1][1]
        - events["K"][-len(list(contacts("4 for index = 1 to 30"))) - 1][1],
        circuitSteps=replay(image(), stream),
    )


def translated(rom, stream):
    data, mask, names = rom
    stats, ram, ev = run(
        (data, mask, dict(names, DONE=names["DISPATCH"])),
        bytes(4096),
        "demo",
        stream + bytes([77]),
    )
    require(ram[RAM["valid"]] and not ram[RAM["err"]], str(ev["D"][:24]))
    start = ev["K"][-1][1]
    lookup = {
        names[label] // 256
        for label in ("INTERN", "ADDRESS", "SLOTKEY", "SLOTKEY1")
        if label in names
    }
    return ram, dict(
        lookupTicks=sum(t for pc, _, t in ev["P"] if pc // 256 in lookup),
        entryTicks=start - ev["K"][0][1],
        translationTicks=stats["ticks"] - start,
        codeBytes=(ram[RAM["work"]] - 2) * 256 + ram[RAM["state"]],
        sourceBytes=sum(ram[RAM[f"end{i}"]] for i in range(4)),
        stackDepth=stats["depth"],
    )


def example(rom, stream, listing, k, common=None):
    inp = bytes(keys(EXAMPLES[k][2])) if k in EXAMPLES else b""
    expected = EXAMPLES[k][3] if k in EXAMPLES else {"locals": "14", "nested": "30"}[k]
    _, _, names = rom
    before, _, _ = run(
        (*rom[:2], dict(names, DONE=names["DISPATCH"])),
        bytes(4096),
        "demo",
        stream + bytes([77]),
    )
    stats, mem, ev = run(
        (*rom[:2], dict(names, DONE=names["VM_HALT"])),
        bytes(4096),
        "demo",
        stream + bytes([77]) + inp,
    )
    crt = bytes(x for x, _ in ev["D"])
    if k == "mandelbrot":
        require(mem[1536:2048] == grid(), k)
    else:
        require(display(crt).strip().replace("\r", "") == expected, (k, display(crt)))
    project = link(
        dict(entry="main.fast", files={"main.fast": common}, args=[], strict=False)
        if common
        else native(listing)
    )
    fast, _, text = execute(
        project["bytes"],
        project["kind"],
        bytes(4096),
        0,
        project["debug"]["done"],
        contacts=list(inp),
    )
    require(crt == text, k + " native output")
    repeat = bytes([77]) + inp
    _, _, events = run(rom, bytes(4096), "demo", stream + repeat * 2 + bytes([36]))
    times = [t for _, t, _ in events["K"]]
    return dict(
        sessionTicks=times[len(stream) + len(repeat)],
        cachedTicks=times[-1] - times[len(stream) + len(repeat)],
        execution=stats["ticks"] - before["ticks"],
        instructions=stats["instructions"] - before["instructions"],
        native=fast["ticks"],
        nativeInstructions=fast["instructions"],
    )


def bindings(key):
    return dict(s.split(":") for s in SAMPLES[key][0].split())


def adapted(kernel, p):
    names = bindings(kernel.name)

    def remap(field):
        if not field or field.startswith("A[]"):
            return field
        letters, tail = field.split(" ", 1)
        return "".join(p.slots[names[c]] for c in letters) + " " + tail

    body = ";".join(row.split(" ", 1)[1] for row in p.compact().splitlines())
    return replace(
        kernel, body=body, inputs=remap(kernel.inputs), outputs=remap(kernel.outputs)
    )


def compare_kernel(kernel, p, ram, vm, baseline):
    results = {}
    for key, row in corpus.cases(adapted(kernel, p), None, vm, translated=ram):
        old = baseline[key]
        for engine in ("p7", "resident", "native"):
            for field in ("ticks", "instructions"):
                require(
                    old[engine][field] == row[engine][field],
                    (key, engine, field, old[engine][field], row[engine][field]),
                )
        require(row["resident"]["codeBytes"] == old["resident"]["codeBytes"], key)
        results[key] = {
            e: {field: row[e][field] for field in ("ticks", "instructions")}
            for e in corpus.ENGINES
        }
        results[key]["lineChecks"] = row["resident"]["lineChecks"]
    return results


def study():
    ks = {k.name: k for k in kernels()}
    baseline = corpus.collect()
    corpus.compare(baseline, corpus.BASELINE)
    for name, row in baseline.items():
        require(
            not any(row["change"].values())
            and not any(row["instructionDelta"].values())
            and not row["codeDelta"],
            f"{name} baseline changed, review before comparing",
        )
    rows = []
    require(set(SAMPLES) == set(ks) | set(EXAMPLES), "missing sample")
    base = build()[1]
    guest = image()[1]
    _, vm = images()
    _, namedvm = images(image())
    for k in SAMPLES | EXTRA:
        group = {}
        control = (
            program(ks[k].body if k in ks else EXAMPLES[k][1]) if k in SAMPLES else None
        )
        if control:
            _, stats = translated(base, bytes(keys(control)))
            group["control"] = dict(
                stats,
                contacts=len(list(keys(control))),
                modifiers=shifts(list(keys(control))),
            )
            if k not in ks:
                group["control"].update(example(base, bytes(keys(control)), control, k))
        for d in DIALECTS:
            text = source(k, d)
            p = Parser(d).parse(text)
            listing = p.compact()
            if control:
                # Match original letter allocation for an independent token-level check.
                pinned = replace(p, slots={v: c for c, v in bindings(k).items()})
                require(
                    bytes(keys(pinned.compact())) == bytes(keys(control)),
                    (d, k, "lowering"),
                )
            direct = d == "minimal" and k not in EXTRA
            rom = guest if direct else base
            stream = bytes(contacts(text)) if direct else bytes(keys(listing))
            ram, stats = translated(rom, stream)
            if control:
                require(stats["codeBytes"] == group["control"]["codeBytes"], k)
            if direct:
                # Replay LIST as well as RUN. Its output and stack depth are
                # independent of the draft formatting used by the host.
                listing_text, _, ls, _ = session(stream + bytes([38]))
                require(
                    len(listing_text.splitlines()) == len(p.statements), k + " listing"
                )
                stats.update(
                    dictionaryBytes=255 - ram[127],
                    freeBytes=1020 - stats["sourceBytes"] - (255 - ram[127]),
                    guestListing=listing_text,
                    listingWidth=max(map(len, listing_text.splitlines())),
                    listingDepth=ls["depth"],
                )
                packed, _ = translated(base, bytes(keys(listing)))
                require(ram[512:1536] == packed[512:1536], k + " keyboard bytecode")
            if k in ks:
                stats["cases"] = compare_kernel(
                    ks[k], p, ram, namedvm if direct else vm, baseline
                )
            else:
                measured = example(
                    rom, stream, listing, k, text if d == "minimal" else None
                )
                if d == "minimal":
                    data = interactive(text, TOKENS, strict=False)
                    assisted = bytes(data["contacts"])
                    actual, cost = translated(guest, assisted)
                    # Static parameters may appear after locals in the lowered body.
                    slots = {
                        data["names"][alias]: slot
                        for slot, alias in dictionary(actual).items()
                    }
                    reference, _ = translated(
                        base, bytes(keys(replace(p, slots=slots).compact()))
                    )
                    require(
                        actual[512:1536] == reference[512:1536],
                        k + " assisted bytecode",
                    )
                    stats.update(
                        assistedEntryTicks=cost["entryTicks"],
                        assistedContacts=len(assisted),
                    )
                if control:
                    for metric, v in measured.items():
                        if metric == "sessionTicks" or (
                            d == "minimal" and metric.startswith("native")
                        ):
                            continue
                        require(
                            group["control"][metric] == v,
                            (k, d, metric, v, group["control"][metric]),
                        )
                stats.update(measured)
            group[d] = dict(
                stats,
                **(metrics(text, p, d) if control else {}),
                text=text,
                compact=listing,
                slots=p.slots,
                origins={s.number: s.line for s in p.statements},
                direct=direct,
            )
        rows.append((k, group))
    return dict(rows)


def collect():
    rows = study()
    meta = dict(
        rom=sum(map(bool, image()[1][1])),
        originalRom=sum(map(bool, build()[1][1])),
        sourceCapacity=1020,
        dictionaryPage=13,
        tickNs=100,
    )
    return dict(rows=rows, edit=edit(), machine=meta, ranking=ratings(rows))


def save(data):
    ROOT.mkdir(exist_ok=True, parents=True)
    (ROOT / "results.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    )
    asm, (rom, mask, _) = image()
    (ROOT / "editor.asm").write_text(asm)
    (ROOT / "editor.rom").write_bytes(rom)
    (ROOT / "editor.valid").write_bytes(mask)
    records = []
    for k, variants in data["rows"].items():
        for d, row in variants.items():
            if "text" in row:
                directory = ROOT / d
                directory.mkdir(exist_ok=True)
                (directory / (k + ".txt")).write_text(row["text"])
                if row["direct"]:
                    (directory / (k + ".ru.txt")).write_text(overlay(row["text"], True))
            records.append(
                dict(
                    workload=k,
                    dialect=d,
                    **{f: v for f, v in row.items() if isinstance(v, (int, float))},
                )
            )
    with (ROOT / "metrics.csv").open("w") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(dict.fromkeys(k for row in records for k in row))
        )
        writer.writeheader()
        writer.writerows(records)


def report(data):
    rows = data["rows"]
    matched = [r for r in rows.values() if "control" in r]
    machine = data["machine"]
    scores = data["ranking"]["scores"]
    cases = sum(len(r["minimal"].get("cases", {})) for r in matched)
    lines = [
        "# FAST syntax comparison",
        "",
        f"All three variants match the controls on {cases} kernel inputs and {len(EXAMPLES)} applications. Times use nominal 100 ns CPU ticks.",
        "",
        "Only Minimal was entered by name on the resident ROM. BASIC and Systems use host translation. Their keyboard counts model custom key legends.",
        "",
        "## Source and keyboard averages",
        "",
        "| Variant | Characters | Punctuation % | Contacts | Without numbers | Shift presses | Maximum width | Russian width | Rating / 10 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for d in DIALECTS:
        values = [
            mean(r[d][f] for r in matched)
            for f in (
                "chars",
                "punctuationPercent",
                "contacts",
                "unnumberedContacts",
                "modifiers",
            )
        ]
        lines.append(
            f"| {d} | "
            + " | ".join(f"{n:.1f}" for n in values)
            + f" | {max(r[d]['longestLine'] for r in matched)} | {max(r[d]['russianWidth'] for r in matched)} | {scores['default'][d]:.2f} |"
        )
    lines += [
        "",
        "The rating includes editorial judgments. Doubling each criterion in turn gives the following results.",
        "",
        "| Double weight | BASIC | Minimal | Systems |",
        "|---|---:|---:|---:|",
    ]
    for label, group in scores.items():
        lines.append(
            f"| {label} | " + " | ".join(f"{group[d]:.2f}" for d in DIALECTS) + " |"
        )
    lines += [
        "",
        "## Direct entry on the 007-30",
        "",
        f"Populated ROM grows from {machine['originalRom']} to {machine['rom']} bytes. Names and records share 1,020 bytes. Inline and alias costs are projections. All byte counts exclude unused tail space unless explicitly reserved.",
        f"The edit and rerun circuit trace agrees for {data['edit']['circuitSteps']:,} instructions. Replacement takes {data['edit']['editTicks'] / 10000:.3f} ms.",
        "",
        "| Program | Records | Names | Inline | Aliases | Code | Entry ms | Name lookup ms | RUN to dispatch ms | Cached ms |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k in rows:
        if "control" not in rows[k]:
            continue
        r = rows[k]["minimal"]
        size = r["sourceBytes"]
        times = " | ".join(
            f"{r[f] / 10000:.3f}" if f in r else "—"
            for f in ("entryTicks", "lookupTicks", "translationTicks", "cachedTicks")
        )
        lines.append(
            f"| {k} | {size} | {r['dictionaryBytes']} | {size + r['inlineExtra']} | {size + r['aliasBytes']} | {r['codeBytes']} | {times} |"
        )
    lines += [
        "",
        "## Common source and native execution",
        "",
        "Native times include I/O. The reference uses the numbered exporter. The common compiler checks array bounds.",
        "",
        "| Program | Assisted contacts | Assisted entry ms | VM ticks | Native ticks | Reference native ticks |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, group in rows.items():
        m = group["minimal"]
        if "assistedContacts" in m:
            lines.append(
                f"| {k} | {m['assistedContacts']} | {m['assistedEntryTicks'] / 10000:.3f} | {m['execution']} | {m['native']} | {group.get('control', {}).get('native', '—')} |"
            )
    lines += [
        "",
        "## Source comparison",
        "",
        "The additional local and nested programs exercise host-only features. The argument copies are explicit in the compact output.",
        "",
    ]
    for k, group in rows.items():
        lines += ["### " + k, "", "| BASIC | Minimal | Systems |", "|---|---|---|"]
        lines.append(
            "| "
            + " | ".join(
                "<pre>"
                + group[d]["text"]
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br>")
                + "</pre>"
                for d in DIALECTS
            )
            + " |"
        )
        lines.append("")
    return "\n".join(lines)
