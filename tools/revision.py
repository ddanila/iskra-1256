"""Audit 5.282.171 connector routes without changing the .351 model."""

import csv
import json
from pathlib import Path
import subprocess
import sys

OUT = Path("build/revision")
CONTROL = {"avdc_t1", "iv_t2", "ii_t1_n", "p3_v_n", "period_hold", "p3_dc_n"}
FLAGS = CONTROL | {"w0", "w1", "w2", "write_w", "set1", "clear1", "set2", "clear2"}


def high_contacts():
    # Keep one-sided entries visible. Never join separate assemblies by name.
    with open("docs/revision-high.csv") as f:
        rows = list(csv.DictReader(f))
    result = {}
    for sheet, root in (("171", "X13:30"), ("170", "X1:35")):
        graph = {
            r["contact"]: set(r["links"].split()) for r in rows if r["sheet"] == sheet
        }
        # X17:9 and X17:31 both appear to say R1:1. Record the
        # conflict instead of inferring a short between different signals.
        resistor = sorted(a for a, b in graph.items() if "R1:1" in b)
        for a in resistor:
            graph[a].remove("R1:1")
        one_way = []
        for a, links in graph.items():
            for b in links:
                if a not in graph.get(b, set()):
                    one_way.append([a, b])
        for a, b in one_way:
            graph.setdefault(b, set()).add(a)
        seen = set()
        todo = [root]
        while todo:
            node = todo.pop()
            if node not in seen:
                seen.add(node)
                todo.extend(graph[node])
        if seen != {
            r["contact"] for r in rows if r["sheet"] == sheet and r["line"] != "8/16"
        } or any("X11:" in n for n in seen):
            raise ValueError(graph)
        result[sheet] = dict(
            component=sorted(seen),
            resistorEntries=resistor,
            oneSided=sorted(one_way),
            driver=None,
        )
    return result


def routes():
    with open("docs/signals.csv") as f:
        baseline = {
            r["signal"]: {
                c.split("/")[0] for c in (r["driver"] + " " + r["receivers"]).split()
            }
            for r in csv.DictReader(f)
        }
    seen = set()
    rowmap = {}
    assigns = []
    with open("docs/revision-932.csv") as f:
        for r in csv.DictReader(f):
            name = r["function"]
            near, far = r["near"], r["far"]
            board, pin = near.split(":")
            dest, contact = far.split(":")
            net = int(r["board_net"])
            if (
                name in rowmap
                or not r["scans"]
                or {near, far} & seen
                or int(pin) != net % 100
                or net // 100 != (1 if int(board[1:]) % 2 else 2)
                or r["return_pin"] != pin
            ):
                raise ValueError(r)
            seen.update((near, far))
            if name.startswith(("AP", "AMP", "ROM")):
                prefix = name.rstrip("0123456789")
                if int(contact) != int(name[len(prefix) :]) + (
                    32 if prefix == "ROM" else 16
                ):
                    raise ValueError(r)
            rowmap[name] = r
            if name in FLAGS:
                if name in baseline and baseline[name] != {near, far}:
                    raise ValueError(r)
                continue
            ram = name == "lane" or name.startswith("AMP")
            if board not in (("X3", "X4") if ram else ("X11",)) or dest != (
                "X23" if ram else "X13"
            ):
                raise ValueError(r)
            nodes = [
                f"p{2 if ram else 6}[{net}]",
                f"{board.lower()}[{pin}]",
                f"{dest.lower()}[{contact}]",
            ]
            if name.startswith("ROM"):
                nodes.reverse()
            assigns.extend(f"assign {b} = {a};" for a, b in zip(nodes, nodes[1:]))
    expected = (
        FLAGS
        | {"lane", "command"}
        | {
            f"{prefix}{n}"
            for prefix, last in (("AP", 13), ("AMP", 15), ("ROM", 8))
            for n in range(1, last + 1)
        }
    )
    if rowmap.keys() != expected:
        raise ValueError(expected ^ rowmap.keys())
    (OUT / "routes.svh").write_text("\n".join(assigns) + "\n")
    return rowmap


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    records = routes()
    checks = ["settled", "AP7", "lane", "missing-reply", "pointer-capture", "ROM6"]
    script = "read_verilog -sv -Ibuild/revision rtl/p6.sv build/research/address.sv rtl/flags.sv formal/rtl/revision.sv; prep -top revision -flatten; "
    for n, name in enumerate(checks):
        switch = "-falsify" if n else "-verify"
        script += f"sat {switch} -set fault {n} -prove mismatch 0 -show-inputs -dump_json {OUT}/{name}.json; "
    subprocess.run(["yosys", "-ql", OUT / "sat.log", "-p", script], check=True)
    report = dict(
        profile="3.030.003 / 5.282.171",
        routes=records,
        high=high_contacts(),
        unresolved=[
            "X13:30 driver",
            "R1:1 duplicate at X17:9 and X17:31",
            "15рАП and 16рАП straps",
            "D10 clock phase",
            "RAM enables and pull levels",
        ],
        controls=checks[1:],
        romKnownMask="3fff",
    )
    if "--replay" in sys.argv:
        for label in ("flag-report", "p7-flags", "trainer-flags", "sparse-flags"):
            data = json.loads(Path(f"build/accuracy/{label}.json").read_text())
            report[label] = (
                data
                if label == "flag-report"
                else {
                    trial: {
                        key: {
                            k: r[k]
                            for k in ("pc", "reason", "captures", "masked")
                            if k in r
                        }
                        for key, r in runs.items()
                    }
                    for trial, runs in data.items()
                }
            )
    path = OUT / ("report.json" if "--replay" in sys.argv else "routes.json")
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(path)


if __name__ == "__main__":
    main()
