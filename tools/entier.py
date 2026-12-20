"""Find and independently replay the two ENTIER continuations."""

import json
import os
import re
import subprocess

from .decimal_witness import probe
from .rtl_search import minimize
from .rtl_trials import PERF, ROOT, inputs, prepare, rom_image
from .trainer_cases import Case, algol

OUT = ROOT / "build/decimal-entier"
MODES = ("slice", "byte")


def discover():
    _, keys, guard = next(inputs())
    original = probe(keys)
    if original["guard"] != guard:
        raise ValueError("original guard")

    def keep(k):
        r = probe(k)
        return (
            r
            and r["guard"][1:] == guard[1:]
            and r["ram"] == original["ram"]
            and r["control"] == original["control"]
        )

    rows = []
    for value in (1, 10, 99, 100, 101, 110, 1000):
        contacts = Case(
            "near", "a", algol(f"A:=ENTIER(-{value}.01)"), keys="<D-RUN><DISPLAY>"
        ).stream()
        rows.append(
            {"argument": value, "contacts": contacts, "capture": probe(contacts)}
        )
    short = minimize(keys, keep)
    (OUT / "search.json").write_text(
        json.dumps({"nearby": rows, "short": short, "original": keys}, indent=2) + "\n"
    )
    return keys, short


def run(keys, label):
    folder = OUT / label
    folder.mkdir(exist_ok=True)
    (folder / "build").mkdir(exist_ok=True)
    for name in ("trainer", "bosgi"):
        path = folder / "build" / name
        if not path.exists():
            path.symlink_to(ROOT / "build" / name)
    prepare(folder, "cold", keys)
    fast = probe(keys)
    count, pc, op = fast["guard"]
    marker = f"guard {pc:04x} {op:02x} after {count}"
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env["ISKRA_GUARD"] = "1"

    def native(scan):
        with (folder / "cold.trace").open("wb") as trace:
            result = subprocess.run(
                [PERF / "edges", "1", str(len(keys)), "cold.keys", "1", "0"],
                cwd=folder,
                env=env | ({"ISKRA_SCAN": "1"} if scan else {"ISKRA_READS": "1"}),
                input=rom_image(),
                stdout=trace,
                stderr=subprocess.PIPE,
                timeout=600,
                check=True,
            )
        if marker not in result.stderr.decode():
            raise ValueError("guard moved")

    native(True)
    rows = []
    options = []
    for n, mode in enumerate(MODES, 1):
        scan = folder / f"branch{n}.native"
        log = scan.read_text()
        scan.replace(folder / f"{mode}.scan")
        cycle = re.search(r"^cycle (\d+) (\d+) (\w+) (\d+)$", log, re.MULTILINE)
        wait = re.search(r"wait (....) after (\d+)", log)
        unsupported = re.search(r"unsupported (\d+) (....) (\d+)", log)
        if unsupported:
            limit = int(unsupported[1])
            row = {
                "stop": "unsupported",
                "pc": unsupported[2],
                "status": int(unsupported[3]),
            }
        elif cycle:
            base, length, at, frames = cycle.groups()
            limit = int(base) + 2 * int(length)
            row = {
                "stop": "cycle",
                "start": int(base),
                "period": int(length),
                "pc": at,
                "displayBytes": int(frames),
            }
        elif wait:
            limit = int(wait[2]) - count + 1
            row = {"stop": "wait", "pc": wait[1]}
        else:
            if "progress 10000000 " not in log:
                raise ValueError("unsupported or incomplete capture")
            limit = 10000000
            row = {"stop": "budget"}
        env[f"ISKRA_SUFFIX{n}"] = str(limit)
        options.append(f"+limit{n}={limit}")
        rows.append(row)
    print(label, rows, flush=True)
    (folder / "outcomes.json").write_text(json.dumps(rows, indent=2) + "\n")
    if any(row["stop"] != "cycle" for row in rows):
        raise ValueError((label, "expected two recurrences", rows))
    native(False)
    with (folder / "cold.rtl").open("wb") as log:
        subprocess.run(
            [
                PERF / "fork/Vstartup_integrated",
                "+trainer",
                "+compact",
                "+seed=1",
                "+trace=cold.trace",
                "+coverage=cold.obs",
                "+keys=cold.schedule",
                f"+count={len(keys)}",
                "+checkpoint=0",
                "+expect_guard",
                *options,
            ],
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=3600,
        )
    if "PASS integrated " + marker not in (folder / "cold.rtl").read_text():
        raise ValueError(marker)
    for n, row in enumerate(rows, 1):
        log = (folder / f"branch{n}.rtl").read_text()
        if "PASS integrated startup" not in log:
            raise ValueError("incomplete RTL")
        if row["stop"] == "cycle":
            first, period = row["start"], row["period"]
            events = []
            retired = 0
            with (folder / f"branch{n}.native").open() as stream:
                for line in stream:
                    if line.startswith("trial "):
                        line = " ".join(line.split()[2:])
                    if retired >= first:
                        events.append(line)
                    if line.startswith("R "):
                        retired += 1
                        if retired == first + period:
                            before = events
                            events = []
            if retired != first + 2 * period or before != events:
                raise ValueError("period mismatch")
    return {"contacts": keys, "capture": fast, "results": rows}


def divergence(folder):
    # Align reads/writes by instruction up to the first different successor.
    changed = set()
    retire = 0
    selected = []
    first_write = first_acc = None
    restored = None
    last_store = {}
    reads = []
    history = []
    with (
        (folder / "branch1.native").open() as left,
        (folder / "branch2.native").open() as right,
    ):
        for x, y in zip(left, right):
            a, b = x.split(), y.split()
            if a[:2] != b[:2]:
                raise ValueError((retire, x, y))
            if a[0] == "W":
                last_store[a[1]] = (retire, x.strip(), y.strip())
                if x != y:
                    changed.add(a[1])
                    if first_write is None:
                        first_write = last_store[a[1]]
                elif a[1] in changed:
                    changed.remove(a[1])
                    if not changed and restored is None:
                        restored = retire
            if a[0] == "L" and x != y:
                reads.append((retire, x.strip(), y.strip(), last_store[a[1]]))
            if a[0] != "R":
                continue
            row = (retire, x.strip(), y.strip())
            history.append(row)
            history = history[-4:]
            if x != y and first_acc is None:
                first_acc = row
            if a[2] != b[2]:
                selected = [
                    first_write,
                    reads[0][:3],
                    first_acc,
                    reads[-1][3],
                    reads[-1][:3],
                    *history,
                ]
                break
            retire += 1
    if not selected or not restored:
        raise ValueError("lost divergence")
    return selected, restored


def report(result):
    events, restored = divergence(OUT / "original")
    if [(x, y) for _, x, y in events] != [
        ("W 0001 7d", "W 0001 6d"),
        ("L 0001 7d", "L 0001 6d"),
        ("R 07c3 07c4 1c 1 2", "R 07c3 07c4 2c 1 2"),
        ("W 0006 89", "W 0006 88"),
        ("L 0006 89", "L 0006 88"),
        ("R 070d 070f 67 1 1", "R 070d 070f 67 1 1"),
        ("R 070f 0710 f0 2 1", "R 070f 0710 ef 1 1"),
        ("R 0710 0712 00 2 1", "R 0710 0712 00 1 1"),
        ("R 0712 0714 00 2 1", "R 0712 0716 00 1 1"),
    ]:
        raise ValueError(events)
    if "reduced" not in result or divergence(OUT / "short") != (events, restored):
        raise ValueError("short input changed the causal trace")
    lines = [
        "# ENTIER(−100.01) after the strict guard",
        "",
        "The experimental branches start before $03EA. Offsets count prior suffix retirements.",
        "W and L show address and data. R shows PC, next PC, accumulator, W1 and W2. Levels 1 and 2 mean low and high.",
        "",
        "Offset | Digit-local | Byte-wide",
        "---|---|---",
    ]
    lines += [f"{n} | `{x}` | `{y}`" for n, x, y in sorted(events, key=lambda e: e[0])]
    lines += [
        "",
        f"The first byte difference clears by offset {restored}. At $070F the sum with $67 gives $F0 or $EF. Only $F0 carries out of the low nibble. W2 stays low at $0710. The W1 test at $0712 skips $0714 in the byte-wide branch.",
        "",
        "Trial | State checkpoint | Period | PC | Display bytes over two periods",
        "---|---|---|---|---",
    ]
    for mode, row in zip(MODES, result["results"], strict=True):
        lines.append(
            f"{mode} | {row['start']} | {row['period']} | {row['pc']} | {row['displayBytes']}"
        )
    lines += [
        "",
        "Both native states recur twice. RTL matched both periods. Neither rule establishes physical behavior.",
        "",
        "Reduced contacts",
        "",
        "`" + " ".join(result["reduced"]["contacts"]) + "`",
        "",
    ]
    (OUT / "report.md").write_text("\n".join(lines))


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    for old in ["report.md", "verified.json"]:
        (OUT / old).unlink(missing_ok=True)
    keys, short = discover()
    result = run(keys, "original")
    if keys != short:
        reduced = run(short, "short")
        if [r.get("period") for r in reduced["results"]] == [
            r.get("period") for r in result["results"]
        ]:
            result["reduced"] = reduced
    report(result)
    (OUT / "verified.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
