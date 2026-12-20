"""Reconcile reviewed Iskra sources with independent ROMs and workload observations."""

import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict

from . import assembler as asm
from .firmware_evidence import check_examples, direct_operands, evidence
from .firmware_naming import audit, check_inventory
from .firmware_trace import IMAGES, OUT
from .functional import fragments
from .functional import image as p7
from .semantic_review import check_boundaries, review
from .trainer import upper_rom

ROOT = asm.ROOT
SOURCE = ROOT / "firmware"
SIZE = 16384


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")


def baseline(image):
    if image == "p7":
        return p7()
    return upper_rom(), bytes([1]) * SIZE


def hx(value):
    return f"{value:04X}"


def after(pc, n):
    return (pc & 0x3F00) | ((pc + n) & 255)


def collect(image):
    rom, mask = baseline(image)
    sessions = [
        r
        for r in json.loads((OUT / "sessions.json").read_text())
        if r["image"] == image
    ]
    hits = defaultdict(Counter)
    details = defaultdict(lambda: defaultdict(dict))
    edges = defaultdict(set)
    roles, old = asm.profile(ROOT / "build/isa-profile" / (image + ".flow"))
    for pc, targets in old.items():
        edges[pc].update(targets)
    for index, row in enumerate(sessions):
        total = 0
        with (OUT / image / row["name"]).open() as stream:
            for line in stream:
                tag = line[0]
                pc, addr, bits, n, first, last, lo, hi = map(int, line[2:].split())
                if tag == "P":
                    hits[pc][index] += n
                    total += n
                    roles[pc] |= 1
                    if asm.isa()[rom[pc]]["size"] == 2:
                        roles[after(pc, 1)] |= 2
                if tag == "T":
                    roles[addr] |= 4
                if tag == "E":
                    edges[pc].add(addr)
                key = addr, bits
                table = details[pc][tag]
                if key not in table:
                    table[key] = [0, first, last, lo, hi, index]
                v = table[key]
                v[0] += n
                v[2] = last
                v[3] = min(lo, v[3])
                v[4] = max(hi, v[4])
        if total != row["steps"]:
            raise ValueError((row["name"], total, row["steps"]))
    flat = {
        pc: {
            k: [[a, b, *v] for (a, b), v in sorted(t.items())]
            for k, t in fields.items()
        }
        for pc, fields in details.items()
    }
    save(
        OUT / image / "observations.json",
        {"hits": hits, "details": flat, "roles": roles, "sessions": sessions},
    )
    full = OUT / image / "combined.flow"
    with full.open("w") as stream:
        for i, k in enumerate(roles):
            if k:
                print("R", i, k, file=stream)
        for pc, targets in sorted(edges.items()):
            for dest in sorted(targets):
                print("E", pc, dest, file=stream)
    # Freeze the original static entry census independently of later source
    # discoveries. The readable inventory itself uses every reviewed boundary.
    historical = asm.listing(rom, mask, full, symbols={"definitions": asm.reviewed(image)})
    result = asm.listing(rom, mask, full, symbols=asm.firmware_project(image))
    result["baselineReferences"] = historical["references"]
    (OUT / image / "inventory.asm").write_text(result.pop("source"))
    save(OUT / image / "inventory.json", result)
    print(
        image,
        len(hits),
        "retired sites",
        len(result["labels"]),
        "labels",
        result["counts"],
    )


def load(image):
    data = json.loads((OUT / image / "observations.json").read_text())
    data.update(json.loads((OUT / image / "inventory.json").read_text()))
    for key in ["details", "hits", "decoded", "labels"]:
        data[key] = {int(k): v for k, v in data[key].items()}
    data["rom"], data["mask"] = baseline(image)
    data["image"] = image
    data["edges"] = defaultdict(set)
    data["sources"] = defaultdict(set)
    data["entries"] = {0, 256}
    data["called"] = set()
    for ref in data["baselineReferences"]:
        pc, target = ref["pc"], ref["target"]
        data["edges"][pc].add(target)
        data["sources"][target].add(pc)
        if ref["type"] != "branch":
            data["entries"].add(target)
        if ref["type"] == "call":
            data["called"].add(target)
    for pc, detail in data["details"].items():
        if data["rom"][pc] < 32 or data["rom"][pc] == 48:
            for target, *_ in detail.get("E", []):
                data["entries"].add(target)
                data["edges"][pc].add(target)
                data["sources"][target].add(pc)
    return data


def routine(d, start):
    """Intraprocedural graph. A tail transfer to another entry ends the walk."""
    todo = [start]
    body = set()
    exits = set()
    while todo:
        pc = todo.pop()
        if pc in body:
            continue
        if pc not in d["decoded"] or (pc != start and pc in d["entries"]):
            exits.add(pc)
            continue
        body.add(pc)
        op = d["rom"][pc]
        if 44 <= op <= 47:
            todo.extend(d["edges"][pc])
        if op in (48, 56):
            exits.update(d["edges"][pc])
        if op not in (47, 48, 51, 56, 59):
            todo.append(after(pc, asm.isa()[op]["size"]))
    return sorted(body), sorted(exits)


def signature(d, start, relax):
    """Relocation-neutral prefix with repeated targets/registers kept distinct."""
    symbols = {}
    tokens = []
    pc = start
    for _ in range(24):
        if pc not in d["decoded"]:
            break
        op = d["rom"][pc]
        info = asm.isa()[op]
        arg = d["rom"][after(pc, 1)] if info["size"] == 2 else None
        form = info["form"]
        token = [info["name"], form]
        if form in ("branch", "page", "call"):
            targets = tuple(sorted(d["edges"][pc]))
            token.append(symbols.setdefault((form, targets or (op, arg)), len(symbols)))
        elif form in ("reg", "short", "indirect"):
            r = (op & 15) + 32 if form == "reg" else (op & 7) + 24
            token.append(symbols.setdefault(("reg", r), len(symbols)) if relax else r)
        elif form == "small":
            token.append(op & 3)
        elif arg is not None:
            token.append(arg)
        tokens.append(tuple(token))
        pc = after(pc, info["size"])
        if op in (47, 48, 59) or pc <= start:
            break
    return tokens


def matches(pair):
    left, right = pair
    best = {}
    for relax in [False, True]:
        index = defaultdict(list)
        for start in right["decoded"]:
            tokens = signature(right, start, relax)
            if len(tokens) >= 5 and len(set(tokens[:5])) >= 3:
                index[tuple(tokens[:5])].append((start, tokens))
        for a in left["decoded"]:
            tokens = signature(left, a, relax)
            candidates = index[tuple(tokens[:5])]
            if len(candidates) > 32:
                continue
            for b, other in candidates:
                length = 0
                for x, y in zip(tokens, other):
                    if x != y:
                        break
                    length += 1
                if length < 5:
                    continue
                both = a in left["hits"] and b in right["hits"]
                score = (
                    length * 4 + int(both) + int(not relax) + int(b in right["entries"])
                )
                if score > best.get(a, (-1,))[0]:
                    best[a] = (score, b, length, relax, both, len(candidates))
    return [[a, *v[1:]] for a, v in sorted(best.items())]


def compare():
    pair = [load(name) for name in IMAGES]
    pairs = matches(pair)
    save(OUT / "pairs.json", pairs)
    print(len(pairs), "candidate prefix matches")
    for d in pair:
        print(
            d["image"], len(d["entries"]), "entries", len(d["called"]), "call targets"
        )


def source_names(a):
    return {
        x["value"]: x["name"].lower()
        for x in a["defs"]
        if x["type"] == "label"
        or (
            x["type"] == "constant"
            and x["value"] >= 256
            and not x["name"].startswith("ROM_")
        )
    }


def assemble(image):
    file = SOURCE / ("standard.asm" if image == "p7" else "trainer.asm")
    result = asm.project(file)
    if "bytes" not in result:
        raise ValueError(result["issues"][:3])
    rom, mask = baseline(image)
    # Freeze the reconstruction independently since the project includes p7.asm.
    expected_hash = {
        "p7": "6ff6e3a056fd71fbb01c20c89510e6ee655ec3a3f5922b75f70fdbc772f7cae1",
        "trainer": "fdb865ee7fbd9025253ef909b9652d5c32c3c6f88ede9c235da3e00b3f84bb70",
    }
    if hashlib.sha256(rom + mask).hexdigest() != expected_hash[image]:
        raise ValueError("review baseline change before promotion")
    expected = {int(i): x for i, x in result["expected"].items()}
    if expected != ({0x2080: 13, 0x2280: 31} if image == "p7" else {}):
        raise ValueError("unexpected retained operands")
    check_boundaries(image, result)
    check_inventory(image, source_names(result))
    kinds = bytearray(result["kind"])
    for i, x in expected.items():
        if rom[i] != x or kinds[i] != 2:
            raise ValueError(hx(i))
        kinds[i] = 1
    for i in range(SIZE):
        if (
            str(i) not in result["lines"]
            or kinds[i] != mask[i]
            or (mask[i] and result["bytes"][i] != rom[i])
        ):
            raise ValueError(f"{image} source or provenance mismatch at {hx(i)}")
    if image == "p7" and (len(fragments()) != 63 or mask.count(2) != 455):
        raise ValueError("reconstruction changed")
    files = {
        "main.asm": file.read_text(),
        **{k: (SOURCE / k).read_text() for k in result["dependencies"]},
    }
    root = OUT / image
    root.mkdir(exist_ok=True, parents=True)
    save(root / "project.json", files)
    (root / "rom.bin").write_bytes(bytes(result["bytes"]))
    (root / "valid.bin").write_bytes(kinds)
    print(image, "verified", Counter(kinds))
    return result, files


def analyze(image):
    d = load(image)
    a, files = assemble(image)
    loc = []
    for pc in range(SIZE):
        row = a["rows"][a["lines"][str(pc)] - 1]
        # A macro expansion belongs to the record at the invocation site.
        origin = row["via"][0] if row.get("via") else row
        loc.append([list(files).index(origin["file"]), origin["line"]])
    anchors = {x["value"]: x for x in asm.reviewed(image)}
    names = source_names(a)
    for x in a["defs"]:
        if (
            x["type"] == "constant"
            and x["name"].startswith("ROM_")
            and names.get(x["value"]) != x["name"][4:].lower()
        ):
            raise ValueError(f"standalone target drift at {x['name']}")
    variables = {
        x["value"]: x["name"].lower() for x in a["defs"] if x["type"] == "variable"
    }
    peers = defaultdict(list)
    for p, t, *score in json.loads((OUT / "pairs.json").read_text()):
        src, dest = (p, t) if image == "p7" else (t, p)
        peers[src].append([dest, *score])
    records = {}
    observed = set()
    for pc, detail in d["details"].items():
        if d["rom"][pc] < 32:
            observed.update(x[0] for x in detail["E"])
    for pc in sorted(d["entries"] | set(anchors)):
        if pc not in names:
            raise ValueError("unnamed entry " + hx(pc))
        body, exits = routine(d, pc)
        if not body:
            body = [pc]

        def events(tag, body=body):
            return sorted(
                {
                    tuple(r[:2])
                    for i in body
                    for r in d["details"].get(i, {}).get(tag, [])
                }
            )

        calls = sorted(
            {target for i in body if d["rom"][i] < 32 for target in d["edges"][i]}
        )
        returns = d["details"].get(pc, {}).get("O", [])
        phases = Counter()
        for phase, _, n, *_ in d["details"].get(pc, {}).get("P", []):
            phases[phase] += n
        record = {
            "name": names[pc],
            "evidence": anchors.get(pc, {}).get("evidence", "Unresolved purpose"),
            "kind": "observed call"
            if pc in observed
            else "static call"
            if pc in d["called"]
            else "entry"
            if pc in d["entries"]
            else "anchor",
            "body": body,
            "exits": exits,
            "calls": calls,
            "sources": sorted(d["sources"][pc]),
            "reads": events("R"),
            "writes": events("W"),
            "devices": events("D"),
            "tables": events("T"),
            "phases": phases,
            "hits": d["hits"].get(pc, {}),
            "returns": [r[0] for r in returns],
            "completed": sum(r[2] for r in returns),
        }
        # Samples belong to a paired CALL/RET, even when exits are shared.
        inputs = d["details"].get(pc, {}).get("I", [])
        if inputs:
            i, o = inputs[0], returns[0]
            if (i[0], i[2], i[7]) != (o[0], o[2], o[7]):
                raise ValueError("unpaired return")
            record["sample"] = [i[7], i[0], i[3], o[3]]
        if pc in anchors and names[pc] != anchors[pc]["name"]:
            raise ValueError("catalog drift " + hx(pc))
        records[pc] = record
    index = {
        "research": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "image": image,
        "files": files,
        "loc": loc,
        "records": records,
        "variables": variables,
        "names": names,
        "peers": peers,
        "sessions": d["sessions"],
        "edges": {i: sorted(x) for i, x in d["edges"].items() if x},
        "mask": "".join(map(str, d["mask"])),
        "roles": "".join(map(str, d["roles"])),
        "sha256": hashlib.sha256(d["rom"] + d["mask"]).hexdigest(),
    }

    def hits(pc, name):
        i = next(i for i, s in enumerate(d["sessions"]) if s["name"] == "probe-" + name)
        return d["hits"].get(pc, {}).get(str(i), 0)

    operators = ["add", "sub", "mul", "div", "literal"]
    if image == "p7":
        for step in range(4):
            if [hits(0x3865 + step, n) for n in operators] != [
                1 + int(i <= step) for i in range(5)
            ]:
                raise ValueError("operator ladder changed")
        if not hits(0x13D8, "zero"):
            raise ValueError("zero divisor path")
    else:
        for lang in ["f-", "a-"]:
            for addr, expected in [(0x32F4, "mul"), (0x38FA, "div")]:
                if [n for n in operators if hits(addr, lang + n)] != [expected]:
                    raise ValueError("trainer arithmetic")
    review(d, index, {int(pc) for pc in a["starts"]}, a["defs"])
    audit(index)
    check_examples(d)
    direct_operands(d, index, a["defs"])
    evidence(d, index)
    save(OUT / (image + ".json"), index)
    print(
        image,
        len(observed),
        "observed calls,",
        len(d["called"] - observed),
        "static only,",
        len(records),
        "records",
    )
    with (OUT / image / "reference.md").open("w") as f:
        print(
            "#",
            image,
            "entry review\n\nROM + provenance SHA-256",
            index["sha256"],
            file=f,
        )
        for pc, r in records.items():
            print(
                f"\n## {hx(pc)} {r['name']}\n\n{r['evidence']} · {r['kind']} · {len(r['hits'])} sessions · {r['completed']} returns\n",
                file=f,
            )
            if r["contract"]:
                print(r["contract"], "\n", file=f)
            for key in ["sources", "calls", "exits", "returns"]:
                print("-", key, ", ".join(map(hx, r[key])) or "—", file=f)
            for key in ["reads", "writes", "devices", "tables"]:
                print(
                    "-",
                    key,
                    ", ".join(f"{n:04X}/{k:02X}" for n, k in r[key]) or "—",
                    file=f,
                )


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "compare":
        compare()
    else:
        for image in IMAGES:
            {"inventory": collect, "assemble": assemble, "analyze": analyze}[action](
                image
            )
