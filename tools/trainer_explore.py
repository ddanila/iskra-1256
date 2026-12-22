"""Reproducible contact search. Cached CPU runs propose candidates only."""

import argparse
import hashlib
import json
import random
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library, trainer, trainer_prefixes
from . import trainer_rom as tr
from .trainer_cases import Case, expression
from .trainer_rom import OUT, digest, require, rom

RAM = (4, 8, 16, 32, 48, 64)
ROUND = 512
BUDGET = 600000
ENGINE = OUT / "explorer"


@cache
def baseline():
    return bytes(tr.load("audit.json")["roles"])


def batch(keys, kib=4, limit=BUDGET):
    data = "".join(f"{len(row)} {' '.join(row)}\n" for row in keys)
    raw = subprocess.check_output(
        [ENGINE, str(limit), str(kib)],
        input=rom() + baseline() + data.encode(),
        timeout=300,
    )
    results = []
    for row, line in zip(keys, raw.decode().splitlines(), strict=True):
        status, steps, common, score, pc, alerts, *seen = line.split()
        found = {int(i, 16): int(v) for i, v in (s.split(":") for s in seen)}
        results.append(
            {
                "contacts": row,
                "ramKiB": kib,
                "status": status,
                "retired": int(steps),
                "alerts": int(alerts),
                "shared": int(common),
                "score": int(score),
                "pc": pc,
                "found": found,
            }
        )
    return results


def targeted():
    for prefix in trainer_prefixes.examples():
        keys = prefix.case.stream()
        yield keys
        for index in [-1, -2]:
            if len(keys) >= -index:
                copy = keys[:]
                copy[index] += "@6000"
                yield copy
        yield ["reset", *keys]
        yield [*keys, "reset", "53"]
    for scale in range(1, 13):
        for fraction in ("01", "05", "09", "001", "0001", "0101", "0099", "00000001"):
            for whole in ("1" + "0" * scale, "9" * scale):
                src = expression("a", f"ENTIER(-{whole}.{fraction})")
                for end in ("<D-RUN><DISPLAY>", "<DISPLAY>", "<RUN>"):
                    yield Case("tail", "a", src, keys=end).stream()
    for before in ("", "I=1\n", "DO2J=1,2\n", "DO2J=1,2\n2CONTINUE\n"):
        for label in ("", "1", "2", "3", "IF(I=1)"):
            for count in (0, 1, 2, 9, 99):
                yield Case(
                    "loop",
                    "f",
                    "",
                    keys=f"PROGRAM\nDO1I=1,{count}\n{before}{label}RETURN",
                ).stream()
    for dim in (1, 2, 8, 16, 32, 64, 96, 98, 99, 100, 127, 255):
        for indent in range(0, 66, 2):
            for index in (0, 1, 3, 5):
                src = f"PROGRAM\nDIMENSION X({dim})\n{' ' * indent}I={index}\nGO TO(2),I\n2STOP\n3STOP  \nSTOP\nEND"
                yield Case("position", "f", src).stream()
    for value in (
        "0.",
        "1.",
        "-1.",
        "1.E-63",
        "9.E63",
        "1.570796327",
        "3.141592654",
        "99./64.",
    ):
        for fn in ("TH", "SIN", "COS", "TAN", "ARCTAN", "ENTIER", "SQRT", "EXP", "LN"):
            for lang in ("a", "f"):
                yield Case("math", lang, expression(lang, f"{fn}({value})")).stream()
        for op in ("*", "/", "+", "-"):
            for rhs in ("0.", "1.", "1.E-63", "9.E63"):
                yield Case(
                    "product", "a", expression("a", f"({value}){op}{rhs}")
                ).stream()


def mutate(keys, rng):
    keys = list(keys)
    i = rng.randrange(len(keys) + 1)
    n = rng.choice([1, 1, 2, 3, 8, 16])
    token = rng.choice(
        [
            "00",
            "01",
            "09",
            "51",
            "53",
            "4d",
            "22",
            "24",
            "25",
            "reset",
            f"{rng.randrange(107) + rng.choice((0, 128)):02x}",
        ]
    )
    action = rng.randrange(7)
    if action == 0:
        del keys[i : i + n]
    elif action == 1:
        keys[i:i] = keys[i : i + n]
    elif action == 2:
        keys[i:i] = ["0f"] * n
    elif action == 3:
        keys[i : i + 1] = [token]
    elif action == 4 and i < len(keys) and len(keys[i]) == 2:
        keys[i] += "@6000"
    elif action == 5:
        keys[i:i] = [rng.choice(["51", "53", "4d", "22"]), token]
    else:
        keys[i:i] = [token]
    return keys[:384]


def minimize(keys, targets, kib):
    size = len(keys) // 2
    while size:
        variants = [keys[:i] + keys[i + size :] for i in range(0, len(keys), size)]
        for row in batch(variants, kib):
            if row["status"] == "wait" and targets <= row["found"].keys():
                keys = row["contacts"]
                break
        else:
            size //= 2
    return keys


def cold(keys, kib, targets):
    candidate = batch([keys], kib)[0]
    run = {
        "id": "closure-"
        + hashlib.sha256(json.dumps([kib, keys]).encode()).hexdigest()[:16],
        "image": "trainer",
        "ramKiB": kib,
        "contacts": keys,
    }
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"
        fresh, events = tr.search.profile(run, rom_events=path)
        require(events is not None and fresh["retired"] == candidate["retired"], run)
        reads, first, _ = tr.observe(path.read_bytes(), rom())
    require(reads == tr.inferred(events), run)
    found = {i for _, _, i in reads if not baseline()[i]}
    require(targets <= found and found == candidate["found"].keys(), run)
    if kib not in (4, 8):
        fresh["reads"] = [
            [t, pc, i, step] for (t, pc, i), step in sorted(first.items()) if i in found
        ]
        return fresh
    result = circuit_library.replay(
        run, True, fresh["retired"], rom_image=rom() + bytes([1]) * tr.SIZE
    )
    require(result["matched"], result)
    fresh["sha256"] = result["sha256"]
    fresh["reads"] = [
        [t, pc, i, step] for (t, pc, i), step in sorted(first.items()) if i in found
    ]
    return fresh


def campaign(mode, jobs, count, seed, kib):
    trainer.prepare()
    circuit_library.FOLDER.mkdir(exist_ok=True, parents=True)
    require(
        tr.load("audit.json")["rom"] == hashlib.sha256(rom()).hexdigest(), "audit ROM"
    )
    fixed = sorted(set(map(tuple, targeted())))
    if mode == "targets":
        count = len(fixed)
    seeds = [tuple(p.case.stream()) for p in trainer_prefixes.examples()]
    seeds += [
        tuple(r["contacts"])
        for r in tr.deck()
        if r["ramKiB"] == 4
        and not set(r) & {"daro", "p12", "emptyTape", "printerDisconnected"}
        and all("+" not in k for k in r["contacts"])
    ]
    identity = [
        digest(ENGINE),
        digest(Path(__file__)),
        digest(OUT / "audit.json"),
        hashlib.sha256(repr([fixed, seeds]).encode()).hexdigest(),
        mode,
        seed,
        kib,
    ]
    folder = OUT / "cache" / hashlib.sha256(repr(identity).encode()).hexdigest()
    folder.mkdir(exist_ok=True, parents=True)
    totals = Counter()
    best = {}
    pending = {}
    prefixes = {}
    alerts = {}
    reused = 0
    queue = []
    with ThreadPoolExecutor(jobs) as pool:
        for index in range(0, count, ROUND):
            n = min(ROUND, count - index)
            file = folder / f"{index}-{n}.json"
            if file.exists():
                result = json.loads(file.read_text())
            else:
                rng = random.Random(seed + index)
                if mode == "targets":
                    keys = fixed[index : index + n]
                else:
                    keys = sorted(
                        mutate(
                            rng.choice(
                                queue if queue and rng.random() < 0.65 else seeds
                            ),
                            rng,
                        )
                        for _ in range(n)
                    )
                batches = [keys[i : i + 64] for i in range(0, len(keys), 64)]
                rows = [
                    r
                    for part in pool.map(lambda x: batch(x, kib), batches)
                    for r in part
                ]
                result = {
                    "outcomes": Counter(r["status"] for r in rows),
                    "shared": sum(r["shared"] for r in rows),
                    "keep": [
                        r["contacts"]
                        for r in sorted(rows, key=lambda x: -x["score"])[:32]
                    ],
                    "alerts": {
                        str(x): next(r["contacts"] for r in rows if r["alerts"] == x)
                        for x in {r["alerts"] for r in rows if r["alerts"]}
                    },
                    "hits": [r for r in rows if r["found"]],
                }
                temp = file.with_suffix(".tmp")
                temp.write_text(json.dumps(result))
                temp.replace(file)
            alerts.update(result["alerts"])
            totals.update(result["outcomes"])
            reused += result["shared"]
            queue = (queue + result["keep"])[-512:]
            for r in result["hits"]:
                dest = best if r["status"] == "wait" else pending
                for i in map(int, r["found"]):
                    if i not in dest or len(r["contacts"]) < len(dest[i]):
                        dest[i] = r["contacts"]
            if index % 4096 == 0:
                print(mode, kib, index + n, totals, len(best), len(pending), flush=True)
    verified = []
    while best:
        keys = min(best.values(), key=len)
        targets = {i for i, k in best.items() if k == keys}
        short = minimize(keys, targets, kib)
        try:
            fresh = cold(short, kib, targets)
        except ValueError:
            if keys == short:
                raise
            fresh = cold(keys, kib, targets)
        verified.append(fresh)
        for _, _, i, _ in fresh["reads"]:
            best.pop(i, None)
    bounded = tr.load("audit.json")["bounded"]
    for i, keys in pending.items():
        if not bounded[i]:
            prefixes[f"{i:04X}"] = keys
    out = {
        "identity": identity,
        "trials": count,
        "outcomes": totals,
        "sharedContacts": reused,
        "alerts": alerts,
        "verified": [r for r in verified if "sha256" in r],
        "nativeOnly": [r for r in verified if "sha256" not in r],
        "unconfirmed": prefixes,
        "seeds": queue,
    }
    tr.save(f"{mode}-{kib}.json", out)
    print(
        mode,
        kib,
        count,
        totals,
        "reused contacts",
        reused,
        "verified",
        len(out["verified"]),
        "pending",
        len(prefixes),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("targets", "explore"))
    p.add_argument("--count", type=int, default=4096)
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--seed", type=int, default=1256)
    p.add_argument("--ram", type=int, choices=RAM, default=4)
    args = p.parse_args()
    require(args.count > 0 and 1 <= args.jobs <= 32, "invalid campaign limits")
    campaign(args.mode, args.jobs, args.count, args.seed, args.ram)
