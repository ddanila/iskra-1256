"""Reconcile trainer firmware byte roles with actual CPU reads from cold power."""

import argparse
import csv
import gzip
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from . import firmware_search as search
from . import trainer, trainer_prefixes
from .assembler import isa
from .trainer_coverage import fixed, next_byte

OUT = Path("build/trainer-rom")
AUDIT = Path("build/firmware-audit")
SIZE = 16384
BITS = {"O": 1, "A": 2, "L": 4}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n")


def deck():
    base = [
        {
            "id": c.name,
            "image": "trainer",
            "baseline": True,
            "ramKiB": c.ram,
            "contacts": c.stream() if keys is None else keys,
        }
        for c, keys in fixed()
    ]
    return base + json.loads(search.CORPUS.read_text())["trainer"]


@cache
def rom():
    return trainer.upper_rom()


def inferred(events):
    result = Counter()
    for (tag, pc, *rest), count in events.items():
        if tag == "P":
            result["O", pc, pc] += count
            if isa()[rom()[pc]]["size"] == 2:
                result["A", pc, next_byte(pc, 1)] += count
        elif tag == "T":
            result["L", pc, rest[0]] += count
    return result


def observe(raw, image):
    reads, first, attempts = Counter(), {}, Counter()
    for line in raw.splitlines():
        t, pc, addr, value, count, step, *_ = line.split()
        tag, pc, addr = t.decode(), int(pc), int(addr)
        if tag.islower():
            attempts[tag, pc, addr] += int(count)
            continue
        require(image[addr] == int(value), line)
        key = tag, pc, addr
        reads[key] += int(count)
        first[key] = int(step)
    return reads, first, attempts


def measure(job):
    index, run = job
    prefix = isinstance(run, trainer_prefixes.Prefix)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "bus"
        if prefix:
            rows, _, _ = trainer_prefixes.record(run, rom_events=path)
            events = Counter()
            for row in rows:
                events["P", row[0]] += 1
                if row[2] in (3, 4):
                    events["T", row[0], row[7]] += 1
            name, retired = run.case.name, run.end
        else:
            actual, events = search.profile(run, rom_events=path)
            name, retired = run["id"], actual["retired"]
            require(retired == run.get("retired", retired), name)
        raw = path.read_bytes()
    reads, first, attempts = observe(raw, rom())
    expected = inferred(events)
    if reads != expected:
        delta = [
            list(k) + [v, reads[k]]
            for k, v in (expected | reads).items()
            if expected[k] != reads[k]
        ]
        save(f"disagreement-{index}.json", {"session": name, "delta": delta})
        raise ValueError((name, delta[:4]))
    require(sum(v for (t, _, _), v in reads.items() if t == "O") == retired, name)
    (OUT / "sessions" / f"{index}.gz").write_bytes(gzip.compress(raw, 1, mtime=0))
    return name, retired, reads, first, attempts


def audit(jobs):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "sessions").mkdir(exist_ok=True)
    trainer.prepare()
    completed, prefixes = deck(), list(trainer_prefixes.examples())
    names = [r["id"] for r in completed]
    roles, bounded = [0] * SIZE, [0] * SIZE
    counts, attempts = Counter(), Counter()
    witnesses = [{} for _ in roles]
    sessions = []
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as pool:
        for i, (name, retired, reads, first, blocked) in enumerate(
            search.bounded(pool, measure, enumerate(completed + prefixes))
        ):
            prefix = i >= len(completed)
            mask = bounded if prefix else roles
            for key, n in reads.items():
                tag, pc, addr = key
                mask[addr] |= BITS[tag]
                counts[prefix, tag, pc, addr] += n
                witnesses[addr].setdefault(
                    ("bounded-" if prefix else "") + tag, [name, first[key], pc]
                )
            attempts.update(blocked)
            sessions.append([name, retired, prefix])
            if i % 200 == 0:
                print(i, name, flush=True)
    require([s[0] for s in sessions[: len(names)]] == names, "session order")
    save(
        "audit.json",
        {
            "rom": hashlib.sha256(rom()).hexdigest(),
            "sessions": sessions,
            "roles": roles,
            "bounded": bounded,
            "witnesses": witnesses,
            "counts": [[*k, v] for k, v in sorted(counts.items())],
            "attempts": [[*k, v] for k, v in sorted(attempts.items())],
        },
    )
    print(
        len(names),
        len(prefixes),
        roles.count(0),
        sum(not (a or b) for a, b in zip(roles, bounded)),
        attempts.total(),
    )


SLOTS = {
    0x64: [0x24, 0x25],
    0x69: [0x34, 0x35],
    0x59: [0x3A, 0x3D, 0x40, 0x41, 0x42, 0x44, 0x45],
    0x7D8: [0x7DF],
    0xE6C: [0xE6B, 0xEEB],
    0xF6E: [0xF70],
    0x2401: [0x2407],
    0x293F: [0x2942],
    0x39E4: [0x39EA],
}
ROLE = {"instruction": 1, "operand": 2, "table": 4}


def load(name):
    return json.loads((OUT / name).read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(a, b):
    require(bytes.fromhex(b["rom"]) == rom() and set(b["mask"]) == {"1"}, "image")
    require(
        b["runs"] == [name for name, _, prefix in a["sessions"] if not prefix], "runs"
    )
    require("".join(map(str, a["roles"])) == b["roles"], "completed roles")
    hits, readers = Counter(), defaultdict(set)
    for prefix, tag, pc, addr, n in a["counts"]:
        if prefix:
            continue
        if tag == "O":
            hits[str(pc)] += n
        if tag == "L":
            readers[str(addr)].add(pc)
    require(hits == b["hits"], "retirements")
    require(readers == {k: set(v) for k, v in b["readers"].items()}, "lookup readers")
    for addr, w in enumerate(a["witnesses"]):
        expected = {str(BITS[t]): w[t][0] for t in BITS if t in w}
        require(
            expected == {k: b["runs"][v] for k, v in b["witness"][addr].items()}, addr
        )
    if "prefixUses" in b:
        for i, mask in enumerate(a["bounded"]):
            extra = 0
            for _, _, tag in b["prefixUses"].get(str(i), []):
                extra |= ROLE.get(tag, 0)
            require((extra ^ mask) & ~a["roles"][i] == 0, ("bounded", i))


def gaps(a):
    b = json.loads((AUDIT / "trainer.json").read_bytes())
    validate(a, b)
    synthetic = json.loads(Path("build/trainer-permute/smoke.json").read_bytes())
    require(synthetic["rom"] == a["rom"], "selector ROM")
    selector = Counter()
    for key in synthetic["groups"]["synthetic"]["hits"]:
        pc = int(key, 16)
        selector[pc] |= 1
        if isa()[rom()[pc]]["size"] == 2:
            selector[next_byte(pc, 1)] |= 2
    from . import trainer_permute as permute

    samples = [v for v, _ in permute.vectors(True).values() if v[0] == 2]
    trace = subprocess.run(
        [permute.RUNNER, "0", "3", str(permute.LIMIT), "0"],
        input=permute.fixture()[1] + b"".join(samples),
        capture_output=True,
        check=True,
    )
    observed = Counter()
    for line in trace.stderr.splitlines():
        if line.startswith(b"rom "):
            _, address, kind = line.split()
            observed[int(address)] |= 1 << int(kind)
    require(observed == selector, "selector observer mismatch")
    slots = {i: pc for pc, group in SLOTS.items() for i in group}
    pairs = {
        i for i, v in enumerate(rom()) if v == 0x26 and rom()[next_byte(i, 1)] == 0x3B
    }
    tails = {next_byte(i, 1): i for i in pairs}
    graph, incoming, potential = {}, defaultdict(list), defaultdict(list)
    for key, targets in b["edges"].items():
        for target in targets:
            incoming[target].append(int(key))
    for pc, mask in enumerate(a["roles"]):
        if not (mask | a["bounded"][pc]) & 1 or rom()[pc] not in (0x26, 0x30, 0x38):
            continue
        page = None if rom()[pc] == 0x26 else rom()[next_byte(pc, 1)]
        graph[pc] = {
            "page": page,
            "start": pc & ~255 if page is None else next_byte(pc, 2),
        }
        for acc in range(256):
            slot = next_byte(graph[pc]["start"], acc)
            if page is not None:
                potential[page * 256 + rom()[slot]].append([pc, acc, slot])
    with (AUDIT / "trainer/bytes.csv").open() as stream:
        source = list(csv.DictReader(stream))
    rows = []
    for i, v in enumerate(rom()):
        r = source[i]
        require(int(r["address"], 16) == i and int(r["byte"], 16) == v, i)
        mask, prefix = a["roles"][i], a["bounded"][i]
        tier = (
            "completed"
            if mask
            else "bounded"
            if prefix
            else "selector"
            if selector[i]
            else "unresolved"
        )
        row = {
            "address": i,
            "byte": v,
            "tier": tier,
            "completed": mask,
            "bounded": prefix,
            "selector": selector[i],
            "kind": r["kind"],
            "file": r["file"],
            "line": r["line"],
            "witnesses": a["witnesses"][i],
            "static": b["static"].get(str(i), []),
            "incoming": incoming[i],
            "readers": b["readers"].get(str(i), []),
        }
        if i in pairs or i in tails:
            row["pair"] = tails.get(i, i)
        if not mask:
            row["possibleDispatch"] = potential[i]
            row["possibleReads"] = [
                [pc, (i - d["start"]) & 255]
                for pc, d in graph.items()
                if (pc ^ i) < 256
            ]
            if i in slots:
                pc = slots[i]
                row["slot"] = [pc, (i - graph[pc]["start"]) & 255]
        rows.append(row)
    require(len(rows) == SIZE, "incomplete inventory")
    save(
        "graph.json", {"readers": graph, "observed": b["edges"], "static": b["static"]}
    )
    save("inventory.json", rows)
    print(Counter(r["tier"] for r in rows))
    return rows


def sweep(a):
    runs = {r["id"]: r for r in deck()}
    summaries = {}
    for reader in [None, *SLOTS]:
        cmd, keys = [OUT / "probe"], []
        if reader is not None:
            cmd.append(str(reader))
            keys = runs[a["witnesses"][reader]["O"][0]]["contacts"]
        raw = subprocess.check_output(cmd, input=rom() + " ".join(keys).encode())
        counts = Counter()
        for line in raw.splitlines():
            pc, acc, addr, value, dest, result, ok = map(int, line.split())
            table = rom()[pc] == 0x26
            page = rom()[next_byte(pc, 1)]
            slot = pc & ~255 | acc if table else next_byte(pc, acc + 2)
            require((addr, value) == (slot, rom()[slot]), line)
            require(ok == (table or rom()[pc] != 0x38 or page < 64), line)
            if ok:
                expected = (
                    (next_byte(pc, 1), value) if table else (page * 256 + value, 0)
                )
                require((dest, result) == expected, line)
            require(acc == counts[pc], line)
            counts[pc] += 1
            summaries[f"{pc:04X}"] = (
                "TABLE" if table else "dispatch" if ok else "alias guard"
            )
        expected = (
            {reader}
            if reader is not None
            else {
                i
                for i, v in enumerate(rom())
                if v == 56 or (v == 38 and rom()[next_byte(i, 1)] == 59)
            }
        )
        require(
            set(counts) == expected and set(counts.values()) == {256},
            "incomplete sweep",
        )
    return summaries


def directed(a):
    from .trainer_cases import Case, expression

    trainer.prepare()
    targets = {i for i, r in enumerate(a["roles"]) if not r and not a["bounded"][i]}
    cases = [
        Case(f"probe-{fn}-{x}", "a", expression("a", f"{fn}({x})"))
        for fn in ("ARCTAN", "TH", "SIN", "COS", "TAN")
        for x in ("0.0", "1.570796", "-1.0", "1.0E63", "1.0E-63")
    ]
    trials = [(c.name, c.stream()) for c in cases]
    trials += [
        (f"contact-{k}", [f"{k:02x}"])
        for shift in (0, 128)
        for k in range(shift, shift + 107)
    ]
    results = {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"

        def probe(name, keys):
            path.unlink(missing_ok=True)
            run = {"id": name, "contacts": keys, "image": "trainer", "ramKiB": 4}
            actual, events = search.profile(run, rom_events=path)
            if events is None:
                return None, []
            reads, _, _ = observe(path.read_bytes(), rom())
            require(reads == inferred(events), name)
            return actual["retired"], sorted(targets & {addr for _, _, addr in reads})

        for name, keys in trials:
            steps, found = probe(name, keys)
            result = {"steps": steps, "found": found, "contacts": keys}
            if found:
                for j in reversed(range(len(keys))):
                    candidate = keys[:j] + keys[j + 1 :]
                    if probe(name, candidate)[1] == found:
                        keys = candidate
                result["minimalReplay"] = keys
            results[name] = result
    save("search.json", {"sweeps": sweep(a), "trials": results})
    print(
        len(results),
        "probes",
        sum(bool(v["found"]) for v in results.values()),
        "new paths",
    )


def circuit(image, keys, steps):
    streams = []
    for model in ("reference", "edge"):
        raw = subprocess.check_output(
            ["build/circuit/library-" + model, "1", "0", "0", "4", str(steps), "0"],
            input=image + bytes([1]) * SIZE + " ".join(keys).encode(),
            env={"ISKRA_ROM_TRACE": "1"},
            timeout=120,
        )
        events, other = [], []
        for line in raw.splitlines():
            (
                events if line.startswith(b"M ") and len(line.split()) == 5 else other
            ).append(line)
        streams.append((events, other))
    for left, right in zip(*streams):
        if left != right:
            raise ValueError(
                (
                    "circuit",
                    len(left),
                    len(right),
                    next(((x, y) for x, y in zip(left, right) if x != y), None),
                )
            )
    return streams[0]


def check_stream(raw, events, image):
    expected, first, _ = observe(raw, image)
    counts, start = Counter(), {}
    for line in events:
        _, step, tag, addr, value = line.split()
        addr = int(addr, 16)
        if tag == b"O":
            pc = addr
        require(image[addr] == int(value, 16), line)
        key = tag.decode(), pc, addr
        counts[key] += 1
        start.setdefault(key, int(step))
    require(
        counts == expected and first == start,
        (
            "bus",
            list((counts - expected).items())[:2],
            list((expected - counts).items())[:2],
        ),
    )


def mutations(a):
    mask = bytearray(rom())
    for i, role in enumerate(a["roles"]):
        if not role and not a["bounded"][i]:
            mask[i] ^= 1
    checks = {}
    for i, keys in [
        (0, deck()[0]["contacts"]),
        (len(deck()), next(iter(trainer_prefixes.examples())).case.stream()),
    ]:
        name, steps, _ = a["sessions"][i]
        events, other = circuit(rom(), keys, steps)
        raw = gzip.decompress((OUT / "sessions" / f"{i}.gz").read_bytes())
        check_stream(raw, events, rom())
        require(circuit(bytes(mask), keys, steps) == (events, other), name)
        checks[name] = len(events)
    positive = bytearray(rom())
    positive[4] ^= 1
    require(
        circuit(bytes(positive), [], 4)[0][-1] != circuit(rom(), [], 4)[0][-1],
        "dispatch control",
    )
    save(
        "mutations.json",
        {
            "circuit": checks,
            "controls": controls(a),
            "changed": sum(x != y for x, y in zip(mask, rom())),
        },
    )
    print(checks)


def controls(a):
    # CALL $00FF followed by DISPATCH.38. The argument wraps and both
    # bytes at $0000/$0001 acquire a second role.
    image = bytearray(SIZE)
    image[1], image[255] = 255, 56
    raw = b"""O 0 0 0 1 1
A 0 1 255 1 1
O 255 255 56 1 2
A 255 0 0 1 2
L 255 1 255 1 2
o 255 255 56 1 3
"""
    good, _ = circuit(bytes(image), [], 2)
    check_stream(raw, good, image)
    bad = {
        "lost operand": good[:1] + good[2:],
        "lost dispatch argument": good[:3] + good[4:],
        "ignored alias": good[:2],
        "linear instead of page wrap": good[:3] + [b"M 2 A 0100 00"] + good[4:],
        "lost overlap": good[:-1],
        "wrong bank": [b"M 1 O 2000 00"] + good[1:],
        "attempt as retirement": good + [b"M 3 O 00ff 38"],
    }
    for name, events in bad.items():
        try:
            check_stream(raw, events, image)
        except ValueError:
            continue
        raise ValueError(name)
    image[1], image[255] = 0, 0
    image[0] = 0x30
    zero, _ = circuit(bytes(image), [], 1)
    raw = b"O 0 0 48 1 1\nA 0 1 0 1 1\nL 0 2 0 1 1\n"
    check_stream(raw, zero, image)
    try:
        check_stream(raw, zero[:-1], image)
    except ValueError:
        pass
    else:
        raise ValueError("lost zero lookup")
    b = json.loads((AUDIT / "trainer.json").read_bytes())
    b["prefixUses"] = {}
    try:
        validate(a, b)
    except ValueError as exc:
        require(exc.args[0][0] == "bounded", exc)
    else:
        raise ValueError("dropped bounded reads")
    return [*bad, "lost zero lookup", "dropped bounded reads"]


ARTIFACTS = (
    "audit.json",
    "reader.json",
    "inventory.json",
    "graph.json",
    "mutations.json",
    "search.json",
)


def evidence():
    return {k: digest(OUT / k) for k in ARTIFACTS}


def report(a):
    require(
        load("verified.json") == evidence(),
        "run make trainer-rom-verify to reconcile artifacts",
    )
    rows = load("inventory.json")
    probes = load("search.json")
    controls = load("mutations.json")
    reader = load("reader.json")
    require(reader["audit"] == digest(OUT / "audit.json"), "stale reader")
    unresolved = [r for r in rows if r["tier"] == "unresolved"]
    counts = Counter(r["tier"] for r in rows)
    require(
        sum(counts.values()) == SIZE
        and counts["completed"] == SIZE - a["roles"].count(0),
        "partition",
    )
    for row in rows:
        i = row["address"]
        require(
            row["completed"] == a["roles"][i] and row["bounded"] == a["bounded"][i], i
        )
    for row in unresolved:
        if row["kind"] == "data":
            require(
                "slot" in row and row["slot"] in row["possibleReads"], row["address"]
            )
            require(f"{row['slot'][0]:04X}" in probes["sweeps"], row["address"])
    require(
        all(v["steps"] is not None for v in probes["trials"].values()),
        "incomplete probes",
    )
    lines = [
        "# Trainer ROM evidence",
        "",
        "ROM SHA-256 `" + a["rom"] + "`",
        "",
        "| First evidence | Bytes |",
        "|---|---:|",
    ]
    lines += [
        f"| {key} | {counts[key]} |"
        for key in ("completed", "bounded", "selector", "unresolved")
    ]
    lines += [
        "",
        f"Reader revision `{reader['revision']}`, {reader['paths']} paths, {reader['steps']} steps.",
        f"Non-retiring reads excluded: {sum(item[-1] for item in a['attempts'])}.",
        f"Bus comparisons: {controls['circuit']}. Detection controls: {len(controls['controls'])}.",
        f"Keyboard trials: {len(probes['trials'])}. Incomplete: {sum(v['steps'] is None for v in probes['trials'].values())}.",
        f"New hits: {[k for k, v in probes['trials'].items() if v['found']]}.",
        f"Declared slots: {sum('slot' in r for r in unresolved)}. Raw $38 bytes: {sum(r['kind'] == 'raw' and r['byte'] == 56 for r in unresolved)}.",
        f"Unresolved TABLE RET starts: {sum(r.get('pair') == r['address'] for r in unresolved)}.",
        "No byte has been proved to be padding.",
        "",
        "| Address | Value | Source | Context |",
        "|---|---|---|---|",
    ]
    for row in unresolved:
        slot = row.get("slot")
        context = (
            f"reader ${slot[0]:04X} ACC=${slot[1]:02X}"
            if slot
            else f"TABLE RET at ${row['pair']:04X}"
            if "pair" in row
            else row["kind"]
        )
        lines.append(
            f"| ${row['address']:04X} | ${row['byte']:02X} | {row['file']} L{row['line']} | {context} |"
        )
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:16]))


def export(a, path):
    b = json.loads(path.read_bytes())
    validate(a, b)
    require(
        load("reader.json")["revision"] == b["revision"], "different reader revision"
    )
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    extra = {}
    for row in load("inventory.json"):
        if row["tier"] != "completed":
            extra[row["address"]] = {
                k: row[k]
                for k in ("tier", "kind", "slot", "pair", "bounded", "selector")
                if k in row
            }
    save(
        "trainer-evidence.json",
        {
            "research": revision,
            "revision": b["revision"],
            "wasm": b["wasm"],
            "map": digest(path),
            "extra": extra,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["audit", "gaps", "search", "mutations", "verify", "report", "export"],
    )
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument(
        "--map", type=Path, default=Path("build/browser/roles-trainer.json")
    )
    args = parser.parse_args()
    action = args.action
    if action == "verify":
        require(
            all(
                p.exists()
                for p in (
                    AUDIT / "trainer.json",
                    AUDIT / "trainer/bytes.csv",
                    Path("build/semantic/trainer.json"),
                )
            ),
            "prepare the reader archive with make firmware-reader first",
        )
    if action in ("audit", "verify"):
        audit(args.jobs)
    a = load("audit.json")
    require(a["rom"] == hashlib.sha256(rom()).hexdigest(), "different ROM")
    if action in ("gaps", "verify"):
        gaps(a)
    if action in ("search", "verify"):
        directed(a)
    if action in ("mutations", "verify"):
        mutations(a)
    if action == "verify":
        subprocess.run(["node", "tools/trainer-rom-reader.mjs"], check=True)
        save("verified.json", evidence())
    if action in ("report", "verify", "export"):
        report(a)
    if action == "export":
        export(a, args.map)


if __name__ == "__main__":
    main()
