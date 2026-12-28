"""Replays from the additional applied literature. All samples are virtual."""

import csv
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path

from . import engineering, instruments, international, metallurgy
from .literature_run import APPLIED, OUT, Runs, contacts, link

CONFIG = json.loads(Path("docs/configurations.json").read_text())
GROUPS = (
    "metallurgy",
    "configurations",
    "tallinn",
    "industrial",
    "wood",
    "vnimi",
    "engineering",
    "international",
)


def archive():
    for source in APPLIED.values():
        path = OUT / "extra" / source["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(path)
        if path.suffix == ".html":
            imgs = re.findall('<img [^>]+src="([^"]+)"', path.read_text())
            if len(imgs) != source.get("images", 115) or any(
                not (path.parent / i).read_bytes().startswith(b"\x89PNG") for i in imgs
            ):
                raise ValueError("missing figures")
            if "imageDigest" in source:
                digest = hashlib.sha256(
                    b"".join(
                        hashlib.sha256((path.parent / i).read_bytes()).digest()
                        for i in sorted(imgs)
                    )
                )
                if digest.hexdigest() != source["imageDigest"]:
                    raise ValueError("changed figures")
        print(path, "verified")


def program(
    runs, key, source, title, body, inputs, want, guide, *, adc=False, show=True, kib=4
):
    lines = (
        [f"#Н=>А{i:02d}" for i in range(len(inputs))]
        + ["#" + s for s in body]
        + ["СЧЕТ"]
    )
    values = list(map(str, inputs))
    head = contacts(lines)
    keys = head + contacts(values)
    name = "history-" + key
    screen, paper, _ = runs.run(name, keys, adc=adc, kib=kib)
    output = (
        screen.split(":CЧET ")[-1].split("\r\n")[-1]
        if not inputs
        else screen.rsplit("?", 1)[-1].split("\r\n", 1)[-1]
    )
    if "OШИБKA" in screen or paper or not output.endswith(":"):
        raise ValueError((key, screen))
    got = [float(v) for v in output[:-1].replace("-", " -").split()]
    if len(got) != len(want) or any(
        not math.isclose(x, y, abs_tol=2e-6, rel_tol=1e-4) for x, y in zip(got, want)
    ):
        raise ValueError((name, want, got, screen[-150:]))
    runs.records[-1].update(reference=want, observed=got)
    if show:
        row = APPLIED[source] if source in APPLIED else international.SOURCES[source]
        item = {
            "id": name,
            "title": title,
            "ramKiB": kib,
            "lines": lines,
            "contacts": keys,
            "expected": "Sample output · " + "  ".join(f"{v:.7g}" for v in got),
            "corrections": "Reconstruction · " + guide,
            "source": row["title"],
            "url": link(row),
        }
        if inputs:
            item.update(inputs=values, start=len(head), inputGuide=guide)
        if adc:
            item["adc"] = True
        runs.examples.append(item)


def configurations(runs):
    # Independent reading of the passport, table 5. Device order follows the passport.
    rows = {r[0]: r[1] for r in CONFIG["rows"]}
    for group, mask in [
        (["1256", "007-30 (1)"], "1234567"),
        (["DARO 1154-0454", "015-30", "4.853.529"], "1456"),
        (["001-41", "015-32", "4.853.530-01"], "237"),
        (["Н-306", "015-12 (2)", "4.853.532"], "346"),
        (["015-40", "4.853.530-03"], "5"),
        (["005-36-01", "015-22", "4.853.530-02"], "6"),
        (["015-10", "015-11", "015-99"], "567"),
    ]:
        for device in group:
            if rows.pop(device) != mask:
                raise ValueError(device)
    if rows or CONFIG["processor"]["ramKiB"] != 4:
        raise ValueError(rows)
    data = [1, 2, 4, 5]
    program(
        runs,
        "statistics",
        "grubov",
        "015-40 · sample statistics",
        [
            "(А00+А01+А02+А03)/4=>А04",
            "((А00-А04)^2+(А01-А04)^2+(А02-А04)^2+(А03-А04)^2)/4=>А05",
            "((А00-А04)*(А01-А04)+(А01-А04)*(А02-А04)+(А02-А04)*(А03-А04))/(4*А05)=>А06",
            "0=>А07",
            *[
                stmt
                for i in range(4)
                for stmt in (f"А0{i}>А04ПЕРЕХ М0{i}", "А07+1=>А07", f"М0{i}")
            ],
            "4-А07=>А08",
            "ПЕЧАТЬ(А04,А05,А06,А07,А08,)",
        ],
        data,
        [statistics.mean(data), statistics.pvariance(data), 0.3, 2, 2],
        "Four samples. Mean, population variance, lag-one correlation and counts at or below and above the mean. Uses П7 arithmetic.",
    )


def measurement(runs, group):
    events = instruments.trials()
    if group == "tallinn":
        body = [
            "2*А00+2=>А04",
            "2*А01+2=>А05",
            "2*А02+2=>А06",
            "2*А03+2=>А07",
            "ПЕЧАТЬ(А04,А05,А06,А07,)",
        ]
        values = [e[1] for e in events["sweep"] if e[0] == "read"][-4:]
        for kib in (4, 32):
            target = runs if kib == 4 else Runs()
            program(
                target,
                "sweep" + ("" if kib == 4 else "-32"),
                "tallinn",
                "Tallinn · instrument sweep",
                body,
                [1, 2, 3, 4],
                values,
                "Four settings. A virtual counter returns twice each setting plus two.",
                show=kib == 4,
                kib=kib,
            )
            if kib == 32:
                runs.records[-1]["functional32"] = target.records[-1]
    else:
        samples = [e[3] for e in events["industrial"] if e[2] == "sample"]
        program(
            runs,
            "controller",
            "r50",
            "Machine tool · four ADC words",
            [
                "256*А00+А01=>А08",
                "256*А02+А03=>А09",
                "256*А04+А05=>А10",
                "256*А06+А07=>А11",
                "ПЕЧАТЬ(А08,А09,А10,А11,)",
            ],
            list(range(8)),
            samples,
            "Four simulated measurements as high and low bytes. The byte order is a fixture choice.",
        )
    init = ["СЕЛЕКТ(1,0,10)", "СЕЛЕКТ(12,32,0)", "32=>И12", "11=>И14", "32=>И13", "F07"]
    if group == "tallinn":
        extra = ["F08", "ПЕЧАТЬ(И15,)"]
    else:
        extra = [
            "ВВОДМ(,,,СА00,2)",
            "STR(СА00,3,2)=>СА04",
            "F02(СА04,1,А01,1,50)",
            "ПЕЧАТЬ(А01,)",
        ]
    program(
        runs,
        group + "-device",
        "r50" if group == "industrial" else group,
        "Device check",
        init + extra,
        [],
        [2],
        "",
        adc=True,
        show=False,
    )
    s, _, _ = runs.run(group + "-absent", runs.records[-1]["contacts"])
    if "OШИБKA 43" not in s:
        raise ValueError(s)
    runs.records[-1]["diagnostic"] = "43"


def fit(mesh, retained, *, cumulative=True):
    if (
        len(mesh) != 4
        or len(retained) != 4
        or mesh != sorted(mesh)
        or any(not math.isfinite(v) or v <= 0 for v in mesh + retained)
        or sum(retained) >= 100
        or len(set(mesh)) != 4
    ):
        raise ValueError("invalid sieve data")
    x = list(map(math.log, mesh))
    y = [
        math.log(math.log(100 / (sum(retained[i:]) if cumulative else retained[i])))
        for i in range(4)
    ]
    mx, my = statistics.mean(x), statistics.mean(y)
    n = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    intercept = my - n * mx
    return n, 1000 * math.exp(intercept)


def wood(runs):
    body = []
    for i in range(4):
        total = "+".join(f"А0{j}" for j in range(4 + i, 8))
        body.extend([f"А0{i}LN=>А1{i}", f"((100/({total}))LN)LN=>А2{i}"])
    body += [
        "А10+А11+А12+А13=>А00",
        "А20+А21+А22+А23=>А01",
        "А10*А20+А11*А21+А12*А22+А13*А23=>А02",
        "А10^2+А11^2+А12^2+А13^2=>А03",
        "(4*А02-А00*А01)/(4*А03-А00^2)=>А04",
        "1000*((А01-А04*А00)/4)EXP=>А05",
        "ПЕЧАТЬ(А04,А05,)",
    ]
    with open("examples/wood.csv") as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            values = list(row.values())[1:]
            numbers = list(map(float, values))
            mesh, residue = numbers[:4], numbers[4:8]
            want = fit(mesh, residue)
            program(
                runs,
                "wood-" + str(i),
                "wood",
                "Sieve fit · " + row["sample"],
                body,
                values[:8],
                want,
                "Four ascending openings in µm, then four retained percentages. Outputs n and 1000b.",
            )
            runs.records[-1].update(
                printed=values[8:],
                individual=fit(mesh, residue, cumulative=False),
                nearest=[
                    round(x, len(y.split(".")[1])) for x, y in zip(want, values[8:])
                ],
                truncated=[
                    math.trunc(x * 10 ** len(y.split(".")[1]))
                    / 10 ** len(y.split(".")[1])
                    for x, y in zip(want, values[8:])
                ],
                residual=[a - b for a, b in zip(want, numbers[8:])],
                cumulative=[sum(residue[j:]) for j in range(4)],
            )


def survey(runs):
    # Three points, two intervals. Elevations and corrected horizontal lengths in metres.
    body = [
        "А00-А03=>А10",
        "А01-А04=>А11",
        "А02-А05=>А12",
        "(А11-А10)/А06=>А13",
        "(А12-А11)/А07=>А14",
        "2*(А14-А13)/(А06+А07)=>А15",
        "А06+А07-А08-А09=>А16",
        "(А08-А06)/А06=>А17",
        "(А09-А07)/А07=>А18",
        "ПЕЧАТЬ(А10,А11,А12,)",
        "ПЕЧАТЬ(А13,А14,А15,)",
        "ПЕЧАТЬ(А16,А17,А18,)",
    ]
    for i, (after, lengths, want) in enumerate(
        [
            (
                [100, 99.9, 99.5],
                [10.1, 19.8],
                [0, 0.1, 0.5, 0.01, 0.02, 1 / 1500, 0.1, 0.01, -0.01],
            ),
            ([100, 100, 100], [10, 20], [0] * 9),
            ([100, 100.1, 100.3], [10, 20], [0, -0.1, -0.3, -0.01, -0.01, 0, 0, 0, 0]),
        ]
    ):
        program(
            runs,
            "survey" + (str(i) if i else ""),
            "vnimi",
            "Survey · three markers",
            body,
            [100] * 3 + after + [10, 20] + lengths,
            want,
            "Two sets of three heights, then two pairs of corrected lengths (m). Settlement, slopes, curvature, end displacement and strains.",
            show=i == 0,
        )


def verify(group, compare=False):
    runs = Runs(compare)
    if group == "metallurgy":
        metallurgy.verify(runs, APPLIED["lpi-metallurgy-1988"])
    elif group == "configurations":
        configurations(runs)
    elif group in ("industrial", "tallinn"):
        measurement(runs, group)
    elif group == "wood":
        wood(runs)
    elif group == "engineering":
        engineering.verify(runs, program)
    elif group == "international":
        international.verify(runs, program)
    elif group == "vnimi":
        survey(runs)
    else:
        raise ValueError(group)
    runs.save(group)


def result_columns(record):
    expected = record.get("diagnostic")
    if not expected:
        return record["reference"], record["observed"]
    if expected.startswith("!"):
        codes = [
            line.strip()
            for line in record["screen"].splitlines()
            if line.startswith("!") and "ERROR" in line
        ]
    else:
        codes = re.findall(r"OШИБKA (\d+)\r", record["screen"])
    if codes != [expected]:
        raise ValueError((record["id"], codes))
    return expected, codes[0]


def report():
    lines = [
        "# Applied studies",
        "",
        "Scenario | Reference or expected error | ROM | Comparison",
        "---|---|---|---",
    ]
    data = {}
    for group in GROUPS:
        records = json.loads((OUT / (group + ".json")).read_text())["runs"]
        data[group] = records
        for r in records:
            if not r["circuit"]:
                raise ValueError(r["id"])
            note = "matched"
            if "functional32" in r:
                note += " + 32 KiB native"
            if "functional64" in r:
                note += " + 64 KiB native"
            if "printed" in r:
                note += f" · printed {r['printed']} · residual {r['residual']} · nearest {r['nearest']} · truncated {r['truncated']} · individual {r['individual']}"
            expected, observed = result_columns(r)
            lines.append(f"{r['id']} | {expected} | {observed} | {note}")
    (OUT / "applied.md").write_text("\n".join(lines) + "\n")
    (OUT / "applied.json").write_text(
        json.dumps({"runs": data, **exhibits()}, ensure_ascii=False, indent=2) + "\n"
    )


def exhibits():
    wood = json.loads((OUT / "wood.json").read_text())["runs"]
    return {
        "configurations": CONFIG,
        "engineering": engineering.exhibits(),
        "laboratory": international.exhibits(),
        "traces": instruments.trials(),
        "fits": {
            r["id"]: {
                k: r[k] for k in ("printed", "reference", "observed", "cumulative")
            }
            for r in wood
        },
    }


if __name__ == "__main__":
    if sys.argv[1] == "archive":
        archive()
    elif sys.argv[1] == "report":
        report()
    else:
        for group in GROUPS if sys.argv[1] == "all" else [sys.argv[1]]:
            verify(group, "--circuit" in sys.argv)
