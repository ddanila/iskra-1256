"""Generate reproducible museum evidence from fresh traces."""

import csv
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .console import command, encode
from .p7 import acquisition_evidence

OUT = Path("build/accuracy")
PROFILE = Path("build/isa-profile")
BROWSER = Path("build/browser")


def probes():
    flow = OUT / "integration.flow"
    flow.write_bytes(b"")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_media.py",
        ],
        env=dict(env, ISKRA_TEST_FLOW=str(flow)),
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_compatibility.py",
        ],
        env=dict(env, ISKRA_FLOW=str(flow)),
        check=True,
    )
    attempts = []
    for fmt in (40, 50):
        sign = 128 if fmt == 40 else 32768
        for value in (0, 1, -1, sign - 1, 1 - sign, sign):
            literal = str(abs(value)) + ("ЗН" if value < 0 else "")
            source = f"#СЕЛЕКТ(1,8,16)\n#{literal}=>А00\n#F03(А00,1,СА00,1,{fmt})\n#ПЕЧАТЬ(СА00,)\nСЧЕТ"
            tail = OUT / f"f03-{fmt}-{value}.csv"
            p = subprocess.run(
                command(),
                check=False,
                input=b"".join(map(encode, source.splitlines())),
                capture_output=True,
                timeout=10,
                env=dict(
                    env, ISKRA_TAIL="1", ISKRA_TRACE=str(tail), ISKRA_FLOW=str(flow)
                ),
            )
            target = (
                (abs(value) + (sign if value < 0 else 0))
                .to_bytes(fmt // 10 - 3, "big")
                .hex()
                if abs(value) < sign
                else None
            )
            attempts.append(
                {
                    "value": value,
                    "fmt": fmt,
                    "expected": target,
                    "stderr": p.stderr.decode(),
                }
            )
            assert p.returncode and b"pc=22ff" in p.stderr, attempts[-1]
    save(OUT / "f03.json", attempts)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def coverage():
    valid = Path("build/functional/valid.bin").read_bytes()
    roles = defaultdict(Counter)
    edges = defaultdict(set)
    for source, path in [
        ("catalog", PROFILE / "p7.flow"),
        ("integration", OUT / "integration.flow"),
    ]:
        for line in path.read_text().splitlines():
            tag, a, b = line.split()
            if tag == "R":
                roles[int(a)][source] |= int(b)
            else:
                edges[int(b)].add(int(a))
    # Static candidates from observed instruction starts. Preserve both
    # possible banks for calls. Do not invent dispatch table lengths.
    rom = Path("build/functional/p7.bin").read_bytes()
    with Path("build/asm/isa.tsv").open() as f:
        sizes = [int(row["size"]) for row in csv.DictReader(f, delimiter="\t")]
    candidates = defaultdict(list)
    for start, uses in roles.items():
        if not any(role & 1 for role in uses.values()):
            continue
        op = rom[start]
        page = start & 0x3F00
        arg = rom[page | ((start + 1) & 255)]
        if op < 32:
            for bank in (0, 8192):
                candidates[bank + 256 * op + arg].append([start, "possible call"])
        if 44 <= op <= 47:
            candidates[page + arg].append([start, "branch"])
        if op not in (47, 48, 59):
            candidates[page | ((start + sizes[op]) & 255)].append(
                [start, "return" if op < 32 else "next"]
            )
    block = {}
    for pc, v in enumerate(valid):
        if v == 1:
            continue
        block[f"{pc:04x}"] = {
            "kind": "experimental" if v else "hole",
            "roles": roles[pc],
            "observedFrom": sorted(edges[pc]),
            "candidates": candidates[pc],
            "previous": roles[pc - 1],
        }
    save(OUT / "p7-map.json", block)
    unseen = [
        a for a, r in block.items() if r["kind"] == "experimental" and not r["roles"]
    ]
    print("Unreached", unseen)
    return {
        "experimental": valid.count(2),
        "holes": valid.count(0),
        "unreached": unseen,
        "catalog": sum(
            bool(roles[i]["catalog"]) for i, v in enumerate(valid) if v == 2
        ),
    }


def timing(sessions):
    from .isa_profile import measure

    timed = dict(sessions)
    keys = b"".join(
        encode(s) for s in Path("software/factory-03.txt").read_text().splitlines()
    )
    for name, contacts in [
        ("p7 boot", []),
        ("trainer boot", []),
        ("factory-03", keys.decode().split()),
    ]:
        counts, _ = measure({"id": name, "contacts": contacts}, name == "trainer boot")
        timed[name] = {"counts": counts}
    with open("build/asm/isa.tsv") as f:
        costs = [
            r["microseconds"].split("-") for r in csv.DictReader(f, delimiter="\t")
        ]
    rows = {}
    for name, item in timed.items():
        fields = (PROFILE / (name + ".samples")).read_text().splitlines()[-1].split()
        assert len(fields) == 9 and fields[0] == "@"
        stats = dict(
            zip(
                [
                    "polls",
                    "blocked",
                    "requested",
                    "armed",
                    "consumed",
                    "idleFive",
                    "otherTrainerWait",
                    "keyboardIRQ",
                ],
                map(int, fields[1:]),
            )
        )
        times = [
            sum(
                round(10 * float(costs[int(k[:2], 16)][i])) * v
                for k, v in item["counts"].items()
            )
            / 10
            for i in (0, -1)
        ]
        rows[name] = dict(retired=sum(item["counts"].values()), manualUs=times, **stats)
    save(OUT / "timing.json", rows)
    assert rows["pong"]["keyboardIRQ"] and rows["trainer boot"]["idleFive"]
    return rows


def main():
    probes()
    manifest = json.loads((BROWSER / "machine.json").read_text())
    sessions = json.loads((PROFILE / "sessions.json").read_text())
    vectors = json.loads((OUT / "vectors.json").read_text())
    assert set(sessions) == {
        p["id"] for bank in (manifest, manifest["trainer"]) for p in bank["programs"]
    }
    assert (
        hashlib.sha256((BROWSER / "iskra.wasm").read_bytes()).hexdigest()
        == manifest["sha256"]
    )
    report = {k: manifest[k] for k in ("research", "core", "hardware", "sha256")}
    for k, repo in [
        ("research", "."),
        ("core", "third_party/dac-emulation"),
        ("hardware", "third_party/hardware"),
    ]:
        assert (
            report[k]
            == subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"])
            .decode()
            .strip()
        ), k
    report["schematics"] = (
        subprocess.check_output(
            ["git", "-C", "third_party/schematics", "rev-parse", "HEAD"]
        )
        .decode()
        .strip()
    )
    report["manifest"] = hashlib.sha256(
        (BROWSER / "machine.json").read_bytes()
    ).hexdigest()
    rows = subprocess.check_output(
        ["build/asm/assembler", "--isa", "--experimental"], text=True
    ).splitlines()
    report["encodings"] = list(csv.DictReader(rows, delimiter="\t"))
    assert len(report["encodings"]) == 256
    stats = timing(sessions)
    retired = sum(stats[k]["retired"] for k in sessions)
    cold = {}
    for name in ("p7", "sparse", "trainer"):
        runs = json.loads((OUT / (name + ".json")).read_text())
        cold[name] = runs["unknown power"]
    reach = coverage()
    assert (
        reach["experimental"] == manifest["experimental"]
        and reach["holes"] == manifest["unresolved"]
    )
    flags = json.loads((OUT / "flag-report.json").read_text())
    loops = json.loads((OUT / "decimal-report.json").read_text())
    decoder = json.loads((OUT / "decode.json").read_text())
    for row in report["encodings"]:
        code = row["opcode"].lower()
        if code in decoder:
            assert (decoder[code]["handling"] == "trap") == (row["form"] == "unknown")
    assert loops["loops"] == sum(
        n for key, n in vectors["decimal"].items() if key.endswith("W2 alternative")
    )
    report.update(
        circuit={
            "library": json.loads(
                Path("build/circuit/library/results.json").read_text()
            ),
            **{
                key: json.loads((Path("build/circuit") / (key + ".json")).read_text())
                for key in ("boots", "matrix")
            },
        },
        flagTrials=flags,
        decimalLoops=loops,
        decimalTraces=json.loads((OUT / "loops.json").read_text()),
        decodeAudit=decoder,
        undocumented=json.loads(Path("build/undocumented/report.json").read_text()),
        version=1,
        sessions=len(sessions),
        retired=retired,
        coverage=reach,
        acquisitions=acquisition_evidence(),
        cold=cold,
        opcodes=len({k[:2] for s in sessions.values() for k in s["counts"]}),
        vectors=vectors["hdl"],
        decimal=vectors["decimal"],
        timing={
            k: stats[k]
            for k in (
                "p7 boot",
                "trainer boot",
                "factory-03",
                "factory-keyboard",
                "pong",
            )
        },
    )
    save(BROWSER / "accuracy.json", report)
    lines = [
        "# Iskra CPU comparison",
        "",
        f"{len(sessions)} sessions, {retired:,} retired instructions.",
        f"{vectors['hdl']} distinct datapath and condition checks.",
        "",
        "| Image | Captures | RAM transactions | Last PC | Boundary |",
        "|---|---:|---:|---|---|",
    ]
    for name, r in cold.items():
        lines.append(
            f"| {name} | {r['captures']} | {r['transactions']} | {r['pc']} | {r['reason']} |"
        )
    lines += [
        "",
        f"The combined trial aligns known flags on {flags['48']['powerRuns']} П7 power runs.",
        f"Replayed {loops['loops']} decimal cases through RET. See loops.json and docs/flags.md.",
        "The original comparison remains available in p7.json.",
        "Time estimates exclude refresh and external waits. See timing.json.",
        "",
        f"Reconstructed bytes without reads {reach['unreached']}.",
        "",
        f"Research {report['research']}, core {report['core']}, drawings {report['hardware']}.",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
