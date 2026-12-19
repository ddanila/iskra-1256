"""Trainer dictionary coverage from ordered native retirement observations."""

import json
import os
import random
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import islice, product
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_block
from .circuit_library import printer_settings
from .console import display, encode
from .trainer import BUILD, contacts

OUT = Path("build/firmware-words")
EOF_RUN = {
    "id": "dictionary-eof",
    "image": "trainer",
    "ramKiB": 4,
    "contacts": ["27"],
    "emptyTape": True,
}


CONTROL = dict(
    EOF_RUN,
    id="dictionary-disconnected",
    emptyTape=False,
    disconnected=True,
    retired=3058,
)


def batch(runs):
    """C = caller input, S = selection, L/O = directory reads, R = completed text."""
    lines = [
        "{} {} {} {} {}".format(
            r["ramKiB"],
            int(r.get("emptyTape", False)),
            int(not r.get("printerDisconnected")),
            r.get("limit", 600000000),
            ("daro=" + printer_settings(r) + " " if "daro" in r else "")
            + (f"p12={trainer_block.settings(r)} block={trainer_block.input_block(r).hex()} " if "p12" in r else "")
            + " ".join(r["contacts"]),
        )
        for r in runs
    ]
    data = (BUILD / "rom.bin").read_bytes() + (BUILD / "valid.bin").read_bytes()
    output = subprocess.check_output(
        ["build/functional/dictionary"], input=data + ("\n".join(lines) + "\n").encode()
    )
    for run, line in zip(runs, output.decode().splitlines(), strict=True):
        *events, status, n = line.split()
        yield run, events, status, int(n)


def keys(text):
    return [f"{k:02x}" for k in contacts(text)]


def probes():
    codes = [f"{k + s:02x}" for k in range(107) for s in (0, 128)]
    # Exercise all 107 contacts in both shift states, including underscore.
    for n in (1, 2):
        yield from product(codes, repeat=n)
    rng = random.Random(1256)
    prefixes = [
        "PROGRAM\n",
        "BEGIN\n",
        "PROGRAM\nPR",
        "PROGRAM\nWRITE(7,1)\n1FORMAT(2HPR)\nEND$$",
        "PROGRAM\nSTOP\nEND$$",
        "BEGIN\nEND$$",
        "PR",
        "<EDIT>",
        "<DEBUG>",
        "<LINE>",
        "<RECALL>",
        "<SUPPRES>",
        "<LIST>",
        "PROGRAM\nCOMMENT",
    ]
    actions = [
        "<DISPLAY>",
        "<LIST>",
        "<RUN>",
        "<EDIT>",
        "<DEBUG>",
        "<CHAR>",
        "<TRAN>",
        "<EXEC>",
        "<RECALL>",
        "<DELETE>",
        "<ENTER>",
    ]
    while True:
        yield (
            *keys(rng.choice(prefixes)),
            *rng.choices(codes, k=rng.randint(1, 4)),
            *keys(rng.choice(actions)),
        )


def scan(group):
    cases = [{"contacts": k, "ramKiB": 4, "limit": 200000} for k in group]
    return list(batch(cases))


def search_pr():
    control, shifted, underscore = batch(
        [{"contacts": [k], "ramKiB": 4} for k in ("63", "df", "20")]
    )
    if (
        "R2188:e0" not in control[1]
        or "R2188:f3" not in shifted[1]
        or not all(
            r[2] == "idle" and "Ldf" not in r[1] for r in (control, shifted, underscore)
        )
    ):
        raise ValueError((control, shifted, underscore))
    rom = (BUILD / "rom.bin").read_bytes()
    if any(0xDF in rom[base : base + 107] for base in (0xE00, 0xE80)):
        raise ValueError("direct PR mapping found")
    seen = set()

    def unique():
        for k in probes():
            if k not in seen:
                seen.add(k)
                yield k

    it = unique()
    stages = {}
    growth = []
    totals = Counter()
    hits = []
    with ThreadPoolExecutor(6) as pool:
        for _ in range(10):
            before = len(stages)
            for group in pool.map(scan, [list(islice(it, 500)) for _ in range(20)]):
                for run, events, status, n in group:
                    totals[status] += 1
                    for event in events:
                        stages.setdefault(event, run["contacts"])
                    if any(e in ("Ldf", "Odf") or e.endswith(":df") for e in events):
                        hits.append([run, events, status, n])
            growth.append(len(stages) - before)
            print(len(seen), growth[-1], dict(totals), len(hits), flush=True)
    (OUT / "pr.json").write_text(
        json.dumps(
            {
                "program": control,
                "shifted": shifted,
                "underscore": underscore,
                "results": totals,
                "newEventsPer10000": growth,
                "first": stages,
                "hits": hits,
            },
            indent=2,
        )
        + "\n"
    )


def validate_eof(trace, output):
    if not output.endswith(b"!0022 END OF FILE\r\n\x01"):
        raise ValueError("unexpected TAPE display")
    # Ordered call path with polling loops omitted. Verify the return independently.
    path = [
        (0x1506, 0x1572),
        (0x1573, 0x1F36),
        (0x1F59, 0x1F5D),
        (0x1F38, 0x1F3A),
        (0x15AF, 0x15B1),
        (0x1508, 0x15B2),
        (0x15B2, 0x15B4),
        (0x15B6, 0xD89),
        (0xDAF, 0xCE7),
        (0xCE7, 0xB6F),
        (0xCEA, 0xBB2),
        (0xDE9, 0x15B8),
        (0x15B8, 0x156F),
    ]
    reads = []
    counts = Counter()
    watch = {pc for pc, _ in path} | {
        0x158A,
        0x15A5,
        0x15A0,
        0x1564,
        0xB71,
        0xBBB,
        0xA07,
        0xB01,
    }
    prefixes = tuple(f"{pc} ".encode() for pc in watch)
    step = 0
    with trace.open("rb") as stream:
        for line in stream:
            if not line.startswith(prefixes):
                continue
            pc, dest, kind, a, _, sp, new, *data = map(int, line.split())
            counts[pc] += 1
            if step < len(path) and (pc, dest) == path[step]:
                if pc in (0x15B6, 0xDAF, 0xCE7) and (a & 255) != (
                    0x12 if pc == 0x15B6 else 0xCF
                ):
                    raise ValueError("dictionary selection changed")
                if (pc == 0x15B6 and (sp, new) != (3, 4)) or (
                    pc == 0xDE9 and (sp, new) != (4, 3)
                ):
                    raise ValueError("diagnostic stack changed")
                step += 1
            if pc == 0x15A5:
                addr = counts[pc] - 1
                if data[-5:] != [1, addr if addr < 24 else addr + 8, 255, data[-2], 0]:
                    raise ValueError("transfer write changed")
            if pc == 0x158A and (a & 255, data[:2]) != (13, [8, 0]):
                raise ValueError("unexpected device input")
            if pc == 0x1564 and (dest, data[:2]) != (0x156F, [0x1568, 0x6F]):
                raise ValueError("transfer status changed")
            if step >= 8 and kind == 4:
                reads.append((pc, *data[:2]))
    expected = [(0xB71, 0xB84, 11), (0xBBB, 0xBCE, 0x2D)] + [
        (0xA07, 0xA2D + i, b) for i, b in enumerate(b"END OF FILE")
    ]
    if (
        step != len(path)
        or reads != expected
        or counts[0x158A] != 4089
        or counts[0x15A0] != 4088
        or counts[0x15A5] != 4088
        or counts[0x1564] != 4090
    ):
        raise ValueError((step, reads, counts))


def media_controls():
    """Generate genuine П7 media to bound the logical adapter comparison."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    terminal = "build/functional/terminal"
    with TemporaryDirectory() as folder:
        tape = Path(folder) / "program.tap"
        subprocess.run(
            [terminal, "build/functional/p7.bin", "build/functional/valid.bin"],
            env=dict(env, ISKRA_TAPE_OUT=str(tape)),
            input=encode("#9+3=>А00") + encode("ВЫВОДП(,)"),
            capture_output=True,
            check=True,
        )
        program = tape.read_bytes()
        if len(program) < 512 or len(program) % 256:
            raise ValueError("unexpected П7 recording")
        results = {}
        for name, contacts, data in [
            ("empty-twice", "27 27", b""),
            ("record", "29", b""),
            ("record-then-tape", "29 27", b""),
            ("zero-zone", "27", bytes(256)),
            ("p7", "27", program),
            ("two-p7", "27", program * 2),
            ("missing-zone", "27", program[:-256]),
            ("partial", "27", program[:-1]),
        ]:
            source = Path(folder) / "input.tap"
            source.write_bytes(data)
            device = (
                {"ISKRA_TAPE_IN": str(source)}
                if data
                else {"ISKRA_TAPE_OUT": str(Path(folder) / name)}
            )
            p = subprocess.run(
                [terminal, BUILD / "rom.bin", BUILD / "valid.bin"],
                env=dict(env, ISKRA_TRAINER="1", **device),
                input=contacts.encode(),
                capture_output=True,
                timeout=30,
                check=False,
            )
            results[name] = {
                "contacts": contacts,
                "bytes": len(data),
                "status": p.returncode,
                "screen": p.stdout.decode("ascii", "replace")[-200:],
                "stop": p.stderr.decode()[:200],
            }
            expected = {
                "empty-twice": p.returncode == 0
                and p.stdout.count(b"!0022 END OF FILE") == 2,
                "record": p.returncode == 0 and b"!0145 ERROR" in p.stdout,
                "partial": p.returncode == 2 and b"256-byte zones" in p.stderr,
            }
            if not expected.get(
                name, p.returncode == 1 and b"instruction limit" in p.stderr
            ):
                raise ValueError(results[name])
        (OUT / "media.json").write_text(json.dumps(results, indent=2) + "\n")


def search_eof():
    from .firmware_search import profile

    output = []
    for run in [CONTROL, EOF_RUN]:
        fresh, events = profile(run, OUT / (run["id"] + ".trace"))
        if not events:
            raise ValueError(run)
        output.append(fresh)
    (OUT / "eof.json").write_text(json.dumps(output, indent=2) + "\n")
    print(output)
    media_controls()


def report(discoveries, totals=None):
    from .trainer_coverage import fixed

    rom = (BUILD / "rom.bin").read_bytes()
    entries = {}
    for token in range(0xBE, 0xFD):
        length = 0xB00 + ((token + 0xB5) & 255)
        offset = 0xB00 + token - 1
        start = (0xA00 if token <= 0xEE else 0xB00) + rom[offset]
        entries[token] = {
            "token": token,
            "lengthSlot": length,
            "offsetSlot": offset,
            "start": start,
            "size": rom[length],
            "text": display(rom[start : start + rom[length]]),
            "lengths": 0,
            "offsets": 0,
            "selections": 0,
            "count": 0,
            "first": None,
            "callers": {},
            "replays": [],
        }
    fields = {"L": "lengths", "O": "offsets", "S": "selections", "R": "count"}
    replay_ids = {r["id"] for r in discoveries}
    runs = [
        {"id": c.name, "ramKiB": c.ram, "contacts": c.stream() if k is None else k}
        for c, k in fixed()
    ] + discoveries
    for run, events, status, n in batch(runs):
        name = run["id"]
        if status != "idle" or n != (totals[name] if totals else run.get("retired", n)):
            raise ValueError((name, status, n))
        for event in events:
            if event[0] == "C":
                continue
            token = int(event[1:].split(":")[-1], 16)
            if token not in entries:
                continue
            item = entries[token]
            item[fields[event[0]]] += 1
            if event[0] == "R":
                caller = int(event[1:].split(":")[0], 16)
                item["callers"].setdefault(caller, name)
                item["first"] = item["first"] or name
                if name in replay_ids and name not in item["replays"]:
                    item["replays"].append(name)
    if discoveries:
        missing = [k for k, v in entries.items() if not v["count"]]
        eof = entries[0xCF]
        pr = entries[0xDF]
        if (
            missing
            or "token-tail-pr" not in pr["replays"]
            or 0x2188 not in pr["callers"]
            or eof["callers"] != {0x15B6: EOF_RUN["id"]}
            or eof["text"] != "END OF FILE"
            or pr["text"] != "PR"
            or pr["start"] != entries[0xE0]["start"] + 1
        ):
            raise ValueError(("trainer dictionary coverage changed", missing, eof, pr))
    rows = list(entries.values())
    for item in rows:
        item["shared"] = [
            other["token"]
            for other in rows
            if other is not item
            and max(item["start"], other["start"])
            < min(item["start"] + item["size"], other["start"] + other["size"])
        ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dictionary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    )
    lines = [
        f"# Trainer dictionary · {sum(bool(r['count']) for r in rows)}/63 rendered across {len(runs)} sessions",
        "",
        "|Token|Text|Length slot|Offset slot|Start|Length reads|Offset reads|Selections|Complete|First session|",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            "|{token:02X}|`{text}`|{lengthSlot:04X}|{offsetSlot:04X}|{start:04X}|{lengths}|{offsets}|{selections}|{count}|{first}|".format(
                **r
            )
        )
    (OUT / "dictionary.md").write_text("\n".join(lines) + "\n")
    print(lines[0])
    return rows


if __name__ == "__main__":
    report(json.loads(Path("firmware/audit-runs.json").read_text())["trainer"])
