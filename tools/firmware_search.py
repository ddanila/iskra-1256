"""Reproducible, power-on keyboard sessions for the ROM role audit."""

import hashlib
import json
import os
import random
import re
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from itertools import islice
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from . import dictionary, firmware_words, reading_cases, token_tail, trainer_block, trainer_cassette
from .completion import PROGRAMS, check_jump, jumps
from .console import encode
from .firmware_trace import OUT as TRACES
from .trainer_cases import Case, candidates
from .trainer_coverage import fixed

OUT = Path("build/firmware-audit")
CORPUS = Path("firmware/audit-runs.json")
IMAGES = ("p7", "trainer")


def string_rewind():
    """The string transfer regression also reaches both ВВОД А and ВЫВОД А."""
    lines = ['"TEST"=>СА01', 'ВЫВОДА(,СА01,1)', 'F04(2)', 'ВВОДА(,СА02,1)', 'ПЕЧАТЬ(СА02,)']
    return dict(
        id="p7-string-rewind", image="p7", ramKiB=4, emptyTape=True,
        contacts=b"".join(map(encode, lines)).decode().split(),
        tapeSha256="0c02ef781ffe47383c7f93578eda53109477486e845c786e69e28a6356a64973",
    )


def observations(path, reader=False):
    # The additional evidence must never alter candidate selection.
    tags = b"PETFRWD" if reader else b"PET"
    hits = Counter()
    with path.open("rb") as stream:
        for line in stream:
            if line[:1] not in tags:
                continue
            tag, pc, addr, mask, n, _ = line.split(maxsplit=5)
            key = (tag.decode(), int(pc))
            if tag != b"P":
                key += (int(addr),)
            if tag in (b"T", b"F", b"R", b"W", b"D"):
                key += (int(mask),)
            hits[key] += int(n)
    return hits


def profile(run, journey=None, *, reader=False, rom_events=None):
    image = run["image"]
    trainer = image == "trainer"
    root = Path("build/trainer" if trainer else "build/functional")
    with TemporaryDirectory() as folder:
        path = Path(folder)
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env.update(
            ISKRA_SEMANTIC=str(path / "events"),
            ISKRA_RAM_KIB=str(run["ramKiB"]),
            ISKRA_PRINTER=str(path / "paper"),
        )
        if rom_events is not None:
            env["ISKRA_ROM_EVENTS"] = str(rom_events)
        if run.get("printerDisconnected"):
            del env["ISKRA_PRINTER"]
        if "daro" in run:
            env["ISKRA_DARO"] = circuit.printer_settings(run)
        jump = run["id"] in PROGRAMS
        word = run["id"] in firmware_words.WORDS
        if run["id"] == trainer_cassette.RECORD["id"]:
            env["ISKRA_TRANSFER"] = str(path / "transfer")
        if run.get("emptyTape"):
            env["ISKRA_TAPE_OUT"] = str(path / "empty.tap")
        if "p12" in run:
            trainer_block.setup(run, path, env)
        if (
            journey is not None
            or jump
            or word
            or run["id"] in (dictionary.EOF_RUN["id"], dictionary.CONTROL["id"])
        ):
            env["ISKRA_JOURNEY"] = str(journey or path / "journey")
        if trainer:
            env["ISKRA_TRAINER"] = "1"
        if run.get("adc"):
            env["ISKRA_ADC"] = "demo"
        if run.get("baseline"):
            env["ISKRA_LONG_RUN"] = "1"
        p = subprocess.run(
            [
                "build/functional/terminal",
                root / ("rom.bin" if trainer else "p7.bin"),
                root / "valid.bin",
            ],
            input=" ".join(run["contacts"]).encode(),
            capture_output=True,
            env=env,
            timeout=120, check=False,
        )
        stop = re.search(rb"keyboard wait [0-9a-f]+ after (\d+) instructions", p.stderr)
        if p.returncode or not stop:
            if run.get("baseline") or p.returncode < 0:
                raise ValueError((run["id"], p.stderr[-200:]))
            return run, None
        if jump:
            check_jump(
                run["id"], path / "journey", p.stdout, (root / "p7.bin").read_bytes()
            )
        if run["id"] == trainer_cassette.RECORD["id"]:
            trainer_cassette.validate_record(
                path / "transfer", p.stdout, (path / "empty.tap").read_bytes()
            )
        if run["id"] == dictionary.EOF_RUN["id"]:
            dictionary.validate_eof(Path(env["ISKRA_JOURNEY"]), p.stdout)
        if run["id"] == dictionary.CONTROL["id"] and b"!0143 ERROR" not in p.stdout:
            raise ValueError("unexpected disconnected display")
        reading_cases.validate(run, p.stdout, path)
        if "p12" in run:
            trainer_block.validate(run, p.stdout, path)
        if run["id"] == "p7-string-rewind":
            tape = (path / "empty.tap").read_bytes()
            if (not p.stdout.endswith(b"TEST    \n\r:")
                    or hashlib.sha256(tape).hexdigest() != run["tapeSha256"]):
                raise ValueError("string cassette round trip changed")
        if word:
            firmware_words.validate(run["id"], Path(env["ISKRA_JOURNEY"]), p.stdout)
        if run["id"] == "trap-1":
            message = (root / "p7.bin").read_bytes()[0x50A:0x512]
            if not p.stdout.endswith(message + b"\r\n:"):
                raise ValueError("unexpected F01 display")
        return dict(run, retired=int(stop[1])), observations(path / "events", reader)


def bounded(pool, fn, items):
    # Bound queued multi-megabyte traces even on Python before 3.14.
    it = iter(items)
    while batch := list(islice(it, 32)):
        yield from pool.map(fn, batch)


def baseline(image, pool, *, reader=False):
    if image == "p7":
        for row in json.loads((TRACES / "sessions.json").read_text()):
            if row["image"] == image:
                yield (
                    {"id": row["name"], "retired": row["steps"]},
                    observations(TRACES / image / row["name"], reader),
                )
    else:
        deck = [
            dict(
                image=image,
                id=c.name,
                contacts=c.stream() if keys is None else keys,
                ramKiB=c.ram,
                baseline=True,
            )
            for c, keys in fixed()
        ]
        yield from bounded(pool, partial(profile, reader=reader), deck)


def generate(image, seed, count):
    rng = random.Random(seed)
    if image == "trainer":
        for i, c in enumerate(candidates(seed, count)):
            keys = c.stream()
            if i % 4 == 0:
                # Alter a stock declaration, format, subscript or editor sequence.
                stock = stock_cases()
                keys = rng.choice(stock).copy()
                mutate(keys, rng)
            yield dict(
                image=image, id=f"trainer-{i}", contacts=keys, ramKiB=rng.choice([4, 8])
            )
        return
    samples = None
    commands = [
        "ЛИСТ",
        "СЧЕТ",
        "СБРОС",
        "РЕД",
        "ПРОГР",
        "СТОП",
        "ВВОДП(,)",
        "ВЫВОДП(,)",
        "#1=>А00",
        "#ПЕЧАТЬ(А00,)",
        "СЧЕТ 1",
        "ПЕРЕХ П01",
        "ЦИКЛ",
        "СЕЛЕКТ(0,1,1)",
    ]
    for i in range(count):
        ram = rng.choice([4, 4, 8, 16, 32, 48, 64])
        adc = False
        if i < 256:
            # Only contacts from the keyboard's two planes, excluding reset.
            keys = (
                [f"{i:02x}", "51"]
                if (i & 127) < 107
                else ["4d", f"{i % 100:02x}", "51"]
            )
        elif i % 3 == 0:
            if samples is None:
                programs = json.loads(Path("build/workloads.json").read_text())[
                    "programs"
                ]
                samples = [
                    p
                    for p in programs
                    if len(p["contacts"]) < 450 and not p.get("rally")
                ]
            p = rng.choice(samples)
            keys = p["contacts"].copy()
            adc = bool(p.get("adc"))
            mutate(keys, rng)
        elif i % 3 == 1:
            a, b = rng.choices(
                [
                    "0",
                    "1",
                    "9",
                    "0.00000001",
                    "999999999999",
                    "(0-1)",
                    "А00",
                    "А99",
                    "(1/0)",
                    "9EXP",
                ],
                k=2,
            )
            op = rng.choice(["+", "-", "/", "*", "^"])
            fn = rng.choice(
                ["", "SIN", "COS", "LN", "INT", "TAN", "ABS", "SQR", "EXP", "ARC SIN"]
            )
            keys = encode(f"#({a}{op}{b}){fn}=>А00").decode().split() + ["4c", "51"]
        else:
            keys = (
                b"".join(encode(rng.choice(commands)) for _ in range(rng.randint(1, 6)))
                .decode()
                .split()
            )
            if i % 2:
                mutate(keys, rng)
        yield dict(image=image, id=f"p7-{i}", contacts=keys, ramKiB=ram, adc=adc)


@cache
def stock_cases():
    return [c.stream() for c, k in fixed() if k is None]


def mutate(keys, rng):
    if keys:
        j = rng.randrange(len(keys))
        keys[j : j + rng.randrange(3)] = [rng.choice(keys)] * rng.randrange(3)


def minimize(run, required):
    # Bounded chunk deletion. Never discard an event unique to this input.
    n = 2
    for _ in range(10):
        keys = run["contacts"]
        width = (len(keys) + n - 1) // n
        if not width:
            break
        for start in range(0, len(keys), width):
            candidate, events = profile(
                dict(run, contacts=keys[:start] + keys[start + width :])
            )
            if events and required <= events.keys():
                run = candidate
                break
        else:
            if width == 1 or n >= 4:
                break
            n *= 2
    return run


def reduce_case(pair):
    return minimize(*pair)


def search(image, pool, seed, count):
    seen = set()
    for _, events in baseline(image, pool):
        seen.update(events)
    print(image, "baseline events", len(seen), flush=True)
    found = []
    rejected = []
    for run, events in bounded(pool, profile, generate(image, seed, count)):
        if events is None:
            rejected.append(run["id"])
        elif delta := events.keys() - seen:
            found.append((run, delta))
    # Prefer short runs. Each retained run must contribute a new event.
    selected = []
    for run, delta in sorted(found, key=lambda pair: len(pair[0]["contacts"])):
        if new := delta - seen:
            selected.append((run, new))
            seen.update(new)
    print(
        image,
        "minimizing",
        len(selected),
        "runs",
        len(rejected),
        "non-waits",
        flush=True,
    )
    return list(pool.map(reduce_case, selected)), rejected


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--seed", type=int, default=1256)
    parser.add_argument("--count", type=int, default=2048)
    args = parser.parse_args()
    if not 1 <= args.jobs <= 32 or not 1 <= args.count <= 100000:
        parser.error("Use 1–32 workers and 1–100000 generated cases")
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.jobs, mp_context=get_context("spawn")) as pool:
        for image in IMAGES:
            runs, rejected = search(image, pool, args.seed, args.count)
            (OUT / (image + "-search.json")).write_text(
                json.dumps(
                    dict(
                        seed=args.seed, count=args.count, runs=runs, rejected=rejected
                    ),
                    indent=2,
                )
                + "\n"
            )
            print(image, "retained", len(runs), flush=True)
    publish_candidate(args.jobs)


def verify(run, *, reader=False):
    fresh, events = profile(run, reader=reader)
    if events is None or fresh["retired"] != run["retired"]:
        raise ValueError(f"{run['id']} retirement count changed")
    result = circuit.replay(run, run["image"] == "trainer", run["retired"])
    if not result["matched"]:
        raise ValueError(f"{run['id']} circuit divergence")
    return fresh, events, result["sha256"]


def trap(code, statement):
    lines = [f"#{code}=>И01", "#F01(И01,М05)", "#М05", "СЧЕТ", statement]
    return dict(
        image="p7",
        id=f"trap-{code}",
        contacts=b"".join(map(encode, lines)).decode().split(),
        ramKiB=4,
    )


def trainer_probes():
    for name, body in [
        ("hollerith", "WRITE(7,1)\n1FORMAT(5HHELLO)"),
        ("overflow", "A=1.E63*10."),
        ("pause", "PAUSE 1"),
        ("read", "READ(7,1)A\n1FORMAT(F8.2)"),
        ("array", "DIMENSION A(1024)"),
        ("array-limit", "DIMENSION A(4096)\nA(4096)=42."),
        ("array-index", "DIMENSION A(10)\nA(0)=3."),
        ("array-fraction", "DIMENSION A(5)\nA(1.2)=1."),
        ("repeat", "WRITE(7,1)\n1FORMAT(2(5HHELLO))"),
        ("spacing", "WRITE(7,1)\n1FORMAT(1X,3HABC,/,4X,3HDEF)"),
        ("nested-format", "WRITE(7,1)1,2,3\n1FORMAT(3(2X,I4))"),
        ("print-text", "WRITE(6,1)\n1FORMAT(5HHELLO)"),
        ("field-width", "WRITE(7,1)1234.5\n1FORMAT(F3.1)"),
        ("negative", "WRITE(7,1)-12.3\n1FORMAT(E6.1)"),
        ("missing-format", "WRITE(7,3)A"),
        ("out-of-range", "A=1.0E-65"),
        ("large-number", "A=9999999999999999999999999999999"),
        ("integer", "INTEGER A\nA=9999999*9999999"),
        ("equivalence", "DIMENSION A(10)\nEQUIVALENCE(A(1),B)\nB=3."),
        ("implicit", "IMPLICIT INTEGER(A-Z)\nA=1"),
    ]:
        case = Case(name, "f", "PROGRAM\n" + body + "\nSTOP\nEND")
        yield dict(
            image="trainer", id="format-" + name, contacts=case.stream(), ramKiB=4
        )


def prepare(image, jobs):
    data = json.loads((OUT / (image + "-search.json")).read_text())
    # The circuit model only implements the standard and 8 KiB configurations.
    # Repeat larger-memory discoveries from power-on with supported RAM.
    runs = [dict(r, ramKiB=min(8, r["ramKiB"])) for r in data["runs"]]
    if image == "p7":
        runs = [trap(1, "1"), trap(25, "1/0=>А00"), trap(28, "(0-1)SQR=>А00")] + runs
    else:
        runs.extend(trainer_probes())
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as pool:
        seen = set()
        for _, events in baseline(image, pool):
            seen.update(events)
        chosen = []
        for run, events in bounded(pool, profile, runs):
            if events and events.keys() - seen:
                chosen.append(run)
                seen.update(events)
        # Keep matched controls even if one outcome adds no coverage.
        controls = list(jumps()) if image == "p7" else []
        controls.extend(firmware_words.runs(image))
        if image == "p7":
            controls.append(string_rewind())
        if image == "trainer":
            controls.extend(trainer_cassette.RUNS)
            controls.extend(trainer_block.controls())
            controls.extend(token_tail.RUNS.values())
        controls.extend(reading_cases.runs(image))
        for run in controls:
            fresh, events = profile(run)
            if not events:
                raise ValueError(run["id"])
            chosen.append(fresh)
        circuit.FOLDER.mkdir(exist_ok=True, parents=True)
        for fresh, _, digest in bounded(pool, verify, chosen):
            fresh["sha256"] = digest
            print(fresh["id"], flush=True)
            yield fresh


def publish_candidate(jobs):
    sections = []
    for image in IMAGES:
        rows = [json.dumps(run, separators=(",", ":")) for run in prepare(image, jobs)]
        sections.append(json.dumps(image) + ":[\n" + ",\n".join(rows) + "\n]")
    (OUT / CORPUS.name).write_text("{\n" + ",\n".join(sections) + "\n}\n")


if __name__ == "__main__":
    main()
