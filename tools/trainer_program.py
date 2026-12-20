"""Reproducible program experiments on 4 KiB trainer RECORD blocks."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_block as tape
from .trainer import contacts, program
from .trainer_cases import algol, expression, fortran

OUT = Path("build/trainer-program")
SIZE = len(tape.ADDRESSES) + 1
CONFIG = {"rewindPolls": 1, "atBeginning": True}
BASE = 0xA8


def checksum(block):
    return sum(block[:-1]) & 255


def corpus(lang):
    for name, expr in [
        ("base", "9+3"),
        ("digit", "9+4"),
        ("wide", "9+13"),
        ("minus", "9-3"),
        ("times", "9*3"),
        ("divide", "9/3"),
        ("precedence", "9+3*2"),
        ("parentheses", "(9+3)*2"),
    ]:
        yield name, expression(lang, expr)
    for var in ["B", "AB"]:
        yield (
            var,
            expression(lang, "9+3")
            .replace(" A;", f" {var};")
            .replace("\nA", "\n" + var)
            .replace("(A)", f"({var})")
            .replace(",1)A", ",1)" + var),
        )
    if lang == "a":
        yield "second", algol("A:=9;A:=A+3")
        yield "if", algol("IF 2>1 THEN A:=9 ELSE A:=3")
        yield "loop", algol("A:=0;FOR I:=1,2,4 DO A:=A+I", "INTEGER I;REAL A;")
        yield "goto", algol("A:=0;GO TO L;A:=1;L:A:=A+2")
    else:
        yield "second", fortran("A=9\nA=A+3")
        yield (
            "if",
            fortran("A=1.\nIF(A)2,3,4\n2A=1.\nGO TO5\n3A=2.\nGO TO5\n4A=3.\n5CONTINUE"),
        )
        yield "loop", fortran("A=0.\nDO 2I=1,3\n2A=A+I")
        yield "goto", fortran("A=0.\nGO TO2\nA=1.\n2A=A+2")


def run(
    name,
    keys,
    block=b"",
    watch=False,
    *,
    compact=False,
    compute=False,
    journey=None,
    runtime=False,
):
    """Cold start every trial. Only contacts and the mounted medium survive."""
    OUT.mkdir(parents=True, exist_ok=True)
    stream = [f"{k:02x}" for k in contacts(keys)]
    cfg = CONFIG if block else {"rewindPolls": 2}
    item = {"id": name, "image": "trainer", "ramKiB": 4, "contacts": stream, "p12": cfg}
    with TemporaryDirectory() as folder:
        root = Path(folder)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(
            ISKRA_TRAINER="1",
            ISKRA_RAM_KIB="4",
            ISKRA_P12=tape.settings(item),
            ISKRA_PRINTER=str(root / "paper"),
            ISKRA_TAPE_OUT=str(root / "out"),
        )
        if block:
            (root / "in").write_bytes(block)
            env["ISKRA_TAPE_IN"] = str(root / "in")
        if runtime:
            env["ISKRA_RUNTIME"] = str(OUT / (name + ".memory"))
        if journey:
            env["ISKRA_JOURNEY"] = str(journey)
        if compute:
            env["ISKRA_COMPUTATION"] = str(OUT / (name + ".cpu"))
        if compact:
            # The two-copy trials only observe program bytes. LIST spends
            # millions of steps polling the printer in low workspace.
            env["ISKRA_PROGRAM_COMPACT"] = "1"
        if watch:
            env["ISKRA_PROGRAM_TRACE"] = str(OUT / (name + ".trace"))
        proc = subprocess.run(
            [
                "build/functional/terminal",
                "build/trainer/rom.bin",
                "build/trainer/valid.bin",
            ],
            env=env,
            input=" ".join(stream).encode(),
            capture_output=True,
            check=False,
            timeout=120,
        )
        end = re.search(rb"keyboard wait 0f10 after (\d+) instructions", proc.stderr)
        if proc.returncode or not end:
            raise ValueError((name, proc.stderr[-180:], proc.stdout[-120:]))
        result = (root / "out").read_bytes() if block or "<RECORD>" in keys else b""
        paper = (root / "paper").read_bytes()
    item.update(
        retired=int(end[1]),
        output=proc.stdout.decode("latin1"),
        paper=paper.decode("latin1"),
        sha256=hashlib.sha256(result).hexdigest(),
    )
    return item, result


def record(lang, name, source, watch=False):
    item, data = run(f"{lang}-{name}", program(source) + "<RECORD>", watch=watch)
    if len(data) != SIZE or data[-1] != checksum(data) or "ERROR" in item["output"]:
        raise ValueError((item["id"], item["output"][-130:], len(data)))
    return item, data


def changes(a, b):
    return [
        {
            "offset": i,
            "ram": tape.ADDRESSES[i] if i < SIZE - 1 else None,
            "before": x,
            "after": y,
        }
        for i, (x, y) in enumerate(zip(a, b, strict=True))
        if x != y
    ]


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def differential():
    rows = {}
    for lang in "af":
        for name, source in corpus(lang):
            item, data = record(lang, name, source, True)
            _, repeat = record(lang, name, source)
            if data != repeat:
                raise ValueError((item["id"], "unstable RECORD", changes(data, repeat)))
            if name == "base":
                base = data
            (OUT / (item["id"] + ".block")).write_bytes(data)
            rows[item["id"]] = dict(**item, source=source, changes=changes(base, data))
    save("differences.json", rows)
    return rows


def observations(name, addresses):
    key = None
    with (OUT / (name + ".trace")).open() as trace:
        for line in trace:
            if line.startswith("K "):
                key = line.split()[1]
                continue
            step, pc, op, addr, byte, mask, cursor, *stack = line.split()
            if int(addr, 16) in addresses:
                yield {
                    "step": int(step),
                    "contact": key,
                    "pc": pc,
                    "op": op,
                    "ram": int(addr, 16),
                    "byte": int(byte, 16),
                    "mask": mask,
                    "pointer7": cursor,
                    "stack": stack[:3],
                    **({"operand": stack[3]} if len(stack) > 3 else {}),
                }


def require(ok, name, detail):
    if not ok:
        raise ValueError(f"{name}: {detail}")


def provenance():
    rows = {}
    trials = []
    for lang, pair in [("a", (0xC2, 0x4B3)), ("f", (0xB8, 0x4AE))]:
        low, high = pair
        name = f"{lang}-base"
        item, base = record(lang, "base", expression(lang, "9+3"), True)
        trials.append((item, b"", base))
        digit, other = record(lang, "digit", expression(lang, "9+4"))
        trials.append((digit, b"", other))
        diff = changes(base, other)
        require(
            [d["ram"] for d in diff] == [low, high, None]
            and all((d["before"], d["after"]) == (51, 52) for d in diff[:2]),
            name,
            diff,
        )
        entry = [e for e in observations(name, pair) if e["byte"] == 51]
        for addr, op, pc, stack in [
            (high, "W", "223f", "2642"),
            (high, "R", "2133", "25a1"),
            (low, "W", "223f", "2676"),
        ]:
            require(
                any(
                    e["ram"] == addr
                    and e["op"] == op
                    and e["pc"] == pc
                    and stack in e["stack"]
                    for e in entry
                ),
                name,
                (addr, op, pc, stack),
            )
        require(
            entry[0]["ram"] == high
            and entry[0]["op"] == "W"
            and entry[1]["ram"] == high
            and entry[1]["op"] == "R",
            name,
            "translation order",
        )
        rows[name] = {"differences": diff, "entry": entry}

        for mask in range(4):
            for bad in (False, True):
                medium = bytearray(base)
                for i in range(2):
                    if mask & (1 << i):
                        medium[diff[i]["offset"]] = 52
                medium[-1] = checksum(medium)
                if bad:
                    medium[-1] = (medium[-1] + 1) & 255
                expected = 12 + (mask & 1)
                number = (
                    f"A={expected}.0000" if lang == "a" else f"0.{expected}0000E+02"
                )
                actions = {"display": "<DISPLAY>"}
                if mask in (1, 2) and not bad:
                    actions.update(
                        list="<LIST><DISPLAY>",
                        edit="<EDIT><DISPLAY>",
                        record="<RECORD>",
                        after="<DISPLAY><RECORD>",
                        rebuild="<EDIT><TRAN><DISPLAY><RECORD>",
                    )
                for action, keys in actions.items():
                    name = f"{lang}-{mask}-{'bad' if bad else 'ok'}-{action}"
                    item, result = run(
                        name, "<TAPE>" + keys, medium, True, compact=True
                    )
                    out = item["output"]
                    require(
                        ("!0145 ERROR" if bad else "!0022 END OF FILE") in out,
                        name,
                        out,
                    )
                    events = list(observations(name, pair))
                    for addr in pair:
                        loaded = [
                            e
                            for e in events
                            if e["ram"] == addr
                            and e["pc"] == "15a5"
                            and e["op"] == "W"
                            and e["contact"] == "27"
                        ]
                        require(
                            len(loaded) == (3 if bad else 1)
                            and all(
                                e["byte"] == medium[tape.ADDRESSES.index(addr)]
                                for e in loaded
                            ),
                            name,
                            loaded,
                        )
                    if action in ("display", "list", "after"):
                        require(number in out and "!0017 STOP" in out, name, out)
                        reads = [
                            e for e in events if e["contact"] == "53" and e["op"] == "R"
                        ]
                        require(
                            any(
                                e["ram"] == low
                                and e["pc"] == "2133"
                                and e["stack"][-1] == "110a"
                                and e["byte"] == 51 + (mask & 1)
                                for e in reads
                            )
                            and all(e["ram"] != high for e in reads),
                            name,
                            reads,
                        )
                    if action == "list":
                        require(number in item["paper"], name, item["paper"])
                    if action == "edit":
                        require(f"9+{3 + (mask & 1)}" in out, name, out)
                    if action in ("after", "record", "rebuild"):
                        values = [result[d["offset"]] for d in diff[:2]]
                        expected_bytes = [medium[d["offset"]] for d in diff[:2]]
                        if action == "rebuild":
                            expected_bytes[1] = expected_bytes[0]
                        require(
                            values == expected_bytes and checksum(result) == result[-1],
                            name,
                            values,
                        )
                    else:
                        require(result == medium, name, "unexpected tape write")
                    rows[name] = dict(**item, events=events)
                    trials.append((item, bytes(medium), result))
    save("provenance.json", rows)
    return trials


def verify(trials, jobs, filename="circuit.json"):
    from concurrent.futures import ThreadPoolExecutor

    from . import circuit_library as circuit

    circuit.FOLDER.mkdir(parents=True, exist_ok=True)

    def check(trial):
        item, before, after = trial
        result = circuit.replay(
            item, True, item["retired"], media_in=before, media_out=after
        )
        require(result["matched"], item["id"], "circuit mismatch")
        print("Matched", item["id"], flush=True)
        return result

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        save(filename, list(pool.map(check, trials)))


def display_events(run_id):
    return [
        e
        for e in observations(run_id, range(4096))
        if e["contact"] == "53"
        and (
            e["pc"] in ("3a6f", "3f75")
            or e["ram"] >= BASE
            or e["ram"] in (0x6A, 0x6B, 0x74, 0x75)
        )
    ]


def execution_record(data, output, events):
    reads = [
        e
        for e in events
        if e["pc"] == "2133" and e["op"] == "R" and e["stack"][0] == "2230"
    ]
    return {
        "blockSha256": hashlib.sha256(data).hexdigest(),
        "output": output,
        "cursorReads": [e["ram"] for e in reads],
        "stackReads": [
            e
            for e in events
            if e["pc"] == "2133"
            and e["op"] == "R"
            and e["stack"][0] in ("217a", "2183")
        ],
        "cursorEvents": reads,
        "arrayReads": [
            e
            for e in events
            if e["op"] == "R"
            and e["ram"] >= BASE
            and (
                e["pc"] in ("3e9a", "3ead")
                or (e["pc"] == "2133" and e["stack"][:1] == ["32c5"])
            )
        ]
        if any("operand" in e for e in events)
        else [],
        "writes": [e for e in events if e["op"] == "W"],
    }


def execution(rows):
    results = {}
    trials = []
    for name, row in rows.items():
        lang, case = name.split("-")
        expected = {
            "base": 12,
            "digit": 13,
            "wide": 22,
            "minus": 6,
            "times": 27,
            "divide": 3,
            "precedence": 15,
            "parentheses": 24,
            "B": 12,
            "AB": 12,
            "second": 12,
            "if": 9 if lang == "a" else 3,
            "loop": 7 if lang == "a" else 6,
            "goto": 2,
        }[case]
        data = (OUT / (name + ".block")).read_bytes()
        if case in ("base", "digit"):
            run_id = f"{lang}-{0 if case == 'base' else 3}-ok-display"
        else:
            run_id = "exec-" + name
            trials.append((row, b"", data))
        item, result = run(run_id, "<TAPE><DISPLAY>", data, True)
        if case not in ("base", "digit"):
            trials.append((item, data, result))
        lines = item["output"].splitlines()
        require(
            result == data
            and lines[-1] == "!0017 STOP"
            and float(lines[-2].split("=")[-1]) == expected,
            name,
            lines,
        )
        events = display_events(run_id)
        results[name] = execution_record(data, lines[-2], events)
        cursor = results[name]["cursorReads"]
        if case == "goto":
            source, target = (0xC5, 0xCC) if lang == "a" else (0xBC, 0xC5)
            require(
                cursor[cursor.index(source) + 1] == target, name, "GO TO destination"
            )
        if case == "base":
            tag, cell = (0xB1, 0xD0) if lang == "a" else (0xAF, 0xDD)
            ram = dict(zip(tape.ADDRESSES, data))
            for e in events:
                if e["op"] == "W":
                    ram[e["ram"]] = e["byte"]
            require(
                int.from_bytes(
                    data[tape.ADDRESSES.index(tag + 2) : tape.ADDRESSES.index(tag + 4)],
                    "big",
                )
                == (0xA9 if lang == "a" else 0xDD)
                and (ram[tag + 2] << 8 | ram[tag + 3]) == cell
                and bytes(ram[i] for i in range(cell, cell + 4))
                == bytes.fromhex("12000001"),
                name,
                "runtime binding",
            )
    from .trainer_program_inspect import inspect_block

    for name in rows:
        block = (OUT / (name + ".block")).read_bytes()
        report = inspect_block(block, results)
        require(report["assignmentReads"], name, "missing observed assignment")
        # Follow the originating stores through the shared pointer writer.
        writes = [
            e
            for e in observations(name, range(BASE, 0x4A8))
            if e["op"] == "W" and e["contact"] != "29"
        ]
        for field in report["fields"]:
            if field["kind"] == "patch":
                pos = field["ram"]
                for offset, ret in [(1, "2c36"), (2, "2c3c")]:
                    require(
                        any(
                            e["ram"] == pos + offset
                            and ret in e["stack"]
                            and e["byte"] == block[tape.ADDRESSES.index(pos + offset)]
                            for e in writes
                        ),
                        name,
                        field,
                    )
        if name.endswith(("-loop", "-if")):
            require(
                any(f["kind"] == "patch" for f in report["fields"]),
                name,
                "missing forward address",
            )
        if name.endswith("-base"):
            for value, ret in [(0x8B, "2c0c"), (0x82, "30b2"), (0x8D, "2c1d")]:
                require(
                    any(e["byte"] == value and ret in e["stack"] for e in writes),
                    name,
                    ("record marker", value),
                )
        report["translationWrites"] = writes
        if name.endswith("-goto"):
            require(
                len(report["assignmentReads"]) == 2
                and any(f["kind"] == "jump" for f in report["fields"]),
                name,
                "jump",
            )
        if name.endswith("-loop"):
            require(
                report["assignmentReads"].count(
                    "A:=A+I" if name.startswith("a") else "A=A+I"
                )
                == 3,
                name,
                "loop visits",
            )
        save(name + ".json", report)
    save("execution.json", results)
    return trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("diff")
    commands.add_parser("provenance")
    commands.add_parser("verify").add_argument("--jobs", type=int, default=4)
    inspector = commands.add_parser("inspect")
    inspector.add_argument("block", type=Path)
    inspector.add_argument(
        "--run",
        help="select an execution key when the same block runs in multiple modes",
    )
    inspector.add_argument("--json", action="store_true")
    inspector.add_argument(
        "--execution", type=Path, help="attach matching reads from execution.json"
    )
    args = parser.parse_args()
    if args.command == "inspect":
        from .trainer_program_inspect import inspect_block, render

        try:
            runs = json.loads(args.execution.read_text()) if args.execution else None
            if args.run:
                if not runs or args.run not in runs:
                    raise ValueError("unknown execution key")
                runs = {args.run: runs[args.run]}
            report = inspect_block(args.block.read_bytes(), runs)
        except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:
            parser.error(str(exc))
        print(
            json.dumps(report, indent=2, ensure_ascii=False)
            if args.json
            else "\n".join(render(report))
        )
        return
    if args.command == "diff":
        rows = differential()
        execution(rows)
    elif args.command == "provenance":
        provenance()
    else:
        verify(provenance() + execution(differential()), args.jobs)
    print("Trainer program evidence in", OUT)


if __name__ == "__main__":
    main()
