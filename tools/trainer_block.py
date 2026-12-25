"""Reproduce the trainer's forward block with the optional П12 controller.

Each input comes from a fresh RECORD of a keyboard program. A cold read
gets only the bytes of that block. It inherits no CPU or keyboard state.
The checksum control changes the last byte only. A payload fault flips
one bit of the copy before mounting it, leaving the sum untouched.
"""

import argparse
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_record_end as ending
from .trainer_cases import Case, expression, fortran

GROUP = "Reading and writing a trainer block"
# Preserve the pending number and the return stack. The usual program()
# helper appends END markers that would finish the expression before RECORD.
PENDING = {
    "p12-record-grammar-finish": "BEGIN\nEND",
    "p12-record-grammar-width": "PROGRAM\n1FORMAT(F6.",
    "p12-record-grammar-array": "BEGIN\nARRAY X[1:2];X[1]",
    "p12-record-grammar-text": "PROGRAM\nCOMMENT SAMP",
    "p12-record-grammar-rank": "PROGRAM\nCOMMON X(2,",
    "p12-record-grammar-quote": "BEGIN\nВЫВОД('Ъ')",
    "p12-record-finish": "BEGIN\nEND$",
    "p12-record-common": "PROGRAM\nCOMMON",
    "p12-record-trial": (
        "PROGRAM\nA=F(2.)\nWRITE(7,1)A\n1FORMAT(E14.6)\nSTOP\nEND$\nFUNCTION F(X)"
    ),
    "p12-record-true": "BEGIN\nREAL A;BOOLEAN B,C;B:=FALSE;C:=TRUE;B:=1",
    "p12-record-false": "BEGIN\nREAL A;BOOLEAN B,C;B:=TRUE;C:=FALSE;B:=1",
}
SOURCES = {
    **PENDING,
    "p12-record-algol": expression("a", "9+3"),
    "p12-record-fortran": expression("f", "9+3"),
    "p12-record-comment": "BEGIN\nREAL A;\nCOMMENT A;A:=1;\nВЫВОД(A)\nEND",
    "p12-record-link": (
        fortran("EXTERNAL F\nA=F(2.)") + "$\nFUNCTION F(X)\nF=X*X\nRETURN\nEND$"
    ),
    "p12-record-lines": (
        "PROGRAM\nA=2.\nWRITE(7,1)A,A\n1FORMAT(F6.2/F9.2)\nSTOP\nEND"
    ),
    "p12-record-cold": "",
    "p12-record-fast": "",
}
ADDRESSES = [*range(24), *range(32, 4096)]
FIELDS = ("bytePolls", "rewindPolls", "badFrame", "lossAt", "disconnectAfter")
SWITCHES = ("atBeginning", "protectedMedia")


def settings(item):
    cfg = item["p12"]
    if "xorByte" in cfg:
        change = cfg["xorByte"]
        if (
            "loadFrom" not in cfg
            or cfg.get("badChecksum")
            or "flipBit" in cfg
            or not isinstance(change, dict)
            or set(change) != {"offset", "mask"}
            or any(type(v) is not int for v in change.values())
            or not 0 <= change["offset"] < len(ADDRESSES)
            or not 1 <= change["mask"] <= 255
        ):
            raise ValueError(f"{item['id']} invalid cassette byte fault")
    if "flipBit" in cfg:
        flip = cfg["flipBit"]
        if (
            "loadFrom" not in cfg
            or cfg.get("badChecksum")
            or not isinstance(flip, dict)
            or set(flip) != {"offset", "bit"}
            or any(type(v) is not int for v in flip.values())
            or not 0 <= flip["offset"] < len(ADDRESSES)
            or not 0 <= flip["bit"] < 8
        ):
            raise ValueError(f"{item['id']} invalid cassette payload bit")
    if (
        item["image"] != "trainer"
        or item.get("emptyTape")
        or item.get("disconnected")
        or cfg.keys() - set(FIELDS + SWITCHES + ("loadFrom", "badChecksum", "flipBit", "xorByte"))
        or any(
            type(cfg.get(k, 0)) is not int or not 0 <= cfg.get(k, 0) < 2**32
            for k in FIELDS
        )
        or any(type(cfg.get(k, False)) is not bool for k in (*SWITCHES, "badChecksum"))
        or ("loadFrom" in cfg and cfg["loadFrom"] not in SOURCES)
        or (cfg.get("badChecksum") and "loadFrom" not in cfg)
    ):
        raise ValueError(f"{item['id']} invalid П12 configuration")
    return ",".join(str(int(cfg.get(k, 0))) for k in FIELDS + SWITCHES)


def recorder(name):
    source = SOURCES[name]
    lang = "f" if source.startswith("PROGRAM") else "a"
    if name in PENDING:
        case = Case(name, lang, "", keys=source + "<RECORD>")
    else:
        case = Case(name, lang, source, keys="<RECORD>")
    cfg = {"rewindPolls": 2 if source else 1}
    if name == "p12-record-cold":
        cfg["bytePolls"] = 1
    return {
        "id": name,
        "image": "trainer",
        "contacts": case.stream(),
        "p12": cfg,
        "ramKiB": 4,
    }


def controls():
    """Additional bus replays, separate from the guided inputs in trainer-replays.json."""
    for name in SOURCES:
        if name not in ("p12-record-algol", "p12-record-grammar-rank"):
            yield recorder(name)
    for name, cfg in (
        ("leading", {"badFrame": 1}),
        ("read-loss", {"lossAt": 2}),
        ("no-rewind", {"atBeginning": True}),
        ("write-loss", {"lossAt": 1}),
    ):
        write = name == "write-loss"
        if not write:
            cfg.setdefault("loadFrom", "p12-record-algol")
        keys = ["29" if write else "27"]
        yield {
            "id": "p12-" + name,
            "image": "trainer",
            "ramKiB": 4,
            "contacts": keys,
            "p12": cfg,
        }


def setup(item, path, env):
    env["ISKRA_P12"] = settings(item)
    env["ISKRA_TAPE_OUT"] = str(path / "end.block")
    env["ISKRA_TRANSFER"] = str(path / "transfer")
    block = input_block(item)
    if block:
        (path / "start.block").write_bytes(block)
        env["ISKRA_TAPE_IN"] = str(path / "start.block")


@cache
def record(name):
    """Generate the medium independently of the receiver and check it first."""
    return native(recorder(name))[0]


def native(item):
    with TemporaryDirectory() as folder:
        path = Path(folder)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(
            ISKRA_TRAINER="1", ISKRA_RAM_KIB="4", ISKRA_PRINTER=str(path / "paper")
        )
        setup(item, path, env)
        run = subprocess.run(
            [
                "build/functional/terminal",
                "build/trainer/rom.bin",
                "build/trainer/valid.bin",
            ],
            env=env,
            input=" ".join(item["contacts"]).encode(),
            capture_output=True,
            check=True,
            timeout=120,
        )
        report = validate(item, run.stdout, path)
        final = path / "end.block"
        return (final.read_bytes() if final.exists() else b""), report


def input_block(item):
    cfg = item["p12"]
    if "loadFrom" not in cfg:
        return b""
    stored = record(cfg["loadFrom"])
    if "xorByte" in cfg:
        settings(item)
        change = cfg["xorByte"]
        medium = bytearray(stored)
        medium[change["offset"]] ^= change["mask"]
        return bytes(medium)
    if "flipBit" in cfg:
        settings(item)
        flip = cfg["flipBit"]
        medium = bytearray(stored)
        medium[flip["offset"]] ^= 1 << flip["bit"]
        return bytes(medium)
    if cfg.get("badChecksum"):
        return stored[:-1] + bytes([(stored[-1] + 1) & 255])
    return stored


def expected_block(item):
    if end := ending.CASES.get(item["id"]):
        return record(end["source"])[: end["accepted"]]
    return record(item["id"]) if item["id"] in SOURCES else input_block(item)


def validate(item, output, path):
    from .trainer_cassette import read_log

    name, cfg = item["id"], item["p12"]
    steps, report = read_log(path / "transfer")
    final = path / "end.block"
    block = final.read_bytes() if final.exists() else b""
    sent = name in SOURCES
    last_write = name in ending.CASES
    protected = cfg.get("protectedMedia")
    fault = cfg.get("badFrame")
    checksum = cfg.get("badChecksum") or "flipBit" in cfg or "xorByte" in cfg
    error = cfg.get("lossAt") or cfg.get("disconnectAfter")
    if report["truncated"] or report["media"][:2] != [
        len(block),
        expected_position(item),
    ]:
        raise ValueError(f"{name} incomplete transfer")
    if not sent and not last_write and input_block(item) != block:
        raise ValueError(f"{name} changed the medium")
    if sent:
        if not recorder(name).items() <= item.items():
            raise ValueError(f"{name} contacts differ from RECORD source")
        # Watch the source operand and the bus independently. This is a
        # running snapshot. B0 in RAM is changed by the transfer itself.
        reads = steps[0x152B] + steps[0x1541]
        if (
            [s.addr for s in reads] != ADDRESSES
            or bytes(s.value for s in reads) != block[:-1]
            or bytes(s.output for s in steps[0x1535] + steps[0x09EC]) != block
            or len(block) != len(ADDRESSES) + 1
            or sum(block[:-1]) & 255 != block[-1]
            or report["sums"] != [block[-1]]
            or report["mismatches"]
        ):
            raise ValueError(f"{name} changed write or comparison")
    errors = int(bool(protected or error or checksum or fault))
    if last_write:
        errors = ending.validate_end(
            item, output, steps, report, block, record(ending.BASE)
        )
    elif protected:
        if steps[0x1515][0].reply & 16 == 0 or steps[0x1535] or block:
            raise ValueError(f"{name} ignored write protection")
    elif error:
        if cfg.get("disconnectAfter"):
            if report["dispatch"] != [1, 0, 0, 0] or steps[0x1564][0].dest != 0x156A:
                raise ValueError(f"{name} lost timeout at the first poll")
        elif not any(not (s.reply & 1) for s in steps[0x1F53]):
            raise ValueError(f"{name} never lost readiness")
        if steps[0x15CA] or steps[0x15C0]:
            raise ValueError(f"{name} retried a missing drive")
    else:
        attempts = 3 if checksum or fault else 1
        count = max(0, fault - 2) if fault else len(ADDRESSES)
        # Compare the real source or destination address with the position
        # of every byte in each attempt. The A cells at $18…$1F are skipped.
        observed = steps[0x159B if sent else 0x15A5]
        pairs = list(zip(ADDRESSES[:count], block[:count], strict=True))
        if (
            [(s.addr, s.value) for s in observed] != pairs * attempts
            or [s.position for s in observed] != list(range(1, count + 1)) * attempts
            or steps[0x15A5 if sent else 0x159B]
            or report["mismatches"]
            or report["retries"] != ([0, 1, 2] if attempts == 3 else [])
        ):
            raise ValueError(f"{name} changed byte order, length or retry sequence")
        if fault:
            if report["dispatch"][3] != attempts or len(steps[0x15CA]) != 1:
                raise ValueError(f"{name} no third framing failure")
        else:
            checks = steps[0x15AF]
            # With a bad checksum the failure cleanup checks it once more.
            if (
                len(checks) != attempts + bool(checksum)
                or any(
                    (s.a4, s.a5) != (block[-1], sum(block[:-1]) & 255) for s in checks
                )
                or any(s.dest != (0x156C if checksum else 0x15B1) for s in checks)
            ):
                raise ValueError(f"{name} changed checksum comparison")
            polls = [s for s in steps[0x1561] if s.acc == 2]
            replies = bytes(s.reply for s in polls)
            # Only D selects the next byte. Neither the write acknowledgements
            # nor the separator poll has to put zero on the input bus.
            if len(replies) != int(sent) * len(block) + (len(block) + 1) * attempts:
                raise ValueError(f"{name} changed the number of completed polls")
            base = len(block) if sent else 0
            for i in range(attempts):
                start = base + i * (len(block) + 1) + 1
                if replies[start : start + len(block)] != block:
                    raise ValueError(f"{name} poll did not drive the data")
        if report["dispatch"][1] != cfg.get("bytePolls", 0) * (
            report["dispatch"][2] + report["dispatch"][3]
        ):
            raise ValueError(f"{name} changed the busy sequence")
    message = (
        b"!0144 ERROR"
        if protected
        else b"!0143 ERROR"
        if error
        else b"!0145 ERROR"
        if fault or checksum
        else b"!0022 END OF FILE"
    )
    if name.startswith(("p12-wait-", "p12-field-", "p12-pause-", "p12-offset-", "p12-grammar-")):
        # These replays also provoke a separate program or keyboard error before or
        # after TAPE. Check the transfer on its own and check the complete
        # terminal suffix independently in reading_cases.validate.
        _, banner, response = output.rpartition(b"!0020 TAPE")
        if not banner or response.count(message) != 1:
            raise ValueError(f"{name} missing transfer report")
        output = response[:response.index(message) + len(message)]
    if message not in output or output.count(b"ERROR") != errors:
        raise ValueError(f"{name} wrong terminal message")
    if name == "p12-checksum" and b"A=12.0000" not in output:
        raise ValueError(f"{name} DISPLAY did not run the program after 0145")
    return {
        "bytes": len(block),
        "errors": errors,
        "position": report["media"][1],
        "commands": report["commands"],
        "dispatch": report["dispatch"],
        "retries": report["retries"],
        "checksum": [[s.a4, s.a5, f"{s.dest:04X}"] for s in steps[0x15AF]],
        "sha256": hashlib.sha256(block).hexdigest(),
    }


def expected_position(item):
    if end := ending.CASES.get(item["id"]):
        return end["position"]
    cfg = item["p12"]
    if cfg.get("protectedMedia") or cfg.get("disconnectAfter"):
        return 0
    fault = cfg.get("badFrame") or cfg.get("lossAt")
    if fault:
        # C consumes no payload. An interrupted frame is not transferred.
        return max(0, fault - (2 if "loadFrom" in cfg else 1))
    return len(ADDRESSES) + 1


def blocks():
    """Publish the sources alongside blocks generated from their contacts."""
    fast, busy = record("p12-record-fast"), record("p12-record-cold")
    differences = [
        (i, a, b) for i, (a, b) in enumerate(zip(fast, busy, strict=True)) if a != b
    ]
    if differences != [(ADDRESSES.index(0x20), 1, 0), (len(ADDRESSES), 0x22, 0x21)]:
        raise ValueError(
            f"Unexpected effects of a busy poll on B0 and the sum {differences[:6]}"
        )
    return {
        name: {
            "source": source,
            **({"pending": True} if name in PENDING else {}),
            "hex": record(name).hex(),
            "sha256": hashlib.sha256(record(name)).hexdigest(),
        }
        for name, source in SOURCES.items()
    }


def check(item):
    from .firmware_search import verify

    fresh, _, digest = verify(item)
    if digest != item["sha256"]:
        raise ValueError(f"{item['id']} changed circuit transcript")
    block, report = native(item)
    if block != expected_block(item):
        raise ValueError(f"{item['id']} changed block")
    return fresh["id"], dict(report, retired=fresh["retired"], busSha256=digest)


def main():
    from . import circuit_library as circuit
    from . import reading_cases

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", default=4, type=int)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    saved = json.loads(Path("firmware/audit-runs.json").read_text())["trainer"]
    selected = {item["id"]: item for item in saved if "p12" in item}
    cases = [
        *controls(),
        *[item for item in reading_cases.runs("trainer") if "p12" in item],
    ]
    if selected.keys() != {item["id"] for item in cases} or any(
        not item.items() <= selected[item["id"]].items() for item in cases
    ):
        raise ValueError("Trainer block inputs differ from the checked corpus")
    out = Path("build/firmware-cassette")
    out.mkdir(parents=True, exist_ok=True)
    circuit.FOLDER.mkdir(parents=True, exist_ok=True)
    if args.smoke:
        names = ("p12-record-algol", "p12-load-algol", "p12-protected", "p12-checksum")
        selected = {name: selected[name] for name in names}
        record("p12-record-algol")
    else:
        for name in blocks():
            (out / (name + ".block")).write_bytes(record(name))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = dict(pool.map(check, selected.values()))
    results["p12-record-algol"]["delayByCount"] = {
        n: ending.delay_time(n) for n in (1, 2, 5)
    }
    report = out / ("p12-smoke.json" if args.smoke else "p12.json")
    report.write_text(json.dumps(results, indent=2) + "\n")
    print(
        f"Verified {len(results)} cold runs and their circuit transcripts in {report}"
    )


if __name__ == "__main__":
    main()
