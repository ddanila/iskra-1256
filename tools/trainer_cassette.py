"""Probe the trainer transfer routines with the stock logical cassette."""

import argparse
import hashlib
import json
import os
import subprocess
from collections import defaultdict, namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import dictionary
from .console import encode
from .trainer import BUILD

OUT = Path("build/firmware-cassette")
RECORD = {
    "id": "cassette-record",
    "image": "trainer",
    "ramKiB": 4,
    "contacts": ["29"],
    "emptyTape": True,
    "retired": 12369059,
    "zoneSha256": "a082dfb02761484d4b8308b4a926c696dfd20c6dd86d6548a9a4bfa92a161c40",
}
RUNS = (dictionary.EOF_RUN, dictionary.CONTROL, RECORD)
Step = namedtuple(
    "Step", "dest state acc sp new_sp reply output addr value a4 a5 position"
)


def read_log(path):
    steps = defaultdict(list)
    summary = {"commands": {}}
    with path.open() as stream:
        for line in stream:
            tag, *data = line.split()
            if tag == "C":
                cmd, status, n = data
                summary["commands"][cmd + "/" + status] = int(n)
            elif tag == "D":
                summary["dispatch"] = list(map(int, data[:4]))
                summary["truncated"] = int(data[4]) > 150000
            elif tag == "T":
                summary["media"] = list(map(int, data))
            else:
                steps[int(tag, 16)].append(Step(int(data[0], 16), *map(int, data[1:])))
    summary["checksumBranches"] = [s.dest for s in steps[0x15AF]]
    summary["sums"] = [s.a5 for s in steps[0x154A]]
    summary["retries"] = [s.acc for s in steps[0x15BD]]
    summary["mismatches"] = [
        (s.addr, s.value, s.a4) for s in steps[0x159B] if s.value != s.a4
    ]
    return steps, summary


def validate_record(path, output, media):
    steps, summary = read_log(path)
    if not output.endswith(b"!0021 RECORD\r\n\x01\r\n!0145 ERROR  \r\n\x01"):
        raise ValueError("unexpected RECORD display")
    if (
        summary["truncated"]
        or summary["media"] != [256, 0, 25, 1, 0, 0]
        or summary["dispatch"] != [0, 0, 12345, 0]
        or summary["checksumBranches"] != [0x15B1]
        or summary["commands"]
        != {
            "0/2": 1,
            "4/2": 12345,
            "8/2": 3,
            "9/0": 11499,
            "9/2": 765,
            "11/2": 16,
            "12/2": 3,
            "13/2": 75,
            "15/2": 12366,
        }
        or hashlib.sha256(media).hexdigest() != RECORD["zoneSha256"]
    ):
        raise ValueError(summary)
    # Command 8 starts each attempt. Command 9 continues through the sum.
    addresses = [*range(24), *range(32, 4096)]
    for pc, n in [
        (0x152B, 3),
        (0x1541, 3 * 4087),
        (0x1535, 3),
        (0x9EC, 3 * 4088),
        (0x158A, 75),
        (0x159B, 75),
    ]:
        if len(steps[pc]) != n:
            raise ValueError((hex(pc), len(steps[pc])))
    for i in range(3):
        ram = [steps[0x152B][i], *steps[0x1541][i * 4087 : (i + 1) * 4087]]
        writes = [steps[0x1535][i], *steps[0x9EC][i * 4088 : (i + 1) * 4088]]
        data = bytes(s.value for s in ram)
        if (
            [s.addr for s in ram] != addresses
            or data[:256] != media
            or bytes(s.output for s in writes) != data + bytes([sum(data) & 255])
            or [s.acc for s in writes] != [2] * 256 + [0] * 3833
        ):
            raise ValueError(
                f"attempt {i + 1} changed RAM order, sum or zone acceptance"
            )
        reads = steps[0x158A][i * 25 : (i + 1) * 25]
        compare = steps[0x159B][i * 25 : (i + 1) * 25]
        if (
            bytes(s.reply for s in reads) != media[:25]
            or any(s.a4 for s in compare)
            or [s.addr for s in compare] != addresses[:25]
        ):
            raise ValueError("readback changed")
    if (
        summary["sums"] != [0x23] * 3
        or summary["mismatches"] != [(32, 2, 0)] * 3
        or summary["retries"] != [0, 1, 2]
        or [s.state for s in steps[0x159E]] != ([255] * 24 + [0x301]) * 3
        or [s.state for s in steps[0x15C0]] != [2, 3, 0x100]
        or [s.dest for s in steps[0x159E]] != ([0x15A0] * 24 + [0x156C]) * 3
        or [s.dest for s in steps[0x15B2]] != [0x15BA] * 3
        or [s.dest for s in steps[0x15C0]] != [0x15C2, 0x15C2, 0x15C6]
        or [s.dest for s in steps[0x1557]] != [0x150F, 0x150F, 0x1559]
        or [(s.dest, s.state & 255, s.sp, s.new_sp) for s in steps[0x15CA]]
        != [(0xD82, 0x65, 3, 4)]
        or [(s.sp, s.new_sp) for s in steps[0xDE9] if s.dest == 0x15CC] != [(4, 3)]
        or [s.dest for s in steps[0x15CC]] != [0x156F]
    ):
        raise ValueError(summary)
    return summary


def environment():
    return {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}


def probe(case):
    from .firmware_search import observations

    name, keys, medium, kib, model = case
    root = OUT / name
    root.mkdir(exist_ok=True)
    env = dict(
        environment(),
        ISKRA_TRAINER="1",
        ISKRA_RAM_KIB=str(kib),
        ISKRA_TRANSFER=str(root / "transfer"),
        ISKRA_SEMANTIC=str(root / "events"),
    )
    if model != "instant":
        env["ISKRA_TAPE_MODEL"] = "transport"
    if model == "protected":
        env["ISKRA_TAPE_PROTECT"] = "1"
    if medium:
        (root / "in.tap").write_bytes(medium)
        env["ISKRA_TAPE_IN"] = str(root / "in.tap")
    with TemporaryDirectory() as folder:
        tape = Path(folder) / "output"
        if medium is not None:
            env["ISKRA_TAPE_OUT"] = str(tape)
        p = subprocess.run(
            ["build/functional/terminal", BUILD / "rom.bin", BUILD / "valid.bin"],
            env=env,
            input=" ".join(keys).encode(),
            capture_output=True,
            timeout=60,
            check=False,
        )
        if p.returncode and b"instruction limit" not in p.stderr:
            raise ValueError((name, p.stderr[-200:]))
        if name == "empty-record":
            validate_record(root / "transfer", p.stdout, tape.read_bytes())
            (OUT / "record.tap").write_bytes(tape.read_bytes())
    events = observations(root / "events")
    _, summary = read_log(root / "transfer")
    # The semantic counter continues after the detailed log reaches its cap.
    for index, count in enumerate(summary["dispatch"]):
        if count != events["T", 0x1564, 0x1566 + index, index]:
            raise ValueError((name, "dispatch mismatch", index))
    summary["checksumBranches"] = {
        f"{dest:04X}": events["E", 0x15AF, dest] for dest in (0x15B1, 0x156C)
    }
    return {
        "case": name,
        "contacts": keys,
        "ramKiB": kib,
        "model": model,
        "inputBytes": None if medium is None else len(medium),
        "idle": p.returncode == 0,
        "stop": p.stderr.decode().strip(),
        "display": p.stdout.decode("ascii", "replace")[-200:],
        "starts": sum(k[0] == "P" for k in events),
        **summary,
    }


def search():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "save"
        subprocess.run(
            [
                "build/functional/terminal",
                "build/functional/p7.bin",
                "build/functional/valid.bin",
            ],
            input=encode("#9+3=>А00") + encode("ВЫВОДП(,)"),
            env=dict(environment(), ISKRA_TAPE_OUT=str(path)),
            capture_output=True,
            check=True,
        )
        p7 = path.read_bytes()
    record = probe(("empty-record", ["29"], b"", 4, "instant"))
    cases = []
    for label, medium in [
        ("detached", None),
        ("empty", b""),
        ("zeros", bytes(256)),
        ("pattern", bytes(range(256))),
        ("multiple", bytes(range(256)) * 3),
        ("p7", p7),
        ("saved", (OUT / "record.tap").read_bytes()),
        ("protected", b""),
        ("transport", b""),
    ]:
        model = label if label in ("protected", "transport") else "instant"
        for action, key in [("tape", "27"), ("record", "29")]:
            if label + "-" + action != "empty-record":
                cases.append((label + "-" + action, [key], medium, 4, model))
    for label, keys, medium in [
        ("repeat-tape", ["27", "27"], b""),
        ("repeat-record", ["29", "29"], b""),
        ("read-after-record", ["29", "27"], b""),
        ("sequential", ["27", "27"], p7 * 2),
    ]:
        cases.append((label, keys, medium, 4, "instant"))
    for kib in (4, 8):
        for lang, text in [
            ("cold", ""),
            ("fortran", "PROGRAM\nSTOP\nEND$$"),
            ("algol", "BEGIN\nEND$$"),
        ]:
            if lang == "cold" and kib == 4:
                continue
            for key in ("27", "29"):
                cases.append(
                    (
                        f"{lang}-{kib}-{key}",
                        [*dictionary.keys(text), key],
                        b"",
                        kib,
                        "instant",
                    )
                )
    with ThreadPoolExecutor(4) as pool:
        results = [record, *pool.map(probe, cases)]
    (OUT / "matrix.json").write_text(json.dumps(results, indent=2) + "\n")
    for r in results:
        print(
            r["case"],
            r["idle"],
            r["dispatch"],
            r["checksumBranches"],
            r["display"].split("!")[-1].splitlines()[0].strip(),
        )


def verify():
    from .firmware_search import CORPUS
    from .firmware_search import verify as replay

    runs = {r["id"]: r for r in json.loads(CORPUS.read_text())["trainer"]}
    for expected in RUNS:
        run = runs[expected["id"]]
        if not expected.items() <= run.items():
            raise ValueError(run)
        _, _, digest = replay(run)
        if digest != run["sha256"]:
            raise ValueError(run)
        print(run["id"], run["retired"], digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    OUT.mkdir(parents=True, exist_ok=True)
    if parser.parse_args().verify:
        verify()
    else:
        search()
