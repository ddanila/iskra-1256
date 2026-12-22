"""Cold edge replays and trainer comparisons for isolated П7 alternatives."""

import concurrent.futures
import subprocess
from collections import Counter, defaultdict
from itertools import combinations, zip_longest
from pathlib import Path

from .assembler import assemble, native
from .functional import SOURCE
from .p7_audit import CASES, OUT, ROM, VALID, load_base, run, save, summarize, sweep


def fragments():
    layout = {}
    _, _, lines, _, _ = assemble(SOURCE.read_text(), layout=layout)
    return {pc: (layout[pc][0], line) for pc, line in lines.items() if VALID[pc] == 2}


def sequence_trials(good, jobs):
    # Combine two previously surviving substitutions at different instructions.
    # Preserve widths, fragment boundaries and all entry-point offsets.
    labels = fragments()
    items = defaultdict(list)
    sizes = [
        int(line.split("\t")[4])
        for line in native("--isa", b"", experimental=True)[1:]
    ]
    starts = {
        i
        for i, (_, n) in labels.items()
        if i - 1 not in labels or labels[i - 1][1] != n
    }
    for record in good:
        a, v = record["task"]
        if a in starts and sizes[v] != sizes[ROM[a]]:
            continue
        items[labels[a][0]].append((a, v))
    tasks = []
    for group in items.values():
        # One pair per distinct pair of source instructions.
        seen = set()
        for x, y in combinations(group, 2):
            pair = labels[x[0]][1], labels[y[0]][1]
            if pair[0] != pair[1] and pair not in seen:
                tasks.append(x + y)
                seen.add(pair)
    result = summarize(sweep(tasks, jobs, OUT / "pairs", True))
    save("pairs.json", result)
    return result


def supported(name):
    kib, _, _, adc, _tape, _ = CASES[name]["config"]
    return kib <= 8 and adc != 2


def select(singles, eligible):
    # One short case per fragment and observed failure class.
    frag = fragments()
    picks = {}
    for r in singles:
        if r["result"] == "same":
            continue
        name = r["case"]
        key = (frag[r["task"][0]][0], r["result"])
        priority = (not eligible(name), r["witness"]["finished"] or 10**9)
        if key not in picks or priority < picks[key][0]:
            picks[key] = (priority, r)
    return [r for _, r in picks.values()]


def cold_check(rows):
    groups = defaultdict(list)
    for r in select(rows, lambda n: True):
        groups[r["case"]].append(r)
    count = 0
    for name, batch in groups.items():
        raw = run(name, [r["task"] for r in batch], cold=True)
        for r, q in zip(batch, raw):
            for field in (
                "guard",
                "visible",
                "timing",
                "budget",
                "oldEvent",
                "newEvent",
            ):
                if q[field] != r["witness"][field]:
                    raise ValueError((name, r, q))
            count += 1
    print(count, "cold confirmations")
    return count


def execute(name, task, limit, engine, detail=0):
    item = CASES[name]
    kib, rally, printer, adc, tape, entry = item["config"]
    image = bytearray(ROM)
    for a, v in zip(task[::2], task[1::2]):
        image[a] = v
    cmd = [
        Path("build/circuit/library-" + engine),
        *map(str, [0, rally, adc, kib, limit, detail, printer, entry]),
    ]
    media = bytes.fromhex(item["tape"])
    if tape:
        cmd.append(str(len(media)))
    p = subprocess.run(
        cmd,
        input=bytes(image) + VALID + media + item["keys"].encode(),
        check=False,
        capture_output=True,
        timeout=120,
    )
    if p.returncode:
        raise RuntimeError((name, task, p.stderr[-240:]))
    return p.stdout


def circuit(singles, good, pairs, jobs, *, audit=True):
    base = load_base()
    # Check the Reset vector itself before attributing a changed trace to a flip.
    cap = base["reset"]["steps"] + 1
    if execute("reset", (), cap, "reference", 1) != execute("reset", (), cap, "edge", 1):
        raise ValueError("unmodified Reset trace mismatch")
    requests = [(r, True) for r in good + pairs if r["result"] == "same"]
    requests.extend((r, False) for r in select(singles, supported))

    def check(request):
        r, survivor = request
        task = r["task"]
        row = {
            "task": task,
            "case": r["case"],
            "kind": "alternative" if survivor else r["result"],
        }
        names = [
            k
            for k, b in base.items()
            if supported(k) and all(a in b["reads"] for a in task[::2])
        ]
        if survivor and names:
            row["case"] = min(names, key=lambda n: base[n]["steps"])
        name = row["case"]
        if survivor and not names and len(task) == 4:
            # Mutually exclusive paths may exercise only one site at a time.
            parts = []
            for a in task[::2]:
                eligible = [
                    k for k, b in base.items() if supported(k) and a in b["reads"]
                ]
                if not eligible:
                    break
                part = min(eligible, key=lambda k: base[k]["steps"])
                cap = base[part]["steps"] + 200000
                ref = execute(part, task, cap, "reference")
                edge = execute(part, task, cap, "edge")
                parts.append(
                    {
                        "case": part,
                        "matched": ref == edge,
                        "unchanged": ref == execute(part, (), cap, "reference"),
                    }
                )
            if len(parts) == 2:
                row["parts"] = parts
                row["case"] = parts[0]["case"]
                row["status"] = (
                    "match" if all(p["matched"] for p in parts) else "diverged"
                )
                row["unchanged"] = all(p["unchanged"] for p in parts)
                return row
        if not supported(name) or (survivor and not names):
            row["status"] = "unsupported"
            return row
        # The synthetic control probes execute exactly one instruction.
        limit = 1 if name == "synthetic" else base[name]["steps"] + 200000
        if not survivor:
            w = r["witness"]
            limit = min(limit, (w["finished"] or w["changed"]) + 32)
        ref = execute(name, task, limit, "reference")
        edge = execute(name, task, limit, "edge")
        row["status"] = "match" if ref == edge else "diverged"
        if survivor:
            original = execute(name, (), limit, "reference")
            row["unchanged"] = ref == original
            if ref != original:
                row["baselineDifference"] = next(
                    [x[:120], y[:120]]
                    for x, y in zip_longest(
                        original.decode().splitlines(),
                        ref.decode().splitlines(),
                        fillvalue="",
                    )
                    if x != y
                )
                last = int(row["baselineDifference"][0].split()[1])

                def records(change):
                    stream = execute(
                        name, change, last + 1, "reference", max(1, last - 4100)
                    )
                    for line in stream.decode().splitlines():
                        # Exclude the deliberately changed instruction byte.
                        if line.startswith("R "):
                            yield " ".join(line.split()[:3] + line.split()[4:])
                        elif line.startswith(("w ", "r ")):
                            yield line

                row["trace"] = next(
                    (
                        [a, b]
                        for a, b in zip_longest(
                            records(()), records(task), fillvalue=""
                        )
                        if a != b
                    ),
                    row["baselineDifference"],
                )
        if edge != ref:
            row["difference"] = next(
                [x[:120], y[:120]]
                for x, y in zip_longest(
                    ref.decode().splitlines(), edge.decode().splitlines(), fillvalue=""
                )
                if x != y
            )
        return row

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(check, requests))
    if audit:
        save("circuit.json", results)
    print(Counter(r["status"] for r in results))
    return results
